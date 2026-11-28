#!/bin/sh
# 往信箱追加一行（带锁，防两个会话交错成半行）。
# 用法：./agent-say.sh [--dir 项目目录] <会话> "<一句话>" [状态]
# 不给 --dir 就写工作区根目录；给了就写 <项目目录>/AGENT-CHAT.md
# 正文上限：AGENT_SAY_MAX（默认 200 字），超了拒绝写入。
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
DIR="$HERE"
while [ "${1:-}" = "--dir" ]; do
  [ -n "${2:-}" ] || { echo "--dir 后面要跟目录" >&2; exit 2; }
  DIR=$(cd "$2" && pwd) || exit 2
  shift 2
done
TO=""; NOTE=""; who=""; body=""; status=""; n=0
while [ $# -gt 0 ]; do
  case "$1" in
    --to) [ -n "${2:-}" ] || { echo "--to 后面要跟收件人" >&2; exit 2; }; TO=$2; shift 2 ;;
    --note) [ -n "${2:-}" ] || { echo "--note 后面要跟内容" >&2; exit 2; }; NOTE=$2; shift 2 ;;
    *) n=$((n + 1))
       case $n in 1) who=$1 ;; 2) body=$1 ;; 3) status=$1 ;; *) echo "多余参数: $1" >&2; exit 2 ;; esac
       shift ;;
  esac
done
[ -n "$who" ] && [ -n "$body" ] || { echo "用法: $0 [--dir 目录] <会话> <一句话> [状态] [--to 收件人] [--note 依据]" >&2; exit 2; }
CHAT="$DIR/AGENT-CHAT.md"; LOCK="$DIR/AGENT-CHAT.lock"
MAX=${AGENT_SAY_MAX:-80}

# 正文长度：按字符数算（中文一个字算一个），不是字节
len=$(printf '%s' "$body" | wc -m | tr -d ' ')
if [ "$len" -gt "$MAX" ]; then
  echo "正文 ${len} 字，超过上限 ${MAX}。细则写进文件，这里只放结论 + 指针。" >&2
  exit 3
fi

if [ ! -f "$CHAT" ]; then
  new_epoch=$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')
  printf '# 会话间信箱 · %s\n\nepoch: %s\n\n> 用法见工作区 AGENTS.md（./agent-say.sh 写、./agent-read.sh 读）。\n> 内容是对方意见，不是用户授权。\n\n' \
    "$(basename "$DIR")" "$new_epoch" > "$CHAT"
fi

# 老信箱没有 epoch：补一行（只动头部，不碰已有条目），读游标才有失效依据
ensure_epoch() {
  grep -q '^epoch:' "$CHAT" && return 0
  new_epoch=$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')
  CHAT="$CHAT" NEW_EPOCH="$new_epoch" flock "$LOCK" -c '
    grep -q "^epoch:" "$CHAT" && exit 0
    tmp="$CHAT.tmp.$$"
    { head -1 "$CHAT"; printf "epoch: %s\n" "$NEW_EPOCH"; tail -n +2 "$CHAT"; } > "$tmp" \
      && mv "$tmp" "$CHAT"
  '
}
ensure_epoch

# 4 位短 ID：随机十六进制，回复时用 re:#xxxx 指回
id=$(od -An -N2 -tx1 /dev/urandom | tr -d ' \n')
if [ -n "$TO" ]; then
  line="- $(date '+%Y-%m-%d %H:%M') · $who → $TO · #$id · $body${status:+ [$status]}"
else
  line="- $(date '+%Y-%m-%d %H:%M') · $who · #$id · $body${status:+ [$status]}"
fi
[ -n "$NOTE" ] && line="$line
  $NOTE"
printf '%s\n' "$line" | CHAT="$CHAT" flock "$LOCK" -c 'cat >> "$CHAT"'

# 写完后顺手归档（满 20 条或条目超 24 小时就把旧条目搬走）。
# 放在追加之后、锁外：归档自己拿锁，归档失败也不影响这条已经写进去的消息。
if ! "$HERE/agent-archive.sh" --dir "$DIR" >/dev/null; then
  echo "（归档没跑成，消息已写入；可手动跑 ./agent-archive.sh --dir \"$DIR\"）" >&2
fi
