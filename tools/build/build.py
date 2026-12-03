from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import tomllib
import uuid
import venv
from ctypes import wintypes
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VENV_DIR = REPO / ".build-venv"
WORK_DIR = REPO / "build"
DIST_DIR = REPO / "dist"
EXE_NAME = "ClaudeTracker"
ICON = REPO / "src" / "claude_tracker" / "assets" / f"{EXE_NAME}.ico"
PYINSTALLER = "pyinstaller==6.22.3"
FOLDERID_DESKTOP = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}"


class _Guid(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def parse(cls, text: str) -> _Guid:
        value = uuid.UUID(text)
        guid = cls()
        guid.Data1, guid.Data2, guid.Data3 = value.fields[0], value.fields[1], value.fields[2]
        guid.Data4[:] = list(value.bytes[8:])
        return guid


def desktop_folder() -> Path:
    shell32 = ctypes.windll.shell32
    ole32 = ctypes.windll.ole32
    shell32.SHGetKnownFolderPath.argtypes = [
        ctypes.POINTER(_Guid),
        wintypes.DWORD,
        wintypes.HANDLE,
        ctypes.POINTER(ctypes.c_wchar_p),
    ]
    shell32.SHGetKnownFolderPath.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    out = ctypes.c_wchar_p()
    result = shell32.SHGetKnownFolderPath(
        ctypes.byref(_Guid.parse(FOLDERID_DESKTOP)), 0, None, ctypes.byref(out)
    )
    if result != 0:
        raise OSError(f"SHGetKnownFolderPath failed with HRESULT {result & 0xFFFFFFFF:#010x}")
    try:
        return Path(out.value)
    finally:
        ole32.CoTaskMemFree(out)


def changelog_in_head(repo: Path) -> bool:
    result = subprocess.run(
        ["git", "-C", str(repo), "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return "CHANGELOG.md" in result.stdout.splitlines()


def runtime_dependencies() -> list[str]:
    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    return list(project["project"]["dependencies"])


def make_venv() -> Path:
    venv.EnvBuilder(clear=True, with_pip=True).create(VENV_DIR)
    python = VENV_DIR / "Scripts" / "python.exe"
    subprocess.run(
        [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         *runtime_dependencies(), PYINSTALLER],
        check=True,
    )
    return python


def build_exe(python: Path) -> Path:
    subprocess.run(
        [
            str(python), "-m", "PyInstaller",
            "--noconfirm", "--clean", "--onefile", "--windowed",
            "--name", EXE_NAME,
            "--collect-data", "customtkinter",
            "--icon", str(ICON),
            "--add-data", f"{ICON}{os.pathsep}claude_tracker/assets",
            "--paths", str(REPO / "src"),
            "--workpath", str(WORK_DIR),
            "--distpath", str(DIST_DIR),
            "--specpath", str(WORK_DIR),
            str(REPO / "src" / "claude_tracker" / "__main__.py"),
        ],
        check=True,
        cwd=REPO,
    )
    exe = DIST_DIR / f"{EXE_NAME}.exe"
    if not exe.is_file():
        raise FileNotFoundError(f"PyInstaller finished but {exe} is missing")
    return exe


def copy_to_desktop(exe: Path) -> Path:
    target = desktop_folder() / exe.name
    try:
        shutil.copy2(exe, target)
    except PermissionError as error:
        raise PermissionError(f"Cannot replace {target}; close ClaudeTracker and rerun") from error
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the portable ClaudeTracker.exe and copy it to the Desktop."
    )
    parser.add_argument(
        "--if-changelog",
        action="store_true",
        help="Build only when the HEAD commit touched CHANGELOG.md (used by the post-commit hook).",
    )
    args = parser.parse_args(argv)
    if args.if_changelog and not changelog_in_head(REPO):
        return 0
    print("claude-tracker build: creating clean build venv", flush=True)
    python = make_venv()
    print("claude-tracker build: running PyInstaller", flush=True)
    exe = build_exe(python)
    target = copy_to_desktop(exe)
    print(f"claude-tracker build: {target} ({target.stat().st_size // 1024} KiB)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
