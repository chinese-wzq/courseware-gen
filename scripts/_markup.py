"""课件 HTML 的节点、子树和源码位置，供构建与质检共用。"""
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID_TAGS = set("area base br col embed hr img input link meta param source track wbr".split())
MATH_CLASSES = {"math", "formula", "equation"}


@dataclass
class Element:
    tag: str
    attrs: dict
    line: int
    inner_start: int
    inner_end: int = None
    children: list = field(default_factory=list)

    @property
    def classes(self):
        return self.attrs.get("class", "").split()

    def descendants(self, skip_examples=False):
        for child in self.children:
            if skip_examples and child.tag == "details" and "example" in child.classes:
                continue
            yield child
            yield from child.descendants(skip_examples)


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", source)]
        self.root = Element("", {}, 1, 0, len(source))
        self.stack = [self.root]
        self.elements = []
        self.feed(source)
        self.close()

    def source_offset(self):
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        start = self.source_offset()
        end = start + len(self.get_starttag_text())
        node = Element(tag, {k: v or "" for k, v in attrs}, self.getpos()[0], end)
        self.stack[-1].children.append(node)
        self.elements.append(node)
        if tag in VOID_TAGS:
            node.inner_end = end
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            node = self.stack.pop()
            node.inner_end = node.inner_start

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                self.stack[i].inner_end = self.source_offset()
                del self.stack[i:]
                return
