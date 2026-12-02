from __future__ import annotations

import argparse
import cProfile
import pstats
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import customtkinter as ctk

from claude_tracker.gui import TrackerApp
from claude_tracker.model import MODE_LABELS

LOAD_TIMEOUT_SECONDS = 120
PROFILE_LINES = 25
PROFILER: cProfile.Profile | None = None


def pump(app: TrackerApp, seconds: float = 0.05) -> None:
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        app.update()


def timed(label: str, app: TrackerApp, action) -> None:
    start = time.perf_counter()
    if PROFILER is not None:
        PROFILER.enable()
    action()
    app.update()
    if PROFILER is not None:
        PROFILER.disable()
    elapsed = time.perf_counter() - start
    print(f"{elapsed:6.2f}s  {label}: {app.status.cget('text')}, rows shown {len(app.shown)}")


def wait_for_load(app: TrackerApp) -> float:
    start = time.perf_counter()
    while app.rescan_button.cget("state") == "disabled":
        if time.perf_counter() - start > LOAD_TIMEOUT_SECONDS:
            raise TimeoutError("load did not finish")
        pump(app)
    return time.perf_counter() - start


def toggle(widget) -> None:
    widget.toggle()


def run() -> int:
    ctk.set_appearance_mode("system")
    app = TrackerApp()
    print(f"{wait_for_load(app):6.2f}s  initial load: {app.status.cget('text')}")
    for label in list(MODE_LABELS.values())[1:] + [MODE_LABELS[next(iter(MODE_LABELS))]]:
        timed(f"mode {label}", app, lambda label=label: (app.mode_menu.set(label), app.on_mode(label)))
    timed("has ROADMAP on", app, lambda: toggle(app.roadmap_check))
    timed("has ROADMAP off", app, lambda: toggle(app.roadmap_check))
    timed("has CLAUDE.md on", app, lambda: toggle(app.claude_check))
    timed("has CLAUDE.md off", app, lambda: toggle(app.claude_check))
    for drive in app.drive_menu.cget("values"):
        timed(f"drive {drive}", app, lambda drive=drive: (app.drive_menu.set(drive), app.refresh_list()))
    timed("drive reset", app, lambda: (app.drive_menu.set("All drives"), app.refresh_list()))
    timed("search 'projects'", app, lambda: (app.search.insert(0, "projects"), app.refresh_list()))
    timed("search cleared", app, lambda: (app.search.delete(0, "end"), app.refresh_list()))
    timed("show hidden on", app, lambda: toggle(app.hidden_switch))
    timed("show hidden off", app, lambda: toggle(app.hidden_switch))
    timed("scroll to middle", app, lambda: app.on_scrollbar("moveto", "0.5"))
    timed("scroll one page", app, lambda: app.on_scrollbar("scroll", "1", "pages"))
    timed("scroll to top", app, lambda: app.on_scrollbar("moveto", "0"))
    first = app.shown[0]
    timed(f"select {first}", app, lambda: app.select(first))
    detail = app.sheet.get_sheet_data()
    print(f"detail rows: {len(detail)}")
    for field, value in detail[:6]:
        print(f"  {field}: {value}")
    pump(app, 1.0)
    app.destroy()
    return 0


def main(argv: list[str] | None = None) -> int:
    global PROFILER
    parser = argparse.ArgumentParser(
        description="Open the tracker window, drive every control once, print timings, close it."
    )
    parser.add_argument("--profile", action="store_true", help="print a cProfile of the control steps")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    PROFILER = cProfile.Profile() if args.profile else None
    result = run()
    if PROFILER is not None:
        pstats.Stats(PROFILER, stream=sys.stdout).sort_stats("cumulative").print_stats(PROFILE_LINES)
    return result


if __name__ == "__main__":
    sys.exit(main())
