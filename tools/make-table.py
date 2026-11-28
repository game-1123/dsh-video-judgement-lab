#!/usr/bin/env python3
"""从 PARAMS.md + out/*/SUMMARY.md 生成素材总表 SUMMARY-TABLE.md。

用法：python3 tools/make-table.py [--out SUMMARY-TABLE.md]
规则：
- 一句话优先取 `- **一句话**：…`（单行）或 `## 一句话` 章节首段；
  残句（以“：”“，”结尾、或以引号开头）回退到 `## 我的判断` 首段。
- 耗时列去掉“（实测）”等注释；“未计时”显示为“—”。
- 时长原样保留（片段会带全片时长）。
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIO = ['一句话', '内容', '这个项目在做什么', '演讲内容', '这一段讲了什么',
        '核心观点', '这一局在干什么', '发生了什么', '视频说了什么', '它解决什么']


def clean(t):
    t = re.sub(r'\*\*', '', t).strip()
    t = re.sub(r'^[-*]\s*', '', t)
    return t


def is_fragment(t):
    if not t:
        return True
    if t[-1] in '：，,、；;':
        return True
    if t[0] in '“"「':
        return True
    if len(t) < 12:
        return True
    return False


def section_body(lines, title, allow_list=False):
    for i, ln in enumerate(lines):
        if ln.strip().lstrip('#').strip() == title:
            j = i + 1
            while j < len(lines):
                t = lines[j].strip()
                if t and not t.startswith('#') and not t.startswith('- **来源'):
                    if t.startswith('-') and not allow_list:
                        j += 1
                        continue
                    if is_fragment(clean(t)):
                        j += 1
                        continue
                    return clean(t)
                j += 1
    return ''


def get_one(name):
    p = os.path.join(ROOT, 'out', name, 'SUMMARY.md')
    if not os.path.exists(p):
        return ''
    lines = open(p, encoding='utf-8').read().splitlines()
    for ln in lines:
        s = ln.strip()
        if s.startswith('- **一句话**') and '：' in s:
            t = clean(s.split('：', 1)[1])
            return t if not is_fragment(t) else ''
    for t in PRIO:
        b = section_body(lines, t)
        if b and not is_fragment(b):
            return b
    # 回退到“我的判断”：多取几行，跳过残句
    for i, ln in enumerate(lines):
        if ln.strip().lstrip('#').strip() == '我的判断':
            j = i + 1
            while j < len(lines):
                t = clean(lines[j].strip())
                if t and not t.startswith('#') and not is_fragment(t):
                    return t
                j += 1
            break
    return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='SUMMARY-TABLE.md')
    ap.add_argument('--params', default='PARAMS.md')
    args = ap.parse_args()

    rows = []
    for ln in open(os.path.join(ROOT, args.params), encoding='utf-8'):
        m = re.match(r'\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|'
                     r'([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|', ln)
        if m:
            rows.append([x.strip() for x in m.groups()])

    out = ['# 素材总表（%d 条）' % len(rows), '',
           '由 `tools/make-table.py` 从 `PARAMS.md` + `out/*/SUMMARY.md` 生成；'
           '改了源文件请重跑，别手改本表。', '',
           '| # | 素材 | 信息载体 | 时长 | 取材 | 耗时 | 结果 | 一句话 |',
           '| --- | --- | --- | --- | --- | --- | --- | --- |']
    missing = []
    for num, name, typ, carrier, dur, how, amt, cost, res in rows:
        one = get_one(name).replace('|', '／').replace('\n', ' ')
        if len(one) > 72:
            one = one[:72] + '…'
        if not one:
            missing.append(num)
        cost = re.sub(r'（实测）', '', cost).replace('实测，', '').replace('|', '／')
        if '未计时' in cost or cost in ('', '—'):
            cost = '—'
        res = res.replace('|', '／')[:36]
        out.append(f'| {num} | {name} | {carrier} | {dur} | {how} | {cost} | {res} | {one} |')

    dest = os.path.join(ROOT, args.out)
    open(dest, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(f'{len(rows)} 条 → {args.out}')
    if missing:
        print('缺少一句话:', ','.join(missing))


if __name__ == '__main__':
    sys.exit(main())
