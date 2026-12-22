#!/usr/bin/env python3
"""把 katex.min.css 里的字体文件内联成 base64，产出 assets/katex.inline.css（单文件离线用）。"""
import base64
import re
import sys
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / "node_modules" / "katex" / "dist"
OUT = Path(__file__).resolve().parent.parent / "assets" / "katex.inline.css"


def main():
    css = (DIST / "katex.min.css").read_text(encoding="utf-8")
    urls = sorted(set(re.findall(r'fonts/[A-Za-z_0-9.\-]+\.woff2', css)))
    total = 0
    for u in urls:
        f = DIST / u
        if not f.exists():
            print("缺失", u, file=sys.stderr)
            continue
        b64 = base64.b64encode(f.read_bytes()).decode()
        total += len(b64)
        css = css.replace(u, "data:font/woff2;base64," + b64)
    # 只保留 woff2 的 src，去掉 woff/ttf 备选项，减小体积
    css = re.sub(r',url\(data:font/(?:woff|ttf)[^)]*\)', "", css)
    OUT.write_text(css, encoding="utf-8")
    print("写入", OUT, f"({OUT.stat().st_size/1024:.0f} KB, 内联 {len(urls)} 个字体)")


if __name__ == "__main__":
    main()
