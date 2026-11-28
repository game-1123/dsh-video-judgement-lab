# 实测结果（自动生成，勿手改）

由 `run_all.py` 生成于本机 aarch64。

| 试件 | 指标 | 实测 | 答案 | 判定 |
| --- | --- | --- | --- | --- |
| beat/numpy | BPM | 120.14 | 120 | PASS |
| beat/numpy | 拍数(全/内圈) | 16/15 | 16/15 | PASS |
| beat/numpy | 拍点偏差中位 | 0.019 s | 0 | - |
| beat/numpy | 置信度 | 0.061 | — | 低(60 BPM 歧义) |
| beat/librosa | BPM | 120.19 | 120 | PASS |
| beat/librosa | 拍数(全/内圈) | 15/15 | 16/15 | PASS·内圈（全量少 1 拍=首帧边缘效应） |
| pitch/numpy | F0 220 Hz | 220.26 | 220 | PASS |
| pitch/yin | F0 220 Hz | 220.59 | 220 | PASS |
| pitch/numpy | F0 440 Hz | 440.31 | 440 | PASS |
| pitch/yin | F0 440 Hz | 440.59 | 440 | PASS |
| level/numpy | 峰值 dBFS | -6.021 | -6.021 | PASS |
| level/numpy | RMS dBFS | -9.032 | -9.031 | PASS |
| spec/matplotlib | PNG | out/sweep_spec.png (246.9 KiB) | 有图可看 | PASS |

## 耗时

- `try_beat.py`：墙钟 9.13 s，rc=0
- `try_pitch.py`：墙钟 6.58 s，rc=0
- `try_level.py`：墙钟 0.62 s，rc=0
- `try_spec.py`：墙钟 2.67 s，rc=0

## 原始数据

见 `out/results.json`。

## 真实素材复验：绿皮书 7m36s（2026-11-20）

输入：`/tmp/greenbook.wav`（从 `testdata/greenbook-1.mp4` 抽 44.1 kHz 单声道）。
脚本：`listen.py`（整段频谱 + 0.1 s RMS 包络 + 频段占比）。

| 项 | 值 |
| --- | --- |
| 时长 | 456.99 s |
| 峰值 / 整体 RMS | -3.87 / -31.16 dBFS |
| 静音占比（< -45 dBFS） | 21.7% |
| 削顶 | 0.000% |
| 频段能量 | 低频 40.2% · 中频 54.5% · 高频 5.3% |
| 耗时 / 峰值内存 | wav 直喂 **2.2 s**；mp4 直喂 **7.1 s**（含 ffmpeg 抽轨）；峰值 **451 MB** |
| 产物 | `out/greenbook_spec.png`、`out/greenbook_level.png`、`out/greenbook.json` |

**图上能直接读出的结构**：

- 0–260 s：低频强、连续的横向能量带 + 规律竖条（**视觉推断，没有逐段人耳确认**）；
- 260–440 s：整体变暗、只剩语音的短竖条 → 对白段；
- 440 s 之后又变密，但**不是音乐**：用户确认音乐在 7:20 结束，之后只有人声。
  **频谱密 ≠ 音乐**，这一条是视觉推断被耳朵推翻的实例。

**这轮修掉的坑**：频谱色阶一开始写死 `-100/-25 dB`，真实音轨的能量根本不在
这个区间，整张图被冲成一片黄。改成按 99.5% 分位取 `vmax`、往下留 70 dB，
并且 FFT 幅度除以 `nfft/2`，色标才有 dBFS 意义。

**边界**（都跑过，不崩）：

| 输入 | 结果 |
| --- | --- |
| 1 s 数字静音 | 100% 静音，频段占比 0/0/0，`digital_silence=true` |
| 0.2 s 极短音频 | 正常出图，100% 静音 |
| mp4 直喂 | 自动抽 44.1 kHz 单声道，数字与 wav 一致 |
| 从任意目录运行 | 正常，产物固定落到 audio-lab/out |

**还没回答的**：这只是“看见”；还没有自动的 音乐/对白/静音 分段。
真实素材上的分段阈值需要带标注的片段，不能拿这张图反推。
