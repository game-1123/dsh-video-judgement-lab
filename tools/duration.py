#!/usr/bin/env python3
"""打印媒体时长（秒，一位小数）；读不到就打印 0 并退出 1。

本机 ffprobe 是 shim，输出恒为 JSON，只能解析不能取行。
用法：python3 tools/duration.py 片.mp4
"""
import json
import subprocess
import sys


def main():
    if len(sys.argv) < 2:
        print("0")
        return 1
    out = subprocess.run(["ffprobe", sys.argv[1]], capture_output=True, text=True).stdout
    try:
        print(f"{float(json.loads(out)['format']['duration']):.1f}")
        return 0
    except Exception:
        print("0")
        return 1


if __name__ == "__main__":
    sys.exit(main())
