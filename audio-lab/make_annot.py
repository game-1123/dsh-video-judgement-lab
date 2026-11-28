#!/usr/bin/env python3
"""生成音幕用的标注：只放**已有信息**，不猜音乐。

能放两类：
  1. `silence`：电平低于 -45 dBFS 且持续 ≥ 0.5 s
  2. `speech`：ASR（`tools/transcribe.py --segments`）给出的人声段

**不产出 `music`**：音乐分段已判死不成立（RESULTS「holdout6」），
拿一个不合格的分类器往图上画色块，等于把不可信结论可视化。
要画音乐段，先把 detector 做到能过 holdout6。

    python3 make_annot.py music/debussy.m4a                 # 只标静音
    python3 make_annot.py /tmp/gb30.mp4 --asr               # 静音 + 对白
"""
import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab

OUT = HERE / "out"
SR = 44100
SIL_DB = -45.0
MIN_SIL_S = 0.5


def decode(src: Path, td: Path) -> Path:
    if src.suffix.lower() == ".wav":
        return src
    dst = td / "a.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src),
                    "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)],
                   check=True)
    return dst


def silence_intervals(x: np.ndarray, sr: int) -> list[dict]:
    hop = int(0.1 * sr)
    n = max(1, len(x) // hop)
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-9))
    quiet = db < SIL_DB
    out, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * 0.1 >= MIN_SIL_S:
                out.append({"start": round(start * 0.1, 2),
                            "end": round(i * 0.1, 2), "kind": "silence"})
            start = None
    if start is not None and (n - start) * 0.1 >= MIN_SIL_S:
        out.append({"start": round(start * 0.1, 2), "end": round(n * 0.1, 2),
                    "kind": "silence"})
    return out


def plausible(text: str, dur: float) -> bool:
    """能不能当"真的说了一句"。

    音乐上的幻觉长这样：`爱你` / `无` / `人` / `啊啊`——都很短、字数少、
    或整段重复一个字。真人说话一句通常 ≥3 个字且不止一种字。
    宁缺勿滥：漏掉一句"好。"比在钢琴曲上标出"人"要好。
    """
    txt = "".join(ch for ch in text if ch.isalnum())
    if dur < 0.6 or dur > 20.0:
        return False
    if len(txt) < 3:
        return False
    if len(set(txt)) < 2:          # 啊啊 / 嗯嗯
        return False
    interj = set("嗯啊哦咦呀嘿呼唉呃哈哇耶哎")
    if set(txt) <= interj:
        return False
    return True


def asr_spans(wav: Path) -> list[dict]:
    """跑 ASR 取人声段；短于 0.8 s 或只有语气词的段丢掉（音乐上的幻觉多是这种）。"""
    tr = HERE.parent / "tools" / "transcribe.py"
    if not tr.exists():
        print("[annot] 找不到 tools/transcribe.py，跳过对白", file=sys.stderr)
        return []
    r = subprocess.run([sys.executable, str(tr), str(wav), "--segments", "--json", "--quiet"],
                       capture_output=True, text=True)
    try:
        segs = json.loads(r.stdout)
    except json.JSONDecodeError:
        print("[annot] ASR 输出解析失败，跳过对白", file=sys.stderr)
        return []
    out, dropped = [], 0
    for s in segs:
        dur = float(s.get("end", 0)) - float(s.get("start", 0))
        txt = (s.get("text") or "").strip()
        if not plausible(txt, dur):
            dropped += 1
            continue
        out.append({"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2),
                    "kind": "speech", "text": txt[:24]})
    if dropped:
        print(f"[annot] 丢掉 {dropped} 段不可信 ASR（太短/重复字/语气词）", file=sys.stderr)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--name")
    ap.add_argument("--asr", action="store_true", help="额外标对白段（较慢）")
    ap.add_argument("--out")
    a = ap.parse_args()
    src = Path(a.input).resolve()
    if not src.exists():
        raise SystemExit(f"找不到 {src}")
    name = a.name or src.stem
    out_dir = Path(a.out).resolve() if a.out else OUT
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="annot_") as td:
        wav = decode(src, Path(td))
        x, sr = lab.load_wav(wav)
        if a.asr:
            with wave.open(str(wav), "rb") as w:
                ch, rate = w.getnchannels(), w.getframerate()
            if ch != 1 or rate != SR:
                fixed = Path(td) / "mono.wav"
                subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(wav),
                                "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(fixed)],
                               check=True)
                wav = fixed
            speech = asr_spans(wav)
        else:
            speech = []

    segs = sorted(silence_intervals(np.asarray(x), sr) + speech, key=lambda s: s["start"])
    meta = {"name": name, "duration_s": round(len(x) / sr, 2),
            "source": "silence:电平<%.0f dBFS; speech:ASR（--asr）" % SIL_DB,
            "note": "不含 music：分段判死不成立，不画",
            "segments": segs}
    p = out_dir / f"annot_{name}.json"
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    n_sil = sum(1 for s in segs if s["kind"] == "silence")
    n_sp = sum(1 for s in segs if s["kind"] == "speech")
    print(json.dumps({"file": str(p), "segments": len(segs),
                      "silence": n_sil, "speech": n_sp}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
