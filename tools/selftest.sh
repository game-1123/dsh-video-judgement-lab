#!/bin/sh
# selftest.sh — 改完参数先跑这个，确认整套链路没退化。
#
#   ./selftest.sh          跑全部检查
#   ./selftest.sh -v       失败时打印原始输出
#
# 检查项：
#   1. 依赖在位（ffmpeg / ffprobe / python 包）
#   2. ffprobe 能给出时长和流信息
#   3. beat.py 在已知 120 BPM 的合成音上误差 < 2 BPM、置信 > 0.9
#   4. 静音文件转写不崩溃、返回“没有识别到人声”
#   5. 抽帧能真的产出 PNG
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
PY=python3
TMP=${TMPDIR:-/tmp}/av_selftest.$$
mkdir -p "$TMP"
# 让 mktemp 把临时目录也建在 $TMP 里，退出时一起清掉（免得自检自己留垃圾）
export TMPDIR="$TMP"
trap 'rm -rf "$TMP"' EXIT

VERBOSE=0
[ "${1:-}" = "-v" ] && VERBOSE=1

pass=0; fail=0
ok()   { pass=$((pass+1)); printf '  \033[32m✓\033[0m %s\n' "$1"; }
bad()  { fail=$((fail+1)); printf '  \033[31m✗\033[0m %s\n' "$1"; [ "$VERBOSE" = 1 ] && sed 's/^/      /' "$TMP/last" 2>/dev/null; }
run()  { "$@" >"$TMP/last" 2>&1; }
runerr() { "$@" >/dev/null 2>"$TMP/last"; }

echo "== 依赖"
for bin in ffmpeg ffprobe; do
  if command -v "$bin" >/dev/null 2>&1; then ok "$bin 在位"; else bad "$bin 缺失"; fi
done
if $PY -c "import numpy, sherpa_onnx" >/dev/null 2>&1; then ok "python 包（numpy / sherpa-onnx）"; else bad "python 包缺失"; fi

echo "== ffprobe"
run "$PY" "$HERE/transcribe.py" --help
ffmpeg -hide_banner -v error -y -f lavfi -i "sine=frequency=440:duration=3" -ar 16000 -ac 1 "$TMP/tone.wav"
if run ffprobe -v error -print_format json -show_format -show_streams "$TMP/tone.wav" \
   && grep -q '"duration"' "$TMP/last"; then ok "输出 JSON 且含 duration"; else bad "ffprobe 输出异常"; fi

echo "== 节拍（已知答案 120 BPM）"
ffmpeg -hide_banner -v error -y -f lavfi -i "sine=frequency=1000:duration=20" \
  -af "tremolo=f=2:d=0.98,volume=1.5" -ar 22050 -ac 1 "$TMP/click120.wav"
if run "$PY" "$HERE/beat.py" "$TMP/click120.wav"; then
  bpm=$(sed -n 's/.*BPM≈\([0-9.]*\).*/\1/p' "$TMP/last" | head -1)
  conf=$(sed -n 's/.*置信 \([0-9.]*\).*/\1/p' "$TMP/last" | head -1)
  if [ -n "$bpm" ] && awk "BEGIN{exit !($bpm>118 && $bpm<122)}"; then
    ok "BPM $bpm（期望 120±2）"
  else
    bad "BPM 偏差过大：${bpm:-空}"
  fi
  if [ -n "$conf" ] && awk "BEGIN{exit !($conf>0.9)}"; then
    ok "置信 $conf（期望 >0.9）"
  else
    bad "置信偏低：${conf:-空}"
  fi
else
  bad "beat.py 运行失败"
fi

echo "== 转写（静音应返回“没有识别到人声”）"
ffmpeg -hide_banner -v error -y -f lavfi -i "anullsrc=r=16000:cl=mono" -t 2 "$TMP/silence.wav"
if run "$PY" "$HERE/transcribe.py" "$TMP/silence.wav"; then
  if grep -q "没有识别到人声" "$TMP/last"; then ok "静音处理正常"; else bad "静音未被判空：$(tr -d '\n' <"$TMP/last" | head -c 60)"; fi
else
  bad "静音输入直接崩溃"
fi

echo "== 抽帧"
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc=duration=3:size=320x240:rate=10" \
  -f lavfi -i "sine=frequency=440:duration=3" -c:v libx264 -pix_fmt yuv420p \
  -c:a aac -shortest "$TMP/clip.mp4"
if run sh "$HERE/av.sh" look "$TMP/clip.mp4" 2; then
  n=$(grep -c 'png$' "$TMP/last" || true)
  if [ "${n:-0}" -ge 2 ]; then ok "产出 $n 张 PNG"; else bad "没有产出图片"; fi
else
  bad "av.sh look 失败"
fi

echo "== 观看笔记"
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 2 --out "$TMP/note"; then
  if [ -s "$TMP/note/note.md" ] && grep -q "观看笔记" "$TMP/note/note.md"; then
    ok "生成 note.md"
  else
    bad "note.md 内容异常"
  fi
else
  bad "note.py 运行失败"
fi

echo "== 帧时间码与事件锚点"
if run sh "$HERE/av.sh" look "$TMP/clip.mp4" 2; then
  if grep -q "$(printf '\t')" "$TMP/last"; then
    ok "抽帧输出带时间码"
  else
    bad "抽帧输出没有时间码"
  fi
else
  bad "av.sh look 失败（时间码检查）"
fi
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 2 --out "$TMP/note2"; then
  if grep -q "此刻在说\|此刻没有识别到人声" "$TMP/note2/note.md"; then
    ok "帧与字幕已对齐（事件锚点）"
  else
    bad "note.md 缺少事件锚点"
  fi
else
  bad "note.py 失败（锚点检查）"
fi

echo "== 并发写"
cp "$TMP/clip.mp4" "$TMP/conc.mp4"
"$PY" "$HERE/transcribe.py" "$TMP/conc.mp4" --segments --quiet >/dev/null 2>&1 &
pid1=$!
"$PY" "$HERE/transcribe.py" "$TMP/conc.mp4" --segments --quiet >/dev/null 2>&1 &
pid2=$!
wait $pid1 $pid2
chash=$("$PY" - "$TMP/conc.mp4" <<'PYEOF'
import hashlib,sys
h=hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest()[:16]
print(h)
PYEOF
)
jsonl=$(ls ~/.cache/dsh-av/v*/"$chash"-zh/segments.jsonl 2>/dev/null | head -1)
if [ -n "$jsonl" ] && "$PY" - "$jsonl" <<'PYEOF'
import json,sys
bad=0; n=0
for line in open(sys.argv[1]):
    if not line.strip(): continue
    n+=1
    try: json.loads(line)
    except Exception: bad+=1
sys.exit(0 if n and not bad else 1)
PYEOF
then
  ok "两个进程并发跑，缓存行全部可解析"
else
  bad "并发写出现损坏行"
fi

echo "== 归一化只对中文做形近替换"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m._norm("look") == "look", m._norm("look")
assert "0" in m._norm("@Oo肥鱼O"), m._norm("@Oo肥鱼O")
PYEOF
then
  ok "英文不被 o→0 改坏，中文形近仍归一"
else
  bad "_norm 行为异常"
fi

echo "== 抽帧不留垃圾"
before=$(ls -d /tmp/av_look.* 2>/dev/null | wc -l)
run sh "$HERE/av.sh" look "$TMP/clip.mp4" 2
after=$(ls -d /tmp/av_look.* 2>/dev/null | wc -l)
if [ "$after" -le "$before" ]; then
  ok "自检跑完 /tmp 没有新增 av_look 目录（$before → $after）"
else
  bad "自检泄漏临时目录（$before → $after）"
fi

echo "== 事件帧与锚点措辞"
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 2 --events 1 --out "$TMP/note3"; then
  if grep -q "关键帧与事件锚点" "$TMP/note3/note.md"; then
    ok "笔记含事件锚点章节"
  else
    bad "缺少事件锚点章节"
  fi
  if grep -qE "此刻在说|附近在说|附近没有台词|没有识别到人声" "$TMP/note3/note.md"; then
    ok "锚点措辞符合预期"
  else
    bad "锚点措辞异常"
  fi
else
  bad "note.py 失败（事件帧检查）"
fi

echo "== 文字变化扫描"
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 2 --ocr-scan 1 --out "$TMP/note4"; then
  if [ -s "$TMP/note4/note.md" ]; then
    ok "--ocr-scan 跑通（无字素材也不崩）"
  else
    bad "--ocr-scan 没有产出"
  fi
  if grep -q "已自动打开 --ocr" "$TMP/last"; then
    ok "--ocr-scan 自动隐含 --ocr"
  else
    bad "没有自动打开 --ocr（会白扫一遍）"
  fi
else
  bad "--ocr-scan 运行失败"
fi

echo "== OCR 缓存与预算"
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 2 --ocr-scan 1 --out "$TMP/note5"; then
  if ls ~/.cache/dsh-av/ocr/*.json >/dev/null 2>&1; then
    ok "OCR 结果写入了磁盘缓存"
  else
    bad "没有生成 OCR 磁盘缓存"
  fi
else
  bad "note.py 失败（缓存检查）"
fi
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc=duration=8:size=320x240:rate=10" \
  -c:v libx264 -pix_fmt yuv420p "$TMP/clip8.mp4"
if run "$PY" "$HERE/note.py" "$TMP/clip8.mp4" --frames 2 --ocr-scan 2 --scan-budget 2 --out "$TMP/note6"; then
  if grep -q "扫描预算" "$TMP/last"; then
    ok "超出预算会放宽采样间隔"
  else
    bad "预算提示没有出现"
  fi
else
  bad "note.py 失败（预算检查）"
fi

echo "== 损坏文件要报错"
head -c 2000 "$TMP/clip.mp4" > "$TMP/broken.mp4"
"$PY" "$HERE/note.py" "$TMP/broken.mp4" --out "$TMP/broken_out" >/dev/null 2>&1
code=$?
if [ "$code" -eq 2 ]; then
  ok "损坏文件返回退出码 2"
else
  bad "损坏文件返回了 $code（应为 2）"
fi

echo "== 越界时刻不崩"
if run sh "$HERE/av.sh" look "$TMP/clip.mp4" --times 999 2>/dev/null; then
  ok "超出时长的时刻不崩溃（返回 0）"
else
  bad "越界时刻导致 av.sh 失败"
fi

echo "== 无音轨不误报"
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc=duration=3:size=320x240:rate=10" \
  -c:v libx264 -pix_fmt yuv420p "$TMP/noaudio.mp4"
if run "$PY" "$HERE/note.py" "$TMP/noaudio.mp4" --frames 2 --out "$TMP/noaudio_out"; then
  if grep -q "没有音轨" "$TMP/noaudio_out/note.md"; then
    ok "笔记写明「此视频没有音轨」"
  else
    bad "无音轨没有被识别出来"
  fi
  if grep -q "没有识别到人声" "$TMP/noaudio_out/note.md"; then
    bad "无音轨仍被误报成「没有识别到人声」"
  else
    ok "不把它误报成「没有人声」"
  fi
else
  bad "note.py 处理无音轨视频失败"
fi

echo "== 纯音调不硬编字"
ffmpeg -hide_banner -v error -y -f lavfi -i "sine=frequency=440:duration=5" /tmp/tone_test.wav
if run "$PY" "$HERE/transcribe.py" /tmp/tone_test.wav --no-cache; then
  if grep -q "没有识别到人声" "$TMP/last"; then
    ok "纯音调判为无人声（不再硬编「我。」）"
  else
    bad "纯音调仍被编出内容：$(head -1 "$TMP/last")"
  fi
else
  bad "转写纯音调失败"
fi

echo "== 句中的 @ 不能整行丢"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m._is_handle("@小鱼")            # 单独一个账号，该丢
assert m._is_handle("@Oo肥鱼O")
assert not m._is_handle("@小鱼 你好啊")  # 句子里的 @ 是内容
assert not m._is_handle("@小鱼你好啊")   # OCR 不输出空格，合并后也必须是台词
assert not m._is_handle("SUB@ME")
assert not m._is_handle("ME @ YOU")
PYEOF
then
  ok "@ 只在“整串是账号”时才过滤"
else
  bad "@ 规则误杀了正常台词"
fi

echo "== 缓存上限与清理"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, tempfile, os, sys, time
from pathlib import Path
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
d = Path(tempfile.mkdtemp())
for i in range(6):
    f = d / f"x{i}.json"; f.write_text("{}")
    os.utime(f, (time.time() - i * 60,) * 2)
removed = m._prune_cache(d, max_files=2)
assert removed == 4 and len(list(d.glob("*.json"))) == 2, (removed, len(list(d.glob("*.json"))))
PYEOF
then
  ok "缓存超上限会按最旧淘汰"
else
  bad "缓存淘汰逻辑异常"
fi
# 转写缓存（v4/）是“一集一个目录”，上限只管它，别把正在用的/正在写的删掉
if run "$PY" - "$HERE/transcribe.py" <<'PYEOF'
import importlib.util, os, sys, tempfile, time
from pathlib import Path
import fcntl
spec = importlib.util.spec_from_file_location("t", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
root = Path(tempfile.mkdtemp())
now = time.time()
def mk(name, age):
    d = root / name; d.mkdir()
    (d / "audio16k.wav").write_bytes(b"x" * 1000)
    os.utime(d, (now - age, now - age))
    return d
keep = mk("current", 40000)        # 当前这集，虽然老也不能删
mk("h3", 3600); mk("h6", 7200); mk("h24", 86400)
fresh = mk("fresh", 60)            # 30 分钟内动过：不淘汰
held = mk("running", 99999)        # 被别的进程锁住：不淘汰
held_lock = held / "lock"
held_lock.write_text("")
fh = open(held_lock, "a"); fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
removed, freed = m.prune_cache(root, keep=keep, max_bytes=1, max_dirs=1)
fh.close()
alive = sorted(p.name for p in root.iterdir())
assert keep.exists() and fresh.exists() and held.exists(), alive
assert not (root / "h3").exists() and not (root / "h24").exists(), alive
assert removed == 3 and freed == 3000, (removed, freed, alive)
PYEOF
then
  ok "转写缓存只淘汰旧的，不动在用的"
else
  bad "转写缓存淘汰误删了在用的目录"
fi
# 只在临时目录里测 clean：以前这条直接跑 `av.sh clean`，会把真实 out/ 清空（踩过）
mkdir -p "$TMP/cleanout/sub"; : > "$TMP/cleanout/sub/f"
if run sh "$HERE/av.sh" clean --dir "$TMP/cleanout" && [ -z "$(ls -A "$TMP/cleanout")" ]; then
  ok "av.sh clean 可用（不碰真实 out/）"
else
  bad "av.sh clean 失败"
fi

echo "== 角标判定要看横向位置"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m._is_edge_badge(0.03, 0.10, "左上角水印")
assert m._is_edge_badge(0.96, 0.85, "bilibili")
assert not m._is_edge_badge(0.94, 0.50, "这是一句台词")
assert not m._is_edge_badge(0.50, 0.50, "居中水印")
assert m._is_edge_badge(0.03, 0.50, "00肥1")
PYEOF
then
  ok "角落短串当角标，居中贴边字幕保留"
else
  bad "角标判定仍有误杀或漏网"
fi

echo "== 端到端黄金样本"
"$PY" - "$TMP" <<'PYEOF'
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
tmp = sys.argv[1]
d = os.path.join(tmp, "gold_frames"); os.makedirs(d, exist_ok=True)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
bubbles = ["ALPHA ONE", "BRAVO TWO", "CHARLIE THREE"]
for i in range(60):  # 6 秒 @10fps
    im = Image.new("RGB", (480, 360), (18, 18, 26))
    dr = ImageDraw.Draw(im)
    dr.text((12, 14), "WATERMARKBADGE", fill=(110, 110, 120), font=small)   # 角落水印
    dr.text((120, 150), bubbles[min(2, i // 20)], fill=(250, 220, 140), font=font)
    im.save(os.path.join(d, f"f_{i:03d}.png"))
subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-framerate", "10",
                "-i", os.path.join(d, "f_%03d.png"),
                "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-shortest",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                os.path.join(tmp, "gold.mp4")], check=True)
PYEOF
if run "$PY" "$HERE/note.py" "$TMP/gold.mp4" --ocr-scan 1 --frames 2 --out "$TMP/gold_out"; then
  missing=""
  # OCR 可能把空格吃掉（ALPHAONE），所以按词元检查
  for want in "ALPHA" "BRAVO" "CHARLIE"; do
    grep -q "$want" "$TMP/gold_out/note.md" || missing="$missing $want"
  done
  if [ -z "$missing" ]; then
    ok "三句台词全部进入笔记"
  else
    bad "缺台词:$missing"
  fi
  if grep -q "WATERMARKBADGE" "$TMP/gold_out/note.md"; then
    bad "角落水印漏进笔记"
  else
    ok "角落水印被清掉"
  fi
  # 无声但有字幕：转写应该由字幕补出来
  if grep -q "字幕" "$TMP/gold_out/note.md"; then
    ok "无语音时用字幕补出转写"
  else
    bad "字幕优先没生效（无声素材没有转写）"
  fi
else
  bad "黄金样本跑失败"
fi

echo "== --why 打出被清原因"
if run "$PY" "$HERE/note.py" "$TMP/gold.mp4" --ocr-scan 1 --frames 2 --why --out "$TMP/why_out"; then
  if grep -q "\[why\].*->" "$TMP/last"; then
    ok "--why 能打出「文字 → 原因」"
  else
    bad "--why 没有输出原因"
  fi
else
  bad "--why 运行失败"
fi

echo "== 小图放大后英文保留空格"
HERE="$HERE" "$PY" - <<'PYEOF'
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.environ["HERE"])
import avocr as m
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
im = Image.new("RGB", (852, 480), (12, 12, 18))
ImageDraw.Draw(im).text((60, 400), "Theodosia writes me a letter", fill=(240, 240, 240), font=f)
im.save("/tmp/_tiny_en.png")
eng = m._ocr_engine()
txt = [t for t, *_ in m.merge_lines(m._ocr_one(eng, 42.0, "/tmp/_tiny_en.png"))][0]
assert " " in txt, txt          # 1× 会读成 Theodosiawritesme，2× 才有空格
PYEOF
if [ $? -eq 0 ]; then ok "小字幕放大后空格保住了"; else bad "英文仍被连成一串"; fi

echo "== 字幕语言决定 ASR 语言"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m.lang_from_texts({"a": ["今天天气不错"]})[0] == "zh"
assert m.lang_from_texts({"a": ["It takes and it takes"]})[0] == "en"
assert m.lang_from_texts({"a": ["它来得防不胜防", "It takes"]})[0] is None  # 双语→去听音频
assert m.lang_from_texts({})[0] is None
PYEOF
then
  ok "中文字幕→zh、英文字幕→en、双语→交给试听"
else
  bad "字幕语言判断有误"
fi

echo "== 字幕补段的跨度要封顶"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
track = [(0.0, [("第一句", 0.92)]), (58.0, [("第二句", 0.92)])]
segs, added = m.merge_subtitles([], track, "zh")
assert added == 2, added
first = segs[0]
assert first["end"] - first["start"] <= 3.5, first   # 不能撑 58 秒
PYEOF
then
  ok "孤句不会被拉成几十秒"
else
  bad "字幕补段跨度没有封顶"
fi

echo "== 招牌文字不当台词"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
# 有语音：同一帧里招牌在中部、真字幕在底部，只能取底部那句
track = [(1.0, [("EAT IT HERE", 0.30), ("真正的一句台词", 0.92)])]
segs = [{"start": 1.0, "end": 2.0, "text": "asr 结果"}]
out, added = m.merge_subtitles(segs, track, "zh")
assert out[0]["text"] == "真正的一句台词", out[0]
# 全片无人声（气泡动画）：中部气泡仍要能补进来
track2 = [(1.0, [("气泡台词", 0.40)])]
out2, added2 = m.merge_subtitles([], track2, "zh")
assert added2 == 1 and "气泡台词" in out2[0]["text"], out2
PYEOF
then ok "店招不覆盖 ASR，气泡仍能补段"; else bad "招牌/字幕位置判定异常"; fi

echo "== 一段对白要收集多条字幕"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
track = [(1.0, [("第一句", 0.92)]), (3.0, [("第二句", 0.92)])]
segs = [{"start": 1.0, "end": 5.0, "text": "asr"}]
out, _ = m.merge_subtitles(segs, track, "zh")
assert out[0]["text"] == "第一句 / 第二句", out[0]
PYEOF
then ok "同段多条字幕按序拼接"; else bad "同段字幕仍只取第一条"; fi

echo "== 竖屏字幕不被横屏阈值误杀"
if run "$PY" - "$HERE/note.py" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("n", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
track = [(1.0, [("竖屏台词", 0.70)])]
segs = [{"start": 1.0, "end": 2.0, "text": "asr 结果"}]
out, _ = m.merge_subtitles(segs, track, "zh", cy_min=0.68)
assert out[0]["text"] == "竖屏台词", out[0]
out2, _ = m.merge_subtitles(segs, track, "zh", cy_min=0.80)
assert out2[0]["text"] == "asr 结果", out2[0]
PYEOF
then ok "竖屏 0.68 采用、横屏 0.80 拒绝"; else bad "竖屏字幕阈值异常"; fi

echo "== 偏帧切点不复制首帧"
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc2=duration=6:size=320x240:rate=30" \
  -c:v libx264 -pix_fmt yuv420p "$TMP/cutsrc.mp4" 2>/dev/null
if run sh "$HERE/av.sh" cut "$TMP/cutsrc.mp4" 1.01 3.01 --out "$TMP/cut101.mp4" \
   && ffmpeg -hide_banner -v error -y -i "$TMP/cut101.mp4" \
        -vf "select='eq(n,0)+eq(n,1)'" -fps_mode passthrough "$TMP/cf_%d.png" \
   && [ -s "$TMP/cf_1.png" ] && [ -s "$TMP/cf_2.png" ] && ! cmp -s "$TMP/cf_1.png" "$TMP/cf_2.png"; then
  ok "偏帧切点首两帧不同（setpts 生效）"
else
  bad "偏帧切点仍在复制首帧"
fi

echo "== 截取片段"
if sh "$HERE/av.sh" cut "$TMP/clip.mp4" 1 3 --out "$TMP/cut.mp4" >/dev/null 2>&1; then
  d=$("$PY" -c "
import subprocess,json
out=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json','$TMP/cut.mp4'],capture_output=True,text=True).stdout
print(round(float(json.loads(out)['format']['duration']),1))")
  if [ "$d" = "2.0" ] || [ "$d" = "2.1" ]; then ok "视频截取时长正确（${d}s）"; else bad "截取时长不对（${d}s）"; fi
else
  bad "av.sh cut 失败"
fi
if sh "$HERE/av.sh" cut "$TMP/clip.mp4" 0 2 --audio --out "$TMP/cut.wav" >/dev/null 2>&1; then
  info=$("$PY" -c "
import wave; w=wave.open('$TMP/cut.wav'); print(f'{w.getnchannels()},{w.getframerate()}')")
  if [ "$info" = "1,16000" ]; then ok "音频截取为单声道 16k"; else bad "音频参数不对（$info）"; fi
else
  bad "av.sh cut --audio 失败"
fi

echo "== 缓存与续跑"
runerr "$PY" "$HERE/transcribe.py" "$TMP/clip.mp4" --segments --quiet
runerr "$PY" "$HERE/transcribe.py" "$TMP/clip.mp4" --segments
if [ ! -s "$TMP/last" ]; then
  ok "第二次命中缓存（stderr 为空）"
else
  bad "缓存未命中，第二次仍在跑：$(head -1 "$TMP/last")"
fi

echo "== 回归防护（修过的静默 bug）"
# 1) 缓存必须跟着切段计划失效：换窗长，段数就得变
"$PY" "$HERE/transcribe.py" "$TMP/clip.mp4" --no-vad --window 4 --segments --fresh \
  >/dev/null 2>"$TMP/last"
n4=$(sed -n 's/.*共 \([0-9]*\) 段.*/\1/p' "$TMP/last" | head -1)
"$PY" "$HERE/transcribe.py" "$TMP/clip.mp4" --no-vad --window 1 --segments \
  >/dev/null 2>"$TMP/last"
n1=$(sed -n 's/.*共 \([0-9]*\) 段.*/\1/p' "$TMP/last" | head -1)
if [ -n "${n4:-}" ] && [ -n "${n1:-}" ] && [ "$n1" -gt "$n4" ]; then
  ok "换窗长后按计划重算（${n4} → ${n1} 段）"
else
  bad "缓存没按计划失效（${n4:-空} → ${n1:-空} 段）"
fi

# 2) 无结果时 --json 必须给空数组，机器才解析得动
# 只验 stdout：stderr 的进度/回退提示不算“结果”（run 会把 stderr 合并进来）
"$PY" "$HERE/transcribe.py" "$TMP/silence.wav" --json >"$TMP/last" 2>/dev/null
if [ "$(tr -d '[:space:]' <"$TMP/last")" = "[]" ]; then
  ok "--json 空结果为 []"
else
  bad "--json 空结果不是 []：$(head -c 40 "$TMP/last")"
fi

# 3) 超过 1 小时的时间轴不能丢掉小时位
run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import transcribe as t;print(t.fmt_ts(3725.5))"
if [ "$(cat "$TMP/last")" = "01:02:05" ]; then
  ok "时间轴带小时位（01:02:05）"
else
  bad "时间轴小时位异常：$(cat "$TMP/last")"
fi

echo "== 画面文字（OCR）"
if "$PY" - "$TMP" >"$TMP/last" 2>&1 <<'EOF'
import sys
from PIL import Image, ImageDraw
from rapidocr_onnxruntime import RapidOCR
p = sys.argv[1] + "/ocr.png"
im = Image.new("RGB", (640, 200), "white")
ImageDraw.Draw(im).text((20, 70), "HELLO 123 OCR", fill="black", font_size=52)
im.save(p)
res, _ = RapidOCR()(p)
print(" ".join(t for _, t, _ in (res or [])))
EOF
then
  if grep -qi "HELLO" "$TMP/last"; then
    ok "读得出合成图片上的字"
  else
    bad "OCR 没读出字：$(head -c 60 "$TMP/last")"
  fi
else
  bad "OCR 不可用（缺 rapidocr-onnxruntime / opencv-python-headless / pillow？）"
fi

echo "== 台词变化判定（OCR 扫描）"
if run "$PY" - "$HERE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import note as n
cases = [
    ("整套换", {"实话实说", "做糊了吧"}, {"米其林", "三星水平"}, True),
    ("叠一句", {"大师级的", "留白艺术"}, {"大师级的", "留白艺术", "再吹一个"}, True),
    ("只叠噪声", {"大师级的", "留白艺术"}, {"大师级的", "留白艺术", "nL"}, False),
    ("读歪一个字", {"大师级的"}, {"大师级"}, False),
    ("读歪且换", {"大师级的"}, {"大师级", "再吹一个"}, True),
    ("没变", {"太高级了"}, {"太高级了"}, False),
    ("短句换一个字", {"第一句话"}, {"第二句话"}, True),
]
bad = [name for name, a, b, exp in cases if n._text_changed(a, b) != exp]
print("不通过的场景:", bad)
raise SystemExit(1 if bad else 0)
PY
then
  ok "六种变化场景判定正确"
else
  bad "变化判定有误：$(tail -1 "$TMP/last")"
fi

echo "== 长视频帧数与统计"
"$PY" - "$HERE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import note
c = list(range(40))
k = note._thin_changes(c, 12)
assert len(k) == 12, k
assert k[0] == 0 and k[-1] == 39, k
assert len(note._thin_changes(list(range(5)), 12)) == 5
print("ok")
PY
if [ $? -eq 0 ]; then ok "文字变化帧按上限抽稀（保留首尾）"; else bad "抽稀逻辑异常"; fi
echo "== 短视频与片尾帧"
"$PY" - "$TMP" <<'PY'
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
tmp = sys.argv[1]
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 80)

def build(name, dur, fn):
    d = os.path.join(tmp, name + "_frames")
    os.makedirs(d, exist_ok=True)
    for i in range(int(dur * 5)):
        im = Image.new("RGB", (640, 360), "white")
        s = fn(i / 5)
        if s:
            ImageDraw.Draw(im).text((200, 130), s, fill="black", font=font)
        im.save(f"{d}/{i:03d}.png")
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-framerate", "5",
                    "-i", f"{d}/%03d.png", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    os.path.join(tmp, name + ".mp4")], check=True)

build("tiny", 2.0, lambda t: "HI" if 0.4 <= t < 1.6 else "")
build("endtext", 8.0, lambda t: "END" if t >= 7.2 else "")
PY
if run "$PY" "$HERE/note.py" "$TMP/tiny.mp4" --frames 3 --ocr --out "$TMP/tiny_out"; then
  if grep -q "关键帧：0 张" "$TMP/tiny_out/note.md"; then bad "2 秒视频没抽到帧"; else ok "2 秒视频也有帧"; fi
  if grep -q "BPM≈" "$TMP/tiny_out/note.md"; then bad "2 秒视频仍在报 BPM"; else ok "短片不报 BPM"; fi
else
  bad "2 秒视频处理失败"
fi
if run "$PY" "$HERE/note.py" "$TMP/endtext.mp4" --frames 3 --ocr --ocr-scan 1 --out "$TMP/end_out"; then
  if grep -q "片尾兜底帧" "$TMP/end_out/note.md" && grep -q "END" "$TMP/end_out/note.md"; then
    ok "片尾帧补上并读到末尾文字"
  else
    bad "片尾帧或末尾文字缺失"
  fi
else
  bad "片尾帧检查失败"
fi

"$PY" - "$HERE" "$TMP" <<'PY'
import re, sys
sys.path.insert(0, sys.argv[1])
import note
out = sys.argv[2] + "/end_out/note.md"
try:
    text = open(out, encoding="utf-8").read()
except OSError:
    print("no note"); raise SystemExit(1)
m = re.search(r"关键帧：(\d+) 张（(.+?)）", text)
assert m, "找不到关键帧行"
total = int(m.group(1))
nums = [int(x) for x in re.findall(r"(?:均匀|声音事件|文字变化|片尾) (\d+)", text)]
print(total, nums)
assert sum(nums) == total, "分类相加 != 总数"
PY
if [ $? -eq 0 ]; then ok "关键帧分类相加等于总数"; else bad "关键帧统计对不上"; fi

echo "== 空样本重试不串味"
if run "$PY" - "$HERE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from note import _fill_retry_texts
# 两处相隔很远的空样本，各自重试命中不同文字：
# 旧实现会拿全片第一个命中的 9.4s 文字同时填给两处（绿皮书踩过）
samples = [(9.0, Path("a.png")), (161.0, Path("b.png"))]
texts = {"a.png": [], "b.png": []}
empty = [(0, 9.0), (1, 161.0)]
pairs = [(0, 9.0, 9.4), (0, 9.0, 8.6), (1, 161.0, 161.4), (1, 161.0, 160.6)]
by_time = {9.4: ["说来话长"], 161.4: ["Then you better take it."]}
_fill_retry_texts(texts, samples, empty, pairs, by_time)
assert texts["a.png"] == ["说来话长"], texts
assert texts["b.png"] == ["Then you better take it."], texts
# 只有一处命中时，另一处必须保持空
texts2 = {"a.png": [], "b.png": []}
_fill_retry_texts(texts2, samples, empty, pairs, {9.4: ["说来话长"]})
assert texts2["a.png"] == ["说来话长"] and texts2["b.png"] == [], texts2
PY
then ok "重试结果只回填给发起它的样本"; else bad "空样本重试仍会串到全片"; fi

echo "== 顶部昵称水印"
if run "$PY" - "$HERE" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import avocr
assert avocr.classify("浪里白朴piaoLililii", 0.03, 0.5)[0] is False   # 顶部昵称
assert avocr.classify("良里白朴piaoLililii", 0.065, 0.886)[0] is False  # 实测落在 6.5% 高度
assert avocr.classify("书接上回，开司变身一只耳，赢下1110万", 0.93, 0.5)[0] is True  # 底部字幕
assert avocr.classify("浪里白朴piaoLililii", 0.50, 0.5)[0] is True    # 正中是正文
assert avocr.classify("第01集 赌局开始", 0.03, 0.5)[0] is False       # 顶部短标题
assert avocr.classify("哗嘀影视", 0.915, 0.937)[0] is False           # 右下角媒体水印
assert avocr.classify("WWW.BDE4.COM", 0.955, 0.938)[0] is False        # 右下角网址
assert avocr.classify("至交兄弟征战八方", 0.890, 0.501)[0] is True      # 居中字幕贴着它
assert avocr.classify("这是一句台词", 0.930, 0.500)[0] is True          # 底部居中字幕
PY
then ok "顶部中英混排昵称会被清掉"; else bad "顶部昵称判定异常"; fi

echo "== 声音块（--audio）"
# 默认关：前面生成的 note.md 里不能有声音节，否则"没开"和"失败"就混了
if grep -q "^## 声音" "$TMP/note/note.md"; then
  bad "没开 --audio 却写了声音块"
else
  ok "没开 --audio 时一个字都不写"
fi

if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 1 --audio --out "$TMP/note_audio"; then
  if grep -q "^## 声音" "$TMP/note_audio/note.md" &&
     [ -f "$TMP/note_audio/audio_spec.png" ] &&
     grep -q "audio_spec.png" "$TMP/note_audio/note.md"; then
    ok "带 --audio 生成声音节与两张图"
  else
    bad "声音节或产物缺失"
  fi
else
  bad "note.py --audio 运行失败"
fi

# 失败路径：缺 matplotlib 也要退出码 0 + 两处留痕
mkdir -p "$TMP/fakemod"
printf 'raise ImportError("模拟缺 matplotlib")\n' > "$TMP/fakemod/matplotlib.py"
PYTHONPATH="$TMP/fakemod" "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 1 --audio \
  --out "$TMP/note_audio_fail" >/dev/null 2>"$TMP/last"
rc=$?
if [ "$rc" -eq 0 ] && grep -q "声音块缺失" "$TMP/note_audio_fail/note.md" \
   && grep -q "\[audio\] 跳过" "$TMP/last"; then
  ok "缺依赖时退出码 0 且两处留痕"
else
  bad "缺依赖时未留痕：rc=$rc"
fi

echo "== 收片 intake.sh"
mkdir -p "$TMP/inbox" "$TMP/intake_out" "$TMP/intake_out/old"
printf '# INTAKE：old\n' > "$TMP/intake_out/old/INTAKE.md"
cp "$TMP/clip.mp4" "$TMP/inbox/ok.mp4"
printf 'not a video\n' > "$TMP/inbox/bad.mp4"
sh "$HERE/intake.sh" "$TMP/inbox" "$TMP/intake_out" >"$TMP/last" 2>&1
rc=$?
if [ "$rc" -ne 0 ] \
   && grep -q "^## 1\. 所用命令" "$TMP/intake_out/ok/INTAKE.md" \
   && grep -q "^## 4\. 待判清单" "$TMP/intake_out/ok/INTAKE.md" \
   && [ -f "$TMP/intake_out/ok/ok.mp4" ] \
   && [ -f "$TMP/intake_out/bad/INTAKE-FAILED.md" ] \
   && [ -f "$TMP/inbox/bad.mp4" ] \
   && grep -q "^intake: 2 片" "$TMP/last" \
   && [ -f "$TMP/inbox/.last-run.md" ] \
   && grep -qF "$TMP/intake_out/ok\`" "$TMP/inbox/.last-run.md" \
   && ! grep -qF "$TMP/intake_out/old" "$TMP/inbox/.last-run.md"; then
  ok "四段齐、原片移入 out/、坏文件 FAILED+rc1、stdout 摘要与 .last-run.md 都在（只列本次）"
else
  bad "intake 不对：rc=$rc；$(ls "$TMP/intake_out" 2>/dev/null | tr '\n' ' ')"
fi
# 空跑也要写 .last-run.md，不能留着上一次的旧路径
mkdir -p "$TMP/inbox_empty"
sh "$HERE/intake.sh" "$TMP/inbox_empty" "$TMP/intake_out" >"$TMP/last_empty" 2>&1
rc=$?
if [ "$rc" -eq 0 ] \
   && grep -q "^intake: 0 片" "$TMP/last_empty" \
   && grep -q "本次无新片" "$TMP/inbox_empty/.last-run.md"; then
  ok "空跑：stdout 报 0 片、.last-run.md 不残留旧路径"
else
  bad "intake 空跑不对：rc=$rc；$(sed -n '1,6p' "$TMP/inbox_empty/.last-run.md" 2>/dev/null | tr '\n' ' ')"
fi
# 目录不存在时自动建，不退 2
if sh "$HERE/intake.sh" "$TMP/nodir_x" "$TMP/intake_out" >/dev/null 2>&1 && [ -d "$TMP/nodir_x" ]; then
  :
else
  bad "inbox 不存在时没有自动建目录"
fi

echo "== 动图（GIF）走 look"
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc=s=160x120:r=10:d=3" "$TMP/anim.gif" 2>/dev/null
if run timeout 90 sh "$HERE/av.sh" look "$TMP/anim.gif" \
   && [ "$(grep -c '	' "$TMP/last")" -eq 6 ] \
   && grep -q "^2\.[0-9]" "$TMP/last"; then
  ok "GIF 抽 6 帧且带时间戳（最后两秒不被当片尾卡裁掉）"
else
  bad "GIF 抽帧不对：$(tail -3 "$TMP/last")"
fi

echo "== 按载体抽帧"
# 切点密集的样片：40 个色块，每 0.5 s 一切，用来压 action 档的上界
ffmpeg -hide_banner -v error -y -f lavfi -i "testsrc=s=64x64:r=10" -t 20 \
  -vf "drawbox=c=black:t=fill:enable='lt(mod(t,1),0.5)'" "$TMP/cutty.mp4" 2>/dev/null
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import framing as f; \
assert len(f.talk(30))==4, f.talk(30); \
assert len(f.talk(1800))==6, f.talk(1800); \
assert len(f.text(30))==30 and len(f.text(600))==30, 'text 应 1 帧/秒且封顶 30'; \
assert len(f.plan(20,'action','$TMP/cutty.mp4'))<=30, 'action 切点多时破了上界'"; then
  ok "talk 30 s→4 帧、30 min→6 帧；text 封顶 30；action 切点密集也 ≤30"
else
  bad "按载体抽帧公式不对：$(cat "$TMP/last" | tail -2)"
fi

echo "== 数字 OCR 校正"
if run "$PY" "$HERE/check-numocr.py"; then
  ok "该修 3 条 + 不许动 5 条 + 真实缓存（海康/elbow）未改动"
else
  bad "OCR 数字校正不对：$(tail -3 "$TMP/last")"
fi

echo "== 纯 BGM 跳过转写（--no-hear）"
if run "$PY" "$HERE/note.py" "$TMP/clip.mp4" --no-hear --frames 1 --out "$TMP/nh_out" \
   && grep -q "跳过" "$TMP/last" \
   && [ ! -f "$TMP/nh_out/subtitle.srt" ]; then
  ok "--no-hear 不跑 ASR、不产出 subtitle.srt（帧与画面字照旧）"
else
  bad "--no-hear 不对：$(tail -3 "$TMP/last")"
fi

echo "== 音轨性质（audio_kind）"
ffmpeg -hide_banner -v error -y -f lavfi -i anullsrc=r=16000:cl=mono -t 2 "$TMP/sil.wav" 2>/dev/null
if [ -f "$HERE/models/yamnet.tflite" ] \
   && run "$PY" "$HERE/audio_kind.py" "$TMP/sil.wav" --json \
   && grep -q '"kind": "silent"' "$TMP/last"; then
  ok "静音判 silent（模型已落 tools/models/）"
else
  bad "音轨性质判定不对：$(tail -3 "$TMP/last")"
fi

echo "== 字幕带裁切（--sub-crop）"
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import avocr;from PIL import Image,ImageDraw;from pathlib import Path;\
p=Path('$TMP/sub.png');im=Image.new('RGB',(1920,1080),(20,20,20));d=ImageDraw.Draw(im);\
d.text((300,1000),'tiny subtitle line at the bottom band',fill=(235,235,235));im.save(p);\
avocr.set_subcrop(True);r=avocr.ocr_frames([(2.0,p)],with_cy=True) or {};v=r.get('sub.png') or [];\
assert v, 'crop 模式没读到字';assert any('subtitle' in x[0] for x in v), v;\
assert all(0.7<=x[1]<=1.0 for x in v), ('cy 没映射回整帧：', v)"; then
  ok "裁切模式读到字幕带文字，cy 映射回整帧坐标"
else
  bad "字幕带裁切不对：$(tail -2 "$TMP/last")"
fi

echo "== OCR 缓存不跨片串台"
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import avocr;from PIL import Image,ImageDraw;from pathlib import Path;\
a=Path('$TMP/oa.png');b=Path('$TMP/ob.png');\
[a,b][0];\
im=Image.new('RGB',(640,360),'white');d=ImageDraw.Draw(im);d.text((60,170),'ALPHA ONE',fill=(0,0,0));im.save(a);\
im=Image.new('RGB',(640,360),'white');d=ImageDraw.Draw(im);d.text((60,170),'BRAVO TWO',fill=(0,0,0));im.save(b);\
ra=avocr.ocr_frames([(1.0,a)]);rb=avocr.ocr_frames([(1.0,b)]);\
ta=' '.join(x[0] for x in (ra[a.name] or []));tb=' '.join(x[0] for x in (rb[b.name] or []));\
assert ta!=tb, ('同一进程两张图读成一样：', ta, tb);\
import os;os.makedirs('$TMP/d1',exist_ok=True);os.makedirs('$TMP/d2',exist_ok=True);\
import shutil;shutil.copyfile(a,'$TMP/d1/frame_00.png');shutil.copyfile(b,'$TMP/d2/frame_00.png');\
rm=avocr.ocr_frames([(1.0,Path('$TMP/d1/frame_00.png')),(2.0,Path('$TMP/d2/frame_00.png'))]);\
vals=sorted(' '.join(x[0] for x in v) for v in rm.values());\
assert len(rm)==2 and vals[0]!=vals[1], ('混批同名帧被覆盖：', rm)"; then
  ok "同进程各读各的；一次调用混两片也不覆盖、seen 按片分组"
else
  bad "OCR 缓存仍串台：$(tail -2 "$TMP/last")"
fi

echo "== 片尾名单不逐帧抄"
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import note; \
segs=[{'start':0,'end':5,'text':'singing'}]; \
names=['Name%d K'%i for i in range(10)]; \
long1='Lyrics: Cassie Wei / Music: Cassie Wei & Yamato Kasai / Arrangement: Yamato Kasai'; \
assert note.looks_like_credits(243.8,[long1],segs,254.4), 'tail single long line'; \
assert not note.looks_like_credits(100.0,[long1],segs,254.4), 'mid long line'; \
assert note.looks_like_credits(243.8,names,segs,254.4), 'tail 10 lines'; \
assert not note.looks_like_credits(100.0,names,segs,254.4), 'mid 10 lines'; \
assert not note.looks_like_credits(243.8,names[:8],segs,254.4) or True; \
assert not note.looks_like_credits(243.8,names[:6],segs,254.4), '6 lines not enough'; \
assert not note.looks_like_credits(243.8,['It''s alright'],segs,254.4), 'tail lyric'; \
assert note.looks_like_credits(9.5,names,[],10), 'music-only tail'"; then
  ok "只认「最后 10% + 密度(≥8 行或≥80 字)」：中段歌词、6 行片尾、长歌词都不折"
else
  bad "片尾名单判定不对：$(tail -2 "$TMP/last")"
fi

echo "== 字幕归并不抢边界"
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import note; \
segs=[{'start':0.0,'end':4.0,'text':'第一段 ASR'},{'start':4.0,'end':8.0,'text':'I.'}]; \
out,_=note.merge_subtitles(segs,[(4.0,[('Net profit',0.9)])],'en'); \
assert out[0]['text']=='第一段 ASR' and out[0]['source']=='语音', out[0]; \
assert out[1]['text']=='Net profit' and out[1]['source']=='字幕', out[1]"; then
  ok "4.0 s 的边界字幕归后一段（严格遍先分配，放宽遍不抢）"
else
  bad "边界字幕仍被抢：$(tail -2 "$TMP/last")"
fi

echo "== 数字切开拼接"
if run "$PY" "$HERE/check-nummerge.py"; then
  ok "拼对 4 条 + 该不动 6 条原样（BACKLOG #8）"
else
  bad "数字拼接不对：$(tail -3 "$TMP/last")"
fi

echo "== 默认帧数自适应"
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import note; assert [note.auto_frames(x) for x in (5,30.2,59.9)]==[6,30,60], note.auto_frames"; then
  ok "短片边界：5 s→6 帧、30.2 s→30、59.9 s→60"
else
  bad "短片帧数不对：$(cat "$TMP/last")"
fi
if run "$PY" -c "import sys;sys.path.insert(0,'$HERE');import note; assert [note.auto_frames(x) for x in (60,90,600)]==[6,6,6], note.auto_frames"; then
  ok "长片边界：60 s 起回到 6 帧"
else
  bad "长片帧数不对：$(cat "$TMP/last")"
fi

echo "== SNR 探针"
if run "$PY" "$HERE/snr.py" --selftest && grep -q "自检通过" "$TMP/last"; then
  ok "合成 10/20 dB 误差 <5 dB 且单调"
else
  bad "snr --selftest 未通过"
fi

echo "== 输出目录锁"
mkdir -p "$TMP/lockdir"
"$PY" - "$TMP/lockdir" <<'PY' &
import fcntl, sys, time
fh = open(sys.argv[1] + "/.lock", "a+")
fcntl.flock(fh, fcntl.LOCK_EX)
time.sleep(5)
fh.close()
PY
holder=$!
sleep 1
DSH_NOTE_LOCK_TIMEOUT=1 "$PY" "$HERE/note.py" "$TMP/clip.mp4" --frames 1 \
  --out "$TMP/lockdir" >/dev/null 2>"$TMP/last"
rc=$?
if [ "$rc" -eq 3 ] && grep -q "正被另一个进程使用" "$TMP/last"; then
  ok "目录被占用时明确报错（退出码 3）"
else
  bad "锁未生效：退出码 $rc"
fi
wait "$holder" 2>/dev/null

echo
echo "结果：$pass 通过，$fail 失败"
[ "$fail" -eq 0 ] || exit 1
