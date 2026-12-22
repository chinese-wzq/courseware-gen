#!/usr/bin/env python3
"""把教案/课件源文件抽成纯文本大纲，供模型编写内容片段时参考。

支持 PDF（pdftotext）、PPTX / DOCX（zip+XML，纯标准库）、MD / TXT / HTML。
用法: python3 extract_source.py <源文件> [--out 大纲.md] [--max-chars 40000]
"""
import argparse
import html
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

# Adobe Symbol 字体的私有区编码（PDF 里数学符号常被抽成 U+F0xx）
SYMBOL = {
    0x22: "∀", 0x24: "∃", 0x2A: "∗", 0x2D: "−", 0x5C: "∴",
    0x61: "α", 0x62: "β", 0x63: "χ", 0x64: "δ", 0x65: "ε", 0x66: "φ",
    0x67: "γ", 0x68: "η", 0x69: "ι", 0x6A: "ϕ", 0x6B: "κ", 0x6C: "λ",
    0x6D: "μ", 0x6E: "ν", 0x6F: "ο", 0x70: "π", 0x71: "θ", 0x72: "ρ",
    0x73: "σ", 0x74: "τ", 0x75: "υ", 0x77: "ω", 0x78: "ξ", 0x79: "ψ", 0x7A: "ζ",
    0xA2: "′", 0xA3: "≤", 0xA5: "∞", 0xA7: "♣", 0xAB: "↔", 0xAC: "←",
    0xAD: "↑", 0xAE: "→", 0xAF: "↓", 0xB0: "°", 0xB1: "±", 0xB2: "″",
    0xB3: "≥", 0xB4: "×", 0xB5: "∝", 0xB6: "∂", 0xB7: "·", 0xB8: "÷",
    0xB9: "≠", 0xBA: "≡", 0xBB: "≈", 0xBC: "…", 0xBD: "|", 0xC6: "∅",
    0xC7: "∩", 0xC8: "∪", 0xC9: "⊃", 0xCA: "⊇", 0xCC: "⊂", 0xCD: "⊆",
    0xCE: "∈", 0xCF: "∉", 0xD0: "∠", 0xD1: "∇", 0xD5: "∏", 0xD6: "√",
    0xD7: "·", 0xD8: "¬", 0xD9: "∧", 0xDA: "∨", 0xDB: "⇔", 0xDC: "⇐",
    0xDD: "⇑", 0xDE: "⇒", 0xDF: "⇓", 0xE5: "∑",
    0xE6: "⎛", 0xE7: "⎜", 0xE8: "⎝", 0xF6: "⎛", 0xF7: "⎜", 0xF8: "⎝",
    0xEC: "{", 0xED: "{", 0xEE: "}",
}
MATH_FIX = {"": "∈", "": "⇔", "": "⇒", "": "≥", "": "≤",
            "": "≠", "": "≡", "": "∞", "": "π", "": "ξ",
            "": "°", "": "±", "": "·"}


def normalize(s):
    out = []
    for ch in s:
        cp = ord(ch)
        if 0xF000 <= cp <= 0xF0FF and (cp - 0xF000) in SYMBOL:
            out.append(SYMBOL[cp - 0xF000])
        elif ch in MATH_FIX:
            out.append(MATH_FIX[ch])
        else:
            out.append(ch)
    s = "".join(out)
    s = s.replace("\u3000", " ")
    s = re.sub(r"[ \t]{3,}", "  ", s)
    s = re.sub(r"\n{4,}", "\n\n\n", s)
    return s


def from_pdf(path):
    if not shutil.which("pdftotext"):
        sys.exit("[extract] 需要 pdftotext（poppler-utils）来解析 PDF")
    raw = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
                         capture_output=True, check=True).stdout.decode("utf-8", "replace")
    parts = []
    for i, page in enumerate(raw.split("\f"), 1):
        page = normalize(page).strip()
        if page:
            parts.append("## 第 %d 页\n\n%s" % (i, page))
    return "\n\n".join(parts)


A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def from_pptx(path):
    z = zipfile.ZipFile(path)
    names = [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
    names.sort(key=lambda n: int(re.search(r"slide(\d+)", n).group(1)))
    parts = []
    pic_count = 0
    for n in names:
        idx = int(re.search(r"slide(\d+)", n).group(1))
        xml = z.read(n)
        pic_count += xml.count(b"<p:pic>")
        root = ET.fromstring(xml)
        lines = []
        for para in root.iter(A + "p"):
            txt = "".join(t.text or "" for t in para.iter(A + "t")).strip()
            if txt:
                lines.append(normalize(txt))
        if lines:
            parts.append("## 第 %d 张幻灯片\n\n%s" % (idx, "\n".join(lines)))
    if pic_count > len(names) * 3:
        parts.insert(0, "> 注意：该 PPT 含大量图片对象（%d 个），公式很可能是图片而非文字，"
                        "文本抽取会不完整。请结合上下文与学科常识补全公式，并在课件中标注「课堂补充」。" % pic_count)
    return "\n\n".join(parts)


def from_docx(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for para in root.iter(W + "p"):
        txt = "".join(t.text or "" for t in para.iter(W + "t")).strip()
        if txt:
            lines.append(normalize(txt))
    return "\n\n".join(lines)


def from_text(path):
    s = Path(path).read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm"):
        s = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", s, flags=re.S | re.I)
        s = re.sub(r"<[^>]+>", "\n", s)
        s = html.unescape(s)
    return normalize(s)


def main():
    ap = argparse.ArgumentParser(description="教案/课件源文件转文本大纲")
    ap.add_argument("source", help="PDF / PPTX / DOCX / MD / TXT / HTML")
    ap.add_argument("--out", help="输出 markdown 路径（默认打印到 stdout）")
    ap.add_argument("--max-chars", type=int, default=40000)
    args = ap.parse_args()
    p = Path(args.source)
    if not p.exists():
        sys.exit("[extract] 文件不存在: %s" % p)
    ext = p.suffix.lower()
    if ext == ".pdf":
        text = from_pdf(p)
    elif ext == ".pptx":
        text = from_pptx(p)
    elif ext == ".docx":
        text = from_docx(p)
    elif ext in (".md", ".txt", ".html", ".htm"):
        text = from_text(p)
    else:
        sys.exit("[extract] 不支持的格式: %s" % ext)
    text = text[:args.max_chars].strip() + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("[extract] 已写出 %s（%d 字符）" % (args.out, len(text)))
    else:
        print(text)


if __name__ == "__main__":
    main()
