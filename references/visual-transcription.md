# 低价多模态子代理视觉转录契约

> **适用范围**：本文件的「子代理读图」可用于**现成教案 / PDF / PPTX / DOCX 输入**的文档转录路径；在课堂实录模式（回放素材：PPT 帧 + 板书帧 + 字幕）下，**核对（审计）阶段也允许子代理读取用户确认过的原始帧图**复核 OCR 与公式。无论哪种路径，都必须先让用户用「视频取帧工作台」看一遍、核对 / 校准并保存 `slide-selection.json`，用户确认前不得大规模读取课件机位帧图，也不得批量 OCR 或自己逐张读图；确认后大规模读字**优先走 OCR**（`mineru_ocr.py`）。门禁的完整理由与边界见 `SKILL.md` §0b「处理顺序」第 3 条。

## 0. 先跑 MinerU，再谈子代理

**MinerU 能读的页不要交给子代理。** 先按 `references/mineru-ocr.md` §1 路由：

- 原始 PDF / PPTX → `mineru_ocr.py` 整份读掉（9 页 24 秒，出版级 LaTeX）；
- 1280×720 干净帧 → `mineru_ocr.py` 批量读掉（20 张 36 秒）；
- 只有 370px 裁切、教师机位斜拍、投影遮挡、黑板手写，才进下面的子代理流程。

子代理的定位从「全量转录员」变成「疑难页复核员」：只读 MinerU 报 `warnings` 的页，加上 MinerU 读不动的帧。

## 1. 何时使用

出现以下任一信号时，**在流程最开始就整体委派一次子代理**，不要让主模型逐页读图：

- `extract_source.py` 提示 PPTX 含大量图片对象；
- 文本大纲中公式、题设、证明过程明显缺失；
- 用户要求「教会课件里的全部内容」；
- 源文件是扫描版 PDF 或公式以图片保存的 PPT/PPTX。

**前置条件**：先按第 0 节跑过 MinerU，或确认 MinerU 不适用（无 token、无干净源）。

纯文字教案、Markdown、可选中文本的 DOCX 不需要此流程。

## 2. 模型指定

**先问用户用哪个模型。** 用户偏好写在技能根的 `PREFERENCES.md`；没有该文件时，询问用户并推荐一个经济型多模态模型（示例见 `PREFERENCES.example.md`），选定后写入 `PREFERENCES.md`，之后按它派发。

模型**只由主模型在调用 `Agent` 工具时显式指定**；脚本与 `manifest.json` 都不含模型字段，也不存在自动选择或自动回退。

若选定的模型在当前会话不可用，停止派发并向用户报告，不自动切换模型，也不降级为主模型逐页读图。

## 3. 一句话流程

```text
PPTX ──ppt_to_pdf.py──▶ PDF ─┬─▶ mineru_ocr.py ──▶ full.md（干净源全量，带告警）
                              │                        │
                              └─▶ pdf_to_images.py ──▶ │
                                                       ▼
                                    子代理只补读告警页 + 疑难帧
                                                       │
                                                       ▼
                                            结构化 Markdown 转录稿
                                                       │
                                                       ▼
                                  主模型读转录稿 + 文本大纲 → 覆盖矩阵 → 写教案
```

`ppt_to_pdf.py` 是唯一渲染入口，见第 4 节。

## 4. 两条一键脚本

```bash
python3 scripts/ppt_to_pdf.py \
  "<源 PPTX>" --out /tmp/cw-visual/source.pdf --force

python3 scripts/pdf_to_images.py \
  /tmp/cw-visual/source.pdf \
  --outdir /tmp/cw-visual/images \
  --manifest /tmp/cw-visual/manifest.json \
  --prompt /tmp/cw-visual/subagent_prompt.md \
  --transcript "<工作目录>/课件源/<课程名>_视觉转录.md" \
  --force
```

`pdf_to_images.py` 同时生成：

- 逐页图片 `slide-01.jpg` 等；
- `manifest.json`：页号、图片绝对路径、尺寸、转录输出路径；
- `contact-sheet.jpg`：整份课件的缩略总览；
- `subagent_prompt.md`：给子代理的完整转录指令。

**两条脚本都是纯本地文件操作，不调用任何模型，也不派发子代理。** 子代理只能由主模型调用 `Agent` 工具派出；`manifest.json` 与 `subagent_prompt.md` 是主模型写进子代理提示词、由子代理自己去读的交接文件，不是自动执行器。

若源文件已经是 PDF，跳过第一条命令。

**渲染层只有一条路径**：`ppt_to_pdf.py` 通过 pywpsrpc 调本机 WPS 演示（`wpp`）原生另存为 PDF。隔离 HOME、多组件模式 `prome_independ`、Qt xcb、`XDG_*` 变量与 `dbus-run-session` 都由脚本内置，不需要手工搭环境，也不接受 `--backend` 参数。依赖为 WPS Office for Linux、pywpsrpc 与 Poppler。WPS 导出失败即停止并报告具体错误，不切换 LibreOffice、不做任何后端兜底。

## 5. 子代理派发契约

主模型在开局派出**一个**子代理，建议参数：

- `subagent_type="general-purpose"`：需要执行脚本、读取图片、写文件；
- `model`：按 `PREFERENCES.md` 的指定显式给出，不设回退；
- `mode="acceptEdits"`：允许写出转录 Markdown；
- `max_turns` 留足逐页读图的余量，建议 20–40。

子代理提示词要自包含，至少写明：

1. 源 PPTX / PDF 的绝对路径；
2. 两条脚本的路径与输出目录；
3. 先运行转换脚本，再读取 `subagent_prompt.md` 和 `manifest.json`；
4. 用图像读取能力打开清单中的**每一张**图片，不允许跳页或凭文件名猜测；
5. 把结构化 Markdown 写到 `transcript_md` 指定路径；
6. 返回输出路径、已读页数、无法辨认页、疑似公式缺失页；
7. 禁止做教学设计、补例题、写 HTML、总结规律。

最省事的做法：让子代理直接按生成的 `subagent_prompt.md` 执行；主模型只补一句「严格按该提示词操作并返回完成报告」。

## 6. Markdown 转录规格

每页固定一节：

```markdown
## 第 N 页
- 标题：
- 正文：
- 公式：
  - `$\kappa = \left|\dfrac{\mathrm{d}\theta}{\mathrm{d}s}\right|$`
- 图示 / 表格：
- 例题与解答：
- 备注：
- 无法辨认：
```

硬性要求：

- 页面顺序与 PDF 完全一致；空白页、目录页、致谢页也保留；
- 公式写 **LaTeX**（与教案同一套写法，构建时由 KaTeX 渲染，见 `math.md`）：分式 `\frac`、根号 `\sqrt`、上下限 `\int_{a}^{b}`。不要用 `1/x`、`x^2`、`sqrt()` 这类纯文本，也不要写 Unicode 拼凑的 `∫₀^{+∞}`；
- 看不清写 `[无法辨认：原因与位置]`，不猜测；
- 确需从同页上下文恢复时写 `[按上下文还原：...]`；
- 不添加「课堂补充」，不纠错、不合并、不教学化；
- 文末写「覆盖核对」：已读页数、无法辨认页、疑似公式缺失页。

## 7. 主模型接手后的职责

1. 读取子代理返回的 Markdown 与 `extract_source.py` 的文本大纲。
2. 建立覆盖矩阵：源页 → 目标章节 → 知识点／公式／证明／例题／图／应用 → 来源状态。
3. 对转录稿中标记「无法辨认」「按上下文还原」的页面，主模型再用图像读取能力抽查高清页；其余页面不再逐页读图。
4. 由主模型完成教学结构、公式 HTML 化、双层例题、交互设计与质量检查。
5. 子代理转录稿作为中间资料保留在 `课件源/`，不直接交付，也不充当教案。

## 8. 失败处理

| 情况 | 处理 |
|------|------|
| 选定的模型不可用 | 停止派发并报告，不自动切换模型 |
| WPS RPC 导出失败 | 停止并报告具体错误，不切换渲染后端 |
| 子代理无法执行脚本 | 主模型先跑两条脚本，再重新派子代理只读图转录 |
| 子代理漏页 | 对照 manifest 的 `image_count` 与 Markdown 页数；缺页则让它补读指定页 |
| 图片公式大面积无法辨认 | 提高 `--dpi` 到 200 或改用 `--format png`，重跑后再转录 |
| 子代理擅自补写教学内容 | 丢弃该部分，只保留逐页转录内容；必要时重派 |

## 9. 边界

- 子代理只做机械转换与视觉转录，专业判断仍由主模型负责；
- 不把转录 Markdown 直接当成最终教案；
- 不让子代理修改 `assets/theme.css`、`assets/courseware.js`、`assets/page.template.html`；
- 不为追求速度跳过覆盖矩阵与最终机械质检。

## 10. 渲染后端调研记录（历史资料）

本节是选型调研记录，**不是可执行流程**。当前实现见第 4 节。

先区分两个问题：**渲染保真**决定图片里有没有丢字、错字、错公式；**转录/OCR**决定能否把已有像素正确读出来。若第一层把 WMF/EMF 公式对象或特殊字体渲染错了，后面换任何 OCR 都恢复不了原文。

### 10.1 源课件体检

- 读 `docProps/app.xml` 的 `Application` 字段，不要凭外观猜是否由 WPS 生成；
- 统计 `ppt/media/` 中 WMF、EMF、图片对象数量；大量 WMF/EMF 往往意味着旧式公式或矢量对象；
- 检查是否嵌入字体；未嵌入字体时，任何非原生渲染器都可能发生字体替换；
- 当前统一走 WPS 原生渲染，不再按来源在多个后端之间切换；体检只用于判断公式是否正确渲染。

### 10.2 曾评估的渲染后端

| 项目 | 性质 | 优势 | 限制 |
|------|------|------|------|
| `pywpsrpc` | MIT 的 WPS Linux RPC 绑定 | **当前唯一渲染实现**；`ppt_to_pdf.py` 用它调 WPS 演示原生另存为 PDF | 依赖 WPS Office for Linux、Qt、桌面环境；WPS 本体是专有软件，商用需核对其授权；命令行 `wpp --headless` 不可用，必须走 RPC |
| `headless-wps` | Docker 镜像 | 把 WPS Linux 放进 headless 容器，配合 `pywpsrpc` | 需自行准备 WPS 安装包并核对授权 |
| ONLYOFFICE Document Builder | 开源 Office/PDF SDK | OOXML 原生，官方宣称高保真转换 | 需单独安装 `documentbuilder`；用户本机实测本课件转换效果差，已排除 |
| LibreOffice | 开源办公套件 | 旧默认，已弃用 | 复杂 Office 对象、WMF/EMF 公式、缺字体时可能版式偏移 |

官方资料：`https://github.com/timxx/pywpsrpc`、`https://github.com/akkuman/headless-wps`、`https://api.onlyoffice.com/docs/document-builder/get-started/overview`。

### 10.3 可替代的文档/公式解析器

| 项目 | 输入与输出 | 适合 | 注意 |
|------|------------|------|------|
| MinerU | PDF、图片、PPT/PPTX、DOCX 等 → Markdown/JSON/HTML/LaTeX | 版面、表格、公式、扫描 PDF | PPT/PPTX 目前走本地 `flash` 原生解析；公式密集型幻灯片宜先转 PDF 再用更高 OCR 档；CPU 可跑，高精度档更吃内存/显存 |
| Docling | PDF/PPTX/图片等 → Markdown/JSON/DocTags | 版面、阅读顺序、公式、表格、本地执行、MCP | MIT；公式输出需再适配本技能的手写 HTML 规范 |
| Marker | PDF/图片/PPTX/DOCX → Markdown/JSON/HTML | 公式与行内数学转 LaTeX，平衡/快速两档，可选 LLM 增强 | 代码 Apache-2.0、模型权重 OpenRAIL-M；依赖 Surya/VLM，输出 LaTeX 与本技能公式规范冲突，须二次转换 |
| Nougat / pix2tex | 学术 PDF 或单块公式图 → LaTeX | 公式专项 | 不适合整份逐页教学课件的结构化转录；LaTeX 仍需转换 |

官方资料：`https://github.com/opendatalab/MinerU`、`https://github.com/docling-project/docling`、`https://github.com/datalab-to/marker`。

### 10.4 当前实现

1. **渲染层只有 WPS 原生一条路径**：`ppt_to_pdf.py` → PDF。
2. **OCR 层先 MinerU 再子代理**：`mineru_ocr.py` 读 PDF / 干净帧 → 经济型多模态子代理只补读告警页与疑难帧。详见 `references/mineru-ocr.md`。
3. 已用 0207 曲率课件端到端验证：WPS 导出 13 页 PDF、13 张 150dpi 图片、13/13 页转录。
4. LibreOffice 已弃用，不设后端兜底；WPS 导出失败时停止并报告，由用户决定下一步。

### 10.5 MinerU A/B 实测（已定稿）

用真实课堂素材对 MinerU 精准解析 API（`model_version=vlm`）做了四类样本实测：

| 输入 | 结果 |
|------|------|
| 1280×720 课件机位干净帧（20 张） | 36 秒全部完成，LaTeX 近乎完美（`\frac{\mathrm{d}y}{\mathrm{d}x}`、`y\|_{x=0}`、`\boxed{}` 全对） |
| 原始课件 PDF（9 页） | 24 秒，出版级，含 `\because`、`\Rightarrow`、`\begin{array}` |
| 370px 小裁切帧 | **流畅地编错**：两条式子被粘成一条，解题过程凭空生成 `e^{-\int_{-\infty}^{+\infty}dx}` |
| 投影仪遮挡的幕布帧 | 被挡掉的那段公式直接消失，只剩尾巴，不报错 |
| 黑板手写 | `Γ(s+1)`→`Γ(41)`，`Γ(n+1)=nΓ(n)`→`Γ(n-1)=nΓ(n)`，时间戳被当正文 |

结论：**干净源走 MinerU（快一到两个数量级、公式更准），疑难页仍归子代理**。MinerU 的致命失败模式是「不报错地漏内容」，因此 `mineru_ocr.py` 内置 `gap_report()`：读 `content_list.json` 的 bbox，找同一行 >180 的横向空隙，实测精准命中投影仪遮挡位置。告警页必须回看原图。
