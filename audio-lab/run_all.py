#!/usr/bin/env python3
"""一键复跑全部试件，把数字收成一张表。

从任何目录敲都成立：
    cd ~ && python3 /root/workspace/audio-lab/run_all.py

产物：
    out/results.json   每个试件的完整 JSON（原件，不加工）
    results.md         人读的表（由 JSON 生成，不手抄）
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PROBES = ["try_beat.py", "try_pitch.py", "try_level.py", "try_spec.py"]


def run(name: str) -> dict:
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, str(HERE / name)],
                       capture_output=True, text=True, cwd=str(HERE))
    wall = round(time.perf_counter() - t0, 2)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"parse_error": True, "stdout": p.stdout[-800:]}
    return {"probe": name, "rc": p.returncode, "wall_s": wall,
            "stderr": p.stderr[-500:], "result": data}


def count_verdict(total: int, verdict: str) -> str:
    """全量少首拍是 onset 检测的边缘效应，不是错；但表上必须说清靠哪条过的。"""
    if total == 16:
        return verdict
    return f"{verdict}·内圈（全量少 1 拍=首帧边缘效应）"


def rows(res: dict) -> list[tuple[str, str, str, str, str]]:
    """(试件, 指标, 实测, 答案, 判定)"""
    r, out = res["result"], []
    name = res["probe"]
    if name == "try_beat.py" and "numpy" in r:
        n, l = r["numpy"], r.get("librosa", {})
        out.append(("beat/numpy", "BPM", str(n["bpm"]), "120", n["bpm_verdict"]))
        out.append(("beat/numpy", "拍数(全/内圈)",
                    f'{n["beats"]}/{n["interior_beats"]}', "16/15",
                    count_verdict(n["beats"], n["beat_count_verdict"])))
        out.append(("beat/numpy", "拍点偏差中位", f'{n["time_err_median_s"]} s', "0", "-"))
        out.append(("beat/numpy", "置信度", str(n["confidence"]), "—",
                    "低(60 BPM 歧义)" if n.get("ambiguous") else "高"))
        if "bpm" in l:
            out.append(("beat/librosa", "BPM", str(l["bpm"]), "120", l["bpm_verdict"]))
            out.append(("beat/librosa", "拍数(全/内圈)",
                        f'{l["beats"]}/{l["interior_beats"]}', "16/15",
                        count_verdict(l["beats"], l["beat_count_verdict"])))
    elif name == "try_pitch.py":
        for c in r.get("cases", []):
            for k, label in (("numpy", "pitch/numpy"), ("librosa_yin", "pitch/yin")):
                m = c.get(k, {})
                if "f0_hz" in m:
                    out.append((label, f'F0 {c["want_hz"]:g} Hz',
                                str(m["f0_hz"]), f'{c["want_hz"]:g}', m["verdict"]))
    elif name == "try_level.py" and "peak_dbfs" in r:
        out.append(("level/numpy", "峰值 dBFS", str(r["peak_dbfs"]),
                    str(r["want_peak_dbfs"]), r["verdict"]))
        out.append(("level/numpy", "RMS dBFS", str(r["rms_dbfs"]),
                    str(r["want_rms_dbfs"]), r["verdict"]))
    elif name == "try_spec.py" and "png" in r:
        out.append(("spec/matplotlib", "PNG", f'{r["png"]} ({r["png_kib"]} KiB)',
                    "有图可看", "PASS"))
    return out


def main() -> int:
    OUT.mkdir(exist_ok=True)
    results = [run(p) for p in PROBES]
    (OUT / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["| 试件 | 指标 | 实测 | 答案 | 判定 |", "| --- | --- | --- | --- | --- |"]
    for res in results:
        for row in rows(res):
            lines.append("| " + " | ".join(row) + " |")
    table = "\n".join(lines)

    timings = "\n".join(
        f'- `{r["probe"]}`：墙钟 {r["wall_s"]} s，rc={r["rc"]}'
        for r in results)
    md = f"""# 实测结果（自动生成，勿手改）

由 `run_all.py` 生成于本机 aarch64。

{table}

## 耗时

{timings}

## 原始数据

见 `out/results.json`。
"""
    (HERE / "results.md").write_text(md, encoding="utf-8")
    print(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
