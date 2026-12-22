#!/usr/bin/env python3
"""构建前的内容规范化：把已知会让布局破相的写法自动修正。

目前只有一条规则：
`<summary>` 是 flex 容器（见 theme.css），直接写 `<sub>/<sup>` 会被拆成独立的
flex item，积分上下限之类的上下标就会散架。把题干整体包进
`<span class="ex-title">`，只让前置标签（.ex-tag / .tag / .rigor-tag）留作独立项。

build.py 在产出前调用 autofix_summary()；check.py 用 has_bare_subsup_in_summary()
判断产物里是否还有漏网的（有就说明没走 build.py 的构建链路）。
"""
import re

# 开标签也要避开属性值里的 '>'：允许引号内任意字符
_ATTRS = r'(?:"[^"]*"|\'[^\']*\'|[^>"\'])*'
SUMMARY_RE = re.compile(r'(<summary\b' + _ATTRS + r'>)(.*?)</summary>', re.S | re.I)

# 题干前面的独立小标签（例 6 / 课堂补充 / 考场标准解答），保留它们不被包裹
LEAD_TAG_RE = re.compile(
    r'^(?:\s*<span\s+class="(?:ex-tag|tag|rigor-tag)"[^>]*>.*?</span>)+', re.S | re.I)

# 会变成独立 flex item 的写法
SUBSUP_RE = re.compile(r'<sub\b|<sup\b', re.I)
WRAPPED_RE = re.compile(r'class="(?:ex-title|rigor-title)"')


def _fix_inner(inner):
    if WRAPPED_RE.search(inner) or not SUBSUP_RE.search(inner):
        return inner
    lead = LEAD_TAG_RE.match(inner)
    head = lead.group(0) if lead else ''
    rest = inner[len(head):].strip()
    if not rest:
        return inner
    return '%s<span class="ex-title">%s</span>' % (head, rest)


def autofix_summary(text):
    """给 <summary> 里的裸上下标套一层 .ex-title，返回新文本。"""
    def repl(m):
        return '%s%s</summary>' % (m.group(1), _fix_inner(m.group(2)))
    return SUMMARY_RE.sub(repl, text)


def has_bare_subsup_in_summary(text):
    """统计仍未被 .ex-title 包裹、却含上下标的 <summary> 数量。"""
    n = 0
    for m in SUMMARY_RE.finditer(text):
        inner = m.group(2)
        if not WRAPPED_RE.search(inner) and SUBSUP_RE.search(inner):
            n += 1
    return n


if __name__ == '__main__':
    import sys
    print(autofix_summary(sys.stdin.read()))
