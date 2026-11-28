#!/usr/bin/env python3
"""试件 2：基频（音高）。答案已知：220 Hz、440 Hz/1 秒。

重点是第二个样本：1 秒的 440 Hz，窗口给不够会不会把 440 认成 220（差八度）。
基频估计最常见的错不是算不准，是**差一个八度还很有信心**。
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab


def f0_autocorr(x: np.ndarray, sr: int, fmin=60.0, fmax=1200.0,
                frame=4096, hop=2048):
    """逐帧自相关取峰，返回 (中位 f0, 每帧置信度中位)。"""
    lo, hi = int(sr / fmax), int(sr / fmin)
    vals, confs = [], []
    for start in range(0, max(1, len(x) - frame), hop):
        seg = x[start:start + frame]
        if len(seg) < frame:
            break
        seg = seg - seg.mean()
        if np.sqrt(np.mean(seg ** 2)) < 1e-3:
            continue
        ac = np.correlate(seg, seg, mode="full")[frame - 1:]
        ac /= (ac[0] + 1e-12)
        k = lo + int(np.argmax(ac[lo:hi]))
        peak = ac[k]
        # 和 try_beat 里同一个毛病：滞后是整数，220 Hz 在 200.45 帧上，
        # 取 200 就得到 220.5（0.23% 误差）。同一个修正，第二轮也得用。
        y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
        den = y0 - 2 * y1 + y2
        delta = 0.5 * (y0 - y2) / den if abs(den) > 1e-12 else 0.0
        k_f = k + float(np.clip(delta, -0.5, 0.5))
        confs.append(peak)
        vals.append(sr / k_f)
    if not vals:
        return 0.0, 0.0, 0
    return float(np.median(vals)), float(np.median(confs)), len(vals)


def octave_error(f0: float, want: float) -> str:
    r = f0 / want
    for m, name in ((0.5, "-1 oct"), (2.0, "+1 oct"), (1.5, "x1.5")):
        if abs(r - m) < 0.05:
            return name
    return "none"


def main() -> int:
    out = {"cases": []}
    for f in ("sine_220hz.wav", "sine_440hz_1s.wav"):
        t = lab.truth(f)
        x, sr = lab.load_wav(lab.SAMPLES / f)
        want = t["truth"]["f0_hz"]
        with lab.timer() as tm:
            f0, conf, frames = f0_autocorr(x, sr)
        row = {
            "file": f, "want_hz": want,
            "numpy": {"f0_hz": round(f0, 2), "confidence": round(conf, 3),
                      "frames": frames, "elapsed_s": round(tm.secs, 3),
                      "verdict": lab.verdict(f0, want, 0.02),
                      "octave_error": octave_error(f0, want)},
        }
        try:
            import librosa
            with lab.timer() as tm2:
                y, _ = librosa.load(str(lab.SAMPLES / f), sr=None, mono=True)
                f0s = librosa.yin(y, fmin=60, fmax=1200, sr=sr)
            med = float(np.nanmedian(f0s))
            row["librosa_yin"] = {
                "f0_hz": round(med, 2), "elapsed_s": round(tm2.secs, 3),
                "verdict": lab.verdict(med, want, 0.02),
                "octave_error": octave_error(med, want),
            }
        except Exception as e:
            row["librosa_yin"] = {"error": f"{type(e).__name__}: {e}"}
        out["cases"].append(row)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
