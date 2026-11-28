#!/usr/bin/env python3
"""本地节拍/速度分析（只依赖 numpy + ffmpeg）。

用法:
    python3 beat.py audio.mp4 [--json]

输出 BPM、拍点时间、频谱通量曲线摘要。不联网、不调模型。
"""
import json
import subprocess
import sys

import numpy as np

SR = 22050
FRAME = 1024
HOP = 256


def load_audio(path, sr=SR):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
           "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def onset_envelope(y, sr=SR, frame=FRAME, hop=HOP):
    if len(y) < frame:
        y = np.pad(y, (0, frame - len(y)))
    n = 1 + (len(y) - frame) // hop
    win = np.hanning(frame).astype(np.float32)
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    frames = y[idx] * win
    mag = np.abs(np.fft.rfft(frames, axis=1)).astype(np.float32)
    logmag = np.log1p(mag * 10.0)
    # 只取 30Hz~8kHz 的有效频段，压低低频轰鸣和高频噪声
    freqs = np.fft.rfftfreq(frame, 1 / sr)
    band = (freqs >= 30) & (freqs <= 8000)
    logmag = logmag[:, band]
    flux = np.maximum(0.0, np.diff(logmag, axis=0)).sum(axis=1)
    flux = np.concatenate([[0.0], flux])
    # 局部去均值 + 归一化
    k = 16
    pad = np.pad(flux, (k, k), mode="edge")
    local_mean = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
    env = np.maximum(0.0, flux - local_mean * 0.9)
    std = env.std() or 1.0
    return env / std


def tempo_estimate(env, sr=SR, hop=HOP):
    x = env - env.mean()
    ac = np.correlate(x, x, mode="full")[len(x) - 1:]
    ac = ac / (ac[0] or 1.0)
    fps = sr / hop
    min_lag = int(fps * 60 / 200)   # 200 BPM
    max_lag = int(fps * 60 / 40)    # 40 BPM
    max_lag = min(max_lag, len(ac) - 1)
    lags = np.arange(min_lag, max_lag + 1)
    bpm = 60.0 * fps / lags
    # 对数正态先验，偏好 90~140，抑制倍频/半频错误
    prior = np.exp(-0.5 * (np.log2(bpm / 120.0) / 0.9) ** 2)
    score = ac[lags] * prior
    best = np.argmax(score)
    b = bpm[best]
    conf = float(score[best])
    # 检查半频/倍频是否明显更强
    return float(b), lags, ac, conf


def track_beats(env, bpm, sr=SR, hop=HOP):
    fps = sr / hop
    period = 60.0 * fps / bpm
    n = len(env)
    # 取局部峰值
    peaks = [i for i in range(1, n - 1)
             if env[i] > env[i - 1] and env[i] >= env[i + 1] and env[i] > 0.3]
    if not peaks:
        return []
    tight = 0.5
    score = np.full(n, -1e9)
    back = np.full(n, -1)
    for p in peaks:
        lo = int(p - 2 * period)
        hi = int(p - period / 2)
        best_s, best_j = 0.0, -1
        for j in range(max(0, lo), min(n, hi + 1)):
            if score[j] > best_s:
                best_s, best_j = score[j], j
        pen = -tight * (np.log((p - best_j) / period) ** 2) if best_j >= 0 else 0.0
        score[p] = env[p] + (best_s + pen if best_j >= 0 else 0.0)
        back[p] = best_j
    p = int(np.argmax(score))
    beats = []
    while p >= 0:
        beats.append(p)
        p = back[p]
    beats.reverse()
    return [round(float(b) * hop / sr, 3) for b in beats]


def analyze(path):
    y = load_audio(path)
    dur = len(y) / SR
    env = onset_envelope(y)
    bpm, lags, ac, conf = tempo_estimate(env)
    bpm2, bpm3 = bpm * 2, bpm / 2
    beats = track_beats(env, bpm)
    if len(beats) >= 4:
        d = np.diff(beats)
        cv = float(np.std(d) / (np.mean(d) or 1e-9))
    else:
        cv = None
    return {
        "duration_s": round(dur, 2),
        "bpm": round(bpm, 1),
        "bpm_half": round(bpm3, 1),
        "bpm_double": round(bpm2, 1),
        "confidence": round(conf, 3),
        "beat_count": len(beats),
        "beat_interval_cv": None if cv is None else round(cv, 3),
        "beats": beats[:80],
        "onset_rate_per_s": round(float((env > 0.8).sum()) / dur, 2),
        "silence_ratio": round(float(np.mean(np.abs(y) < 0.001)), 2),
    }


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    res = analyze(args[0])
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"时长 {res['duration_s']}s | BPM≈{res['bpm']} "
              f"(半频 {res['bpm_half']} / 倍频 {res['bpm_double']}) 置信 {res['confidence']}")
        print(f"拍点 {res['beat_count']} 个, 间隔抖动 CV={res['beat_interval_cv']}, "
              f"静音占比 {res['silence_ratio']}")
        print("前 20 拍:", res["beats"][:20])
