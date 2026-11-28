#!/usr/bin/env python3
"""音幕：把一段声音画成竖着的图（时间向下流），按页切好给手机看。

为什么竖着：手机上横图要缩放、要点按；竖着一路滑，一屏十几秒。
为什么分页：4 分钟做成 7800 px 一张是 8 MB，滑起来卡；60 s 一页约 1 MB。

版面（宽默认 1080，每页）：
    顶栏 44 px  名字 · 第几页 / 共几页 · 本页时间范围 · 峰值 / 静音
    左 64 px    时间刻度（每 10 s，整分钟加粗）
    中          频谱：横轴 60–12000 Hz 对数，纵轴时间向下
    右 36 px    电平条（0.1 s RMS，灰度）

用 PIL 直接拼像素，不用 matplotlib 画：几千 px 高的画布上 imshow 会把
频谱重复成一排细条（实测）。

    python3 curtain.py music/debussy.m4a              # 默认 60 s 一页
    python3 curtain.py a.mp4 --page 30 --pps 24       # 更短的页，更小的图
    python3 curtain.py a.wav --full                   # 不分页，一张长图
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab

OUT = HERE / "out"
SR = 44100
FONT = "/system/fonts/NotoSansCJK-Regular.ttc"
GUTTER, ENV_W, TITLE, ANN_W = 64, 64, 44, 14
BG = (14, 14, 16)
MIN_PAGE_PX, MAX_PAGE_PX = 600, 3600


def decode(src: Path, td: Path) -> Path:
    if src.suffix.lower() == ".wav":
        return src
    dst = td / "audio.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src),
                    "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)],
                   check=True)
    return dst


def stft_db(x: np.ndarray, sr: int, nfft: int = 4096, hop: int = 1024):
    """4096 点窗：60–400 Hz 才有足够谱线，对数轴不会变梳子。"""
    n = max(1, (len(x) - nfft) // hop + 1)
    win = np.hanning(nfft).astype(np.float32)
    S = np.empty((nfft // 2 + 1, n), dtype=np.float32)
    pad = np.pad(x, (0, max(0, nfft - len(x))))
    for i in range(n):
        S[:, i] = np.abs(np.fft.rfft(pad[i * hop:i * hop + nfft] * win)) / (nfft / 2.0)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    return 20.0 * np.log10(S + 1e-9), freqs, hop


def log_rows(S: np.ndarray, freqs: np.ndarray, f_lo=60.0, f_hi=12000.0, n=300):
    """线性频轴插值到对数网格（分箱会在低频出梳齿）。"""
    centers = np.geomspace(f_lo, f_hi, n)
    out = np.empty((n, S.shape[1]), dtype=np.float32)
    for j in range(S.shape[1]):
        out[:, j] = np.interp(centers, freqs, S[:, j])
    return out


def img_rows(m: np.ndarray) -> np.ndarray:
    """留个钩子：把 (freq, rows) 原样交回；以后要加频段平滑改这里。"""
    return m


def stats_head(x: np.ndarray, rms: np.ndarray) -> str:
    """顶栏那串统计：峰值 / 静音 / 削波。抽成函数是为了能直接测。"""
    peak_db = 20 * np.log10(max(float(np.max(np.abs(x))), 1e-9))
    sil = float(np.mean(rms < -45.0) * 100)
    clip = float(np.mean(np.abs(x) >= 0.999) * 100)
    head = f"峰值 {peak_db:.1f} dBFS · 静音 {sil:.0f}%"
    if clip >= 0.05:
        head += f" · 削波 {clip:.1f}%"
    elif clip > 0 or peak_db > -0.1:
        # 峰值贴满也要提示：0 个样本也可能是解码后的满刻度，别让人以为健康
        head += " · 削波 <0.1%"
    return head


def frame_rms(x: np.ndarray, sr: int, hop_s=0.1):
    hop = int(hop_s * sr)
    n = max(1, len(x) // hop)
    z = x[:n * hop].reshape(n, hop).astype(np.float64)
    rms = np.sqrt(np.mean(z ** 2, axis=1))
    return 20.0 * np.log10(np.maximum(rms, 1e-9))


def colormap(v: np.ndarray, cmap: str = "magma") -> np.ndarray:
    from matplotlib import colormaps
    c = colormaps[cmap]
    return (c(np.clip(v, 0, 1)) * 255).astype(np.uint8)


def render_page(norm, rms, name, total_pages, page_idx, t0, t1, dur, pps, width,
                meta_head, out_dir: Path, fmt: str = "png",
                stem_override: str | None = None, bounds: list[float] | None = None,
                subtitle: str | None = None, annot: list[dict] | None = None,
                fixed_h: int | None = None):
    """画一页。norm 是整段的 (freq, frames) 归一化矩阵，只取本页的列。"""
    ann_w = ANN_W if annot else 0
    W_spec = width - GUTTER - ENV_W - ann_w
    span = max(t1 - t0, 1e-3)
    page_px = fixed_h or int(np.clip(span * pps, MIN_PAGE_PX, MAX_PAGE_PX))
    th = TITLE + (26 if annot else 0)      # 有标注时标题栏加一行图例
    H = page_px + th
    px_per_s = page_px / span
    fps = norm.shape[1] / dur                        # 帧率
    i0 = int(t0 * fps)
    i1 = max(i0 + 2, int(t1 * fps))

    # 时间轴先按目标行数**归并**再上色，别直接 resize：
    # 28 分钟有约 7 万帧、目标只有 1200 行，直接缩放会把帧糊成随机条纹（实测）。
    block = max(1, (i1 - i0) // max(page_px, 1))
    if block > 1:
        nb = (i1 - i0) // block
        cut = norm[:, i0:i0 + nb * block].reshape(norm.shape[0], nb, block)
        tcols = cut.max(axis=2)          # 取块内最大，保住瞬态
    else:
        tcols = norm[:, i0:i1]
    img = colormap(img_rows(tcols).T).copy()
    spec = Image.fromarray(img, "RGBA").resize((W_spec, page_px), Image.BILINEAR)

    r0 = int(t0 * 10)
    r1 = max(r0 + 1, int(t1 * 10))
    seg = rms[r0:r1]
    # 用 p5–p95 拉开对比：长片动态常只有 8 dB，绝对映射会糊成一片白
    lo, hi = float(np.percentile(seg, 5)), float(np.percentile(seg, 95))
    env_v = np.clip((seg - lo) / max(hi - lo, 1e-6), 0, 1)
    # 同样按行归并（0.1 s 一个点，28 分钟有 1.6 万点，直接缩放会出条纹）
    bb = max(1, len(env_v) // max(page_px, 1))
    env_r = env_v[:len(env_v) // bb * bb].reshape(-1, bb).mean(axis=1)
    grey = (env_r * 215 + 30).astype(np.uint8)[:, None]
    env = Image.fromarray(np.repeat(grey, ENV_W, axis=1), "L").resize(
        (ENV_W, page_px), Image.BILINEAR).convert("RGB")

    canvas = Image.new("RGB", (width, H), BG)
    if annot:
        # 标注条：只放已有信息（speech / silence），不画 music
        strip = Image.new("RGB", (ANN_W, page_px), (28, 28, 32))
        sd = ImageDraw.Draw(strip)
        colors = {"speech": (40, 210, 230), "silence": (70, 70, 78)}
        for seg in annot:
            a, b = float(seg["start"]), float(seg["end"])
            if b <= t0 or a >= t1:
                continue
            y0 = int((max(a, t0) - t0) * px_per_s)
            y1 = max(y0 + 2, int((min(b, t1) - t0) * px_per_s))
            sd.rectangle([0, y0, ANN_W - 1, y1], fill=colors.get(seg.get("kind"), (90, 90, 96)))
        canvas.paste(strip, (GUTTER, th))
    canvas.paste(spec.convert("RGB"), (GUTTER + ann_w, th))
    canvas.paste(env, (width - ENV_W, th))
    d = ImageDraw.Draw(canvas)
    f_small = ImageFont.truetype(FONT, 15)
    f_bold = ImageFont.truetype(FONT, 19)

    if annot:
        _seg = sum(max(0.0, min(float(x["end"]), t1) - max(float(x["start"]), t0))
                   for x in annot if x.get("kind") == "speech")
        _cov = min(100.0, _seg / span * 100)
        # 两个百分比口径不同：静音是时长占比，对白是 ASR 覆盖，标签必须写清
        meta_head += f" · ASR 对白覆盖 {_cov:.0f}%"
    if subtitle:
        head_txt = f"{name} · {subtitle} · {meta_head}"
    else:
        head_txt = (f"{name} · 第 {page_idx + 1}/{total_pages} 页 · "
                    f"{int(t0 // 60)}:{int(t0 % 60):02d}–{int(t1 // 60)}:{int(t1 % 60):02d}"
                    f" · {meta_head}")
    right_txt = f"{page_px / span:.1f}px/s"
    tw = d.textlength(right_txt, font=f_small)
    # 左边标题太长会压到右边的密度标注：截断，别叠字
    limit = width - tw - 30
    while d.textlength(head_txt, font=f_bold) > limit and len(head_txt) > 8:
        head_txt = head_txt[:-2] + "…"
    d.text((12, 8), head_txt, font=f_bold, fill=(235, 235, 235))
    if annot:
        d.rectangle([12, TITLE + 5, 30, TITLE + 21], fill=(40, 210, 230))
        d.text((38, TITLE + 3), "青条＝有没有人说话（≠安静）　｜　右条＝响度　｜　"
                               "横轴＝频率（左低右高 60–12k）　｜　越黑＝能量越弱",
               font=ImageFont.truetype(FONT, 16), fill=(205, 205, 215))
    # 长片会被 MAX_PAGE_PX 截断，这里要报**实际**像素密度，不能报请求值
    d.text((width - 12 - tw, 11), right_txt, font=f_small, fill=(130, 130, 140))

    def fx(f):
        return GUTTER + int(np.log(f / 60) / np.log(12000 / 60) * W_spec)
    # 频率刻度文字不再压在频谱顶上：改在图例里说一句（见下）
    for f_hz in (100, 1000, 10000):
        x = fx(f_hz)
        d.line([(x, th), (x, th + 6)], fill=(200, 200, 210), width=1)

    step = max(10, int(math.ceil(64.0 / max(px_per_s, 1e-6) / 10.0) * 10))
    s_ = int(math.ceil(t0 / step) * step)
    while s_ <= t1:
        y = th + int((s_ - t0) * px_per_s)
        if y >= H:
            break
        minute = (s_ % 60 == 0) or s_ == 0
        d.line([(8, y), (GUTTER - 4, y)],
               fill=(150, 150, 160) if minute else (90, 90, 100), width=1)
        label = f"{s_ // 60}:{s_ % 60:02d}" if s_ >= 60 else f"{s_}s"
        d.text((GUTTER - 8, y + 8), label, font=f_bold if minute else f_small,
               fill=(225, 225, 235) if minute else (150, 150, 160), anchor="rm")
        s_ += step

    # 页界线（只在目录页用）：一条横线 + 页码
    if bounds:
        for t in bounds:
            if t <= t0 + 1e-6 or t >= t1:
                continue
            y = th + int((t - t0) * px_per_s)
            d.line([(GUTTER, y), (width - ENV_W, y)], fill=(240, 240, 240), width=1)
            d.text((width - ENV_W - 8, y - 3), f"p{int(t // 60) + 1}  {int(t // 60)}:00",
                   font=f_small, fill=(240, 240, 240), anchor="rs")

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = stem_override or (f"curtain_{name}" if total_pages == 1
                             else f"curtain_{name}_p{page_idx + 1:02d}")
    png = out_dir / f"{stem}.{fmt}"
    if fmt == "png":
        canvas.save(png, optimize=True)
    elif fmt == "webp":
        canvas.save(png, "WEBP", quality=88, method=4)
    else:
        canvas.save(png, "JPEG", quality=88, optimize=True)
    png = png.with_suffix(f".{fmt}")
    return png, H


def render(x: np.ndarray, sr: int, name: str, pps: float, width: int, page_s: float,
           out_dir: Path, fmt: str = "png", annot: list[dict] | None = None):
    t0 = time.perf_counter()
    dur = len(x) / sr
    S_db, freqs, hop = stft_db(x, sr)
    L = log_rows(S_db, freqs)
    vmax = float(np.percentile(L, 99.5))
    vmin = max(vmax - 50.0, float(L.min()))
    norm = (L - vmin) / max(vmax - vmin, 1e-6)

    rms = frame_rms(x, sr)
    head = stats_head(x, rms)

    if page_s <= 0:
        page_s = dur
    elif page_s == 60 and dur > 600:      # 长片翻页成本高：>10 min 自动 120 s/页
        page_s = 120
    total = max(1, math.ceil(dur / page_s))
    pages, height = [], 0

    # 目录页：整段缩略图 + 页界线，先看全局再滑细节
    if total > 1:
        cover_pps = min(pps, 8.0)
        cpng, ch = render_page(norm, rms, name, total, 0, 0.0, dur, dur, cover_pps,
                               width, head, out_dir, fmt, stem_override=f"curtain_{name}_p00",
                               bounds=[i * page_s for i in range(1, total)],
                               subtitle=f"目录 · 内容共 {total} 页（本图不含内页）", annot=annot,
                               fixed_h=1200)
        pages.append({"page": 0, "start_s": 0.0, "end_s": round(dur, 1), "cover": True,
                      "file": str(cpng), "height": ch,
                      "kb": round(cpng.stat().st_size / 1024, 1)})
    for i in range(total):
        a, b = i * page_s, min(dur, (i + 1) * page_s)
        png, h = render_page(norm, rms, name, total, i, a, b, dur, pps, width, head,
                             out_dir, fmt, annot=annot)
        pages.append({"page": i + 1, "start_s": round(a, 1), "end_s": round(b, 1),
                      "file": str(png), "height": h,
                      "kb": round(png.stat().st_size / 1024, 1)})
        height += h

    meta = {"name": name, "duration_s": round(dur, 2), "pages": len(pages),
            "px_per_sec": pps, "width": width, "page_s": page_s,
            "total_px": height, "elapsed_s": round(time.perf_counter() - t0, 2),
            "files": pages}
    (out_dir / f"curtain_{name}.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--name")
    ap.add_argument("--pps", type=float, default=18,
                    help="每秒多少像素（默认 18：60 s 页≈1080 px，120 s 页≈2160 px≈3 屏）")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--page", type=float, default=60, help="每页多少秒（默认 60；0=不分页）")
    ap.add_argument("--full", action="store_true", help="等价于 --page 0")
    ap.add_argument("--out", help="输出目录，默认 audio-lab/out/")
    ap.add_argument("--annot", help="标注 JSON（make_annot.py 生成），画对白/静音色条")
    ap.add_argument("--format", choices=["png", "webp", "jpg"], default="png",
                    help="png 最通用；webp 体积约为 png 的 1/5，手机相册多能看")
    a = ap.parse_args()
    src = Path(a.input).resolve()
    if not src.exists():
        raise SystemExit(f"找不到 {src}")
    name = a.name or src.stem
    with tempfile.TemporaryDirectory(prefix="curtain_") as td:
        wav = decode(src, Path(td))
        x, sr = lab.load_wav(wav)
    annot = None
    if a.annot:
        annot = json.loads(Path(a.annot).read_text(encoding="utf-8"))["segments"]
    meta = render(np.asarray(x, dtype=np.float32), sr, name, a.pps, a.width,
                  0 if a.full else a.page, Path(a.out).resolve() if a.out else OUT,
                  a.format, annot)
    print(json.dumps({k: v for k, v in meta.items() if k != "files"}, ensure_ascii=False, indent=2))
    for f in meta["files"]:
        print(f"  p{f['page']}: {f['start_s']}–{f['end_s']}s  {f['height']}px  "
              f"{f['kb']:.0f} KB  {Path(f['file']).name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
