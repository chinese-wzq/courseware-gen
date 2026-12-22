#!/usr/bin/env python3
"""courseware-gen 静态质检：机械可判定的项目全部在这里过一遍。

审美与观感不做判断，也不尝试截图；质检通过后把 HTML 交给用户目视验证。
用法: python3 check.py --file 课件.html [--content lesson.cw.html]
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from _markup import Markup, MATH_CLASSES
from _normalize import has_bare_subsup_in_summary

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr", "path", "circle", "line",
        "rect", "text", "polyline", "polygon", "ellipse", "use", "stop"}
TRACK = {"div", "section", "details", "main", "aside", "nav", "header", "footer",
         "button", "span", "p", "ol", "ul", "li", "table", "thead", "tbody", "tr",
         "td", "th", "h1", "h2", "h3", "h4", "h5", "label", "output", "strong",
         "em", "b", "i", "summary", "a", "select", "option", "form", "blockquote"}


class TagBalancer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID or tag in ("script", "style"):
            return
        if tag in TRACK:
            self.stack.append((tag, self.getpos()))

    def handle_endtag(self, tag):
        if tag not in TRACK:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if i != len(self.stack) - 1:
                    unclosed = [x[0] for x in self.stack[i + 1:]]
                    self.errors.append("标签交叉/未闭合: <%s> 之前有 %s (行 %d)" %
                                       (tag, ",".join(unclosed), self.getpos()[0]))
                del self.stack[i:]
                return
        self.errors.append("多余的结束标签 </%s> (行 %d)" % (tag, self.getpos()[0]))


class Report:
    def __init__(self):
        self.items = []

    def ok(self, msg):
        self.items.append(("PASS", msg))

    def warn(self, msg):
        self.items.append(("WARN", msg))

    def fail(self, msg):
        self.items.append(("FAIL", msg))

    def show(self):
        for level, msg in self.items:
            print("%-5s %s" % (level, msg))
        n = {k: sum(1 for a, _ in self.items if a == k) for k in ("PASS", "WARN", "FAIL")}
        print("-" * 56)
        print("PASS %d / WARN %d / FAIL %d" % (n["PASS"], n["WARN"], n["FAIL"]))
        return 1 if n["FAIL"] else 0


def attrs_of(tag_text):
    out = {}
    for m in re.finditer(r'([\w:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag_text):
        out[m.group(1)] = m.group(2) if m.group(2) is not None else m.group(3)
    return out


def check_lesson_elements(markup, text, report):
    formulas = []
    examples = []
    images = []
    for node in markup.elements:
        classes = node.classes
        if "katex-error" in classes:
            report.fail("第 %d 行有 KaTeX 错误：%s" %
                        (node.line, (node.attrs.get("title") or "请检查公式源码")[:160]))
        if MATH_CLASSES.intersection(classes):
            formulas.append(node)
        if node.tag == "details" and "example" in classes:
            examples.append(node)
        if node.tag == "img":
            images.append(node)

    missing_render = False
    for node in formulas:
        rendered = any("katex" in part.classes and
                       any({"katex-html", "katex-mathml"}.intersection(child.classes)
                           for child in part.descendants())
                       for part in node.descendants())
        if not rendered:
            missing_render = True
            sample = re.sub(r"<[^>]*>", "", text[node.inner_start:node.inner_end]).strip()[:80]
            report.fail("第 %d 行公式「%s」缺少 KaTeX 渲染结果，请用 --katex 构建" % (node.line, sample))
    if formulas and not missing_render:
        report.ok("已检查 %d 个公式容器的 KaTeX 渲染结果" % len(formulas))

    for node in images:
        src = node.attrs.get("src", "").strip()
        if not re.match(r"data:image/[^;,\s]+(?:;[^,]*)?,(?=.)", src, re.I | re.S):
            report.fail("第 %d 行图片未内嵌：%s（请用 --embed-images 构建）" %
                        (node.line, src[:100] or "缺少 src"))

    complete = True
    for number, example in enumerate(examples, 1):
        parts = list(example.descendants(skip_examples=True))
        label = "第 %d 道例题（第 %d 行）" % (number, example.line)
        if not any("solution" in part.classes for part in parts):
            report.fail(label + "缺少易读解析 .solution")
            complete = False
        rigorous = [part for part in parts if part.tag == "details" and "rigorous" in part.classes]
        if not rigorous:
            report.fail(label + "缺少考场标准解答 details.rigorous")
            complete = False
        for answer in rigorous:
            if not any("rigor-conclude" in part.classes for part in answer.descendants(skip_examples=True)):
                report.warn(label + "的严格解答缺少结论行 .rigor-conclude")
            if re.search(r"显然|易得|略去|不证自明", text[answer.inner_start:answer.inner_end]):
                report.warn(label + "的严格解答出现跳步用语")
    if examples and complete:
        report.ok("例题 %d 道，均含易读解析 + 考场标准解答" % len(examples))
    elif not examples:
        report.warn("本课没有折叠例题")


def check(text, content_text, r):
    # ---- 基础文档 ----
    r.ok("文件已读取（%.1f KB）" % (len(text.encode("utf-8")) / 1024)) if '<html' in text else r.fail("缺少 <html> 根元素")
    if re.search(r'<meta[^>]+name="viewport"[^>]+width=device-width', text):
        r.ok("viewport 含 width=device-width（移动端前提）")
    else:
        r.fail("缺少 viewport width=device-width")
    if 'viewport-fit=cover' in text:
        r.ok("viewport-fit=cover（刘海屏）")
    else:
        r.warn("未声明 viewport-fit=cover")
    if 'lang="zh-CN"' in text:
        r.ok("lang=zh-CN")
    else:
        r.warn("未声明 lang=zh-CN")
    if re.search(r'<title>[^<]+</title>', text):
        r.ok("存在非空 <title>")
    else:
        r.fail("缺少 <title>")

    # ---- 离线与主题锁定 ----
    ext = re.findall(r'(?:src|href)\s*=\s*["\']((?:https?:)?//[^"\']+)', text, re.I)
    if ext:
        r.fail("存在 %d 个外部资源引用，破坏离线: %s" % (len(ext), ext[:3]))
    else:
        r.ok("未发现 http(s) 或协议相对的外链")
    for bad in ["@import", "new Function", "eval(", "javascript:"]:
        if bad in text:
            r.fail("出现被禁止的写法: %s" % bad)
    if "@media print" in text:
        r.fail("检测到打印样式（本版本明确不需要打印功能）")
    else:
        r.ok("无打印样式")
    if "data-theme=" in text or "[data-theme" in text:
        r.fail("检测到主题变体（本版本锁定单一暖纸色）")
    else:
        r.ok("主题锁定为单一暖纸色")
    if "--paper:#f7f4ed" in text.replace(" ", ""):
        r.ok("暖纸色 token 正确")
    else:
        r.warn("未找到 --paper:#f7f4ed（可能改过配色）")
    if "data-font-toggle" in text and "--font-scale" in text:
        r.ok("字号调节功能保留（三档）")
    else:
        r.fail("字号调节功能缺失")
    if re.search(r"@media\(max-width:600px\)", text):
        r.ok("存在 600px 手机断点")
    else:
        r.fail("缺少 600px 手机断点")
    if re.search(r"@media\(max-width:900px\)", text):
        r.ok("存在 900px 平板断点（目录变横向）")
    else:
        r.warn("缺少 900px 平板断点")
    if "env(safe-area-inset-bottom)" in text:
        r.ok("底部导航含安全区适配")
    else:
        r.warn("缺少安全区适配")

    # ---- 章节与目录 ----
    sections = [attrs_of(m.group(1)) for m in re.finditer(r"<section\b([^>]*)>", text, re.I)]
    ids = [s.get("id") for s in sections if s.get("id")]
    if len(ids) >= 2:
        r.ok("章节数 %d 个，均带 id" % len(ids))
    else:
        r.fail("有效章节少于 2 个")
    if len(ids) == len(set(ids)):
        r.ok("章节 id 无重复")
    else:
        r.fail("章节 id 重复: %s" % [x for x in ids if ids.count(x) > 1])
    toc_links = re.findall(r'<nav class="toc"[^>]*>(.*?)</nav>', text, re.S)
    if toc_links:
        hrefs = re.findall(r'href="#([^"]+)"', toc_links[0])
        missing = [h for h in hrefs if h not in ids]
        if missing:
            r.fail("目录锚点指向不存在的章节: %s" % missing)
        else:
            r.ok("目录 %d 项锚点全部有效" % len(hrefs))
    else:
        r.fail("未生成目录导航")
    if 'class="bottom-nav"' in text:
        r.ok("存在手机底部导航")
    else:
        r.fail("缺少手机底部导航")

    # ---- 数学公式（只看可见内容，排除内联 CSS/JS） ----
    visible = re.sub(r"<script\b.*?</script>", "", text, flags=re.S | re.I)
    visible = re.sub(r"<style\b.*?</style>", "", visible, flags=re.S | re.I)
    leftovers = []
    for pat, name in [(r"\$\$", "$$"), (r"\\\(|\\\[", "LaTeX 定界符"), (r"\\frac\{", "\\frac")]:
        if re.search(pat, visible):
            leftovers.append(name)
    if leftovers:
        r.fail("残留 LaTeX 语法 %s（请检查公式容器并用 --katex 构建）" % ",".join(leftovers))
    else:
        r.ok("未发现残留的 LaTeX 定界符或分式命令")
    if "overflow-x:auto" in text or "overflow-x: auto" in text:
        r.ok("长公式容器支持横向滚动")
    else:
        r.warn("未找到公式横向滚动规则")
    # 内联 .math 必须是行内元素：inline-block + overflow-x:auto 会因 KaTeX 右侧约 2px 出界
    # 让每个行内公式都出现占满整行的假滚动条。
    bad_math_css = re.findall(
        r'\.math(?![-\w])[^{}]*\{[^{}]*(?:overflow(?:-x)?\s*:\s*(?:auto|scroll|hidden))[^{}]*\}',
        text, re.S)
    if bad_math_css:
        r.fail("内联公式 .math 被设为滚动/裁切容器（会导致占满整行的假滚动条）：%s —— 删除该样式规则；长公式改用 .formula / .equation"
               % bad_math_css[0][:120].replace("\n", " "))
    else:
        r.ok("内联公式不设滚动容器（不会出现假滚动条）")

    # ---- 声明式组件（用 HTML 解析器取属性，属性值里含 '>' 也不会截断） ----
    markup = Markup(text)
    check_lesson_elements(markup, text, r)
    tags = [(node.tag, node.attrs, node.line) for node in markup.elements]
    plots = []
    for _tag, d, line in tags:
        raw = (d.get("data-plot") or "").strip()
        if raw.startswith("{"):
            plots.append({"raw": raw, "id": d.get("id", ""), "line": line, "mode": "属性"})
    for parent in [markup.root, *markup.elements]:
        for node in parent.children:
            if node.tag != "script" or node.attrs.get("type", "").lower() != "application/json":
                continue
            if "data-plot-config" not in node.attrs and "data-plot" not in node.attrs:
                continue
            if "plot-box" not in parent.classes:
                r.fail("<script data-plot-config> 必须直接放在 .plot-box 内（行 %d）" % node.line)
                continue
            plot_id = parent.attrs.get("id", "")
            plots.append({"raw": text[node.inner_start:node.inner_end].strip(), "id": plot_id,
                          "line": node.line, "mode": "子节点"})
            if not plot_id:
                r.warn("节点式 plot 的容器没有 id（行 %d），滑块无法与之绑定" % node.line)

    plot_ids = {p["id"] for p in plots if p["id"]}
    for idx, p in enumerate(plots):
        try:
            cfg = json.loads(p["raw"])
        except Exception as e:
            r.fail("第 %d 个 data-plot（%s，行 %d）不是合法 JSON: %s"
                   % (idx + 1, p["mode"], p["line"], e))
            continue
        fn = str(cfg.get("fn", ""))
        if not fn:
            r.fail("第 %d 个 data-plot 缺少 fn（行 %d）" % (idx + 1, p["line"]))
        elif not re.fullmatch(r"[0-9a-zA-Z_+\-*/^().,π×÷−\s]+", fn):
            r.fail("data-plot fn 含不支持的字符: %s" % fn)
        elif fn.count("(") != fn.count(")"):
            r.fail("data-plot fn 括号不匹配: %s" % fn)
        dom = cfg.get("domain")
        if not (isinstance(dom, list) and len(dom) == 2 and dom[1] > dom[0]):
            r.fail("第 %d 个 data-plot 的 domain 非法（行 %d）" % (idx + 1, p["line"]))
    if plots:
        n_attr = sum(1 for p in plots if p["mode"] == "属性")
        r.ok("函数图像配置 %d 项已校验（属性 %d / 子节点 %d）" % (len(plots), n_attr, len(plots) - n_attr))
    else:
        r.warn("本课没有函数图像")

    params = [d for t, d, _ in tags if t == "input" and "data-param" in d]
    dangling = [p.get("data-plot") for p in params
                if p.get("data-plot") and p["data-plot"] not in plot_ids]
    if dangling:
        r.fail("滑块指向不存在的图像 id: %s" % dangling)
    elif params:
        r.ok("参数滑块 %d 个，绑定有效" % len(params))
    for d in [d for _t, d, _ in tags if "data-preset" in d]:
        try:
            json.loads(d["data-preset"])
        except Exception as e:
            r.fail("data-preset 非法 JSON: %s" % e)

    # ---- 自测题 ----
    quiz_blocks = re.findall(r'<div class="quiz-item"[^>]*>(.*?)(?=<div class="quiz-item"|</section>)', text, re.S)
    quiz_items = [attrs_of(m.group(1)) for m in re.finditer(r'(<div class="quiz-item"[^>]*>)', text, re.I)]
    for idx, q in enumerate(quiz_items):
        ans = q.get("data-answer")
        if not ans:
            r.fail("第 %d 道自测题缺少 data-answer" % (idx + 1))
            continue
        block = quiz_blocks[idx] if idx < len(quiz_blocks) else ""
        opts = re.findall(r'data-v="([^"]+)"', block)
        if not opts:
            r.fail("第 %d 道自测题没有选项" % (idx + 1))
        elif ans not in opts:
            r.fail("第 %d 道自测题答案 %s 不在选项 %s 中" % (idx + 1, ans, opts))
        if not (q.get("data-ok") or q.get("data-feedback") or "data-ok=" in block or "data-no=" in block or "data-feedback=" in block):
            r.fail("第 %d 道自测题缺少解析文案" % (idx + 1))
    if quiz_items:
        r.ok("自测题 %d 道，答案与解析齐全" % len(quiz_items))
    else:
        r.warn("本课没有自测题")

    # ---- <summary> 布局安全：它是 flex 容器，裸上下标会被拆成独立项 ----
    bare = has_bare_subsup_in_summary(text)
    if bare:
        r.warn("有 %d 处 <summary> 直接包含 <sub>/<sup>，flex 会把上下标拆散；"
               "build.py 构建时会自动包 .ex-title，出现本提示说明产物不是经 build.py 生成的" % bare)
    else:
        r.ok("<summary> 上下标包裹检查通过（flex 布局安全）")

    # ---- 进度按钮 / 完成态导航 ----
    completes = re.findall(r'data-complete="([^"]+)"', text)
    bad = [c for c in completes if c not in ids]
    if bad:
        r.fail("完成按钮指向不存在的章节: %s" % bad)
    elif completes:
        r.ok("章节完成按钮 %d 个，绑定有效" % len(completes))
    # 只在对应导航容器内部找，避免把 JS 里的选择器字符串当成导航项
    toc_html = re.search(r'<nav class="toc"[^>]*>(.*?)</nav>', text, re.S | re.I)
    toc_for = re.findall(r'data-toc-for="([^"]+)"', toc_html.group(1)) if toc_html else []
    nav_html = re.search(r'<nav class="bottom-nav"[^>]*>(.*?)</nav>', text, re.S | re.I)
    nav_for = re.findall(r'data-nav-for="([^"]+)"', nav_html.group(1)) if nav_html else []
    if len(toc_for) != len(ids) or any(x not in ids for x in toc_for):
        r.fail("目录缺少 data-toc-for 完成态标记，或指向无效章节")
    else:
        r.ok("目录 %d 项已绑定完成态标记" % len(toc_for))
    if not nav_for or any(x not in ids for x in nav_for):
        r.fail("底部导航缺少 data-nav-for 完成态标记，或指向无效章节")
    elif len(nav_for) != len(ids):
        r.fail("底部导航只列了 %d / %d 个章节（应全部列出，模块多时靠横向滑动查看）"
               % (len(nav_for), len(ids)))
    else:
        r.ok("底部导航 %d 项已绑定完成态标记" % len(nav_for))
    n_lists = text.count("data-checklist")
    n_counts = text.count("data-check-count")
    if n_lists and not n_counts:
        r.warn("结课清单缺少 data-check-count 计数元素，勾选数量无法显示")
    elif n_lists and n_counts < n_lists:
        r.warn("结课清单 %d 份，但 data-check-count 只有 %d 个（每份清单配一个）" % (n_lists, n_counts))
    sec_bodies = re.findall(r"<section\b[^>]*>(.*?)</section>", text, re.S | re.I)
    if sec_bodies and len(sec_bodies) == len(ids):
        # 每一章都要能打卡：漏掉的章节在目录/底部导航里永远标不成完成态
        missing_btn = [sid for sid, body in zip(ids, sec_bodies)
                       if 'data-complete="%s"' % sid not in body]
        if missing_btn:
            r.fail("以下章节缺少「标记本节已学完」按钮（最后一章也要有）: %s"
                   % "、".join(missing_btn))
        else:
            r.ok("每章都有打卡按钮（%d 章 / %d 个）" % (len(ids), len(ids)))
        # 自测必须独立成最后一章，否则目录里没有它的入口
        quiz_secs = [sid for sid, body in zip(ids, sec_bodies) if "data-cw-quiz" in body]
        if quiz_secs and "data-cw-quiz" not in sec_bodies[-1]:
            r.fail("自测必须独立成最后一章（目录才能直接跳转）；当前最后一章是 %s，"
                   "自测却分散在 %s" % (ids[-1], "、".join(quiz_secs)))
        elif quiz_secs:
            r.ok("自测独立成章（最后一章 %s），目录可直达" % ids[-1])
    init = re.search(r'data-cw-progress-text>0 / (\d+) 章', text)
    if init and int(init.group(1)) != len(completes):
        r.fail("学习进度分母 %s 与可打卡章节数 %d 不一致" % (init.group(1), len(completes)))

    # ---- 标签闭合 ----
    balancer = TagBalancer()
    try:
        balancer.feed(text)
        leftover = [t for t, _ in balancer.stack]
        for e in balancer.errors[:6]:
            r.fail(e)
        if leftover:
            r.fail("未闭合标签: %s" % ",".join(leftover[:12]))
        if not balancer.errors and not leftover:
            r.ok("HTML 标签配对检查通过")
    except Exception as e:
        r.warn("标签解析中断: %s" % e)

    # ---- 自定义逃生舱样式 ----
    if content_text:
        m = re.search(r'"customStyle"\s*:\s*"(.*?)"\s*,\s*\n', content_text, re.S)
        cs = m.group(1) if m else ""
        if cs:
            for bad in ["!important", "position:fixed", "@import", "http://", "https://"]:
                if bad in cs:
                    r.fail("customStyle 含禁止写法: %s" % bad)
            if re.search(r"#[0-9a-fA-F]{3,8}\b", cs):
                r.fail("customStyle 含硬编码颜色，请改用 var(--token)")
            r.ok("customStyle 仅用于局部微调")


class FreeText(HTMLParser):
    """收集「不在公式容器里」的可见文字，用于抓纯文本公式。

    容器判定：class 含 math/formula/equation，或标签是
    code/pre/script/style/svg（代码与图形里的 ^ _ / 属于正常写法）。
    """

    MATH_CLASS = {"math", "formula", "equation"}
    RAW_TAG = {"code", "pre", "script", "style", "svg", "kbd"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # [(tag, in_math)]
        self.chunks = []         # [(line, text)]

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            if tag not in VOID:
                self.stack.append((tag, True))
            return
        if tag in VOID:
            return
        cls = (dict(attrs).get("class") or "").split()
        here = bool(self.MATH_CLASS & set(cls)) or tag in self.RAW_TAG
        parent = self.stack[-1][1] if self.stack else False
        self.stack.append((tag, parent or here))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.stack and self.stack[-1][1]:
            return
        if data.strip():
            self.chunks.append((self.getpos()[0], data))


# 纯文本公式的硬证据：命中即 FAIL
PSEUDO_MATH = [
    (r"\^", "上标写成 ^"),
    (r"(?<![\w-])_(?=\d|\{)", "下标写成 _0 / _{"),
    (r"\\[a-zA-Z]+\s*[\{\(\[]", "LaTeX 命令残留"),
    (r"\bsqrt\s*\(", "sqrt( ) 不是公式写法"),
    (r"[a-zA-Z0-9)\]]\s*/\s*(?:[a-zA-Z(\\]|d[xytzu])", "分式写成 a/b"),
    (r"\bd[xytzu]\s*/", "微分写成 dx/"),
    (r"∫[^<>\s]{0,14}[_^]", "积分上下限写成 _ / ^"),
]
# 软证据：公式字符散落在正文里 → WARN
MATH_GLYPHS = "∫∬∭∮∑∏√∞∂∇≠≤≥≈≡≪≫±∓∈∉⊂⊆∪∩∀∃⇒⇔"
PSEUDO_SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿᵏ"


def audit_math_text(html, r):
    """公式覆盖度：正文/清单/题目里不许裸写数学。

    用户的原始诉求：「不要再用普通公式，特别是分数和根号」。
    """
    p = FreeText()
    try:
        p.feed(html)
    except Exception as e:
        r.warn("公式文本扫描中断: %s" % e)
        return
    hard, soft = {}, {}
    for line, txt in p.chunks:
        for pat, name in PSEUDO_MATH:
            if re.search(pat, txt):
                hard.setdefault(name, []).append((line, txt.strip()[:60]))
        glyphs = [c for c in txt if c in MATH_GLYPHS]
        if glyphs:
            soft.setdefault("公式字符散落在正文: " + "".join(sorted(set(glyphs))),
                            []).append((line, txt.strip()[:60]))
        if any(c in PSEUDO_SUP for c in txt):
            soft.setdefault("上标用 Unicode 拼在正文里", []).append((line, txt.strip()[:60]))

    def dump(label, hits):
        msgs = []
        for name, where in list(hits.items())[:4]:
            line, sample = where[0]
            msgs.append("%s（%d 处，如第 %d 行「%s」）" % (name, len(where), line, sample))
        return label + "；".join(msgs)

    if hard:
        r.fail(dump("有纯文本公式，必须包进 .math / .formula：", hard))
    else:
        r.ok("没有裸写的 ^ / _ / a-b 分式 / sqrt() 等纯文本公式")
    if soft:
        msg = dump("公式没进公式容器，可读性差：", soft)
        r.warn(msg)
    else:
        r.ok("公式字符均位于 .math / .formula 内")


def main():
    ap = argparse.ArgumentParser(description="交互课件静态质检")
    ap.add_argument("--file", required=True, help="构建后的单文件 HTML")
    ap.add_argument("--content", help="可选：原始内容片段，用于附加检查")
    args = ap.parse_args()
    p = Path(args.file)
    if not p.exists():
        sys.exit("[check] 文件不存在: %s" % p)
    text = p.read_text(encoding="utf-8")
    content_text = Path(args.content).read_text(encoding="utf-8") if args.content else ""
    r = Report()
    check(text, content_text, r)
    audit_math_text(content_text or text, r)
    sys.exit(r.show())


if __name__ == "__main__":
    main()
