from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

PHASES: list[tuple[str, float]] = []


def timed(label: str, action):
    start = time.perf_counter()
    result = action()
    PHASES.append((label, time.perf_counter() - start))
    return result


def import_customtkinter():
    import customtkinter

    return customtkinter


def import_tksheet():
    import tksheet

    return tksheet


def import_tracker():
    from claude_tracker import detection, model, progress

    return detection, model, progress


def score_parts(projects, progress) -> dict[str, float]:
    totals = {"roadmap": 0.0, "version": 0.0, "git": 0.0, "claude_md": 0.0}
    for project in projects:
        path = Path(project.path)
        for key, action in (
            ("roadmap", lambda: progress.score_roadmap(path)),
            ("version", lambda: progress.score_version(path)),
            ("git", lambda: progress.git_activity(path)),
            ("claude_md", lambda: (path / "CLAUDE.md").is_file()),
        ):
            start = time.perf_counter()
            action()
            totals[key] += time.perf_counter() - start
    return totals


def detect_parts(detection, rescan: bool) -> dict[str, float]:
    home = Path.home()
    totals: dict[str, float] = {}
    sources = {}
    for key, action in (
        ("scan_drives", lambda: detection.scan_drives(
            detection.fixed_drives(), detection.default_cache_path(), rescan=rescan
        )[0]),
        ("from_claude_json", lambda: detection.from_claude_json(home / ".claude.json")),
        ("from_sessions", lambda: detection.from_sessions(home / ".claude" / "projects")),
        ("default_hide_context", detection.default_hide_context),
    ):
        start = time.perf_counter()
        sources[key] = action()
        totals[key] = time.perf_counter() - start
    start = time.perf_counter()
    detection.merge(
        {
            detection.SOURCE_CLAUDE_JSON: sources["from_claude_json"],
            detection.SOURCE_SESSION: sources["from_sessions"],
            detection.SOURCE_SCAN: sources["scan_drives"],
        },
        sources["default_hide_context"],
    )
    totals["merge"] = time.perf_counter() - start
    return totals


def run(rescan: bool) -> int:
    total_start = time.perf_counter()
    timed("import customtkinter", import_customtkinter)
    timed("import tksheet", import_tksheet)
    detection, model, progress = timed("import claude_tracker", import_tracker)
    projects, complete = timed("detect()", lambda: detection.detect(rescan=rescan))
    rows = timed(
        "score all (build_row)",
        lambda: [model.build_row(project, progress.Mode.FALLBACK) for project in projects],
    )
    timed(
        "visible_rows",
        lambda: model.visible_rows(rows, model.Filters(drive=model.ALL_DRIVES)),
    )
    total = time.perf_counter() - total_start
    git_repos = sum(1 for project in projects if (Path(project.path) / ".git").exists())
    print(f"projects: {len(projects)}, with .git: {git_repos}, scan cache complete: {complete}")
    for label, seconds in PHASES:
        print(f"{seconds:7.3f}s  {label}")
    print(f"{total:7.3f}s  total")
    print("detect split, second pass:")
    for key, seconds in detect_parts(detection, False).items():
        print(f"{seconds:7.3f}s  {key}")
    print("score split, second pass (warm file cache):")
    for key, seconds in score_parts(projects, progress).items():
        print(f"{seconds:7.3f}s  {key}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Time each headless startup phase: imports, detect(), scoring split by part."
    )
    parser.add_argument("--rescan", action="store_true", help="rebuild the drive scan cache")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return run(args.rescan)


if __name__ == "__main__":
    sys.exit(main())
