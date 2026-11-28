#!/usr/bin/env python3
"""音幕的自检：拿已知答案的素材断言版面。

    python3 test_curtain.py

四个检查：
  1. 扫频：对角线必须「左上（0 s 低频）→ 右下（10 s 高频）」，防镜像
  2. 分页：261 s @60 s/页 → 5 页，每页高度 = 60*pps（末页除外）
  3. 不分页：--full 出 1 页
  4. 静音：不崩、有页、体积很小
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PY = sys.executable
pass_n = 0
fail_n = 0


def ok(msg):
    global pass_n
    pass_n += 1
    print(f"  ✓ {msg}")


def bad(msg):
    global fail_n
    fail_n += 1
    print(f"  ✗ {msg}")


def run(args):
    return subprocess.run([PY, str(HERE / "curtain.py")] + args,
                          capture_output=True, text=True)


def load_meta(out: Path, name: str) -> dict:
    return json.loads((out / f"curtain_{name}.json").read_text(encoding="utf-8"))


def bright_ratio(img: np.ndarray, top: bool) -> float:
    """取上半/下半里最亮的 3% 像素，返回它们横坐标的中位数（越大=频率越高）。"""
    h = img.shape[0]
    part = img[: h // 2] if top else img[h // 2:]
    th = np.percentile(part, 99)
    ys, xs = np.where(part >= th)
    return float(np.median(xs))


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="curtain_test_") as td:
        out = Path(td)

        print("== 扫频方向（已知答案：20 Hz → 20 kHz，10 s）")
        r = run([str(HERE / "samples" / "sweep_20_20k.wav"), "--name", "sweep",
                 "--out", str(out)])
        if r.returncode != 0:
            bad(f"渲染失败：{r.stderr[-200:]}")
        else:
            im = np.asarray(Image.open(out / "curtain_sweep.png").convert("L")).astype(float)
            spec = im[44:, 64:-36]
            top_x, bot_x = bright_ratio(spec, True), bright_ratio(spec, False)
            if top_x < bot_x:
                ok(f"对角线左上({top_x:.0f})→右下({bot_x:.0f})，方向正确")
            else:
                bad(f"方向反了：上 {top_x:.0f} / 下 {bot_x:.0f}")

        print("== 分页（4m21s，60 s/页 → 5 页）")
        r = run([str(HERE.parent / "music" / "debussy.m4a"), "--name", "db",
                 "--out", str(out), "--format", "webp"])
        if r.returncode != 0:
            bad(f"渲染失败：{r.stderr[-200:]}")
        else:
            meta = load_meta(out, "db")
            pages = meta["files"]
            body = [p for p in pages if not p.get("cover")]
            heights = [p["height"] for p in body]
            if len(body) == 5 and pages[0].get("cover"):
                ok("内容 5 页 + 1 张目录页")
            else:
                bad(f"页数不对：{meta['pages']}（目录 {pages[0].get('cover')}）")
            cover = Path(pages[0]["file"])
            if cover.exists() and pages[0]["height"] < pages[1]["height"] * 2:
                ok(f"目录页存在且更短（{pages[0]['height']} px）")
            else:
                bad("目录页缺失或尺寸异常")
            if all(abs(h - (1080 + 44)) <= 2 for h in heights[:-1]):
                ok("前 4 页高度 1124 px（60 s × 18 px/s + 顶栏）")
            else:
                bad(f"页高异常：{heights}")
            if abs(pages[-1]["end_s"] - meta["duration_s"]) < 0.5:
                ok("末页时间 = 素材时长")
            else:
                bad("末页没覆盖到结尾")

        print("== 标注条（只画已有信息）")
        sil0 = out / "sil.wav"
        if not sil0.exists():
            subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi",
                            "-i", "anullsrc=r=44100:cl=mono", "-t", "3",
                            "-c:a", "pcm_s16le", str(sil0)], check=True)
        r = subprocess.run([PY, str(HERE / "make_annot.py"), str(out / "sil.wav"),
                            "--name", "sil", "--out", str(out)],
                           capture_output=True, text=True)
        annot = out / "annot_sil.json"
        if r.returncode != 0 or not annot.exists():
            bad("标注生成失败")
        else:
            r2 = run([str(out / "sil.wav"), "--name", "sil_a", "--out", str(out),
                      "--annot", str(annot)])
            png = out / "curtain_sil_a.png"
            if r2.returncode != 0:
                bad(f"带标注渲染失败：{r2.stderr[-160:]}")
            else:
                im = np.asarray(Image.open(png).convert("RGB"))
                band = im[:, 68, :]                     # 标注条中线
                bg = np.array([28, 28, 32])
                changed = int((np.abs(band.astype(int) - bg).sum(axis=1) > 12).sum())
                if changed > im.shape[0] * 0.5:
                    ok(f"标注条覆盖 {changed} px（静音段）")
                else:
                    bad("标注条没画出来")

        print("== ASR 文本门（音乐上的幻觉 vs 真对白）")
        sys.path.insert(0, str(HERE))
        from make_annot import plausible
        music_halluc = [("爱你", 4.0), ("无", 4.0), ("人", 4.0), ("啊啊", 4.0),
                        ("嗯。", 4.0), ("好", 0.5)]
        real_speech = [("Dont dareHow do you have plates or utensils", 4.0),
                       ("How do you have plates or utensils", 8.0),
                       ("People that use big words, all of them", 8.6)]
        bad_pass = [t for t, d in music_halluc if plausible(t, d)]
        good_drop = [t for t, d in real_speech if not plausible(t, d)]
        if not bad_pass and not good_drop:
            ok(f"幻觉 0 漏、真对白 0 误杀（{len(music_halluc)} / {len(real_speech)} 条样本）")
        else:
            bad(f"漏放 {bad_pass} / 误杀 {good_drop}")

        print("== 默认密度（不传 --pps 必须是 18 px/s）")
        long_wav = out / "long90.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "sine=frequency=440:duration=90", "-ar", "44100",
                        "-ac", "1", "-c:a", "pcm_s16le", str(long_wav)], check=True)
        r = run([str(long_wav), "--name", "l90", "--out", str(out)])
        if r.returncode == 0:
            m = load_meta(out, "l90")
            body = [p for p in m["files"] if not p.get("cover")]
            if body and body[0]["height"] == 1124:      # 60 s × 18 + 44 顶栏
                ok("60 s 页高 1124 px（18 px/s）")
            else:
                bad(f"页高 {body[0]['height'] if body else '?'} ≠ 1124")
        else:
            bad("渲染失败")

        print("== 顶栏统计（削波不能被四舍五入成 0.0%）")
        from curtain import stats_head
        quiet = stats_head(np.full(4410, 0.01), np.full(10, -40.0))
        touch = np.zeros(4410); touch[0] = 1.0
        tiny = stats_head(touch, np.full(10, -10.0))
        heavy = np.zeros(8820); heavy[:4410] = 1.0
        big = stats_head(heavy, np.full(10, -10.0))
        if ("削波" not in quiet and "削波 <0.1%" in tiny and "削波 50.0%" in big):
            ok(f"安静不提示 / 贴满 <0.1% / 半数削波 50.0%")
        else:
            bad(f"quiet={quiet} tiny={tiny} big={big}")

        print("== 对齐（频谱必须和青条/灰条/刻度同一个 th）")
        aj = out / "annot_one.json"
        aj.write_text(json.dumps({"segments": [{"start": 0.0, "end": 1.0,
                                                "kind": "speech"}]}), encoding="utf-8")
        r = run([str(HERE / "samples" / "sine_440hz_1s.wav"), "--name", "al",
                 "--out", str(out), "--annot", str(aj)])
        png = out / "curtain_al.png"
        if r.returncode == 0 and png.exists():
            a = np.asarray(Image.open(png).convert("RGB")).astype(float)
            th = 44 + 26
            blank_old = a[46:52, 100:1000].std()      # 旧版会把频谱贴在这儿
            content = a[th + 2:th + 20, 100:1000].std()
            if blank_old < 8 and content > 15:
                ok(f"标题栏以下才起频谱（错位位置方差 {blank_old:.1f}）")
            else:
                bad(f"频谱可能又贴错：旧位置方差 {blank_old:.1f} / 正确位置 {content:.1f}")
        else:
            bad("对齐用例渲染失败")

        print("== 批量（一个坏文件不能中断整批）")
        bdir = out / "batch_in"
        bdir.mkdir(exist_ok=True)
        for srcp, nm in ((out / "sil.wav", "a.wav"), (HERE / "samples" / "sine_440hz_1s.wav", "b.wav")):
            subprocess.run(["cp", str(srcp), str(bdir / nm)], check=True)
        (bdir / "bad.wav").write_bytes(b"not audio at all")
        r = subprocess.run([PY, str(HERE / "curtain_batch.py"), str(bdir),
                            "--out", str(out / "batch_out")], capture_output=True, text=True)
        idx = out / "batch_out" / "index.html"
        thumbs = list((out / "batch_out").glob("thumb_*.webp"))
        if (r.returncode == 0 and idx.exists() and '"ok": 2' in r.stdout
                and '"failed": 1' in r.stdout and len(thumbs) == 2):
            ok("2 成功 + 1 失败，索引页 + 2 张缩略图")
        else:
            bad(f"批量行为不对：{r.stdout[-160:]} {r.stderr[-160:]}")

        print("== 不分页")
        r = run([str(HERE / "samples" / "sine_440hz_1s.wav"), "--name", "tone",
                 "--full", "--out", str(out)])
        meta = load_meta(out, "tone")
        if r.returncode == 0 and meta["pages"] == 1:
            ok("--full 出 1 页")
        else:
            bad("--full 没出单页")

        print("== 静音（数字 0）")
        sil = out / "sil.wav"
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "anullsrc=r=44100:cl=mono", "-t", "3", "-c:a", "pcm_s16le",
                        str(sil)], check=True)
        r = run([str(sil), "--name", "sil", "--out", str(out)])
        png = out / "curtain_sil.png"
        if r.returncode == 0 and png.exists() and png.stat().st_size < 60_000:
            ok(f"静音出图 {png.stat().st_size // 1024} KB")
        else:
            bad("静音渲染异常")

    print(f"\n结果：{pass_n} 通过，{fail_n} 失败")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
