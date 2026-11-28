#!/usr/bin/env python3
"""试件 3：频谱图 → PNG。答案是"20 Hz → 20 kHz 对数扫描"这一眼能看出来的形状。

这只是"能不能出图"，不是"图画得准不准"：曲线从左上到右下、低频端有能量，
才算这张图有信息量。图存 out/sweep_spec.png。
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def main() -> int:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    f = "sweep_20_20k.wav"
    x, sr = lab.load_wav(lab.SAMPLES / f)
    out = {"file": f, "sr": sr, "samples": len(x)}

    with lab.timer() as tm:
        fig, ax = plt.subplots(figsize=(8, 3.2), dpi=110)
        # specgram 内部的参数都是默认值，先看默认出什么图，不手工调参
        ax.specgram(x, Fs=sr, NFFT=2048, noverlap=1024, cmap="magma")
        ax.set_yscale("log")
        ax.set_ylim(20, sr / 2)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("Hz")
        ax.set_title("20 Hz → 20 kHz log sweep")
        fig.tight_layout()
        png = OUT / "sweep_spec.png"
        fig.savefig(png)
        plt.close(fig)

    out["png"] = str(png.relative_to(HERE))
    out["png_kib"] = round(png.stat().st_size / 1024, 1)
    out["elapsed_s"] = round(tm.secs, 3)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
