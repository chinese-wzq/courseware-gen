# 公式规范：KaTeX（唯一路径）

本技能**所有数学公式都是 LaTeX 源码，由 `build.py --katex` 在构建期用 KaTeX 渲染成静态 HTML**，产出仍是零依赖的单文件：CSS 与字体已内联，打开即显示，不跑 JS。

公式只通过 KaTeX 渲染。

## 0. 三种容器

| 场景 | 写法 |
|------|------|
| 行内短式 | `<span class="math">\frac{1}{x}</span>`（普通行内元素，永不滚动；长式别放这里） |
| 独占一行的推导 | `<div class="formula">\int_0^{+\infty} f(x)\,\mathrm{d}x</div>` |
| 左对齐的长推导 | `<div class="equation">...</div>` |

容器里**只写 LaTeX**，不要再嵌 HTML 标签（`<sup>`、`<b>` 都不行；加粗用 `\mathbf{}`）。

中文说明用 `\text{}`：

```html
<div class="formula">x\to 2^{+}:\ \sqrt{x-2}\cdot f(x)\to\frac{1}{\sqrt{2}}\quad\text{（瑕点 }1/2\text{ 阶，收敛）}</div>
```

## 1. 常用语法

| 需求 | LaTeX |
|------|-------|
| 分式 | `\frac{分子}{分母}`，长式用 `\dfrac` |
| 根号 / n 次根 | `\sqrt{x}` / `\sqrt[n]{x}` |
| 积分带上下限 | `\int_{0}^{+\infty}`、`\iint_D`、`\oint_C` |
| 求值竖线 | `\Big|_{0}^{+\infty}` |
| 求和 / 连乘 | `\sum_{k=1}^{n}`、`\prod_{k=1}^{n}` |
| 极限 | `\lim_{x\to 0}` |
| 上下标 | `x^{2}`、`a_{n+1}`，多字符必须加大括号 |
| 正体函数 | `\sin \cos \tan \cot \sec \ln \lg \arctan \exp` |
| 微分符号 | `\mathrm{d}x`（正体） |
| 希腊字母 | `\pi \theta \varepsilon \lambda \varphi \xi` |
| 关系 | `\le \ge \ne \approx \equiv \ll \gg \in \subset \Rightarrow \Longleftrightarrow` |
| 间距 | `\ ` 小空格、`\,` 细空格、`\quad` 一个字、`\qquad` 两个字 |
| 文本中的中文 | `\text{收敛}` |

**斜杠分式不许写**：`1/x`、`dx/(1+x^2)` 一律 `\frac`。纯常数比 `\pi/2` 在行内也写成 `\frac{\pi}{2}`（KaTeX 会自动按行内尺寸缩放，不会撑高行距）。

**中文标点**放在 `\text{}` 里；`（`、`）`、`，`、`：` 直接写在 `\text` 内即可。

## 2. 构建

```bash
python3 scripts/build.py --content x.cw.html --out x.html --embed-images --katex
```

- `--katex` 调用 `scripts/katex_render.mjs`（Node + KaTeX）批量渲染，并注入 `assets/katex.inline.css`（含 base64 字体，约 360 KB）。
- 依赖 Node 环境与 `katex` 包；升级 KaTeX 后重跑 `scripts/gen_katex_css.py` 重新生成内联 CSS。

## 3. 常见问题

- **页面出现 `\frac` 字样** → 该容器没被渲染：检查是否漏了 `--katex`，或 class 不在 `math/formula/equation` 之列。
- **公式挤在行内撑高行距** → 长式挪到 `.formula`；`.math` 只放短式。
- **中文不显示或字体怪** → 中文必须包在 `\text{}` 里。
- **上下标粘连** → 多字符上下标用 `{}`：`x^{p-1}`，不要写 `x^p-1`。
- **手机端公式横向溢出** → `.formula` / `.equation` 自带横滑，只有真的溢出（>2px）才加 `is-scroll`：显示细滚动条并右缘渐隐，滑到底渐隐消失。**不要用缩字号换取放得下**。
- **行内公式出现占满整行的滚动条** → 一定是给 `.math` 设了 `overflow-x:auto` / `inline-block`。KaTeX 右侧约 2px 的出界会被当成溢出，每个行内公式都会冒出假滚动条；删除该规则即可，`.math` 必须保持普通行内元素。`check.py` 会 FAIL；长公式改用 `.formula`。

## 4. 字号与观感（v2.0.1 起固化）

KaTeX 的 `.katex` 基准是 `1.21em`，所以**最终视觉字号 = 容器字号 × 1.21**：

| 位置 | 容器字号 | 实际公式字号 |
|---|---|---|
| `.formula` / `.equation`（桌面） | 19px | 23px |
| `.formula` / `.equation`（≤760px） | 18px | 21.8px |
| `.math`（行内） | 1.1em → `.katex` 1.04em | 约正文 1.14 倍 |

- 手机端**不再下调**公式字号；放不下就横滑。字号档位 `A＋` 会同步放大公式。
- `.katex` 带 `-webkit-text-stroke:.15px currentColor`：Computer Modern 在 16–20px 时笔画过细，这道发丝描边让墨量 +14%，小号上下限尤其受用。
- 长公式靠 `width:max-content;min-width:100%;margin-inline:auto` 保证**居中不被裁左**——只给容器 `overflow-x:auto` 而内容 `text-align:center` 时，左侧溢出部分无法滑到。

### 评价竖线
优先写 `\left. … \right|_{a}^{b}`，让竖线随分式高度自动伸缩。
