#!/usr/bin/env python3
"""OCR 数字校正的回归（BACKLOG #8 的 OCR 半边）。

三组：
  1. 该修的：画面给出正确值，ASR 明显错（430.8→438、100.05→105、373.6→373.0）；
  2. 不许动的：截断（112.9% vs 112%）、数量级（311.12万 vs 3112万）、多候选；
  3. 真实缓存：海康三季报 / elbow 梗片当时的画面字，喂回去必须一字不改。

用法：python3 check-numocr.py [-v]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from numocr import reconcile

# (ASR 文本, 画面行, 期望文本)
CASES = [
    # --- 该修的 ---
    ("自由现金流430.8亿", ["自由现金流 438亿"], "自由现金流438亿"),
    ("科技园区提供了100.05亿", ["105亿"], "科技园区提供了105亿"),
    ("营业成本373.6亿", ["营业成本 373.0亿"], "营业成本373.0亿"),
    # --- 不许动的 ---
    ("收现比112.9%", ["112%"], "收现比112.9%"),                 # 截断
    ("吃掉311.12万个token", ["3112万个token"], "吃掉311.12万个token"),  # 差一个数量级
    ("总资产1298.6亿", ["1298.6亿", "1298.9亿"], "总资产1298.6亿"),   # 多候选
    ("营收达到1158亿美元", ["1158亿美元"], "营收达到1158亿美元"),      # 本来就对
    ("销售90.2亿管理23.7亿", ["90.2 亿", "23.7 亿"], "销售90.2亿管理23.7亿"),
]

CACHE = Path.home() / ".cache" / "dsh-av" / "ocr"
REAL = {
    "海康三季报（数字正确）": "6bb9de0e2aa437ac.v4.json",
    "elbow 梗片（截图数字）": "6f3cf3e13a620fc7.v4.json",
}


def check_real(verbose=False):
    """真实画面字喂回去：一次都不许改。"""
    bad = 0
    for label, name in REAL.items():
        f = CACHE / name
        if not f.exists():
            print(f"[跳过] {label}：缓存不在")
            continue
        data = json.load(open(f, encoding="utf-8"))
        n_lines = 0
        for t, items in data.items():
            lines = [x[0] for x in items]
            text = " ".join(lines)
            if not text.strip():
                continue
            n_lines += 1
            got, changes = reconcile(text, lines)
            if changes:
                bad += 1
                print(f"[FAIL] {label} @{t}s 被改了：{changes}")
        if verbose:
            print(f"[ok] {label}：{n_lines} 帧未改动")
    return bad


def main(verbose=False):
    bad = 0
    for i, (text, lines, want) in enumerate(CASES, 1):
        got, changes = reconcile(text, lines)
        if got != want:
            bad += 1
            print(f"[FAIL {i}] {text!r} + {lines!r}")
            print(f"          期望 {want!r}")
            print(f"          实际 {got!r}（{changes}）")
        elif verbose:
            print(f"[ok {i}] {text!r} → {got!r} {changes}")
    rbad = check_real(verbose)
    fixed = sum(1 for c in CASES if c[0] != c[2])
    if bad or rbad:
        print(f"失败 {bad + rbad} 处")
        return 1
    print(f"{len(CASES)} 条形状全过（该修 {fixed} / 不许动 {len(CASES) - fixed}），"
          f"真实缓存未改动")
    return 0


if __name__ == "__main__":
    sys.exit(main("-v" in sys.argv))
