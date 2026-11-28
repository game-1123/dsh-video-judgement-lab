#!/bin/sh
# 回归集里「现在可跑」的 3 条（见 REGRESSION.md）。只读校验，不改产物。
# 用法：sh check-regression.sh            → PASS/FAIL + 清单通过数（不是 loss）
# 退出码：0 全过；1 有失败（loss>0）
set -u
cd "$(dirname "$0")" || exit 2
pass=0; fail=0; report=""

ck() { # ck 名字 期望 实际
  if [ "$2" = "$3" ]; then pass=$((pass+1)); report="$report
  ✓ $1"
  else fail=$((fail+1)); report="$report
  ✗ $1（期望 $2，实际 $3）"
  fi
}

# 1) 9 行恒为 9 条，且不再挂「第 3 条数字错样本」（无 STATE.md 时跳过——公开骨架里没有它）
if [ -f STATE.md ]; then
n9=$(awk '/^## 接手须知/{f=1;next} /^## /{f=0} f&&/^- /{c++} END{print c+0}' STATE.md)
ck "9 行条目数" 9 "$n9"
stale=$(grep -c '素材第 3 条数字错样本' STATE.md)
ck "9 行不含已闭条目" 0 "$stale"
else
  echo "  - 无 STATE.md，跳过两条 9 行检查"
fi

# 2) 门铃：只动游标，前后两轮结论应相同（不再把我自己读信当 new）
#    不假设"一定是 same"——真有新件时就该是 new，所以比的是"变没变"。
[ -f AGENT-CHAT.seen.隐世族长 ] && touch AGENT-CHAT.seen.隐世族长 2>/dev/null
d1=$(sh out/.scratch/doorbell.sh 2>/dev/null | head -1 | cut -c1-4)
[ -f AGENT-CHAT.seen.隐世族长 ] && touch AGENT-CHAT.seen.隐世族长
d2=$(sh out/.scratch/doorbell.sh 2>/dev/null | head -1 | cut -c1-4)
ck "动游标不改变结论" "$d1" "$d2"

# 3) 包能自证：zip 里必须有检查器与根文档；清单与工作区一致
Z=$(ls -t dsh-experience-*.zip 2>/dev/null | head -1)
if [ -z "$Z" ]; then echo "  - 无迁移包，跳过包内自证检查（公开骨架里没有 zip）"; else
  missing=""
  for f in check-docs.py check-rules.py PRINCIPLES.md TRIAGE.md PARAMS.md WEIGHTS.md MIGRATION-LOG.md REGRESSION.md; do
    python3 -m zipfile -l "$Z" 2>/dev/null | awk '{print $1}' | grep -qxF "$f" || missing="$missing $f"
  done
  ck "包内自证文件齐" "" "$missing"
  bad=$(sha256sum -c CHECKSUMS.txt 2>/dev/null | grep -vc ': OK$')
  ck "清单与工作区一致" 0 "$bad"
fi

echo "回归集（REGRESSION.md「现在可跑」3 条）"
printf '%s\n' "$report"
echo "——"
if [ "$fail" -eq 0 ]; then
  echo "结果：清单通过数 $pass/$((pass+fail))"
  exit 0
fi
echo "结果：清单通过数 $pass/$((pass+fail))，失败 $fail"
exit 1
