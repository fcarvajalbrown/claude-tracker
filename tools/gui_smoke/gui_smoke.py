from __future__ import annotations

import argparse
import cProfile
import pstats
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import customtkinter as ctk

from claude_tracker import gui
from claude_tracker.gui import TrackerApp
from claude_tracker.model import MODE_LABELS

LOAD_TIMEOUT_SECONDS = 120
PROFILE_LINES = 25
PROFILER: cProfile.Profile | None = None
SPENT: dict[str, float] = {"model": 0.0, "render": 0.0}


def counted(key: str, function):
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            SPENT[key] += time.perf_counter() - start

    return wrapper


def instrument() -> None:
    for name in ("visible_rows", "switch_mode", "drives"):
        setattr(gui, name, counted("model", getattr(gui, name)))
    TrackerApp.render = counted("render", TrackerApp.render)


def pump(app: TrackerApp, seconds: float = 0.05) -> None:
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        app.update()


def timed(label: str, app: TrackerApp, action) -> None:
    SPENT["model"] = SPENT["render"] = 0.0
    start = time.perf_counter()
    if PROFILER is not None:
        PROFILER.enable()
    action()
    handler = time.perf_counter()
    app.update_idletasks()
    idle = time.perf_counter()
    app.update()
    if PROFILER is not None:
        PROFILER.disable()
    end = time.perf_counter()
    print(
        f"{end - start:6.3f}s  {label}: model {SPENT['model']:.3f}s, render {SPENT['render']:.3f}s, "
        f"handler other {handler - start - SPENT['model'] - SPENT['render']:.3f}s, "
        f"idle redraw {idle - handler:.3f}s, events {end - idle:.3f}s; "
        f"{app.status.cget('text')}, rows shown {len(app.shown)}"
    )


def wait_for_load(app: TrackerApp) -> float:
    start = time.perf_counter()
    while app.rescan_button.cget("state") == "disabled":
        if time.perf_counter() - start > LOAD_TIMEOUT_SECONDS:
            raise TimeoutError("load did not finish")
        pump(app)
    return time.perf_counter() - start


def toggle(widget) -> None:
    widget.toggle()


def run(dpi_aware: bool, scaling: float | None) -> int:
    process_start = time.perf_counter()
    if not dpi_aware:
        ctk.deactivate_automatic_dpi_awareness()
    if scaling is not None:
        ctk.set_widget_scaling(scaling)
        ctk.set_window_scaling(scaling)
    ctk.set_appearance_mode("system")
    instrument()
    start = time.perf_counter()
    app = TrackerApp()
    built = time.perf_counter()
    app.update()
    painted = time.perf_counter()
    SPENT["model"] = SPENT["render"] = 0.0
    load = wait_for_load(app)
    print(f"dpi aware {dpi_aware}, scaling factor {ctk.ScalingTracker.get_widget_scaling(app):.2f}")
    print(f"{start - process_start:6.3f}s  before window")
    print(f"{built - start:6.3f}s  window build (TrackerApp())")
    print(f"{painted - built:6.3f}s  first paint (empty window)")
    print(
        f"{load:6.3f}s  load until list shown: model {SPENT['model']:.3f}s, "
        f"render {SPENT['render']:.3f}s; {app.status.cget('text')}"
    )
    print(f"{time.perf_counter() - process_start:6.3f}s  total to list shown")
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
    parser.add_argument(
        "--no-dpi-awareness", action="store_true", help="turn off CustomTkinter automatic DPI awareness"
    )
    parser.add_argument("--scaling", type=float, help="force widget and window scaling to this factor")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    PROFILER = cProfile.Profile() if args.profile else None
    result = run(not args.no_dpi_awareness, args.scaling)
    if PROFILER is not None:
        pstats.Stats(PROFILER, stream=sys.stdout).sort_stats("cumulative").print_stats(PROFILE_LINES)
    return result


if __name__ == "__main__":
    sys.exit(main())
