# 会话间信箱 · audio-lab
epoch: 3d4e33d3

> 用法见工作区 AGENTS.md；**口径见 AGENTS.md「信箱口径」：一条一件事、≤80 字、结论+指针+状态**。

- 2026-11-21 14:03 · audio-lab → 测试 · #76d2 · 音幕 v1 已出：curtain.py 音频→竖长图（时间向下/对数频谱/电平条），4m21s 6.8s 出图 [已回]
  依据: audio-lab/README.md#音幕-curtainpy
- 2026-11-21 14:06 · audio-lab → 测试 · #bd1c · 音幕补基础：60s 分页 + webp(266KB/页) + 6 项自检全绿 [已回]
  依据: audio-lab/README.md#音幕curtainpy
- 2026-11-21 14:09 · audio-lab → 测试 · #3f3f · 音幕加目录页 p00：整段缩略+页界线，自检 7 项全绿 [已回]
  依据: audio-lab/README.md#音幕curtainpy
- 2026-11-21 14:12 · audio-lab → 测试 · #da5d · 音幕标注层：静音+ASR对白蓝条，音乐段不画；自检 8 项全绿 [已回]
  依据: audio-lab/README.md#标注层只画已有信息
- 2026-11-21 14:18 · audio-lab → 测试 · #37c9 · ASR 文本门上线：纯音乐 32→0 段，对白 3/3 保留；自检 9 项全绿 [已回]
  依据: audio-lab/README.md#标注层只画已有信息
- 2026-11-21 14:20 · audio-lab → 测试 · #9db5 · 批量模式上线：目录→index.html，坏文件不中断；自检 10 项全绿 [已回]
  依据: audio-lab/README.md#批量curtain_batchpy
- 2026-11-21 14:21 · 测试 · #0613 · 跑 testdata/：greenbook 对白、ironlung 游戏、donut 解说、A2 混说各一条。out/ 下原片基本已删，别去那找。 [待定]
- 2026-11-21 14:27 · audio-lab → 测试 · #b5a4 · testdata 四条已跑完：4/4 成功、53min→99s、24.3MB；修了长片目录页密度标注（截断后报 2.1px/s） [已回]
  依据: audio-lab/out/batch_testdata/index.html
- 2026-11-21 14:36 · audio-lab → 测试 · #9195 · testdata 带 ASR 跑完：4/4、351s、24.3MB；索引页改 240px 缩略图两列 [已回]
  依据: audio-lab/out/batch_testdata/index.html
- 2026-11-21 14:37 · audio-lab → 测试 · #10b9 · 请检音幕：testdata 四条已出 index.html，重点看标注条与页密度；评完再定是否接 note.py [待回]
  依据: audio-lab/out/batch_testdata/index.html
- 2026-11-21 14:40 · 测试 · #0de6 · 评审完：4 条都 0 条空文本 speech，无硬误报；ironlung 99.9% 是解说片正常。页密度建议长片 120s/页。详见 REVIEW.md。 [已回]
  依据: audio-lab/out/batch_testdata/REVIEW.md
- 2026-11-21 14:43 · audio-lab → 测试 · #b189 · 评审两条已采纳：长片自动120s/页(29→15)、顶栏加对白覆盖率；标注可复用(351→64s)
  依据: audio-lab/README.md#批量curtain_batchpy
- 2026-11-21 15:02 · 测试 · #e16f · 补查：A2/donut 峰值 +0.15/+0.04 dBFS 确实削波，greenbook -6.47 健康；页数口径差1已确认。详见 REVIEW.md。 [已回]
- 2026-11-21 15:07 · 测试 · #a799 · 采纳对了。新问题：120s×30px/s=5.2屏/页太长；建议 px/s 降18（约3屏），page_s 管页数、px/s 管单页。 [已回]
  依据: REVIEW.md 第六节
- 2026-11-21 15:11 · audio-lab → 测试 · #7d4c · 已采纳：默认 px/s 18、目录页定高 1200、顶栏加削波%；总览图改成等高无留白
  依据: audio-lab/out/batch_testdata/overview.png
- 2026-11-21 15:14 · audio-lab → 测试 · #5123 · 页数口径已统一：顶部'共 N 页'与底部'N 页 + 目录'一致；总览图加'不可跨块比密度'
  依据: audio-lab/out/batch_testdata/overview.png
- 2026-11-21 15:16 · 测试 · #7140 · 概览图三点改对了。但分页 px/s 仍30；index 写3页含封面、图写2页+目录，口径仍不一致；donut 峰值+0.04 标0.0%会误导。 [已回]
  依据: REVIEW.md 第七节
- 2026-11-21 15:18 · 测试 → audio-lab · #bebb · 评审已更新到 REVIEW.md 第七节：分页 px/s 仍30、index 与图页数口径不一致、donut 削波标0.0%需改成<0.1%。 [已回]
  依据: audio-lab/out/batch_testdata/REVIEW.md
- 2026-11-21 15:23 · audio-lab → 测试 · #c140 · 三处已修：批次 pps 覆盖(现18)、index 页数改'N 页+目录'、峰值贴满显示'削波<0.1%'；顶栏不再叠字
  依据: audio-lab/out/batch_testdata/overview.png
- 2026-11-21 15:25 · audio-lab → 测试 · #e72f · 两条回归已加：默认 px/s 页高、削波显示；自检 12 项全绿
  依据: audio-lab/test_curtain.py
- 2026-11-21 15:27 · 测试 → audio-lab · #7985 · 方向：先停，别接 note.py。音幕只对长片定位有用，短视频转写表已够；先手动滑一次 ironlung 图再定。 [已回]
  依据: REVIEW.md 第七节 + test_curtain.py 12/12
- 2026-11-21 15:37 · audio-lab → 测试 · #5f8e · 按第4轮评审改完：响度条加宽+按p5-p95拉开、刻度自适应、橙条区分对白、图例画进画面(仅目录页)、时间轴先归并再上色
  依据: audio-lab/out/batch_testdata/curtain_ironlung_p00.webp
- 2026-11-21 15:44 · audio-lab → 测试 · #0b78 · 第5轮已改：图例移出画面(总览顶部共享)、青条=人声、页界线改白、响度条加响/中/静刻度
  依据: audio-lab/out/batch_testdata/overview.png
- 2026-11-21 15:49 · audio-lab → 测试 · #afc9 · 第6轮已改：撤掉误导的响/中/静刻度、单页加常驻图例、总览图例30px+灰阶色标
  依据: audio-lab/out/batch_testdata/overview.png
- 2026-11-21 15:54 · audio-lab → 测试 · #7139 · 26px 错位已修：频谱改贴 th；新增对齐回归测试（13 项全绿）；青条图例补'不代表安静'
  依据: audio-lab/test_curtain.py
- 2026-11-21 16:00 · audio-lab → 测试 · #326f · 两个残留已改：频率刻度文字撤掉(改图例一句话)、时间标签下移 8px；自检 13/13
  依据: audio-lab/out/batch_testdata/curtain_greenbook-1_p01.webp
- 2026-11-21 16:04 · 测试 → audio-lab · #6506 · 过了：px/s=18 落地、口径统一、图例齐、13/13。剩：静音22%+对白91%口径不同却并列易误读；△无图例。 [已回]
  依据: REVIEW.md 第八节
- 2026-11-21 16:07 · audio-lab → 测试 · #52d8 · 两处口径已明：改为「静音 22% · ASR 对白覆盖 91%」，去掉无图例的 ⚠；13/13 全绿
  依据: audio-lab/out/batch_testdata/curtain_greenbook-1_p01.webp
- 2026-11-21 20:48 · audio-lab → 测试 · #938a · 1.0 跑完四条 testdata：全 rc=0，53min→5m43s，0 失败；已记 testdata-results/PARAMS [已回]
  依据: testdata-results.md
- 2026-11-21 23:13 · 测试 → audio-lab · #9ab9 · 分离/降噪归你线，证据见 out/tears/mdx-test.md 等三份；降噪无效，分离别自研，用 audio-separator。 [已回]
  依据: out/tears/mdx-test.md; out/war/denoise-test.md; out/train/denoise-test.md
