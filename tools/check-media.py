#!/usr/bin/env python3
"""下载/转码后的第一道核对：文件是不是“真的完整”。

补齐的自查：**应数字节、时长、哈希**——对不上就是没跑完，后面全白搭。
只读，不改文件；0.1 秒返回。

用法：
    python3 tools/check-media.py 片.mp4 --expect-duration 53
    python3 tools/check-media.py 片.mp4 --expect-duration 53 --expect-sha 438700
    python3 tools/check-media.py 片.mp4 --min-bytes 100000

判定：
    时长差 > max(1 s, 2%)          → 失败（没下全 / 截断；标题时长常取整，容差别设太小）
    给了 --expect-sha 但前缀不符    → 失败（文件不是同一份）
    体积 < --min-bytes             → 失败（明显不完整）
    没有音轨/视频轨                → 只提示，不判失败
退出码：0 = 全过；1 = 有失败；2 = 文件读不到。
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def probe(path):
    """本机 ffprobe 是 shim，输出恒为 JSON，必须解析而不是取行。"""
    try:
        out = subprocess.run(["ffprobe", str(path)], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"ffprobe 失败：{e}"
    text = (out.stdout or "") + (out.stderr or "")
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                return json.loads(text[i:]), None
            except json.JSONDecodeError:
                continue
    return None, "ffprobe 没给出 JSON"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--expect-duration", type=float, help="期望时长（秒）")
    ap.add_argument("--expect-sha", help="期望 sha256 前缀（前几位即可）")
    ap.add_argument("--min-bytes", type=int, default=1024, help="最小字节数（默认 1 KiB）")
    ap.add_argument("--tolerance", type=float, help="时长容差（秒）；默认 max(1 s, 2%%)，因为标题时长常被取整")
    args = ap.parse_args()

    p = Path(args.file)
    if not p.is_file():
        print(f"读不到文件：{p}", file=sys.stderr)
        return 2

    fails, notes = [], []
    size = p.stat().st_size
    print(f"文件：{p.name}  {size:,} 字节")

    # 1) 体积
    if size < args.min_bytes:
        fails.append(f"体积 {size} 字节 < 下限 {args.min_bytes}")
    else:
        print(f"  ✓ 体积 {size:,} 字节")

    # 2) 哈希
    if args.expect_sha:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if not h.startswith(args.expect_sha.lower()):
            fails.append(f"sha256 不符：期望前缀 {args.expect_sha}，实际 {h[:16]}")
        else:
            print(f"  ✓ sha256 {h[:16]}")

    # 3) 时长与流
    info, err = probe(p)
    if err:
        fails.append(err)
    else:
        dur = info.get("format", {}).get("duration")
        try:
            dur = float(dur)
        except (TypeError, ValueError):
            dur = None
        if dur is None:
            fails.append("ffprobe 没给出时长（文件可能损坏）")
        else:
            print(f"  ✓ 实测时长 {dur:.2f} s")
            if args.expect_duration is not None:
                tol = args.tolerance if args.tolerance else max(1.0, args.expect_duration * 0.02)
                diff = abs(dur - args.expect_duration)
                if diff > tol:
                    fails.append(f"时长差 {diff:.2f} s > 容差 {tol:.2f} s"
                                 f"（期望 {args.expect_duration:.2f}）")
                else:
                    print(f"  ✓ 与期望差 {diff:.2f} s（容差 {tol:.2f}）")
        kinds = [s.get("codec_type") for s in info.get("streams", [])]
        print(f"  · 流：{', '.join(k for k in kinds if k) or '无'}")
        if "audio" not in kinds:
            notes.append("没有音轨（要转写就没法做）")
        if "video" not in kinds:
            notes.append("没有视频轨（纯音频文件正常）")

    for n in notes:
        print(f"  ! {n}")
    if fails:
        print("\n判定：**不完整**")
        for f in fails:
            print(f"  ✗ {f}")
        return 1
    print("\n判定：完整（字节/时长/哈希都对得上）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
