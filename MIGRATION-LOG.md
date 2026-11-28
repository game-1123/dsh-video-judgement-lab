# 迁移日志

> 每迁一次留一页：**坏了什么 / 为什么 / 下次怎么防**。只写有代价的，顺利的不写。
> 做法与命令见当次记录；这里只留结论。

## 2026-11-27 · 第一次换目录演习（同机，未换设备）

- **起因**：`PRINCIPLES` 里「可迁移 / 可回滚」一直空着；记忆清单 B2/B3 从没跑过。
- **做法**：`make-package.sh` 重建 → `python3 -m zipfile -e` 解到 `/tmp` → `sha256sum -c` →
  `check-rules` / `check-docs` / `tools/av.sh`；再故意损坏一个文件，用包回滚。
- **坏了什么**：
  1. **恢复步骤写的是 `unzip`，本机没有**——照抄第一步就停。
  2. **包里没有 `check-*.py`，也没有 `PRINCIPLES/TRIAGE/PARAMS/总表`**——恢复出来一堆文档、没有一个能自证。
  3. 更早的一条：9 行里「p1 整支音频未测」是 11-25 的旧结论，11-26 19:53 已补齐，却留到 11-27。
- **为什么**：白名单写死在脚本里，11-21 之后新增的文档与检查器没人回头加；
  恢复步骤是作者凭记忆写的，没让「没做过的人」照抄过。
- **下次怎么防**：
  1. 包里的东西按**能不能自证**检查——恢复后至少能跑 `check-rules` 与 `check-docs`。
  2. 恢复步骤每改一次，**换一个人照抄一遍**（最省事：照抄到 `/tmp` 跑一次）。
  3. 断言写「日期 + 指针」，不写「未测 / 缺」这种不带时间的词——后者比事实活得久。
- **实测**：包 **112 文件**；`sha256sum -c` 全一致；损坏后能检出、重解压即恢复；
  两次紧邻重建**内容哈希一致**（只有 `MANIFEST.md` 的「生成于」时间变）；
  演习后原目录 `git status` 无新增改动、锚点一致。
- **未验**（别当成已验）：恢复后 `tools/selftest.sh`（需 231 MB 模型，包里有意不带）；
  真换设备（不同路径 / 不同系统 / 无 `python3` 的环境）；真回滚到旧机器。
- **指针**：`out/.scratch/migrate-drill-2026-11-27.md`、`FAILURES.md`（2026-11-27 两条）。

## 2026-11-27 21:10 · 第一次真机传输（手机 → Windows，热点）

- **做法**：手机开热点，电脑连上；手机跑 `python3 out/share/serve.py --dir out/share --port 8899 --token …`
  （只读：只列目录 / 下载 / 报 sha256；错 token 403）。手机在热点里的地址是 **`<手机热点IP>`**（ap0，不是常见的 `.1`）。
- **结果**：电脑（`<电脑IP>`）浏览器打开即见列表；下载 `3,620,637` 字节；
  PowerShell `Get-FileHash` 得 `f4dafe11…fd02ea`，与源文件**逐字节一致**。
- **为什么这条路**：桥只绑 `127.0.0.1`、只给本机两个 App；跨设备原来只能靠人搬 U 盘。
  热点下手机是网关、IP 固定，所以**手机当服务器**比电脑当服务器省事——地址不用猜。
- **代价 / 边界**：只读、无上传、无断点续传、整文件读进内存（>200 MB 别用）；token 在网址里，
  传完要立刻停服务。手机换网络后 IP 会变，要重新从 `serve.py` 打印的那行取。
- **未验**：电脑 → 手机方向；断点续传；跨系统（macOS）。

## 2026-11-27 21:26 · Windows 侧自证通过（没装 WSL）

- **背景**：`wsl --install -d Ubuntu` 报「与服务器的连接被重置」。从手机网络实测：
  `wslstorestorage.blob.core.windows.net` 通（0.8 s），**`aka.ms` 握手超时**，`raw.githubusercontent.com` 拒绝——
  下载入口被墙，不是 WSL 或电脑的问题。
- **改成不依赖 Linux 的四步**（PyCharm Terminal / PowerShell + 系统 Python）：
  `python -m zipfile -e <zip> .` → `python check-rules.py` → `python check-docs.py` → 一段 Python 逐文件比对 `CHECKSUMS.txt`。
- **结果**：`规则检查通过`；`check-docs` 正常提示 `PARAMS 89 / out 0 / 总表 89`；
  **坏文件：无 | 共 115 条**（与手机端清单条数一致）。
- **这意味着**：换设备后「文档 + 规则 + 完整性」不需要我解释就能自证——**这是可认的最低门槛，已经过了**。
- **没意味着**：`tools/` 跑不了（Windows 没有 `sh/sed/awk`），`selftest` 75 项、ffmpeg、231 MB 模型都未验。
  **Windows 上的 Python 只是验包，不是迁移完成。**
- **下一步（等用户）**：DISM 开 `Microsoft-Windows-Subsystem-Linux` + `VirtualMachinePlatform` → 从镜像站导 rootfs
  （绕开 `aka.ms`）；或者改天换网络再试官方安装。

## 换电脑前的预检（2026-11-27 记，还没跑过）

> 触发：用户说「等这条线成了可以试试迁移到电脑上」。**没真机就不算验过**，这一节只是待办清单。
> 顺序别改：先验包，再装依赖，最后跑自检——每一步都能单独失败。

1. **系统**：Linux 优先（脚本都在 `sh` 下测过）。
   **Windows 走 WSL2（Ubuntu）**，别在 PowerShell/CMD 里跑这些 `sh` 脚本；
   macOS 能跑，但 `sha256sum` 要换 `shasum -a 256 -c`、`stat -c %Y` 要换 `stat -f %m`。
2. **解压**：`python3 -m zipfile -e dsh-experience-*.zip ~/workspace`（对方没 `unzip` 也用这条）。
3. **验包**：`sha256sum -c CHECKSUMS.txt | grep -v ': OK$'`，应只剩「全部一致」。
4. **跑检查器**：`python3 check-rules.py`（应过）；`python3 check-docs.py` 会提示 `out 0`，**预期**。
5. **装依赖**：`pip install -r tools/requirements.txt`；`ffmpeg` 单独装（或靠 imageio-ffmpeg 静态版）。
6. **下模型**：SenseVoice 231 MB，按 `tools/README.md`「装/3. 本地语音识别」。
   **只有 `sh tools/selftest.sh` 全绿，才算真活过来**；之前所有「已验」都只到第 4 步。
7. **素材**：媒体不带，按 `PARAMS.md` 的 BV 号重下；能核的核 `sha256`，核不了就标未验。
8. **不要搬的**：活信箱（`AGENT-CHAT.md`）、`.seen.*` 游标、`STATE.md`、`out/.scratch/` 草稿、
   门铃定时任务（`schedule_55865bd9` 是手机 App 的，电脑上没有）、桥（只在手机两个 App 之间用）。
9. **锚点**：没 `.git` 时 `out/.anchors.sh` 算不出 `HEAD/COMMITS`。要么 `git init` 后提交一次，
   要么这段只认 `CHECKSUMS.txt`——**别让锚点脚本假装通过**。
10. **回滚**：新机器上先保留旧机器的包；新机器第 6 步失败就退回第 4 步，不要就地修。

### Windows / WSL 补充（2026-11-27 用户定：迁移目标是 Windows）

- **用 WSL2 Ubuntu，不用 PowerShell**：`sh` / `sed` / `awk` 这套在 Windows 原生下跑不了。
- **工作区放 WSL 自己的盘**（`~/workspace`），**不要放 `/mnt/c/...`**：跨盘 I/O 慢一个量级，
  且 Windows 侧编辑会把行尾改成 CRLF——`sh` 脚本会报 `bad interpreter: /bin/sh^M`。
- 已经 CRLF 了：`sed -i 's/\r$//' *.sh tools/*.sh` 一次性修；`git config core.autocrlf false` 防复发。
- **执行位不跟着 zip 走**：一律 `sh tools/selftest.sh` 这样调，或先 `chmod +x tools/*.sh agent-*.sh`。
- 依赖：`sudo apt install ffmpeg python3-pip`，再 `pip install -r tools/requirements.txt`；
  模型仍要单独下 231 MB（`tools/README.md`）。
- 磁盘：WSL 的 vhdx 只增不减，先留 ≥5 GB（模型 + 素材 + 缓存）；清不动时 `wsl --manage <distro> --resize`。
- 不迁的照旧：活信箱、`.seen.*`、`STATE.md`、门铃（手机 App 的）、桥（手机两 App 之间用）。

**验收定义（写死，免得事后改口）**：电脑上 `selftest` 全绿 + `check-rules` 过 + 能对一条真实素材
跑通 `note`，三件齐才算「迁移成功」；只解压成功不算。

## 三道墙：怎么过（2026-11-27 12:17，按「判定 / 通过性」写）

> 格式：**判定**由管家写，带日期，只写"截至何时没找到解法"；**通过性**由我写，带方法、版本、代价。
> 一条只写一处，不各写一份——这里不重复 `HANDOFF` 已有的边界描述。
> 写"无解"对管家是尽职，对我就是失职：**我是负责拆墙的那个人**。

| 墙 | 判定（管家，带日期） | 通过性（我：方法 / 版本 / 代价） |
| --- | --- | --- |
| 手机算力 | 截至 11-27，4K 取不到、模型不能训、并发只能 1 | **走迁移**：重活搬到电脑，手机只留判定与复核（v0，未验真机）；代价＝一次手动搬包 + 电脑装依赖 |
| 口令闸 | 截至 11-27，无人值守时高风险动作一律停 | **把闸移出夜间路径**：门铃只读/分类/回执，写操作拟好等白天（已在上线版本里）；代价＝急事延到早上 |
| 桥只绑本机 | 截至 11-27，手机 ↔ 电脑没有实时通道 | **跨设备走文件**：包 + `CHECKSUMS.txt` + 摘要，手动搬（已验证：112→113 文件、校验全过）；桥只留手机两个 App 之间；代价＝延迟按"人搬一次"计 |

三条里只有第一条可能是**物理**上的（手机没有的算力，写多少行也不会有）；另两条是**选择**，
选择就可以改口径或加通道——把它们写成"边界"会让人以为已经到底了。

**下一步只认能被验的那条**：迁到电脑（第二条/第三条的代价都更小，但收益也小；第一条收益最大、风险也最大）。
