# 质检项与修法

`python3 scripts/check.py --file 课件.html --content lesson.cw.html`
退出码 1 表示存在 FAIL；**必须修到 FAIL 0 才能交付**，不允许改质检脚本来「通过」。

## 检查项一览

| 类别 | 检查 | 失败时的修法 |
|------|------|--------------|
| 文档 | `<html>` / `lang` / `<title>` / viewport | 由模板生成，一般不会错；若报错说明输出文件被手工改过 |
| 离线 | `src`/`href` 指向 `http(s)` 或 `//` | 去掉所有 CDN、外链字体、图片；用手写 SVG 或内联数据 |
| 配图 | 每个 `<img src>` 含内嵌图像数据 | 从内容源文件所在目录核对相对路径，使用 `--embed-images` 重建 |
| 安全 | `@import` / `eval(` / `new Function` / `javascript:` | 删除；`data-plot` 表达式引擎本身不使用 eval |
| 主题 | `@media print` | 本版本不做打印功能，删掉打印样式 |
| 主题 | `data-theme=` 变体 | 本版本锁定单一暖纸色，删掉变体与切换器 |
| 字号 | `data-font-toggle` + `--font-scale` | 不要删顶栏字号按钮；自定义字号规则用 `calc(var(--font-scale) * Npx)` |
| 断点 | 900px / 600px 媒体查询、`safe-area` | 不要覆盖 `theme.css` 的响应式块 |
| 目录 | 章节 id 唯一、目录锚点存在、`bottom-nav` | 每个 `<section>` 补 `id`；不要手写目录 |
| 公式 | 每个公式容器内都有 KaTeX 渲染结果，页面无 `.katex-error` | 按报错行核对 LaTeX，用 `--katex` 重建；大小比较可写 `\lt`、`\gt` |
| 公式 | `overflow-x:auto` | 长公式放进 `.formula` / `.equation` |
| 公式 | 内联 `.math` 被设成滚动/裁切容器（`overflow-x:auto/scroll/hidden`） | 删除该样式规则；`.math` 保持行内元素，长公式改用 `.formula` / `.equation`（否则会出现占满整行的假滚动条） |
| 图像 | `data-plot` 是合法 JSON、含 `fn`、`domain` 合法、括号配对 | 检查中文引号、尾逗号；`domain` 必须为 `[min,max]` 且 max>min。属性写法与 `script[data-plot-config]` 子节点写法都支持 |
| 图像 | 表达式字符集 | 去掉 LaTeX、中文符号、反引号；见 `math.md` 第 5 节 |
| 滑块 | `data-plot` 指向的 `.plot-box` id 存在 | 统一 id，滑块与容器的 `data-plot` / `id` 对齐；子节点写法要求容器带 `id` |
| 预设 | `data-preset` 是合法 JSON | 用英文双引号写 JSON，外层属性用单引号 |
| 布局 | `<summary>` 内没有裸 `<sub>/<sup>` | 题干整体包 `<span class="ex-title">`；`build.py` 会自动补，此警告说明产物没走构建链路 |
| 自测 | 每题有 `data-answer`、选项含该答案、有解析文案 | 补 `data-v` / `data-ok` / `data-no` |
| 例题 | 每道 `details.example` 含 `.solution` 与 `details.rigorous` | 按 `rigor.md` 补写考场标准解答，两层结论保持一致 |
| 例题 | 严格版有 `.rigor-conclude` 结论行 | 结尾补 `<div class="rigor-conclude"><b>答：</b>…</div>` |
| 进度 | `data-complete` 指向真实章节 id | 值与所在 `<section id>` 一致 |
| 进度 | 目录 / 底部导航带 `data-toc-for` / `data-nav-for` | 产物由 `build.py` 生成，重新构建即可；不要手写目录 |
| 进度 | 每章都有 `data-complete`（含最后一章） | 缺按钮的章节补上按钮与 `section-done`；值等于该章 id |
| 进度 | 自测独立成最后一章 | 把 `[data-cw-quiz]` 从小结章里拆出来，单独一个 `<section>`，`data-toc` 写「0X 自测：……」 |
| 进度 | 学习进度分母与可打卡章节数一致 | 删除/新增打卡按钮后重新构建，模板会自动重算分母 |
| 结构 | HTML 标签配对 | 检查 `<div>` / `<section>` / `<details>` / `<span>` 是否闭合；SVG 自闭合标签写 `/>` |
| 逃生舱 | `customStyle` 无 `!important` / `fixed` / 硬编码色 / 外链 | 改用 `var(--token)` 与间距类 |

## 常见 WARN（允许，但要确认）

- `缺少 900px 平板断点`：只在输出被裁剪时出现，正常构建不会。
- `本课没有函数图像` / `没有自测题`：纯文科课件可以接受，但数学类课程建议补上。
- `未声明 lang=zh-CN` / `viewport-fit=cover`：模板已带，出现即说明模板被改动。
- `customStyle 仅用于局部微调`：确认没有借它改主题配色。
- `本课没有折叠例题`：纯概念课可以接受；有例题的课应补齐双层解答。
- `严格解答缺少结论行 / 出现跳步用语`：按 `rigor.md` 补 `.rigor-conclude`，把「显然 / 易得 / 略」展开成可复算的步骤。
- `<summary>` 直接包含 `<sub>/<sup>`：`build.py` 会自动包 `.ex-title`，所以产物里正常不会出现；见到即说明产物不是经 `build.py` 生成的。

## 质检之后

1. `FAIL 0` → 可选跑 `python3 scripts/smoke_test.py --file 课件.html`，确认交互功能真的能跑（机械检查，不涉及观感）。
2. 用 `present_files` 把 HTML 交给用户，只说明章节数、交互点数量、文件路径。
3. 请用户按 `mobile.md` 第 5 节做目视验证。
4. **不要**自行评价视觉效果、不要说「看起来不错」、不要打审美分。
5. 用户提出修改 → 改内容片段 → 重新构建 → 重新质检 → 再次交付。
