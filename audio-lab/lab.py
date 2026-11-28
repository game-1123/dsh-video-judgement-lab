"""试件共用的小工具：读 wav、读答案、记实测。

刻意不用 soundfile：先证明"纯标准库能不能读"，装上库之后才谈换轮子。
"""
import json
import time
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"


def load_wav(path: Path) -> tuple[np.ndarray, int]:
    """返回 (float64 [-1,1] 单声道, sr)。优先 soundfile，失败回落标准库。"""
    try:
        import soundfile as sf
        x, sr = sf.read(str(path), dtype="float64", always_2d=True)
        return x.mean(axis=1), sr
    except Exception:
        with wave.open(str(path), "rb") as w:
            sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
            raw = w.readframes(n)
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
        return x.reshape(-1, ch).mean(axis=1), sr


def truth(file: str) -> dict:
    m = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))
    for s in m["samples"]:
        if s["file"] == file:
            return s
    raise KeyError(file)


class timer:
    """with timer() as t: ...  → t.secs"""

    def __enter__(self):
        self._t0 = time.perf_counter()
        self.secs = 0.0
        return self

    def __exit__(self, *a):
        self.secs = time.perf_counter() - self._t0
        return False


def verdict(got: float, want: float, tol_rel: float) -> str:
    err = abs(got - want) / abs(want)
    return "PASS" if err <= tol_rel else f"FAIL({err*100:.2f}%)"
