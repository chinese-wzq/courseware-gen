#!/usr/bin/env python3
"""取帧工作台本地服务

为什么要它，而不是 python3 -m http.server：
  1. <video> 拖进度条要 HTTP Range（SimpleHTTPRequestHandler 不支持 206）；
  2. 「取此帧」要真的从视频里抠一张原图出来（ffmpeg -ss），浏览器 canvas 截的是
     解码后的显示尺寸，还可能截到黑帧；
  3. 勾完直接写回 lesson 目录里的 slide-selection.json（带时间戳备份），
     不用再走「下载→搬到目录→改名」那一步。

页面本身是技能里的静态文件 assets/videopick.html，本服务把它和课节目录一起提供出去；
课节目录的现状（视频、fps、已选帧）由 GET /api/state 给出。

只监听 127.0.0.1，无鉴权，别往公网放。

用法：
  python3 scripts/pick_server.py --lesson lessons/1839215 --port 18765
  浏览器打开 http://127.0.0.1:18765/videopick.html
  幕布框选：http://127.0.0.1:18765/box_selector.html?img=<相对课节目录的图片路径>
"""
import argparse
import datetime
import json
import mimetypes
import re
import shutil
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ASSET_PAGES = ("videopick.html", "box_selector.html")

ROOT = Path(".").resolve()
VIDEO = None          # 取自 --video / 自动探测；启动时 remux 成 +faststart
META = {"fps": 25.0, "dur": 0.0}
CAPTURE_SUBDIR = "picks"


def log(*a):
    print(*a, flush=True)


def find_video():
    for name in ("computer.mp4", "video-web.mp4"):
        p = ROOT / name
        if p.exists():
            return p
    hits = sorted(ROOT.glob("*.mp4"))
    return hits[0] if hits else None


def probe(video):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=r_frame_rate:format=duration", "-of", "json", str(video)],
        capture_output=True, text=True)
    try:
        j = json.loads(out.stdout)
        num, den = j["streams"][0]["r_frame_rate"].split("/")
        return {"fps": round(float(num) / float(den), 3), "dur": float(j["format"]["duration"])}
    except Exception:
        return {"fps": 25.0, "dur": 0.0}


def ensure_web_video(video, lesson):
    """moov 在文件末尾时浏览器拖进度条会卡；有 Range 支持也能播，
    但 remux 一份 +faststart 更稳（纯拷贝，几秒）。"""
    dst = lesson / "video-web.mp4"
    if dst.resolve() == video.resolve():
        return video
    if dst.exists() and dst.stat().st_mtime >= video.stat().st_mtime:
        return dst
    if not shutil.which("ffmpeg"):
        return video
    log("[serv] remux +faststart -> %s" % dst.name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-c", "copy",
                    "-movflags", "+faststart", str(dst)], check=False)
    return dst if dst.exists() else video


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # 静默；需要排查时改成 super()

    # ---------------- 静态文件（支持 Range） ----------------
    def do_GET(self):
        rel = self.path.split("?")[0].lstrip("/") or "videopick.html"
        if rel == "api/state":
            return self._state()
        if rel in ASSET_PAGES:
            target = ASSETS / rel
        else:
            target = (ROOT / rel).resolve()
            if not target.is_relative_to(ROOT):
                self.send_error(404, "not found")
                return
        if not target.is_file():
            self.send_error(404, "not found")
            return
        size = target.stat().st_size
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            start, end = 0, size - 1
            if m:
                if m.group(1):
                    start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            if start >= size:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with open(target, "rb") as f:
                f.seek(start)
                remain = length
                while remain > 0:
                    chunk = f.read(min(262144, remain))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remain -= len(chunk)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with open(target, "rb") as f:
            shutil.copyfileobj(f, self.wfile, 262144)

    # ---------------- API ----------------
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception as e:
            return self._json({"ok": False, "error": "bad json: %s" % e}, 400)

        if self.path.startswith("/api/capture"):
            return self._capture(body)
        if self.path.startswith("/api/save"):
            return self._save(body)
        return self._json({"ok": False, "error": "unknown api"}, 404)

    def _json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _state(self):
        """课节目录现状：视频、fps/时长、已选帧（slide-selection.json）。"""
        items = []
        sel = ROOT / "slide-selection.json"
        if sel.is_file():
            try:
                rows = json.loads(sel.read_text(encoding="utf-8"))
            except Exception:
                rows = []
            for q in rows if isinstance(rows, list) else []:
                if not isinstance(q, dict):
                    continue
                img = str(q.get("image") or "")
                if not img:
                    continue
                p = (ROOT / img).resolve()
                if not p.is_relative_to(ROOT) or not p.is_file():
                    continue
                try:
                    t = round(float(q.get("t", 0)), 2)
                except (TypeError, ValueError):
                    continue
                items.append({"t": t, "ct": t, "s": img, "full": img, "manual": True, "on": True})
        return self._json({"title": ROOT.name,
                           "video": VIDEO.name if VIDEO else None,
                           "fps": META["fps"], "dur": META["dur"],
                           "items": items})

    def _capture(self, body):
        if VIDEO is None or not VIDEO.exists():
            return self._json({"ok": False, "error": "这节课没有视频文件"}, 400)
        try:
            t = max(0.0, float(body.get("t", 0)))
        except Exception:
            return self._json({"ok": False, "error": "t 不是数字"}, 400)
        outdir = ROOT / CAPTURE_SUBDIR
        outdir.mkdir(exist_ok=True)
        name = "pick-%08dms.png" % round(t * 1000)
        out = outdir / name
        if not out.exists():
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(VIDEO),
                   "-frames:v", "1", str(out)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0 or not out.exists():
                return self._json({"ok": False, "error": (r.stderr or "ffmpeg 失败").strip()[:300]}, 500)
        log("[capture] %.2fs -> %s" % (t, out.relative_to(ROOT)))
        return self._json({"ok": True, "t": round(t, 2), "image": str(out.relative_to(ROOT))})

    def _save(self, body):
        items = body.get("items") or []
        if not isinstance(items, list) or not items:
            return self._json({"ok": False, "error": "空清单不写盘"}, 400)
        clean = []
        for it in items:
            img = str(it.get("image") or "")
            p = (ROOT / img).resolve()
            if not p.is_relative_to(ROOT) or not p.is_file():
                return self._json({"ok": False, "error": "图片不存在: %s" % img}, 400)
            clean.append({"image": img, "t": round(float(it.get("t", 0)), 1),
                          "group": int(it.get("group", 0))})
        dest = ROOT / "slide-selection.json"
        if dest.exists():
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copy2(dest, ROOT / ("slide-selection.bak-%s.json" % stamp))
        dest.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        log("[save] %d 页 -> %s" % (len(clean), dest.name))
        return self._json({"ok": True, "path": dest.name, "pages": len(clean)})


def main():
    global ROOT, VIDEO
    ap = argparse.ArgumentParser(description="取帧工作台本地服务")
    ap.add_argument("--lesson", required=True, help="课节目录")
    ap.add_argument("--port", type=int, default=18765)
    ap.add_argument("--video", default=None)
    args = ap.parse_args()

    ROOT = Path(args.lesson).resolve()
    if not ROOT.is_dir():
        sys.exit("课节目录不存在: %s" % ROOT)
    VIDEO = find_video() if not args.video else None
    if args.video:
        vp = Path(args.video)
        # 相对路径先按课节目录解析（--video video-web.mp4），再退到当前目录
        cand = (vp if vp.is_absolute() else ROOT / vp).resolve()
        if not cand.exists():
            cand = vp.resolve()
        VIDEO = cand if cand.exists() else None

    if VIDEO is not None:
        META.update(probe(VIDEO))
        VIDEO = ensure_web_video(VIDEO, ROOT)

    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    log("[serv] %s" % ROOT)
    log("[serv] 视频 %s" % (VIDEO.name if VIDEO else "（无，只能看已选帧）"))
    log("[serv] http://127.0.0.1:%d/videopick.html" % args.port)
    srv.serve_forever()


if __name__ == "__main__":
    main()
