from __future__ import annotations

import time
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path, PureWindowsPath
from typing import Iterable

from claude_tracker.detection import Project
from claude_tracker.progress import Mode, Progress, format_activity, score, with_mode

ALL_DRIVES = "All drives"
MODE_LABELS = {
    Mode.FALLBACK: "Fallback",
    Mode.ROADMAP: "ROADMAP only",
    Mode.VERSION: "Version only",
}
CLAUDE_MD = "CLAUDE.md"


class Sort(Enum):
    ACTIVITY = "activity"
    PERCENT = "percent"
    PATH = "path"


SORT_LABELS = {
    Sort.ACTIVITY: "Recent activity",
    Sort.PERCENT: "Percentage",
    Sort.PATH: "Path",
}


@dataclass(frozen=True)
class Row:
    project: Project
    progress: Progress
    has_claude_md: bool

    @property
    def path(self) -> str:
        return self.project.path

    @property
    def drive(self) -> str:
        return drive_of(self.project.path)

    @property
    def has_roadmap(self) -> bool:
        return self.progress.roadmap is not None


@dataclass(frozen=True)
class Filters:
    drive: str = ALL_DRIVES
    has_roadmap: bool = False
    has_claude_md: bool = False
    text: str = ""
    show_hidden: bool = False


def drive_of(path: str) -> str:
    return PureWindowsPath(path).drive.upper() or path


def sort_from_label(label: str) -> Sort:
    for sort, text in SORT_LABELS.items():
        if text == label:
            return sort
    raise ValueError(label)


def mode_from_label(label: str) -> Mode:
    for mode, text in MODE_LABELS.items():
        if text == label:
            return mode
    raise ValueError(label)


def build_row(project: Project, mode: Mode, with_activity: bool = True) -> Row:
    return Row(
        project=project,
        progress=score(project.path, mode, with_activity=with_activity),
        has_claude_md=(Path(project.path) / CLAUDE_MD).is_file(),
    )


def switch_mode(rows: Iterable[Row], mode: Mode) -> list[Row]:
    return [replace(row, progress=with_mode(row.progress, mode)) for row in rows]


def drives(rows: Iterable[Row]) -> list[str]:
    return [ALL_DRIVES, *sorted({row.drive for row in rows})]


def matches(row: Row, filters: Filters) -> bool:
    if row.project.hidden and not filters.show_hidden:
        return False
    if filters.drive != ALL_DRIVES and row.drive != filters.drive:
        return False
    if filters.has_roadmap and not row.has_roadmap:
        return False
    if filters.has_claude_md and not row.has_claude_md:
        return False
    needle = filters.text.strip().casefold()
    return not needle or needle in row.path.casefold()


def activity_key(row: Row) -> tuple[float, str]:
    activity = row.progress.activity
    last = activity.last_commit if activity and activity.last_commit is not None else None
    return (-last if last is not None else float("inf"), row.path.casefold())


def percent_key(row: Row) -> tuple[float, str]:
    percent = row.progress.percent
    return (-percent if percent is not None else float("inf"), row.path.casefold())


def path_key(row: Row) -> str:
    return row.path.casefold()


SORT_KEYS = {
    Sort.ACTIVITY: activity_key,
    Sort.PERCENT: percent_key,
    Sort.PATH: path_key,
}


def visible_rows(rows: Iterable[Row], filters: Filters, sort: Sort = Sort.ACTIVITY) -> list[Row]:
    return sorted((row for row in rows if matches(row, filters)), key=SORT_KEYS[sort])


def percent_text(progress: Progress) -> str:
    return "?" if progress.percent is None else f"{progress.percent}%"


def _date(timestamp: float | None) -> str:
    return "none" if timestamp is None else time.strftime("%Y-%m-%d", time.localtime(timestamp))


def detail_rows(row: Row) -> list[list[str]]:
    progress = row.progress
    rows = [
        ["Path", row.path],
        ["Mode", MODE_LABELS[progress.mode]],
        ["Percentage", percent_text(progress)],
        ["Source file", progress.source],
    ]
    roadmap = progress.roadmap
    if roadmap is None:
        rows.append(["ROADMAP", "none"])
    else:
        rows += [
            ["ROADMAP file", roadmap.file],
            ["ROADMAP format", roadmap.level.value if roadmap.level else "no items found"],
            ["Items done", str(roadmap.done)],
            ["Items in progress", str(roadmap.in_progress)],
            ["Items to do", str(roadmap.todo)],
            ["History file", roadmap.history_file or "none"],
            ["History items counted done", str(roadmap.history_done)],
        ]
    version = progress.version
    if version is None:
        rows.append(["Version", "none"])
    else:
        rows += [
            ["Version file", version.file],
            ["Version", version.version],
            ["Version toward 1.0.0", f"{round(version.ratio * 100)}%"],
        ]
    activity = progress.activity
    rows += [
        ["Git activity", format_activity(activity)],
        ["Last commit", "no git" if activity is None else _date(activity.last_commit)],
        ["Has CLAUDE.md", "yes" if row.has_claude_md else "no"],
        ["Detected by", ", ".join(sorted(row.project.sources))],
        ["Hidden reason", row.project.hidden_reason or "not hidden"],
    ]
    return rows
