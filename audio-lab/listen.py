#!/usr/bin/env python3
"""真实素材：电平、静音占比、频段分布、整段频谱图。

合成基准只证明公式对；这里回答"真片子上能不能出可判读的结果"。
输入任意 wav/mp4（ffmpeg 抽音轨），输出 JSON + 两张 PNG：

    out/<名字>_spec.png    整段频谱（0–8 kHz，看对白/音乐/静音的分布）
    out/<名字>_level.png   0.1 秒 RMS 包络 + 静音线
    out/<名字>.json        汇总数字

只做"看见/量到"，不判断"好不好听"。内存按块算，不整段做 STFT。
"""
import argparse
import json
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def dbfs(v):
    return 20.0 * np.log10(max(float(v), 1e-12))


def ensure_wav(src: Path, tmpdir: Path) -> Path:
    if src.suffix.lower() == ".wav":
        return src
    dst = tmpdir / "audio.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src),
         "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(dst)],
        check=True)
    return dst


def frame_rms(x: np.ndarray, sr: int, hop_s: float = 0.1) -> tuple[np.ndarray, np.ndarray]:
    hop = max(1, int(sr * hop_s))
    n = len(x) // hop
    if n == 0:
        return np.zeros(1), np.zeros(1)
    z = x[:n * hop].reshape(n, hop).astype(np.float64)
    rms = np.sqrt(np.mean(z ** 2, axis=1))
    t = (np.arange(n) + 0.5) * hop_s
    return t, rms


def spectrogram(x: np.ndarray, sr: int, nfft: int = 4096):
    """按 nfft 一窗、无重叠，返回 (dB 矩阵, 帧中心时间)。只保留单边谱。"""
    hop = nfft
    n = (len(x) - nfft) // hop + 1
    if n <= 0:
        return np.zeros((nfft // 2 + 1, 1), dtype=np.float32), np.zeros(1)
    win = np.hanning(nfft).astype(np.float32)
    S = np.empty((nfft // 2 + 1, n), dtype=np.float32)
    for i in range(n):
        seg = x[i * hop:i * hop + nfft] * win
        # 除以 nfft/2：满幅正弦约为 -6 dBFS，色标才有物理意义
        S[:, i] = np.abs(np.fft.rfft(seg)) / (nfft / 2.0)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    times = (np.arange(n) + 0.5) * hop / sr
    return 20.0 * np.log10(S + 1e-9), times, freqs


def run(src: Path, name: str | None = None, out_dir: Path | None = None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # 默认还是 audio-lab/out；接进 tools/ 时由 note.py 传 out/<文件名>/
    out_dir = Path(out_dir).resolve() if out_dir else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    name = name or src.stem
    t0 = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="real_audio_") as td:
        wav = ensure_wav(src, Path(td))
        x, sr = lab.load_wav(wav)
    x = np.asarray(x, dtype=np.float32)
    dur = len(x) / sr

    # 电平与静音：0.1 秒一帧
    t, rms = frame_rms(x, sr, 0.1)
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-9))
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    silence = float(np.mean(rms_db < -45.0) * 100)
    clipped = float(np.mean(np.abs(x) >= 0.999) * 100) if len(x) else 0.0

    # 频谱与频段占比
    S_db, st, freqs = spectrogram(x, sr)
    power = (10.0 ** (S_db / 10.0))
    bands = {"low_<200": (freqs < 200), "mid_200_2k": (freqs >= 200) & (freqs < 2000),
             "high_>2k": (freqs >= 2000)}
    # 数字静音时 FFT 全 0，10^(dB/10) 的 1e-9 底噪会让占比失真；
    # 直接按总能量归一，总能量为 0 就明确写 0。
    total_power = float(power.sum())
    digital_silence = (peak == 0.0)
    if total_power > 0.0 and not digital_silence:
        band_pct = {k: round(float(power[m].sum() / total_power) * 100, 1)
                    for k, m in bands.items()}
    else:
        band_pct = {k: 0.0 for k in bands}

    # 频谱图：只画 0–8 kHz，低于 8 kHz 的部分足够看对白/音乐/静音
    keep = freqs <= 8000
    fig, ax = plt.subplots(figsize=(12, 4), dpi=110)
    # 真实素材的动态范围差很多：用分位数定色阶，固定值会把图冲成一片
    vmax = float(np.percentile(S_db[keep], 99.5))
    vmin = max(vmax - 70.0, float(S_db[keep].min()))
    im = ax.imshow(S_db[keep], origin="lower", aspect="auto",
                   extent=[0, dur, 0, 8000],
                   cmap="magma", vmin=vmin, vmax=vmax)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("Hz")
    ax.set_title(f"{name} · spectrogram (0–8 kHz)")
    fig.colorbar(im, ax=ax, label="dBFS (per-bin)")
    fig.tight_layout()
    spec_png = out_dir / f"{name}_spec.png"
    fig.savefig(spec_png)
    plt.close(fig)

    # 包络图：静音线画出来，方便看"哪里没人说话"
    fig, ax = plt.subplots(figsize=(12, 2.6), dpi=110)
    ax.plot(t, rms_db, linewidth=0.7, color="#3b6ea5")
    ax.axhline(-45, color="#c0392b", linewidth=0.8, linestyle="--", label="-45 dBFS silence")
    ax.set_xlim(0, dur)
    ax.set_ylim(max(-90, float(np.min(rms_db)) - 5), 0)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("RMS dBFS")
    ax.set_title(f"{name} · 0.1 s RMS")
    ax.legend(loc="lower right", fontsize=7)
    fig.tight_layout()
    lvl_png = out_dir / f"{name}_level.png"
    fig.savefig(lvl_png)
    plt.close(fig)

    out = {
        "file": str(src),
        "name": name,
        "sr": sr,
        "duration_s": round(dur, 2),
        "peak_dbfs": round(dbfs(peak), 2),
        "rms_dbfs": round(dbfs(np.sqrt(np.mean(x ** 2))), 2),
        "silence_pct_below_-45db": round(silence, 1),
        "clipped_pct": round(clipped, 3),
        "digital_silence": bool(digital_silence),
        "band_energy_pct": band_pct,
        # 只存文件名：目录由调用方拼。存绝对路径的话，产物一搬家链接就断
        "spec_png": spec_png.name,
        "level_png": lvl_png.name,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }
    (out_dir / f"{name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--name", help="产物名前缀，默认取输入文件名")
    ap.add_argument("--out", help="产物目录，默认 audio-lab/out/")
    a = ap.parse_args()
    return run(Path(a.input).resolve(), a.name, a.out)


if __name__ == "__main__":
    raise SystemExit(main())
