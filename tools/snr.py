#!/usr/bin/env python3
"""信噪比探针：报“人声被掩蔽到什么程度”的数，不做判定。

全片 SNR 用高分位（默认 90）当语音电平、低分位（默认 10）当底噪；
间歇掩蔽（爆炸、间歇音乐）会被全片分位数抹平，所以同时给分窗分布
（窗内 90 分位 - 20 分位，报 p10 / 中位 / p90）。

用法：
  python3 snr.py 片.mp4                # 人类可读
  python3 snr.py 片.mp4 --window 5     # 分窗宽度（默认 5 秒，50% 重叠）
  python3 snr.py 片.mp4 --json         # 一行 JSON
  python3 snr.py --selftest            # 合成已知 SNR 自检（3 个点）

只报数：不给可读度、不判失败、不改 note 的行为。
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 16000
FRAME_MS = 20


def decode(path, sr=SR):
    """ffmpeg 解成 16 kHz 单声道 float32。没有音轨时抛 RuntimeError。"""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le",
         "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True)
    if p.returncode != 0 or not p.stdout:
        msg = p.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(msg[-1] if msg else "解码失败（可能没有音轨）")
    return np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def frame_db(x, sr=SR, ms=FRAME_MS):
    n = int(sr * ms / 1000)
    m = len(x) // n
    if m == 0:
        return np.array([-120.0], dtype=np.float32)
    f = x[:m * n].reshape(m, n)
    rms = np.sqrt((f ** 2).mean(axis=1)) + 1e-9
    return (20 * np.log10(rms)).astype(np.float32)


def full_snr(db, hi=90, lo=10):
    speech = float(np.percentile(db, hi))
    noise = float(np.percentile(db, lo))
    return speech - noise, speech, noise


def window_snr(db, win=5.0, hi=90, lo=20, sr=SR):
    """滑动窗 SNR，窗宽 win 秒、50% 重叠。返回每窗的 SNR 数组。"""
    fps = 1000.0 / FRAME_MS
    n = max(2, int(round(win * fps)))
    hop = max(1, n // 2)
    if len(db) < n:
        # 片子比窗还短：整段当一个窗
        return np.array([np.percentile(db, hi) - np.percentile(db, lo)])
    out = [
        np.percentile(db[i:i + n], hi) - np.percentile(db[i:i + n], lo)
        for i in range(0, len(db) - n + 1, hop)
    ]
    return np.array(out, dtype=np.float32)


def analyze(path, win=5.0, hi=90, lo=10, lo_win=20):
    x = decode(path)
    dur = len(x) / SR
    db = frame_db(x)
    full, speech, noise = full_snr(db, hi, lo)
    w = window_snr(db, win, hi, lo_win)
    return {
        "duration": round(dur, 2),
        "full_snr": round(full, 1),
        "speech_dbfs": round(speech, 1),
        "noise_dbfs": round(noise, 1),
        "window": round(win, 1),
        "window_count": int(len(w)),
        "win_p10": round(float(np.percentile(w, 10)), 1),
        "win_median": round(float(np.median(w)), 1),
        "win_p90": round(float(np.percentile(w, 90)), 1),
        "frames": int(len(db)),
    }


# ---- 自检：合成已知 SNR 的信号，看报数对不对 -------------------------------

def _make_wav(path, points, sr=SR):
    """points: [(snr_db, 秒数)]，每段 = 恒定白噪底 + 占空 60% 的“说话”段。"""
    noise_amp = 0.01                      # ≈ -40 dBFS RMS
    rng = np.random.default_rng(7)
    chunks = []
    for snr_db, secs in points:
        speech_amp = noise_amp * (10 ** (snr_db / 20.0))
        n = int(secs * sr)
        t = np.arange(n) / sr
        base = rng.standard_normal(n) * noise_amp
        gate = ((t % 2.0) < 1.2).astype(np.float32)   # 1.2 s 说 / 0.8 s 停
        speech = rng.standard_normal(n) * speech_amp * gate
        chunks.append(base + speech)
    x = np.concatenate(chunks)
    pcm = np.clip(x * 32767, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(pcm.tobytes())


def selftest():
    ok = True
    with tempfile.TemporaryDirectory() as d:
        for target in (10.0, 20.0):
            p = Path(d) / f"snr{int(target)}.wav"
            _make_wav(p, [(target, 20.0)])
            r = analyze(p, win=5.0)
            got = r["full_snr"]
            err = abs(got - target)
            flag = "OK" if err < 5 else "FAIL"
            ok &= err < 5
            print(f"[{flag}] 合成 {target:.0f} dB → 报 {got:5.1f} dB（全片）"
                  f" 分窗中位 {r['win_median']:5.1f} · p10 {r['win_p10']:5.1f}"
                  f"  误差 {err:.1f} dB")
        # 单调性：20 dB 必须明显高于 10 dB
        p1, p2 = Path(d) / "snr10.wav", Path(d) / "snr20.wav"
        if p1.exists() and p2.exists():
            a, b = analyze(p1)["full_snr"], analyze(p2)["full_snr"]
            mono = b > a + 3
            ok &= mono
            print(f"[{'OK' if mono else 'FAIL'}] 单调：10 dB={a:.1f} < 20 dB={b:.1f}")
    print("自检通过" if ok else "自检失败")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="信噪比探针（只报数，不判失败）")
    ap.add_argument("input", nargs="?")
    ap.add_argument("--window", type=float, default=5.0, help="分窗宽度（秒），默认 5")
    ap.add_argument("--hi", type=float, default=90, help="语音电平分位，默认 90")
    ap.add_argument("--lo", type=float, default=10, help="全片底噪分位，默认 10")
    ap.add_argument("--json", action="store_true", help="一行 JSON")
    ap.add_argument("--selftest", action="store_true", help="合成信号自检")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.input:
        ap.error("需要输入文件（或 --selftest）")
    src = Path(a.input)
    if not src.exists():
        print(f"找不到文件: {src}", file=sys.stderr)
        return 1
    try:
        r = analyze(src, win=a.window, hi=a.hi, lo=a.lo)
    except RuntimeError as e:
        print(f"读不到音频: {e}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
        return 0
    print(f"时长 {r['duration']:.1f} s   全片 SNR={r['full_snr']:5.1f} dB"
          f"（语音 {r['speech_dbfs']:5.1f} / 底噪 {r['noise_dbfs']:5.1f} dBFS）")
    print(f"分窗 {r['window']:.0f} s × {r['window_count']} 个："
          f"p10={r['win_p10']:5.1f}  中位={r['win_median']:5.1f}  p90={r['win_p90']:5.1f} dB")
    print("> 只报数：全片高但分窗低 = 间歇掩蔽；低 SNR 也可能可读（KTV 那类），结论不在这层下。",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
