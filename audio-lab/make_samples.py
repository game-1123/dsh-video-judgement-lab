#!/usr/bin/env python3
"""合成基准素材：每个样本自带已知答案，答案写进 samples/manifest.json。

只用 numpy + 标准库 wave，不依赖任何音频库——素材生成本身不该成为变量。
用法：python3 make_samples.py
"""
import json
import wave
from pathlib import Path

import numpy as np

SR = 44100
HERE = Path(__file__).resolve().parent
OUT = HERE / "samples"


def write_wav(path: Path, x: np.ndarray, sr: int = SR) -> None:
    """单声道 16-bit PCM。x 归一化到 [-1, 1]。"""
    x = np.clip(x, -1.0, 1.0)
    pcm = (x * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def click_train(bpm: float, seconds: float, sr: int = SR,
                beats_per_bar: int = 4) -> tuple[np.ndarray, list[int]]:
    """节拍器：每拍一个 1 kHz 短促点击，每小节第一拍加重。"""
    n = int(seconds * sr)
    y = np.zeros(n, dtype=np.float64)
    period = 60.0 / bpm
    pos = 0.0
    idx = 0
    beats = []
    while pos < seconds:
        t = int(pos * sr)
        dur = int(0.03 * sr)                      # 30 ms
        env = np.exp(-np.linspace(0, 8, dur))     # 急衰减，onset 锋利
        amp = 1.0 if idx % beats_per_bar == 0 else 0.45
        seg = amp * env * np.sin(2 * np.pi * 1000 * np.arange(dur) / sr)
        end = min(t + dur, n)
        y[t:end] += seg[: end - t]
        beats.append(round(pos, 4))
        idx += 1
        pos += period
    return y * 0.8, beats


def tone(freq: float, seconds: float, sr: int = SR) -> np.ndarray:
    t = np.arange(int(seconds * sr)) / sr
    return 0.5 * np.sin(2 * np.pi * freq * t)


def log_sweep(f0: float, f1: float, seconds: float, sr: int = SR) -> np.ndarray:
    """对数扫频，20 Hz → 20 kHz，用来检验频谱图覆盖到哪。"""
    n = int(seconds * sr)
    t = np.arange(n) / sr
    T = seconds
    k = np.log(f1 / f0) / T
    phase = 2 * np.pi * f0 * (np.exp(k * t) - 1) / k
    env = np.minimum(1.0, np.minimum(t / 0.05, (T - t) / 0.05))
    return 0.6 * env * np.sin(phase)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"sr": SR, "samples": []}

    y, beats = click_train(120.0, 8.0)
    write_wav(OUT / "click_120bpm.wav", y)
    manifest["samples"].append({
        "file": "click_120bpm.wav",
        "kind": "beat",
        "seconds": 8.0,
        "truth": {"bpm": 120.0, "beats": len(beats), "beat_times": beats,
                  "beats_per_bar": 4},
        "why": "验证 BPM 与 beat 时间点：答案是自己算的，不是听出来的",
    })

    y = tone(220.0, 3.0)
    write_wav(OUT / "sine_220hz.wav", y)
    manifest["samples"].append({
        "file": "sine_220hz.wav",
        "kind": "pitch",
        "seconds": 3.0,
        "truth": {"f0_hz": 220.0},
        "why": "验证基频估计：纯正弦没有倍频歧义，估错就是算法问题",
    })

    y = tone(440.0, 1.0)
    write_wav(OUT / "sine_440hz_1s.wav", y)
    manifest["samples"].append({
        "file": "sine_440hz_1s.wav",
        "kind": "pitch",
        "seconds": 1.0,
        "truth": {"f0_hz": 440.0},
        "why": "短样本：验证窗口长度不足时会不会瞎猜",
    })

    y = log_sweep(20.0, 20000.0, 10.0)
    write_wav(OUT / "sweep_20_20k.wav", y)
    manifest["samples"].append({
        "file": "sweep_20_20k.wav",
        "kind": "spectrum",
        "seconds": 10.0,
        "truth": {"f_start": 20.0, "f_end": 20000.0, "log": True},
        "why": "验证频谱图：从图上一眼能看出频率是否随时间指数上升",
    })

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for p in sorted(OUT.glob("*.wav")):
        print(f"{p.name:22s} {p.stat().st_size/1024:8.1f} KiB")


if __name__ == "__main__":
    main()
