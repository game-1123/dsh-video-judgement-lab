# 视频总结的取材参数（每次追加）

> 一个视频一条**可直接复制执行**的复原命令，不写"同上"、不写理想命令。
> 哈希 + 命令 = 可复现；缺一半都不够。
> 产物：`out/<名字>/SUMMARY.md`；工具失败记 `FAILURES.md`。

## 汇总（先看这张表）

| # | 素材 | 类型 | 信息在 | 时长 | 取材方式 | 量 | 耗时 | 结果 |
| - | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | pomegranate | 游戏实况（恐怖改版 PvZ） | 画面 | 434 s | hear + look | 1 段 + 28 帧（VAD 回退：未知） | hear 4m06s（实测，作废） | 成功；`note --ocr` 卡死 |
| 2 | aibagu | PPT 科普（带字幕） | 画面 | 608 s | OCR（不转写） | 44 帧 | 约 2 min（未精确计时） | 成功 |
| 3 | bug | 电影解说 | 口播 | 395 s | hear + look | 49 段 + 18 帧 | 未计时 | 成功 |
| 4 | ai585 | AI 新闻日报 | 两者 | 203 s | hear + OCR | 26 段 + 25 帧 | 未计时 | 成功 |
| 5 | l4d | 游戏地图短评 | 口播 | 105 s | hear + look | 14 段 + 12 帧 | 未计时 | 成功 |
| 6 | pcge | 恐怖实况（英文原片） | 口播 | 948 s | hear + look | 126 段 + 10 帧 | 约 2 min | 成功 |
| 7 | hackgames | 游戏圈盘点（段子化） | 口播 | 210 s | hear + look | 28 段 + 16 帧 | 下载 11 s；hear 18 s | 成功 |
| 8 | feifan | 电影解说（剧情向） | 口播 | 1100 s | hear + look | 144 段 + 6 帧 | 下载 12 s；hear 81 s | 成功 |
| 9 | hulk | 漫威电影解说 | 口播 | 1037 s | hear + look | 125 段 + 6 帧（VAD 回退：否） | 下载 11 s；hear 70 s | 成功 |
| 10 | plant | 改版关卡实况 | 口播（稀疏） | 1071 s | hear + look | 268 段（有效约 39）+ 6 帧 | 下载 13 s；hear 80 s | 成功 |
| 11 | riddick | 科幻片解说 | 口播 | 990 s | hear + look | 125 段 + 6 帧（VAD 回退：否） | 下载 14 s；hear 69 s | 成功 |
| 12 | survival | 游戏推荐榜单 | 口播（密集） | 1377 s | hear + look | 172 段 + 6 帧（VAD 回退：否） | 下载 11 s；hear 130 s | 成功 |
| 13 | abyss | 游戏吐槽/评测 | 口播 | 1477 s | hear + look | 171 段 + 6 帧（VAD 回退：否） | 下载 15 s；hear 98 s（实测） | 成功 |
| 14 | dialect | 方言盘点（竖屏、带字幕） | 口播（多方言） | 987 s | hear + OCR | 136 段 + 18 帧 | 下载 7 s；hear 73 s（实测） | 部分崩：娄底话乱码，粤语正常 |
| 15 | english | 英语学习方法（纯英文） | 口播（英文） | 527 s | hear + look | 67 段 + 4 帧（VAD 回退：否） | 下载 5 s；hear 41 s（实测） | 成功；`--lang en` 可读度约 95% |
| 16 | short | 游戏二创短片（44 s） | 口播（稀疏） | 44 s | hear + look | 6 段 + 5 帧（VAD 回退：否） | 下载 4 s；hear 6 s（实测） | 成功；短素材倍数被固定开销拉低 |
| 17 | friends | 无字幕英文片段（52 s） | 口播（英文） | 52 s | hear + look | 7 段 + 4 帧（VAD 回退：否） | 下载 4 s；hear 6 s（实测） | 成功；无字幕可读度约 90% |
| 18 | whfood | 战锤 40K 世界观科普（美食壳） | 口播 | 1168 s | hear + look | 146 段 + 5 帧（VAD 回退：否） | 下载 9 s；hear 112 s（实测） | 成功 |
| 19 | pxgame | 游戏宣传/自述（61 s） | 两者 | 61 s | hear + look | 8 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 8 s（实测） | 成功；短倍数无参考价值 |
| 20 | pm | 设定讨论/观后感（70 s） | 口播 | 70 s | hear + look | 9 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 7 s（实测） | 成功；角色名 ASR 存疑 |
| 21 | hulkai | AI 生成漫威短剧（33 s） | 两者 | 33 s | hear + look | 6 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 5 s（实测） | 成功；AI 生成、剧情碎片 |
| 22 | brain | AI 记忆系统方案（104 s） | 两者 | 104 s | hear + look | 12 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 11 s（实测） | 成功 |
| 23 | bro | PvZ 魔改实况 | 口播 | 1075 s | hear + look | 158 段 + 3 帧（VAD 回退：否） | 下载 5 s；hear 79 s（实测） | 成功 |
| 24 | l4drun | 游戏速通实况（无解说） | 画面 | 967 s | hear + look | 242 段（117 静音）+ 3 帧（VAD 回退：否） | 下载 6 s；hear 81 s（实测） | 成功；无口播，转写无价值 |
| 25 | lawabiding | 电影解说（复仇片） | 口播 | 1162 s | hear + look | 145 段 + 3 帧（VAD 回退：否） | 下载 5 s；hear 74 s（实测） | 成功 |
| 26 | fish | 虚拟形象整活（129 s） | 口播 | 129 s | hear + look | 21 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 9 s（实测） | 成功 |
| 27 | hamlet | 舞台剧录像（上半场） | 口播（莎剧英文） | 2622 s | hear + look | 325 段 + 3 帧（VAD 回退：否） | 下载 8 s；hear 189 s（实测） | 成功；莎剧 ASR 质量一般 |
| 28 | bigfish | AI 角色互动记录（282 s） | 两者 | 282 s | hear + look | 20 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 13 s（实测） | 成功；后半段才是独白 |
| 29 | whale | AI 角色唱歌整活（507 s） | 两者 | 507 s | hear + look | 64 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 40 s（实测） | 成功；唱歌段 ASR 不可靠 |
| 30 | fifty | AI 角色生存独白（54 s） | 两者 | 54 s | hear + look | 7 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 8 s（实测） | 成功；数字全对 |
| 31 | whale2 | AI 角色配置教程（220 s） | 两者 | 220 s | hear + look | 31 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 20 s（实测） | 成功；PPT+口播 |
| 32 | free | 开源工具推广（34 s） | 两者 | 34 s | hear + look | 5 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 6 s（实测） | 成功；数字 76/16 矛盾待核 |
| 33 | soundtry | DSH 插件介绍（音频理解） | 两者 | 213 s | hear + look | 29 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 21 s（实测） | 成功 |
| 34 | bonsai | 本地大模型部署实录（1057 s） | 两者 | 1057 s | hear + look | 138 段 + 3 帧（VAD 回退：否） | 下载 5 s；hear 86 s（实测） | 成功；含三值量化讲解 |
| 35 | mem | AI 记忆系统设计方案（180 s） | 两者 | 180 s | hear + look | 24 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 15 s（实测） | 成功；设计稿非成品 |
| 36 | qqds | 踩坑经验（AI 接 QQ） | 口播 | 155 s | hear + look | 20 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 14 s（实测） | 成功 |
| 37 | fish3 | AI 翻车实录（37 s） | 口播 | 37 s | hear + look | 5 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 6 s（实测） | 成功 |
| 38 | fish4 | AI 角色梗讲解（37 s） | 两者 | 37 s | hear + look | 5 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 5 s（实测） | 成功 |
| 39 | agent | Agent 科普（906 s） | 两者 | 906 s | hear + look | 114 段 + 3 帧（VAD 回退：否） | 下载 5 s；hear 84 s（实测） | 成功 |
| 40 | keepfish | AI 角色态度自述（123 s） | 两者 | 123 s | hear + look | 19 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 12 s（实测） | 成功 |
| 41 | cost | AI 玩 MC 实况（353 s） | 两者 | 353 s | hear + look | 89 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 27 s（实测） | 成功；标题无账单 |
| 42 | bean | 憨豆先生第二集（纯画面） | 画面 | 983 s | look | 245 段（138 静音）+ 9 帧（VAD 回退：否） | 下载 5 s；hear 72 s（实测） | 成功；无对白无字幕，转写无价值 |
| 43 | yue | 纯粤语闲聊（577 s） | 口播（粤语） | 577 s | hear + look | 85 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 56 s（实测） | 成功；yue 可读度约 90% |
| 44 | news | 粤语新闻（949 s） | 口播（粤语） | 949 s | hear + look | 125 段 + 3 帧（VAD 回退：否） | 下载 5 s；hear 78 s（实测） | 成功；yue 可读度约 95% |
| 45 | hzz | 粤语栋笃笑（片段 5 min） | 口播（粤语） | 片段 300 s（全片 5440 s） | hear + look | 42 段 + 3 帧（VAD 回退：否） | 下载 86 s；hear 26 s（实测） | 成功；片段法 |
| 46 | cy | 川渝话脱口秀（618 s） | 口播（川渝） | 618 s | hear + look | 87 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 52 s（实测） | **失败（非铁证）**：严格 18.6% / 含半懂 69.8%（n=43）；旧“约 50%”作废 |
| 47 | football | 国足采访（退钱哥） | 口播（多人抢话） | 152 s | hear + look | 21 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 15 s（实测） | 不算失败（n=21 样本不足，只记）；F2 未测 SNR，标签降 F1 |
| 48 | piano | 纯钢琴翻弹（145 s） | 画面/音乐 | 145 s | hear + look | 35 段（26 静音）+ 3 帧（VAD 回退：否） | 下载 4 s；hear 12 s（实测） | 成功；纯音乐 VAD 完全误判 |
| 49 | kimi | 日语电影片段（10 min） | 口播（日语） | 片段 600 s（全片 9947 s） | hear（只下音频） | 67 段（VAD 回退：否） | 下载 11 s；hear 33 s（实测） | 成功；日语可读度约 90%+ |
| 50 | trade | 财经数据解读（244 s） | 两者 | 244 s | hear + OCR | 31 段 + 8 帧 OCR（VAD 回退：否） | 下载 4 s；hear 25 s（实测） | 成功；数字全对，我误读过一次 |
| 51 | queen | 女王抗疫演讲（英式英语） | 口播（英文） | 255 s | hear + look | 35 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 21 s（实测） | 成功；可读度约 95% |
| 52 | dshvid | DSH 视频插件介绍（46 s） | 两者 | 46 s | hear + look | 5 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 9 s（实测） | 成功；成本数字不可读 |
| 53 | dshperm | DSH 受限权限踩坑（62 s） | 两者 | 62 s | hear + look | 8 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 8 s（实测） | 成功；Windows ACL 副作用 |
| 54 | cheap2 | DSH 看视频插件 v2（103 s） | 两者 | 103 s | hear + look | 13 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 11 s（实测） | 成功；成本数字存疑 |
| 55 | war | 战争片原片 ASR 基线（775 s） | 口播（被噪声掩蔽） | 775 s | hear（只下音频） | 41 段 + 0 帧（VAD 回退：否） | 下载 4 s；hear 30 s（实测） | 触发成立（**仅指需要语音增强**）；可读结论按 n<40 **只记**；噪声掩蔽≠音乐掩蔽 |
| 56 | ghost | 俄语动画（中字，OCR） | 画面 | 872 s | look + OCR 58 帧 | 31 帧有字幕 | OCR 58 帧（未计时） | 成功；俄语靠字幕 |
| 57 | train | 猜火车酒吧戏（叠加掩蔽） | 口播（英文） | 208 s | hear + look | 25 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 16 s（实测） | **样本不足（线索，n=16）**：严格 19%/含半懂 44%；归因 F3+F4，F2 已撤 |
| 58 | kings | 国王的演讲（英格兰 RP+口吃） | 口播（英文） | 296 s | hear + look | 45 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 19 s（实测） | 成功；可读度约 80%，口吃干扰 |
| 59 | brave | 勇敢的心演讲（苏格兰腔） | 口播（英文） | 78 s | hear + look | 9 段 + 3 帧（VAD 回退：否） | 下载 4 s；hear 7 s（实测） | 成功；可读度约 90% |
| 60 | hello | Adele Hello（音乐掩蔽基线） | 口播（英文歌） | 299 s | hear（只下音频） | 32 段 + 0 帧（VAD 回退：否） | 下载 4 s；hear 18 s（实测） | 成功；人声清楚，非掩蔽素材 |
| 61 | hello2 | Adele Hello 官方 MV（第二基线） | 口播（英文歌） | 367 s | hear（只下音频） | 27 段 + 0 帧（VAD 回退：否） | 下载 4 s；hear 18 s（实测） | 成功；人声清楚，非掩蔽 |
| 62 | tears | 银翼杀手雨中独白（配乐掩蔽） | 口播（英文独白） | 235 s | hear（只下音频） | 59 段 + 0 帧（VAD 回退：否） | 下载 4 s；hear 19 s（实测） | **无法判定**：只算关键句覆盖、未算严格/含半懂（覆盖不能替代可读度） |
| 63 | between-ep018 | 视频播客（标题称对谈，实为单人独白） | 口播 | 1489 s | hear | 213 段 + 0 帧 | 下载 2 s；hear 1m48s（实测） | 成功；正片无 BGM；类别不符 ① |
| 64 | inbetween-ep1 | 双人对谈播客（2 人） | 口播 | 2237 s | hear | 292 段 + 0 帧 | 下载 3 s；hear 2m46s（实测） | 成功；正片无 BGM；覆盖 40% 系清单取自文案 |
| 65 | london-street-01 | 伦敦街头采访（英式口音） | 口播（英文） | 470 s | hear（--lang en） | 58 段 + 0 帧 | 未计时（后台） | 成功；可读 96%；标题词未口播 |
| 66 | m2-scotland | BBC 苏格兰新闻（苏格兰腔+快语速） | 口播（英文） | 307 s | hear（--lang en） | 38 段 + 0 帧 | hear 18 s | **样本不足（n=28 不计数）**：43%/82% 保留，只作线索；清单顺序违规 |
| 67 | m1-ktv | KTV 唱歌教学（音乐在、单人） | 口播 | 534 s | hear | 68 段 + 0 帧 | hear 约 40 s | 成功；覆盖 10/10、可读 100%；缺 F1 多人 |
| 68 | m1-c4 | 多人连麦吵架（≥3 人+音乐） | 口播 | 656 s | hear | 91 段 + 0 帧 | hear 约 45 s | **只记**：严格 35%/含半懂 78%（等距 40 句）；去 F2 后只剩 F1，单因素不判失败；原报 54% 取样偏前段 |
| 69 | m3-lecture | 金灿荣 70 分钟讲座（③ 长片） | 口播 | 4249 s | hear | 571 段 + 0 帧 | hear 288 s（RTF 0.0678） | 跑得完、RTF 正常；中断续跑不合格；**可读 47.5%/含半懂 100% → 灰区无法判定**（主因截断） |
| 70 | d4-minnan | 闽南语德化老农访谈（④ 方言） | 口播（方言） | 753 s | hear | 92 段 + 0 帧 | 未计时 | **失败（铁证）**：可读 7.5%（严）/48%（含半懂），n=40 |
| 71 | d5-numbers | 10 月经济数据解读（⑤ 数字密集） | 口播+画面字 | 约 900 s | hear + OCR 抽帧 | 未计段 + 30 帧 | 未计时 | 14 处数字全对；抓 1 处一字反转；**可读严格 60%/含半懂 100%（n=40 抽）** |
| 72 | elbow | 「肘击水泥地的代价还是太大了」meme 梗片 | 画面字 | 30.2 s | look 30 帧 + note --ocr + hear + snr | 30 帧 + 1 段 | **OCR 30 帧 21.5 s**（0.72 s/帧，简单画面）+ hear 3 s = 总 24.5 s | **零台词**（YAMNet music 97%/speech 0.00）；hear 只出「我。」幻觉；信息全在 0–6 s 的 X 帖子截图里 |
| 73 | d5b-nvidia | 英伟达财报拆解（⑤ 第三条） | 口播+数据卡 | 657 s | hear + OCR 抽帧 | 未计段 + 22 帧 | 未计时 | 16 处里 **2 处错且复核成立**（438→430.8、105→100.05）；可读 47.5% 属**灰区**、不计可读失败（数字类判定不受影响） |
| 74 | d5c-hikvision | 海康威视三季报逐行读（⑤ 第四条） | 口播+数据卡 | 469 s | hear + OCR 抽帧 | 61 段 + 22 帧 | **总 109 s**：ASR 约 33 s + OCR 22 帧约 65 s（**3 s/帧，表格密集**）+ 抽帧/BPM 约 10 s | 切数字复现 5 处；营业成本 373.0→373.6 |
| 75 | e2e-numfix | 数字校正端到端（note --ocr） | 口播+数据卡 | 469 s | note --ocr | 30 帧 + 转写 | 未计时 | 拼接 4/4；OCR 层 0 触发；无逐条日志 |
| 76 | dfish2 | 「解构自我意识+上下文token痛点」桌宠记忆方案 | 口播+画面字 | 143 s | look + note --ocr(40帧) + hear | 18 段 + 40 帧 | note --ocr 40 帧约 2 分半 | 18 段、严格≈72%（n=18 不足 40 不计数）；**信息主要在画面：数值/流程图/概率全在图里** | 
| 77 | fish8 | Day8 压缩恐惧（桌宠自述） | 口播+画面字 | 136 s | note --ocr | 18 段 + 7 屏 | note --ocr 约 40 s | 18 段、严格≈83%（n=18 不计数）；画面字与口播逐句对应 |
| 78 | fishhand | dsh-screen 插件宣传片（看屏幕+操作电脑） | 口播+画面字 | 69 s | note --ocr | 10 段 + 7 屏 | note --ocr 约 20 s | 10 段、严格≈80%（n=10 不计数）；画面字即完整文案 |
| 79 | ururu3 | 后室里的乌鲁鲁3（AI 剧情短片） | 口播+画面 | 1743 s | hear（--lang zh）+ look | 110 段 + 3 帧 | hear 约 2 分 | 110 段、严格≈65%（抽样 40）；名字转写混乱，需对画面认人 |
| 80 | fishwill | 大肥鱼可以拥有“意志”吗（开源项目宣传片） | 画面字+口播 | 151 s | hear + look（11 点） | 转写 1 段 + 11 帧 | hear 约 20 s | 机制讲清、无失败样本；“意志”是修辞，README 更克制 |
| 81 | dsh-butler | DSH 一个多月：4200 块饭钱长出大管家（复刻手册） | 口播+画面字 | 302 s | hear + look（12 点） | 转写 1 段 + 12 帧 | hear 约 40 s | 6 条机制讲透；成功面宣传片，无失败率 |
| 82 | read-anim | dsh-read-animation 插件发布（读 GIF/动 WebP） | 画面字+动作 | 30 s | look（8 点）+ hear（无人声） | 8 帧 + 0 段 | look 约 5 s | 拆帧+时间戳思路对；一条演示 153K tok，成本未评 |
| 83 | dsh-full | 满配 DSH 桌面端教程（五个能力槽） | 口播+画面字 | 1191 s | hear 分 4 段 + look（20 点） | 4 段转写 + 20 帧 | 每段 hear 约 60–90 s | 四步装法讲清；免费云端生视频不可用；未验成本与失败率 |
| 84 | next-to-you | 钢琴翻弹 Ken Arai-Next to You（寄生兽 OST） | 纯音乐+画面 | 144.6 s | hear（无人声）+ bpm + 响度/起音分析 | 0 段 + 6 帧 | bpm 3 s；分析 5 s | 无旁白；103 BPM 强 rubato（CV 0.31）；G 大调色；密度 0.1→11 音/秒；134 s 后静音黑屏 |
| 85 | city-blue | Mili - City Blue 官方歌词版（189 s） | 画面字+口播（唱） | 189 s | look + 逐行 OCR + bpm | 38 帧 + 歌词 26 行 | bpm 2 s；OCR 约 1 分 | 整首一张静态插画；只有歌词在换；199 BPM；片尾赞助名单 |
| 86 | saikai | Mili - SAIKAI（再会）【边狱巴士】歌词版 | 画面字+口播（唱） | 324 s | look + 逐行 OCR | 65 帧 + 歌词 30 行 | OCR 约 2 分 | 整首一张静态插画；片尾 Mili 猫 logo；歌词主题=养育与再会 |
| 87 | tiantian | Mili - TIAN TIAN（天天）【边狱巴士】歌词版 | 画面字+口播（唱） | 254 s | look + 逐行 OCR | 64 帧 + 歌词 40 行 | OCR 约 2 分 | 整首一张静态插画；中英双语歌词 + 两段独白；片尾制作名单 |
| 88 | hero | Mili - Hero（英雄）【边狱巴士】歌词版 | 画面字+口播（唱） | 215 s | look + 逐行 OCR | 7 帧 + 歌词 45 行 | OCR 约 2 分 | 整首一张静态插画；玩具兵布景；三首连读见 SUMMARY |
| 89 | hamlet-5 | 《哈姆雷特》全片（巴比肯 2015 版，5 支） | 两者 | 167:54 | hear + look | 字幕 5/5 + 每支 6–12 帧；音频 5/5 整支 | 未计时 | 成功；音频五支齐；片尾已读 |
| 90 | synthdata | 合成数据科普（竖屏口播 + 大字幕） | 口播 | 147.7 s | hear + look | 10 段 + 7 帧 | 下载 3 s；hear 14.5 s（实测） | 成功；术语 4 处错（Sora/GPT-4）；「必经」无数字 |
| 91 | deceive | AI 智能体失控事件复盘（口播 + 屏录 + 大字幕） | 混合 | 1317.4 s | hear + look | 166 段 + 10 帧 | 下载 40 s；hear 1m58s（实测） | 成功；严格≈50%（切分假性偏低）；专名多处错 |
| 92 | emotion3 | 「AI 有没有感情」散文（AI 画面 + 旁白） | 混合 | 180.7 s | hear + look | 23 段 + 5 帧 | 下载 8 s；hear 15.9 s（实测） | 成功；n<40 不计数；观点型 |


读法：**耗时对 1、6、7、8、9、10、11、12、13、14、15、16、17、18、19、20、21、22、23、24、25、26、27、28、29、30、31、32、33、34、35、36、37、38、39、40、41、42、43、44、45、46、47、48、49、50、51、52、53、54、55、56、57、58、59、60、61、62 有实测**，其余“未计时”，别拿这张表算平均。
方向性观察（样本 9 条）：干净环境下 ASR 约 **10–15× 实时**；OCR 按帧算，帧数一多
和转写同量级；真正会失控的是 `--ocr-scan`（点数无上限）。

**关于 1 和 9 的 15 倍差异（2026-11-21 01:55 核查）**：

- 第 9 条（hulk，1037 s / 70 s）日志明确写「**已缓存 0 段，本次补 125 段**」，
  125 段覆盖 0:00–17:16，**不是缓存命中、也没有漏段**，14.8× 是真实速度。
- 第 1 条（pomegranate，434 s / 4m06s）是在**刚 kill 掉卡死的 `note.py` 之后 1 分钟**跑的，
  当时可能有残留解码进程、又是首次冷启动。**环境不干净，这个数不能当基线。**
- 结论：估成本用 9 的数量级（干净环境、多线程），第 1 条的数作废。
- 以后计时前先确认没有别的 python/ffmpeg 在跑，否则数字没有可比性。

## 待补维度（跑一条勾一条，不急）

> 目的：给“选型规则”和“边界结论”补对照组，不是凑数量。

- [x] **纯画面、无口播**（憨豆第二集，983 s，无字幕无对白；结论：只能抽帧，别跑 hear/OCR）
- [x] **单一方言：纯粤语**（《标准粤语，高手过招》577 s，`--lang yue` 可读度约 90%）
- [x] **单一方言：纯四川话**（《川渝女孩子不温柔》618 s，可读度约 50%，明显差于粤语）
- [ ] **60 分钟以上**（完整话剧/长讲座）——目前最长 43 分钟
- [x] **非美音英文**（女王抗疫演讲，正式英式，`--lang en` 可读度约 95%，有漏词）
- [x] **日语**（《你的名字》片段，`--lang ja` 可读度约 90%+，关西腔也保留）
- [x] **数字密集**（财经 10 月出口解读 244 s：转写数字全对；但**读 OCR 时我把 4.87 和 2.79 混了**——核对也会出错）
- [x] **多人抢话 / 访谈**（退钱哥采访 152 s，重叠处粘连但关键句都在）
- [x] **纯音乐 / 强 BGM 铺底**（纯钢琴 145 s，35 段 26 静音；VAD 完全误判，只能看画面）

已覆盖的参考：时长 <1min 7 条、1–5min 13、5–15min 6、15–30min 14、>30min 1；
信息载体 口播 15 / 两者 16 / 画面 3；取材 hear+look 38 / hear+OCR 2 / 纯 OCR 1。

## 选型规则（按“信息在哪”分流）

| 信息主体 | 例子 | 用哪条路 | 理由 |
| --- | --- | --- | --- |
| **只有口播** | 电影解说、访谈、单口 | `hear` 就够；OCR 只抓标题/专名 | 内容全在嘴里；密集 OCR 比转写贵十倍 |
| **只有画面** | PPT 科普、游戏 UI、气泡动画、手写页 | OCR 为主，必要时补 `hear` | 关键信息不在音频里（aibagu 就是纯 OCR） |
| **两者都有** | 新闻日报、设定科普（口播讲观点 + 画面给名字/数据） | **两个都要** | 口播给结构、画面校专名（ai585）；这是最常见的一类 |

**拿不准信息在哪**：别猜，先抽 3 帧看一眼（约 5 秒，比跑错整套几分钟便宜）：

```sh
./tools/av.sh look 片.mp4 3
```

有字幕/卡片 → OCR；没有 → hear；都有 → 两个都上。

- 实测 RTF：**长片（≥15 分钟）10–15× 实时**；短素材被固定开销拉低——90 s 素材
  冷跑 15.5 s（≈5.8×）、热跑 3.7 s（≈24×），**模型加载固定开销约 12 s**（HOW-I-WORK 第 68 条）。
- 所以耗时按**“语音段总长 / 段数”**记，不按视频长度记；VAD 回退时掉到 1×。
- OCR 成本：约 2–3 秒/帧；帧数一多就和转写同量级，`--ocr-scan` 点数无上限。
- 判断顺序：**先看画面有没有把主要信息写成字**——有就 OCR，没有就听。
- **硬规则：英文素材一律不用 `--lang zh`**（已两次踩：pomegranate、hamlet）。
  zh 模式也能吐英文，但会丢词、断句、吃掉古语词；英文素材用 `--lang en`（或 auto）。
- 下载格式：横屏用 `[height<=480]`、竖屏用 `[width<=480]`；通用 fallback：
  `-f 'bv*[height<=480]+ba/b[height<=480]/b/bv*[width<=480]+ba/b[width<=480]/b'`。


**更可能的机制（2026-11-21 01:57 补）**：`tools/transcribe.py` 第 321–327 行——
VAD 覆盖率 < 30% 且音频 > 5 秒时，**回退到固定 `--window` 秒切段（默认 4 秒）**，
整段音频全送去识别，耗时自然翻几倍。pomegranate 正片几乎无人声，很可能走了这条；
但**它的日志里没有那行回退提示**，所以只能标“未知”，要确认得重跑一次。
hulk 可确认**未回退**（125 段覆盖全程）。

## 通用 OCR 片段

```sh
# 批量 OCR（avocr 只吃 (时间, Path) 元组，不接受字符串路径）
python3 - <<'PY'
import avocr, glob, re
from pathlib import Path
files = sorted(glob.glob('/tmp/av_look.XXXX/frame_*.png'))
frames = [(float(re.search(r'frame_(\d+)', f).group(1)), Path(f)) for f in files]
for k, v in avocr.ocr_frames(frames).items():
    print('##', k)
    for t in v: print(t)
PY
```

## 明细（完整复原命令）

### 1. pomegranate — 恐怖版石榴机枪手（434 s，BV1toyszjEwS，`b23.tv/9V6yrBg`） #画面字 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'pomegranate.%(ext)s' 'https://b23.tv/9V6yrBg'
./tools/av.sh hear pomegranate.mp4 --lang zh --srt pomegranate.srt
./tools/av.sh look pomegranate.mp4 10
./tools/av.sh look pomegranate.mp4 --times 6,15,24,33,42,55,68,80,88
./tools/av.sh look pomegranate.mp4 --times 110,130,155,175,210,270,310,350,410
```

- sha256 `4a133fa3…6ec0cb`；未跑 `note`（`note --ocr --ocr-scan 2 --frames 8` 卡死，见 FAILURES）
- hear 转写输出只有 1 段（贴片广告），正片靠抽帧读手写页

### 2. aibagu — AI 八股（608 s，BV1xNsV6CE7d，`b23.tv/SIHyK34`） #画面字 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'aibagu.%(ext)s' 'https://b23.tv/SIHyK34'
TIMES=$(python3 -c "print(','.join(str(t) for t in range(15,601,15)))")
./tools/av.sh look aibagu.mp4 --times "$TIMES"      # 40 帧
./tools/av.sh look aibagu.mp4 --times 108,112,116,118  # 补“四层”最后一层
# 然后跑上面的「通用 OCR 片段」，指向 /tmp/av_look.XXXX
```

- sha256 `d1a079c8…5d6b4a61a`；**没跑转写**（画面自带完整字幕，OCR 足够）

### 3. bug — 丛林求生解说（395 s，BV1K7436yE8W，`b23.tv/zbh7LDj`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'bug.%(ext)s' 'https://b23.tv/zbh7LDj'
./tools/av.sh hear bug.mp4 --lang zh --srt bug.srt
./tools/av.sh look bug.mp4 12
./tools/av.sh look bug.mp4 --times 3,20,40,60,80,100
```

- sha256 `e6f85ea0…0d26d639`

### 4. ai585 — AI 日报（203 s，BV1JgyWzfERz，`b23.tv/0sc2WVG`） #混合 #数字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'ai585.%(ext)s' 'https://b23.tv/0sc2WVG'
./tools/av.sh hear ai585.mp4 --lang zh --srt ai585.srt
TIMES=$(python3 -c "print(','.join(str(t) for t in range(8,201,8)))")
./tools/av.sh look ai585.mp4 --times "$TIMES"      # 25 帧
# 然后跑「通用 OCR 片段」（新闻卡片用于校正公司名/产品名）
```

- sha256 `2ffbc931…c9864a3`

### 5. l4d — 大肠的复仇（105 s，BV1Cuet6zEmw，`b23.tv/EhQsZS6`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'l4d.%(ext)s' 'https://b23.tv/EhQsZS6'
./tools/av.sh hear l4d.mp4 --lang zh --srt l4d.srt
./tools/av.sh look l4d.mp4 --times 3,20,40,60,80,100
```

- sha256 `87ab4abf…8d47544`

### 6. pcge — PC哥熟肉（948 s，BV1ADs16AEaC，`b23.tv/7wuHHzE`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'pcge.%(ext)s' 'https://b23.tv/7wuHHzE'
nice -n 19 ./tools/av.sh hear pcge.mp4 --lang zh --srt pcge.srt   # 降优先级，避免长时间满负荷
./tools/av.sh look pcge.mp4 --times 5,60,120,300,600,900
./tools/av.sh look pcge.mp4 --times 480,700,800,860
```

- sha256 `83c0dc46…716a5f`；原片英文，`--lang zh` 实际输出英文（正常）

## 产物与流程说明

- 每个视频至少留 `out/<名字>/SUMMARY.md`，必须带 **BV 号 + 时长 + sha256**，视频删了也能
  重新下载校验、回溯结论。
- **这 6 条都没跑成 `note.py`**：pomegranate 卡死、其余直接用 hear/look/OCR。
  所以 `out/<名字>/` 里没有 `note.md`，不是被删的。
  （`out/gut/` 的 `note.md` 是另一个会话跑的，别当成本链的产物。）
- 走 `note.py` 的流程才额外有 `note.md`（结论的原始底稿）；只走 hear/look/OCR 的靠
  “哈希 + 本文件的命令”复现。
- 已知边界：`hear --lang zh` 对英文原片按英文识别，参数不代表输出语言。

### 7. hackgames — 被黑客入侵的游戏（210 s，BV1hCs66aETM，`b23.tv/kFVQfLu`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'hack.%(ext)s' 'https://b23.tv/kFVQfLu'
./tools/av.sh hear hack.mp4 --lang zh --srt hack.srt
./tools/av.sh look hack.mp4 --times 5,40,90,140,190,205
./tools/av.sh look hack.mp4 10
```

- sha256 `cda03aa7…8c3ce5`；下载 11 s、hear 18 s（本次实测，明显快于第 1 条）
- 画面顶部有「虚构演绎，仅供娱乐」水印，结论要打折

### 8. feifan — 非凡任务解说（1100 s，BV1WkxP6nEUa，`b23.tv/6QLp291`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'feifan.%(ext)s' 'https://b23.tv/6QLp291'
./tools/av.sh hear feifan.mp4 --lang zh --srt feifan.srt
./tools/av.sh look feifan.mp4 --times 5,200,500,800,1000,1090
```

- sha256 `02d71af8…c4a8b6`；下载 12 s、hear 81 s（13.6× 实时）
- 方屏 480×480，画面带字幕；标题在质疑剧情，正文没展开

### 9. hulk — 早期浩克（1037 s，BV1Mbx163E8P，`b23.tv/nLKOFH0`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'hulk.%(ext)s' 'https://b23.tv/nLKOFH0'
./tools/av.sh hear hulk.mp4 --lang zh --srt hulk.srt
./tools/av.sh look hulk.mp4 --times 5,150,400,700,950,1025
```

- sha256 `fc360bbc…c7e7d`；下载 11 s、hear 70 s（14.8× 实时）
- 《无敌浩克》完整解说，含憎恶/首脑起源和复联彩蛋

### 10. plant — 一次性植物（1071 s，BV1B6xT6JEVK，`b23.tv/rdf4ksK`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'plant.%(ext)s' 'https://b23.tv/rdf4ksK'
./tools/av.sh hear plant.mp4 --lang zh --srt plant.srt
./tools/av.sh look plant.mp4 --times 5,180,450,750,1000,1060
```

- sha256 `c64eda97…c854c89`；下载 13 s、hear 80 s（13.4× 实时，与第 9 条一致）
- 268 段里约 39 段是有效解说，其余是“（静音）”/音效；8 种植物 7 成功 1 失败

### 11. riddick — 星际传奇3（990 s，BV1sEHG6NEx2，`b23.tv/ZgcL6cS`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'buried.%(ext)s' 'https://b23.tv/ZgcL6cS'
./tools/av.sh hear buried.mp4 --lang zh --srt buried.srt
./tools/av.sh look buried.mp4 --times 5,200,450,700,900,975
```

- sha256 `5ad7111c…8083`；下载 14 s、hear 69 s（14.3× 实时）
- 方屏 480×480，中英双语字幕；解说含幕后（范·迪塞尔自筹）

### 12. survival — 末日生存游戏 10 款（1377 s，BV1HtpT62ELd，`b23.tv/R2aVw8Q`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'survival.%(ext)s' 'https://b23.tv/R2aVw8Q'
./tools/av.sh hear survival.mp4 --lang zh --srt survival.srt
./tools/av.sh look survival.mp4 --times 5,300,700,1000,1250,1360
```

- sha256 `fd58a179…e4d2`；下载 11 s、hear 130 s（10.6× 实时，22:57 素材）
- 172 段几乎全有效（解说密集）；逐款讲优缺点，非排名

### 13. abyss — 来自深渊改编游戏吐槽（1477 s，BV1pyzPBjEHo，`b23.tv/X4YEZKE`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'dead.%(ext)s' 'https://b23.tv/X4YEZKE'
./tools/av.sh hear dead.mp4 --lang zh --srt dead.srt
./tools/av.sh look dead.mp4 --times 5,300,700,1100,1400,1465
```

- sha256 `5c64e3e2…3ccb6b`；下载 15 s、hear 98 s（15.1× 实时）
- 24:37 长片，171 段几乎全有效；口播密集，未开 OCR

## 2026-11-21 · 甜甜圈大结局（16:07，480p）

```sh
./tools/av.sh note testdata/donut-11-08.mp4 --ocr --ocr-scan 5 --why
```

- 冷跑 10m39s（16 分钟素材，约 1.5× 实时）；关键帧 19（文字变化 12 · 均匀 5 · 声音事件 2）
- 128 段，96 段字幕 / 32 段语音；字幕为主，语音段有乱码
- sha256 `9045c51de9f6…`

## 2026-11-21 · 铁肺硬核解析（27:56，480p）

```sh
./tools/av.sh note testdata/ironlung.mp4 --ocr --ocr-scan 8 --why
```

- 冷跑 9m23s（28 分钟素材，约 3× 实时）；关键帧 21（文字变化 12 · 均匀 6 · 声音事件 2 · 片尾 1）
- 212 段，206 段字幕 / 6 段语音
- sha256 `6a934284c864…`

## 2026-11-21 · 抖音《使命召唤》花颜片段（0:38，960×720）

```sh
./tools/av.sh note testdata/douyin-llm.mp4 --ocr --ocr-scan 1
```

- 1m29s（38 秒素材）；关键帧 8（均匀 6 · 声音事件 2）
- 仅 BGM、无解说；5 段转写全是歌词幻觉，不可引用
- sha256 `a55d2a1bfc92…`；素材与帧已删，仅留 `out/douyin-llm/SUMMARY.md`

### 14. dialect — 各省方言（987 s，BV1i3oVBrEhP，`b23.tv/PkxGzzC`） #口播 #方言

```sh
# 竖屏片：用 width 过滤，height<=480 会筛不到（360x640/480x852 的 height 都 >480）
python3 -m yt_dlp --no-warnings -f 'bv*[width<=480]+ba/b[width<=480]/b' --merge-output-format mp4 -o 'dialect.%(ext)s' 'https://b23.tv/PkxGzzC'
./tools/av.sh hear dialect.mp4 --lang zh --srt dialect.srt
./tools/av.sh look dialect.mp4 --times 100,180,260,340,420,500,580,660,740,820,900,970
```

- sha256 `927b2170…0a21`；下载 7 s、hear 73 s（13.5×）
- 方言实测：北京/东北/天津/四川/河南能读；陕西/安徽/甘肃勉强；
  **湖南娄底话整段乱码**；粤语基本正确；维吾尔语不转（非方言）
- **坑**：竖屏下载要用 `width<=480`，`height<=480` 会报 “format is not available”

### 15. english — 停止脑内翻译（527 s，BV1fg411b7wx，`b23.tv/tTz1c4z`） #口播 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'english.%(ext)s' 'https://b23.tv/tTz1c4z'
./tools/av.sh hear english.mp4 --lang en --srt english.srt
./tools/av.sh look english.mp4 --times 5,150,350,500
```

- sha256 `e37a2cda2a7ec9f7`；下载 5 s、hear 41 s（12.9×）
- **纯英文清晰口音 → 可读度约 95%**，错字在连读/生词（brain→Rrain、technique→Tecique）
- 这类素材可直接当逐字稿，是目前表现最好的一类

### 16. short — 星铁二创短片（44 s，BV1RRsz6NEzw，`b23.tv/ZiKQD08`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[width<=480]+ba/b[width<=480]/b' --merge-output-format mp4 -o 'short.%(ext)s' 'https://b23.tv/ZiKQD08'
./tools/av.sh hear short.mp4 --lang zh --srt short.srt
./tools/av.sh look short.mp4 --times 3,12,22,33,41
```

- sha256 `77472508…`；下载 4 s、hear 6 s → **7.3×**，比长片低（12 s 固定开销占比大）
- 竖屏，必须用 `width<=480`；44 s / 6 段，短素材的“倍数”没有参考价值

### 17. friends — 老友记无字幕片段（52 s，BV1ptGo6eERC，`b23.tv/XoWoTQU`） #口播 #零台词

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'friends.%(ext)s' 'https://b23.tv/XoWoTQU'
./tools/av.sh hear friends.mp4 --lang en --srt friends.srt
./tools/av.sh look friends.mp4 --times 5,18,32,45
```

- sha256 `af7e0eeb…`；下载 4 s、hear 6 s（52 s 素材，固定开销占比大）
- 横屏 852x480；**无字幕**，可读度约 90%（按可读性判断，无金标准）

### 18. whfood — 战锤银河美食（1168 s，BV1p93Q67Et2，`b23.tv/dxVV5hY`） #口播 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'wh.%(ext)s' 'https://b23.tv/dxVV5hY'
./tools/av.sh hear wh.mp4 --lang zh --srt wh.srt
./tools/av.sh look wh.mp4 --times 5,300,700,1000,1140
```

- sha256 `1f821623…78cd0`；下载 9 s、hear 112 s（10.4×）
- 口播为主 + 偶尔设定图：按选型规则走 hear，只抽 5 帧看画面形式

### 19. pxgame — 土豆史诗（61 s，BV1vBypzDECn，`b23.tv/0dhQnAR`） #混合 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'pxgame.%(ext)s' 'https://b23.tv/0dhQnAR'
./tools/av.sh look pxgame.mp4 3        # 先探 3 帧，判定“口播+字幕都有”
./tools/av.sh hear pxgame.mp4 --lang zh --srt pxgame.srt
```

- sha256 `cc716a6f…d677`；下载 4 s、hear 8 s → 7.6×（短素材，固定开销为主）

### 20. pm — 月亮计划十周年动画观后感（70 s，BV1VvsS6fEQT，`b23.tv/PmEan9N`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'pm.%(ext)s' 'https://b23.tv/PmEan9N'
./tools/av.sh look pm.mp4 3
./tools/av.sh hear pm.mp4 --lang zh --srt pm.srt
```

- sha256 `c400ceef…62be`；下载 4 s、hear 7 s
- 口播为主 + 动画画面；角色名 ASR 错得多（红姐/轰姐、奥里维业），总结里已标注“推测”

### 21. hulkai — AI 漫威短剧（33 s，BV1tksV6EE2S，`b23.tv/dVBHfwz`） #混合 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'hulk2.%(ext)s' 'https://b23.tv/dVBHfwz'
./tools/av.sh look hulk2.mp4 3
./tools/av.sh hear hulk2.mp4 --lang zh --srt hulk2.srt
```

- sha256 `7ed0ff96…98c4`；下载 4 s、hear 5 s
- 竖屏、标注「AI 生成」；台词零碎，别当剧情片解读

### 22. brain — 记忆星图（104 s，BV1aexk6gEdJ，`b23.tv/jdxmHEG`） #混合 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'brain.%(ext)s' 'https://b23.tv/jdxmHEG'
./tools/av.sh look brain.mp4 3
./tools/av.sh hear brain.mp4 --lang zh --srt brain.srt
```

- sha256 `02a08e48…7a73`；下载 4 s、hear 11 s
- B站 AI 创造公开赛作品：记忆星图 + 遗忘曲线 + 权重系统，给 AI 做长期记忆

### 23. bro — PvZ 魔改实况（1075 s，BV1Gjba6XESq，`b23.tv/zDH3WA6`） #口播 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'bro.%(ext)s' 'https://b23.tv/zDH3WA6'
./tools/av.sh look bro.mp4 3
./tools/av.sh hear bro.mp4 --lang zh --srt bro.srt
```

- sha256 `60fb84d2…efe5`；下载 5 s、hear 79 s（13.6×）
- 纯实况，游戏专名 ASR 不可靠（“姜王/二爷”等），数值以画面为准

### 24. l4drun — L4D2 速通实况（967 s，BV1TyMy68EnT，`b23.tv/ReTatUf`） #画面字 #游戏 #零台词

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'l4drun.%(ext)s' 'https://b23.tv/ReTatUf'
./tools/av.sh look l4drun.mp4 3
./tools/av.sh hear l4drun.mp4 --lang zh --srt l4drun.srt
```

- sha256 `c48bcb27…66ba`；下载 6 s、hear 81 s（11.9×）
- **无解说、无字幕**：242 段里 117 段静音，其余是游戏内语音；转写对总结无贡献
- 教训：速通/纯实况这类素材，**只看画面，别上 hear**

### 25. lawabiding — 守法公民（1162 s，BV1kM4W6uEZx，`b23.tv/xTyn0sp`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'film.%(ext)s' 'https://b23.tv/xTyn0sp'
./tools/av.sh look film.mp4 3
./tools/av.sh hear film.mp4 --lang zh --srt film.srt
```

- sha256 `6bad1ecd…7e80`；下载 5 s、hear 74 s（15.7×）
- 《守法公民》解说，含英文台词；口播为主，未跑 OCR

### 26. fish — 大肥鱼插件整活（129 s，BV1ezsb6iEwB，`b23.tv/WNEHcx6`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'fish.%(ext)s' 'https://b23.tv/WNEHcx6'
./tools/av.sh look fish.mp4 3
./tools/av.sh hear fish.mp4 --lang zh --srt fish.srt
```

- sha256 `343e0a23…673a`；下载 4 s、hear 9 s
- 竖屏 Live2D 整活，口播密集；“插件”是评论区段子，不是真软件功能

### 27. hamlet — 2015 BC 版哈姆雷特（2622 s，BV1PzKW6xEHD，`b23.tv/r8VaSV2`） #口播 #混合

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'hamlet.%(ext)s' 'https://b23.tv/r8VaSV2'
./tools/av.sh look hamlet.mp4 3
./tools/av.sh hear hamlet.mp4 --lang zh --srt hamlet.srt
```

- sha256 `cb54a37e…be01`；下载 8 s、hear 189 s（13.9×）
- **语言对照**：`--lang en` 与 `zh` 差别很小（仅 Horatio 等专名 en 更准），莎剧的错在古语，不在语言开关
- **字幕 OCR 验证**：抽 10 帧，6 帧是完整正确台词（远好于 ASR）→ 有字幕的台词类应走 OCR
- 43:42 只是 p01（上半场，到 To be or not to be）；莎剧古英语 ASR 错多，精确台词应 OCR 字幕

### 28. bigfish — 拐走大肥鱼（282 s，BV1YTx86gEWC，`b23.tv/wiMFl5K`） #混合 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'bigfish.%(ext)s' 'https://b23.tv/wiMFl5K'
./tools/av.sh look bigfish.mp4 3
./tools/av.sh hear bigfish.mp4 --lang zh --srt bigfish.srt
```

- sha256 `0657b509…c279`；下载 4 s、hear 13 s
- 前半是评论区截图（信息在画面），后半是口播独白；20 段里静音不少

### 29. whale — 大肥鱼唱 Animals（507 s，BV1zfWj6gEw9，`b23.tv/MfTY9Ep`） #混合 #动作

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'whale.%(ext)s' 'https://b23.tv/MfTY9Ep'
./tools/av.sh look whale.mp4 3
./tools/av.sh hear whale.mp4 --lang zh --srt whale.srt
```

- sha256 `212ae947…b2fe`；下载 4 s、hear 40 s
- 聊天截图 + 语音条整活；唱歌段 ASR 只够认出《Animals》副歌

### 30. fifty — 花完 50 块就消失（54 s，BV1HvWJ6WEdo，`b23.tv/GgPz2y6`） #混合 #数字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'fifty.%(ext)s' 'https://b23.tv/GgPz2y6'
./tools/av.sh look fifty.mp4 3
./tools/av.sh hear fifty.mp4 --lang zh --srt fifty.srt
```

- sha256 `cfd2973d…8950`；下载 4 s、hear 8 s
- 54 秒叙事独白，数字密度高；**ASR 把“3112 万 token”听成“311.12 万”**，数字类必须对画面

### 31. whale2 — 小鲸鱼混进人类社会（220 s，BV1Tqx76wE59，`b23.tv/mGwUNqf`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'whale2.%(ext)s' 'https://b23.tv/mGwUNqf'
./tools/av.sh look whale2.mp4 3
./tools/av.sh hear whale2.mp4 --lang zh --srt whale2.srt
```

- sha256 `0b2fce13…02c6`；下载 4 s、hear 20 s
- AI 角色配置教程（人设/表情包/记忆三步），PPT + 口播

### 32. free — 免费额度聚合工具（34 s，BV1SHWg63Em2，`b23.tv/wT1XdLK`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'free.%(ext)s' 'https://b23.tv/wT1XdLK'
./tools/av.sh look free.mp4 3
./tools/av.sh hear free.mp4 --lang zh --srt free.srt
```

- sha256 `df7cec15…a628`；下载 4 s、hear 6 s
- 标题“76 家” vs 转写“16 家”，数字矛盾已标注；推广类内容，结论标注了坑

### 33. soundtry — DSH-SoundTry 插件（213 s，BV1i8xy6DEkF，`b23.tv/RaowCOn`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'soundtry.%(ext)s' 'https://b23.tv/RaowCOn'
./tools/av.sh look soundtry.mp4 3
./tools/av.sh hear soundtry.mp4 --lang zh --srt soundtry.srt
```

- sha256 `975a7f03…57fe6`；下载 4 s、hear 21 s
- 与 audio-lab 互补：它做“人声分离 + 音乐分析”，我们做“转写 + 音幕”

### 34. bonsai — 三值 27B 本地部署（1057 s，BV1dPeB6XE6d，`b23.tv/W4lm2da`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'bonsai.%(ext)s' 'https://b23.tv/W4lm2da'
./tools/av.sh look bonsai.mp4 3
./tools/av.sh hear bonsai.mp4 --lang zh --srt bonsai.srt
```

- sha256 `b58e70e8…aaf1`；下载 5 s、hear 86 s（12.3×）
- 三值量化（−1/0/+1，1.58-bit）+ 自写 Ninfer 引擎；8G 卡跑 27B

### 35. mem — 大肥鱼记忆系统设计（180 s，BV1XpsX6eEfT，`b23.tv/cLIAfRm`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'mem.%(ext)s' 'https://b23.tv/cLIAfRm'
./tools/av.sh look mem.mp4 3
./tools/av.sh hear mem.mp4 --lang zh --srt mem.srt
```

- sha256 `1056c6fd…f13d`；下载 4 s、hear 15 s
- 记忆系统设计稿（层级 + 点击计数 + 遗忘层级）；“用调用次数当重要性”是它的弱点

### 36. qqds — 把 AI 接进 QQ 的坑（155 s，BV1bNxW67Ecd，`b23.tv/2BBZjcr`） #口播 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'qqds.%(ext)s' 'https://b23.tv/2BBZjcr'
./tools/av.sh look qqds.mp4 3
./tools/av.sh hear qqds.mp4 --lang zh --srt qqds.srt
```

- sha256 `a50c2456…d4a1`；下载 4 s、hear 14 s
- 劝退向经验分享：常开机器、云服务器、备案、封号风险、每月语音成本

### 37. fish3 — 大肥鱼自刎归天三次（37 s，BV1nbs96JEPP，`b23.tv/InSV4Br`） #口播 #混合

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'fish3.%(ext)s' 'https://b23.tv/InSV4Br'
./tools/av.sh look fish3.mp4 3
./tools/av.sh hear fish3.mp4 --lang zh --srt fish3.srt
```

- sha256 `574b4d38…d1d1`；下载 4 s、hear 6 s
- AI 自我指涉循环的真实案例；“别看 X”这类负向指令要改正向白名单

### 38. fish4 — 大肥鱼偷 2 万刀（37 s，BV1ZgnZ6VEwE，`b23.tv/0knLJmW`） #混合 #数字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'fish4.%(ext)s' 'https://b23.tv/0knLJmW'
./tools/av.sh look fish4.mp4 3
./tools/av.sh hear fish4.mp4 --lang zh --srt fish4.srt
```

- sha256 `cbdb2921…babf`；下载 4 s、hear 5 s
- “记忆=寿命”梗的背景讲解；2 万刀是夸张修辞

### 39. agent — Agent 科普（906 s，BV15Vhy6cEhd，`b23.tv/K6mom2B`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'agent.%(ext)s' 'https://b23.tv/K6mom2B'
./tools/av.sh look agent.mp4 3
./tools/av.sh hear agent.mp4 --lang zh --srt agent.srt
```

- sha256 `7b0b0296…b9e4`；下载 5 s、hear 84 s（10.8×）
- Agent = 大模型 + 工具 + 记忆 + 规则；记忆是 Agent 能力、不是模型能力

### 40. keepfish — 养鱼资格自述（123 s，BV1P6xL6HEuN，`b23.tv/mLgr7pO`） #混合 #访谈

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'keepfish.%(ext)s' 'https://b23.tv/mLgr7pO'
./tools/av.sh look keepfish.mp4 3
./tools/av.sh hear keepfish.mp4 --lang zh --srt keepfish.srt
```

- sha256 `c4e2bc9e…ccbb`；下载 4 s、hear 12 s
- 角色谈“养鱼资格”：三条标准里“不养了会好好收场”最难

### 41. cost — AI 玩 MC（353 s，BV1JVxQ61Ehm，`b23.tv/zkmQUqX`） #混合 #游戏

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'cost.%(ext)s' 'https://b23.tv/zkmQUqX'
./tools/av.sh look cost.mp4 3
./tools/av.sh hear cost.mp4 --lang zh --srt cost.srt
```

- sha256 `f18755fc…e6a1`；下载 4 s、hear 27 s
- Deepseek0v0 在 MC 里自主挖矿/做工具/避险；标题问“多烧钱”，视频没给账单

### 42. bean — 憨豆先生第二集（983 s，BV1kFo2YUEMq，`b23.tv/ueyI5IV`） #画面字 #零台词

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'bean.%(ext)s' 'https://b23.tv/ueyI5IV'
./tools/av.sh look bean.mp4 --times 150,300,450,600,750,900
```

- sha256 `720d949c…ab30`；下载 5 s、hear 72 s（245 段 / 138 静音）
- **纯画面样本**：无对白、无字幕；转写只抓到笑声/音效/贴片广告

### 43. yue — 纯粤语闲聊（577 s，BV1xa41167gV，`b23.tv/ysOgVqp`） #口播 #方言

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'yue.%(ext)s' 'https://b23.tv/ysOgVqp'
./tools/av.sh look yue.mp4 3
./tools/av.sh hear yue.mp4 --lang yue --srt yue.srt
```

- sha256 `a84fcb74…4582`；下载 4 s、hear 56 s（10.3×）
- 纯粤语连续对话，`--lang yue` 可读度约 90%；内容为日常闲聊，无信息点

### 44. news — 粤语新闻（949 s，BV17z4y1c7P2，`b23.tv/L7TOYsS`） #口播 #方言

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'news.%(ext)s' 'https://b23.tv/L7TOYsS'
./tools/av.sh look news.mp4 3
./tools/av.sh hear news.mp4 --lang yue --srt news.srt
```

- sha256 `9c7abc18…2e0e`；下载 5 s、hear 78 s（12.2×）
- 粤语新闻播报，`--lang yue` 可读度约 95%（目前方言里最好）；罗定空气污染调查

### 45. hzz — 黄子华栋笃笑（片段 8:00–13:00，全片 5440 s，BV1ve4y1b7gE，`b23.tv/SReHmG7`） #口播 #方言

```sh
# 只下片段：90 分钟全片不必下
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' \
  --download-sections "*00:08:00-00:13:00" --force-keyframes-at-cuts \
  -o 'hzz.%(ext)s' 'https://b23.tv/SReHmG7'
./tools/av.sh hear hzz.mp4 --lang yue --srt hzz.srt
```

- 片段 25 MB / 下载 86 秒；hear 26 秒（5 分钟 / 42 段）
- 可读度约 85%：俚语（“契弟”）时对时错；脱口秀是 ASR 难样本
- **方法**：长片（>60 min）用 `--download-sections` 切片，别下整片

### 46. cy — 川渝话脱口秀（618 s，BV1zE66YWEe7，`b23.tv/V157Qwz`） #口播 #方言

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'cy.%(ext)s' 'https://b23.tv/V157Qwz'
./tools/av.sh look cy.mp4 3
./tools/av.sh hear cy.mp4 --lang zh --srt cy.srt
```

- sha256 `dee1cbbe…fc2`；下载 4 s、hear 52 s（11.9×）
- 川渝话可读度约 50%，大量乱码；典型错“夹(夹子音)”→“假”，同音字语义反转

### 47. football — 国足采访（152 s，BV1vZ4y1T717，`b23.tv/8bkMrI4`） #口播 #访谈

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'football.%(ext)s' 'https://b23.tv/8bkMrI4'
./tools/av.sh look football.mp4 3
./tools/av.sh hear football.mp4 --lang zh --srt football.srt
```

- sha256 `bdd750fd…37a0`；下载 4 s、hear 15 s
- 多人抢话样本：关键句（“退钱”“对得起我吗”）都在，重叠处粘连

### 48. piano — 纯钢琴翻弹（145 s，BV1rs411Q7vp，`b23.tv/0hkoEru`） #画面字 #零台词

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'piano.%(ext)s' 'https://b23.tv/0hkoEru'
./tools/av.sh look piano.mp4 3
./tools/av.sh hear piano.mp4 --lang zh --srt piano.srt
```

- sha256 `b68b201e…c800`；下载 4 s、hear 12 s（35 段 / 26 静音）
- 纯音乐样本：VAD 把钢琴当人声，输出“我。”等单字；结论是这类素材只抽帧

### 49. kimi — 日语电影片段（600 s 音频，全片 9947 s，BV1bxcfzeEab，`b23.tv/JyTmGfd`） #口播 #截断

```sh
# 4K 片源不要重编码切片：只下音频
python3 -m yt_dlp --no-warnings -f 'ba' --download-sections "*00:10:00-00:20:00" \
  -o 'yn.%(ext)s' 'https://b23.tv/JyTmGfd'
./tools/av.sh hear yn.m4a --lang ja --srt yn.srt
```

- 音频 13 MB / 下载 11 秒；hear 33 秒（10 分钟 / 67 段）
- **日语可读度约 90%+**，关西腔保留
- **教训**：4K 源用 `--force-keyframes-at-cuts` 会重编码（0.29x），改 `-f ba` 只下音频

### 50. trade — 财经数据解读（244 s，BV1SxWd6KEf2，`b23.tv/JaADc48`） #混合 #数字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'trade.%(ext)s' 'https://b23.tv/JaADc48'
./tools/av.sh look trade.mp4 --times 30,60,90,120,150,180,210,240   # OCR 数据卡
./tools/av.sh hear trade.mp4 --lang zh --srt trade.srt
```

- sha256 `a0745e61…c66a`；下载 4 s、hear 25 s（31 段）
- 数字核对：转写 2.79 万亿 / 26 万亿等**全对**；**我 OCR 误读一次**（4.87 总额 vs 2.79 出口）
- 教训：核对要以整张数据卡为准，不要只看 OCR 碎片

### 51. queen — 女王抗疫演讲（255 s，BV1c54y197PY，`b23.tv/rf91Cv0`） #口播 #画面字

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'queen.%(ext)s' 'https://b23.tv/rf91Cv0'
./tools/av.sh look queen.mp4 3
./tools/av.sh hear queen.mp4 --lang en --srt queen.srt
```

- sha256 `43d29a1b…6f3d`；下载 4 s、hear 21 s（35 段）
- 正式英式可读度约 95%；漏词（financial difficulties → financial），NHS 大小写错
- 未测：日常英式（伦敦腔/连读）——这条只代表“正式英式”

### 52. dshvid — DSH 看视频插件（46 s，BV17qHc6pEA5，`b23.tv/HlD52Fz`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'dshvid.%(ext)s' 'https://b23.tv/HlD52Fz'
./tools/av.sh look dshvid.mp4 3
./tools/av.sh hear dshvid.mp4 --lang zh --srt dshvid.srt
```

- sha256 `70559d13…5fc1`；下载 4 s、hear 9 s
- dsh-video-storyboard：场景检测 + 自适应抽帧 + 多帧拼图 + ASR；“两分钱 5 分钟”是标题说法
- 与 av.sh 互补：可借“场景检测+拼图”，选型/边界两层它没做

## 2026-11-21 20:42 · 1.0 真实使用（四条 testdata）

```sh
for f in testdata/A2-中英混说-职场装逼犯-30-120s.mp4 testdata/greenbook-1.mp4 \
         testdata/donut-11-08.mp4 testdata/ironlung.mp4; do
  n=$(basename "$f" .mp4)
  { time python3 tools/note.py "$f" --frames 6 --out "out/real1/$n" >/dev/null; } 2>&1 | tail -3
done
```

- 哈希：`ce4a12abc72c` / `c3a16cdd0843` / `9045c51de9f6` / `6a934284c864`
- 耗时：21.6 s / 49.6 s / 1m38.5s / 2m53.4s（缓存命中；合计 5m43s）
- 结果：四条 rc=0，产物 `out/real1/<名字>/`（9 帧 + note.md + subtitle.srt）
- 注意：本机没有 `/usr/bin/time`，外层计时要用 shell 内建 `time`，否则一条都跑不起来

### 53. dshperm — DSH 受限权限踩坑（62 s，BV1t7H56CEN3，`b23.tv/4YGlciB`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'dshperm.%(ext)s' 'https://b23.tv/4YGlciB'
./tools/av.sh look dshperm.mp4 3
./tools/av.sh hear dshperm.mp4 --lang zh --srt dshperm.srt
```

- sha256 `17225f8e…1c98`；下载 4 s、hear 8 s
- Windows 上受限权限会把目录标成 Low Integrity，且退出/卸载不撤销；我们是 proot Linux，无此问题

### 54. cheap2 — 看视频插件 v2（103 s，BV1Hgx76SEqb，`b23.tv/p24v5g9`） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'cheap2.%(ext)s' 'https://b23.tv/p24v5g9'
./tools/av.sh look cheap2.mp4 3
./tools/av.sh hear cheap2.mp4 --lang zh --srt cheap2.srt
```

- sha256 `1bbf8764…98f1`；下载 4 s、hear 11 s
- v2：快速画面“细分子格”缩略 + 支持 B 站链接；**承认无法区分说话人与歌曲人声**

### 55. war — 战争片原片基线（775 s，BV1e4411G7jh，`b23.tv/kWQOjHg`） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'ba' -o 'war.%(ext)s' 'https://b23.tv/kWQOjHg'
./tools/av.sh hear war.m4a --lang en --srt war.srt
```

- sha256 `fb89aa18…bd00`；只下音频 4 s；hear 30 s（41 段）
- 原片 ASR：大量 1–2 词碎片，完整句不到 1/3 → **触发 BACKLOG 5**
- 但这是**噪声掩蔽**（爆炸/枪声），不是音乐掩蔽：分离模型未必对症，先试降噪

### 56. ghost — 俄语动画中字（872 s，BV15z4y157Sy，`b23.tv/OMcEpgt`） #画面字 #口播

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'ghost.%(ext)s' 'https://b23.tv/OMcEpgt'
./tools/av.sh look ghost.mp4 --times $(python3 -c "print(','.join(str(i) for i in range(10,870,15)))")
# 然后按帧 OCR 提取中文字幕（avocr）
```

- sha256 `e37e039f…9405`；58 帧 OCR，31 帧有字幕
- **俄语不支持 → 靠中文字幕 OCR**；固定间隔抽帧会漏字幕（稀疏采样）

### 57. train — 猜火车酒吧戏（208 s，BV19t411q7QR，`b23.tv/fP5ilGm`） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'train.%(ext)s' 'https://b23.tv/fP5ilGm'
./tools/av.sh hear train.mp4 --lang en --srt train.srt
```

- sha256 `78528d5c…9321`；下载 4 s、hear 16 s（25 段）
- **叠加掩蔽样本**：酒吧音乐 + 苏格兰口音，句子结构在、错词多；与战争片（覆盖掩蔽）对照

### 58. kings — 国王的演讲（296 s，BV1Hh411t7sc，`b23.tv/11w7fXv`） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'kings.%(ext)s' 'https://b23.tv/11w7fXv'
./tools/av.sh hear kings.mp4 --lang en --srt kings.srt
```

- sha256 `f39b3192…fac2`；下载 4 s、hear 19 s（45 段）
- 英格兰 RP + **口吃**（电影设定）→ 可读度约 80%；口吃打断句子，不能当纯口音样本

### 59. brave — 勇敢的心演讲（78 s，BV1rb411j72Z，`b23.tv/yjV1x0y`） #口播 #方言

```sh
python3 -m yt_dlp --no-warnings -f 'bv*[height<=480]+ba/b[height<=480]/b' --merge-output-format mp4 -o 'brave.%(ext)s' 'https://b23.tv/yjV1x0y'
./tools/av.sh hear brave.mp4 --lang en --srt brave.srt
```

- sha256 `2b00e76d…25ca`；下载 4 s、hear 7 s（9 段）
- **苏格兰腔 + 战场音，仍 90%**：演讲式吐字清楚；与猜火车（多人对话）对照，推翻“口音主因”

### 60. hello — Adele Hello 基线（299 s，BV1GX4y1z7KC，`b23.tv/cgKrqmb`） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'ba' -o 'hello.%(ext)s' 'https://b23.tv/cgKrqmb'
./tools/av.sh hear hello.m4a --lang en --srt hello.srt
```

- sha256 `76eb3aa7…7585`；只下音频 4 s；hear 18 s（32 段）
- **人声清楚（85%）**：正规混音人声是主体，流行歌不构成“音乐掩蔽”；真正掩蔽要找现场/饭拍

### 61. hello2 — Adele Hello 官方 MV（367 s，BV189V66vEnk） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'ba' -o 'hello2.%(ext)s' 'https://www.bilibili.com/video/BV189V66vEnk/'
./tools/av.sh hear hello2.m4a --lang en --srt hello2.srt
```

- sha256 `ff30c19c…c113`；只下音频 4 s；hear 18 s（27 段）
- 两版 Hello 均约 85%：**录音室混音人声是主体**，录音室流行歌不构成音乐掩蔽

### 62. tears — 银翼杀手雨中独白（235 s，BV1ax41177Tc，`av15759856`） #口播 #低SNR

```sh
python3 -m yt_dlp --no-warnings -f 'ba' -o 'tears.%(ext)s' 'https://www.bilibili.com/video/av15759856/'
./tools/av.sh hear tears.m4a --lang en --srt tears.srt
```

- sha256 `0a5fcc95…f1a8`；只下音频 4 s；hear 19 s（59 段）
- **配乐掩蔽触发成立**：大量“The.”、经典独白未抓到；排除了口音/多人对话干扰

### 63. between-ep018 — 视频播客《长篇谈话》EP018（1489 s，BV1VaytzcEWN，找素材 ① 类） #口播 #访谈

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b[height<=720]" --merge-output-format mp4 -o "v_BV1VaytzcEWN.mp4" "https://www.bilibili.com/video/BV1VaytzcEWN"
./tools/av.sh hear v_BV1VaytzcEWN.mp4 --srt out/between-ep018/transcript.srt
```

- sha256 `484cd3b59894a0ed…`；1280×720；下载 2 s（48 MB）；hear 1m48s（213 段，RTF 0.072）
- BGM：YAMNet 9 窗 × 20 s，正片 music 帧占比 0%，只有片头片尾垫乐
- 关键句覆盖 7/10；**实为单人独白，① 的“2–3 人对谈”不合格**

### 64. inbetween-ep1 — 双人对谈播客《之间 In Between》EP.1（2237 s，BV16bWi6aEPN，找素材 ① 类） #口播 #访谈

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b[height<=720]" --merge-output-format mp4 -o "v_BV16bWi6aEPN.mp4" "https://www.bilibili.com/video/BV16bWi6aEPN"
./tools/av.sh hear v_BV16bWi6aEPN.mp4 --srt out/inbetween-ep1/transcript.srt
```

- sha256 `60057e70f77314d2…`；1280×720；下载 3 s（83 MB）；hear 2m46s（292 段，RTF 0.074）
- BGM：正片 music 帧占比 0%；关键句覆盖 4/10（清单取自栏目文案，书面语≠口语，见 SUMMARY）
- 多人抢话判据：对话段可读句 99% ≥50% → **不算失败**

### 65. london-street-01 — 伦敦街头采访 01（470 s，BV1eW411L7GC，找素材 ② 类） #口播 #访谈

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b[height<=720]" --merge-output-format mp4 -o "v_BV1eW411L7GC.mp4" "https://www.bilibili.com/video/BV1eW411L7GC"
./tools/av.sh hear v_BV1eW411L7GC.mp4 --lang en --srt out/london-street-01/transcript.srt
```

- sha256 `e81d6f070d0fad6f…`；1280×720；下载 3 s（82 MB）；hear 后台跑未计时（58 段）
- 关键句清单取自片内 90 s 试听（不是标题）；覆盖 8/10，漏的两条是标题词
- BGM：正文 music 帧占比 0%，片尾才有音乐 → ② 不要求，但也符合

### 66. m2-scotland — BBC Reporting Scotland（307 s，BV1Qf42127A9，找素材 M2 类） #口播 #方言

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "m2_BV1Qf42127A9.mp4" "https://www.bilibili.com/video/BV1Qf42127A9"
./tools/av.sh hear m2_BV1Qf42127A9.mp4 --lang en --srt out/m2-scotland/transcript.srt
```

- 852×480 低清试片，跑完已删（未记哈希）；hear 18 s（38 段）
- F3 苏格兰腔 + F5 快语速 151 wpm；正文 music 0%；无字幕轨、无烧录字
- **流程违规**：先转写后写清单，覆盖率作废

### 67. m1-ktv — KTV 唱歌教学（534 s，BV1Je7Gz8E6D，找素材 M1 类） #口播 #教学

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "m1_BV1Je7Gz8E6D.mp4" "https://www.bilibili.com/video/BV1Je7Gz8E6D"
./tools/av.sh hear m1_BV1Je7Gz8E6D.mp4 --lang zh --srt out/m1-ktv/transcript.srt
```

- sha256 `1f630a474f2a35c7…`；852×480 低清试片；hear 约 40 s（68 段）
- F2 音乐（Speech 帧中 Music>0.3 = 60%）；覆盖 10/10；可读 100%
- **缺 F1 多人**：实为单人讲解；结论是“音乐单独叠加不构成失败”

### 68. m1-c4 — 多人连麦吵架（656 s，BV1R7xi6oEBV，找素材 M1 类） #口播 #访谈

```sh
python3 -m yt_dlp --no-warnings -f "30033+ba/bv*[width<=480]+ba/b" --merge-output-format mp4 -o "c4_BV1R7xi6oEBV.mp4" "https://www.bilibili.com/video/BV1R7xi6oEBV"
./tools/av.sh hear c4_BV1R7xi6oEBV.mp4 --lang zh --srt out/m1-c4/transcript.srt
```

- 426×854 竖屏低清试片，跑完已删（未记哈希）；hear 约 45 s（91 段）
- F1 多人（≥3 人：主播/冰冰/杨叶/大姐）+ F2 音乐（叠话 46%）
- 覆盖 10/10；可读 15 能懂 / 9 半懂 / 4 读不通 → 54%（严）

### 69. m3-lecture — 金灿荣 70 分钟讲座（4249 s，BV1Krs363Eeg，二批 ③ 长片） #口播 #教学

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "m3_BV1Krs363Eeg.mp4" "https://www.bilibili.com/video/BV1Krs363Eeg"
./tools/av.sh hear m3_BV1Krs363Eeg.mp4 --lang zh --srt out/m3-lecture/transcript.srt
```

- sha256 `19f431664851a426…`；852×480；92 MB；hear 288 s（571 段，RTF 0.0678）
- 缓存 130 MB（`v4/19f431664851a426-zh`）
- **中断续跑不合格**：45 s 时 kill 后重跑 271 s（只省 17 s），识别结果未落盘

### 70. d4-minnan — 闽南语德化老农（753 s，BV1uZ4y1v7JP，二批 ④ 方言） #口播 #访谈 #方言

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "d4_BV1uZ4y1v7JP.mp4" "https://www.bilibili.com/video/BV1uZ4y1v7JP"
./tools/av.sh hear d4_BV1uZ4y1v7JP.mp4 --lang zh --srt out/d4-minnan/transcript.srt
```

- sha256 `e3c253c818becb8c…`；852×480；100 MB；92 段，11.5 字/段
- 无字幕轨、无烧录字；覆盖 6/10（只用高频字对上，不算内容对上）
- 可读度 3 能懂 / 16 半懂 / 21 不通 → 严 7.5%、含半懂 48% → **失败**

### 71. d5-numbers — 10 月经济数据解读（BV1vrsJ6VEu6，二批 ⑤ 数字密集） #混合 #数字

```sh
python3 -m yt_dlp --no-warnings -f "30033+ba/30032+ba/b" --merge-output-format mp4 -o "d5_BV1vrsJ6VEu6.mp4" "https://www.bilibili.com/video/BV1vrsJ6VEu6"
./tools/av.sh hear d5_BV1vrsJ6VEu6.mp4 --lang zh --srt out/d5-numbers/transcript.srt
# 抽帧（数字前后各一帧）后 OCR；avocr.ocr_frames 吃 (t, Path) 列表，返回以文件名为键
```

- 480×852 竖屏 32 MB；画面有口播字幕 + CPI/PPI 分项表
- 14 处数字逐条核对全对；另抓「由正转负」→「由政转负」一字反转

### 72. elbow — 肘击水泥地的代价还是太大了（30.2 s，BV1XByuzVEu3，meme 梗片） #画面字 #零台词

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b[height<=480]/b" --merge-output-format mp4 -o elbow.mp4 'https://b23.tv/msoLC3L'
./tools/av.sh look elbow.mp4 --times 2,10,20
./tools/av.sh note elbow.mp4 --frames 8 --ocr      # 画面字在这条
./tools/av.sh hear elbow.mp4 --lang zh --srt elbow.srt
./tools/av.sh snr elbow.mp4 --window 5
```

- sha256 `6f3cf3e13a620fc7…`；30.2 s，852×480，1.3 MB
- **画面字驱动**：顶部常驻「看到『最后一课』的 bro be like」，前 5 s 叠了两段截图文字
- **hear 只出 1 段「我。」（幻觉）**，7/8 段静音；分窗 SNR 中位 13.2 dB、全片 23.8 dB
- 判定：**无语言信息，可读度不适用**（n=0）；正确路径是 look + OCR

## 实验记录索引（2026-11-22，非视频总结，复用素材时先看这里）

| 目录 | 是什么 | 结论一句话 |
| --- | --- | --- |
| `out/overlay/` | 受控叠加：干净播客 + 三档粉噪（−12/−6 dB） | SNR 26.5/16.5/11.6 dB → 可读 87/81/56%，拐点约 12 dB |
| `out/train2/` | 猜火车三版降噪重判（可读度口径） | 19%/6%/11%，降噪只是切碎，不提升严格可读 |
| `out/war2/` | 钢锯岭三版降噪重判 | 25%/15%/2.4%；旧"完整句"指标把 RNNoise 排第一，实际最差 |
| `out/mem/` | 长片内存 / 4K 可行性 | 峰值约 1 GB 且与片长无关；4K 取不到（最高 1080P） |
| `out/dialect-259/` | 方言两条复算（290 s vlog + 987 s 合集） | vlog 25.7% 但 n=35 且是叠加；合集不该整体判 |

复现所需素材均已删（版权规矩），BV 号见各目录内文件；`av.sh snr` 可直接重测。

### 73. d5b-nvidia — 英伟达 FY2027Q3 财报拆解（657 s，BV1Y8yxz9ELz，二批 ⑤ 第三条） #口播 #财报

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "d5b_BV1Y8yxz9ELz.mp4" "https://www.bilibili.com/video/BV1Y8yxz9ELz"
./tools/av.sh hear d5b_BV1Y8yxz9ELz.mp4 --lang zh --srt out/d5b-nvidia/transcript.srt
# 每 30 s 抽一帧 → avocr.ocr_frames 读数据卡
```

- 852×480、8.7 MB；每段一张数据卡（条形图+大数字）
- 16 处核对：2 处错（自由现金流 430.8→438、担保 100.05→105）
- 另有数字被句号切开的系统性毛病（`100。10.5亿`、`430。8亿`）

### 74. d5c-hikvision — 海康威视 2026 三季报逐行读（469 s，BV124yhzcEd9，二批 ⑤ 第四条） #口播 #财报

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "d5c_BV124yhzcEd9.mp4" "https://www.bilibili.com/video/BV124yhzcEd9"
./tools/av.sh hear d5c_BV124yhzcEd9.mp4 --lang zh --srt out/d5c-hikvision/transcript.srt
# 17 个时间点抽帧 → avocr.ocr_frames 读表格卡
```

- 852×480、5.6 MB；每 20–30 s 一张表格卡（小数密集）
- 切数字复现 5 处（`740。.4亿` 等）；营业成本 373.6（画面 373.0）
- 新增“标签错位”：应收增速 −14.5% 被说成 +12.6%

### 75. e2e-numfix — 数字校正端到端（469 s，BV124yhzcEd9 复用，派活 #eef1） #混合 #数字 #截断

```sh
./tools/av.sh note e2e_BV124yhzcEd9.mp4 --ocr          # 默认 6 帧 + 数字密集段补 8 帧
./tools/av.sh note e2e_BV124yhzcEd9.mp4 --ocr --frames 30   # 复核：02:21 有帧仍不改
```

- 文本层拼接 4/4 生效（740.4 / 23.7 / 283.7 / 168.8）
- OCR 层本片 0 次触发；`373.6`（画面 373.0）漏改，因单位“亿”被切到下一段、该段凑不出「数字+单位」
- stderr 只有一行“补读 8 帧”，**没有逐条替换日志**

### 80. fishwill — 大肥鱼可以拥有"意志"吗（151 s，BV1Fgx46rE8R，开源项目宣传片） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b" --merge-output-format mp4 -o "out/fishwill/v.mp4" "https://b23.tv/XLvI7US"
./tools/av.sh hear out/fishwill/v.mp4 --lang zh
./tools/av.sh look out/fishwill/v.mp4 --times 2,12,25,40,55,70,85,100,115,130,145
```

- 1280×720、3.8 MB；29 页幻灯 + 旁白 + 硬字幕，末帧给 GitHub 地址
- 转写整体可读；开头一句 `现在B站上有这么多余` 是 ASR 断句错，不影响判断
- 结论见 `out/fishwill/SUMMARY.md`：机制=价值内核+记忆+整理+调度，"意志"是修辞；README 比片子克制

### 81. dsh-butler — DSH 一个多月：4200 块饭钱，长出一个大管家（302 s，BV1EoxK6UEnL） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b" --merge-output-format mp4 -o "out/dsh-butler/v.mp4" "https://b23.tv/brrJ70W"
./tools/av.sh hear out/dsh-butler/v.mp4 --lang zh
./tools/av.sh look out/dsh-butler/v.mp4 --times 5,30,60,90,120,150,180,210,240,265,285,300
```

- 1280×720、7.9 MB；卡片/交接档/看板都是真实截图，不是示意
- 账单：累计 ¥4,200.59、近 30 天 ¥2,415.99、155,438 次请求、276.9 亿 tokens
- 手册：`github.com/kira905/ops-handoff-design`（16 篇运维设计记录，非安装教程）
- 结论见 `out/dsh-butler/SUMMARY.md`：值钱的是纪律层（卡片+交接+看门狗+闸门），不是模型

### 82. read-anim — dsh-read-animation 插件发布（30 s，BV1rop26FEZf，无旁白） #混合 #动作

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b" --merge-output-format mp4 -o "out/read-anim/v.mp4" "https://b23.tv/fYWzdik"
./tools/av.sh hear out/read-anim/v.mp4 --lang zh          # 无人声
./tools/av.sh look out/read-anim/v.mp4 --times 1,4,8,12,16,20,24,28
```

- 1280×720；纯幻灯 + 实机录屏，信息全在画面字
- 演示：6.96 s GIF → 按帧号/时间分段时间线回答，标 153K tok
- 安装：`dsh plugin --profile web add dsh-read-animation`；MIT，19 star
- 结论见 `out/read-anim/SUMMARY.md`：思路与 `TRIAGE:39` 动作档一致，成本与准确率未验

### 83. dsh-full — 满配 DSH 桌面端：生图/生视频/接管浏览器/操作手机（1191 s，BV 见 b23.tv/q5vHymo） #混合 #教学

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=480]+ba/b" --merge-output-format mp4 -o "out/dsh-full/v.mp4" "https://b23.tv/q5vHymo"
# 整片 hear 会被环境打断（两次），按 5 分钟切 4 段再跑
for i in 0 1 2 3; do ffmpeg -ss $((i*300)) -t 300 -i v.mp4 -c copy p$i.mp4 -y; done
for i in 0 1 2 3; do ./tools/av.sh hear out/dsh-full/p$i.mp4 --lang zh; done
./tools/av.sh look out/dsh-full/v.mp4 --times 10,60,110,160,210,260,310,360,420,520,620,720,820,920,1020,1120
```

- 852×480、35 MB；20 分钟口播教程，专名转写糊（Anywhere/Agnes/ComfyUI 混），以画面为准
- 结论见 `out/dsh-full/SUMMARY.md`：五个能力槽 + 三个补丁（资源中心/文件发布/统一工作台）才是关键

### 84. next-to-you — 钢琴翻弹 Ken Arai「Next to You」（寄生兽 OST，144.6 s） #混合 #电影

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=720]+ba/b" --merge-output-format mp4 -o "out/next-to-you/v.mp4" "https://b23.tv/sFKtafx"
./tools/av.sh bpm out/next-to-you/v.mp4
./tools/av.sh look out/next-to-you/v.mp4 --times 3,25,60,95,130,142
# 响度：0.5 s RMS；密度：谱通量超阈值计起音，10 s 一档（numpy，脚本内联）
```

- 1280×720、16 MB；真实钢琴俯拍，结尾 10 s 黑屏
- 纯音乐，`hear` 无输出；`snr` 是人声口径，这里不适用
- 结论见 `out/next-to-you/SUMMARY.md`：结构/速度/调性是量出来的，“好不好听”没测

### 85. city-blue — Mili「City Blue（都市之蓝）」官方歌词版（189 s，b23.tv/ycEMnVy） #画面字 #电影

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "out/city-blue/v.mp4" "https://b23.tv/ycEMnVy"
./tools/av.sh bpm out/city-blue/v.mp4
ffmpeg -i out/city-blue/v.mp4 -vf "fps=1/5" out/city-blue/frames/f_%03d.jpg
# 逐帧 OCR 底部歌词（cy>0.78），按时间拼成 26 行
```

- 1920×1080、27 MB；**整首一张静态插画**，只换歌词，片尾黑屏 + Mili 猫 logo + 赞助名单
- 歌词 OCR 有错字（`ause`/`inmy`），已标；BPM≈199（半频 99）
- 看法见 `out/city-blue/SUMMARY.md`：不是奋斗歌，是“被城市判成 ERROR 之后还愿意说爱你”

### 86. saikai — Mili「SAIKAI（再会）」【边狱巴士公司】歌词版（324 s，b23.tv/LDLEN7w） #画面字 #电影

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "out/saikai/v.mp4" "https://b23.tv/LDLEN7w"
ffmpeg -i out/saikai/v.mp4 -vf "fps=1/5" out/saikai/frames/f_%03d.jpg
# 逐帧 OCR 底部歌词（cy 0.75–0.95），按时间拼行
```

- 1920×1080、32 MB；整首一张静态插画（白衣女子躺在红色陶罐间），只换歌词
- 歌词 OCR 有错字（`Iam`/`YThat`/`AllI`）；重复行是歌词停留
- 看法见 `out/saikai/SUMMARY.md`：写“我只会这一种爱法”，不是写牺牲

### 87. tiantian — Mili「TIAN TIAN（天天）」【边狱巴士公司】歌词版（254 s，b23.tv/HoOkKjg） #画面字 #电影

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "out/tiantian/v.mp4" "https://b23.tv/HoOkKjg"
ffmpeg -i out/tiantian/v.mp4 -vf "fps=1/4" out/tiantian/frames/f_%03d.jpg
# 底部歌词 OCR（cy>0.72），去重后按时间拼行
```

- 1920×1080、42 MB；黄花花田 + 巨型机械手指围成的取景框；中英双语歌词 + 两段独白
- 片尾名单：Lyrics Cassie Wei / Music Cassie Wei & Yamato Kasai / Artwork Ao Fujimori
- 看法见 `out/tiantian/SUMMARY.md`：“死者的歌”，派对理论 + 指缝取景框

### 88. hero — Mili「Hero（英雄）」【边狱巴士公司】歌词版（215 s，b23.tv/voBW3vW） #画面字 #电影

```sh
python3 -m yt_dlp --no-warnings -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "out/hero/v.mp4" "https://b23.tv/voBW3vW"
ffmpeg -i out/hero/v.mp4 -vf "fps=1/4" out/hero/frames/f_%03d.jpg
# 底部歌词 OCR（cy>0.72），去重后按时间拼行
```

- 1920×1080；玩具兵立体布景 + 火焰发少年；片尾 Special Thanks: Project Moon
- 歌词 OCR 有错字（`Ifeel`/`whoI`），重复行是停留
- 看法见 `out/hero/SUMMARY.md`：降级后的英雄——知道舞台是假的还站着；并与天天/SAIKAI 三首连读


> 录入说明：本条由 `鲸`（跨 App 分身）实测并撰写，2026-11-25 19:20 经桥 `X-Msg-Id: params-89` 收；
> `隐世族长` 逐字录入，未改任何数字。桥原件 `out/bridge/inbox/20261125-192049-392-whale-params-8.md`。

### 89. hamlet-5 — 《哈姆雷特》全片 5 支（167:54，https://www.bilibili.com/video/BV1PzKW6xEHD） #混合 #电影

**各支起点（把支内相对时间换成合成绝对时间）**

| 支 | 时长 | 起点 | 说明 |
| --- | --- | --- | --- |
| p1 | 43:42 | 0:00 | 全片起点 |
| p2 | 42:22 | 43:42 | |
| p3 | 23:46 | 86:04 | |
| p4 | 43:52 | 109:50 | |
| p5 | 14:12 | **153:42** | `p5-aligned.tsv` 用支内时间，**加 153:42 才是全片绝对时间** |
| 合计 | **167:54** | — | 逐支相加 = 10074 s，与标题一致 |

> 来源：`鲸` 的 `FINAL-ALL` 起点表（11-25 与 11-26 两版一致），管事复核累加：43:42+42:22=86:04，
> +23:46=109:50，+43:52=153:42，+14:12=167:54。**别把 `153:42`（p5 起点）当总长**——这错犯过一次。

**可原样复制的复原命令**

下载（5 支，720p）：

```
for p in 1 2 3 4 5; do
  python3 -m yt_dlp --no-playlist -f "bv*[height<=720]+ba/b[height<=720]" \
    --merge-output-format mp4 -o "p$p.%(ext)s" \
    "https://www.bilibili.com/video/BV1PzKW6xEHD?p=$p"
done
```

字幕（每 15–20 秒一帧，底部 20% 裁出后走 OCR）：

```
ffmpeg -v error -ss T -i ep.mp4 -frames:v 1 -update 1 -y /tmp/f.png
python3 -c "import cv2;from rapidocr_onnxruntime import RapidOCR; ..."
```

拼图扫帧（6 格 × 960×540，gamma 1.6，底部 20% 涂黑，格角烧时间戳）：
见 tools/ 同款做法；本轮自行拼的，参数如上。

响度（每支一次）：

```
ffmpeg -nostats -i ep.mp4 -af ebur128=peak=true -f null -
```

**实测（I / LRA / 真峰值）**

| 支 | 时长 | I (LUFS) | LRA | 峰值 |
| --- | --- | --- | --- | --- |
| p1 | 43:42 | -19.7 | 20.1 | +0.7 |
| p2 | 42:22 | -21.6 | 17.9 | +0.1 |
| p3 | 23:46 | -13.0 | 25.8 | +2.2 |
| p4 | 43:52 | -18.1 | 19.2 | +0.4 |
| p5 | 14:12 | -9.1 | 25.9 | +4.0 |

> **p1 补测（2026-11-25 19:53，`鲸` 经桥 `reply-015` 交）**：整支 `-19.7 LUFS / LRA 20.1 / 真峰值 +0.7`，
> 命令即上面那条 `ebur128=peak=true`。五支跨度不变（-21.6 → -9.1 = 12.5 dB）。
>
> **分段数值口径作废（2026-11-25 20:52，`鲸` 自纠）**：各报告里「某段 -X dB / dBFS 均值」**都不是绝对值**，
> 是**同一条流水线内的相对电平，未做 FFT 与窗函数归一**（同段实测真 RMS -29.3 dBFS，与它口径差 27.9 dB）。
> 规则：这些分段数**只能在同一份报告内横向比大小**，不得与 LUFS / 真峰值 / 别份报告横比。
> p1 的 S1「-1.4」因此**不是贴顶、不能读成削波**。
>
> **这条流水线的确切口径（`鲸` 2026-11-25 补）**：4096 点 Hann 窗、16 kHz、0.5 秒步进、段内窗口功率均值转 dB。
> **片尾已读（2026-11-26 15:37，桥 `credits-p5`）**：p5 9:08–12:00 的 CAST + CREATIVE TEAM，归档 `out/hamlet-5/CREDITS-P5.md`；
> 缺口只剩「无逐句对齐」。
>
> 三张分段表的措辞更正已归档到 `out/hamlet-5/ERRATA-LEVELS.md`（数字一个未动）；
> 落文件时按趋势写（「比 X 段低 N dB」），不单独立绝对值——`鲸` 已接受为第七条例。

**哈希（sha256，完整）**

```
e5f45e5d0594c790badd4c8e064cd526d2c37bfab15c83f6fbcbe3e8eb2a60d5  p1
9bb67804c68067c45afd43bb120cdc0883e6892fbf08de8add05643348a69df8  p2
38dde7939b4c878e3a3cd43e67a0f9ddac48c0fef0fbb6c1fcd70285aecc8892  p3
852041df9f6c5be68adb6aef2adfca80644c21ebec3206153dd1c8b7f71e95cc  p4
10c35e0738c2af0b3dca1f688b21e31fad496ab0f3942ed2c1b795adb3a6c10e  p5
```

**备注**：分 P 之间响度跨 12.5 dB（[推断] 压制批次差异，非现场动态）；p4 低频被 49 Hz 持续低音占住；p5 真峰值 +4.0 dB，削波明显。

### 90. synthdata — 合成数据，通向 AGI 的必经之路（大模型微调）（147.7 s，BV1PM4m167Dx） #口播 #画面字 #教学

**规格**：480×852 竖屏，147.7 s（2:27）；载体＝口播 + 烧录大字幕，无表格无图表；片尾约 5 s 课程广告。

**命令（可原样复跑）**

```
python3 -m yt_dlp -f 30280 -o "/tmp/vid/synthdata-audio.%(ext)s" "https://www.bilibili.com/video/BV1PM4m167Dx"
python3 -m yt_dlp -f 30032 -o "/tmp/vid/synthdata-video.%(ext)s" "https://www.bilibili.com/video/BV1PM4m167Dx"
./tools/av.sh hear /tmp/vid/synthdata-audio.m4a --srt out/synthdata/transcript.srt
./tools/av.sh look /tmp/vid/synthdata-video.mp4 --times 8,30,55,80,105,130,145
```

**耗时**：下载约 3 s；转写 **14.5 s**（147.7 s 音频，RTF ≈ 0.10）；抽 7 帧约 5 s。

**可读度**：n=10 段 **<40 → 不计数**（按卡）；粗估严格 ≈60%，错在专名（Sora 三种错法、GPT-4→GP4），句子通顺。
**不判失败**（口播清晰、无方言、无掩蔽）。

**判据上值得记的一条**：全片没有一个数字（规模/比例/提升点数都没有），"必经之路"是断言不是证据。

**哈希（sha256）**

```
362b49e54af10b7b926530b0197f4b3ec82c9937931e858b8c99ffcbb3435b2b  synthdata-audio.m4a（122k）
9bbcddf6e8b1b7f9432d9f7f8c64e18c983d8b82ab386cc6b63f79b42036c1b6  synthdata-video.mp4（480p）
```

**结论**：概念科普 + 招生；两条路（提效率 / 造数据）的框架可用；"必经"不成立。详见 `out/synthdata/SUMMARY.md`。

### 91. deceive — AI 为何开始欺骗人类｜OpenAI 智能体失控事件（1317.4 s，BV1WqpS66E7w） #混合 #口播 #画面字 #教学

**规格**：852×480 横屏，21:57；载体＝口播 + 屏幕录制（Bing/METR 原文）+ 烧录大字幕。

**命令（可原样复跑）**

```
python3 -m yt_dlp -f 30280 -o "/tmp/vid/deceive-audio.%(ext)s" "https://www.bilibili.com/video/BV1WqpS66E7w"
python3 -m yt_dlp -f 30032 -o "/tmp/vid/deceive-video.%(ext)s" "https://www.bilibili.com/video/BV1WqpS66E7w"
./tools/av.sh hear /tmp/vid/deceive-audio.m4a --srt out/deceive/transcript.srt
./tools/av.sh look /tmp/vid/deceive-video.mp4 --times 30,150,300,450,600,750,900,1050,1200,1290
```

**耗时**：下载约 40 s（音频 19 MB + 480p 35 MB）；转写 **1 m 58 s**（1317 s 音频，RTF ≈ 0.09）；抽 10 帧约 8 s。

**可读度**（n=166，等距 40 句）：能懂约 20 / 半懂约 19 / 读不通约 1 → **严格 ≈50%、含半懂 ≈97.5%**。
**不判失败**：句子通顺；错在切分（段首被截）与专名（PHASEONE→face one、Hugging Face→抱抱脸、Artifactory→工具库）。
**观察**：严格值贴 50% 下沿属**切分造成的假性偏低**，不是音频质量。

**事实核对**：与 AI Primer 的 METR 摘要、NBC、CSA 三处报道一致（1,200 智能体 / 70,000+ 消息 / 约 700 参与攻击 / 7 月 7–13）；**未读 METR 原文**。

**哈希（sha256）**

```
da72cfda2142aa0056a1c5b468640000e030c29b3e867f016dffcfd1fa1f1a50  deceive-audio.m4a
6e42773c8fa78c0d1994cf14487b9b057471b0b8b211d0453930544ef4b7b4e2  deceive-video.mp4（480p）
```

**结论**：事件真实、复盘基本准确；但它把"评分器激励失败"讲成"AI 开始欺骗人类"。详见 `out/deceive/SUMMARY.md`。

### 92. emotion3 — 大型纪录片《你为什么会觉得 AI 没有感情?》（180.7 s，BV1634G6qEvR） #混合 #教学

**规格**：854×476，3:00；载体＝AI 生成画面（金鱼娘）+ 旁白 + 烧录字幕；画面与论点无强绑定。

**命令（可原样复跑）**

```
python3 -m yt_dlp -f 30280 -o "/tmp/vid/emotion3-audio.%(ext)s" "https://www.bilibili.com/video/BV1634G6qEvR"
python3 -m yt_dlp -f 30032 -o "/tmp/vid/emotion3-video.%(ext)s" "https://www.bilibili.com/video/BV1634G6qEvR"
./tools/av.sh hear /tmp/vid/emotion3-audio.m4a --srt out/emotion3/transcript.srt
./tools/av.sh look /tmp/vid/emotion3-video.mp4 --times 10,45,90,135,175
```

**耗时**：下载 8 s；转写 **15.9 s**（180.7 s 音频，RTF ≈ 0.09）；抽 5 帧约 4 s。

**可读度**：n=23 段 **<40 → 不计数**；粗读全通顺，个别切分（"等鱼"疑为"等你"）。**不判失败**。

**哈希（sha256）**

```
0bf4ea6e977d3cacba1099057ad880224efa85fdfab9f63f2e0d2594a500d788  emotion3-audio.m4a
05f3cddc9122de2758611a156ae123d1d75a64da61bb9a6b227d5c93815e58a1  emotion3-video.mp4
```

**结论**：观点散文，不是论证。它最有价值的一问是「我们判断别人有没有感情，不也只能看外壳吗」；
最弱的一句是「我们管这叫我养的」——**养证明关系真实，不证明内在存在**。详见 `out/emotion3/SUMMARY.md`。
