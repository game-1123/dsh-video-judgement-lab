#!/usr/bin/env python3
"""查文档里的数字有没有漂。

只读、不加锁、0.1 秒返回；随时可以跑，不会挡住任何在跑的进程。

查三类：
1. **互相冲突**：同一件事在几个文件里写成不同的数（例如自检 59/60 并存）。
2. **和实际不符**：日记条数、失败条目数能直接数出来，就和文档比。
3. **素材三处不一致**：`PARAMS.md` 行数 / `out/*/SUMMARY.md` / 总表行数。
   （素材正在跑时总表落后是正常的，只提示，不算错。）
4. **日期级失修**：`STATE.md` 顶部「最近更新」日期比文件 mtime 落后 **>1 天**。
   只查日期级，不查分钟级——分钟级会在正常编辑时假报警。只提示，不算失败。
5. **信箱正文超长**：近 24 小时的条目正文 >80 字（口径见 `AGENTS.md` §信箱）。
   只提示、不判失败——超了说明该把细节挪进文件、只留指针。

范围只覆盖“现状型”文档：AGENTS / HANDOFF / FEATURES / STATE 顶部 /
tools/README / TEST-ROLE / MATERIAL-BRIEF。
**不查** HOW-I-WORK、FAILURES、PARAMS、AGENT-CHAT——那些是历史，写的就是当时的数。

用法：python3 check-docs.py [--quiet]
退出码：0 = 没冲突；1 = 有冲突或与实际不符。
"""
import argparse
import datetime as dt
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE_DOCS = ["AGENTS.md", "HANDOFF.md", "FEATURES.md", "tools/README.md",
             "TEST-ROLE.md", "MATERIAL-BRIEF.md"]
STATE_HEAD_LINES = 45  # STATE 顶部“现在”区；往下是历史

# 图案：(组名, 正则)。组名相同的所有命中值必须一致。
PATTERNS = [
    ("自检项数", r"(\d+)\s*项自检"),
    ("自检项数", r"selftest\.sh\D{0,20}?(\d+)\s*项"),
    ("自检项数", r"自检\s*\*{0,2}(\d+)\s*项"),
    ("信箱项数", r"(\d+)\s*项冒烟"),
    ("信箱项数", r"test-mailbox\.sh\D{0,20}?(\d+)\s*项"),
    ("日记条数", r"经验日记\s*\*{0,2}(\d+)\s*条"),
]

ACTUAL_HINT = {
    "日记条数": "HOW-I-WORK 的编号条目数",
}


def count_diary():
    return len(re.findall(r"^[0-9]+\. ", (ROOT / "HOW-I-WORK.md").read_text(encoding="utf-8"), re.M))


def count_params():
    t = (ROOT / "PARAMS.md").read_text(encoding="utf-8")
    return len(set(re.findall(r"^\| ([0-9]+) \|", t, re.M)))


def count_outs():
    return len(list((ROOT / "out").glob("*/SUMMARY.md")))


def mailbox_unread():
    """找出「有更新消息、但游标还停在更早」的会话。

    只报最近 2 小时还活着（游标更新过）的会话——不活跃的会话没义务天天读。
    返回 [(会话, 游标时间, 最新相关消息时间, 条数)]。
    """
    import datetime as dt
    chat = ROOT / "AGENT-CHAT.md"
    if not chat.exists():
        return []
    pat = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) · ([^ ]+)(?: → ([^ ]+))? · #[0-9a-f]+")
    latest = {}   # 会话 -> 最新相关消息时间
    count = {}    # 会话 -> 条数（游标之后）
    for ln in chat.read_text(encoding="utf-8").splitlines():
        m = pat.match(ln)
        if not m:
            continue
        ts, _, to = m.groups()
        targets = [to] if to else None
        if targets is None:      # 广播：算给所有有游标的会话
            for cur in ROOT.glob("AGENT-CHAT.seen.*"):
                name = cur.name.split("AGENT-CHAT.seen.", 1)[1]
                if name not in latest or ts > latest[name]:
                    latest[name] = ts
        else:
            name = targets[0]
            if name not in latest or ts > latest[name]:
                latest[name] = ts

    soon = dt.datetime.now() - dt.timedelta(hours=2)   # 只报最近 2 小时还活着的会话
    out = []
    for cur in sorted(ROOT.glob("AGENT-CHAT.seen.*")):
        name = cur.name.split("AGENT-CHAT.seen.", 1)[1]
        mtime = dt.datetime.fromtimestamp(cur.stat().st_mtime)
        if mtime < soon:          # 会话不活跃，跳过
            continue
        new_ts = latest.get(name)
        if not new_ts:
            continue
        newest = dt.datetime.strptime(new_ts, "%Y-%m-%d %H:%M")
        if newest > mtime + dt.timedelta(seconds=60):
            # 数一下游标之后的相关条目
            n = 0
            for ln in chat.read_text(encoding="utf-8").splitlines():
                mm = pat.match(ln)
                if not mm:
                    continue
                t2, _, to2 = mm.groups()
                if dt.datetime.strptime(t2, "%Y-%m-%d %H:%M") <= mtime:
                    continue
                if to2 is None or to2 == name:
                    n += 1
            out.append((name, mtime.strftime("%H:%M"), new_ts[11:], n))
    return out


def mailbox_too_long(hours=24, limit=80):
    """近 N 小时里正文超 limit 字的信箱条目，返回 [(时间, 发件, 收件, 字数)]。

    只量第一条正文（不含紧随其后的「依据:」行）；只提示，不判失败。
    """
    chat = ROOT / "AGENT-CHAT.md"
    if not chat.exists():
        return []
    pat = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) · ([^ ]+)(?: → ([^ ]+))? · #[0-9a-f]+ · (.*)$")
    soon = dt.datetime.now() - dt.timedelta(hours=hours)
    out = []
    for ln in chat.read_text(encoding="utf-8").splitlines():
        m = pat.match(ln)
        if not m:
            continue
        ts, who, to, body = m.groups()
        t = dt.datetime.strptime(ts, "%Y-%m-%d %H:%M")
        if t < soon:
            continue
        # 状态后缀不算正文：agent-say 只量正文，旧版把「 [已回]」也吃进来，
        # 80 字的条目会被报成 87（管家 #40da；实测 80 -> 85，双层括号也得剥）。
        body_len = re.sub(r"\s*\[+\s*[^\[\]]*\s*\]+\s*$", "", body)
        n = len(body_len)
        if n > limit:
            out.append((t.strftime("%H:%M"), who, to or "（广播）", n))
    return out


def state_date_stale():
    """STATE 顶部声明日期落后文件 mtime >1 天 → 失修。

    只比日期（分钟级不查，避免正常编辑时假报警）。返回 (声明日期, mtime 日期, 落后天数) 或 None。
    """
    sp = ROOT / "STATE.md"
    if not sp.exists():
        return None
    m = re.search(r"最近更新：\s*\*\*(\d{4}-\d{2}-\d{2})", sp.read_text(encoding="utf-8"))
    if not m:
        return None
    try:
        declared = dt.date.fromisoformat(m.group(1))
    except ValueError:
        return None
    mdate = dt.date.fromtimestamp(sp.stat().st_mtime)
    days = (mdate - declared).days
    return (declared.isoformat(), mdate.isoformat(), days) if days > 1 else None


def out_not_in_params():
    """out/ 里有 SUMMARY.md、但 PARAMS 没提到的不入表素材（如按约定排除的 dfy）。"""
    params = (ROOT / "PARAMS.md").read_text(encoding="utf-8")
    return sorted(p.parent.name for p in (ROOT / "out").glob("*/SUMMARY.md")
                  if p.parent.name not in params)


TAG_VOCAB = set("#口播 #画面字 #动作 #混合 #财报 #数字 #教学 #游戏 #访谈 #截断 #方言 #零台词 #低SNR #电影 #实况 #整活".split())


def params_untagged():
    """`PARAMS.md` 的 `### N.` 条目缺标签、或用了词表外的标签。返回 [(行号, 原因)]。"""
    p = ROOT / "PARAMS.md"
    if not p.exists():
        return []
    out = []
    for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not re.match(r"^### \d+\.", ln):
            continue
        # 只把「含中文」的 #token 当标签：#eef1 这类派活/邮件编号要放过（2026-11-23 误报修正）
        tags = {t for t in re.findall(r"#[^\s#，。｜|）(]+", ln)
                if any("\u4e00" <= c <= "\u9fff" for c in t)}
        if not tags:
            out.append((i, "缺标签"))
            continue
        off = tags - TAG_VOCAB
        if off:
            out.append((i, "词表外 " + " ".join(sorted(off))))
    return out


def count_table():
    p = ROOT / "SUMMARY-TABLE.md"
    if not p.exists():
        return 0
    return len(re.findall(r"^\| [0-9]+ \|", p.read_text(encoding="utf-8"), re.M))


def scan():
    hits = []  # (组, 值, 文件, 行号, 原文)
    files = []
    for name in LIVE_DOCS:
        p = ROOT / name
        if p.exists():
            files.append((name, p.read_text(encoding="utf-8").splitlines()))
    sp = ROOT / "STATE.md"
    if sp.exists():
        files.append(("STATE.md(顶部)", sp.read_text(encoding="utf-8").splitlines()[:STATE_HEAD_LINES]))

    for name, lines in files:
        for i, ln in enumerate(lines, 1):
            for group, pat in PATTERNS:
                for m in re.finditer(pat, ln):
                    hits.append((group, int(m.group(1)), name, i, ln.strip()))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true", help="只在有问题时输出")
    args = ap.parse_args()

    hits = scan()
    problems = []

    # 1) 同组数值冲突
    groups = {}
    for group, val, f, ln, text in hits:
        groups.setdefault(group, []).append((val, f, ln, text))
    for group, items in groups.items():
        vals = {v for v, _, _, _ in items}
        if len(vals) > 1:
            problems.append(f"[冲突] {group} 出现 {sorted(vals)}")
            for v, f, ln, text in items:
                problems.append(f"    {f}:{ln}  {text[:70]}")

    # 2) 和实际比
    actuals = {"日记条数": count_diary()}
    for group, actual in actuals.items():
        for val, f, ln, text in groups.get(group, []):
            if val != actual:
                problems.append(f"[不符] {group}：文档写 {val}，实际 {actual}"
                                f"（{ACTUAL_HINT[group]}）  {f}:{ln}")

    # 3) 素材三处
    params, outs, table = count_params(), count_outs(), count_table()
    extra = out_not_in_params()
    if not (params == outs == table):
        if extra and params == table and outs == params + len(extra):
            # out 多出来的全是不入表素材：PARAMS 与总表一致，这不是落后
            problems.append(f"[提示] 素材：PARAMS {params} / 总表 {table} 一致；"
                            f"out 多 {len(extra)} 条按约定不入表（{', '.join(extra)}）")
        else:
            msg = f"[提示] 素材三处不一致：PARAMS {params} / out {outs} / 总表 {table}"
            if table < params:
                msg += "（总表落后于 PARAMS：跑 python3 tools/make-table.py）"
            problems.append(msg)

    # 4) 信箱未读（只提示）
    for name, cur_hm, new_hm, n in mailbox_unread():
        problems.append(f"[提示] {name} 有 {n} 条新消息未读（游标停在 {cur_hm}，最新 {new_hm}）")

    # 4.5) 体积预算：每轮加载的 AGENTS 与角色卡不能无限胖
    BUDGET = 5 * 1024
    for name in ["AGENTS.md", "TEST-ROLE.md", "TOOLS-ROLE.md", "MATERIAL-BRIEF.md"]:
        f = ROOT / name
        if f.exists() and f.stat().st_size > BUDGET:
            problems.append(f"[提示] {name} {f.stat().st_size} 字节 > 预算 {BUDGET}（每轮/每次都要读，该瘦了）")

    # 4.6) 日期级失修（>1 天才提示；分钟级会假报警，不查）
    stale = state_date_stale()
    if stale:
        problems.append(f"[提示] STATE.md 顶部日期 {stale[0]} 落后文件 mtime {stale[1]}"
                        f"（{stale[2]} 天）：改内容时同步顶部时间戳")

    # 4.7) 信箱口径：近 24 小时正文 ≤80 字（只提示）
    long_ones = mailbox_too_long()
    if long_ones:
        tw, who, to, n = long_ones[0]
        tail = f"；最新 {tw} {who}→{to} {n} 字" if len(long_ones) > 1 else f"（{tw} {who}→{to} {n} 字）"
        problems.append(f"[提示] 信箱有 {len(long_ones)} 条正文超 80 字{tail}"
                        "：细节挪文件，只留指针")

    # 4.8) PARAMS 标签（只提示）
    untagged = params_untagged()
    if untagged:
        first = "；".join(f"第 {ln} 行 {why}" for ln, why in untagged[:3])
        more = f" 等 {len(untagged)} 条" if len(untagged) > 3 else ""
        problems.append(f"[提示] PARAMS 标签问题{more}：{first}（词表见 AGENTS「产物与记录」）")

    # 5) 冷却锁（只提示）
    for m in sorted(ROOT.glob("**/*.cooling"))[:10]:
        fields = {}
        for ln in m.read_text(encoding="utf-8").splitlines():
            if "=" in ln:
                k, _, v = ln.partition("=")
                fields[k] = v
        try:
            left = (int(fields.get("until", "0")) - time.time()) / 60
        except ValueError:
            left = 0
        if left > 0:
            problems.append(f"[提示] 冷却锁：{m.name[:-8]} 还有 {left:.0f} 分钟"
                            f"（{fields.get('reason', '')}）")

    if problems:
        print("文档数字核对：")
        for p in problems:
            print("  " + p)
        print("\n改法：现状型文档以实测为准；历史文档（HOW-I-WORK/FAILURES）不要回头改。")
        # 只有冲突/不符算失败；未读与冷却锁只是提示
        if any(p.startswith(("[冲突]", "[不符]")) for p in problems):
            return 1
        if not args.quiet:
            print("（以上均为提示，不算错误）")
        return 0

    if not args.quiet:
        print(f"文档数字一致：自检 {sorted({v for g, v, *_ in hits if g == '自检项数'})}、"
              f"信箱 {sorted({v for g, v, *_ in hits if g == '信箱项数'})}、"
              f"日记 {count_diary()}、素材 {params}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
