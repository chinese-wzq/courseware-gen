#!/usr/bin/env python3
"""courseware-gen: 把内容片段 + 固定资产构建成单文件离线 HTML。

用法:
  python3 build.py --content lesson.cw.html --out 课件.html --katex --embed-images
  python3 build.py --content lesson.cw.html --meta meta.json --out 课件.html --katex --embed-images
  python3 build.py --skeleton starter.cw.html
"""
import argparse
import base64
import html as html_lib
import json
import re
import subprocess
import sys
from pathlib import Path

from _markup import Markup, MATH_CLASSES
from _normalize import autofix_summary, has_bare_subsup_in_summary

ASSETS = Path(__file__).resolve().parent.parent / "assets"
IMAGE_MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".gif": "image/gif", ".svg": "image/svg+xml", ".bmp": "image/bmp",
}
# 标签内允许引号里出现 '>'（如 alt="a>b"），否则会把标签提前截断
IMG_TAG_RE = re.compile(r'<img\b(?:"[^"]*"|\'[^\']*\'|[^>"\'])*>', re.I)
SRC_ATTR_RE = re.compile(r'(\bsrc\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
REMOTE_SRC_RE = re.compile(r'^\s*(data:|https?:|ftp:|//|#)', re.I)
META_RE = re.compile(
    r'<script\s+type="application/json"\s+id="cw-meta"\s*>(.*?)</script>',
    re.S | re.I,
)
SECTION_RE = re.compile(r"<section\b([^>]*)>", re.I)
ATTR_RE = re.compile(r'([\w:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


def attrs(text):
    return {m.group(1): (m.group(2) if m.group(2) is not None else m.group(3))
            for m in ATTR_RE.finditer(text)}

SKELETON = '''<script type="application/json" id="cw-meta">
{
  "title": "课程标题 · 交互课件",
  "brand": "学科 · 章节号",
  "brandMark": "f",
  "eyebrow": "Interactive Lesson · 课程模块",
  "h1": "一句话<em>点出本课的核心</em>",
  "lead": "用两到三句话说明学生学完能做到什么，以及本课的展开顺序。",
  "heroMeta": ["6 个章节", "3 个交互实验", "约 25 分钟"],
  "heroQuote": "写一句本课最重要的结论或追问。",
  "heroNotes": [["01", "第一条主线"], ["02", "第二条主线"]],
  "footerTitle": "课程名 · 章节",
  "footerText": "依据课程资料整理 · 含交互图像、完整例题与即时练习",
  "footerNote": "单文件离线课件",
  "progressKey": "cw-lesson-v1"
}
</script>

<section class="lesson-section" id="s1" data-toc="01 从一个现象开始" data-short="引入">
  <div class="section-head">
    <div class="section-no">01</div>
    <div><div class="section-kicker">WHY IT MATTERS</div>
      <h2>从一个现象开始</h2>
      <p>用一句话点出这一讲要解决的问题。</p>
    </div>
  </div>

  <div class="card">
    <h3>先观察，再下结论</h3>
    <p>在这一段放核心叙述。数学式子写成 <span class="math">f'(x)&gt;0</span>，长公式独占一行：</p>
    <div class="formula">f(x₂) − f(x₁) = f′(ξ)(x₂ − x₁) ≥ 0</div>
  </div>

  <div class="callout tip"><b>读符号：</b>这里补一句最容易忽略的理解要点。</div>

  <button class="secondary complete-btn" type="button" data-complete="s1">标记本节已学完</button>
  <div class="section-done" data-done-for="s1"></div>
</section>

<section class="lesson-section" id="s2" data-toc="02 动手试一试" data-short="实验">
  <div class="section-head">
    <div class="section-no">02</div>
    <div><div class="section-kicker">EXPLORE</div>
      <h2>动手试一试</h2>
      <p>参数变化时，图像与数值如何一起改变。</p>
    </div>
  </div>

  <div class="card lab">
    <div class="lab-top">
      <span class="tag orange">动态实验</span>
      <h3>拖动滑块，观察曲线</h3>
      <div class="slider-row">
        <label for="pa">参数 a</label>
        <input id="pa" type="range" min="-3" max="3" step="0.1" value="1"
               data-param="a" data-plot="plot1" data-decimals="1">
        <output data-value-for="a">1.0</output>
      </div>
    </div>
    <div class="plot-box" id="plot1" data-plot='{"fn":"a*x^2","domain":[-3,3],"ylim":12,"legend":[{"color":"#167c75","label":"f(x)"}],"probe":1,"label":"f"}'></div>
  </div>

  <div class="example-tools">
    <button class="text-btn" type="button" data-rigor-compare>并排对照两种解答</button>
    <button class="text-btn" type="button" data-expand="all">展开全部解析</button>
  </div>

  <details class="example">
    <summary><span class="ex-tag">例 1</span>在这里写题目</summary>
    <div class="solution">
      <p>易读版：讲清思路、点出关键一步，给出答案。</p>
      <div class="answer"><b>答：</b>结论。</div>
    </div>
    <details class="rigorous">
      <summary><span class="rigor-tag">考场标准解答</span>可照抄的满分书写</summary>
      <div class="rigor-body">
        <div class="rigor-head">解</div>
        <div class="rigor-step"><div class="n">1</div><div>验证定理条件，写明所用工具。<span class="rigor-basis">依据：定理条件</span></div></div>
        <div class="rigor-step"><div class="n">2</div><div>逐步推导，不跳步。<span class="rigor-basis">依据：定义 / 公式 / 上一步</span></div></div>
        <div class="rigor-conclude"><b>答：</b>与易读版一致的完整结论。</div>
      </div>
    </details>
  </details>

  <button class="secondary complete-btn" type="button" data-complete="s2">标记本节已学完</button>
  <div class="section-done" data-done-for="s2"></div>
</section>
'''


def load_content(path):
    text = Path(path).read_text(encoding="utf-8")
    m = META_RE.search(text)
    meta = {}
    if m:
        try:
            meta = json.loads(m.group(1).strip())
        except json.JSONDecodeError as e:
            sys.exit("[build] cw-meta JSON 解析失败: %s" % e)
        # 保留源文件行号，便于从构建错误定位到 cw.html。
        text = text[:m.start()] + "\n" * m.group().count("\n") + text[m.end():]
    if re.search(r"<!DOCTYPE|<html\b", text, re.I):
        sys.exit("[build] content 文件应只含 <section> 片段与可选 cw-meta，不要写 <html> 外壳。")
    return meta, text


def embed_images(body, base_dir):
    """把 <img src="相对路径"> 内联为 data URI，保证单文件离线。

    返回 (新正文, 统计 dict, 缺失路径列表)。远程地址与 data URI 原样保留。
    先按标签整体切分（引号内的 '>' 不算标签结束），再在标签内替换 src，
    这样 alt/title 里出现 '>' 也不会漏掉图片。
    """
    stats = {"count": 0, "bytes": 0}
    missing = []

    def repl_src(m):
        src = (m.group(3) or "").strip()
        if not src or REMOTE_SRC_RE.match(src):
            return m.group(0)
        p = Path(src)
        if not p.is_absolute():
            p = Path(base_dir) / src
        if not p.is_file():
            missing.append(str(p))
            return m.group(0)
        mime = IMAGE_MIME.get(p.suffix.lower(), "application/octet-stream")
        raw = p.read_bytes()
        stats["count"] += 1
        stats["bytes"] += len(raw)
        b64 = base64.b64encode(raw).decode("ascii")
        q = m.group(2)
        return "%s%sdata:%s;base64,%s%s" % (m.group(1), q, mime, b64, q)

    def repl_tag(m):
        return SRC_ATTR_RE.sub(repl_src, m.group(0))

    return IMG_TAG_RE.sub(repl_tag, body), stats, missing


def sections_of(body):
    out = []
    for m in SECTION_RE.finditer(body):
        sattrs = attrs(m.group(1))
        sid = sattrs.get("id")
        if not sid:
            continue
        out.append({
            "id": sid,
            "toc": sattrs.get("data-toc") or sid,
            "short": sattrs.get("data-short") or "",
            "kicker": sattrs.get("data-kicker") or "",
        })
    return out


def split_toc(label):
    m = re.match(r"^\s*(\d{1,2}|[IVX]{1,4})[\s.、]+(.+)$", label)
    if m:
        return m.group(1), m.group(2).strip()
    return "", label.strip()


def render_katex(body):
    """按公式容器的文本内容渲染，保留容器以外的原文。"""
    formulas = [node for node in Markup(body).elements if MATH_CLASSES.intersection(node.classes)]
    if not formulas:
        return body
    items = []
    for node in formulas:
        if node.inner_end is None or node.children:
            sys.exit("[build] 第 %d 行的公式容器须闭合，内部只写 LaTeX 文本。" % node.line)
        tex = html_lib.unescape(body[node.inner_start:node.inner_end]).strip()
        if not tex:
            sys.exit("[build] 第 %d 行的公式为空。" % node.line)
        items.append({"tex": tex, "display": bool({"formula", "equation"}.intersection(node.classes))})

    script = Path(__file__).resolve().parent / "katex_render.mjs"
    proc = subprocess.run(["node", str(script)], input=json.dumps(items).encode(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        sys.exit("[build] KaTeX 渲染失败：\n" + proc.stderr.decode()[:800])
    pieces = []
    pos = 0
    for node, item, result in zip(formulas, items, json.loads(proc.stdout)):
        if "error" in result:
            sys.exit("[build] 第 %d 行公式「%s」渲染失败：%s" %
                     (node.line, item["tex"][:120], result["error"]))
        pieces.extend((body[pos:node.inner_start], result["html"]))
        pos = node.inner_end
    pieces.append(body[pos:])
    print("[build] KaTeX 渲染 %d 个公式" % len(formulas))
    return "".join(pieces)


def build_nav(sections):
    toc = []
    for idx, s in enumerate(sections):
        num, label = split_toc(s["toc"])
        if not num:
            num = "%02d" % (idx + 1)
        toc.append('<a href="#%s" data-toc-for="%s"><span>%s</span>%s</a>' %
                   (s["id"], s["id"], num, html_lib.escape(label)))
    # 底部导航始终列全部章节：模块多时靠 CSS 横向滑动查看，不再截断成 5 个
    nav = []
    for s in sections:
        short = s["short"] or split_toc(s["toc"])[1][:4]
        nav.append('<a href="#%s" data-nav-for="%s"><span>§</span>%s</a>' %
                  (s["id"], s["id"], html_lib.escape(short)))
    return "\n".join(toc), "\n".join(nav), len(sections)


def hero_art(meta):
    raw = meta.get("heroArt")
    if raw:
        return raw if "hero-art" in raw else '<div class="hero-art">%s</div>' % raw
    quote = meta.get("heroQuote") or meta.get("lead") or ""
    notes = meta.get("heroNotes") or []
    notes_html = "".join(
        "<div><b>%s</b>%s</div>" % (html_lib.escape(str(n[0])), html_lib.escape(str(n[1])))
        for n in notes if isinstance(n, (list, tuple)) and len(n) >= 2
    )
    return (
        '<div class="hero-art">'
        '<div class="art-label"><span>THE BIG IDEA</span><span>本课主线</span></div>'
        '<div class="hero-quote">%s</div>'
        '%s'
        '</div>'
    ) % (html_lib.escape(quote), '<div class="art-note">%s</div>' % notes_html if notes_html else "")


def main():
    ap = argparse.ArgumentParser(description="构建单文件交互课件")
    ap.add_argument("--content", help="内容片段 .cw.html")
    ap.add_argument("--meta", help="额外的 meta.json（覆盖片段内 cw-meta）")
    ap.add_argument("--out", help="输出 HTML 路径")
    ap.add_argument("--skeleton", help="写出一个起始内容片段后退出")
    ap.add_argument("--embed-images", action="store_true",
                    help="把 <img src> 的本地图片内联为 base64，保持单文件离线")
    ap.add_argument("--image-base", help="图片相对路径的基准目录（默认取 --content 所在目录）")
    ap.add_argument("--katex", action="store_true",
                    help="把容器内的 LaTeX 用 KaTeX 渲染成静态 HTML（并内联 katex.min.css 与字体）")
    args = ap.parse_args()

    if args.skeleton:
        Path(args.skeleton).write_text(SKELETON, encoding="utf-8")
        print("[build] 起始片段已写入: %s" % args.skeleton)
        return
    if not args.content or not args.out:
        sys.exit("[build] 需要 --content 与 --out（或用 --skeleton 生成起始片段）")

    meta, body = load_content(args.content)
    if args.katex:
        body = render_katex(body)
    if args.meta:
        meta.update(json.loads(Path(args.meta).read_text(encoding="utf-8")))

    # <summary> 是 flex 容器，裸上下标会被拆散 → 构建时自动包 .ex-title
    n_bare = has_bare_subsup_in_summary(body)
    if n_bare:
        body = autofix_summary(body)
        print("[build] 自动修正 %d 处 <summary> 裸上下标（已包 .ex-title）" % n_bare)

    img_stats = None
    if args.embed_images:
        base = Path(args.image_base) if args.image_base else Path(args.content).resolve().parent
        body, img_stats, img_missing = embed_images(body, base)
        if img_missing:
            sys.exit("[build] 以下图片找不到，无法内嵌（检查路径或加 --image-base）：\n  "
                     + "\n  ".join(img_missing))
    sections = sections_of(body)
    if not sections:
        sys.exit("[build] 没有找到带 id 的 <section class=\"lesson-section\">。")

    toc_html, nav_html, nav_count = build_nav(sections)
    checkable = len(re.findall(r'data-complete="', body)) or len(sections)
    art = hero_art(meta)
    hero_meta = meta.get("heroMeta") or []
    if isinstance(hero_meta, list):
        hero_meta = "".join("<span>%s</span>" % html_lib.escape(str(x)) for x in hero_meta)
    else:
        hero_meta = str(hero_meta)

    tpl = (ASSETS / "page.template.html").read_text(encoding="utf-8")
    css = (ASSETS / "theme.css").read_text(encoding="utf-8")
    if args.katex:
        css = (ASSETS / "katex.inline.css").read_text(encoding="utf-8") + "\n" + css
    js = (ASSETS / "courseware.js").read_text(encoding="utf-8")
    custom_style = meta.get("customStyle", "")
    custom_script = meta.get("customScript", "")
    if custom_style:
        custom_style = "<style>\n%s\n</style>" % custom_style
    if custom_script:
        custom_script = "<script>\n%s\n</script>" % custom_script

    values = {
        "TITLE": html_lib.escape(str(meta.get("title") or "交互课件")),
        "CSS": css,
        "CUSTOM_STYLE": custom_style,
        "BRAND_MARK": html_lib.escape(str(meta.get("brandMark") or "f")),
        "BRAND": html_lib.escape(str(meta.get("brand") or "交互课件")),
        "EYEBROW": html_lib.escape(str(meta.get("eyebrow") or "Interactive Lesson")),
        "H1": str(meta.get("h1") or "交互课件"),
        "LEAD": str(meta.get("lead") or ""),
        "HERO_META": hero_meta,
        "HERO_ART_BLOCK": art,
        "HERO_SINGLE": "" if art else " hero-single",
        "FIRST_ID": sections[0]["id"],
        "TOC": toc_html,
        "SECTIONS": body,
        "TOTAL": str(checkable),
        "BOTTOM_NAV": nav_html,
        "NAV_COUNT": str(max(1, nav_count)),
        "FOOTER_TITLE": html_lib.escape(str(meta.get("footerTitle") or meta.get("title") or "")),
        "FOOTER_TEXT": html_lib.escape(str(meta.get("footerText") or "")),
        "FOOTER_NOTE": html_lib.escape(str(meta.get("footerNote") or "单文件离线课件")),
        "PROGRESS_KEY": html_lib.escape(str(meta.get("progressKey") or "cw-lesson-v1")),
        "JS": js,
        "CUSTOM_SCRIPT": custom_script,
    }
    out_html = tpl
    for key, val in values.items():
        out_html = out_html.replace("{{%s}}" % key, val)
    left = re.findall(r"\{\{[A-Z_]+\}\}", out_html)
    if left:
        sys.exit("[build] 模板存在未替换占位符: %s" % sorted(set(left)))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    print("[build] 输出: %s" % out_path)
    print("[build] 章节 %d 个 / 目录 %d 项 / 底部导航 %d 项 / %.1f KB" %
          (len(sections), len(sections), nav_count, out_path.stat().st_size / 1024))
    if img_stats is not None:
        print("[build] 内嵌图片 %d 张 / 原始 %.1f KB（已转 base64）" %
              (img_stats["count"], img_stats["bytes"] / 1024))


if __name__ == "__main__":
    main()
