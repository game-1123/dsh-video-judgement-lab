#!/usr/bin/env python3
"""数字切开拼接的回归检查（BACKLOG #8）。

两组断言：
  1. 有明确小数线索的：必须拼对（`740。` + `.4亿` → 740.4亿）；
  2. 没有线索的：**必须原样不动**（`430。` + `8亿`、`112.9%` 这些改了就是回归）。

用法：python3 check-nummerge.py                  # 全过退出 0
      python3 check-nummerge.py -v               # 打印每一条
      python3 check-nummerge.py --corpus 路径     # 另跑对方给的 cases.tsv（默认找 out/numfix）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transcribe import merge_split_numbers

# (前段, 后段, 期望的前段, 期望的后段)
CASES = [
    # --- 必须拼对（明确线索：前段「点。」或后段「.数字」）---
    ("营业总收入740。", ".4亿减掉营业成本", "营业总收入740.4亿", "减掉营业成本"),
    ("销售90.2亿管理23点。", "7亿财务5.1", "销售90.2亿管理23.7亿", "财务5.1"),
    ("利润总额168点。", "8亿减所得税21.6亿", "利润总额168.8亿", "减所得税21.6亿"),
    ("总资产去年同期1298点。", "6亿", "总资产去年同期1298.6亿", None),
    # 单位被切到下一段（海康 373.6 那个形态）
    ("减掉营业成本373.6。", "亿再减税金及附加6.5亿。", "减掉营业成本373.6亿", "再减税金及附加6.5亿。"),
    # --- 必须原样（无线索，或本来就没切）---
    ("自由现金流430。", "8亿自由现金流利润率37.8%", "自由现金流430。", "8亿自由现金流利润率37.8%"),
    ("科技园区提供了100。", "050亿之后会随着open AI复租", "科技园区提供了100。", "050亿之后会随着open AI复租"),
    ("应收账款283。", "7亿存货333.3", "应收账款283。", "7亿存货333.3"),
    ("供应承诺已经达到了3900。", "相当于2027财年预计营收4237亿", "供应承诺已经达到了3900。", "相当于2027财年预计营收4237亿"),
    ("收现比112.9%", "取整112%", "收现比112.9%", "取整112%"),
    ("营收达到1158亿美元", "同比增长103%", "营收达到1158亿美元", "同比增长103%"),
    ("营收3900。", "相当于2027财年营收", "营收3900。", "相当于2027财年营收"),
]


def run_corpus(path, verbose=False):
    """跑 `测试` 的 cases.tsv：fix 必须拼出 truth、keep 必须一字不改、note 跳过。"""
    import csv
    if not path.exists():
        return 0, 0
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    bad = 0
    checked = 0
    for r in rows:
        must = r["must"]
        if must == "note":
            continue
        checked += 1
        out = merge_split_numbers([(0.0, 1.0, r["seg_before"]), (1.0, 2.0, r["seg_after"])])
        b = out[0][2] if out else ""
        a = out[1][2] if len(out) > 1 else ""
        if must == "keep":
            ok = b == r["seg_before"] and a == r["seg_after"]
        else:
            ok = r["truth"] in (b + a)
        if not ok:
            bad += 1
            print(f"[FAIL] {must} {r['seg_before']!r}+{r['seg_after']!r} → {b!r}/{a!r} "
                  f"truth={r['truth']}")
        elif verbose:
            print(f"[ok] {must} {b!r}/{a!r}")
    return checked, bad


def main(verbose=False, corpus=None):
    bad = 0
    for i, (b, a, want_b, want_a) in enumerate(CASES, 1):
        out = merge_split_numbers([(0.0, 1.0, b), (1.0, 2.0, a)])
        got_b = out[0][2] if out else None
        got_a = out[1][2] if len(out) > 1 else None
        ok = (got_b == want_b) and (got_a == want_a)
        if not ok:
            bad += 1
            print(f"[FAIL {i}] {b!r} + {a!r}")
            print(f"         期望 → {want_b!r} / {want_a!r}")
            print(f"         实际 → {got_b!r} / {got_a!r}")
        elif verbose:
            print(f"[ok {i}] {b!r} + {a!r} → {got_b!r} / {got_a!r}")
    n_fix = sum(1 for c in CASES if c[2] != c[0] or c[3] != c[1])
    if bad:
        print(f"失败 {bad}/{len(CASES)} 条")
        return 1
    print(f"{len(CASES)} 条全过（拼对 {n_fix} 条、原样 {len(CASES) - n_fix} 条）")
    if corpus is None:
        corpus = Path(__file__).resolve().parent.parent / "out" / "numfix" / "cases.tsv"
    checked, cbad = run_corpus(Path(corpus), verbose)
    if checked:
        print(f"语料 {corpus.name}：{checked} 条检查、失败 {cbad}")
        if cbad:
            return 1
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-v"]
    corpus = None
    if "--corpus" in args:
        i = args.index("--corpus")
        corpus = args[i + 1]
    sys.exit(main("-v" in sys.argv, corpus))
