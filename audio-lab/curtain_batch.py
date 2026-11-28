#!/usr/bin/env python3
"""批量音幕：把一个目录里所有音频/视频都铺成音幕，并生成索引页。

    python3 curtain_batch.py music/                    # 只标静音
    python3 curtain_batch.py music/ --asr              # 额外标对白（慢，按分钟算）
    python3 curtain_batch.py music/ --out out/batch_music

产物（默认 out/batch_<目录名>/）：
    index.html        缩略图 + 每个文件的页链接（手机浏览器能直接翻）
    index.json        机器读：每个文件的页表、耗时、失败原因
    curtain_*.webp    各文件的目录页与正文页

单个文件失败不中断整批，原因写进 index.json 的 failures，并在终端打一行。
"""
import argparse
import html
import json
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PY = sys.executable
EXTS = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".wav", ".m4a", ".mp3", ".flac", ".ogg"}


def run_curtain(src: Path, name: str, out: Path, pps: float, page: float,
                fmt: str, annot: Path | None) -> dict:
    cmd = [PY, str(HERE / "curtain.py"), str(src), "--name", name, "--out", str(out),
           "--page", str(page), "--format", fmt]
    if pps is not None:
        cmd += ["--pps", str(pps)]
    if annot:
        cmd += ["--annot", str(annot)]
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        tail = (r.stderr or "").strip().splitlines()
        msg = tail[-1] if tail else "渲染失败"
        if "ffmpeg" in msg or "CalledProcessError" in msg:
            msg = "解码失败（文件损坏或格式不支持）"
        raise RuntimeError(msg[:120])
    meta = json.loads((out / f"curtain_{name}.json").read_text(encoding="utf-8"))
    meta["wall_s"] = round(time.perf_counter() - t0, 1)
    return meta


def run_annot(src: Path, name: str, out: Path, asr: bool) -> Path | None:
    existing = out / f"annot_{name}.json"
    if existing.exists() and existing.stat().st_mtime >= src.stat().st_mtime:
        return existing                      # 源没改就复用，省掉整段 ASR
    cmd = [PY, str(HERE / "make_annot.py"), str(src), "--name", name, "--out", str(out)]
    if asr:
        cmd.append("--asr")
    r = subprocess.run(cmd, capture_output=True, text=True)
    p = out / f"annot_{name}.json"
    return p if r.returncode == 0 and p.exists() else None


def make_sheet(rows: list[dict], out: Path, cols: int = 4) -> Path:
    """把各文件的目录页拼成一张总览图——手机上是看图，不是开网页。"""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype("/system/fonts/NotoSansCJK-Regular.ttc", 30)
    small = ImageFont.truetype("/system/fonts/NotoSansCJK-Regular.ttc", 20)
    legend = ImageFont.truetype("/system/fonts/NotoSansCJK-Regular.ttc", 30)
    cell_w, pad, label_h = 300, 18, 52
    thumbs = []
    for r in rows:
        pages = r["pages"]
        cover = pages[0]["file"] if pages and pages[0].get("cover") else pages[0]["file"]
        im = Image.open(cover).convert("RGB")
        im = im.resize((cell_w, int(im.height * cell_w / im.width)), Image.LANCZOS)
        thumbs.append((r, im, im.height))
    rows_n = (len(thumbs) + cols - 1) // cols
    cell_h = max((h for _, _, h in thumbs), default=200)
    H = 150 + rows_n * (cell_h + label_h + pad) + pad
    W = cols * (cell_w + pad) + pad
    canvas = Image.new("RGB", (W, H), (18, 18, 20))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 14), f"音幕总览 · {out.name}", font=font, fill=(235, 235, 235))
    d.text((W - pad, 22), "每块高度已统一，纵向密度不能跨块比较", font=small,
           fill=(140, 140, 150), anchor="ra")
    # 共享图例：画在图外，不压任何数据
    ly = 56
    d.rectangle([pad, ly + 4, pad + 20, ly + 24], fill=(40, 210, 230))
    d.text((pad + 30, ly), "青条 = 有人说话", font=legend, fill=(225, 225, 230))
    # 灰阶色标：暗=轻，亮=响（横向渐变，不是竖轴刻度）
    for i in range(120):
        g = int(30 + i * 1.8)
        d.line([(pad + 330 + i, ly + 4), (pad + 330 + i, ly + 24)], fill=(g, g, g))
    d.text((pad + 460, ly), "右条灰阶：暗 = 轻，亮 = 响", font=legend, fill=(225, 225, 230))
    d.text((pad + 30, ly + 38), "越黑 = 能量越弱，不是没有　｜　每图响度各自拉伸，不能跨图比",
           font=legend, fill=(170, 170, 180))
    for i, (r, im, h) in enumerate(thumbs):
        cx = pad + (i % cols) * (cell_w + pad)
        cy = 150 + (i // cols) * (cell_h + label_h + pad)
        canvas.paste(im, (cx, cy))
        name = r["name"]
        d.text((cx, cy + cell_h + 4), name[:18], font=small, fill=(220, 220, 225))
        n_content = sum(1 for x in r["pages"] if not x.get("cover"))
        d.text((cx, cy + cell_h + 26),
               f'{r["duration_s"] / 60:.1f} 分钟 · {n_content} 页 + 目录',
               font=small, fill=(140, 140, 150))
    png = out / "overview.png"
    canvas.save(png, optimize=True)
    return png


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out")
    ap.add_argument("--pps", type=float, default=None,
                    help="不传就用 curtain.py 的默认（18）")
    ap.add_argument("--page", type=float, default=60)
    ap.add_argument("--format", default="webp", choices=["png", "webp", "jpg"])
    ap.add_argument("--asr", action="store_true")
    ap.add_argument("--sheet-only", action="store_true",
                    help="不重新渲染，只按现有 index.json 重拼总览图")
    a = ap.parse_args()

    d = Path(a.dir).resolve()
    if not d.is_dir():
        raise SystemExit(f"不是目录：{d}")
    files = sorted(p for p in d.iterdir() if p.suffix.lower() in EXTS)
    if not files:
        raise SystemExit(f"{d} 里没有可处理的音频/视频")

    out = Path(a.out).resolve() if a.out else HERE / "out" / f"batch_{d.name}"
    out.mkdir(parents=True, exist_ok=True)

    if a.sheet_only:
        idx0 = json.loads((out / "index.json").read_text(encoding="utf-8"))
        sheet = make_sheet(idx0["files"], out)
        print(json.dumps({"sheet": str(sheet),
                          "kb": round(sheet.stat().st_size / 1024, 1)},
                         ensure_ascii=False, indent=2))
        return 0

    rows, failures = [], []
    t0 = time.perf_counter()
    for i, f in enumerate(files, 1):
        name = f.stem
        print(f"[{i}/{len(files)}] {f.name}", file=sys.stderr)
        try:
            annot = run_annot(f, name, out, a.asr)
            meta = run_curtain(f, name, out, a.pps, a.page, a.format, annot)
            rows.append({"name": name, "src": str(f), "pages": meta["files"],
                         "duration_s": meta["duration_s"], "wall_s": meta["wall_s"],
                         "annot": str(annot) if annot else None})
        except Exception as e:
            failures.append({"file": str(f), "error": str(e)[:200]})
            print(f"  ✗ {e}", file=sys.stderr)

    total = round(time.perf_counter() - t0, 1)
    idx = {"dir": str(d), "files": rows, "failures": failures, "total_wall_s": total}
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=2),
                                    encoding="utf-8")

    def thumb(cover: Path, name: str) -> Path:
        """索引页只放 240 px 宽小图，一屏能看四条；点开才是原尺寸目录页。"""
        dst = out / f"thumb_{name}.webp"
        im = Image.open(cover)
        w = 240
        im.resize((w, max(1, int(im.height * w / im.width))), Image.LANCZOS).save(
            dst, "WEBP", quality=72, method=4)
        return dst

    cards = []
    for r in rows:
        pages = r["pages"]
        cover = pages[0]["file"] if pages and pages[0].get("cover") else pages[0]["file"]
        th = thumb(Path(cover), r["name"])
        r["thumb"] = str(th)
        links = " · ".join(
            f'<a href="{html.escape(Path(x["file"]).name)}">'
            f'{"目录" if x.get("cover") else x["page"]}</a>' for x in pages)
        cards.append(f"""<section>
  <h2>{html.escape(r["name"])} <small>{r["duration_s"]:.0f}s ·
  {sum(1 for x in pages if not x.get("cover"))} 页 + 目录</small></h2>
  <a href="{html.escape(Path(cover).name)}"><img src="{html.escape(th.name)}" alt="" loading="lazy"></a>
  <p>{links}</p>
</section>""")
    fails_html = "".join(f"<li>{html.escape(x['file'])}：{html.escape(x['error'])}</li>"
                         for x in failures)
    (out / "index.html").write_text(f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>音幕 · {html.escape(d.name)}</title>
<style>
body{{background:#111;color:#ddd;font:15px/1.5 system-ui;margin:0;padding:12px;max-width:720px}}
main{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
section{{margin:0}} img{{width:100%;border-radius:6px;display:block}}
@media(max-width:360px){{main{{grid-template-columns:1fr}}}}
h2{{font-size:18px;margin:0 0 8px}} small{{color:#888;font-weight:400}}
a{{color:#7fb8e6;text-decoration:none}} p{{margin:8px 0 0;color:#9ab}}
ul{{color:#c96}}
</style>
<h1>音幕 · {html.escape(d.name)}</h1>
<p>{len(rows)} 个文件，共 {total:.0f} s</p>
<main>{"".join(cards) or "<p>没有成功的文件</p>"}</main>
{"<h3>失败</h3><ul>" + fails_html + "</ul>" if failures else ""}
""", encoding="utf-8")

    sheet = make_sheet(rows, out)
    print(json.dumps({"sheet": str(sheet),
                      "kb": round(sheet.stat().st_size / 1024, 1),
                      "ok": len(rows), "failed": len(failures),
                      "total_wall_s": total, "index": str(out / "index.html")},
                     ensure_ascii=False, indent=2))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
