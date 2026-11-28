#!/usr/bin/env python3
"""查规则有没有被绕过：`FAILURES.md` 里「频次 ≥3 且状态=冻结」的条目。

对应 `TRIAGE.md` 判定规则第 0 条：阈值优先于标签，累计 3 次就得转「待修」，
不许再用“这是边界”留在冻结。

只用来看，不改任何东西：
- 只读 `FAILURES.md`，不加锁、不写文件、不起子进程，跑完 0.1 秒内返回；
  所以随时可以跑，不会挡住正在转写/归档的进程。
- 信箱是“只追加”的，状态变更用追加条记录（不改原行）。后面若有
  「状态变更」条提到这一条的标题或「第 N 行」，就算已处理，不报警。
- 文件末尾可能有写到一半的行：解析不了就跳过，不报错。

用法：python3 check-rules.py [--verbose]
退出码：0 = 没有绕过阈值的条目；1 = 有（需要人看一眼）；2 = 读不到文件。
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "FAILURES.md"
MISFIRE = ROOT / "VALUE-CHECK.md"


def key_of(title):
    """标题去掉日期前缀，用来认「状态变更」条指的是谁。

    不能用行号认：行号会随追加漂移（实测已经漂了一行）。
    """
    return re.sub(r"^\d{4}-\d{2}-\d{2}\s*·\s*", "", title).strip()


def blocks(text):
    """按 `## ` 切块，返回 [(标题, 起始行号, 块文本)]。"""
    out = []
    cur = None
    for i, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("## "):
            if cur:
                out.append((cur[0], cur[1], "\n".join(cur[2])))
            cur = [ln[3:].strip(), i, [ln]]
        elif cur:
            cur[2].append(ln)
    if cur:
        out.append((cur[0], cur[1], "\n".join(cur[2])))
    return out


def status_of(body):
    """真正的状态行是 `- 状态：…`；`- 原状态：` 不算。"""
    m = re.findall(r"^\s*-\s*状态[：:]\s*(.+)$", body, re.M)
    return m[-1].strip() if m else ""


def freq_of(body):
    """取 `- 频次：` 行的数字（每行第一个，跨行取最大）。

    兼容两种写法：`频次：3`、`频次：切数字 3 次（到阈值）`——后者原正则数不到，
    会让「频次已到 3 却还冻结」的条目漏检（2026-11-22 实测漏了海康那条）。
    每行只取**第一个**数字：`频次：数字类第 2 次（第 1 次是 … 3112 万…）` 应为 2；
    用 max 会被正文里的 3112 带偏（实测过）。
    """
    out = []
    for ln in re.findall(r"^\s*-\s*频次[：:](.*)$", body, re.M):
        nums = re.findall(r"\d+", ln)
        if nums:
            out.append(int(nums[0]))
    return max(out, default=0)


def misfire_problems(path):
    """`VALUE-CHECK.md` 误伤台账：同类第 2 次仍标「未入规」= 违反升级规则。

    台账行形如：| 2026-11-27 | 偏好写成判据 | … | … | **1/2，未入规** |
    只认以 `| 20` 开头的行，跳过表头与「—」占位。
    """
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        if not ln.startswith("| 20"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        status = cells[-1] if cells else ""
        m = re.search(r"(\d+)\s*/\s*2", status)
        if m and int(m.group(1)) >= 2 and "未入规" in status:
            out.append((i, " · ".join(cells[1:3]), status))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true", help="把已处理的也列出来")
    ap.add_argument("--file", default=str(TARGET), help="换成别的失败记录（测试用）")
    ap.add_argument("--misfire-file", default=str(MISFIRE), help="误伤台账（测试用）")
    args = ap.parse_args()

    try:
        text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"读不到 {args.file}: {e}", file=sys.stderr)
        return 2

    bs = blocks(text)
    problems = []
    for idx, (title, line, body) in enumerate(bs):
        freq = freq_of(body)
        status = status_of(body)
        # 状态里已经写了「待修」= 已按阈值处理，不再算绕过（如「切数字 可转待修评估；标签错位冻结只记」）
        if freq < 3 or "冻结" not in status or "待修" in status:
            continue
        # 后面有没有「状态变更」条认领它（按标题或「第 N 行」认）
        handled = False
        key = key_of(title)
        bvs = set(re.findall(r"BV[0-9A-Za-z]{10}", body))
        for later_title, _, later_body in bs[idx + 1:]:
            if "状态变更" not in later_title:
                continue
            if (key and key in later_body) or (bvs & set(re.findall(r"BV[0-9A-Za-z]{10}", later_body))):
                handled = True
                break
        if handled:
            if args.verbose:
                print(f"— 已处理：{title}（第 {line} 行，频次 {freq}）")
            continue
        problems.append((line, title, freq, status))

    mis = misfire_problems(args.misfire_file)
    if not problems and not mis:
        print("规则检查通过：没有「频次 ≥3 却还在冻结」的条目；误伤台账无「同类第 2 次仍空转」。")
        return 0

    if problems:
        print(f"发现 {len(problems)} 条绕过阈值的记录（TRIAGE 判定规则 0）：")
        for line, title, freq, status in problems:
            print(f"  · {Path(args.file).name} 第 {line} 行 · 频次 {freq} · 状态「{status}」")
            print(f"    {title}")
    if mis:
        print(f"发现 {len(mis)} 条误伤已到第 2 次却没入规（VALUE-CHECK 升级规则）：")
        for line, what, status in mis:
            print(f"  · VALUE-CHECK.md 第 {line} 行 · {what} · 状态「{status}」")
        print("    处理方式：24 小时内落成可执行判据，或写进 FAILURES 说明为什么落不成。")
    if problems:
        print("处理方式：转「待修」，或在后面追加一条「状态变更」说明为什么仍冻结。")
    return 1


def _selftest():
    """五夹具自检：a/b/c 频次阈值；d) 误伤 2/2 未入规 → 必须报；e) 1/2 → 不报。"""
    import tempfile

    def run(text, expect_rc, misfire=None):
        import subprocess
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(text)
            path = f.name
        cmd = [sys.executable, __file__, "--file", path]
        if misfire is not None:
            with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as g:
                g.write(misfire)
                cmd += ["--misfire-file", g.name]
        else:
            cmd += ["--misfire-file", "/dev/null"]
        rc = subprocess.run(cmd, capture_output=True, text=True).returncode
        if rc != expect_rc:
            print(f"✗ 自检失败：期望 rc={expect_rc} 实际 {rc}")
            return False
        return True

    head = "## 2026-11-22 · 测试条\n\n- 现象：样例\n"
    row2 = "| 2026-11-28 | 翻译过头 | 样例 | 你指出 | **2/2，未入规** |\n"
    row1 = "| 2026-11-28 | 翻译过头 | 样例 | 你指出 | **1/2，未入规** |\n"
    cases = [
        (head + "- 频次：切数字 3 次（到阈值）\n- 状态：冻结（边界）\n", 1, "散文频次 3 + 冻结", ""),
        (head + "- 频次：3\n- 状态：待修\n", 0, "3 + 待修", ""),
        (head + "- 频次：2\n- 状态：冻结\n", 0, "2 + 冻结", ""),
        (head, 1, "误伤 2/2 未入规", row2),
        (head, 0, "误伤 1/2 不报", row1),
    ]
    ok = True
    for text, want, name, mis in cases:
        good = run(text, want, mis)
        print(("✓" if good else "✗") + " " + name)
        ok = ok and good
    print("自检结果：" + (f"{len(cases)} 通过" if ok else "有失败"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    sys.exit(main())
