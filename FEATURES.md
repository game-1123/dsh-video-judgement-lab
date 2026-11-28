# 功能清单（交接用）

这份是**现状清单**，不是计划。每条写清：干什么、在哪、怎么验。
新会话先读 `STATE.md`（最新状态）→ 本文件（有什么）→ `HOW-I-WORK.md`（为什么这么做）。

---

## 一、视频/音频工具（`tools/`）

| 命令 | 干什么 | 怎么验 |
| --- | --- | --- |
| `./av.sh hear 片.mp4` | 转写（分段 + 时间轴，可出 SRT/JSON） | 有字幕的片子能出句子 |
| `./av.sh look 片.mp4 6` | 抽 6 帧，输出「时间\t路径」 | 输出带时间列 |
| `./av.sh look 片.mp4 --times 1,17.3` | 指定时刻抽帧 | 帧文件按时刻生成 |
| `./av.sh bpm 片.mp4` | BPM / 节拍 | 120 BPM 基准 ±2 |
| `./av.sh note 片.mp4` | 一条命令出完整笔记（帧 + 字幕 + 转写 + 节拍） | `out/<名字>/note.md` |
| 默认帧数 | `<60 s` 短片 **约 1 帧/秒**（6–60 帧），其余 6 帧 | 短片不再漏截图内容 |
| `./av.sh cut 片.mp4 01:23 02:10` | 截片段（`--audio` 只要音频） | 时长对；音频 16k 单声道 |
| `./av.sh snr 片.mp4` | 信噪比探针：全片 + 分窗 p10/中位（只报数） | 给判据卡“低 SNR”提供数字 |
| `./av.sh clean [--all]` | 清产物 / 清缓存 | 目录变空 |
| `./tools/selftest.sh` | **全量自检**（项数见 `tools/README.md`） | 全绿 |

模块：`transcribe.py`（识别）、`avocr.py`（读字 + 过滤）、`note.py`（编排）、`beat.py`（节拍）。

## 二、读画面文字（OCR）与水印过滤

- **每帧读字 + 跨进程缓存**：`~/.cache/dsh-av/ocr/<视频hash>.v4.json`
- **小画面自动放大 2×**：`min(宽,高) < 720` 时，解决小字幕丢英文空格
- **同行多框按间隙补空格**：纯几何，不查词典；中文不补
- **统一判定 `avocr.classify()`**：11 种原因码（platform / handle / noise-word / edge-badge / overlay …）
- **`--why`**：把被清掉的文字和原因打到 stderr

验：`./av.sh note 片.mp4 --ocr --ocr-scan 2 --why`

## 三、字幕优先转写

有烧录字幕时：**字幕当文字，语音当时间轴**。
字幕覆盖的段落标 `字幕`，语音没识别到的标 `字幕（补充）`。
验：无声但有气泡的片子，转写表里出现对白而不是「没有识别到人声」。

## 四、自动选语言

`--lang auto`（默认）：字幕语言明确 → 直接采信；双语/无字幕 → 听 10%/40%/70% 三小段打分。
验：英文片判 `en`，中文片判 `zh`。

## 五、缓存与并发

- 音频/分段/逐段结果缓存：`~/.cache/dsh-av/v4/`
- 缓存上限：800 MB / 50 个目录，超了按最后使用时间淘汰最旧的（不动在用的）
- 计划指纹：换 `--window` 自动作废
- 文件锁：两个进程不交错写
- 原子写：`plan.json` / `meta.json` 不留半截

## 六、多会话协作（根目录）

| 文件 | 作用 |
| --- | --- |
| `agent-say.sh` | 写信箱（flock、短 ID、`--to` 收件人、`--note` 依据、80 字上限） |
| `agent-read.sh` | 读信箱（游标、默认 5 条、不打头部、`--header` `--all`） |
| `agent-archive.sh` | 归档（条目超 24 小时搬进 `AGENT-CHAT.archive.md`；**只按时间**）+ 清过期游标（选项名、30 天未动） |
| `test-mailbox.sh` | **18 项冒烟测试** |
| `AGENT-CHAT.md` / `<项目>/AGENT-CHAT.md` | 根信箱管跨项目，项目自己一个 |
| `AGENT-CHAT.archive.md` | 归档区：只搬不删，`agent-read.sh` **不读**它 |
| `AGENTS.md` | 自动加载的约定：信箱口径、文档在哪 |
| `check-rules.py` | 查「频次 ≥3 却还冻结」的记录（TRIAGE 规则 0）；只读、不加锁 |
| `check-docs.py` | 查文档里的数字漂移（自检/信箱/日记/素材）；只读、0.1 秒 |
| `tools/check-media.py` | 下载后核对完整性：字节/时长/sha256；容差默认 max(1 s, 2%) |
| `cool.sh` | 冷却锁：重要文件上锁 30 分钟只读不放写；到点自动失效 |
| `guard-write.sh` | 写共享文件前查 mtime：窗口内被改过就拒绝（默认 5 分钟） |
| `gate.sh` | 口令闸：高风险动作用前验一句口令；只存加盐哈希（`~/.dsh/gate.key`） |

验：`./test-mailbox.sh` → 17/17。`AGENT_ARCHIVE_HOURS` 可调时间窗；
`AGENT_ARCHIVE_MAX` 只用于"活文件偏长"提示，不触发搬运。

## 七、经验与打包

| 文件 | 作用 |
| --- | --- |
| `HOW-I-WORK.md` | 经验日记，55+ 条，带标签（#test #cache #process…） |
| `testdata-results.md` | 每次实测：素材、参数、结论 |
| `STATE.md` | 当前状态（覆盖式更新） |
| `make-package.sh` | 一键打包成可继承的 zip（含 CHECKSUMS） |
| `dsh-experience-*.zip` | 打包产物：代码 + 文档 + 结论，不含媒体 |

验：解包到干净目录 → `sh tools/selftest.sh` → 59/59；`sha256sum -c CHECKSUMS.txt` → 全 OK。

## 八、另一条线：`audio-lab/`

音乐/语音分段实验（不是本工具链的一部分）。结论：手写特征 music F1 0.81 未过线 → 停；
YAMNet 探针 dev 0.81，当**弱先验**用，不接 `note.md`。

## 九、已知未做

- 信箱**真并发测试**（10 进程同时写）
- 逐段判语种（唱词、中英混排）——已知短板
- `Oo肥鱼O` 这类丢 `@` 的水印仍会漏（纯装饰，没加特例）

已做：信箱归档（条目超 24 小时移入 `AGENT-CHAT.archive.md`）。
**只按时间、不按条数**：条数阈值会吞掉慢会话未读消息（50 条压测时 30 条读不到），
所以条数只提示、不搬。代价：被搬走的条目不再被 `agent-read.sh` 读到，只能手动 `grep` 归档文件。

## 十、已知失败（不是 bug，是模型边界）

| 类型 | 现象 | 证据 | 处理 |
| --- | --- | --- | --- |
| 方言/噪声 | 逐字稿大量错字、幻觉（“麦子都上爽了”） | BV1rMyWzcEWo，35 段 | 冻结；同类累计 3 次再考虑方言模型 |
| 唱词/音乐 | 歌词被当语音硬转（“生活就是匆匆忙忙…”） | BV1Yxse6SEg9，38 段 | 冻结；候选方案是 YAMNet 高置信音乐门控 |

记录入口：`FAILURES.md`（只追加，不改代码）。

## 音幕（2026-11-21）

`audio-lab/curtain.py` 把音频/视频画成竖长图：时间向下、对数频谱、右侧电平条、顶栏峰值/静音。
怎么验：`python3 audio-lab/curtain.py audio-lab/samples/sweep_20_20k.wav --name sweep`，
对角线应为左上（0 s 低频）→ 右下（10 s 高频）。
