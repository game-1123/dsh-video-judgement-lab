#!/usr/bin/env python3
"""用同一时刻的画面字校正 ASR 数字（BACKLOG #8 的 OCR 半边）。

只做一件事：段里出现「数字 + 单位」（亿/万/元/%/‰），而同一时刻的画面里
也有**同单位、且前几位一致**的数字时，把这些数字换成画面上的。

三条硬约束（`管家` 定的，别放宽）：
  1. 同单位 + 前几位一致才替换；
  2. 画面里同单位候选不唯一 → 不动（`430.8` 与 `438` 只差一位，猜错就是把对的改坏）；
  3. 不针对某条素材调参。

除这三条，还加两道护栏（否则"画面截断"会吃掉精度）：
  - 两个数相对差 **<10%** 才换（`311.12万`→`3112万` 这种 10 倍搬家交给别人，不在这里猜）；
  - 画面值**不能是原值的前缀**（原 `112.9%`、画面 `112%` → 不换，那是截断不是纠错）。

只报数、不判读；替换结果会在 `note.md` 里标出来源。
"""
import re

UNIT = "亿|万|元|%|‰"
TOKEN = re.compile(r"(\d+(?:\.\d+)?)(" + UNIT + r")")


def numbers(text):
    """抽出 [(值字符串, 单位, 起, 止)]。"""
    return [(m.group(1), m.group(2), m.start(), m.end()) for m in TOKEN.finditer(text or "")]


def _prefix(value, n=2):
    """前几位（去掉小数点与开头的 0），用来判断“是不是同一个数的不同读法”。"""
    digits = value.replace(".", "").lstrip("0")
    return digits[:n] or "0"


def has_numbers(text):
    return bool(numbers(text))


def reconcile(text, ocr_lines, min_prefix=2):
    """把 text 里的数字换成画面上的数。返回 (新文本, [(旧, 新)])。

    `ocr_lines`：同一时刻画面上的文字行（list[str]）。
    """
    if not text or not ocr_lines:
        return text, []
    cands = []
    for line in ocr_lines:
        cands.extend(numbers(line))
    if not cands:
        return text, []
    changes = []
    out = text
    for value, unit, start, end in reversed(numbers(text)):
        pool = {ov for ov, ou, _s, _e in cands
                if ou == unit and _prefix(ov, min_prefix) == _prefix(value, min_prefix)}
        if len(pool) != 1:
            continue                      # 没候选或多候选：不动
        new = next(iter(pool))
        if new == value:
            continue                      # 本来就对
        # 截断不是纠错：画面 112% 不能把 112.9% 吃掉
        if value.startswith(new):
            continue
        # 差一个数量级的（311.12 万 vs 3112 万）不在这里猜
        try:
            a, b = float(value), float(new)
            if a <= 0 or b <= 0 or not (0.9 <= b / a <= 1.1):
                continue
        except ValueError:
            continue
        out = out[:start] + new + unit + out[end:]
        changes.append((value + unit, new + unit))
    changes.reverse()
    return out, changes
