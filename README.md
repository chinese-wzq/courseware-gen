# courseware-gen

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-blue.svg)](LICENSE)

把教案、讲义、课件或一节课的回放素材，变成**单文件、可离线打开的交互式教学 HTML**。

- 输出：一个 `.html`，零外链（字体、公式、配图全部内联），双击即可打开；手机端自适应。
- 设计：锁定的暖纸色设计语言 + 声明式交互组件（函数图像、参数滑块、预设切换、分步推导、自测、结课清单、章节打卡）。
- 分工：设计层（CSS）与逻辑层（JS）由技能固定提供，模型只负责结构层——规划章节、选组件、写内容、配置交互数据。
- 两种输入：现成教案（PDF / PPTX / DOCX / Markdown / 纯文本），或课堂实录素材（PPT 帧图 + 板书帧 + 字幕转录）。

## 效果展示

页面顶部：hero 主线卡 + 章节目录（每章带打卡态）+ 课堂投影配图。

![课件页面顶部](docs/preview/01-page-top.png)

正文：公式全部由 KaTeX 渲染，长式独占一行、只在真溢出时横向滚动。

![公式与推导排版](docs/preview/02-formulas.png)

例题双层：易读解析 + 可展开的考场标准解答，配课堂投影实拍图（可点击放大）。

![例题、课堂补充与投影配图](docs/preview/03-example-with-slide.png)

## 安装

把仓库地址发给你自己的 agent，让它把这个技能装上就行：

```
https://github.com/chinese-wzq/courseware-gen
```

例如直接对它说：「把 https://github.com/chinese-wzq/courseware-gen 安装成你的技能」。

## 使用

想要生成教案，直接告诉你的 agent：「使用 courseware-gen 技能，帮我把这几个视频转成教案」。

想要检查生成的教案，告诉你的 agent：「使用 courseware-gen 技能，帮我审查生成的教案」。

## 1. 三条路径的依赖矩阵

| 路径 | 输入 | 需要的额外依赖 |
|---|---|---|
| 纯教案 | PDF / PPTX / DOCX / MD / 文本 | Python 3.9+、Node + npm（`npm ci` 装 KaTeX） |
| 课堂实录 | PPT 帧 + 板书帧 + 字幕 | 上一行全部，另加 `ffmpeg` / `ffprobe`（取帧工作台）、ASR（可选，需 ≥8GB 显存） |
| PPT → PDF | PPTX / PPT / ODP | WPS Office for Linux + `pywpsrpc` + Poppler（**仅 Linux**；Windows 请手动导出 PDF） |

三条路径共用的可选项：`requests`（MinerU OCR）、`playwright`（无头浏览器机械功能检查）。

## 2. 给 agent 的环境自检清单

没有环境检测脚本，按下面逐条查；缺哪条就用「缺了怎么办」里的办法。

| 怎么查 | 缺了怎么办 |
|---|---|
| `python3 -V` | 低于 3.9 就装 3.11+（ASR 环境另需 ≥3.11）；不要用系统自带的旧 Python 硬跑 |
| `node -v && npm -v` | 缺 Node 就装 LTS 版；没有 npm 装不了 KaTeX，公式无法渲染 |
| 技能根执行 `npm ci` | 失败先看 registry / 网络；离线时把别处已有的 `node_modules` 拷进技能根 |
| `python3 -m pip install -r requirements.txt` | 三个依赖都可选：缺 `requests` → MinerU 不可用，退回视觉子代理；缺 `pywpsrpc` → PPT→PDF 不可用；缺 `playwright` → `smoke_test.py` 直接跳过 |
| `ffmpeg -version`、`ffprobe -version` | 缺了取帧工作台无法取帧、ASR 无法转码；此时只能复用现成帧与字幕 |
| `pdfinfo -v`（Poppler） | 缺了 PDF → 逐页图片、PPT→PDF 后处理不可用 |
| `nvidia-smi --query-gpu=name,memory.total --format=csv` | 无 N 卡：ASR 只能跑 CPU（很慢）或直接用现成字幕；显存决定 `ASR_HALF`（见第 3 节） |
| `dbus-run-session` + WPS Office | 缺了 PPT→PDF 不可用；让用户手动把 PPT 导出成 PDF 再继续 |
| MinerU token：`echo $MINERU_TOKEN`，或技能根 / 当前目录的 `.env` | 缺了 MinerU 走不通，退回视觉子代理读图，不阻塞 |

## 3. ASR 配置步骤

课堂实录需要字幕时才配 ASR。环境因机而异，**本仓库不提供安装脚本**，由 agent 按现场环境判断后执行。

1. 取上游代码：`FireRedTeam/FireRedASR2S`（Apache-2.0）。
2. 按运行环境建 venv（Python ≥3.11），走 `pyproject.toml` 那一套（torch 2.10 / transformers 5.1 一类的新版本组合）；AMD / N 卡差异由 agent 现场决定。
3. 下载模型：从 **ModelScope**（如 `xukaituo/FireRedASR2-AED`）或 HuggingFace / 清华源下载。
   **中文课可以跳过语种识别（LID）模型**，能省下约 3.4GB 下载；只下 AED + VAD + 标点模型即可。
4. 按显存定精度：≥8GB 用 `ASR_HALF=0`（8GB 显存实测可跑）；<8GB 先试 `ASR_HALF=1`，OOM 再降 batch 或退 CPU。
5. 写一份**不含个人代理与镜像源**的 `.env.sh`（`FIRERED_HOME` 等环境变量），供 `scripts/transcribe.sh` 使用。
6. 本机已有可用安装时直接复用（设 `FIRERED_HOME` 指过去），不要重新下载 9GB 模型。

## 4. 技能内的 `scripts/transcribe.sh`

转写脚本已随技能提供，参数与实测通过的版本一致：

```bash
export FIRERED_HOME="<FireRedASR2S 代码与模型所在目录>"
ASR_HALF=0 bash scripts/transcribe.sh "<视频或音频>" "<输出目录>"
```

- 必需环境变量：`FIRERED_HOME`。可选：`FIRERED_CLI`、各模型目录（`ASR_MODEL_DIR` / `VAD_MODEL_DIR` / `LID_MODEL_DIR` / `PUNC_MODEL_DIR`）、`FIRERED_WORK_DIR`、`ASR_HALF`、`ENABLE_LID`、`LID_GPU`。
- 固化的推理参数：`beam_size 3`、`speech_threshold 0.5`、VAD 帧参数一整套、`--asr_batch_size 1`、`--punc_batch_size 8`、`ENABLE_LID=0`。不要随手「优化」这些值。
- 输出：`result.jsonl`（每句 `start_ms` / `end_ms` / `text`）与 `asr_srt/<输入主名>.16k.srt`，再整理成 `transcript.json`（`[{start,end,text}]`，单位秒）。
- **整段一次跑完，禁止切段**：不得用 ffmpeg 把音频/视频切开分段转写再合并——切点可能把老师一句话切断（甚至改变 VAD 切句），合并还容易漏句或重复。**中途中断就从头整段重跑**，不拼接旧的半截输出。

## 5. 快速开始

```bash
# 1) 构建单文件 HTML（公式渲染 + 配图内联）
python3 scripts/build.py --content "课件源/<课程名>.cw.html" --out "课件.html" --katex --embed-images

# 2) 静态质检，必须 FAIL 0
python3 scripts/check.py --file "课件.html" --content "课件源/<课程名>.cw.html"

# 3) 可选：无头浏览器机械功能检查（有 playwright 时）
python3 scripts/smoke_test.py --file "课件.html"
```

课堂实录的取帧工作台（静态页 + 本地服务，只监听 127.0.0.1）：

```bash
python3 scripts/pick_server.py --lesson "lessons/<节名>" --port 18765
# 浏览器打开 http://127.0.0.1:18765/videopick.html
# 幕布框选页 http://127.0.0.1:18765/box_selector.html?img=<相对课节目录的图片路径>
```

工作台里拖视频、按 `Y` 取帧、方向键逐帧、空格播放/暂停，点保存写出 `slide-selection.json`；课节目录里已有的清单会原样载入并预勾。

## 6. 目录结构

```
SKILL.md                     主流程（agent 入口）
PREFERENCES.example.md       个人偏好模板；复制成 PREFERENCES.md（不入库）后按需改
references/                  按需加载的附件（10 篇：pedagogy / oral-first / rigor / blocks /
                             math / mobile / theme / check / mineru-ocr / visual-transcription）
scripts/
  build.py  check.py         构建单文件 HTML / 静态质检
  smoke_test.py              可选：无头浏览器机械功能检查
  extract_source.py          PDF/PPTX/DOCX 抽文本大纲
  ppt_to_pdf.py              PPT → PDF（WPS 原生，仅 Linux）
  pdf_to_images.py           PDF → 逐页图片 + 清单 + 子代理提示词
  mineru_ocr.py              干净源批量 OCR（需 MinerU token）
  pick_server.py             取帧工作台本地服务
  transcribe.sh              ASR 转写（需 FIRERED_HOME）
  katex_render.mjs           LaTeX → KaTeX HTML（依赖技能本地 node_modules）
  gen_katex_css.py           重新生成内联字体的 KaTeX CSS（一般不用跑）
assets/
  theme.css  courseware.js  page.template.html  katex.inline.css   锁定产物，不要改
  videopick.html  box_selector.html                              工作台与框选页
templates/sample.cw.html     完整范例
docs/preview/                README 的效果展示截图
tests/                       回归测试（python3 -m unittest discover -s tests -v）
```

## 7. 第三方许可

| 组件 | 许可 | 说明 |
|---|---|---|
| KaTeX | MIT（Khan Academy） | 通过 npm 安装，CSS 已内联进 `assets/katex.inline.css` |
| pywpsrpc | MIT | 仅 Linux，PPT → PDF 用 |
| FireRedASR2S | Apache-2.0 | 需另行安装，模型不随本仓库分发 |
| WPS Office | 专有，**不可再分发** | `ppt_to_pdf.py` 依赖本机已装的 WPS；本仓库不含其任何文件 |
| MinerU | 第三方在线服务 | 需要 token，本仓库只调用其 API |

本项目自身代码与资产为原创，采用 **MITNC-1.0**（见 `LICENSE`）。注意：MITNC-1.0 是 source-available 许可，**不是 OSI 认可的开源许可**。

## 8. 已知限制

- `ppt_to_pdf.py` 整条链路仅 Linux（`dbus-run-session`、Qt xcb、WPS RPC）；Windows 请手动导出 PDF。
- ASR 的 8GB 显存是实测下限；低于 8GB 没有实测数据，只能先试 `ASR_HALF=1`，OOM 再降 batch 或退 CPU。
- MinerU 需要 `MINERU_TOKEN`（环境变量、`.env` 或旧位置 `~/.workbuddy/mineru_token`）；没有 token 时退回视觉子代理读图。
- 幕布框选页只出坐标，坐标需要人工复制给 agent，没有自动消费方。
- 取帧工作台没有算法推荐，帧全靠用户在视频里按 `Y` 选。
