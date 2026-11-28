#!/bin/sh
# av.sh — 视频/音频处理的一键入口。
#
#   ./av.sh hear  视频.mp4              转写文本
#   ./av.sh hear  视频.mp4 --srt a.srt  转写并导出字幕
#   ./av.sh look  视频.mp4 [帧数]       抽帧成 PNG，打印「时间	路径」
#   ./av.sh look  视频.mp4 --times 1,17.3  指定时刻抽帧（覆盖均匀抽帧）
#   ./av.sh look  视频.mp4 --profile text  按载体排帧：talk/text/action
#   ./av.sh bpm   视频.mp4              节拍分析
#   ./av.sh snr   视频.mp4 [--window 5]  信噪比：全片 + 分窗 p10/中位（只报数）
#   ./av.sh all   视频.mp4              同 note（帧 + 字幕 + 节拍）
#   ./av.sh note  视频.mp4              生成观看笔记（帧 + 字幕 + 节拍）
#   ./av.sh cut   视频.mp4 01:23 02:10  截一段（--audio 只要音频）
#   ./av.sh clean [--all]               清 out/ 产物（--all 连缓存一起清）
#
# 依赖：ffmpeg、ffprobe、python3（sherpa-onnx / numpy / imageio-ffmpeg）
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PY=python3

die() { echo "av.sh: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "缺少 $1"; }

need ffmpeg
need ffprobe

duration() {
  ffprobe -v error -print_format json -show_format "$1" 2>/dev/null \
    | "$PY" -c 'import json,sys; print(float(json.load(sys.stdin)["format"]["duration"]))'
}

cmd_hear() {
  [ $# -ge 1 ] || die "用法: av.sh hear 文件 [--srt out.srt]"
  src=$1; shift
  "$PY" "$HERE/transcribe.py" "$src" "$@"
}

cmd_look() {
  [ $# -ge 1 ] || die "用法: av.sh look 文件 [帧数] [--start 秒] [--end 秒]"
  src=$1; shift
  count=6; start=1; end=""; times=""; profile=""; anim=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --start) start=$2; shift 2 ;;
      --end)   end=$2;   shift 2 ;;
      --times) times=$2; shift 2 ;;
      --profile) profile=$2; shift 2 ;;
      *)       count=$1; shift ;;
    esac
  done

  # 动图（gif / 动态 webp / apng）：先转成带时间轴的 mp4，再走同一套抽帧
  case "$(printf '%s' "$src" | tr 'A-Z' 'a-z')" in
    *.gif|*.webp|*.apng)
      _anim=$(mktemp "${TMPDIR:-/tmp}/av_anim.XXXXXX.mp4")
      trap 'rm -f "$_anim"' EXIT
      ffmpeg -hide_banner -v error -y -i "$src" \
        -vf "fps=10,scale='min(960,iw)':-2" -pix_fmt yuv420p "$_anim" \
        || die "动图转码失败：$src"
      src=$_anim; anim=1 ;;
  esac

  dur=$(duration "$src")
  # 按载体排时刻（talk / text / action）；不给 --profile 就维持原来的均匀抽帧
  if [ -n "$profile" ]; then
    times=$("$PY" -c "
import sys; sys.path.insert(0, '$HERE')
import framing
print(','.join(f'{t:.2f}' for t in framing.plan($dur, '$profile', '$src')))")
  fi
  # 短片（≤6 s）没有"开头 1 s + 片尾 2 s"的余量，硬套会让每帧都落在同一时刻
  if [ -n "$end" ]; then :
  elif [ "$anim" = 1 ]; then end=$("$PY" -c "print(max(0.2, $dur - 0.15))"); start=0.1
  elif "$PY" -c "import sys; sys.exit(0 if $dur <= 6 else 1)"; then
    start=0.1; end=$("$PY" -c "print(max(0.2, $dur - 0.15))")
  else end=$("$PY" -c "print(max(1.0, $dur - 2))"); fi
  dir=$(mktemp -d "${TMPDIR:-/tmp}/av_look.XXXXXX")

  echo "$dir"
  if [ -n "$times" ]; then
    # 指定时刻：逐个抽，跳过空值
    old_ifs=$IFS; IFS=,
    set -- $times
    IFS=$old_ifs
    i=0
    for t in "$@"; do
      [ -n "$t" ] || continue
      out="$dir/frame_$(printf '%02d' "$i").png"
      ffmpeg -hide_banner -v error -y -ss "$t" -i "$src" -frames:v 1 -update 1 "$out" \
        || die "抽帧失败：$t 秒"
      # ffmpeg 在越界时刻会返回 0 但不写文件，别把不存在的路径当成成功
      [ -s "$out" ] || { echo "av.sh: 跳过空帧（${t}s 超出画面范围）" >&2; continue; }
      printf '%s\t%s\n' "$t" "$out"
      i=$((i + 1))
    done
    return 0
  fi
  i=0
  while [ "$i" -lt "$count" ]; do
    t=$("$PY" -c "
s,e,n,i=$start,$end,$count,$i
print(f'{s + (e-s) * (i/(n-1) if n>1 else 0):.2f}')")
    out="$dir/frame_$(printf '%02d' "$i").png"
    i=$((i + 1))          # 先自增：空帧 continue 也要推进，否则同一个越界时刻会死循环
    ffmpeg -hide_banner -v error -y -ss "$t" -i "$src" -frames:v 1 -update 1 "$out" \
      || die "抽帧失败：$t 秒"
    [ -s "$out" ] || { echo "av.sh: 跳过空帧（${t}s 超出画面范围）" >&2; continue; }
    # 第一行是目录，之后每行「时间<TAB>路径」，方便下游把画面和字幕对上
    printf '%s\t%s\n' "$t" "$out"
  done
}

cmd_note() {
  [ $# -ge 1 ] || die "用法: av.sh note 文件 [--frames N] [--lang zh]"
  "$PY" "$HERE/note.py" "$@"
}

cmd_bpm() {
  [ $# -ge 1 ] || die "用法: av.sh bpm 文件 [--json]"
  "$PY" "$HERE/beat.py" "$@"
}

cmd_snr() {
  [ $# -ge 1 ] || die "用法: av.sh snr 文件 [--window 5] [--json]"
  "$PY" "$HERE/snr.py" "$@"
}

cmd_all() {
  # 和 note 一致：帧 + 字幕 + 节拍 → note.md，避免两套产物格式
  [ $# -ge 1 ] || die "用法: av.sh all 文件"
  "$PY" "$HERE/note.py" "$@"
}


# 把 1:23 / 83.5 这类写法换算成秒
to_sec() {
  case "$1" in
    *:*:*) "$PY" -c "h,m,s='$1'.split(':'); print(float(h)*3600+float(m)*60+float(s))" ;;
    *:*)   "$PY" -c "m,s='$1'.split(':'); print(float(m)*60+float(s))" ;;
    *)     echo "$1" ;;
  esac
}

cmd_cut() {
  src=""
  from=""; to=""; audio=0; out=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --audio) audio=1; shift ;;
      --out)   out=$2; shift 2 ;;
      *) if [ -z "$src" ]; then src=$1
         elif [ -z "$from" ]; then from=$1
         else to=$1; fi
         shift ;;
    esac
  done
  [ -n "$src" ] && [ -n "$from" ] && [ -n "$to" ] || die "用法：av.sh cut 文件 起 止 [--audio] [--out 输出]"
  [ -f "$src" ] || die "找不到文件：$src"
  f=$(to_sec "$from"); t=$(to_sec "$to")
  "$PY" -c "import sys; sys.exit(0 if $t > $f else 1)" || die "结束时间要晚于开始时间"
  dur=$("$PY" -c "print(round($t - $f, 3))")
  if [ -z "$out" ]; then
    base=$(basename "$src"); stem=${base%.*}
    mkdir -p "$HERE/../out"
    if [ "$audio" = "1" ]; then
      out="$HERE/../out/${stem}_${f}-${t}.wav"
    else
      out="$HERE/../out/${stem}_${f}-${t}.mp4"
    fi
  fi
  if [ "$audio" = "1" ]; then
    ffmpeg -hide_banner -v error -y -ss "$f" -i "$src" -t "$dur" -vn \
      -af asetpts=PTS-STARTPTS -ac 1 -ar 16000 -c:a pcm_s16le "$out" || die "截音频失败"
  else
    # 偏帧起点下 ffmpeg 会把首帧复制一次（容器仍按 -t 满长，内容少一帧）。
    # setpts 把输出时间轴归零，首帧重复消失；审计见 tools/CUT-AUDIT.md。
    ffmpeg -hide_banner -v error -y -ss "$f" -i "$src" -t "$dur" \
      -vf setpts=PTS-STARTPTS -af asetpts=PTS-STARTPTS \
      -c:v libx264 -crf 20 -preset veryfast -c:a aac -movflags +faststart "$out" \
      || die "截视频失败"
  fi
  echo "$out"
}

cmd_clean() {
  out="$HERE/../out"; all=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --all) all=1; shift ;;
      --dir) [ -n "${2:-}" ] || die "--dir 后面要跟目录"; out=$2; shift 2 ;;
      *) die "clean 未知参数: $1（可用 --all / --dir 目录）" ;;
    esac
  done
  n=0
  if [ -d "$out" ]; then
    n=$(find "$out" -mindepth 1 -maxdepth 1 | wc -l)
    find "$out" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
  fi
  echo "已清理 $(basename "$out")/ 下的 $n 项"
  if [ "$all" = 1 ]; then
    cache="$HOME/.cache/dsh-av"
    if [ -d "$cache" ]; then
      sz=$(du -sh "$cache" 2>/dev/null | cut -f1)
      rm -rf "$cache"
      echo "已清空缓存 $cache（$sz）"
    fi
  fi
}

[ $# -ge 1 ] || { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
sub=$1; shift
case "$sub" in
  hear) cmd_hear "$@" ;;
  look) cmd_look "$@" ;;
  bpm)  cmd_bpm "$@" ;;
  snr)  cmd_snr "$@" ;;
  note) cmd_note "$@" ;;
  cut) cmd_cut "$@" ;;
  clean) cmd_clean "$@" ;;
  all)  cmd_all "$@" ;;
  *)    die "未知子命令: $sub（可用: hear / look / bpm / snr / note / cut / all / clean）
   look 支持 --profile talk|text|action（按载体，不按片长）" ;;
esac
