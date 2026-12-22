#!/usr/bin/env python3
"""PPT/PPTX → PDF：WPS Presentation 原生导出（pywpsrpc RPC）。

只有一条渲染路径：隔离的 WPS HOME（多组件模式 prome_independ）+ Qt xcb
+ dbus-run-session，由 WPS 自己把演示文稿另存为 PDF。无 LibreOffice、无回退。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import site
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

RUNTIME_ROOT = Path("/tmp/wps-runtime")
SUPPORTED = {".ppt", ".pptx", ".pps", ".ppsx", ".pot", ".potx", ".odp"}
WORKER_FLAG = "--_wps-worker"


def prepare_runtime() -> dict[str, str]:
    """按已验证的配置准备隔离 WPS 环境，返回子进程环境变量。"""
    real_home = Path.home()
    home = RUNTIME_ROOT / "home"
    config_dir = home / ".config"
    office_conf = config_dir / "Kingsoft" / "Office.conf"
    if not office_conf.is_file():
        shutil.copytree(
            real_home / ".config" / "Kingsoft",
            config_dir / "Kingsoft",
            dirs_exist_ok=True,
        )
    office_conf.write_text(
        office_conf.read_text(encoding="utf-8").replace("prome_fushion", "prome_independ"),
        encoding="utf-8",
    )

    data_src = real_home / ".local" / "share" / "Kingsoft"
    data_dst = home / ".local" / "share" / "Kingsoft"
    if not data_dst.is_dir():
        shutil.copytree(data_src, data_dst, dirs_exist_ok=True)

    cache = RUNTIME_ROOT / "cache"
    run = RUNTIME_ROOT / "run"
    cache.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    run.chmod(0o700)

    env = os.environ.copy()
    env.update(
        {
            "HOME": str(home),
            "PYTHONPATH": site.getusersitepackages(),
            "QT_QPA_PLATFORM": "xcb",
            "XDG_CONFIG_HOME": str(config_dir),
            "XDG_CACHE_HOME": str(cache),
            "XDG_RUNTIME_DIR": str(run),
        }
    )
    return env


def wps_worker(source: Path, output: Path) -> int:
    """在隔离 dbus 会话里由 WPS 演示原生另存为 PDF。"""
    from pywpsrpc.common import QtApp, S_OK
    from pywpsrpc.rpcwppapi import createWppRpcInstance, wppapi

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    qt_app = QtApp(sys.argv)
    pid = None
    status = 1
    try:
        hr, rpc = createWppRpcInstance()
        if hr != S_OK:
            raise RuntimeError(f"createWppRpcInstance hr=0x{hr & 0xFFFFFFFF:08X}")
        hr, app = rpc.getWppApplication()
        if hr != S_OK:
            raise RuntimeError(f"getWppApplication hr=0x{hr & 0xFFFFFFFF:08X}")
        hr, pid = rpc.getProcessPid()

        # WPS 演示进程启动后才暴露 COM 接口，先给 3 秒并激活。
        time.sleep(3)
        app.Activate()
        for _ in range(10):
            hr, presentations = app.get_Presentations()
            if hr == S_OK and presentations is not None:
                break
            time.sleep(1)
        else:
            raise RuntimeError(f"get_Presentations hr=0x{hr & 0xFFFFFFFF:08X}")

        hr, presentation = presentations.Open(
            str(source),
            ReadOnly=True,
            WithWindow=wppapi.MsoTriState.msoFalse,
        )
        if hr != S_OK:
            raise RuntimeError(f"Open hr=0x{hr & 0xFFFFFFFF:08X}")
        hr = presentation.SaveAs(str(output), wppapi.PpSaveAsFileType.ppSaveAsPDF)
        presentation.Close()
        app.Quit()
        if hr != S_OK or not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(f"SaveAs 未生成有效 PDF（hr=0x{hr & 0xFFFFFFFF:08X}）")
        print(f"[wps] {output} {output.stat().st_size} bytes", flush=True)
        status = 0
    except Exception as exc:
        print(f"[wps] {exc}", file=sys.stderr, flush=True)
        status = 1
    finally:
        if pid and pid > 0:
            subprocess.run(["kill", "-9", str(pid)], check=False)
        # pywpsrpc 在正常解释器退出时会段错误，直接退出以保留真实状态码。
        os._exit(status)
    return status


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


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == WORKER_FLAG:
        return wps_worker(Path(sys.argv[2]), Path(sys.argv[3]))

    parser = argparse.ArgumentParser(description="PPT/PPTX/ODP → PDF（WPS 原生导出）")
    parser.add_argument("source", type=Path, help="源演示文稿路径")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--out", type=Path, help="输出 PDF 的完整路径")
    output.add_argument("--outdir", type=Path, help="输出目录，文件名沿用源文件名")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的目标 PDF")
    parser.add_argument("--timeout", type=float, default=180.0, help="转换超时秒数，默认 180")
    parser.add_argument("--manifest", type=Path, help="可选：写出 JSON 转换清单")
    args = parser.parse_args()

    source = args.source.expanduser().resolve()
    if not source.is_file():
        parser.error(f"源文件不存在：{source}")
    if source.suffix.lower() not in SUPPORTED:
        parser.error(f"不支持的扩展名 {source.suffix}，支持：{', '.join(sorted(SUPPORTED))}")

    if args.out:
        final = args.out.expanduser().resolve()
    elif args.outdir:
        final = args.outdir.expanduser().resolve() / f"{source.stem}.pdf"
    else:
        final = source.with_suffix(".pdf")

    if final.exists() and not args.force:
        parser.error(f"目标 PDF 已存在，使用 --force 覆盖：{final}")
    final.parent.mkdir(parents=True, exist_ok=True)

    script = Path(__file__).resolve()
    try:
        with tempfile.TemporaryDirectory(prefix="cw_wps_pdf_") as tmp:
            staged = Path(tmp) / "native.pdf"
            result = subprocess.run(
                [
                    "dbus-run-session", "--",
                    sys.executable, str(script), WORKER_FLAG,
                    str(source), str(staged),
                ],
                env=prepare_runtime(),
                capture_output=True,
                text=True,
                timeout=args.timeout,
                check=False,
            )
            if result.stdout.strip():
                print(result.stdout.strip())
            if result.returncode != 0:
                detail = (result.stderr or "").strip()
                raise RuntimeError(f"WPS RPC 导出失败（退出码 {result.returncode}）：{detail}")
            shutil.copy2(staged, final)
        pages = pdf_page_count(final)
    except subprocess.TimeoutExpired:
        print(f"[ppt_to_pdf] 转换超时（{args.timeout:g} 秒）", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"[ppt_to_pdf] {exc}", file=sys.stderr)
        return 1

    summary = {
        "source": str(source),
        "pdf": str(final),
        "pages": pages,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    if args.manifest:
        manifest = args.manifest.expanduser().resolve()
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        summary["manifest"] = str(manifest)
    print(f"[ppt_to_pdf] 已生成 {final}（{pages} 页）")
    if args.manifest:
        print(f"[ppt_to_pdf] 清单 {summary['manifest']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
