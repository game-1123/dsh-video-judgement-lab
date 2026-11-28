#!/usr/bin/env python3
"""avocr.py — 画面文字（OCR）相关的全部逻辑。

从 note.py 拆出来，因为这里最容易长规则：引擎、缓存、水印过滤都在这一处。
对外只暴露三样：
  ocr_frames(frames)        读一批帧，返回 {文件名: [文字, ...]}
  disk_load(video)          按视频内容加载跨进程缓存
  disk_save()               合并写回缓存（带锁）

判定水印/角标集中在 classify()，一条规则一个原因码，方便排查“为什么这句没了”。
"""
import difflib
import hashlib
import json
import os
import re
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

import sys

import numpy as np

NOISE_WORDS = ("bilibili", "哔哩哔哩", "哗哩哗哩", "二维码", "扫码", "截图",
               "完整视频", "立即观看", "下载app", "看完整视频", "都在b站", "lilbi", "bibl", "up主")


def _norm(s):
    """给“是不是同一处字”做归一。

    只有含中文时才把 o/q/l/i 当形近字映射成数字——英文里这么干会把
    "look" 变成 "100k"，把两句话误判成同一句。
    """
    s = s.lower()
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in s)
    if has_cjk:
        for a, b in (("o", "0"), ("q", "0"), ("l", "1"), ("i", "1"), ("|", "1")):
            s = s.replace(a, b)
    return "".join(ch for ch in s if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


_ENGINE = None


def _ocr_engine():
    global _ENGINE
    if _ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        _ENGINE = RapidOCR()
    return _ENGINE


_OCR_CACHE = {}   # (视频标识, 时间) -> 该帧读出的文字，扫描与正式抽帧共用（进程内）
_OCR_VIDEO = None  # 当前视频的 hash；不同视频必须分开，否则同进程跑两条片会串台
_OCR_DISK = {}   # 同一文件的历史结果，跨进程复用
_OCR_DISK_PATH = None
_OCR_DISK_KEY = None


def disk_load(video):
    """按视频内容 hash 读取历史 OCR 结果（时间 -> 文字）。"""
    global _OCR_DISK, _OCR_DISK_PATH, _OCR_DISK_KEY, _OCR_VIDEO
    import hashlib
    h = hashlib.sha256()
    with open(video, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    key = h.hexdigest()[:16]
    # 换片就把进程内缓存清掉：旧条目属于上一条视频，留着就是串台
    if _OCR_VIDEO != key:
        _OCR_CACHE.clear()
        _OCR_VIDEO = key
    _OCR_DISK_KEY = key
    d = Path(os.path.expanduser("~/.cache/dsh-av/ocr"))
    d.mkdir(parents=True, exist_ok=True)
    # 缓存格式带版本：v1 只存文字，v2 存「文字 + 纵向位置」。
    # 不换 key 的话，旧缓存没有位置信息，会被当成画面中央的字，水印就漏过去了。
    _OCR_DISK_PATH = d / f"{key}.v4.json"
    if _OCR_DISK_PATH.exists():
        try:
            _OCR_DISK = json.loads(_OCR_DISK_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            _OCR_DISK = {}


def _prune_cache(directory, max_files=400, max_bytes=60 * 1024 * 1024):
    """OCR 缓存按文件数和体积封顶，按修改时间淘汰最旧的。

    不设上限的话，手机 45 GB 可用空间迟早被"每个视频一份缓存"吃掉。
    """
    try:
        files = [Path(p) for p in directory.glob("*.json")]
    except OSError:
        return 0
    files.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0)
    total = sum(p.stat().st_size for p in files if p.exists())
    removed = 0
    while files and (len(files) > max_files or total > max_bytes):
        old = files.pop(0)
        try:
            size = old.stat().st_size
            old.unlink()
            total -= size
            removed += 1
        except OSError:
            pass
    return removed


def disk_save():
    """把 OCR 结果并回磁盘缓存。

    两个进程同时跑同一视频时会各写各的、后写的覆盖前一个；这里加文件锁并
    先读再合并，保证两边的条目都在。
    """
    global _OCR_DISK
    if _OCR_DISK_PATH is None:
        return
    lock = _OCR_DISK_PATH.with_suffix(".lock")
    with open(lock, "a") as fh:
        if fcntl is not None:
            fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            merged = {}
            if _OCR_DISK_PATH.exists():
                try:
                    merged = json.loads(_OCR_DISK_PATH.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    merged = {}
            merged.update(_OCR_DISK)
            tmp = _OCR_DISK_PATH.with_name(_OCR_DISK_PATH.name + f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(merged, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, _OCR_DISK_PATH)
            _OCR_DISK = merged
        finally:
            if fcntl is not None:
                fcntl.flock(fh, fcntl.LOCK_UN)


def _cache_key(path, time_key):
    """进程内缓存的键：**视频标识 + 时间**。

    老版本只按时间做键，同一进程里跑两条不同的片子时，第二条会命中第一条的帧文字
    （`out/ab17v2/REPORT.md`「口径事故」：两条片基线逐帧行数完全相同）。
    现在用「视频 hash（走过 disk_load 时）+ 帧文件全路径 + 时间」，同目录放两条片的帧也不会撞。
    """
    # 用帧文件全路径做标识：同目录放两条片的帧也不会撞；复用靠磁盘缓存兜底
    tag = _OCR_VIDEO + "|" if _OCR_VIDEO else ""
    mode = "|crop" if _SUBCROP else ""
    return (tag + str(Path(path).resolve()) + mode, f"{time_key:.1f}")


def _merge_crop_pass(eng, path, kept):
    """字幕带（底部 0.78–0.98）裁出来放大 2× 再读一遍，与整帧结果去重合并。

    cy 映射回整帧坐标（0.78 + cy_crop × 0.20），下游的“只认底部字幕”判断不受影响。
    只在整帧没读到同样文字时才补，避免重复。
    """
    from PIL import Image
    try:
        with Image.open(path) as im:
            im = im.convert("RGB")
            w, h = im.size
            top, bot = int(h * SUBCROP_TOP), int(h * SUBCROP_BOT)
            if bot - top < 8:
                return kept
            band = im.crop((0, top, w, bot))
            bw, bh = band.size
            band = band.resize((bw * 2, bh * 2), Image.LANCZOS)
            arr = np.asarray(band)[:, :, ::-1]
    except OSError:
        return kept
    res, _ = eng(arr)
    have = {_norm(_as_entry(x)[0]) for x in kept}
    extra = []
    for item in (res or []):
        box, t, score = item
        t = t.strip()
        if score < 0.5 or not t or _norm(t) in have:
            continue
        y = sum(p[1] for p in box) / len(box) / (bh * 2)
        cy = round(SUBCROP_TOP + y * (SUBCROP_BOT - SUBCROP_TOP), 3)
        xs = [p[0] for p in box]
        extra.append((t, cy, round(sum(xs) / len(xs) / (bw * 2), 3),
                      round(min(xs) / (bw * 2), 4), round(max(xs) / (bw * 2), 4)))
        have.add(_norm(t))
    return kept + extra


def _ocr_one(eng, time_key, path):
    """单帧 OCR，按「视频 + 时间」缓存：进程内一次、磁盘上一份，跨进程也不重读。"""
    ck = _cache_key(path, time_key)
    if ck in _OCR_CACHE:
        return _OCR_CACHE[ck]
    disk_key = f"{time_key:.1f}" + ("|crop" if _SUBCROP else "")
    # 没走过 disk_load（_OCR_VIDEO 为空）时，_OCR_DISK 可能装着上一条片的结果，
    # 按时间命中就会串台——只用视频已加载的磁盘缓存
    if _OCR_VIDEO and _OCR_DISK.get(disk_key):
        _OCR_CACHE[ck] = [_as_entry(x) for x in _OCR_DISK[disk_key]]
        return _OCR_CACHE[ck]
    # 0.5 秒内的历史结果可以复用：画面在这点时间里的文字基本没变
    if _OCR_VIDEO and _OCR_DISK:
        try:
            near = min(_OCR_DISK, key=lambda k: abs(float(k) - time_key))
        except ValueError:
            near = None
        if near is not None and abs(float(near) - time_key) <= 0.5:
            _OCR_CACHE[ck] = [_as_entry(x) for x in _OCR_DISK[near]]
            return _OCR_CACHE[ck]
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        w0, h0 = im.size
        # 小图先把字放大再认：480p 的小字幕在 1× 下会丢英文空格，
        # 实测 13px 的文字 1× 读成「Theodosiawritesme a letter」，2× 才是完整句子
        # 只对「小」画面放大：横屏 852×480 的小字幕需要，竖屏 720×1280 不需要
        scale = 2 if min(w0, h0) < 720 else 1
        if scale > 1:
            im = im.resize((w0 * scale, h0 * scale), Image.LANCZOS)
        arr = np.asarray(im)[:, :, ::-1]  # rapidocr 吃 BGR
        h, w = im.height, im.width
    res, _ = eng(arr)
    kept = []
    for item in (res or []):
        box, t, score = item
        t = t.strip()
        if score < 0.5 or not t:
            continue
        cy = round(sum(p[1] for p in box) / len(box) / h, 3)
        xs = [p[0] for p in box]
        cx = round(sum(xs) / len(xs) / w, 3)
        x_lo, x_hi = round(min(xs) / w, 4), round(max(xs) / w, 4)
        # 先别按位置丢：底部字幕也在边缘，得看它是不是“每帧都在”才算水印
        kept.append((t, cy, cx, x_lo, x_hi))
    if _SUBCROP:
        kept = _merge_crop_pass(eng, path, kept)

    _OCR_CACHE[ck] = kept
    if kept and _OCR_VIDEO:
        # 空结果不入磁盘：一帧读空可能只是卡在淡入淡出，缓存住就永远救不回来了
        # 没有视频上下文（直接喂帧）时不写，避免下一次按时间命中别的片的文字
        _OCR_DISK[disk_key] = kept
    return kept


WHY = False                             # --why 时把“这句为什么被清掉”打到 stderr
SUBCROP_TOP, SUBCROP_BOT = 0.78, 0.98   # 字幕带（占画面高度比）
_SUBCROP = False                        # 是否对字幕带额外做一次裁切+放大识别


def set_subcrop(on=True):
    """开启字幕带二次识别：只裁底部 0.78–0.98、放大 2× 再读一次。

    整帧识别 + 裁切识别两遍合一：整帧负责标题/画面字，裁切负责 13 px 这类小字幕
    （整帧 1× 会把英文读成 `Theodosiawritesme`，裁切放大后才读得全）。
    """
    global _SUBCROP
    _SUBCROP = bool(on)


def set_why(on=True):
    global WHY
    WHY = bool(on)


def _has_cjk(s):
    return any("\u4e00" <= ch <= "\u9fff" for ch in s)


def merge_lines(items):
    """把同一行的多个识别框拼成一句。

    OCR 常按单词返回独立的框；直接首尾相接会得到
    「Theodosiawritesmealetter」。英文靠框间空隙补空格，
    中文（框内本来就没有空格）直接相连。
    """
    if not items:
        return []
    rows = {}
    for item in items:
        text, cy, cx, x0, x1 = _as_entry(item)
        rows.setdefault(round(cy / 0.02), []).append((text, cy, cx, x0, x1))
    out = []
    for key in sorted(rows):
        row = sorted(rows[key], key=lambda it: it[3])
        cur = list(row[0])
        for nxt in row[1:]:
            gap = nxt[3] - cur[4]
            if gap > 0.05:
                # 同一行但隔得很远：多半是字幕和角标分列两边，不能拼成一句
                out.append(tuple(cur))
                cur = list(nxt)
                continue
            need_space = (gap > 0.004 and not _has_cjk(cur[0][-1:])
                          and not _has_cjk(nxt[0][:1]))
            cur[0] = cur[0] + (" " if need_space else "") + nxt[0]
            cur[1] = (cur[1] + nxt[1]) / 2
            cur[2] = (cur[2] + nxt[2]) / 2
            cur[4] = max(cur[4], nxt[4])
        out.append(tuple(cur))
    return out


def classify(text, cy=0.5, cx=0.5, seen=None, n=1, any_substantial=True):
    """一条文字该不该留。返回 (keep, reason)。

    规则按“越确定越先判”的顺序排列；reason 用于排查某句为什么被清掉。
    只传 text 也能用：seen=None 按“只出现一次”处理，方便交互式排查。
    """
    seen = seen or {}
    low = text.lower()
    if _is_platform_noise(text):
        return False, "platform"
    if _is_handle(text):
        return False, "handle"
    if any(w in low for w in NOISE_WORDS):
        return False, "noise-word"
    if any(difflib.SequenceMatcher(None, low, w).ratio() > 0.82
           for w in NOISE_WORDS):
        return False, "noise-word-fuzzy"
    if re.fullmatch(r"BV[0-9A-Za-z]{10}", text) or (text.isdigit() and len(text) <= 4):
        return False, "id-or-number"
    if any_substantial and not _substantive(text):
        return False, "too-short-noise"
    if _is_edge_badge(cy, cx, text):
        return False, "edge-badge"
    if (cy < 0.10 or cy > 0.93) and seen.get(_norm(text), 0) >= max(3, n * 0.8):
        return False, "edge-overlay"
    if seen.get(_norm(text), 0) > max(2, n * 0.8):
        return False, "overlay"
    return True, "content"


def ocr_frames(frames, with_cy=False):
    """读每帧里的文字。返回 {文件名: [文字, ...]}；失败时返回 None。

    with_cy=True 时返回 {文件名: [(文字, cy), ...]}，供“只把底部文字当字幕”的
    判断使用；cy 是这一行文字在画面里的纵向中心（0=顶部，1=底部）。
    """
    try:
        from PIL import Image  # noqa: F401  仅确认依赖在
        eng = _ocr_engine()
    except Exception as e:  # 没装或缺依赖
        print(f"[ocr] 不可用，跳过读字：{e}", file=sys.stderr)
        return None
    raw, when, where = {}, {}, {}
    for t, f in frames:
        name = f.name
        if name in raw:
            # 同一批里出现同名帧（两条片的帧混在一起）：按目录加前缀区分，别互相覆盖
            name = f"{f.parent.name}/{f.name}"
        raw[name] = _ocr_one(eng, round(float(t), 1), f)
        when[name] = float(t)
        where[name] = str(f.parent)

    # 「每帧重复出现」的判定要按片（目录）分组：两条片混在一批里时，
    # 共用一个 seen 会让 A 片的台标在 B 片里显得“反复出现”（5→11 行那条事故）
    seen_by_dir, n_by_dir = {}, {}
    for name, texts in raw.items():
        d = where[name]
        s_d = seen_by_dir.setdefault(d, {})
        n_by_dir[d] = n_by_dir.get(d, 0) + 1
        for key in {_norm(_as_entry(x)[0]) for x in texts}:
            s_d[key] = s_d.get(key, 0) + 1
    seen = {k: v for d in seen_by_dir.values() for k, v in d.items()}
    n = len(raw) or 1
    any_substantial = any(_substantive(_as_entry(x)[0]) for texts in raw.values()
                          for x in texts)

    out = {}
    for name, texts in raw.items():
        kept, merged = [], []
        for entry in texts:
            t, cy, cx, _x0, _x1 = _as_entry(entry)
            keep, reason = classify(t, cy, cx, seen_by_dir.get(where[name], {}),
                                    n_by_dir.get(where[name], 1), any_substantial)
            if keep:
                kept.append(entry)
            elif WHY:
                print(f"[why] {when[name]:6.1f}s  「{t}」 -> {reason}",
                      file=sys.stderr)
        # 先按框过滤、再拼行：否则角标和字幕会在拼行时粘成一句，
        # 整句被当噪声一起清掉（片尾卡上就踩过）
        out[name] = ([(t, cy) for t, cy, _cx, _x0, _x1 in merge_lines(kept)]
                     if with_cy else
                     [t for t, _cy, _cx, _x0, _x1 in merge_lines(kept)])
    return out


PLATFORM_RE = re.compile(r"bli|b站|抖音|快手|小红书|视频号|douyin|kuaishou", re.I)


def _is_edge_badge(cy, cx, text, max_len=12):
    """贴边 + 靠左右两侧的短串 → 角标。

    只看纵向会误杀竖屏字幕（常居中贴在 0.90–0.95），所以横向位置必须一起看。
    """
    corner = abs(cx - 0.5) > 0.3
    # 靠近上下边缘的“角落”短串：账号、媒体水印、网址，基本都在四角，
    # 而字幕是居中的，所以这条和居中字幕不冲突
    if corner and (cy < 0.15 or cy > 0.85) and len(text) <= 24:
        return True
    if cy < 0.10:  # 顶部贴边：短串基本是标题条/水印，居中也不留
        if len(text) <= max_len:
            return True
        # 上传者昵称常是“中文 + 拼音/英文”混排，长度会超过 12；
        # 顶部又几乎不会有这种混排的正文，所以这条只在顶部生效
        has_latin = any("a" <= ch.lower() <= "z" for ch in text)
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in text)
        return has_latin and has_cjk
    if cy > 0.93:  # 底部贴边：还要看横向，居中多是烧录字幕，得留
        return abs(cx - 0.5) > 0.3 and len(text) <= max_len
    return False


def _is_platform_noise(t):
    """平台/账号水印常和 OCR 噪声糊成一行（「0o肥鱼oblibl」），按标记词判断更稳。"""
    return bool(PLATFORM_RE.search(t))


def _is_handle(t):
    """像账号角标才丢：以 @ 开头、没空格、不长，而且汉字不超过 4 个。

    OCR 基本不输出空格，`@小鱼 你好啊` 会被读成 `@小鱼你好啊`，光看“有没有空格”
    会把台词判成账号；所以再用“汉字数”兜一道：`@小鱼`(2) 是账号，
    `@小鱼你好啊`(5) 是台词。
    """
    t = t.strip()
    cjk = sum(1 for ch in t if "\u4e00" <= ch <= "\u9fff")
    return (t.startswith("@") and not any(ch.isspace() for ch in t)
            and len(t) <= 20 and cjk <= 4)


def _as_entry(x):
    """缓存条目兼容多种写法：纯字符串 / (文字, cy) / (文字, cy, cx) / (…, x0, x1)。

    缺的位置信息按“居中、无宽度”补齐——宁可保留，不误杀居中字幕。
    """
    if isinstance(x, (list, tuple)):
        if len(x) >= 5:
            return (str(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]))
        if len(x) >= 3:
            return str(x[0]), float(x[1]), float(x[2]), 0.0, 0.0
        if len(x) == 2:
            return str(x[0]), float(x[1]), 0.5, 0.0, 0.0
    return str(x), 0.5, 0.5, 0.0, 0.0


def _substantive(t):
    """够不够像一句内容：中文两个字起算，纯英文要四个字符（滤掉 nL、C 这类噪声）。"""
    cjk = any("\u4e00" <= ch <= "\u9fff" for ch in t)
    return len(t) >= (2 if cjk else 4)


def _has_new_content(added, removed):
    """新出现的字里，有没有“真的多出来一句”，而不是旧句被 OCR 读歪了。"""
    for a in added:
        if any(difflib.SequenceMatcher(None, a, r).ratio() > 0.6 for r in removed):
            continue  # 像旧句的轻微改读，不算新内容
        return True
    return False
