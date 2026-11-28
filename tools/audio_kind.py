#!/usr/bin/env python3
"""音轨性质：这条音轨到底是人声、音乐，还是基本没声（YAMNet / AudioSet）。

**只做文件级保守判断**，不做段级门控——帧级 F1 0.81 不达标（`BACKLOG #7` 评测），
所以宁可报 `unknown` 也不猜。

用法：
  python3 tools/audio_kind.py 片.mp4              # 人类可读
  python3 tools/audio_kind.py 片.mp4 --json       # 一行 JSON
  python3 tools/audio_kind.py 片.mp4 --expect speech   # 不是人声就退出 1

判定（全片聚合，阈值故意偏保守）：
  speech   ：speech_mean ≥0.50 且 speech 帧占比 ≥0.30
  music    ：music_mean ≥0.80 且 speech_mean ≤0.10 且 music 帧占比 ≥0.90
  silent   ：几乎全静音（RMS 中位数 < -55 dBFS）
  unknown  ：其余，一律不猜

实测（13 条夹具，2026-11-24）：纯口播误报 0，音乐召回 0.92，文件级一致 12/13。
模型：`tools/models/yamnet.tflite`（4 MB，YAMNet AudioSet，Apache-2.0）。
依赖：`ai_edge_litert`（pip 安装，见 requirements.txt）。
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODEL = HERE / "models" / "yamnet.tflite"
MUSIC_IDX, SPEECH_IDX = 132, 0
SR = 16000
WIN, HOP = 15600, 7800          # YAMNet 输入 0.975 s，步长 0.4875 s


def decode(path):
    """ffmpeg 解成 16 kHz 单声道 float32；没有音轨抛 RuntimeError。"""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le",
         "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True)
    if p.returncode != 0 or not p.stdout:
        msg = p.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(msg[-1] if msg else "解码失败（可能没有音轨）")
    return np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def analyze(path, model=MODEL):
    from ai_edge_litert.interpreter import Interpreter
    x = decode(path)
    if len(x) < WIN:
        x = np.pad(x, (0, WIN - len(x)))
    it = Interpreter(model_path=str(model))
    it.allocate_tensors()
    inp, out = it.get_input_details()[0], it.get_output_details()[0]
    music, speech = [], []
    for i in range(0, max(1, len(x) - WIN + 1), HOP):
        chunk = x[i:i + WIN].astype(np.float32)
        if len(chunk) < WIN:
            chunk = np.pad(chunk, (0, WIN - len(chunk)))
        it.set_tensor(inp["index"], chunk.reshape(inp["shape"]))
        it.invoke()
        s = it.get_tensor(out["index"])[0]
        music.append(float(s[MUSIC_IDX]))
        speech.append(float(s[SPEECH_IDX]))
    music, speech = np.array(music), np.array(speech)
    rms = float(np.sqrt((x ** 2).mean()) + 1e-12)
    return {
        "duration": round(len(x) / SR, 1),
        "music_mean": round(float(music.mean()), 3),
        "speech_mean": round(float(speech.mean()), 3),
        "music_frac": round(float((music > 0.5).mean()), 2),
        "speech_frac": round(float((speech > 0.5).mean()), 2),
        "rms_dbfs": round(20 * np.log10(rms), 1),
    }


def classify(r):
    if r["rms_dbfs"] < -55:
        return "silent"
    if r["speech_mean"] >= 0.50 and r["speech_frac"] >= 0.30:
        return "speech"
    if r["music_mean"] >= 0.80 and r["speech_mean"] <= 0.10 and r["music_frac"] >= 0.90:
        return "music"
    return "unknown"


def main(argv=None):
    ap = argparse.ArgumentParser(description="音轨性质（只报，不猜）")
    ap.add_argument("input")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--model", default=str(MODEL))
    ap.add_argument("--expect", choices=["speech", "music", "silent"],
                    help="与判定不符则退出 1（unknown 也算不符）")
    a = ap.parse_args(argv)
    src = Path(a.input)
    if not src.exists():
        print(f"找不到文件: {src}", file=sys.stderr)
        return 2
    try:
        r = analyze(src, a.model)
    except RuntimeError as e:
        print(f"读不到音频: {e}", file=sys.stderr)
        return 2
    kind = classify(r)
    r["kind"] = kind
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        print(f"{src.name}：**{kind}**（music {r['music_mean']:.2f}/占 {r['music_frac']:.0%}，"
              f"speech {r['speech_mean']:.2f}/占 {r['speech_frac']:.0%}，RMS {r['rms_dbfs']} dBFS）")
    if a.expect and kind != a.expect:
        print(f"期望 {a.expect}，实际 {kind}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
