"""Assemble an isolated x64 Windows distribution using a full CPython 3.12 install."""
import argparse
import json
import os
import platform
import shutil
import sys
import zipfile
from pathlib import Path


def bundle_python(runtime):
    if sys.version_info[:2] != (3, 12) or platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("Use a 64-bit CPython 3.12 build interpreter")
    source = Path(sys.base_prefix)
    runtime.mkdir(parents=True, exist_ok=True)
    for name in ["python.exe", "python3.dll", "python312.dll", "LICENSE.txt"]:
        shutil.copy2(source / name, runtime / name)
    for file in source.glob("vcruntime*.dll"):
        shutil.copy2(file, runtime)
    dlls = runtime / "DLLs"
    dlls.mkdir(exist_ok=True)
    for file in (source / "DLLs").iterdir():
        if file.suffix in {".dll", ".pyd"} and not file.name.startswith(("_test", "_ctypes_test", "_tkinter", "tcl", "tk8")):
            shutil.copy2(file, dlls)
    stdlib = source / "Lib"
    with zipfile.ZipFile(runtime / "python312.zip", "w", zipfile.ZIP_DEFLATED) as out:
        for root, dirs, names in os.walk(stdlib):
            dirs[:] = sorted(d for d in dirs if d not in {
                "__pycache__", "site-packages", "test", "tests", "idlelib", "ensurepip", "tkinter", "venv"})
            for name in sorted(names):
                if Path(name).suffix in {".py", ".txt", ".pem"}:
                    file = Path(root) / name
                    out.write(file, file.relative_to(stdlib))
    (runtime / "python312._pth").write_text(
        "python312.zip\nDLLs\nLib/site-packages\n../app/backend\n../app\n../app/db\n.\n", encoding="ascii")


def assemble(root, payload, sdk):
    # Remove only program files explicitly retired by a previous release.
    retired = root / "windows/installer/retired-program-files.txt"
    for name in retired.read_text(encoding="ascii").splitlines():
        (payload / name).unlink(missing_ok=True)
    app = payload / "app"
    for name in ["backend", "db"]:
        shutil.copytree(root / "repo" / name, app / name, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.db", "*.db-*", "*.sqlite*", "uploads", "backup"))
    shutil.copytree(root / "repo/frontend/dist", app / "frontend", dirs_exist_ok=True)
    shutil.copy2(root / "windows/desktop_server.py", app)
    for name in ["Core", "WinForms"]:
        shutil.copy2(sdk / "lib/net462" / ("Microsoft.Web.WebView2." + name + ".dll"), payload)
    shutil.copy2(sdk / "runtimes/win-x64/native/WebView2Loader.dll", payload)
    notices = payload / "licenses"
    notices.mkdir(exist_ok=True)
    shutil.copy2(sdk / "LICENSE.txt", notices / "WebView2.txt")
    shutil.copy2(root / "windows/NOTICE.txt", notices / "NOTICE.txt")
    shutil.copy2(root / "windows/upstream-README.md", notices / "original-README.md")
    # Preserve license texts for packages used to produce the frontend bundle.
    modules = root / "repo/frontend/node_modules"
    lock = json.loads((root / "repo/frontend/package-lock.json").read_text(encoding="utf-8"))
    for item, meta in lock["packages"].items():
        if not item or meta.get("dev"):
            continue
        source = modules.parent / item
        if not source.is_dir():
            continue
        for file in source.iterdir():
            if file.is_file() and file.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")):
                sub = notices / "frontend" / Path(item).relative_to("node_modules")
                sub.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file, sub)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["runtime", "app"])
    parser.add_argument("payload", type=Path)
    parser.add_argument("--sdk", type=Path)
    args = parser.parse_args()
    if args.mode == "runtime":
        bundle_python(args.payload / "runtime")
    else:
        assemble(Path(__file__).resolve().parents[1], args.payload, args.sdk)
