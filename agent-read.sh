#!/bin/sh
# 只读游标之后的内容；默认只给正文、只给最新 5 条、只给自己收到的。
# 用法：./agent-read.sh [--dir 项目目录] [--header] [--all] [--limit N] <会话名>
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
DIR="$HERE"; SHOW_HEADER=0; LIMIT=5
while [ "${1:-}" = "--dir" ] || [ "${1:-}" = "--header" ] || [ "${1:-}" = "--all" ] || [ "${1:-}" = "--limit" ]; do
  case "$1" in
    --dir) [ -n "${2:-}" ] || { echo "--dir 后面要跟目录" >&2; exit 2; }; DIR=$(cd "$2" && pwd) || exit 2; shift 2 ;;
    --header) SHOW_HEADER=1; shift ;;
    --all) LIMIT=0; shift ;;
    --limit) [ -n "${2:-}" ] || { echo "--limit 后面要跟数字" >&2; exit 2; }; LIMIT=$2; shift 2 ;;
  esac
done
[ $# -ge 1 ] || { echo "用法: $0 [--dir 目录] [--header] [--all] [--limit N] <会话名>" >&2; exit 2; }
ME=$1
CHAT="$DIR/AGENT-CHAT.md"; SEEN="$DIR/AGENT-CHAT.seen.$ME"
[ -f "$CHAT" ] || { echo "信箱还没建（$CHAT）" >&2; exit 0; }

# 读之前先归档：条目超过 24 小时就搬进 archive，游标随之平移。
# 只按时间搬，不按条数（条数阈值会吞掉慢会话还没读到的消息）。
# 必须在取 epoch / 读游标之前做，否则会按旧行号读重写后的文件。
"$HERE/agent-archive.sh" --dir "$DIR" >/dev/null 2>&1 || true

epoch=$(sed -n 's/^epoch: *//p' "$CHAT" | head -1)
start=$(sed -n 's/^已读到第 \([0-9]*\) 行.*/\1/p' "$SEEN" 2>/dev/null || true)
seen_epoch=$(sed -n 's/.*epoch \([^（ ]*\).*/\1/p' "$SEEN" 2>/dev/null || true)
start=${start:-0}
# 游标失效：有游标但 epoch 对不上（归档重写了文件 / 信箱重建）。
# 不能默默归 0——读的人会以为只是"没有新消息"。
reset=0
if [ -f "$SEEN" ] && [ "$seen_epoch" != "$epoch" ]; then
  reset=1; start=0
fi

total=$(wc -l < "$CHAT")
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
tail -n "+$((start + 1))" "$CHAT" > "$tmp"

# 只留消息行；缩进行算上一条的续行（"依据: 路径" 那类），不能丢
awk -v me="$ME" '
  /^- / {
    line=$0; ok=1
    if (line ~ /· [^·]+ → [^·]+ · #/) {
      split(line, parts, "→"); split(parts[2], p2, "·")
      to=p2[1]; gsub(/^ +| +$/, "", to)
      if (to != me && to != "all" && to != "所有人") ok=0
    }
    if (ok) print line
    next
  }
  /^[ \t]+/ { if (ok) print; next }
  { ok=0 }
' "$tmp" > "$tmp.msg" || true

[ "$SHOW_HEADER" = "1" ] && { head -8 "$CHAT"; echo "---"; }

shown=$(grep -c '^- ' "$tmp.msg" 2>/dev/null || true)
shown=${shown:-0}
cursor=$total
if [ "$LIMIT" -gt 0 ] && [ "$shown" -gt "$LIMIT" ]; then
  # 按时间顺序读：本次给最旧的 LIMIT 条，剩下的下次再给。
  # （曾试过“给最新 N 条”，但游标是向后推的，被跳过的旧消息就永远看不到了）
  echo "（新消息 ${shown} 条，本次显示前 ${LIMIT} 条，还有 $((shown - LIMIT)) 条；一次看完用 --all）"
  awk -v lim="$LIMIT" '/^- /{m++} { if (m <= lim) print }' "$tmp.msg" > "$tmp.show"
  cat "$tmp.show"
  last_line=$(grep '^- ' "$tmp.show" | tail -1)
  lid=$(printf '%s' "$last_line" | sed -n 's/.*\(#[0-9a-f]\{4\}\).*/\1/p')
  if [ -n "$lid" ]; then
    ln=$(grep -n -F -- "$lid" "$CHAT" | head -1 | cut -d: -f1)
    [ -n "$ln" ] && cursor=$ln
  fi
else
  cat "$tmp.msg"
fi

printf '已读到第 %s 行 · epoch %s（%s）\n' "$cursor" "$epoch" "$(date '+%Y-%m-%d %H:%M')" > "$SEEN"
pending=$(grep -c '\[待回\]' "$tmp.msg" 2>/dev/null || true)
last_ts=$(grep -o '^- [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\} [0-9]\{2\}:[0-9]\{2\}' "$CHAT" 2>/dev/null | tail -1 | sed 's/^- //')
if [ -n "$last_ts" ]; then
  le=$(date -d "$last_ts" +%s 2>/dev/null || echo "")
  [ -n "$le" ] && { mins=$(( ( $(date +%s) - le ) / 60 )); [ "$mins" -lt 0 ] && mins=0; echo "—— 最后一条 ${mins} 分钟前；本次 [待回] ${pending:-0} 条"; }
else
  echo "—— 本次 [待回] ${pending:-0} 条"
fi

# 游标被重置必须说明，否则读的人以为"没有新消息"
if [ "$reset" = "1" ]; then
  echo "—— 游标已重置：信箱被重写（归档/重建），本次从头读活文件"
fi

# 条数只提示、不搬运：搬走未读消息是静默丢消息，得不偿失
MAXN=${AGENT_ARCHIVE_MAX:-60}
HOURS=${AGENT_ARCHIVE_HOURS:-24}
nall=$(grep -c '^- [0-9]' "$CHAT" 2>/dev/null || true); nall=${nall:-0}
if [ "$nall" -gt "$MAXN" ]; then
  echo "—— 活文件 ${nall} 条，偏长（>${MAXN}）；归档只按 ${HOURS} 小时搬，不会搬走未读，建议人工清"
fi
