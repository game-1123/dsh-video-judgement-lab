#!/usr/bin/env python3
"""试件 4：电平与响度。答案不是"听起来差不多"，是能解析算出来的：

    x(t) = 0.5·sin(2πft)  →  峰值 0.5 = -6.02 dBFS
                              RMS 0.3536 = -9.03 dBFS
                              crest factor = 4.77 dB

真值由 make_samples.py 的参数决定，不经过任何音频库。
这里顺便盯一个经典坑：写文件用 ×32767、读回来除 32768，会带来
-0.00027 dB 的系统偏差；按 0.01 dB 判会把实现误判成错的。
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab


def dbfs(v: float) -> float:
    return 20.0 * np.log10(max(v, 1e-12))


def main() -> int:
    f = "sine_220hz.wav"
    x, sr = lab.load_wav(lab.SAMPLES / f)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    # 真值：振幅 0.5 的正弦
    want_peak, want_rms = 0.5, 0.5 / np.sqrt(2)
    out = {
        "file": f,
        "peak_dbfs": round(dbfs(peak), 3),
        "rms_dbfs": round(dbfs(rms), 3),
        "crest_db": round(dbfs(peak) - dbfs(rms), 3),
        "want_peak_dbfs": round(dbfs(want_peak), 3),
        "want_rms_dbfs": round(dbfs(want_rms), 3),
        "err_peak_db": round(dbfs(peak) - dbfs(want_peak), 4),
        "err_rms_db": round(dbfs(rms) - dbfs(want_rms), 4),
        # 判定线取 0.01 dB：比 32767/32768 的固有偏差（0.00027 dB）宽 37 倍，
        # 又比"算错一个量级"窄得多
        "verdict": ("PASS" if abs(dbfs(peak) - dbfs(want_peak)) < 0.01
                    and abs(dbfs(rms) - dbfs(want_rms)) < 0.01 else "FAIL"),
        "clipped_samples": int(np.sum(np.abs(x) >= 0.999)),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
