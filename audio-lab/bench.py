#!/usr/bin/env python3
"""跑一个试件并记录墙钟 + 峰值内存（本机没有 /usr/bin/time，只能用 resource）。

用法：python3 bench.py try_beat.py
"""
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    target = sys.argv[1]
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, str(HERE / target)],
                       capture_output=True, text=True)
    wall = time.perf_counter() - t0
    # 子进程峰值 RSS 拿不到，只能报父进程累计最大值；子进程自己对 print 时长
    rss_kb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(p.stdout)
    if p.stderr.strip():
        print("--- stderr ---")
        print(p.stderr.strip()[-2000:])
    print(json.dumps({"target": target, "rc": p.returncode,
                      "wall_s": round(wall, 2),
                      "child_peak_rss_mb": round(rss_kb / 1024, 1)},
                     ensure_ascii=False))
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
