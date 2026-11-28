#!/usr/bin/env python3
"""本地离线转写（SenseVoice + silero VAD / sherpa-onnx），只依赖本机已装模型。

用法:
  python3 transcribe.py 输入.mp4                    # 整段转写（最快，带缓存）
  python3 transcribe.py 输入.mp4 --segments         # 按人声分段，带时间轴
  python3 transcribe.py 输入.mp4 --srt out.srt      # 导出字幕
  python3 transcribe.py 输入.mp4 --json             # 机器可读
  python3 transcribe.py 输入.mp4 --lang auto        # 中英混说
  python3 transcribe.py 输入.mp4 --wav out.wav      # 顺手留一份 16k 单声道 wav
  python3 transcribe.py 输入.mp4 --no-cache         # 不用也不写缓存
  python3 transcribe.py 输入.mp4 --fresh            # 忽略已有结果，从头重跑

缓存与断点：
  按输入文件内容 sha256 缓存在 ~/.cache/dsh-av/<hash>/ 下，包含 16k wav、分段计划、
  以及逐段结果 segments.jsonl。中途超时/被杀，下次重跑只补没做完的段。
  缓存按体积封顶（默认 800 MB / 50 个目录），超了按最后使用时间淘汰最旧的；
  只删缓存、不改识别结果，删掉的素材下次重跑即可。

选项:
  --lang zh|en|ja|ko|yue|auto   默认 zh。
      auto 会先判语种，短音频/噪声上容易判失败而吐空；只在确定中英混说时用。
  --threads N    默认 2（手机省电），电脑可给 4
  --no-vad       关掉人声切分，回退成固定窗长（默认 4 秒）切段

输出: 文本；没人声时打印“(没有识别到人声)”。
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

import numpy as np

BASE = os.path.expanduser("~/.dsh/speech-to-text/sensevoice/models")
MODEL = os.path.join(BASE, "sensevoice-onnx/model.int8.onnx")
TOKENS = os.path.join(BASE, "sensevoice-onnx/tokens.txt")
VAD_MODEL = os.path.join(BASE, "silero/silero_vad.onnx")

CACHE_ROOT = Path(os.path.expanduser("~/.cache/dsh-av"))
# 算法或分段逻辑有变化时 +1，旧的缓存自动失效
CACHE_VERSION = "4"
SR = 16000


# ---------- 缓存 ----------

def file_hash(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def cache_dir(src, lang="zh", vad=True):
    tag = f"{lang}{'' if vad else '-fixed'}"
    d = CACHE_ROOT / f"v{CACHE_VERSION}" / f"{file_hash(src)[:16]}-{tag}"
    d.mkdir(parents=True, exist_ok=True)
    # 用过一次就算“最后用到一次”，淘汰顺序才是 LRU 而不是创建顺序
    os.utime(d, None)
    prune_cache(keep=d)
    return d


def write_atomic(path, text):
    """先写临时文件再 replace，避免半截文件被下一次读进来。"""
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


@contextlib.contextmanager
def file_lock(path, timeout=900):
    """同一文件的转写串行化：两个会话同时跑，不会往同一个 jsonl 里交错写。"""
    if fcntl is None:
        yield
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(path, "a+")
    deadline = time.time() + timeout
    try:
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() > deadline:
                    raise SystemExit("另一个进程正在转写同一文件，等待超时")
                time.sleep(0.5)
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


# ---------- 缓存上限 ----------
# v4 下每个视频一个目录（16k wav + 分段结果），30 分钟片子就 60 MB。
# OCR 早就有 prune，这里以前没有：2026-11-21 实测 908 MB / 56 个目录，只会一直涨。
CACHE_MAX_BYTES = 800 * 1024 * 1024
CACHE_MAX_DIRS = 50
# 这么久之内动过的目录当“可能还在用”，不淘汰（长片转写要跑好几分钟）
CACHE_GRACE = 30 * 60


def _tree_size(d):
    total = 0
    for p in d.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            pass
    return total


def _in_use(d):
    """有进程持着这个目录的锁，说明正在往里写，不能删。"""
    if fcntl is None:
        return False
    lock = d / "lock"
    if not lock.exists():
        return False
    try:
        with open(lock, "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fh, fcntl.LOCK_UN)
        return False
    except OSError:
        return True


def prune_cache(root=None, keep=None, max_bytes=None, max_dirs=None):
    """按最后使用时间淘汰旧缓存目录，返回 (删了几个, 省了多少字节)。

    只删缓存，删掉的东西重跑就能再生，不影响任何识别结果。keep（当前这集的
    目录）、刚用过的、被别的进程锁住的一律不动。缺省上限见 CACHE_MAX_*。
    """
    root = Path(root) if root is not None else CACHE_ROOT / f"v{CACHE_VERSION}"
    max_bytes = CACHE_MAX_BYTES if max_bytes is None else max_bytes
    max_dirs = CACHE_MAX_DIRS if max_dirs is None else max_dirs
    try:
        dirs = [d for d in root.iterdir() if d.is_dir()]
    except OSError:
        return (0, 0)

    sizes = {d: _tree_size(d) for d in dirs}
    count, total = len(dirs), sum(sizes.values())
    cutoff = time.time() - CACHE_GRACE
    old = []
    for d in dirs:
        if d == keep:
            continue
        try:
            mtime = d.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff:
            old.append((mtime, d))
    old.sort()

    removed = freed = 0
    for _, d in old:
        if count <= max_dirs and total <= max_bytes:
            break
        if _in_use(d):
            continue
        size = sizes[d]
        try:
            shutil.rmtree(d)
        except OSError:
            continue
        count -= 1
        total -= size
        removed += 1
        freed += size
    return (removed, freed)


def plan_fingerprint(parts):
    blob = ";".join(f"{a:.2f}-{b:.2f}" for a, b in parts)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def read_jsonl(path):
    done = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue  # 半行（写到一半被杀）直接丢弃，会重跑那一段
                done[row["i"]] = row
    return done


# ---------- 音频准备 ----------

def ensure_wav(src, cache=None):
    """抽音轨 → 16k 单声道 wav；有缓存就复用。返回 wav 路径。"""
    if cache is not None:
        wav = cache / "audio16k.wav"
        if wav.exists() and wav.stat().st_size > 0:
            return str(wav)
    else:
        fd, wav = tempfile.mkstemp(prefix="asr16k_", suffix=".wav")
        os.close(fd)
        wav = Path(wav)

    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src),
         "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
        check=True)
    return str(wav)


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        data = w.readframes(w.getnframes())
    return sr, np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0


# ---------- 识别 ----------

class Recognizer:
    def __init__(self, lang, threads):
        import sherpa_onnx  # 延迟导入：--help 之类不该拖 3 秒
        self.rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=MODEL, tokens=TOKENS,
            num_threads=threads, use_itn=True, language=lang)

    def text(self, samples):
        stream = self.rec.create_stream()
        stream.accept_waveform(SR, samples)
        self.rec.decode_stream(stream)
        return stream.result.text.strip()


def has_content(text):
    """只有标点/空白的“结果”当没有。"""
    return any(ch.isalnum() or "\u4e00" <= ch <= "\u9fff" for ch in text or "")


def is_silent(chunk):
    """整段几乎没声音就别送模型了，否则会硬编出句子。"""
    if len(chunk) < SR // 4:
        return True
    rms = float(np.sqrt(np.mean(chunk ** 2)))
    peak = float(np.max(np.abs(chunk)))
    return rms < 0.004 and peak < 0.02


# ---------- 切段 ----------

def split_by_vad(samples):
    """用 silero VAD 切出人声段；模型缺失时返回 None，由调用方回退。"""
    if not os.path.exists(VAD_MODEL):
        return None
    import sherpa_onnx

    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = VAD_MODEL
    cfg.silero_vad.threshold = 0.5
    cfg.silero_vad.min_silence_duration = 0.25
    cfg.silero_vad.min_speech_duration = 0.25
    cfg.sample_rate = SR
    try:
        vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=30)
    except TypeError:
        vad = sherpa_onnx.VoiceActivityDetector(cfg, 30)

    segs = []
    block = SR  # 1 秒一块喂，长音频不会撑爆内部缓冲
    for i in range(0, len(samples), block):
        vad.accept_waveform(samples[i:i + block])
        while not vad.empty():
            seg = vad.front
            segs.append((seg.start / SR, (seg.start + len(seg.samples)) / SR))
            vad.pop()
    vad.flush()
    while not vad.empty():
        seg = vad.front
        segs.append((seg.start / SR, (seg.start + len(seg.samples)) / SR))
        vad.pop()
    if not segs:
        return []

    # 第一步：给边界补一点余量（首尾字容易被切掉），相邻段很近时合并。
    padded = []
    total = len(samples) / SR
    for a, b in segs:
        padded.append([max(0.0, a - 0.25), min(total, b + 0.25)])
    padded.sort()
    merged = []
    for a, b in padded:
        if merged and a <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])

    # 第二步：配乐铺底的视频常被判成一整段，太长反而识别变差 —— 按 8 秒上限再切。
    max_seg = 8.0
    out = []
    for a, b in merged:
        length = b - a
        if length <= max_seg:
            out.append((a, b))
            continue
        n = int(length // max_seg) + (1 if length % max_seg > 1.0 else 0)
        step = length / n
        for i in range(n):
            out.append((a + i * step, a + (i + 1) * step))
    return out


def looks_short(text):
    """结果短到像单个字/词（“我。”“嗯”这种），值得再核一次是不是真有语音。"""
    core = "".join(ch for ch in text if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")
    return len(core) <= 2


def vad_has_speech(samples):
    """整段里到底有没有人声段。模型缺失或出错时返回 True（宁可保留结果）。"""
    if not os.path.exists(VAD_MODEL):
        return True
    try:
        import sherpa_onnx
        cfg = sherpa_onnx.VadModelConfig()
        cfg.silero_vad.model = VAD_MODEL
        cfg.silero_vad.threshold = 0.5
        cfg.silero_vad.min_silence_duration = 0.25
        cfg.silero_vad.min_speech_duration = 0.25
        cfg.sample_rate = SR
        vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=30)
        for i in range(0, len(samples), SR):
            vad.accept_waveform(samples[i:i + SR])
            while not vad.empty():
                vad.pop()
                return True
        vad.flush()
        return not vad.empty()
    except Exception:
        return True


def split_fixed(samples, window=4.0):
    n = int(SR * window)
    out = []
    for i in range(0, len(samples), n):
        chunk = samples[i:i + n]
        if len(chunk) >= SR // 4:
            out.append((i / SR, (i + len(chunk)) / SR))
    return out


def drop_quiet_windows(samples, parts, min_ratio=0.08):
    """固定窗回退时，明显低于整体能量的窗不送 ASR。

    回退是按“语音覆盖率低”触发的（音乐铺底/游戏音效多），整段切成固定窗后
    大部分窗其实没人声。用全片窗能量的中位数作基准，太安静的窗直接跳过，
    省识别算力；阈值保守，宁可少滤，不丢轻声台词。
    """
    if len(parts) < 4:
        return parts
    rms = []
    for a, b in parts:
        seg = samples[int(a * SR):int(b * SR)]
        rms.append(float(np.sqrt(np.mean(np.square(seg)))) if len(seg) else 0.0)
    # 用相对峰值的基准：静音占多数的素材里位数会直接是 0，过滤会失效
    ref = float(np.max(rms)) * 0.05
    if ref <= 1e-6:
        return parts
    keep = [p for p, r in zip(parts, rms) if r >= ref * min_ratio]
    # 滤太狠等于“没识别就交差”，最少留 2 段
    return keep if len(keep) >= 2 else parts


# ---------- 输出 ----------

def fmt_ts(t, srt=False):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    if srt:
        return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
    # 超过一小时必须带小时位，否则 1:02:05 会退化成 02:05
    return (f"{h:02d}:{m:02d}:{int(s):02d}" if h else f"{m:02d}:{int(s):02d}")


def write_srt(path, segs):
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(segs, 1):
            f.write(f"{i}\n{fmt_ts(a, True)} --> {fmt_ts(b, True)}\n{text}\n\n")


SPLIT_TAIL = re.compile(r"(\d{1,6})(点)?。$")                  # 段尾：数字 [+点] + 。
SPLIT_HEAD = re.compile(r"^\.?(\d{1,2})(亿|万|元|%|‰)")          # 下段：.位 + 单位
UNIT_HEAD = re.compile(r"^(亿|万|元|%|‰)")                    # 下段只剩单位（单位被切走）
TAIL_NUM = re.compile(r"(\d+(?:\.\d+)?)。$")                 # 前段：数字 + 。


def merge_split_numbers(results, hits=None):
    """把 VAD 切在数字中间的两段拼回去：`740。` + `.4亿` → `740.4亿`。

    只认**有明确小数线索**的形状，两种之一：
      1) 前段以「数字 + 点。」结尾（`23点。` → 23.7）；
      2) 后段以「.数字」开头（`740。` + `.4亿` → 740.4）。
    没有线索的（`283。` + `7亿`、`430。` + `8亿`）**一律不动**：
    这两条形状完全一样，真值却是 283.7 与 438——接上去必然把后者编成 430.8，
    正是这条缺陷最怕的“小数点幻觉”。**宁可不改，不改错。**
    返回新列表；hits 若传入列表，会追加 (原前段, 拼好的数字)。
    """
    out = [list(r) for r in results]
    for i in range(len(out) - 1):
        before, after = out[i][2], out[i + 1][2]
        m1 = SPLIT_TAIL.search(before)
        if not m1:
            continue
        m2 = SPLIT_HEAD.match(after)
        if not m2:
            # 形状二：前段「数字+。」、后段以单位开头 —— 单位被切走了，直接接回来
            m3 = TAIL_NUM.search(before)
            mu = UNIT_HEAD.match(after)
            if m3 and mu:
                out[i][2] = before[:m3.start()] + m3.group(1) + mu.group(1)
                out[i + 1][2] = after[1:]
                if hits is not None:
                    hits.append((before, m3.group(1) + mu.group(1)))
            continue
        explicit_dot = bool(m1.group(2)) or after.startswith(".")
        if not explicit_dot:
            continue
        digits, frac, unit = m1.group(1), m2.group(1), m2.group(2)
        merged = before[:m1.start()] + digits + "." + frac + unit
        rest = after[m2.end():]
        if hits is not None:
            hits.append((before, digits + "." + frac + unit))
        out[i][2] = merged
        out[i + 1][2] = rest
    return [tuple(r) for r in out if r[2]]      # 拼完变空的后段直接去掉


def run_segments(cache, samples, rec, args):
    '''切段 + 读缓存 + 补跑 + 汇总。整段在文件锁内执行。'''
    import contextlib as _ctx
    lock = file_lock(cache / "lock") if cache else _ctx.nullcontext()
    with lock:
        plan_file = cache / "plan.json" if cache else None
        if args.no_vad:
            parts = split_fixed(samples, args.window)
        elif plan_file and plan_file.exists():
            parts = [(a, b) for a, b in json.loads(plan_file.read_text(encoding="utf-8"))]
            if not parts:
                parts = split_fixed(samples, args.window)
        else:
            parts = split_by_vad(samples)
            total = len(samples) / SR
            covered = sum(b - a for a, b in parts) if parts else 0.0
            # 覆盖率太低说明 VAD 基本没抓到人声（音乐铺底/极轻的旁白），退回固定窗长更稳
            if not parts or (total > 5 and covered / total < 0.3):
                if not args.quiet:
                    pct = 0 if not total else covered / total * 100
                    print(f"[提示] VAD 只覆盖 {pct:.0f}% 的音频，回退到固定 {args.window:g} 秒切段",
                          file=sys.stderr)
                parts = split_fixed(samples, args.window)
                kept = drop_quiet_windows(samples, parts)
                if len(kept) < len(parts):
                    print(f"[提示] 固定窗里 {len(parts) - len(kept)} 段明显静音，已跳过"
                          f"（{len(kept)}/{len(parts)} 段送识别）", file=sys.stderr)
                parts = kept
            if plan_file:
                write_atomic(plan_file,
                             json.dumps([[round(a, 3), round(b, 3)] for a, b in parts]))

        # 切段一变，按序号存的旧文本就全错位了 —— 用计划指纹判断，变了就作废
        meta_file = cache / "meta.json" if cache else None
        if cache and parts:
            fp = plan_fingerprint(parts)
            old_fp = None
            if meta_file.exists():
                try:
                    old_fp = json.loads(meta_file.read_text(encoding="utf-8")).get("plan")
                except json.JSONDecodeError:
                    old_fp = None
            if old_fp and old_fp != fp:
                (cache / "segments.jsonl").unlink(missing_ok=True)
            write_atomic(meta_file, json.dumps({"plan": fp, "window": args.window,
                                                "vad": not args.no_vad}))

        done = read_jsonl(cache / "segments.jsonl") if cache else {}
        todo = [i for i in range(len(parts)) if i not in done]
        if todo and not args.quiet:
            print(f"[进度] 共 {len(parts)} 段，已缓存 {len(parts) - len(todo)} 段，"
                  f"本次补 {len(todo)} 段", file=sys.stderr)

        if todo:
            cache_handle = open(cache / "segments.jsonl", "a", encoding="utf-8") if cache else None
            try:
                for n, i in enumerate(todo, 1):
                    a, b = parts[i]
                    chunk = samples[int(a * SR):int(b * SR)]
                    text = "" if is_silent(chunk) else rec.text(chunk)
                    if not has_content(text):
                        text = ""
                    row = {"i": i, "a": round(a, 3), "b": round(b, 3), "text": text}
                    done[i] = row
                    if cache_handle:
                        cache_handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                        cache_handle.flush()
                    if not args.quiet:
                        print(f"[进度] {n}/{len(todo)}  {fmt_ts(a)}-{fmt_ts(b)}  {text or '（静音）'}",
                              file=sys.stderr)
            finally:
                if cache_handle:
                    cache_handle.close()

        results = [(done[i]["a"], done[i]["b"], done[i]["text"])
                   for i in sorted(done) if done[i]["text"]]
    # 缓存里存的是原始分段文本，拼接在出口做：旧缓存也能吃到修复
    merged = merge_split_numbers(results)
    if not args.quiet and merged != results:
        n = sum(1 for a, b in zip(results, merged) if a != b)
        print(f"[提示] 数字被切段，已拼回 {n // 2 if n else 0} 处", file=sys.stderr)
    return merged


def main(argv=None):
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("input", nargs="?")
    p.add_argument("--lang", default="zh",
                   choices=["zh", "en", "ja", "ko", "yue", "auto"])
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--wav", help="把 16k 单声道 wav 另存到这个路径")
    p.add_argument("--wav-only", nargs=2, metavar=("INPUT", "OUT"),
                   help="只转 wav，不识别")
    p.add_argument("--segments", action="store_true", help="按人声分段并打印时间轴")
    p.add_argument("--srt", help="导出 SRT 到该路径（隐含 --segments）")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--no-vad", action="store_true", help="不用 VAD，固定窗长切段")
    p.add_argument("--window", type=float, default=4.0, help="固定切段窗长（秒）")
    p.add_argument("--no-cache", action="store_true", help="不用也不写缓存")
    p.add_argument("--fresh", action="store_true", help="忽略已有缓存，重新识别")
    p.add_argument("--quiet", action="store_true", help="不打印进度")
    args = p.parse_args(argv)

    if args.wav_only:
        src, out = args.wav_only
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        os.replace(ensure_wav(src, None), out)
        print(out)
        return 0
    if not args.input:
        p.print_help()
        return 1

    cache = None if args.no_cache else cache_dir(args.input, args.lang, not args.no_vad)
    if cache and args.fresh:
        for f in ("segments.jsonl", "whole.txt", "plan.json"):
            (cache / f).unlink(missing_ok=True)

    wav = ensure_wav(args.input, cache)
    if args.wav:
        shutil.copyfile(wav, args.wav)

    need_segments = args.segments or args.srt or args.json
    _, samples = read_wav(wav)
    rec = Recognizer(args.lang, args.threads)

    if not need_segments:
        cached = cache / "whole.txt" if cache else None
        if cached and cached.exists():
            print(cached.read_text(encoding="utf-8").strip() or "(没有识别到人声)")
            return 0
        # 整段几乎没声音时模型会硬编出字，先判静音
        text = "" if is_silent(samples) else rec.text(samples)
        # 纯音调/噪声上模型也会硬编出一两个字（实测正弦波出过「我。」）：
        # 短到可疑的，再用 VAD 核一遍有没有真正的语音段
        if text and looks_short(text) and not vad_has_speech(samples):
            text = ""
        out = text if has_content(text) else "(没有识别到人声)"
        if cached:
            write_atomic(cached, out)
        print(out)
        return 0

    results = run_segments(cache, samples, rec, args)
    if not results:
        print("[]" if args.json else "(没有识别到人声)")
        return 0

    if args.json:
        print(json.dumps([{"start": round(a, 2), "end": round(b, 2), "text": t}
                          for a, b, t in results], ensure_ascii=False, indent=2))
    else:
        for a, b, t in results:
            print(f"{fmt_ts(a)}-{fmt_ts(b)}  {t}")
    if args.srt:
        write_srt(args.srt, results)
        print(f"SRT: {args.srt}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
