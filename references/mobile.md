# 手机端规则

响应式写在 `assets/theme.css` 里，模型不需要每次重写。下面说明**已经自动发生的事**和**模型必须配合的事**。视觉验证交给用户，模型只做机械检查。

## 1. 三档布局（已自动）

| 宽度 | 目录形态 | 栏数 | Hero |
|------|----------|------|------|
| > 900px | 左侧 210px 固定目录（sticky） | 侧栏 + 内容 | 左右两栏 |
| 600–900px | 目录变成可横向滑动的胶囊条 | 单列 | 上下堆叠，示意图限宽 600px |
| ≤ 600px | 左目录隐藏，出现**底部导航**（章节多时可横向滑动） | 全部单列 | 标题 43px，卡片 18px 圆角 |

底部导航**列出全部章节**（不再截断成 5 格）：一屏放得下就均分宽度，放不下就横向滑动，右缘有渐隐提示，当前章节会自动滚到中间；并带 `env(safe-area-inset-bottom)` 与 `viewport-fit=cover`。章节 ≤ 5 时外观与以前一致。

## 2. 模型必须配合的写法

- 长公式一律放进 `.formula` / `.equation`（自带 `overflow-x:auto`）。**不要**把长式子塞进 `<span class="math">`，它 `white-space:nowrap` 会撑破页面。
- **不要**给 `.math` 加 `overflow-x:auto` / `overflow:hidden`，也不要改成 `inline-block` 来「防溢出」：KaTeX 右侧约 2px 出界会被浏览器当成溢出，每个行内公式都出现占满整行的假滚动条。`.math` 保持普通行内元素，只有 `.formula` / `.equation` 负责横向滚动。
- 手写 SVG 一律写 `viewBox="0 0 W H"`，**不要**写固定 `width="720"`；CSS 已给 `max-width:100%`。
- `[data-plot]` 生成的图像本身就是 SVG + viewBox，天然自适应，无需额外处理。
- 表格用 `.table-wrap` 包住（内部 `min-width:480px`，外层滚动）。
- 多列布局只用 `.grid-2` / `.grid-3` / `.graph-grid` / `.condition-list` / `.flow` / `.summary-grid`，它们都在 600px 断点降为单列。**不要**自己写 `grid-template-columns:1fr 1fr` 而不加媒体查询。
- 可点击元素（按钮、chip、选项、summary）CSS 已保证手机 `min-height:44px`；自定义按钮请复用 `.text-btn` / `.chip` / `.quiz-option` / `.primary` / `.secondary` 类。
- 不要用 `:hover` 作为唯一反馈；CSS 已为触屏补 `:active` 态。
- 不要用 `position:fixed` 自定义悬浮层（`customStyle` 里被禁止）。
- 不要写 `overflow:hidden` 到自定义容器来「解决」溢出，那会裁掉数学公式。

## 3. 字号调节（唯一保留的显示控制）

- 顶栏 `A＋` 按钮循环 1 → 1.12 → 1.24 → 1，写入 localStorage。
- 所有组件字号都写成 `calc(var(--font-scale) * Npx)`；在 `customStyle` 里新增带字号的规则时也必须用这个写法，否则该处不会跟随缩放。
- 不要覆盖或删除 `[data-font-toggle]`。

## 4. 机械检查项（`check.py` 覆盖）

- viewport 含 `width=device-width` 且 `viewport-fit=cover`
- 存在 `@media(max-width:900px)` 与 `@media(max-width:600px)`
- 底部导航存在，且 `env(safe-area-inset-bottom)` 未被删
- 无 `@media print`、无主题变体、无外部资源
- 无 LaTeX 残留、无未闭合标签
- 图像配置、滑块绑定、自测题答案均有效
- 例题双层解答齐全、严格版有结论行
- 目录与底部导航的完成态标记、进度分母与可打卡章节数一致
- 无头浏览器检查：对照模式下 375px 视口仍无横向溢出

## 5. 交给用户目视验证的清单

质检通过后，把 HTML 交给用户，请对方确认以下几点（模型不自行判断）：

- 手机上是否出现整页横向滚动
- 底部导航是否遮挡最后一块内容
- 长公式能否横向滑动且不被裁切
- 滑块拖动是否跟手、图像是否随之变化
- 字号三档切换后公式与卡片是否仍然协调
- 展开「考场标准解答」后，编号步骤、依据小字与公式是否仍清晰；并排对照在桌面左右、手机上下是否符合预期
- 标记本节已学完后，底部导航对应章节是否变色并显示 ✓；自测章节下方是否确实没有打卡按钮
- 深色 Hero 卡在小屏上的文字是否完整

用户反馈后：改 `*.cw.html` → 重新 `build.py` → 重新 `check.py` → 再次交付。
