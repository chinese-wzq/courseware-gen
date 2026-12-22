# 组件骨架库

所有片段都写在 `*.cw.html` 的 `<section>` 里。外壳、目录、页脚、字号按钮由构建脚本自动生成，不要重复写。

---

## 0. cw-meta（内容片段开头，可选但强烈建议）

```html
<script type="application/json" id="cw-meta">
{
  "title": "函数的性态研究 · 交互课件",
  "brand": "微积分 · 02.06",
  "brandMark": "f",
  "eyebrow": "Interactive Lesson · 一元函数微分学",
  "h1": "看导数，<em>读懂</em>整条曲线",
  "lead": "从一阶导数的符号读出升降，从二阶导数读出弯曲。本课把判别法、极值与最值串成一条可操作的路线。",
  "heroMeta": ["6 个章节", "3 个交互实验", "约 25 分钟"],
  "heroQuote": "导数的符号，是曲线形状的密码。",
  "heroNotes": [["01", "一阶导数定升降"], ["02", "二阶导数定弯曲"]],
  "footerTitle": "第二章 · 一元函数微分学",
  "footerText": "依据课程课件整理 · 含交互图像、完整例题与即时练习",
  "footerNote": "单文件离线课件",
  "progressKey": "cw-monotonic-2026"
}
</script>
```

| 字段 | 说明 |
|------|------|
| `title` | 浏览器标题 |
| `brand` / `brandMark` | 顶栏品牌文字 / 深色方标里的斜体字母 |
| `eyebrow` / `h1` / `lead` | Hero 区眉题、大标题（允许 `<em>` 高亮）、导语 |
| `heroMeta` | 数组，渲染为一行元信息；也可直接给 HTML 字符串 |
| `heroQuote` / `heroNotes` | 默认深色 Hero 卡内容；`heroNotes` 为 `[[编号, 文字], ...]` |
| `heroArt` | **可选**，直接给一段完整 HTML（含 `.hero-art` 容器）覆盖默认 Hero 卡。想画自定义 SVG 时用这个，控制力最大 |
| `footerTitle` / `footerText` / `footerNote` | 页脚三行文字 |
| `progressKey` | localStorage 键，不同课程用不同值，避免进度串台 |
| `customStyle` / `customScript` | 逃生舱，见第 12 节；字符串内不得出现换行以外的未转义字符 |

---

## 1. 章节骨架（每个 section 必备）

```html
<section class="lesson-section" id="mono" data-toc="01 单调性的判别法" data-short="升降">
  <div class="section-head">
    <div class="section-no">01</div>
    <div>
      <div class="section-kicker">WHY IT MATTERS</div>
      <h2>导数符号如何决定升降</h2>
      <p>一句话说明这一讲要解决的问题。</p>
    </div>
  </div>

  <!-- 这里放 3–6 个组件块 -->

  <button class="secondary complete-btn" type="button" data-complete="mono">标记本节已学完</button>
  <div class="section-done" data-done-for="mono"></div>
</section>
```

- `id` 唯一，且 `data-complete` 的值必须与之一致。
- `data-toc` 前缀数字会自动拆成目录里的序号；`data-short` 用于手机底部导航，≤4 字。
- 超过 5 章时底部导航**不截断**：全部章节按顺序排列，手机端一行放不下就**横向滑动**（右侧有渐隐提示，当前章节自动滚到中间）。
- **每一章都要这个按钮**，包括收口的小结章和最后一章自测。漏掉按钮的章节在目录里永远标不成完成态，进度分母也会对不上（质检会 FAIL）。

---

## 2. 文本卡片与语义变体

```html
<div class="card">
  <h3>先观察，再下结论</h3>
  <p>普通叙述。行内数学写作 <span class="math">f′(x)&gt;0</span>。</p>
  <p class="small muted">小字补充说明。</p>
</div>

<div class="card theorem">
  <span class="theorem-tag">定理 6.1</span>
  <h3>单调性的判别法</h3>
  <p>条件与结论写在这里，公式独占一行。</p>
  <div class="formula">f(x₂) − f(x₁) = f′(ξ)(x₂ − x₁) ≥ 0</div>
</div>

<div class="callout tip"><b>读符号：</b>绿色提示，用于理解要点。</div>
<div class="callout warn"><b>别踩坑：</b>黄色提醒，用于常见错误。</div>
<div class="callout danger"><b>反例：</b>红色提醒，用于结论失效的情形。</div>

<div class="memory">
  <div class="memory-icon">∫</div>
  <div><b>记忆锚点</b><p>一句话记住本课最关键的判断链条。</p></div>
</div>

<div class="card">
  <span class="tag">课堂补充</span><span class="tag orange">PPT 外内容</span>
  <h3>补充材料</h3>
  <p>用 tag 标注内容来源，与原文区分。</p>
</div>
```

`.formula` 与 `.equation` 都会横向滚动；`.formula` 居中（手机上自动左对齐），`.equation` 左对齐且不分行。

---

## 3. 对照 / 流程 / 网格

```html
<div class="grid-2">
  <div class="mini-card"><h3>一阶导数</h3><p>决定函数的升降。</p></div>
  <div class="mini-card"><h3>二阶导数</h3><p>决定曲线的弯曲方向。</p></div>
</div>

<div class="condition-list">
  <div class="condition"><b>连续</b>闭区间上连续</div>
  <div class="condition"><b>可导</b>开区间内可导</div>
  <div class="condition"><b>同高</b>两端点函数值相等</div>
</div>

<div class="flow">
  <div class="flow-box">求导并因式分解</div><div class="flow-arrow">→</div>
  <div class="flow-box">找驻点与不可导点</div><div class="flow-arrow">→</div>
  <div class="flow-box">列表判符号</div>
</div>

<div class="formula-chain">
  <div class="chain-node"><b>f′(x)&gt;0</b>严格增</div><div class="chain-arrow">⇒</div>
  <div class="chain-node"><b>f′(x)&lt;0</b>严格减</div>
</div>

<div class="table-wrap">
  <table><thead><tr><th>区间</th><th>f′(x)</th><th>f(x)</th></tr></thead>
  <tbody><tr><td>(−∞,1)</td><td>＋</td><td>增</td></tr></tbody></table>
</div>
```

`.grid-2` / `.grid-3` / `.condition-list` / `.flow` / `.summary-grid` 在手机上自动降为单列。

---

## 4. 静示意图（手写 SVG）

```html
<div class="figure">
  <svg viewBox="0 0 230 140" role="img" aria-label="极大值示意图">
    <path d="M18 115H215M30 128V15" stroke="#b9c2ba"/>
    <path d="M35 110Q110 15 200 110" fill="none" stroke="#e76f51" stroke-width="3"/>
    <circle cx="112" cy="59" r="5" fill="#173b3f"/>
    <text x="91" y="43" fill="#173b3f" font-size="14">＋ → −</text>
  </svg>
  <div class="figcap">图 1　导数由正变负，得到极大值</div>
</div>
```

- 必须写 `viewBox`，不要写死 `width`/`height` 像素。
- 颜色只用主题色：`#167c75` 墨绿、`#e76f51` 珊瑚、`#5179a5` 蓝、`#173b3f` 墨色、`#647477` 灰、`#b9c2ba` 坐标轴。
- 多图并排用 `.graph-grid`（桌面 3 列，平板 2 列，手机 1 列）。

---

## 4.1 课堂实拍配图（真实截图 + 点击放大）

用于插入真实课堂画面：投影幕布上的 PPT 页、黑板板书照片。**必须带 `data-zoom`**，否则 370×280 这种低分辨率截图在页面上没法读。

```html
<div class="figure screenshot">
  <img data-zoom data-zoom-group="p1" src="配图/05-p积分结论.png" alt="p 积分敛散性结论">
  <div class="figcap"><span class="src">课堂投影 · 14:28</span>　p 积分敛散性结论（中上部有投影仪遮挡）</div>
</div>
```

- `data-zoom`：点击（或键盘 Enter / 空格）全屏放大；Esc 关闭；点遮罩空白处也关闭。
- `data-zoom-group="同组标识"`：同组图片在放大视图里可用 `‹` `›` 或 `←` `→` 切换。同一页的多张（动画前后、不同阶段）用同一个组名。
- `.figure.screenshot`：课堂实拍专用，内边距与圆角更小。
- **尺寸按原始像素显示，不要手写 `max-width`**：默认 `width:auto` + `max-width:min(100%,720px)`，370×280 的截图就按 370 宽显示（拉大只会更糊，可读性靠点击放大），1280×720 的缩到 720 并居中。不要覆盖。
- `.figcap` 里用 `<span class="src">` 标来源与时间点，格式 `课堂投影 · mm:ss` 或 `板书 · mm:ss`。
- **图片必须是本地文件**，构建时加 `--embed-images` 自动转 base64，保住单文件离线：

```bash
python3 scripts/build.py \
  --content "课件源/高等数学.cw.html" --out "课件.html" --katex --embed-images
```

- 相对路径以 `--content` 所在目录为基准；基准不同时加 `--image-base "图片目录"`。
- 找不到的图片会让构建**直接失败并列出全部缺失路径**，不会静默产出坏图。

---

## 4.2 代码块（编程课）

行号、缩进、大小写都要照抄板书/投影，因为老师讲课时会直接念「第 124 行」。

```html
<div class="code-cap"><span class="file">vi-vect.h　第 124–132 行</span><span>课堂投影 · 06:04</span></div>
<pre class="code"><span class="cl"><b>124</b><span class="ty">Vector</span> Vector::<span class="fn">operator+</span>(<span class="kw">const</span> Vector &amp; b) <span class="kw">const</span></span>
<span class="cl"><b>125</b>{</span>
<span class="cl hl"><b>126</b>    <span class="kw">return</span> <span class="ty">Vector</span>(x + b.x, y + b.y);</span>
<span class="cl"><b>127</b>}</span></pre>
```

- `pre.code` 每行一个 `span.cl`（block 级），行号写在该行第一个 `<b>` 里；`&` 要写成 `&amp;`，`<` `>` 写成 `&lt;` `&gt;`。
- 可选着色类：`.kw` 关键字、`.ty` 类型名、`.fn` 函数名、`.st` 字符串/字面量、`.cm` 注释。
- `.cl.hl` 高亮当前正在讲的那一行（淡珊瑚底）；`.cl.dim` 压暗不相关的行。
- `.code-cap` 标文件名与投影时间，紧贴代码块上方。
- 代码块内部横向滚动，手机端自动降字号；**不要**在代码里写 `white-space:pre-wrap`，会把缩进弄乱。

---

## 5. 分步推导

用 `ol.steps` 直接展示全部步骤：

```html
<ol class="steps">
  <li><b>选展开点</b>通常取题目中导数已知的点。</li>
  <li><b>求导代值</b>算出各阶导数在该点的值。</li>
  <li><b>除以阶乘</b>写出多项式并补余项。</li>
</ol>
```

每步需要公式时，把 `.formula` 直接写在对应 `<li>` 内。

## 6. 例题（双轨：易读解析 + 考场标准解答）

**每道例题必须有两层**：`.solution` 讲思路，内嵌 `details.rigorous` 给可直接誊写的满分过程。缺严格版会被质检判 FAIL。书写标准见 `references/rigor.md`。

```html
<div class="example-tools">
  <button class="text-btn" type="button" data-rigor-compare
          data-on-label="并排对照两种解答" data-off-label="退出对照">并排对照两种解答</button>
  <button class="text-btn" type="button" data-expand="all"
          data-open-label="展开全部解析" data-close-label="收起全部解析">展开全部解析</button>
</div>

<details class="example">
  <summary><span class="ex-tag">例 1</span>求 f(x)=2x³−9x²+12x−3 的单调区间</summary>

  <div class="solution">
    <p>先求导并因式分解，再列表判符号。</p>
    <div class="formula">f′(x)=6(x−1)(x−2)</div>
    <p class="breakthrough">关键一步：列表判符号，而不是解不等式。</p>
    <div class="answer"><b>答：</b>增区间 (−∞,1)、(2,+∞)，减区间 (1,2)。</div>
  </div>

  <details class="rigorous">
    <summary><span class="rigor-tag">考场标准解答</span>按此书写可拿满分</summary>
    <div class="rigor-body">
      <div class="rigor-head">解</div>
      <div class="rigor-step"><div class="n">1</div><div>f 是多项式函数，在 ℝ 上连续且处处可导，可用单调性判别法。<span class="rigor-basis">依据：定理 6.1 的前提</span></div></div>
      <div class="rigor-step"><div class="n">2</div><div>求导并因式分解：<div class="equation">f′(x)=6x²−18x+12=6(x−1)(x−2)</div><span class="rigor-basis">依据：幂函数求导法则与因式分解</span></div></div>
      <div class="rigor-step"><div class="n">3</div><div>令 f′(x)=0，得驻点 x₁=1、x₂=2，把 ℝ 划为三个区间并逐段判号。<span class="rigor-basis">依据：乘积为零的充要条件</span></div></div>
      <div class="rigor-step"><div class="n">4</div><div>由定理 6.1 读出各区间单调性。<span class="rigor-basis">依据：f′&gt;0 严格增、f′&lt;0 严格减</span></div></div>
      <div class="rigor-conclude"><b>答：</b>f 在 (−∞,1) 与 (2,+∞) 上严格单调增加，在 (1,2) 上严格单调减少。</div>
      <p class="rigor-note">本题按开区间书写单调区间；按教材口径把驻点并入相邻增区间，写成 (−∞,1] 与 [2,+∞) 也不影响单调性结论。</p>
    </div>
  </details>
</details>
```

- `.solution` 与 `details.rigorous` 是 `details.example` 的直接子元素；严格版默认折叠，**原生 `<details>` 保证关掉 JS 也能读**。
- `[data-rigor-compare]` 一键展开全部严格解答并进入对照：桌面（>900px）左右并排，手机上下堆叠。
- `[data-expand]` 可作用于全文（`all`）或某个容器 id；对照模式下只收放严格解答，避免把例题整卡关掉。
- `.rigor-step` 2–6 步、每步带 `.rigor-basis` 依据、结尾必须有 `.rigor-conclude`。
- 另一种写法：`.card.example` + `.example-label` + 内部 `<details>`，适合一题多问；此时严格版仍放在每一问的 `<details>` 内。

---

## 7. 函数图像与参数实验（核心引擎）

```html
<div class="card lab">
  <div class="lab-top">
    <span class="tag orange">动态实验</span>
    <h3>拖动参数，看曲线怎么变</h3>

    <div class="chips">
      <button class="chip active" type="button" data-plot="plot1"
              data-preset='{"fn":"x^3-3*x","domain":[-2.2,2.2],"ylim":4,"marks":[{"x":-1,"label":"极大"},{"x":1,"label":"极小"}],"legend":[{"color":"#167c75","label":"f(x)"}]}'>三次函数</button>
      <button class="chip" type="button" data-plot="plot1"
              data-preset='{"fn":"sin(x)+cos(x)","domain":[0,6.283],"ylim":2,"legend":[{"color":"#167c75","label":"sin x + cos x"}]}'>三角函数</button>
    </div>

    <div class="slider-row">
      <label for="pa">参数 a</label>
      <input id="pa" type="range" min="-3" max="3" step="0.1" value="1"
             data-param="a" data-plot="plot1" data-decimals="1">
      <output data-value-for="a">1.0</output>
    </div>
  </div>

  <div class="plot-box" id="plot1" data-plot='{"fn":"a*x^3-3*x","domain":[-2.2,2.2],"ylim":4,"probe":1,"label":"f","legend":[{"color":"#167c75","label":"f(x)"},{"color":"#5179a5","label":"f′(x)"}],"series":[{"fn":"3*a*x^2-3","color":"#5179a5","label":"f′"}],"readout":true}'></div>
</div>
```

**关键约定**：`data-plot` 写在**图像容器**上时是 JSON 配置；写在**滑块/预设按钮**上是目标容器的 id。

**两种等价写法，选一种（不要混用）**：

```html
<!-- A. 属性内联：短配置，一行能写完时用 -->
<div class="plot-box" id="plot1" data-plot='{"fn":"1/x^p","domain":[1,10],"ylim":1.6}'></div>

<!-- B. script 子节点：长配置，需要多行/缩进/写不等式时用 -->
<div class="plot-box" id="plot1">
  <script type="application/json" data-plot-config>
  {
    "fn": "1/x^p",
    "domain": [1, 10],
    "ylim": 1.6,
    "note": "p>1 时沉到分水岭下方，p<1 时浮到上方"
  }
  </script>
</div>
```

- 写法 A 里 `>` 与 `<` 写在引号内是合法的，浏览器和质检都能正确解析；只有 `"` 要写成 `&quot;`。
- 配置超过 200 字符、含多层 `series`/`legend`、或 note 里要写不等式时用写法 B：不必转义引号，也方便逐行核对。
- 写法 B 的 `script` 必须**直接**放在 `.plot-box` 内；容器建议带 `id`，否则滑块找不到它。

### `data-plot` 配置字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `fn` | string | 主曲线表达式，变量 `x`，可引用参数名（如 `a`） |
| `domain` | [min,max] | 定义域区间，必填且 max > min |
| `ylim` | number | y 轴半高；省略时自动按采样值估计 |
| `params` | object | 参数默认值，如 `{"a":1}` |
| `series` | array | 叠加曲线 `[{fn,color,label}]` |
| `marks` | array | 标注点 `[{x,label,color?,y?}]`，`x` 可写参数名 |
| `lines` | array | 辅助线，见下 |
| `legend` | array | 图例 `[{color,label}]` |
| `probe` | number | 读数取样点，默认 1 |
| `label` | string | 读数里主曲线的名字，默认 `f` |
| `note` | string | 附在读数行的说明 |
| `readout` | boolean | 设为 `false` 关闭读数行 |
| `color` / `xlabel` / `ylabel` | string | 主曲线颜色、坐标名 |

`lines` 支持四种：

```json
{"type":"tangent","at":1,"color":"#e76f51"}
{"type":"secant","from":0.6,"to":"b","color":"#e76f51"}
{"type":"vertical","at":"xi","color":"#d6a43c"}
{"type":"horizontal","y":0,"color":"#9daea6"}
```

`at`/`from`/`to` 既可以写数值，也可以写参数名字符串。

### 表达式语法

`+ - * / ^`、括号、隐式乘法（`2x`、`x(x+1)`、`2sin(x)`）、常量 `pi` / `e` / `tau`、
函数 `sin cos tan asin acos atan sinh cosh tanh exp ln log(=log10) sqrt abs sign floor ceil round pow min max atan2`。
**不支持**微积分记号、分段函数、求和与矩阵；需要时用 `customScript` 或手写 SVG。
表达式中禁用反引号、`$`、反斜杠（质检会拦截 LaTeX 残留）。

---

## 8. 自测题

自测**单独占最后一章**：给个 `section-head`（`data-toc` 写「0X 自测：……」、`data-short` 写「自测」），下面只放自测卡与打卡按钮。这样目录和手机底部导航里都有它的入口，可以直接跳过去；也不要把它塞进小结章，否则目录里找不到。

```html
<div class="card" data-cw-quiz>
  <h3>3 题检验是否真正掌握</h3>

  <div class="quiz-item" data-answer="b" data-ok="正确。" data-no="再想。">
    <div class="quiz-q">1. f′(x)&gt;0 能推出函数在区间上严格增吗？</div>
    <div class="quiz-options">
      <button class="quiz-option" type="button" data-v="a">能，无条件成立</button>
      <button class="quiz-option" type="button" data-v="b">还要排除导数在子区间恒为零</button>
      <button class="quiz-option" type="button" data-v="c">不能，只能推出单调不减</button>
    </div>
    <div class="quiz-feedback" data-ok="正确：严格增需要附加「任一子区间内 f′ 不恒为零」。" data-no="回忆定理 6.1 的第 (2) 条，注意严格的条件。"></div>
  </div>

  <div class="quiz-score">
    <span>得分 <strong data-cw-score>0 / 1</strong> <span class="small" data-cw-quiz-note></span></span>
    <button class="text-btn" type="button" data-cw-quiz-reset>重做</button>
  </div>
</div>
```

- `data-answer` 必须等于某个 `data-v`。
- 解析文案可写在 `.quiz-feedback` 的 `data-ok` / `data-no`，或写在题目的 `data-ok` / `data-no` / `data-feedback`。
- **作答状态自动持久化**：选项写入 `localStorage`（键 `<progressKey>:quiz:<题目序号>`），刷新、关掉再开都保留；「重做」会清空该份记录。一份页面可以放多份 `data-cw-quiz`，互不影响；想固定编号可加 `id` 或 `data-quiz-id`。

---

## 9. 结课清单

```html
<div class="card">
  <h3>结课清单</h3>
  <div class="checklist" data-checklist>
    <label><input type="checkbox">我能由导数符号表写出单调区间</label>
    <label><input type="checkbox">我能区分驻点、极值点与最值点</label>
    <label><input type="checkbox">我知道二阶导数只描述弯曲，不描述升降</label>
  </div>
  <p class="small muted" data-check-count>完成 0 / 3 项</p>
</div>
```

- `data-check-count` **可以写在 `.checklist` 外面**（同卡片即可）：运行时先找清单内部，再向上逐级找到最近且不属于别的清单的那个计数元素。
- 勾选状态写入 `localStorage`（键 `<progressKey>:check:<序号>`），刷新后保留；首次加载即按实际勾选重算「完成 N / M 项」，初始静态文字只是占位。
- **清单里的公式同样要包 `.math`**，内容写 LaTeX（`\frac` / `\sqrt`）。`<label>` 是块级定位布局（复选框绝对定位），行内 `<sup>/<sub>` 不会再把一行文字撕成两段；但仍不许直接写 `∫₀^{+∞}dx/(1+x⁴)` 这类纯文本。

---

## 10. 章节完成按钮

```html
<button class="secondary complete-btn" type="button" data-complete="mono">标记本节已学完</button>
<div class="section-done" data-done-for="mono"></div>
```

进度写入 localStorage（键为 `progressKey`）。点完后：

- 按钮变为「✓ 本节已完成」，再次点击可取消；
- **侧栏目录与手机底部导航里对应章节同步变为完成态**（淡绿底 `var(--teal-soft)`、墨绿字，底部导航的 `§` 变成 `✓`）；
- 侧栏完成比例与进度条同步更新，分母按**可打卡章节数**计算。

目录与底部导航由构建脚本自动加 `data-toc-for` / `data-nav-for`，不要在片段里手写。**每章都要有按钮**（含最后一章自测），质检会拦截缺按钮的章节。

---

## 11. 其它可用类名

- 排版：`.lead`（大导语）、`.small`、`.muted`、`.tiny`、`.u-center`、`.u-nowrap`、`.u-muted`
- 间距：`.u-mt-s` / `.u-mt-m` / `.u-mt-l` / `.u-mb-s` / `.u-mb-m`
- 颜色文字：`.u-teal` / `.u-coral` / `.teal` / `.red` / `.gold`
- 响应式显隐：`.desktop-only`（手机隐藏）、`.only-mobile` / `.u-only-sm`（仅手机显示）、`.u-hide-sm`
- 结构：`.divider`（分隔线）、`.footnote`、`.source-pill`、`.counterexample`、`.map-grid` / `.map-card`
- 公式：`.math` / `.formula` 里写 LaTeX，构建加 `--katex`（见 `math.md`）
- 严格解答：`details.rigorous` / `.rigor-tag` / `.rigor-body` / `.rigor-head` / `.rigor-step` / `.rigor-basis` / `.rigor-conclude` / `.rigor-note`（见 `rigor.md`）

---

## 12. 逃生舱（谨慎使用）

`customStyle` 只允许做局部间距、栅格比例、圆角之类的微调：

```json
"customStyle": ".my-figure svg{max-width:520px;margin:auto}"
```

禁止：`!important`、`position:fixed`、`@import`、任何 `#RRGGBB` 硬编码颜色、任何 `http(s)` 引用。质检会拦截。
需要新颜色时用 `var(--teal)` / `var(--coral)` / `var(--ink)` / `var(--line)` 等 token（见 `theme.md`）。

`customScript` 用于引擎没覆盖的交互，必须自己保证：无外链、不用 `eval`、手机可触摸、无 JS 时内容仍可读。

---

## 13. 常见错误

| 现象 | 原因 |
|------|------|
| 目录为空 / 底部导航缺项 | `<section>` 少了 `id` 或 `data-toc` |
| 图像区域显示「表达式有误」 | `data-plot` 用了中文引号，或 `fn` 里写了 LaTeX |
| 滑块拖动无反应 | 滑块的 `data-plot` 与 `.plot-box` 的 `id` 不一致 |
| 手机上出现横向滚动 | 自定义 SVG 写了固定 width，或长公式没放进 `.formula` |
| 自测题点不动 | 忘了写 `data-cw-quiz` 外层，或选项缺 `data-v` |
| 字号按钮无效后被删 | 模板自动生成，不要在片段里覆盖 `[data-font-toggle]` |
| 质检报「缺少考场标准解答」 | 例题只有 `.solution`，缺内嵌的 `details.rigorous` |
| 严格解答里点了没反应 | 父级 `details.example` 还没展开；或用 `[data-rigor-compare]` 一键展开 |
| 进度比例分母不对 | 有章节漏写 `data-complete`（每章都必须有） |
| 例题标题的积分上下限散架、被拉到大空隙 | `<summary>` 是 flex 容器，裸 `<sub>/<sup>` 会各自成为 flex item。题干整体包 `<span class="ex-title">`（`build.py` 会自动补，但源文件直接写对更易读） |
| 质检报 `data-plot` 不是合法 JSON | 先看是不是 JSON 本身的问题（中文引号、尾逗号、缺引号）；`>` `<` 在属性里是合法的，配置又长又含不等式时改用 `script[data-plot-config]` 子节点写法 |
