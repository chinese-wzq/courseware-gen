# 设计语言（锁定，不可改）

唯一主题：暖纸色。全部颜色来自 `assets/theme.css` 的 `:root`，任何组件都通过 token 取色。**不要新增主题、不要覆盖 token、不要写死颜色值。**

## 1. 色板

| token | 值 | 用途 |
|-------|-----|------|
| `--paper` | `#f7f4ed` | 页面底色（暖米白） |
| `--card` | `#fffdf8` | 卡片底色 |
| `--ink` | `#173b3f` | 正文墨色、深色块背景、主按钮 |
| `--muted` | `#647477` | 次要文字、元信息 |
| `--line` | `#dedfd5` | 描边、分隔线 |
| `--teal` | `#167c75` | 主强调色：定理、正确反馈、主曲线、目录高亮 |
| `--teal-soft` | `#e4f1eb` | 淡绿底：答案、提示、激活态 |
| `--coral` | `#e76f51` | 次强调色：标题高亮、章号、进度条、标注点 |
| `--coral-soft` | `#fbe9df` | 淡橙底：错误反馈、章号圆底 |
| `--gold` | `#d6a43c` | 提醒、警告 |
| `--blue` | `#5179a5` | 辅助曲线、对照项 |
| `--navy` | `#102f36` | 记忆锚点、得分区深色底 |
| `--surface-2` | `#f3f5ef` | 公式块、示意图底、滑块区 |
| `--surface-3` | `#edf1e9` | 图像画布底 |
| `--surface-1` | `rgba(255,255,255,.55)` | 半透明概念卡底 |

语义固定：**绿 = 正确/定理/结论，橙 = 强调/待办/标注，金 = 提醒，红橙 = 错误**。不要反过来用。

## 2. 排版

- 标题：宋体系 `--serif`（`Songti SC` / `STSong` / Georgia），字距略收紧；`h1` 用 `clamp()`，手机 43px，`h2` 桌面 32px、手机 27px。
- 正文：无衬线 `--sans`（苹方 / 微软雅黑 / system-ui），行高 1.85（手机 1.8）。
- 数学：Times New Roman / STSong，`.math` 为行内、`.formula` 为块级。
- 字号受 `--font-scale` 统一控制（1 / 1.12 / 1.24 三档），所有组件字号都写成 `calc(var(--font-scale) * Npx)`。**新增局部样式时也要这样写**，否则字号按钮会漏掉它。
- 卡片圆角 `--radius:22px`（手机 18px），小控件 12–16px，胶囊 99px。
- 卡片描边 1px `var(--card-border)`，阴影极轻（4px / 18px 模糊），不使用重投影、渐变、发光。
- Hero 深色卡允许 `rotate(1deg)` 的轻微倾斜，手机上取消。

## 3. 页面骨架（模板固定，模型不写）

```
topbar（品牌 + A＋字号按钮 + 细进度条；不做打印按钮）
hero（眉题 / 大标题 / 导语 / 开始按钮 / 元信息 + 深色 Hero 卡）
layout = 左侧目录(210px) + 右侧内容
footer（深色）
bottom-nav（仅手机）
```

Hero 卡默认内容来自 `heroQuote` / `heroNotes`；需要自绘插画时用 meta 的 `heroArt` 直接给完整 HTML（外层 `.hero-art`），这是模型对首屏最大的控制点。

## 4. 允许模型做的事

- 增删章节、调整章节顺序、决定每章 3–6 个块及其排列。
- 写任意正文、公式、表格、手写 SVG、`<details>`、`<button>`。
- 用 `.grid-2` / `.grid-3` / `.graph-grid` / `.summary-grid` 改局部栅格。
- 用 `.u-*` 工具类做间距、对齐、强调色、响应式显隐。
- 通过 `customStyle` 定义**新的布局类**（只允许 `var(--token)`、间距、栅格比例）。
- 通过 `heroArt` 自定义首屏插画。
- 决定每道例题写几步严格过程；`.rigorous` 系列（答题纸式竖线、编号、依据小字、结论行）与导航完成态已固定在本样式表，模型只填内容，不要覆盖。

## 5. 禁止模型做的事

- 改 `:root`、新增 `[data-theme]`、新增 `@media print`。
- 写死 `#RRGGBB`（自定义 SVG 里的主题色除外，见 `blocks.md` 第 4 节）。
- 用 `!important`、`position:fixed`、`@import`、`url(http...)`。
- 引入字体文件、图标库、图表库、公式库。
- 覆盖 `.topbar` / `.toc` / `.bottom-nav` / `.progress-bar` 的定位规则。
- 删除或覆盖 `[data-font-toggle]` 相关结构。
- 给 `.math` 设 `overflow-x:auto` / `overflow:hidden` / `display:inline-block`（会造成每个行内公式出现假滚动条，`check.py` FAIL）；长公式放进 `.formula` / `.equation`。

## 6. `customStyle` 正确示例

```json
"customStyle": ".my-diagram{display:grid;grid-template-columns:1.2fr .8fr;gap:18px}\n.my-diagram svg{max-width:520px;margin:auto}\n@media(max-width:600px){.my-diagram{grid-template-columns:1fr}}"
```

只用 token、尺寸、栅格。颜色一律 `var(--teal)` 等，字号一律 `calc(var(--font-scale) * Npx)`。
