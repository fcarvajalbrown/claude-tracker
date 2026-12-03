from __future__ import annotations

import argparse
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

TITLE = "Claude Tracker"
POLL_SECONDS = 0.01
TIMEOUT_SECONDS = 60
SETTLE_SECONDS = 8
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
WM_CLOSE = 0x0010
FILETIME_TICKS_PER_SECOND = 10_000_000

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
ENUM_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def desktop_exe() -> Path:
    buffer = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buffer)
    return Path(buffer.value) / "ClaudeTracker.exe"


def find_window() -> tuple[int, int] | None:
    found: list[tuple[int, int]] = []

    def visit(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        text = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, text, length + 1)
        if text.value == TITLE:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            found.append((hwnd, pid.value))
            return False
        return True

    user32.EnumWindows(ENUM_PROC(visit), 0)
    return found[0] if found else None


def creation_seconds(pid: int) -> float:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        raise OSError(f"cannot open process {pid}")
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        kernel32.GetProcessTimes(handle, *(ctypes.byref(item) for item in times))
        created = times[0]
        return ((created.dwHighDateTime << 32) | created.dwLowDateTime) / FILETIME_TICKS_PER_SECOND
    finally:
        kernel32.CloseHandle(handle)


def launch_once(exe: Path) -> tuple[float, float]:
    if find_window() is not None:
        raise RuntimeError(f"a '{TITLE}' window is already open; close it first")
    start = time.perf_counter()
    process = subprocess.Popen([str(exe)])
    parent_created = creation_seconds(process.pid)
    while True:
        window = find_window()
        if window is not None:
            shown = time.perf_counter() - start
            break
        if time.perf_counter() - start > TIMEOUT_SECONDS:
            process.kill()
            raise TimeoutError("window did not appear")
        time.sleep(POLL_SECONDS)
    hwnd, pid = window
    unpack = creation_seconds(pid) - parent_created if pid != process.pid else 0.0
    time.sleep(SETTLE_SECONDS)
    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    process.wait(timeout=30)
    return unpack, shown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Launch the portable exe, time the onefile unpack and the window appearing, then close it."
    )
    parser.add_argument("--exe", type=Path, default=None, help="exe to launch (default: Desktop ClaudeTracker.exe)")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args(argv)
    exe = args.exe or desktop_exe()
    for run in range(1, args.runs + 1):
        unpack, shown = launch_once(exe)
        print(f"run {run}: bootloader to Python child {unpack:6.3f}s, launch to window visible {shown:6.3f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
