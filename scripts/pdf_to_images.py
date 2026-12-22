#!/usr/bin/env python3
"""把 PDF 一键渲染为逐页图片，并生成图片清单、总览图和子代理转录提示词。

输出面向「低价多模态子代理读图转录」流程：子代理只需读取清单与提示词，
逐页打开图片，写出结构化 Markdown 转录稿。
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def pdf_page_count(pdf: Path) -> int:
    result = subprocess.run(
        ["pdfinfo", str(pdf)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    match = re.search(r"^Pages:\s+(\d+)\s*$", result.stdout, re.M)
    if not match:
        raise RuntimeError(f"无法从 pdfinfo 读取页数：{pdf}")
    return int(match.group(1))


def image_meta(path: Path, page: int) -> dict:
    meta = {"page": page, "path": str(path), "size_bytes": path.stat().st_size}
    try:
        from PIL import Image
        with Image.open(path) as im:
            meta["width"], meta["height"] = im.size
    except Exception:
        meta["width"] = None
        meta["height"] = None
    return meta


def make_contact_sheet(images: list[dict], out: Path, cols: int, thumb_w: int) -> Path | None:
    if not images:
        return None
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None

    with Image.open(images[0]["path"]) as first:
        ratio = first.height / first.width if first.width else 0.5625
    thumb_h = max(80, int(thumb_w * ratio))
    cell_h = thumb_h + 26
    rows = math.ceil(len(images) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * cell_h), "white")
    draw = ImageDraw.Draw(sheet)

    for index, item in enumerate(images):
        col, row = index % cols, index // cols
        with Image.open(item["path"]) as raw:
            im = raw.convert("RGB")
            im.thumbnail((thumb_w - 8, thumb_h - 4))
            x = col * thumb_w + (thumb_w - im.width) // 2
            y = row * cell_h + 2
            sheet.paste(im, (x, y))
        draw.text(
            (col * thumb_w + 6, row * cell_h + thumb_h + 4),
            f"p{item['page']}",
            fill=(23, 59, 63),
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)
    return out


def build_prompt(
    manifest_path: Path,
    transcript_path: Path,
    image_count: int,
    contact_sheet: Path | None,
) -> str:
    overview = f"- 先看总览图：`{contact_sheet}`" if contact_sheet else "- 本批次未生成总览图"
    return rf"""# 课件视觉转录任务

你只负责**逐页转录**，不做教学设计、不补例题、不纠正原文、不生成 HTML。

## 输入
- 图片清单：`{manifest_path}`
{overview}
- 逐页图片：清单中 `images` 数组内的全部 `{image_count}` 个路径
- 输出文件：`{transcript_path}`

## 操作要求
1. 先读图片清单，确认页数与全部图片路径。
2. 用图像读取能力逐页打开**每一张**图片；不允许根据文件名猜测内容，不允许跳页。
3. 对每页按原顺序记录：标题、正文、公式、图示/表格、例题与解答、备注、无法辨认之处。
4. 公式写 **LaTeX**，用 `$...$` 或 `$$...$$` 包住（教案构建时由 KaTeX 渲染，写法与 `math.md` 一致）：
   分式 `\frac`、根号 `\sqrt`、积分上下限 `\int_a^b`。不要用 `1/x`、`x^2`、`sqrt()` 这类纯文本，
   也不要用 Unicode 字符拼上下限。例如 `$\kappa=\left|\mathrm d\theta/\mathrm d s\right|$`。
5. 看不清或被遮挡的内容写 `[无法辨认：说明原因与所在位置]`；不得猜测成确定原文。
   只有能从同页推导过程明确恢复时，才写 `[按上下文还原：...]`。
6. 不添加「课堂补充」，不总结规律，不改写结论，不把多页合并。
7. 转录完成后，用文件写入能力把结果写到输出文件，并返回简短完成报告：
   输出路径、已读页数、无法辨认页、疑似公式缺失页。

## Markdown 输出格式
```
# 课件视觉转录

> 来源：图片清单中的 source_pdf
> 页数：N

## 第 1 页
- 标题：
- 正文：
- 公式：
  - `...`
- 图示 / 表格：
- 例题与解答：
- 备注：
- 无法辨认：

## 第 2 页
...

## 覆盖核对
- 已读页数：N / N
- 无法辨认页：...
- 疑似公式缺失页：...
- 备注：...
```

空白页、目录页、致谢页也必须保留对应章节并说明。
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="PDF → 逐页图片 + 转录清单 + 子代理提示词")
    parser.add_argument("pdf", type=Path, help="源 PDF 路径")
    parser.add_argument("--outdir", type=Path, help="图片输出目录，默认在 PDF 旁生成 <文件名>_images")
    parser.add_argument("--prefix", default="slide", help="图片文件名前缀，默认 slide")
    parser.add_argument("--format", choices=("jpg", "png"), default="jpg", help="图片格式，默认 jpg")
    parser.add_argument("--dpi", type=int, default=150, help="渲染分辨率，默认 150")
    parser.add_argument("--jpeg-quality", type=int, default=90, help="JPG 质量 1-100，默认 90")
    parser.add_argument("--first", type=int, help="起始页，默认 1")
    parser.add_argument("--last", type=int, help="结束页，默认最后一页")
    parser.add_argument("--force", action="store_true", help="覆盖同前缀的旧图片与清单")
    parser.add_argument("--timeout", type=float, default=300.0, help="渲染超时秒数，默认 300")
    parser.add_argument("--manifest", type=Path, help="清单路径，默认 <outdir>/manifest.json")
    parser.add_argument("--prompt", type=Path, help="提示词路径，默认 <outdir>/subagent_prompt.md")
    parser.add_argument("--transcript", type=Path, help="子代理输出转录稿路径，默认 <outdir>/visual-transcript.md")
    parser.add_argument("--contact-cols", type=int, default=4, help="总览图列数，默认 4")
    parser.add_argument("--contact-width", type=int, default=240, help="总览图单页宽度，默认 240px")
    parser.add_argument("--no-contact-sheet", dest="contact_sheet", action="store_false", help="不生成总览图")
    args = parser.parse_args()

    pdf = args.pdf.expanduser().resolve()
    if not pdf.is_file():
        parser.error(f"PDF 不存在：{pdf}")
    if pdf.suffix.lower() != ".pdf":
        parser.error(f"输入文件不是 PDF：{pdf}")
    if any(char in args.prefix for char in "\\/*?[]:"):
        parser.error("prefix 不能包含路径分隔符或通配符")
    if args.dpi < 72:
        parser.error("dpi 不能小于 72")
    if not 1 <= args.jpeg_quality <= 100:
        parser.error("jpeg-quality 必须在 1 到 100 之间")
    if args.contact_cols < 1 or args.contact_width < 80:
        parser.error("contact-cols 至少为 1，contact-width 至少为 80")
    if shutil.which("pdftoppm") is None or shutil.which("pdfinfo") is None:
        parser.error("未找到 Poppler 工具 pdfinfo / pdftoppm")

    try:
        total_pages = pdf_page_count(pdf)
    except Exception as exc:
        print(f"[pdf_to_images] {exc}", file=sys.stderr)
        return 1

    first = args.first or 1
    last = args.last or total_pages
    if not (1 <= first <= last <= total_pages):
        parser.error(f"页码范围无效：{first}-{last}，PDF 共 {total_pages} 页")

    outdir = (args.outdir or pdf.parent / f"{pdf.stem}_images").expanduser().resolve()
    if outdir.exists() and not outdir.is_dir():
        parser.error(f"输出路径已存在但不是目录：{outdir}")
    outdir.mkdir(parents=True, exist_ok=True)

    ext = args.format
    pattern = f"{args.prefix}-*.{ext}"
    existing = sorted(outdir.glob(pattern))
    if existing and not args.force:
        parser.error(f"输出目录已有 {len(existing)} 张同前缀图片，使用 --force 覆盖：{outdir}")
    if existing and args.force:
        for stale in existing:
            stale.unlink()

    cmd = ["pdftoppm", "-f", str(first), "-l", str(last), "-r", str(args.dpi)]
    if ext == "jpg":
        cmd += ["-jpeg", "-jpegopt", f"quality={args.jpeg_quality}"]
    else:
        cmd += ["-png"]
    cmd += [str(pdf), str(outdir / args.prefix)]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=args.timeout,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            raise RuntimeError(f"pdftoppm 失败（退出码 {result.returncode}）：{detail}")
    except subprocess.TimeoutExpired:
        print(f"[pdf_to_images] 渲染超时（{args.timeout:g} 秒）", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"[pdf_to_images] {exc}", file=sys.stderr)
        return 1

    generated = []
    for path in sorted(outdir.glob(pattern)):
        match = re.search(r"-(\d+)\." + re.escape(ext) + r"$", path.name)
        if match:
            page = int(match.group(1))
            if first <= page <= last:
                generated.append(image_meta(path, page))
    generated.sort(key=lambda item: item["page"])

    expected = last - first + 1
    if len(generated) != expected:
        print(
            f"[pdf_to_images] 图片数量不符：期望 {expected} 张，实际 {len(generated)} 张",
            file=sys.stderr,
        )
        return 1

    manifest_path = (args.manifest or outdir / "manifest.json").expanduser().resolve()
    prompt_path = (args.prompt or outdir / "subagent_prompt.md").expanduser().resolve()
    transcript_path = (args.transcript or outdir / "visual-transcript.md").expanduser().resolve()
    for path in (manifest_path, prompt_path, transcript_path):
        path.parent.mkdir(parents=True, exist_ok=True)

    contact_sheet = None
    if args.contact_sheet:
        contact_sheet = make_contact_sheet(
            generated,
            outdir / "contact-sheet.jpg",
            args.contact_cols,
            args.contact_width,
        )

    manifest = {
        "source_pdf": str(pdf),
        "outdir": str(outdir),
        "prefix": args.prefix,
        "dpi": args.dpi,
        "format": ext,
        "jpeg_quality": args.jpeg_quality if ext == "jpg" else None,
        "page_count": total_pages,
        "first": first,
        "last": last,
        "image_count": len(generated),
        "contact_sheet": str(contact_sheet) if contact_sheet else None,
        "transcript_md": str(transcript_path),
        "prompt_md": str(prompt_path),
        "images": generated,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prompt_path.write_text(
        build_prompt(manifest_path, transcript_path, len(generated), contact_sheet),
        encoding="utf-8",
    )

    print(f"[pdf_to_images] 已生成 {len(generated)} 张图片：{outdir}")
    if contact_sheet:
        print(f"[pdf_to_images] 总览图 {contact_sheet}")
    print(f"[pdf_to_images] 清单 {manifest_path}")
    print(f"[pdf_to_images] 子代理提示词 {prompt_path}")
    print(f"[pdf_to_images] 转录输出目标 {transcript_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
