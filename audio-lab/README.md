# audio-lab

声音本地工具的试验田。**只回答三个问题，答完再谈"做工具"**：

1. 能不能装、ARM（aarch64 / 8 核 / 15 GB）上跑不跑得动
2. 能不能输出 PNG / JSON（人能直接看）
3. 在**已知答案**的素材上，数字对不对

不是产品。**本目录内不改 `tools/`、不碰 `tools/out/`**；
"把哪个能力接进 `tools/`"这件事还没定，在 [DISCUSS.md](../DISCUSS.md) 的 D1，
本轮只做基准，不做集成。

## 装法

```sh
pip install soundfile scipy matplotlib librosa
```

2026-11-20 实测（清华源，aarch64，Python 3.12）：总 92 s，全程有 wheel，
没有一个包走源码编译。

| 包 | 耗时 | 备注 |
| --- | --- | --- |
| soundfile | 6 s | 读写 wav，够用 |
| scipy | 22 s | 只为了 `specgram` 之外的备选，本轮没真用到 |
| matplotlib | 20 s | 出 PNG；`Agg` 后端，proot 里不需要 libGL |
| librosa | 44 s | 拖进 numba / llvmlite / soxr，能装但**慢**（见下） |

## 跑法

```sh
python3 listen.py testdata/greenbook-1.mp4 --name greenbook --out /tmp/x  # 接进 tools/ 时用这个形式
python3 make_samples.py     # 生成 samples/ 与 manifest.json（只依赖 numpy）
python3 run_all.py          # 复跑全部试件 → results.md + out/results.json
python3 bench.py try_beat.py  # 单个试件 + 墙钟 + 峰值内存

# 真实素材：视频/音频 → 频谱 + 0.1s 包络 + JSON（不判断好不好听）
python3 listen.py ../testdata/greenbook-1.mp4 --name greenbook
```

任何目录下敲 `python3 /root/workspace/audio-lab/run_all.py` 都成立。

## 素材（答案自己算，不是听出来的）

| 文件 | 答案 | 验什么 |
| --- | --- | --- |
| `click_120bpm.wav` | 120 BPM，16 拍，4/4 重音 | 节拍与拍点时间 |
| `sine_220hz.wav` | 220 Hz | 基频，纯正弦无倍频歧义 |
| `sine_440hz_1s.wav` | 440 Hz，仅 1 秒 | 窗口不够时会不会差八度 |
| `sweep_20_20k.wav` | 20 Hz→20 kHz 对数扫频 | 频谱图覆盖与形状 |

答案写在 `samples/manifest.json`，由 `make_samples.py` 同时生成——
素材和答案不可能对不上。

## 接进 tools/

`note.py --audio`（默认关）会以子进程方式调 `listen.py --name audio --out out/<文件名>/`。
方案与验收见 [INTEGRATION.md](INTEGRATION.md)。

## 已知的坑（都是本轮实测撞出来的）

1. **少一拍，原因在两端各一处。**
   `np.diff(env, prepend=env[0])` 抹掉第 0 帧；`range(1, n-1)` 又把第 0 帧
   排除在 onset 候选外。结果稳定的 15/16 拍，看起来像"算法不够好"。
   修法：`prepend=0.0`，两端补 `-inf` 再找局部极大。

2. **"按周期贪心取窗内最大值"会系统性漏拍。**
   第一拍落在 0.0 后，下一窗从 0.464 起跳，正好跨过 0.5 那拍。
   正确做法是先独立检出 onset 峰，再拟合相位网格；网格点必须有峰支撑，
   否则会往静音里外推（8 s 素材凭空多出 7.976 s 的假拍）。

3. **离散分辨率不能硬取整。**
   自相关滞后是整数帧：120 BPM 落在 43.07 帧 → 硬取 43 得 120.19；
   220 Hz 落在 200.45 帧 → 硬取 200 得 220.5。三点抛物线插值后
   是 120.14 / 220.26。**同一个 bug 在两个试件里各犯一次**。

4. **帧时间戳要取窗口中心。**
   取起点时，落在窗口末尾的冲击被提前报最多 `(win-hop)/sr ≈ 35 ms`，
   拍点整体偏早。改中心后中位偏差 19 ms。

5. **置信度低 ≠ 算错，但必须写进结论。**
   4/4 重音让 60 BPM 的自相关只差 0.06（0.769 vs 0.722）。
   正确输出是"120 BPM（候选 60）"，不是"120 BPM"。

6. **librosa 在 ARM 上大约是 1× 实时的是时间，不是内存。**
   `beat_track`：8 s 音频 7.6 s；`yin`：3 s 音频 4.6 s。
   自写 numpy 版同任务 0.002 s / 0.46 s。峰值内存才 243 MB ——
   3.7 GB 余量够，扛不住的是墙钟，不是内存。5 分钟的整首歌要按分钟算。

7. **判定标准会和边界效应纠缠。**
   一开始用"总拍数 == 16"判，librosa 少首拍被判 FAIL（其实是边缘效应）；
   改成数内圈又差点放过自己外推出来的假拍。现在两头都查：
   全量 + 内圈，拍点偏差另算。

## 目录

```
make_samples.py   合成素材 + 答案
lab.py            读 wav / 读答案 / 计时 / 判 PASS
try_beat.py       节拍：numpy 自相关 vs librosa.beat_track
try_pitch.py      基频：numpy 自相关 vs librosa.yin
try_level.py      电平：峰值 / RMS / 削波
try_spec.py       频谱图 → PNG
run_all.py        全量复跑 → results.md
bench.py          单个试件 + 墙钟 + 峰值 RSS
samples/          素材 + manifest.json
out/              产物（PNG、results.json、install.log）
```

## 音幕（curtain.py）

把一段声音画成**竖着的图**，按页切好给手机看。

```sh
python3 curtain.py <音频或视频> [--page 60] [--pps 30] [--format webp|png|jpg]
python3 curtain.py a.wav --full            # 不分页，一张长图
python3 test_curtain.py                    # 12 项自检（约 15 s）
```

- 每页顶栏：名字 · 第几页/共几页 · 本页时间范围 · 峰值 · 静音占比
  （带 `--annot` 时再加「蓝条=ASR对白 XX%」，99.9% 这种一眼能看出，不会被误读成"全片人声"）
- **长片自动 120 s/页**（时长 >10 min 且没显式给 `--page`）：28 min 片从 29 页降到 15 页
- 左 64 px：时间刻度（每 10 s，整分钟加粗）
- 中：频谱，横轴 60–12000 Hz **对数**，纵轴时间向下
- 右 36 px：电平条（0.1 s RMS，灰度）
- 产物：`out/curtain_<name>_p00.*`（目录）+ `_p01…` + `curtain_<name>.json`（页表）
- **目录页**（多页时自动生成）：整段缩略图（8 px/s）+ 青色页界线，
  标着 `p2 1:00` 这样的页码与起始时间，先看全局再决定滑哪页

**默认 60 s 一页 / 30 px/s**：一页 1844 px、约 1.7 MB；
`--format webp` 同样内容 **266 KB**（约 1/6），推荐手机上看。
4m21s 的钢琴：5 页、约 3–7 s 出完。

### 标注层（只画已有信息）

```sh
python3 make_annot.py <音频或视频> [--asr]     # 生成 annot_<name>.json
python3 curtain.py <同一个文件> --annot out/annot_<name>.json
```

- **静音**：电平 < -45 dBFS 且 ≥ 0.5 s，直接可靠
- **对白**：`--asr` 调 `tools/transcribe.py --segments`，画蓝条
- **不画音乐**：分段判死不成立（holdout6），拿不合格的分类器上图等于把假结论可视化

**ASR 文本门**（`plausible()`）：丢掉不像人话的段——少于 3 个字符、整段同一个字
（`啊啊`）、纯语气词、时长 <0.6 s 或 >20 s。宁缺勿滥：漏一句"好。"好过在钢琴曲上标出"人"。

实测（纯音乐德彪西 4m21s）：原始 **32 段** → 旧规则剩 4 段 → 新规则 **0 段**；
同一门槛下，绿皮书对白 3 段全留、小声对白 1 段全留。自检里有 6 条幻觉 + 3 条真话的回归样本。

### 批量（curtain_batch.py）

```sh
python3 curtain_batch.py music/                 # 目录里所有音频/视频
python3 curtain_batch.py clips/ --asr           # 额外标对白（慢）
```

产出一个 `out/batch_<目录名>/`：`overview.png`（**一张总览图，手机直接看**）、
`index.html`（只有在浏览器里打开才有用，手机文件管理器里会显示源码）、
`index.json`（页表/耗时/失败原因）、以及各文件的 `curtain_*`。

- 单个文件坏了不中断整批，原因写进 `index.json.failures`，索引页底部列出
- 索引页用 **240 px 缩略图 + 两列网格**，一屏能看四条；点开才是原尺寸目录页
- 实测：2 个文件（4m21s + 30s）**8.1 s**；混入一个坏文件 → 2 成功 1 失败
- 四条真素材（合计 53 分钟）：**不带 `--asr` 95 s / 带 `--asr` 351 s**，
  体积 24.3 MB，0 失败；对白段 A2 12、greenbook 55、donut 121、ironlung 212
- **标注可复用**：`annot_<name>.json` 比源文件新就跳过 ASR——第二次跑整批 351 s → **64 s**
- 自检里有一条专门测这个：cp 两个正常文件 + 一个 `bad.wav`，断言 2 成功 1 失败

### 三个渲染坑（都踩过，自检会拦）

1. **别用 matplotlib 画高画布**：7800 px 上 `imshow` 会把频谱重复成一排细条。
   改成 PIL 拼像素。
2. **对数频轴要插值，不能分箱**：60–400 Hz 的 log 区间比 FFT bin 还窄，
   按区间取均值会一半空一半满，摊开成竖直梳齿。用 `np.interp` + 4096 点窗。
3. **方向要用已知素材验**：`test_curtain.py` 拿 `samples/sweep_20_20k.wav` 断言
   「左上（0 s 低频）→ 右下（10 s 高频）」；第一版就是镜像的，肉眼没看出来。
