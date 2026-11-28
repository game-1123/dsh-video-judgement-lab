#!/bin/sh
# intake.sh — 收片：把 out/inbox/ 里的新片跑一遍，产出 INTAKE.md（不判、不删）。
#
#   ./tools/intake.sh                  # 扫 out/inbox/，产物写 out/<name>/
#   ./tools/intake.sh --force          # 估时 >20 min 时照样跑
#   ./tools/intake.sh 自定义inbox 输出根  # 自检/试跑用
#
# 边界（BACKLOG #13 写死）：
#   - 只写 out/；不碰共享文档、不删原片、不改 tools/、不自动重试、不猜；
#   - 不写 SUMMARY.md（那是判定产物），只写 INTAKE.md / INTAKE-FAILED.md；
#   - 失败要留证据（stderr 尾部）并让整个脚本退出码非 0。
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
PY=python3
force=0; pos=""
for a in "$@"; do
  case "$a" in
    --force) force=1 ;;
    *) pos="$pos $a" ;;
  esac
done
set -- $pos
INBOX=${1:-$ROOT/out/inbox}
OUTROOT=${2:-$ROOT/out}
cd "$ROOT" || exit 2

# 首次使用自动建目录（不再要求先 mkdir）
mkdir -p "$INBOX" "$OUTROOT" || { echo "intake: 建不出目录 $INBOX" >&2; exit 2; }

# ---- 跑前护栏（BACKLOG #13）：内存 / load / 磁盘 ----
mem_mb=$(free -m | awk '/^Mem:/{print $7}')
load1=$(awk '{print $1}' /proc/loadavg)
disk_gb=$(df -Pm "$ROOT" | awk 'NR==2{printf "%d", $4/1024}')
echo "intake: 跑前自检 可用内存 ${mem_mb:-?} MB / load1 ${load1:-?} / 磁盘余量 ${disk_gb:-?} GB" >&2
if [ "${mem_mb:-0}" -lt 2048 ]; then
  echo "intake: 可用内存 <2 GB，拒绝跑；先停别的任务再来" >&2; exit 2
fi
if [ "$(awk -v l="${load1:-0}" 'BEGIN{print (l>4)}')" = 1 ]; then
  echo "intake: load1 ${load1} >4，拒绝跑；先停别的任务再来" >&2; exit 2
fi
if [ "${disk_gb:-0}" -lt 5 ]; then
  echo "intake: 磁盘余量 ${disk_gb} GB <5 GB，拒绝跑" >&2; exit 2
fi
echo "intake: 请确认手机不烫（温度/电量在 proot 里读不到，只能人看 App）" >&2

fails=0
seen=0
ran_dirs=""

# 估时：每片默认帧数 × 3 s（短片 1 帧/秒，长片 6 帧）
est=0
for f in "$INBOX"/*; do
  [ -f "$f" ] || continue
  case "$(printf '%s' "$f" | tr 'A-Z' 'a-z')" in
    *.mp4|*.mkv|*.webm|*.mov|*.flv|*.m4v|*.gif|*.webp|*.apng) ;;
    *) continue ;;
  esac
  d=$($PY "$HERE/duration.py" "$f" 2>/dev/null || echo 0)
  est=$($PY -c "d=$d; n=max(6,int(round(d))) if d<60 else 6; print(int($est + n*3))")
done
if [ "$est" -gt 1200 ] && [ "$force" = 0 ]; then
  echo "intake: 预计约 $((est / 60)) 分钟 >20 分钟，需要显式 --force 才跑" >&2
  exit 2
fi
if [ "$est" -gt 1200 ]; then
  echo "intake: 预计约 $((est / 60)) 分钟，已用 --force 放行" >&2
fi

for f in "$INBOX"/*; do
  [ -f "$f" ] || continue
  case "$(printf '%s' "$f" | tr 'A-Z' 'a-z')" in
    *.mp4|*.mkv|*.webm|*.mov|*.flv|*.m4v|*.gif|*.webp|*.apng) ;;
    *) echo "intake: 跳过非媒体文件 $(basename "$f")" >&2; continue ;;
  esac
  seen=$((seen + 1))
  name=$(basename "$f")
  stem=${name%.*}
  out="$OUTROOT/$stem"
  mkdir -p "$out"
  ran_dirs="${ran_dirs}${out}
"
  log="$out/.intake-stderr.log"
  # 先判音轨性质（文件级、保守）：纯 BGM / 静音就不跑 ASR，免得收一堆歌词幻觉
  akind=$($PY "$HERE/audio_kind.py" "$f" --json 2>/dev/null | $PY -c "import json,sys
try: print(json.load(sys.stdin).get('kind','unknown'))
except Exception: print('unknown')")
  extra=""
  aker=""
  case "$akind" in
    # 只有 silent 才跳：music 里常有唱词（tiantian 判 music 却转出 24 段歌词），
    # 自动跳过会静默丢数据，宁可慢也别误杀
    silent) extra="--no-hear"; aker="跳过转写（基本没人声）" ;;
    music)  aker="照常转写；多为歌词，引用前核对是否幻觉" ;;
    *)      aker="照常转写" ;;
  esac
  [ -n "$extra" ] && echo "intake: 音轨 $akind，$aker" >&2
  cmd="./tools/av.sh note \"$f\" --ocr $extra --out \"$out\""

  echo "intake: 处理 $name → $out" >&2
  t0=$(date +%s)
  ./tools/av.sh note "$f" --ocr --out "$out" >"$log" 2>&1
  rc=$?
  t1=$(date +%s)
  secs=$((t1 - t0))

  if [ "$rc" -ne 0 ]; then
    {
      echo "# INTAKE-FAILED：$name"
      echo
      echo "- **命令**（退出码 $rc）：\`$cmd\`"
      echo "- **耗时**：${secs} s"
      echo "- **stderr 尾部**："
      echo '```'
      tail -20 "$log"
      echo '```'
      echo "- **处置**：脚本不重试、不猜；看完日志再决定重跑还是换片。"
    } > "$out/INTAKE-FAILED.md"
    echo "intake: 失败 $name（rc=$rc），见 $out/INTAKE-FAILED.md" >&2
    fails=$((fails + 1))
    continue
  fi

  # 自检：check-media 做“文件是不是真的完整”；失败只记进 INTAKE，不改判定
  media_ok="通过"
  if ! $PY "$HERE/check-media.py" "$f" --min-bytes 1000 >"$out/.check-media.log" 2>&1; then
    media_ok="未通过（见下）"
  fi

  dur=$($PY - "$f" <<'PY'
import json, subprocess, sys
out = subprocess.run(["ffprobe", sys.argv[1]], capture_output=True, text=True).stdout
try:
    d = json.loads(out)["format"]["duration"]
    print(f"{float(d):.1f}")
except Exception:
    print("?")
PY
)
  segs=$(grep -c " --> " "$out/subtitle.srt" 2>/dev/null || echo 0)
  frames=$(ls "$out"/*.png 2>/dev/null | wc -l | tr -d ' ')
  numfix=$(grep -c "\[数字\] 画面字校正" "$log" 2>/dev/null || true)
  numdetail=$(grep "\[数字\] 画面字校正" "$log" | tail -1 | sed 's/^.*：//')
  {
    echo "# INTAKE：$name"
    echo
    echo "## 1. 所用命令"
    echo '```sh'
    echo "$cmd"
    echo '```'
    echo
    echo "## 2. 耗时"
    echo "- 整条链路 **${secs} s**（含转写 + 抽帧 + OCR）"
    echo
    echo "## 3. 自检结果"
    echo "- \`check-media.py\`：**$media_ok**"
    [ "$media_ok" = "通过" ] || { echo '```'; tail -5 "$out/.check-media.log"; echo '```'; }
    echo
    echo "## 4. 待判清单（只报数，不判成败）"
    echo "- 时长：**${dur} s**"
    echo "- 转写段数：**${segs}**（\`subtitle.srt\` 条数）"
    echo "- 抽帧张数：**${frames}**"
    echo "- 音轨性质：**${akind}**（${aker}）"
    echo "- 数字校正：**${numfix:-0}** 条${numdetail:+（$numdetail）}"
    echo
    echo "> 判定不在这里做：可读度、载体、结论都由人按 \`TRIAGE.md\` 走，产物是 \`SUMMARY.md\`。"
  } > "$out/INTAKE.md"

  # 原片移进 out/<name>/（不删），inbox 才会清空
  mv "$f" "$out/$name" && echo "intake: $name → $out/$name" >&2
done

# 可见性：stdout 一行摘要 + 入口目录 .last-run.md（只列本次产物路径）
if [ "$seen" -eq 0 ]; then
  summary="intake: 0 片（$INBOX 里没有待处理媒体）"
  echo "$summary"
else
  summary="intake: $seen 片，成功 $((seen - fails))，失败 $fails；产物在 $OUTROOT/<name>/INTAKE.md"
  echo "$summary"
fi
{
  printf '# 上次收片：%s\n\n' "$(date '+%Y-%m-%d %H:%M')"
  printf -- '- 入口：`%s`\n' "$INBOX"
  printf -- '- 片数：%s（成功 %s，失败 %s）\n' "$seen" "$((seen - fails))" "$fails"
  printf -- '- 跑前估时：%s s（单片真实耗时见各片 INTAKE.md）\n\n' "$est"
  if [ -n "$ran_dirs" ]; then
    printf '%s' "$ran_dirs" | while IFS= read -r d; do
      [ -n "$d" ] || continue
      printf -- '- `%s`\n' "$d"
    done
  else
    printf -- '- 本次无新片，未产出\n'
  fi
} > "$INBOX/.last-run.md"
if [ "$seen" -eq 0 ]; then
  exit 0
fi
[ "$fails" -eq 0 ] || { echo "intake: $fails 条失败" >&2; exit 1; }
exit 0
