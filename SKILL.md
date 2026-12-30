---
name: courseware-gen
description: 把教案、讲义或课件（PDF/PPTX/DOCX/Markdown）转换为单文件、可离线打开的交互式教学 HTML 网页，采用锁定的暖纸色设计语言与声明式交互组件；支持一键 PPT→PDF→逐页图片，干净源（原始 PDF / 1280×720 课件机位帧）优先走 MinerU 批量 OCR，疑难页再派低价多模态子代理视觉转录。输入也可以是一节课的回放素材（PPT 帧图 + 板书帧 + 字幕转录），产出带真实课堂配图、可点击放大的全功能学习教案。当用户提供教案或教材并要求做成交互课件、学习网页、教学页面，或要求「按参考课件风格生成一节课」时，应使用本技能。
metadata:
  version: "2.5.2"
  agent_created: "true"
  tags: "education, html, interactive, courseware"
---

# courseware-gen

把一份教案变成一份可离线打开的单文件交互课件。设计层（CSS）与逻辑层（JS）由技能固定提供，模型只负责**结构层**：规划章节、选组件、写内容、配置交互数据。

**路径约定**：本文命令里的 `scripts/…`、`assets/…`、`references/…` 一律相对技能根目录（本文件所在目录）。执行前先 `cd` 到技能根，或把相对路径展开成绝对路径。

**个人偏好**：模型选择、ASR 引擎与显存档位、是否每节课派子代理这类偏好写在技能根的 `PREFERENCES.md`（不入库，模板见 `PREFERENCES.example.md`）。没有该文件时按本文的默认推荐执行，并在动手前问用户一次。

## 适用与边界

- 适用：数学、物理、工科及需要图示/推导/自测的课程内容；输入可为 PDF、PPTX、DOCX、MD、TXT 或直接粘贴的文字。也可以是**一节课的回放素材**（PPT 帧图 + 板书帧 + 字幕转录），走下面的「课堂实录模式」——该模式下**教案是老师口述的「文字加强版」——基于口述并超越口述**：老师讲什么写什么，讲得少就一笔带过；模型自己编写的正确且利于理解的加厚应保留；老师没讲的新例题/新结论不写，但明确布置成课后作业的题要写解答并标注，见 `references/oral-first.md`。
- 不做：打印/导出 PDF 样式、主题切换、暗色模式、外链字体与 CDN 公式库、在线后端。
- 保留：字号三档调节（模板自动带上）、章节完成进度（**每章都有打卡按钮，打卡后目录与底部导航同步变色**）、滚动进度、手机底部导航（章节多时可横向滑动，含最后一章的自测入口）。
- 状态持久化（localStorage）：章节打卡、**自测作答**、**结课清单勾选**、字号。刷新/重开页面都保留，键均以 `progressKey` 为前缀。
- 例题一律双层：易读解析 + 可誊写的考场标准解答，见 `references/rigor.md`。
- **不做视觉自评**：模型不判断「好不好看」。只跑机械质检，然后把 HTML 交给用户目视验证。

## 资源地图（按需读取，不要一次全读）

| 文件 | 何时读 |
|------|--------|
| `references/pedagogy.md` | 规划章节、决定每章放什么、教案缺内容时。**课堂实录模式下其 §3 补全规则作废**，见 `oral-first.md` §4 |
| `references/oral-first.md` | **课堂实录模式动笔前必读**：口述优先原则、逐章核对讲授内容、逐题覆盖核对、口述加工边界、交付自检表 |
| `references/rigor.md` | **写例题时必读**：考场标准解答的满分书写规范与扣分点 |
| `references/blocks.md` | 写内容片段时，查组件骨架与 `data-*` 配置 |
| `references/math.md` | 写公式或 `data-plot` 表达式时 |
| `references/mobile.md` | 检查手机端行为、写自定义 SVG 时 |
| `references/theme.md` | 需要局部样式微调、确认配色语义时 |
| `references/check.md` | 质检报错时查对应修法 |
| `references/audit.md` | **用户要求「审计」成品课件时**：从语言可读性与有据性（出处+数学正确性）审查并直接完善课件 |
| `scripts/extract_source.py` | 输入是 PDF/PPTX/DOCX 时 |
| `scripts/ppt_to_pdf.py` | 公式密集型 PPT/PPTX/ODP 转 PDF（WPS 原生，依赖 pywpsrpc；无后端回退） |
| `scripts/pdf_to_images.py` | PDF 一键转逐页图片、清单、总览图和子代理提示词 |
| `scripts/mineru_ocr.py` | **有干净源时先跑它**：原始 PDF / 干净帧批量 OCR 成 Markdown+LaTeX，带漏识别告警 |
| `scripts/pick_server.py` | **课堂实录取帧工作台服务**：HTTP Range、`/api/state`、`/api/capture`、`/api/save`，并提供 `/videopick.html` 与 `/box_selector.html` |
| `assets/videopick.html` | 取帧工作台页面（静态文件，由 `pick_server.py` 提供；不要另拷到工作区） |
| `assets/box_selector.html` | 幕布区域框选页，由 `pick_server.py` 提供；可用 `?img=<相对课节目录的图片路径>` 带图打开 |
| `scripts/transcribe.sh` | 课堂实录的 ASR 转写（需 `FIRERED_HOME`；整段一次跑完，禁止切段） |
| `references/mineru-ocr.md` | 判断该走 MinerU 还是视觉子代理时（含实测失败模式） |
| `references/visual-transcription.md` | 派发低价多模态子代理读图转录时 |
| `scripts/build.py` | 构建单文件 HTML；`--embed-images` 把本地配图内联为 base64 |
| `scripts/check.py` | 出稿必跑的静态质检 |
| `scripts/smoke_test.py` | 可选：无头浏览器机械功能检查 |
| `templates/sample.cw.html` | 完整可用范例：7 章（含独立自测章）、图像、滑块、例题、自测、清单 |
| `assets/theme.css` / `assets/courseware.js` | 固定资产，**不要修改** |

## 工作流

### 0. 读取教案

- 文本类输入直接读。
- PDF/PPTX/DOCX 先抽取文本大纲：

```bash
python3 scripts/extract_source.py "<源文件>" --out /tmp/lesson-outline.md
```

- 然后读 `/tmp/lesson-outline.md`。PDF 里被抽成 Symbol 字体乱码的数学符号由脚本自动还原；仍无法还原的图形信息，按上下文推断，不臆造结论。
- **转录先路由，再决定派不派子代理**（路由表见 `references/mineru-ocr.md` §1）：
  - **有原始 PDF**（老师发的课件、工作区里的 `*.pdf`）→ 直接跑 MinerU，整份一次性读完，**不要再 OCR 视频帧**。一份 9 页 PDF 24 秒出出版级 LaTeX，几十张帧都比不上。
  - **有 PPTX** → 先 `ppt_to_pdf.py` 转 PDF，再跑 MinerU。
  - **只有帧图** → 先量幕布区域宽度：≥900px 走 MinerU；370px 裁切、教师机位斜拍、投影遮挡、黑板手写走视觉子代理。
  - **公式密集型 PPT/PPTX**（抽取结果提示大量图片对象、正文缺公式，或用户要求覆盖全部内容）同样先过 MinerU，再只把告警页交给子代理。

```bash
python3 scripts/mineru_ocr.py "<课件.pdf 或 帧目录>" -o /tmp/cw-ocr --clean
```

  - 先读 `/tmp/cw-ocr/manifest.json`，只看有 `warnings` 的条目；告警页（bbox 横向空隙 = 疑似遮挡漏识别）必须回看原图。
  - `full.md` 的 LaTeX 直接搬进转录稿，别自己重写；但**「类型/图示/遮挡/一句话」四栏它给不了**，由主模型按帧图补。
  - MinerU 的产出是**待核材料**，不是转录稿：它会漏掉被遮挡的内容且不报错，也会把「单击此处添加备注」这类 PPT 界面词当正文读出来。
  - MinerU 不可用（无 token / 网络失败）时退回下面的子代理路径，不阻塞。
- **只有 MinerU 读不了的页才派子代理**：剩余疑难页（小图、斜拍、遮挡、板书）再读 `references/visual-transcription.md`，由主模型调用 `Agent` 工具派出一个低价多模态子代理（模型由用户指定，见 `PREFERENCES.md`；没有偏好时先问用户，默认推荐经济型多模态模型），一次完成「转换 → 逐页读图 → Markdown 转录」：

```bash
python3 scripts/ppt_to_pdf.py \
  "<源文件>" --out /tmp/cw-visual/source.pdf --force
python3 scripts/pdf_to_images.py \
  /tmp/cw-visual/source.pdf --outdir /tmp/cw-visual/images \
  --transcript "<工作目录>/课件源/<课程名>_视觉转录.md" --force
```

  - 两条脚本只做本地文件转换，**不调用任何模型、也不派发子代理**；上面命令块由主模型写进子代理提示词，由子代理在自己的会话里执行。
  - 渲染层只有一条路径：`ppt_to_pdf.py` 通过 pywpsrpc 调本机 WPS 演示原生导出 PDF，隔离 HOME / `prome_independ` / `dbus-run-session` 由脚本内置；依赖 WPS Office for Linux + pywpsrpc + Poppler。导出失败即停止并报告，不切换后端。
  - 子代理严格按生成的 `subagent_prompt.md` 与 `manifest.json` 逐页读图；只转录，不做教学设计。
  - 主模型接收 Markdown 转录稿与文本大纲，建立覆盖矩阵并开始写教案；**不再逐页读图**，只抽查标记「无法辨认」「按上下文还原」的页。
  - 能从页面图像确认的内容属于原文，不标「课堂补充」；只有确实新增的例题、证明或说明才标「课堂补充」。
  - 子代理不可用时，主模型再自己运行两条脚本并读图；不要重复通过本地 Office 编辑通道做全量抄录。
- 图片中仍无法辨认的公式，才用上下文与学科标准公式恢复，并明确写「按课件推导过程还原」；不得编造原题条件。
- 只读转换若必须经过宿主指定的本地 Office 路由，先完成路由门禁，再用该通道补查备注或隐藏文字；不要与文本抽取、全页图像转录各做一遍全量抄录。
- 若用户同时给了参考 HTML，读它但对齐的是**教学节奏与组件用法**，不要复制它的整段 CSS。

### 0b. 课堂实录模式（输入是「PPT 帧 + 板书帧 + 字幕转录」）

当输入不是现成教案，而是一节课的回放素材时走这条路径。素材由用户提供，或由可选的外部技能（例如 `siyuan-class-notes`）产出：

| 文件 | 内容 |
|---|---|
| `slide-selection.json` | PPT 页清单，每项含 `image`（帧图路径）、`t`（视频秒数） |
| `transcript.json` | 字幕，`[{start, end, text}]` |
| `board/`（可选） | 板书帧清单 |
| `lesson.json`（可选） | 课程名、教师、日期、活动 ID |

> **本模式的第一原则：教案是老师口述的「文字加强版」——基于口述并超越口述。**
> 老师讲什么就写什么，讲得多就写厚，讲得少就写薄，**没讲的（新例题/新结论）不补**；课件 PPT 只是素材，不是骨架。
> 章节按逐字稿的时间分段切，概念按老师引入的顺序写，例题按老师选的方法写。
> 在口述基础上，模型自己编写的**加厚或便于理解的表述**——即使与口述字面不完全一致——只要**正确且服务于理解**，应保留，不算「编造」；审计时也不得当作缺陷删改。
> **动笔前必读 `references/oral-first.md`**——它规定了怎样逐章核对讲授内容、逐题核对课堂覆盖、口述加工边界，
> 以及本模式下对 `pedagogy.md` 补全规则的作废条款。

#### 标准流水线

每收到一批回放素材（教师机位 + 课件机位两路录像，通常 2 节），按下面顺序推进：

1. **建目录 + 音轨体检**：每节建 `lessons/<日期>-第N节/`（把课件机位视频硬链接为 `computer.mp4`）与 `课件源/<节>/`；先解码 16k 单声道核对教师机位音轨秒数（`字节数 ÷ 32000 ≈ 视频时长`，无 `partial file` 报错）；教师机位音轨损坏才改用同一时间轴的课件机位音轨。
2. **每节课同时启动「取帧工作台」和「ASR 转录」**：
   - 取帧工作台：起 `python3 scripts/pick_server.py --lesson "lessons/<节>" --port 18765`（第二节 18766，依次递增；起服务前 `ss -ltnp | grep 1876` 清理旧进程），立即把 `http://127.0.0.1:<端口>/videopick.html` 交用户，由用户在页面上手动取帧并保存（agent 不预选、不做自动抽帧）。
   - ASR 转录：`bash scripts/transcribe.sh "<教师机位视频绝对路径>" "<课件源/<节>绝对路径>"`（先设 `FIRERED_HOME`），整段一次跑完、禁止切段；多节课排队串行（显存有限），放后台跑；完成后由 `result.jsonl` 整理 `transcript.json`。
3. **取帧完毕（用户在工作台核对并保存 `slide-selection.json`）后，用 MinerU 转录课件机位帧**：只对确认后的帧跑 `python3 scripts/mineru_ocr.py <帧目录或清单中的 image 列表> -o /tmp/cw-ocr/<节> --clean`；先读 `manifest.json` 的 `warnings`，告警页回看原图。用户保存前不得批量 OCR、不得派子代理读帧（原因见下面「处理顺序」第 3 条）。
4. **ASR 与 MinerU 全部转录完毕后写教案**：默认推荐**每节课单独派一个子代理**（`subagent_type="general-purpose"`，可并行），提示词自包含：课节路径、源文件 / 字幕 / OCR / 投屏帧位置、根目录成品文件名、必须读 `references/oral-first.md` 与本文件、按本技能产出 `课件源/<节>/教案.cw.html` + `配图索引.json` + `课堂补充出处核对.md`、构建根目录 `0N-*.html`（`--katex --embed-images`）并自跑 `check.py` 至 `FAIL 0`；主代理只做派发、验收（`check.py`、公式、图内嵌、例题双层、口述出处）与汇总修复。用户偏好写在 `PREFERENCES.md`，也可以由主代理自己逐节写。
5. **交付**：主代理复跑质检并把成品 HTML 交用户目视验证。

**字幕：默认推荐 FireRedASR2-AED**（`FireRedTeam/FireRedASR2S`，Apache-2.0），用技能内的 `scripts/transcribe.sh`。已有可用的 `transcript.json`、ASR 输出或 SRT 时直接复用，不重复转录；只有原始视频或音频、缺少字幕时才转录。引擎与显存档位属于个人偏好，写在 `PREFERENCES.md`；没有偏好时先问用户。

```bash
export FIRERED_HOME="<FireRedASR2S 代码与模型所在目录>"
ASR_HALF=0 bash scripts/transcribe.sh "<视频或音频绝对路径>" "<本课节转录输出目录绝对路径>"
```

- `ASR_HALF`：显存 ≥8GB 用 `ASR_HALF=0`（8GB 显存实测可跑）；<8GB 先试 `ASR_HALF=1`，OOM 再降 batch 或退 CPU。
- 中文课保持 `ENABLE_LID=0`（脚本默认），可省下语种识别模型的下载。
- 检查输出目录：`result.jsonl`（每句 `start_ms` / `end_ms` / `text`）与 `asr_srt/<输入文件主名>.16k.srt`，再整理成上表的 `transcript.json`（`[{start,end,text}]`，单位秒）。
- 同一节课多路录像若音轨相同，只转录一路（以教师机位时间轴为准），各课节分目录保存；两路时长不同时先用 `ffprobe` 记下偏移，字幕与配图时间统一以教师机位为准。
- **音轨完整性检查**：转写前先核对转出的 16k wav 秒数（字节数 ÷ 32000 应 ≈ 视频时长）。若教师机位 mp4 音轨尾部损坏（ffmpeg 报 `partial file`，wav 明显短于视频时长），改用**同一时间轴**的课件机位音轨整段转写（两路音轨相同），仍只转一路。
- **禁止切段，必须整段一次跑完**：不得用 ffmpeg 把音频/视频切开分段转写再合并——切点可能把老师一句话切断（甚至改变 VAD 切句），合并还容易漏句或重复。每节课的整段视频/音频一次完整跑 `transcribe.sh`；如果中途被中断，就**从头整段重跑**，不拼接旧的半截输出。

**取帧：必须使用「视频取帧工作台」，由用户手动选帧。** 课堂实录的 PPT 配图不能绕过工作台只按时间抽几张帧就交稿（必然漏 PPT 页）；agent 不得预选、不得跑任何自动抽帧或推荐算法。工作台是技能自带的静态页 + 本地服务：

```bash
# 1) 每节一个课节目录；课件机位视频硬链接为 computer.mp4（省空间，不复制大文件）
mkdir -p "lessons/<节名>"
ln "<课件机位视频.mp4>" "lessons/<节名>/computer.mp4"

# 2) 起本地服务（只监听 127.0.0.1），把 URL 交用户：拖视频逐页取帧（按 Y）、点保存
python3 scripts/pick_server.py --lesson "lessons/<节名>" --port 18765
```

- 服务启动时把视频 remux 成 `+faststart` 的 `video-web.mp4`（纯拷贝，几秒）并探测 fps / 时长；工作台只显示用户在页面上取过的帧（已保存的 `slide-selection.json` 会原样载入供继续编辑），服务本身不做自动抽帧或推荐。
- 幕布区域框选：同一服务的 `/box_selector.html`，把要量的图片放进课节目录后用 `?img=<相对课节目录的路径>` 打开；框出的坐标由用户复制给 agent。
- 端口 18765 / 18766 常被上一会话遗留的 `pick_server` 占着；起服务前先 `ss -ltnp | grep 1876`，必要时 kill 旧进程。多节课用不同端口（18765、18766…）。
- 工作台里放**投屏帧**（课件机位画面）；若课件机位与教师机位时间不同，工作台 `t` 用课件机位时间，并在交给用户的说明里注明换算（例：课件机位比教师机位晚 183 秒 → 教师机位时间 = 工作台时间 + 3:03）。板书帧用教师机位时间，不要混进课件机位的 PPT 工作台。
- 用户在工作台保存后，`slide-selection.json` 会更新（旧清单备份为 `.bak-*`），新帧在 `picks/`。按新清单把 `image` 对应文件转存到 `课件源/<节>/投屏/`（或 `板书/`）并重建教案。清单只来自用户在工作台的保存结果，agent 不得代写或预填。

处理顺序：

1. **先统计讲授时长，再切章**：逐字稿按时间分段统计每段的分钟数与句数（脚本见 `oral-first.md` §1.2）。
   **章节按时间分段切，不按 PPT 页序**；每章的讲解内容 = 该时段内的全部转录。
   讲得久而写得短的段落优先回看；对照该时段的口述和板书，按实际遗漏补写。
2. **逐题核对课堂覆盖**：每道例题回逐字稿确认老师是「完整讲过 / 明确布置成课后作业 / 只提一句 / 完全没提」，
   分别按 `oral-first.md` §1.3 的四档处理。**先搜一遍 `留给你自己|你去看|下去看|不做要求|习题里`**，这是找跳过内容最快的办法。
   命中信号词**不要直接砍**——先分辨是「明确布置作业」还是「根本没提」：前者保留完整双层解答并标 `details.example.is-homework` + `<span class="tag gold">课后作业</span>` + `.hw-note`，后者不写。
   课后作业题必须写解答：学生自学时最需要的就是这类题的完整过程，砍掉等于把最难的部分留给学生自己猜。
3. **先让用户用工作台过目，再读图**：
   工作台起服务后，交用户自己在页面上取帧并保存 `slide-selection.json`。**在用户确认之前，不得以任何方式读取课件机位帧图**：不得派子代理（含低价多模态）读图，不得跑 OCR 批量读帧，也不得自己逐张读图——用户还没过目的帧可能漏页或错页，先读等于白读。用户确认后只读工作台确认过的帧，且**大规模读字优先走 OCR**（`scripts/mineru_ocr.py` 批量 OCR 1280×720 干净帧，读 `manifest.json` 的 `warnings` 再回看原图）。**OCR 有时不准：核对（审计）转录、公式时允许子代理读取用户确认过的原始帧图**。
4. **先做 OCR 路由**（见 `references/mineru-ocr.md`，在用户确认取帧之后）：本课的原始课件 PDF 若在工作区里，直接 `mineru_ocr.py <pdf>` 整份读掉，比读帧准得多；只有帧时，1280×720 课件机位帧批量走 MinerU，板书帧、教师机位斜拍帧、小裁切帧留给视觉子代理。读 `manifest.json` 的 `warnings`，告警页回看原图。
   **OCR 只用来取公式与核对文字，不决定章节结构。**
5. **PPT 页直接进图，不二次读图**：`slide-selection.json` 由用户在工作台取帧并保存后，直接当配图用。图只承担「老师当时指的就是这一页」的凭证作用，**不要把 PPT 图当正文**。
6. **正文以口述为主、PPT 图为证**：按老师讲的顺序写推理链；公式写 LaTeX、构建时由 KaTeX 渲染（见 `references/math.md`）。
   老师板书推的、口头补的中间步骤一律进正文——**课件上只有结论而老师补了过程的，过程是正文，课件页是插图**。
7. **四种来源必须区分**：
   - 与 PPT 页一致 → 不标（默认原文）
   - 老师口述、PPT 上没有 → `<span class="tag orange">课堂补充</span>`，正文写明是口头讲的
   - 黑板板书推演 → `<span class="tag">板书推演</span>`
   - 老师只布置、未展开讲解的课后作业题 → `details.example.is-homework` + `<span class="tag gold">课后作业</span>`
   - **口述内容的加工边界**：基于口述并超越口述——允许并保留模型自己编写的、正确且有利于理解的加厚与衔接（即使与口述字面不符）；仍禁止编造老师没讲过的课堂事实、写错内容或把教案解释冒充老师原话（详见 `oral-first.md` §3）。
8. **板书帧的判定**：某时段 PPT 画面长时间静止、而字幕一直有内容，多半是老师在写板书；从教师机位取该时段帧插图，`data-zoom-group` 用 `board-<序号>`。
9. **每张配图必须可放大**：按 `references/blocks.md` §4.1 写 `.figure.screenshot` + `data-zoom`，figcap 标 `课堂投影 · mm:ss`；构建时加 `--embed-images`。
10. **交付前过自检表**：`oral-first.md` §5 逐项打勾，并附 `课件源/课堂补充出处核对.md`（每条口述内容的时间戳 + 原话）。

- **不为「补齐」而编造老师没讲过的例题/新结论**：本模式下 `pedagogy.md` §3 的「缺例题补 2 道 / 缺反例就补 / 缺图就补」**全部作废**；确实缺的推导用「按课件推导过程还原」显式说明。但模型自己为理解而加的**正确、有助于理解的解释、衔接与严谨化补充**属于允许的加厚，应保留。
- 交互组件可以用老师讲过的内容做可视化，内容须正确；不得冒充老师原话，**不要为了凑「每章一个可操作元素」而硬塞交互**。

### 1. 规划教学结构

读 `references/pedagogy.md`。把教案内容映射为 **5–8 章**，每章固定 7 拍中的 3–5 拍，并给每章确定 `id`、`data-toc`（如 `01 从切线说起`）、`data-short`（≤4 字，用于手机底部导航）。
写内容前先列一张简短的**覆盖矩阵**：源页 → 目标章节 → 知识点／公式／证明／例题／图／应用 → 来源状态（原文、图片还原、课堂补充）。用户要求「教会全部内容」时，逐页核对覆盖矩阵，尤其别漏掉推导页和应用页。
教案缺失的例题、易错点、图、自测题按该文件的补全规则补写，标注为「课堂补充」，不冒充原文。

### 2. 写内容片段

生成一份 `*.cw.html`，**只包含**一个可选 meta 块和若干 `<section class="lesson-section">` 片段：

```bash
python3 scripts/build.py --skeleton /tmp/lesson.cw.html
```

- 实际出稿时，把内容源直接写到工作目录的 `课件源/<课程名>.cw.html`；构建、质检和后续修改都使用这一份文件，不要先写 `/tmp`、交付前再回拷。
- 从骨架起步，或按 `references/blocks.md` 直接写。
- 每个 `<section>` 必须带 `id`、`data-toc`、`data-short`。
- 每道例题按 `references/rigor.md` 写**双层解答**：`.solution` 讲思路，内嵌 `details.rigorous` 给满分过程；两者结论一致。
- **收尾拆成两章，两章都要有打卡按钮**：
  - 倒数第二章收口（`.summary-grid` / `.flow` / `[data-checklist]` / 一句话带走）；
  - 最后一章单独放自测（`[data-cw-quiz]`），`data-toc` 写成「0X 自测：……」、`data-short` 写「自测」，这样目录和底部导航里都有它的入口，可以直接跳到题。
  - 自测章别塞正文；正文留在前面章节，最后一章只做题与看解析。
- meta 为 `<script type="application/json" id="cw-meta">` 内的 JSON，字段见 `references/blocks.md` 首节。
- 页面外壳（topbar / hero 骨架 / 目录 / 页脚 / 底部导航）由 `assets/page.template.html` 生成，不要在片段里重复写。

### 3. 写公式与交互

- 公式一律写 LaTeX，放在 `.math` / `.formula` / `.equation` 里，构建必须带 `--katex`（见 `references/math.md`）。
- **公式必须完整覆盖**：正文、题目、选项、解析、满分解答、表格、结课清单、标题里的数学，全部写进 `.math` / `.formula` 的 LaTeX。不许出现 `1/x`、`x^2`、`sqrt()` 这类纯文本；分式 `\frac`、根号 `\sqrt`、上下限 `\int_{}^{}`。不许出现 `x^2`、`1/x`、`dx/(1+x²)`、`sqrt(…)`、`∫₀^{+∞}` 这类纯文本写法，`check.py` 会 FAIL 并点名行号。
- **不要给行内 `.math` 造滚动条**：`.math` 保持普通行内元素，禁止在 `customStyle` 里写 `.math{display:inline-block;overflow-x:auto}` 之类的规则——KaTeX 右侧约 2px 的出界会被当成溢出，每个行内公式都冒出占满整行的假滚动条（`check.py` FAIL）。放不下的长式改用 `.formula` / `.equation`，它们只在真的溢出（>2px）时才显示滚动条。
- 交互一律声明式，不写业务逻辑 JS：
  - 函数图像 `data-plot`、参数滑块 `data-param`、预设切换 `data-preset`
  - 分步推导用 `ol.steps` 直接展示全部步骤、自测题 `data-cw-quiz`、结课清单 `data-checklist`
  - 章节完成 `data-complete`、全部展开 `data-expand`、例题双轨并排对照 `data-rigor-compare`
- 的确需要额外逻辑时才用 meta 的 `customScript`，且不得引入外链。
- 局部样式只用 `customStyle`，且只用 `var(--token)`，规则见 `references/theme.md`。

### 4. 构建

```bash
python3 scripts/build.py \
  --content "<工作目录>/课件源/<课程名>.cw.html" --out "<工作目录>/课件.html" --katex --embed-images
```

产物为单文件、零外链、可直接双击打开。

### 5. 质检（必做）

```bash
python3 scripts/check.py \
  --file "<工作目录>/课件.html" --content "<工作目录>/课件源/<课程名>.cw.html"
```

- 任何 `FAIL` 必须修复后重跑，直到 `FAIL 0`。
- `WARN` 逐条确认是有意为之；不允许用放宽质检脚本的方式「通过」。
- 报错对照 `references/check.md`。

可选地跑一次机械运行时检查（有 playwright 时）：

```bash
python3 scripts/smoke_test.py --file "<工作目录>/课件.html"
```

它只验证「图像是否渲染、滑块是否重绘、自测/字号是否响应、公式是否出现假滚动条、手机端是否横向溢出、控制台是否报错」，**不评价观感**。

### 6. 交付

用 `present_files` 把 HTML 交给用户，附一句话说明章节数与交互点。**不要描述自己看不到的视觉效果，不要给页面打审美分数**；请用户目视验证并提出修改点。用户反馈后再改 `*.cw.html`、重新构建、重新质检。

### 7. 审计与完善（用户说「审计」时）

读 `references/audit.md`。含义固定为：从**语言可读性**（讲得好不好、是否通俗易懂）与**有据性**（出处核对 + 数学正确性）两个角度审查成品课件，并**直接修改源教案、重建、质检**，使其更易懂；结论只在对话里给，不写报告文件。每份课件单独派一个子代理并行执行（派发方式与模型见 `PREFERENCES.md`），主代理只派发与验收。

## 编写规范

以下是硬性技术约束，`check.py` 会检查其中一部分；出稿前逐条确认。

1. 内容片段里只有 `<section>`：不写 `<!DOCTYPE>`、`<html>`、`<head>`、`<body>`，也不写整段 `<style>` / `<script>` 外壳。
2. 不修改 `assets/theme.css`、`assets/courseware.js`、`assets/page.template.html`、`assets/katex.inline.css`。
3. 不改配色、不加主题变体、不加 `@media print`；配色由 token 锁定。
4. 不引入任何 CDN、外部字体、`<script src>`、`@import`。
5. 不用 `eval`、`new Function`、内联事件属性（如 `onclick=`）。
6. 不硬编码十六进制颜色；局部样式只能用 `var(--...)`。
7. 不删 `data-font-toggle`（字号调节必须保留）。
8. 每章至少一个可操作元素（图 / 滑块 / 折叠例题 / 自测）；纯文字堆叠不合格。课堂实录模式下放宽为「有就更好」，见 `references/oral-first.md` §4。
9. 公式与正文全部使用简体中文叙述。**所有公式都是 LaTeX，写进 `.math` / `.formula` / `.equation`**，由 `build.py --katex` 渲染：分式 `\frac`、根号 `\sqrt`、上下限 `\int_{a}^{b}`、求值竖线 `\Big|_a^b`、中文用 `\text{}`。不写 `1/x`、`x^2`、`sqrt()`、`∫_0^{∞}` 这类纯文本，也不手写 HTML 公式组件。
10. 每道例题必须同时有 `.solution` 与 `details.rigorous`；严格版按 `references/rigor.md` 逐步写依据，不写「显然 / 易得 / 略」。
11. **每一章都要有 `data-complete` 按钮**，包括收口的小结章与最后一章自测；自测必须独立成最后一章（目录才能直达），不要混进小结章。目录与底部导航的完成态标记由构建脚本生成，不手写。
12. 课堂配图必须带 `data-zoom`（可点击放大），构建必须用 `--embed-images` 内联为 base64；不得直接外链图片。
13. **MinerU 的 `full.md` 不许直接当转录稿**：它只做识别不做判断，会静默漏掉被遮挡内容、把 PPT 界面词当正文。必须先看 `manifest.json` 的 `warnings`，告警页回看原图，再补齐「类型 / 图示 / 遮挡」三栏。
14. **行内公式不得设成滚动容器**：`.math` 必须是普通行内元素，不要在 `customStyle` 给 `.math` 加 `overflow-x:auto` / `overflow:hidden` / `display:inline-block`（KaTeX 右侧约 2px 出界会被当成溢出，每个行内公式都冒出占满整行的假滚动条）；长公式放 `.formula` / `.equation`，由主题 CSS 控制「真溢出才显示滚动条」。`check.py` 会 FAIL。

## 组件速查

| 想做什么 | 用什么 |
|----------|--------|
| 普通叙述 / 定理 / 易错提醒 | `.card` / `.card.theorem` / `.callout.warn` |
| 长公式独占一行 | `.formula`，自动横向滚动 |
| 公式 | 容器里写 LaTeX（`\frac` / `\sqrt` / `\int_{}^{}`），见 `math.md` §1 |
| 构建 | 必须加 `--katex`：`build.py … --embed-images --katex` |
| 分步推导 | `ol.steps` |
| 例题先猜后看 | `details.example` + `.solution` + `[data-expand]` |
| 例题的满分书写 | 内嵌 `details.rigorous` + `.rigor-step` / `.rigor-basis` / `.rigor-conclude`，见 `rigor.md` |
| 两种解答并排 | 章节 `example-tools` 里放 `[data-rigor-compare]` |
| 函数图像 / 参数实验 | `[data-plot]` + `input[data-param]` + `[data-preset]` |
| 静示意图 | `.figure` 内手写 `<svg viewBox>` |
| 课堂实拍配图（可点击放大） | `.figure.screenshot` + `<img data-zoom data-zoom-group>`，见 `blocks.md` §4.1 |
| 代码（保留行号/高亮某行） | `pre.code` + `span.cl` + `span.cl.hl`，见 `blocks.md` §4.2 |
| 概念对照 | `.grid-2` / `.mini-card` / `.condition-list` |
| 自测与计分 | `[data-cw-quiz]` + `.quiz-item[data-answer]`（作答自动持久化），**单独成最后一章** |
| 结课清单 | `[data-checklist]` + `[data-check-count]`（计数可在清单外、同卡片内），放倒数第二章 |
| 章节打卡 | `button[data-complete]`，**每章都要有，最后一章也不例外** |

完整骨架与配置字段见 `references/blocks.md`。
