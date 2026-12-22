#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MinerU 批量 OCR：干净帧 / 原始 PDF → Markdown + LaTeX（带漏识别告警）。

定位：只负责「把像素读成字」这一半。不判断这是 PPT 还是板书、不判断哪里被遮挡、
不写「无法辨认」——这些仍归主模型或视觉子代理。所以本脚本的产出是**待核材料**，
不是转录稿成品。

用法：
    python3 mineru_ocr.py <文件或目录...> -o <输出目录> [--model vlm|pipeline] [--clean]

Token 解析顺序：环境变量 MINERU_TOKEN → .env（技能根，其次当前目录）→ ~/.workbuddy/mineru_token → 报错退出。

输出：
    <out>/<文件名>/full.md            MinerU 原始 Markdown
    <out>/<文件名>/full.clean.md      去掉图占位符与 PPT 界面词的版本（--clean）
    <out>/<文件名>/<id>_content_list.json   带 bbox 的结构块
    <out>/manifest.json               每份文件：页数/字数/告警，供主模型决定回看哪几页
"""
import argparse
import glob
import io
import json
import os
import re
import sys
import time
import zipfile

import requests

BASE = "https://mineru.net/api/v4"
BATCH_LIMIT = 50
SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.expanduser("~/.workbuddy/mineru_token")

# PPT/播放器界面残留，MinerU 会把它们当正文读出来
CHROME_PAT = [
    r"^!\[\]\(images/.*\)$",
    r"单击此处添加备注",
    r"^幻灯片第\s*\d+\s*张",
    r"^中文\s*[（(]\s*中国\s*[)）]",
    r"^#*\s*20\d\d-\d\d-\d\d\s+\d\d:\d\d",
]
CHROME_RE = re.compile("|".join(CHROME_PAT))


def dotenv_token(path):
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return ""
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        if k.strip() != "MINERU_TOKEN":
            continue
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        if v:
            return v
    return ""


def token():
    t = os.environ.get("MINERU_TOKEN", "").strip()
    if t:
        return t
    for p in (os.path.join(SKILL_ROOT, ".env"), os.path.join(os.getcwd(), ".env")):
        if os.path.isfile(p):
            t = dotenv_token(p)
            if t:
                return t
    # 向后兼容兜底：旧位置 ~/.workbuddy/mineru_token
    if os.path.isfile(TOKEN_FILE):
        t = open(TOKEN_FILE).read().strip()
        if t:
            return t
    sys.exit(
        "缺少 MinerU token。请优先执行：\n"
        "  export MINERU_TOKEN=sk-...\n"
        f"  或在 {SKILL_ROOT}/.env 或当前目录 .env 写入 MINERU_TOKEN=sk-...\n"
        f"（旧位置 {TOKEN_FILE} 仍作为兜底可用）"
    )


def hdr(tk):
    return {"Content-Type": "application/json", "Authorization": f"Bearer {tk}"}


def collect(args):
    out = []
    for a in args:
        if os.path.isdir(a):
            for ext in ("*.jpg", "*.jpeg", "*.png", "*.pdf"):
                out += sorted(glob.glob(os.path.join(a, ext)))
        elif os.path.isfile(a):
            out.append(a)
        else:
            print(f"  跳过（不存在）: {a}")
    return out


def submit(files, tk, model, ocr, lang):
    payload = {
        "files": [
            {"name": os.path.basename(f), "data_id": os.path.basename(f)[:100], "is_ocr": ocr}
            for f in files
        ],
        "model_version": model,
        "enable_formula": True,
        "enable_table": True,
        "language": lang,
    }
    r = requests.post(f"{BASE}/file-urls/batch", headers=hdr(tk), json=payload, timeout=60)
    j = r.json()
    if j.get("code") != 0:
        sys.exit(f"申请上传链接失败: {j}")
    return j["data"]["batch_id"], j["data"]["file_urls"]


def upload(files, urls):
    for f, u in zip(files, urls):
        with open(f, "rb") as fh:
            r = requests.put(u, data=fh, timeout=600)
        if r.status_code != 200:
            sys.exit(f"上传失败 {f}: HTTP {r.status_code}")


def poll(batch_id, tk, timeout=1800):
    t0, last = time.time(), ""
    while time.time() - t0 < timeout:
        d = requests.get(f"{BASE}/extract-results/batch/{batch_id}", headers=hdr(tk), timeout=60).json()
        if d.get("code") == 0:
            rs = d["data"].get("extract_result", [])
            brief = ", ".join(f"{x['file_name']}:{x['state']}" for x in rs)
            if brief != last:
                print(f"    [{time.time()-t0:5.1f}s] {brief}", flush=True)
                last = brief
            if rs and all(x["state"] in ("done", "failed") for x in rs):
                return rs
        time.sleep(3)
    sys.exit("轮询超时（>30min）")


def gap_report(dest):
    """同一行出现超宽横向空隙 => 该处可能有内容没被识别（遮挡/反光/太模糊）。

    MinerU 遇到被挡住的内容会直接跳过，不报错；这是它最危险的失败模式。
    bbox 为 0–1000 归一化坐标。
    """
    cl = glob.glob(os.path.join(dest, "*_content_list.json"))
    if not cl:
        return []
    try:
        raw = json.load(open(cl[0]))
    except Exception:
        return []
    # 只留「读得懂字」的块：图片/图注本来就会占一大片，窄块（校徽、页码）不参与拼接
    blocks = [
        b
        for b in raw
        if b.get("bbox")
        and b.get("type") not in ("image", "figure")
        and b["bbox"][2] - b["bbox"][0] >= 80
    ]
    rows = {}
    for b in blocks:
        x0, y0, x1, y1 = b["bbox"]
        rows.setdefault(round((y0 + y1) / 2 / 30), []).append((x0, x1))
    warn = []
    for key in sorted(rows):
        spans = sorted(rows[key])
        for (_, a1), (b0, _) in zip(spans, spans[1:]):
            if b0 - a1 > 180:
                warn.append(f"行 y≈{key*30}: x {a1}~{b0} 有 {b0-a1} 宽空隙，疑似漏识别")
                break
    return warn


def clean_md(text):
    kept, dropped = [], 0
    for line in text.splitlines():
        if CHROME_RE.search(line.strip()):
            dropped += 1
            continue
        kept.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip() + "\n"
    return out, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", help="图片/PDF 文件，或包含它们的目录")
    ap.add_argument("-o", "--out", default="/tmp/mineru_ocr")
    ap.add_argument("--model", default="vlm", choices=["vlm", "pipeline"])
    ap.add_argument("--no-ocr", action="store_true", help="纯电子版 PDF 可关；扫描件/帧图别关")
    ap.add_argument("--lang", default="ch")
    ap.add_argument("--clean", action="store_true", help="另存 full.clean.md（去图占位符与 PPT 界面词）")
    ap.add_argument("--keep-zip", action="store_true")
    a = ap.parse_args()

    tk = token()
    os.makedirs(a.out, exist_ok=True)
    todo = collect(a.paths)
    if not todo:
        sys.exit("没有可处理的文件")

    manifest, t0 = [], time.time()
    for i in range(0, len(todo), BATCH_LIMIT):
        chunk = todo[i : i + BATCH_LIMIT]
        print(f"[批次 {i//BATCH_LIMIT+1}] {len(chunk)} 个文件, model={a.model}")
        bid, urls = submit(chunk, tk, a.model, not a.no_ocr, a.lang)
        upload(chunk, urls)
        for x in poll(bid, tk):
            name = os.path.splitext(x["file_name"])[0]
            if x["state"] != "done":
                print(f"  ✗ {x['file_name']}: {x.get('err_msg')}")
                manifest.append({"file": x["file_name"], "state": "failed", "err": x.get("err_msg")})
                continue
            dest = os.path.join(a.out, name)
            os.makedirs(dest, exist_ok=True)
            content = requests.get(x["full_zip_url"], timeout=300).content
            if a.keep_zip:
                open(os.path.join(a.out, name + ".zip"), "wb").write(content)
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                zf.extractall(dest)

            md_path = os.path.join(dest, "full.md")
            text = open(md_path, encoding="utf-8").read()
            # PDF 是矢量文本，不存在「被挡住」，只有帧图才需要漏识别告警
            is_img = os.path.splitext(x["file_name"])[1].lower() != ".pdf"
            gaps = gap_report(dest) if is_img else []
            dropped = 0
            if a.clean:
                cleaned, dropped = clean_md(text)
                open(os.path.join(dest, "full.clean.md"), "w", encoding="utf-8").write(cleaned)

            warns = list(gaps)
            if len(text.strip()) < 20:
                warns.append("几乎没读到内容：可能是空白页，也可能整页没识别出来")
            note = f"已剔除 {dropped} 行图占位符/PPT 界面词" if dropped else ""

            print(f"  ✓ {md_path}  {len(text)} 字" + (f"（{note}）" if note else ""))
            for w in warns:
                print(f"    ⚠ {w}")
            manifest.append(
                {
                    "file": x["file_name"],
                    "state": "done",
                    "md": md_path,
                    "clean_md": os.path.join(dest, "full.clean.md") if a.clean else None,
                    "chars": len(text),
                    "dropped_lines": dropped,
                    "warnings": warns,
                }
            )

    mpath = os.path.join(a.out, "manifest.json")
    json.dump(manifest, open(mpath, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    bad = [m for m in manifest if m["state"] == "failed" or m.get("warnings")]
    print(f"\n完成 {len(manifest)} 个文件，{time.time()-t0:.1f}s → {mpath}")
    if bad:
        print(f"⚠ {len(bad)} 个文件有告警，这些页必须回看原图核对：")
        for m in bad:
            print(f"   - {m['file']}")


if __name__ == "__main__":
    main()
