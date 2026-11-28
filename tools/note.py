#!/usr/bin/env python3
"""note.py — 把“看”和“听”合成一份观看笔记。

用法:
  python3 note.py 视频.mp4 [--frames N] [--events 2] [--lang zh] [--out 目录]
  不传 --frames：<60 s 的短片按 1 帧/秒（最多 60 帧），其余 6 帧
  python3 note.py 视频.mp4 --ocr        # 顺便把画面里的字读出来（本地 OCR）

抽帧策略（先听再看）:
  基础帧：在 1 秒到 时长-2 之间均匀取 --frames 张
  事件帧：用音频起音强度找出 --events 个“有动静”的时刻（撞击、爆点、音效），
          再补几张，因为均匀采样经常正好躲过最关键的瞬间。
  两类时间会去重（1 秒内只留一张）。

产物（默认写到 ../out/<文件名>/）:
  note.md         基本信息 + 关键帧（带 0.1 秒时间码与“此刻/附近在说”）+ 转写表 + 节拍
                  --ocr 时每帧额外给出「画面文字」，并汇总一张文字表
  subtitle.srt    字幕
  frame_XX.png    关键帧

设计上只做“编排”：抽帧、转写、节拍、读字各自还是 av.sh / transcribe.py / beat.py / OCR。
"""
import argparse
import contextlib
import difflib
try:
    import fcntl
except ImportError:  # 非 Linux 环境就退化成不加锁
    fcntl = None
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

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-print_format", "json",
               "-show_format", "-show_streams", str(path)])
    if out.returncode != 0:
        return {}
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return {}


class OutputLocked(RuntimeError):
    """输出目录已被另一个进程占用。"""


_HELD_LOCKS = []  # 保活即可：进程退出时内核会释放 flock


def acquire_output_lock(directory, timeout=None):
    """同一个输出目录只让一个进程写。

    长任务跑十几分钟，被另一个会话清空或覆盖就是白跑；
    这里用锁文件排队，等不到就明确报错，而不是写出半份笔记。
    """
    if fcntl is None:
        return
    if timeout is None:
        timeout = float(os.environ.get("DSH_NOTE_LOCK_TIMEOUT", 600))
    fh = open(Path(directory) / ".lock", "a+")
    deadline = time.time() + timeout
    while True:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _HELD_LOCKS.append(fh)
            return
        except BlockingIOError:
            if time.time() > deadline:
                fh.close()
                raise OutputLocked(
                    f"输出目录正被另一个进程使用：{directory}（等了 {timeout} 秒）")
            time.sleep(1.0)


def human_dur(sec):
    sec = float(sec or 0)
    m, s = int(sec // 60), int(sec % 60)
    return f"{m} 分 {s} 秒" if m else f"{s} 秒"


# OCR 相关逻辑拆到 avocr.py：引擎、缓存、水印判定都在那边
from numocr import has_numbers, reconcile as _reconcile
from avocr import (classify, disk_load as _ocr_disk_load, set_subcrop as _set_subcrop,
                   disk_save as _ocr_disk_save, ocr_frames, set_why,
                   _norm, _is_handle, _is_edge_badge, _substantive,
                   _as_entry, _is_platform_noise, _has_new_content,
                   _prune_cache)


def stamp(t, precise=False):
    """mm:ss；precise 时保留一位小数。"""
    t = max(0.0, float(t))
    m, s = int(t // 60), t % 60
    return f"{m:02d}:{s:04.1f}" if precise else f"{m:02d}:{int(s):02d}"


def audio_events(src, max_events=2, min_gap=1.5):
    """从音轨里找“起音”最强的几个时刻（撞击/爆点/音效）。

    只用能量差分，够用；不是节拍检测，也不依赖任何模型。
    """
    fd, wav = tempfile.mkstemp(prefix="note_audio_", suffix=".wav")
    import os
    os.close(fd)
    try:
        r = run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src),
                 "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
        if r.returncode != 0:
            return []
        with wave.open(wav) as f:
            sr = f.getframerate()
            data = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
        x = data.astype(np.float32) / 32768.0
    except (OSError, wave.Error):
        return []
    finally:
        try:
            os.unlink(wav)
        except OSError:
            pass

    if len(x) < sr:
        return []
    hop, win = int(sr * 0.02), int(sr * 0.04)
    if len(x) <= win:
        return []
    env = np.array([np.sqrt(np.mean(x[i:i + win] ** 2))
                    for i in range(0, len(x) - win, hop)])
    rise = np.diff(env)
    rise[rise < 0] = 0

    picked = []
    for idx in np.argsort(rise)[::-1]:
        t = idx * hop / sr
        if t < 0.5:
            continue
        if all(abs(t - p) >= min_gap for p in picked):
            picked.append(float(t))
            if len(picked) >= max_events:
                break
    return sorted(picked)


def _same_line(a, b):
    """两串是不是“同一句被读歪了”。

    只差一个字不等于读歪：短句里换一个字往往就是另一句台词
    （「第一句话」→「第二句话」相似度 0.75，但确实是换了）。所以要求：
    互相包含（少读/多读一个字），或者长句且相似度很高。
    """
    if a == b:
        return True
    if a in b or b in a:
        return True
    if min(len(a), len(b)) <= 6:
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.88


def _rewrite_only(prev, cur):
    """cur 里的每一句都能在 prev 里找到近似版本 → 只是 OCR 读歪了，没换台词。"""
    return all(any(_same_line(c, p) for p in prev) for c in cur)


def _thin_changes(changes, cap):
    """长片里的文字变化帧太多时，按等间距抽稀到 cap，首尾都保留。"""
    if not cap or len(changes) <= cap:
        return list(changes)
    idx = sorted({round(i * (len(changes) - 1) / max(1, cap - 1)) for i in range(cap)})
    return [changes[i] for i in idx]


def _text_changed(prev, cur):
    """两帧的 OCR 文字集合，算不算“台词变了”。"""
    if not prev or not cur:
        return False
    sim = len(prev & cur) / len(prev | cur)
    if sim < 0.34:  # 相似度低：要么整套换了，要么只是同一句被读歪
        return not _rewrite_only(prev, cur)
    added = {x for x in cur - prev if _substantive(x)}
    removed = prev - cur
    # 只增不减（气泡叠加）：新字得是真内容，而且不像旧句被读歪
    return bool(added) and sim < 0.75 and _has_new_content(added, removed)


def _fill_retry_texts(texts, samples, empty, pairs, by_time):
    """把重试读到的文字只回填给发起它的那个空样本。

    这里曾经遍历全片平铺的 pairs、只认“时间命中”不认“属于谁”：
    某一帧碰巧读到的字幕会被复制到全片每一个空样本上。
    绿皮书实测导致同一句「说来话长 托尼」在字幕轨里出现 27 次、
    转写表里出现 6 次。回填必须限定 j == i。
    """
    filled = 0
    for i, _orig_t in empty:
        for j, _t, try_t in pairs:
            if j == i and try_t in by_time:
                texts[samples[i][1].name] = by_time[try_t]
                filled += 1
                break
    return filled


DEFAULT_FRAMES = 6
SHORT_CLIP = 60.0          # 短片线：<60 s 按 1 帧/秒，截图类才不会漏元数据


def profile_frames(dur, profile):
    """按载体定帧数（TRIAGE:39）：口播 3–6 帧，画面字 1 帧/秒（上限 30）。"""
    import math
    if dur <= 3:
        return 1
    if profile == "talk":
        return max(3, min(6, math.ceil(dur / 120) + 3))
    if profile == "action":
        return min(30, max(6, int(round(dur * 0.8))))
    return min(30, max(6, int(round(dur))))


def auto_frames(dur, default=DEFAULT_FRAMES):
    """默认帧数按时长自适应：短片 1 帧/秒（6–60 帧），长片维持 6 帧。

    起因：30 s 梗片按 6 帧抽，3.75 s/帧正好跳过截图滚动过程，只看到“是截图”、
    抄不下内容（out/elbow/SUMMARY.md 8 帧 vs 30 帧的差别）。
    """
    if dur <= 0:
        return default
    if dur < SHORT_CLIP:
        return max(default, min(60, int(round(dur))))
    return default


def scan_text_changes(src, interval, max_samples=400, budget_sec=None, force=False,
                       max_points=120):
    """粗扫画面文字，找出“文字变了”的时刻；返回时刻列表。

    OCR 比帧差慢，但比帧差准：像素动画里画面一直在动，纯帧差会被动作淹没。
    """
    if interval <= 0:
        return [], False, []
    probe_info = probe(src)
    dur = float(probe_info.get("format", {}).get("duration") or 0)
    if dur <= 3:
        return [], False, []
    # 默认预算按时长给：短片至少 60 秒，长片按 0.8 倍时长（≈每 1.2 秒一个采样点）
    if budget_sec is None:
        budget_sec = max(60.0, dur * 0.8)
    step = max(interval, dur / max_samples)
    # OCR 约 1.5 秒/帧，按预算再放宽采样间隔，避免长片卡死在这
    if dur / step * 1.5 > budget_sec:
        step = dur * 1.5 / budget_sec
        est = dur / step * 1.5
        print(f"[提示] 扫描预算 {budget_sec:.0f} 秒，采样间隔放宽到 {step:.1f} 秒"
              f"（约 {dur / step:.0f} 个点，预计 {est / 60:.1f} 分钟）",
              file=sys.stderr)
    times = [round(t, 2) for t in np.arange(1, max(1.0, dur - 1), step)]
    if not times:
        return [], False, []
    # 成本护栏：点数超上限就停下，别“只打印不停”（实测每点 seek+OCR 远不止 1.5 s）
    if len(times) > max_points and not force:
        est_sec = len(times) * 2.5
        print(f"[停止] 文字扫描要 {len(times)} 个点，实测约 {len(times) * 2.5 / 60:.0f} 分钟"
              f"（上限 {max_points} 点）。", file=sys.stderr)
        print("       确认要跑就加 --yes；想少花时间就调大 --ocr-scan 的区间。",
              file=sys.stderr)
        sys.exit(4)
    look = run(["sh", str(HERE / "av.sh"), "look", str(src),
                "--times", ",".join(str(t) for t in times)])
    lines = [l for l in look.stdout.splitlines() if l.strip()]
    framedir = lines[0].strip() if lines else ""
    samples = []
    for line in lines[1:]:
        if "\t" not in line:
            continue
        t, path = line.split("\t", 1)
        try:
            samples.append((float(t), Path(path)))
        except ValueError:
            continue
    texts = ocr_frames(samples, with_cy=True) if samples else None
    if framedir:
        shutil.rmtree(framedir, ignore_errors=True)
    if not texts:
        return [], False, []

    # 抽到的时刻可能正好卡在气泡淡入淡出的缝里，读到空：
    # 在 ±0.4 / ±0.8 秒各试一次，哪次先读到就用哪次（只对空样本，代价很小）
    empty = [(i, t) for i, (t, f) in enumerate(samples) if not texts.get(f.name)]
    if empty and len(empty) <= max(3, len(samples) // 2):
        offsets = (0.4, -0.4, 0.8, -0.8)
        pairs = [(i, t, round(t + off, 2)) for i, t in empty for off in offsets
                 if t + off > 0]
        want = [try_t for _, _, try_t in pairs]
        look2 = run(["sh", str(HERE / "av.sh"), "look", str(src),
                     "--times", ",".join(str(t) for t in want)])
        lines2 = [l for l in look2.stdout.splitlines() if l.strip()]
        dir2 = lines2[0].strip() if lines2 else ""
        retry = []
        for line in lines2[1:]:
            if "\t" not in line:
                continue
            t, path = line.split("\t", 1)
            try:
                retry.append((float(t), Path(path)))
            except ValueError:
                continue
        if retry:
            more = ocr_frames(retry, with_cy=True) or {}
            by_time = {}
            for t, f in retry:
                got = more.get(f.name) or []
                if got and t not in by_time:
                    by_time[t] = got
            _fill_retry_texts(texts, samples, empty, pairs, by_time)
        if dir2:
            shutil.rmtree(dir2, ignore_errors=True)
    saw_text = any((texts.get(f.name) or []) for _, f in samples)


    changes, prev, track = [], None, []
    for t, f in samples:
        # got 是 [(文字, cy), ...]：cy 留给“这行是不是底部字幕”的判断
        got = texts.get(f.name, [])
        sig = frozenset(_norm(x) for x, _cy in got)
        if prev is not None and sig and _text_changed(prev, sig):
            if not changes or t - changes[-1] >= 2.0:
                changes.append(t)
        if sig and sig != prev:
            track.append((t, list(got)))
        if sig:
            prev = sig
    return changes, saw_text, track



def _script_ratio(text):
    """返回 (中文字符占比, 拉丁字母占比)。"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    total = cjk + latin
    if not total:
        return 0.0, 0.0
    return cjk / total, latin / total


def lang_from_texts(texts):
    """字幕语言够明确就直接采信；含糊（双语字幕）时返回 None。"""
    if not texts:
        return None, ""
    joined = " ".join(x for v in texts.values() for x in v)
    cjk, latin = _script_ratio(joined)
    if cjk >= 0.8:
        return "zh", f"字幕几乎全中文（{cjk:.0%}）"
    if latin >= 0.8 and cjk <= 0.2:
        return "en", f"字幕几乎无中文（英文 {latin:.0%}）"
    return None, ""


def probe_language(src, seconds=12, windows=3):
    """取几段音频各用 zh / en 试听一遍，谁更像单一语言就选谁。

    开头常是配乐或静场，所以按时长取 10% / 40% / 70% 三段各 12 秒，
    选“语言纯度最高”的那段来定整片语言。
    """
    import tempfile

    def score_slice(start_at):
        fd, wav = tempfile.mkstemp(prefix="probe_", suffix=".wav")
        os.close(fd)
        try:
            r = run(["ffmpeg", "-hide_banner", "-v", "error", "-y",
                     "-ss", f"{start_at:.1f}", "-t", str(seconds), "-i", str(src),
                     "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
            if r.returncode != 0:
                return None
            scores = {}
            for lang in ("zh", "en"):
                out = run([sys.executable, str(HERE / "transcribe.py"), wav,
                           "--lang", lang, "--no-cache"])
                cjk, latin = _script_ratio(out.stdout or "")
                scores[lang] = (cjk - latin) if lang == "zh" else (latin - cjk)
            return scores
        finally:
            try:
                os.unlink(wav)
            except OSError:
                pass

    dur = 0.0
    info = run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                "-show_entries", "stream=duration", "-of", "csv=p=0", str(src)])
    try:
        dur = float((info.stdout or "0").strip().split(",")[0])
    except ValueError:
        dur = 0.0
    fracs = ([0.1, 0.4, 0.7][:windows] if dur > 30 else [0.0])
    best_scores, best_frac = None, 0.0
    for frac in fracs:
        sc = score_slice(max(0.0, dur * frac))
        if sc and (best_scores is None or abs(sc["en"]) > abs(best_scores["en"])):
            best_scores, best_frac = sc, frac
    if best_scores is None:
        return "zh", "探测失败，回退 zh"
    lang = max(best_scores, key=best_scores.get)
    detail = "，".join(f"{k}={v:+.2f}" for k, v in best_scores.items())
    return lang, f"听感打分（{dur * best_frac:.0f}s 处）{detail}"


SUBTITLE_CY_MIN = 0.80          # 横屏：底部 20%
SUBTITLE_CY_MIN_PORTRAIT = 0.68 # 竖屏：字幕常落在 0.70 左右，不能用横屏的线


def _script_pick(lines, lang, bottom_only=False, cy_min=SUBTITLE_CY_MIN):
    """一条字幕可能有中英两句，挑出和 ASR 语种一致的那句。

    lines 可以是 [文字, ...]，也可以是 [(文字, cy), ...]。
    bottom_only=True 时只认画面底部的行：对白片里的店招、路牌、产品包装
    也常被 OCR 读到，但它们在画面中部，不该当成台词覆盖 ASR。
    """
    picked = []
    for item in lines:
        if isinstance(item, (tuple, list)):
            t, cy = item[0], float(item[1])
        else:
            t, cy = item, 0.0
        if bottom_only and cy < cy_min:
            continue
        cjk, latin = _script_ratio(t)
        if lang == "en" and latin >= 0.6:
            picked.append(t)
        elif lang == "zh" and cjk >= 0.5:
            picked.append(t)
    return " / ".join(picked) if picked else None


def looks_like_credits(t, lines, segments, dur):
    """片尾名单判定：**只在最后 10% 且文字够密**时才折叠（END-CREDITS.md）。

    判定链（宁可少折，不静默丢）：
      1. 时间：t 落在最后 10% 时长；
      2. 密度：单帧 OCR ≥8 行，或 ≥80 字（真实片里整面名单常被读成一整行）。
    两条都满足才算名单。

    曾经加过"无 ASR 文本 / 短行占比高"作为替代信号，都被真实素材证伪：
    播完人声后的长段歌词、ASR 只覆盖前半段的片子都会误中，所以只留这两条。
    """
    if not lines:
        return False
    chars = sum(len(x.strip()) for x in lines)
    if len(lines) < 8 and chars < 80:
        return False
    return t >= max(0.0, dur * 0.90)


def merge_subtitles(segments, track, lang, cy_min=SUBTITLE_CY_MIN):
    """字幕优先：有字幕覆盖的段落用字幕文字，没覆盖的才留 ASR 结果。

    分配必须**全局两遍**（不是按段“先严格再放宽”）：
      1) 严格遍：只认 `[start, end)` 内的字幕（半开区间，边界归后一段）；
      2) 放宽遍：只给还没配到的段，用 ±1 s 和**剩余**字幕配。
    否则边界字幕会被前一段先用 ±1 s 抢走，后一段明明能严格命中却只能回退 ASR
    （`out/tools-bugs/SUBTITLE-MERGE.md`）。

    有语音的片子里只让底部字幕覆盖 ASR（中部招牌不是台词）；
    整片无人声（气泡动画）时放宽位置，气泡台词才能补进来。
    """
    if not track:
        return [dict(seg, source="语音") for seg in segments], 0
    has_speech = any(seg.get("text") for seg in segments)
    used = set()
    picked = {}          # 段序号 -> [(字幕序号, 文本)]

    def _grab(lo_off, hi_off):
        """按偏移量扫一遍，返回 {段序号: [(i, 文本)]}，并立刻占用命中的字幕。"""
        got_by_seg = {}
        for idx, seg in enumerate(segments):
            if idx in picked:
                continue
            lo, hi = seg["start"] - lo_off, seg["end"] + hi_off
            picks = []
            for i, (t, texts) in enumerate(track):
                if i in used or not (lo <= t < hi):
                    continue
                got = _script_pick(texts, lang, bottom_only=has_speech, cy_min=cy_min)
                if got:
                    picks.append((i, got))
            if picks:
                used.update(i for i, _ in picks)
                got_by_seg[idx] = picks
        picked.update(got_by_seg)

    _grab(0.0, 0.0)      # 严格遍：整片先把能严格命中的配完
    _grab(1.0, 1.0)      # 放宽遍：只剩没配到的段

    out = []
    for idx, seg in enumerate(segments):
        picks = picked.get(idx)
        if picks:
            merged = list(dict.fromkeys(g for _, g in picks))
            out.append(dict(seg, text=" / ".join(merged), source="字幕"))
        else:
            out.append(dict(seg, source="语音"))
    added = 0
    for i, (t, texts) in enumerate(track):
        if i in used:
            continue
        got = _script_pick(texts, lang, bottom_only=has_speech, cy_min=cy_min)
        if not got:
            continue
        # 只和 ASR 原有段落比，不和自己新补的比——否则后一条字幕会被前一条挡住
        if any(seg["start"] - 1.0 <= t <= seg["end"] + 1.0 for seg in segments):
            continue
        # 跨度封顶：一条字幕撑不起几十秒空白，按 3 秒算更老实
        nxt = track[i + 1][0] if i + 1 < len(track) else t + 3.0
        end = t + 3.0 if nxt - t > 6.0 else nxt
        out.append({"start": t, "end": max(end, t + 1.0), "text": got,
                    "source": "字幕（补充）"})
        added += 1
    out.sort(key=lambda x: x["start"])
    return tidy_segments(out), added


def tidy_segments(segments, min_len=0.5):
    """把段落收干净：不重叠、时长为正、至少 min_len 秒。

    字幕（补充）是按“附近没有 ASR 段”补的，补完仍可能压到后面一段上；
    直接写进字幕表就会看到 04:07–04:10 和 04:09–04:14 这种重叠。
    """
    out = [dict(s) for s in segments if str(s.get("text", "")).strip()]
    out.sort(key=lambda s: (s["start"], s["end"]))
    fixed = []
    for seg in out:
        seg = dict(seg)
        if fixed and seg["start"] < fixed[-1]["end"]:
            # 压前一段的尾巴，但不把它压到 min_len 以下
            fixed[-1]["end"] = max(fixed[-1]["start"] + min_len, seg["start"])
            if seg["start"] < fixed[-1]["end"]:
                seg["start"] = fixed[-1]["end"]
        if seg["end"] - seg["start"] < min_len:
            seg["end"] = seg["start"] + min_len
        fixed.append(seg)
    return fixed


def write_srt(path, segments):
    def ts(sec):
        ms = int(round(max(0.0, sec) * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s2, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s2:02d},{ms:03d}"

    lines = []
    for i, seg in enumerate(segments, 1):
        lines += [str(i), f"{ts(seg['start'])} --> {ts(seg['end'])}",
                  seg["text"].strip(), ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


AUDIO_TIMEOUT = 120


def collect_audio(src, out, dur, has_audio):
    """跑 audio-lab/listen.py，返回要写进 note.md 的行。

    永远返回行：失败也返回「声音块缺失：…」，并把原因打到 stderr。
    没开 --audio 时根本不会调到这里——"没开"和"失败"必须能分开。
    """
    def missing(reason):
        print(f"[audio] 跳过：{reason}", file=sys.stderr)
        return ["## 声音", "", f"声音块缺失：{reason}", ""]

    if not has_audio:
        return missing("这个视频没有音轨")
    listen = HERE.parent / "audio-lab" / "listen.py"
    if not listen.exists():
        return missing(f"找不到 listen.py（{listen}）")

    est = max(3, round(dur * 0.02))   # 实测约 0.015× 实时，留一点余量
    print(f"[audio] 开始，预计约 {est} 秒", file=sys.stderr)
    try:
        r = run([sys.executable, str(listen), str(src),
                 "--name", "audio", "--out", str(out)], timeout=AUDIO_TIMEOUT)
    except subprocess.TimeoutExpired:
        return missing(f"超时（{AUDIO_TIMEOUT} 秒）")
    except Exception as e:                       # 起不来也要留痕
        return missing(f"{type(e).__name__}: {e}")

    if r.returncode != 0:
        tail = (r.stderr or "").strip().splitlines()
        return missing(tail[-1][:160] if tail else f"listen.py 退出码 {r.returncode}")

    try:
        d = json.loads((out / "audio.json").read_text(encoding="utf-8"))
    except Exception as e:
        return missing(f"读不出 audio.json：{type(e).__name__}")

    b = d["band_energy_pct"]
    lines = ["## 声音", "",
             f"- 时长 {human_dur(d['duration_s'])}，采样 {int(d['sr']) // 1000} kHz",
             f"- RMS {d['rms_dbfs']} dBFS；静音（低于 -45 dBFS）"
             f"{d['silence_pct_below_-45db']}%；削波 {d['clipped_pct']}%",
             f"- 频段：低频 <200 Hz {b['low_<200']}% / "
             f"中频 {b['mid_200_2k']}% / 高频 >2 kHz {b['high_>2k']}%",
             ""]
    if d.get("digital_silence"):
        lines += ["整段是数字静音（-240 dBFS），不是「小声」。", ""]
    lines += [f"![声音频谱（0–8 kHz）]({d['spec_png']})", "",
              f"![音量包络（0.1 s RMS）]({d['level_png']})", "",
              "> 频谱只画 0–8 kHz；包络虚线是 -45 dBFS 静音线。", ""]
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--frames", type=int, default=None,
                    help="基础帧张数；不传则按时长自适应（短片 1 帧/秒，其余 6 帧）")
    ap.add_argument("--events", type=int, default=2,
                    help="按声音事件额外补几张关键帧（0 = 不补）")
    ap.add_argument("--lang", default="auto",
                    help="zh / en / auto（默认：先听一小段决定）")
    ap.add_argument("--ocr", action="store_true", help="读画面文字（需要 rapidocr-onnxruntime）")
    ap.add_argument("--why", action="store_true",
                    help="把被清掉的画面文字和原因打到 stderr")
    ap.add_argument("--ocr-scan", type=float, default=0,
                    help="先按 N 秒粗扫一遍文字，文字一变就补一帧（0=不扫）")
    ap.add_argument("--scan-budget", type=float, default=None,
                    help="文字扫描的时间预算（秒），超出就放宽采样间隔")
    ap.add_argument("--max-text-frames", type=int, default=12,
                    help="文字变化帧上限（长片防臃肿；0=不限）")
    ap.add_argument("--yes", action="store_true",
                    help="文字扫描点数超上限（120）时仍继续；默认停下要确认")
    ap.add_argument("--profile", choices=["talk", "text", "action"],
                    help="按载体定帧数：talk 口播 3–6 帧 / text 画面字 1 帧/秒 / action 0.5–1 帧/秒")
    ap.add_argument("--sub-crop", action="store_true",
                    help="字幕带另做一次裁切(0.78–0.98)+放大识别（小字幕更准，慢一倍）")
    ap.add_argument("--no-hear", action="store_true",
                    help="跳过转写（纯 BGM / 无人声片；只出帧 + 画面字 + 节拍）")
    ap.add_argument("--no-numocr", action="store_true",
                    help="不拿画面字校正 ASR 数字（默认开，需要 --ocr）")
    ap.add_argument("--out", help="产物目录，默认 ../out/<文件名>/")
    ap.add_argument("--audio", action="store_true",
                    help="额外生成声音块（频谱 + 电平摘要，需要 ../audio-lab/listen.py）")
    args = ap.parse_args(argv)
    if args.why:
        set_why(True)
        if not args.ocr:
            # 没有 --ocr 就不会有“被清掉的文字”，静默无效最容易让人误判
            print("[提示] --why 只对读字有意义，请配合 --ocr 使用", file=sys.stderr)
    if args.ocr_scan and not args.ocr:
        args.ocr = True
        print("[提示] --ocr-scan 需要读文字，已自动打开 --ocr", file=sys.stderr)

    src = Path(args.input).resolve()
    if not src.exists():
        print(f"找不到文件: {src}", file=sys.stderr)
        return 1

    base = src.stem
    out = Path(args.out) if args.out else (HERE.parent / "out" / base)
    out.mkdir(parents=True, exist_ok=True)
    # 从这一刻起到笔记写完，这个目录归本进程独占；进程退出时内核自动释放
    try:
        acquire_output_lock(out)
    except OutputLocked as e:
        print(f"[错误] {e}", file=sys.stderr)
        return 3

    def fps_text(rate):
        try:
            n, d = str(rate).split("/")
            return f"{float(n) / float(d):.2f} fps"
        except (ValueError, ZeroDivisionError):
            return f"{rate} fps"

    info = probe(src)
    fmt = info.get("format", {})
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    dur = float(fmt.get("duration") or 0)
    if not video or dur <= 0:
        # 解析不出画面/时长，说明文件坏了或不是视频；别假装成功写一份空笔记
        print(f"无法解析成视频：{src}（可能是损坏文件或编码不被支持）", file=sys.stderr)
        return 2

    # 均匀帧 + 声音事件帧
    if args.frames is not None:
        frames = args.frames
    elif args.profile:
        frames = profile_frames(dur, args.profile)
    else:
        frames = auto_frames(dur)
    if args.profile:
        print(f"[载体] {args.profile} 档：抽 {frames} 帧", file=sys.stderr)
    elif args.frames is None and frames != DEFAULT_FRAMES:
        print(f"[提示] 短片 {dur:.1f} s，默认抽 {frames} 帧（约 1 帧/秒）；"
              f"要少抽就传 --frames", file=sys.stderr)
    uniform = []
    if frames > 0 and dur > 3:
        lo, hi = 1.0, max(1.0, dur - 2)
        n = frames
        uniform = [lo + (hi - lo) * (i / (n - 1)) for i in range(n)] if n > 1 else [(lo + hi) / 2]
    elif frames > 0 and dur > 0.5:
        # 太短的片子没有“中间段”可用，直接取中点，别一张帧都不给
        uniform = [dur / 2]
    # 片尾兜底帧：扫描和均匀帧都刻意避开最后两秒（躲片尾二维码），
        # 但梗/字幕有时就出在那儿，单独补一张并标出来
    tail = max(0.5, dur - 0.4) if dur > 1.0 else None
    events = audio_events(src, args.events) if args.events else []
    if args.ocr:
        _ocr_disk_load(src)
        if args.sub_crop:
            _set_subcrop(True)
    text_changes, scan_saw_text, subtitle_track = (
        scan_text_changes(src, args.ocr_scan, budget_sec=args.scan_budget, force=args.yes)
        if args.ocr_scan else ([], False, []))
    if args.max_text_frames and len(text_changes) > args.max_text_frames:
        kept = _thin_changes(text_changes, args.max_text_frames)
        print(f"[提示] 文字变化 {len(text_changes)} 处，均匀取 {len(kept)} 帧"
              f"（--max-text-frames {args.max_text_frames}）", file=sys.stderr)
        text_changes = kept
    # 末帧之前才抽得到画面：按帧率算一条安全线，越过的时刻直接丢
    try:
        _n, _d = str(video.get("r_frame_rate", "25/1")).split("/")
        _fps = float(_n) / float(_d) or 25.0
    except (ValueError, ZeroDivisionError):
        _fps = 25.0
    last_ok = max(0.4, dur - 0.6 / _fps)

    # 优先级：台词变化 > 片尾兜底 > 声音事件 > 均匀帧；同一条 0.8 秒内不重复取
    # 每一帧都记下“是谁带来的”，统计时才能加得对
    groups = [("文字变化", sorted(set(text_changes)))]
    if tail is not None:
        groups.append(("片尾", [tail]))
    groups += [("声音事件", sorted(set(events))), ("均匀", sorted(uniform))]
    origin = {}
    times = []
    for label, ts in groups:
        for t in ts:
            if not (0 < t <= last_ok):
                continue
            if all(abs(t - p) > 0.8 for p in times):
                key = round(t, 2)
                times.append(key)
                origin[key] = label
    times.sort()
    event_set = {round(t, 1) for t in events}
    change_set = {round(t, 1) for t in text_changes}

    # 1) 抽帧：av.sh 输出「目录」+ 每行「时间<TAB>路径」
    look = run(["sh", str(HERE / "av.sh"), "look", str(src),
                "--times", ",".join(str(t) for t in times)])
    lines = [l for l in look.stdout.splitlines() if l.strip()]
    framedir = lines[0].strip() if lines else ""
    frames = []
    for line in lines[1:]:
        if "\t" not in line:
            continue
        t, path = line.split("\t", 1)
        try:
            frames.append((float(t), Path(path)))
        except ValueError:
            continue

    if frames:
        for old in out.glob("frame_*.png"):
            old.unlink(missing_ok=True)
        for _, f in frames:
            subprocess.run(["cp", str(f), str(out / f.name)], check=False)
        # 复制失败的帧（源文件不存在）不参与后续：宁可少一张，也别让 OCR 崩
        missing = [f.name for _, f in frames if not (out / f.name).exists()]
        if missing:
            print(f"[提示] 有 {len(missing)} 帧没取到，已跳过：{', '.join(missing)}",
                  file=sys.stderr)
            frames = [(t, f) for t, f in frames if (out / f.name).exists()]
    if framedir:
        shutil.rmtree(framedir, ignore_errors=True)  # 临时帧别堆在 /tmp

    # 1.5) 读画面文字（可选，本地 OCR）。用复制到 out/ 的那份：临时目录已删
    texts = None
    if args.ocr and frames:
        if args.ocr_scan and not scan_saw_text:
            # 扫描范围避开片尾，最后才蹦出来的字会漏；片尾帧单独补读一遍
            tail_frames = [(t, out / f.name) for t, f in frames
                           if tail is not None and abs(t - tail) <= 0.6]
            if tail_frames:
                texts = ocr_frames(tail_frames)
                _ocr_disk_save()
            else:
                print("[提示] 扫描没发现画面文字，跳过逐帧读字", file=sys.stderr)
        else:
            texts = ocr_frames([(t, out / f.name) for t, f in frames])
            _ocr_disk_save()

    # 片尾帧和上一帧文字一模一样时（典型：B 站片尾卡），它没带来新信息，去掉
    if texts and tail is not None:
        for t, f in list(frames):
            if abs(t - tail) > 0.6:
                continue
            before = [g for tt, g in frames if tt < t]
            if before and texts.get(f.name) == texts.get(before[-1].name):
                (out / f.name).unlink(missing_ok=True)
                frames = [(tt, ff) for tt, ff in frames if ff.name != f.name]

    # 2) 语言：auto 时先看字幕语言，字幕含糊就听一小段
    lang = args.lang
    if lang == "auto":
        lang, why = lang_from_texts(texts)
        if not lang:
            lang, why = probe_language(src)
        print(f"[语言] 用 {lang}（{why}）", file=sys.stderr)

    # 2) 转写（没有音轨就跳过：跑 ASR 只会得到一句误导性的“没有识别到人声”）
    segments = []
    tr = None
    if has_audio and not args.no_hear:
        tr = run([sys.executable, str(HERE / "transcribe.py"), str(src),
                  "--lang", lang, "--json", "--srt", str(out / "subtitle.srt"),
                  "--quiet"])
    if args.no_hear and has_audio:
        print("[转写] --no-hear：跳过（纯 BGM / 无人声片）", file=sys.stderr)
    if tr is not None and tr.returncode == 0 and tr.stdout.strip().startswith("["):
        try:
            segments = json.loads(tr.stdout)
        except json.JSONDecodeError:
            segments = []

    # 2.5) 字幕优先：用 OCR 字幕校正/补齐 ASR
    cy_min = (SUBTITLE_CY_MIN_PORTRAIT
              if int(video.get("height") or 0) > int(video.get("width") or 0)
              else SUBTITLE_CY_MIN)
    segments, sub_added = merge_subtitles(segments, subtitle_track, lang, cy_min=cy_min)
    if subtitle_track:
        from_sub = sum(1 for x in segments if str(x.get("source", "")).startswith("字幕"))
        print(f"[字幕] 共 {len(subtitle_track)} 条字幕，采用 {from_sub} 段"
              f"（补充 {sub_added}）", file=sys.stderr)
        write_srt(out / "subtitle.srt", segments)

    # 2.6) 数字校正：只碰「数字密集段」，用同一时刻画面上的数（BACKLOG #8）
    num_fixes = []
    if args.ocr and not args.no_numocr and segments:
        def _lines_at(t0, tol=3.0):
            cand = [(abs(t - t0), (texts or {}).get(f.name) or []) for t, f in frames]
            cand = [x for x in cand if x[0] <= tol]
            return min(cand)[1] if cand else None

        dense = [x for x in segments if has_numbers(x.get("text", ""))]
        # 段附近没有已读过的帧时，补抽一帧再读（只对数字段，最多 8 帧）
        missing = [x for x in dense if _lines_at((x["start"] + x["end"]) / 2) is None]
        budget = 8
        if missing and budget:
            times = [round((x["start"] + x["end"]) / 2, 2) for x in missing[:budget]]
            look = run(["sh", str(HERE / "av.sh"), "look", str(src),
                        "--times", ",".join(str(t) for t in times)])
            samples = []
            for line in (look.stdout or "").splitlines()[1:]:
                if "\t" in line:
                    t, path = line.split("\t", 1)
                    try:
                        samples.append((float(t), Path(path)))
                    except ValueError:
                        pass
            if samples:
                extra = ocr_frames(samples) or {}
                _ocr_disk_save()
                if texts is None:
                    texts = {}
                # 补读的帧来自临时目录，文件名（frame_00.png…）会和 out/ 里的基础帧撞名，
                # 直接按 name 写 texts 会互相覆盖 → 先拷成 out/ 里的唯一名字再记账
                for i, (t, path) in enumerate(samples):
                    dst = out / f"num_{i:02d}.png"
                    try:
                        shutil.copyfile(path, dst)
                    except OSError:
                        continue
                    frames.append((t, dst))
                    texts[dst.name] = extra.get(path.name) or []
                print(f"[数字] 数字密集段补读 {len(samples)} 帧画面字", file=sys.stderr)
        for seg in dense:
            lines = _lines_at((seg["start"] + seg["end"]) / 2)
            if not lines:
                continue
            new_text, changes = _reconcile(seg.get("text", ""), lines)
            if changes:
                seg["text"] = new_text
                num_fixes.append((seg.get("start"), changes))
        if num_fixes:
            n = sum(len(c) for _t, c in num_fixes)
            detail = "；".join(f"{o}→{v}" for _t, c in num_fixes for o, v in c)
            print(f"[数字] 画面字校正 {n} 处：{detail}", file=sys.stderr)
            write_srt(out / "subtitle.srt", segments)

    # 3) 节拍（5 秒以下算不出可信速度，直接跳过）
    beat_txt = ""
    if has_audio and dur >= 5:
        b = run([sys.executable, str(HERE / "beat.py"), str(src)])
        if b.returncode == 0 and b.stdout.strip():
            line = b.stdout.strip().splitlines()[0]
            # 置信度低于 0.3 基本就是“没有稳定节拍”（对白、氛围铺底、噪声）。
            # 以前照样把 BPM≈143.6 写进笔记，读者会当成真的节奏；如实说没有。
            m = re.search(r"置信\s*([0-9.]+)", line)
            conf = float(m.group(1)) if m else 1.0
            beat_txt = line if conf >= 0.3 else f"没有稳定节拍（置信度仅 {conf:.2f}）"

    # 3.5) 片尾名单：折叠成一行，原始 OCR 另存（END-CREDITS.md）
    credits = set()
    if texts and frames:
        for t, f in frames:
            if looks_like_credits(t, texts.get(f.name) or [], segments, dur):
                credits.add(f.name)
        if credits:
            dump = []
            for t, f in sorted(frames):
                if f.name in credits:
                    dump.append(f"# {t:.1f}s")
                    dump.extend(f"  {x}" for x in (texts.get(f.name) or []))
            (out / "ocr-credits.txt").write_text("\n".join(dump) + "\n", encoding="utf-8")
            print(f"[提示] 片尾名单 {len(credits)} 帧已折叠（原文见 ocr-credits.txt）",
                  file=sys.stderr)

    # 4) 写笔记
    lines_out = [f"# 观看笔记：{src.name}", ""]
    lines_out += ["## 基本信息", "",
                  f"- 时长：{human_dur(dur)}",
                  f"- 画面：{video.get('width')}×{video.get('height')}，"
                  f"{video.get('codec_name', '未知')}，"
                  f"{fps_text(video.get('r_frame_rate', '?'))}",
                  f"- 文件：`{src}`",
                  "- 关键帧：" + str(len(frames)) + " 张（"
                  + " · ".join(f"{k} {v}" for k, v in
                               sorted(__import__("collections").Counter(
                                   origin.get(round(t, 2), "其他") for t, _f in frames).items(),
                                      key=lambda kv: -kv[1]))
                  + "）",
                  ""]

    if beat_txt:
        lines_out += ["## 音频节奏", "", f"`{beat_txt}`", ""]

    if args.audio:
        lines_out += collect_audio(src, out, dur, has_audio)

    lines_out += ["## 关键帧与事件锚点", ""]
    if frames:
        for t, f in frames:
            head = stamp(t, precise=True)
            if round(t, 1) in event_set:
                head += "（按声音事件补的帧）"
            elif round(t, 1) in change_set:
                head += "（按台词变化补的帧）"
            elif tail is not None and abs(t - tail) <= 0.6:
                head += "（片尾兜底帧）"
            lines_out.append(f"### {head}")
            lines_out.append(f"![{f.stem}]({f.name})")

            inside = next((s for s in segments if s["start"] <= t <= s["end"]), None)
            if inside:
                lines_out.append(f"> 此刻在说：{inside['text']}")
            else:
                near = min(segments, key=lambda s: min(abs(t - s["start"]), abs(t - s["end"])),
                           default=None)
                if near is not None:
                    gap = min(abs(t - near["start"]), abs(t - near["end"]))
                    if gap <= 1.5:
                        lines_out.append(
                            f"> 附近在说（相差 {gap:.1f} 秒）：{near['text']}")
                    else:
                        lines_out.append(f"> 附近没有台词（最近一句在 {gap:.1f} 秒外）")
                elif not has_audio:
                    lines_out.append("> 此视频没有音轨")
                else:
                    lines_out.append("> 这段音频没有识别到人声")
            got = (texts or {}).get(f.name) or []
            if got and f.name in credits:
                lines_out.append(f"> 画面文字：片尾名单（{len(got)} 行，略）")
            elif got:
                lines_out.append("> 画面文字：" + " / ".join(f"「{x}」" for x in got))
            lines_out.append("")
    else:
        lines_out += ["（抽帧失败）", ""]

    if texts:
        lines_out += ["## 画面文字", ""]
        merged = {}
        for t, f in frames:
            got = texts.get(f.name) or []
            if got and f.name in credits:
                continue          # 片尾名单不逐帧刷表，下面折成一行
            if got:
                merged.setdefault(round(t, 1), []).extend(got)
        rows = [(t, " / ".join(v)) for t, v in sorted(merged.items())]
        if rows:
            lines_out += ["| 时间 | 文字 |", "| --- | --- |"]
            last = None
            for t, x in rows:
                if x == last:  # 相邻重复就别刷屏了
                    continue
                lines_out.append(f"| {stamp(t, precise=True)} | {x} |")
                last = x
        else:
            lines_out.append("（这些帧里没读到文字）")
        if credits:
            n = sum(len(texts.get(f.name) or []) for _, f in frames if f.name in credits)
            lines_out.append(f"| 片尾 | 片尾名单（{n} 行，略；原始 OCR 见 `ocr-credits.txt`） |")
        lines_out += ["", "> 由本机 OCR 读取，字体花哨或背景复杂时可能认错。", ""]

    lines_out += ["## 转写", ""]
    if segments:
        lines_out += ["| 时间 | 来源 | 内容 |", "| --- | --- | --- |"]
        for s in segments:
            a, b = stamp(s["start"]), stamp(s["end"])
            if a == b:  # 不足 1 秒的段别显示成「07:36–07:36」
                b = stamp(int(s["end"]) + 1)
            lines_out.append(f"| {a}–{b} | "
                             f"{s.get('source', '语音')} | {s['text']} |")
        n_sub = sum(1 for x in segments if str(x.get("source", "")).startswith("字幕"))
        notes = []
        if n_sub:
            notes.append(f"其中 {n_sub} 段来自画面字幕（比语音识别准，专有名词尤其明显）")
        notes.append("语音识别部分由本机模型生成，方言/噪声下可能有错字，引用前先核对")
        lines_out += ["", f"共 {len(segments)} 段。" + (notes[0] + "。" if n_sub else ""),
                      "", f"> {notes[-1]}。"]
    elif not has_audio:
        lines_out += ["（此视频没有音轨，无转写）", ""]
    else:
        lines_out += ["（没有识别到人声，或转写失败）", ""]

    (out / "note.md").write_text("\n".join(lines_out), encoding="utf-8")
    print(out)
    print(out / "note.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
