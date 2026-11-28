#!/usr/bin/env python3
"""试件 1：节拍 / BPM。答案已知（120 BPM，16 拍）。

两种实现放在同一个文件里对比，但**分开测量**：
  1. numpy：能量包络 + 自相关（无第三方算法库）
  2. librosa：beat_track（业界默认）
输出 JSON，方便直接看数字；顺带打印每拍时间点跟答案的偏差。
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab

FILE = "click_120bpm.wav"


def onset_envelope(x: np.ndarray, sr: int, hop: int = 512, win: int = 2048):
    """短时能量的一阶差分（半波整流）。返回 (env, 帧率)。

    帧时间戳取窗口**中心**：只用窗口起点的话，落在窗口末尾的冲击会被提前
    报最多 (win-hop)/sr ≈ 35 ms，节拍点会系统性地整体偏早。
    """
    n_frames = 1 + max(0, (len(x) - win) // hop)
    env = np.empty(n_frames)
    for i in range(n_frames):
        seg = x[i * hop: i * hop + win]
        env[i] = np.sqrt(np.mean(seg * seg) + 1e-12)
    d = np.diff(env, prepend=0.0)   # prepend=0.0 而不是 env[0]：否则第 0 帧的上升沿被吃掉
    d[d < 0] = 0.0
    return d, sr / hop, (np.arange(n_frames) * hop + win / 2) / sr


def bpm_by_autocorr(env: np.ndarray, fps: float, fmin=60, fmax=200):
    """在 60–200 BPM 范围内找自相关峰。

    返回 (bpm, conf, 候选列表)。conf 是「主峰 - 次峰」的相对差；
    4/4 重音会让 60 BPM（半速）跟 120 BPM 几乎一样强，这时 conf 天然低，
    应当输出两个候选而不是硬选一个。
    """
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    ac /= (ac[0] + 1e-12)
    lo, hi = int(fps * 60 / fmax), int(fps * 60 / fmin)
    seg = ac[lo:hi + 1]
    k = int(np.argmax(seg)) + lo
    peak = float(ac[k])
    # 抛物线插值：滞后只有整数分辨率，120 BPM 在 43.07 帧上，硬取 43 就变成 120.19
    y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
    denom = (y0 - 2 * y1 + y2)
    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
    k_f = k + float(np.clip(delta, -0.5, 0.5))
    bpm = 60.0 * fps / k_f
    mask = np.ones_like(ac, dtype=bool)
    mask[max(0, k - 2):k + 3] = False
    mask[:lo] = False
    mask[hi + 1:] = False
    second = float(ac[mask].max()) if mask.any() else 0.0
    conf = (peak - second) / (peak + 1e-12)
    cands = sorted(
        ({"bpm": round(60.0 * fps / lag, 1), "ac": round(float(ac[lag]), 3)}
         for lag in range(lo, hi + 1)
         if abs(lag - k) > 3 and ac[lag] >= peak * 0.85),
        key=lambda c: -c["ac"])[:2]
    return bpm, conf, cands, k_f


def beat_grid(env, times, bpm, thresh_rel=0.25):
    """先找独立的 onset 峰，再用相位网格对齐，最后按网格输出拍点。

    之前是"从 0 开始按周期贪心取窗内最大值"：第一拍落在 0.0 之后，
    下一窗从 0.464 起跳，正好把 0.5 那一拍跨过去，于是系统性少一拍。
    onset 峰必须独立检出，节拍只是把它们对齐到网格。
    """
    thr = env.max() * thresh_rel
    # 两端补 -inf：第 0 帧本身可能就是 onset（素材第一拍就在 0 秒），
    # 用 range(1, n-1) 会把它永久排除，结果就是"总是少一拍"且看不出原因。
    pad = np.r_[-np.inf, env, -np.inf]
    peaks = [i for i in range(len(env))
             if pad[i] <= pad[i + 1] and pad[i + 1] > pad[i + 2] and env[i] >= thr]
    if not peaks:
        return [], {"peaks": 0}
    period = 60.0 / bpm                      # 秒
    best = None
    for p in peaks:
        lag = sum(1 for q in peaks
                  if abs((times[q] - times[p]) / period
                         - round((times[q] - times[p]) / period)) < 0.15)
        key = (lag, env[p])
        if best is None or key > best[0]:
            best = (key, p)
    _, anchor = best
    # 从锚点向两侧延展网格，落在 [0, 末尾] 内的都算
    t0 = times[anchor]
    k_lo = int(np.ceil((-t0) / period))
    k_hi = int(np.floor((times[-1] - t0) / period))
    # 网格点必须有 onset 峰支撑，否则就是往静音里外推（8 秒素材会凭空多出第 16.5 拍）
    grid = []
    for k in range(k_lo, k_hi + 1):
        t = t0 + k * period
        if 0.0 <= t <= times[-1] and any(abs(times[q] - t) < 0.15 * period for q in peaks):
            grid.append(round(t, 3))
    return grid, {"peaks": len(peaks), "period_s": round(period, 4),
                  "anchor_s": round(t0, 3)}


def median_time_err(got: list[float], want: list[float]) -> float:
    """每个检测到的拍，找答案里最近的那一拍，取偏差中位数。"""
    if not got:
        return -1.0
    errs = [min(abs(g - w) for w in want) for g in got]
    return round(float(np.median(errs)), 4)


def interior_count(times: list[float], seconds: float, edge: float = 0.3) -> int:
    """只数内圈的拍。首尾各 0.3 s 是 onset 检测的天然盲区（窗口还没填满），
    拿它当"算法漏检"是把边界效应误判成缺陷。"""
    return sum(1 for t in times if edge <= t <= seconds - edge)


def main() -> int:
    t = lab.truth(FILE)
    x, sr = lab.load_wav(lab.SAMPLES / FILE)
    out = {"file": FILE, "sr": sr, "seconds": round(len(x) / sr, 3)}

    env, fps, times = onset_envelope(x, sr)
    with lab.timer() as tm:
        bpm, conf, cands, lag_f = bpm_by_autocorr(env, fps)
        beats, grid_info = beat_grid(env, times, bpm)
    out["numpy"] = {
        "bpm": round(bpm, 2), "confidence": round(conf, 3),
        "candidates": cands,
        "ambiguous": conf < 0.3,
        "beats": len(beats), "interior_beats": interior_count(beats, out["seconds"]),
        "first_beats": beats[:6],
        "grid": grid_info,
        "lag_frames": round(lag_f, 3),
        "time_err_median_s": median_time_err(beats, t["truth"]["beat_times"]),
        "elapsed_s": round(tm.secs, 3),
        "bpm_verdict": lab.verdict(bpm, t["truth"]["bpm"], 0.02),
        "beat_count_verdict": ("PASS" if interior_count(beats, out["seconds"]) == 15
                               else "FAIL"),
    }

    try:
        import librosa
        with lab.timer() as tm2:
            y, _ = librosa.load(str(lab.SAMPLES / FILE), sr=None, mono=True)
            tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
            tempo = float(np.atleast_1d(tempo)[0])
            bt = [float(v) for v in bt]
        out["librosa"] = {
            "bpm": round(tempo, 2), "beats": len(bt),
            "interior_beats": interior_count(bt, out["seconds"]),
            "first_beats": [round(v, 3) for v in bt[:6]],
            "elapsed_s": round(tm2.secs, 3),
            "bpm_verdict": lab.verdict(tempo, t["truth"]["bpm"], 0.02),
            "beat_count_verdict": ("PASS" if interior_count(bt, out["seconds"]) == 15
                                   else "FAIL"),
        }
    except Exception as e:  # 装不上也要留下证据，不是静默跳过
        out["librosa"] = {"error": f"{type(e).__name__}: {e}"}

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
