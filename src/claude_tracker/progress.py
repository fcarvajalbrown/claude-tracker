from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path

DONE = 1.0
IN_PROGRESS = 0.5
TODO = 0.0
CANCELLED = None

STATUS_ALIASES: dict[str, float | None] = {
    "done": DONE,
    "complete": DONE,
    "completed": DONE,
    "finished": DONE,
    "closed": DONE,
    "shipped": DONE,
    "in progress": IN_PROGRESS,
    "inprogress": IN_PROGRESS,
    "wip": IN_PROGRESS,
    "active": IN_PROGRESS,
    "started": IN_PROGRESS,
    "working": IN_PROGRESS,
    "ongoing": IN_PROGRESS,
    "not started": TODO,
    "todo": TODO,
    "to do": TODO,
    "planned": TODO,
    "open": TODO,
    "pending": TODO,
    "new": TODO,
    "backlog": TODO,
    "blocked": TODO,
    "stuck": TODO,
    "waiting": TODO,
    "on hold": TODO,
    "cancelled": CANCELLED,
    "canceled": CANCELLED,
    "dropped": CANCELLED,
    "wontfix": CANCELLED,
    "won't fix": CANCELLED,
}
ALIASES_LONGEST_FIRST = sorted(STATUS_ALIASES, key=len, reverse=True)

CHECKBOX_STATES = {" ": TODO, "x": DONE, "X": DONE, "~": IN_PROGRESS, "/": IN_PROGRESS}
CHECKBOX = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+\[(.)\]\s+\S")
STATUS_LINE = re.compile(r"\bstatus\s*:\s*\**\s*([^\n|]+)", re.IGNORECASE)
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
HISTORY_ITEM = re.compile(r"^(?:[-*+]|\d+[.)])\s+\S")
CHANGELOG_VERSION = re.compile(r"^#{1,3}\s*\[?v?(\d+)\.(\d+)(?:\.(\d+))?", re.MULTILINE)
SEMVER = re.compile(r"^\s*v?(\d+)\.(\d+)(?:\.(\d+))?")

ROADMAP_FILE = "ROADMAP.md"
HISTORY_FILES = ("docs/ROADMAP-HISTORY.md", "ROADMAP-HISTORY.md")
VERSION_FILES = ("CHANGELOG.md", "pyproject.toml", "package.json", "Cargo.toml")
VERSION_CAP_BELOW_ONE = 0.99
ACTIVITY_DAYS = 30


class Mode(Enum):
    FALLBACK = "fallback"
    ROADMAP = "roadmap"
    VERSION = "version"


class Level(Enum):
    CHECKBOX = "checkbox"
    TABLE = "table"
    MIXED = "checkbox+table"
    STATUS_LINE = "status-line"


@dataclass
class RoadmapScore:
    file: str
    level: Level | None
    items: list[float] = field(default_factory=list)
    history_file: str | None = None
    history_done: int = 0

    @property
    def total(self) -> int:
        return len(self.items) + self.history_done

    @property
    def done(self) -> int:
        return sum(1 for value in self.items if value == DONE) + self.history_done

    @property
    def in_progress(self) -> int:
        return sum(1 for value in self.items if value == IN_PROGRESS)

    @property
    def todo(self) -> int:
        return sum(1 for value in self.items if value == TODO)

    @property
    def ratio(self) -> float | None:
        if self.total == 0:
            return None
        return (sum(self.items) + self.history_done) / self.total


@dataclass(frozen=True)
class VersionScore:
    file: str
    version: str
    ratio: float


@dataclass(frozen=True)
class GitActivity:
    last_commit: float | None
    recent_commits: int


@dataclass
class Progress:
    path: str
    mode: Mode
    ratio: float | None
    source: str
    roadmap: RoadmapScore | None
    version: VersionScore | None
    activity: GitActivity | None

    @property
    def percent(self) -> int | None:
        return None if self.ratio is None else round(self.ratio * 100)


def _normalise_status(text: str) -> str:
    cleaned = re.sub(r"[*_`]", " ", text).replace("-", " ").casefold()
    return " ".join(cleaned.split())


def status_value(text: str) -> tuple[bool, float | None]:
    cleaned = _normalise_status(text)
    for alias in ALIASES_LONGEST_FIRST:
        if cleaned == alias or (cleaned.startswith(alias) and not cleaned[len(alias)].isalnum()):
            return True, STATUS_ALIASES[alias]
    return False, None


def _unfenced_lines(text: str) -> list[str]:
    lines = []
    fenced = False
    for line in text.splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return lines


def _cells(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_row(line: str) -> bool:
    return line.lstrip().startswith("|")


def checkbox_items(lines: list[str]) -> list[float]:
    boxes = []
    for line in lines:
        match = CHECKBOX.match(line)
        if match and match.group(2) in CHECKBOX_STATES:
            indent = len(match.group(1).expandtabs(4))
            boxes.append((indent, CHECKBOX_STATES[match.group(2)]))
    leaves = []
    for index, (indent, value) in enumerate(boxes):
        next_indent = boxes[index + 1][0] if index + 1 < len(boxes) else -1
        if next_indent <= indent:
            leaves.append(value)
    return leaves


def table_items(lines: list[str]) -> list[float]:
    items = []
    index = 0
    while index < len(lines) - 1:
        header, separator = lines[index], lines[index + 1]
        if not (_is_table_row(header) and TABLE_SEPARATOR.match(separator)):
            index += 1
            continue
        names = [_normalise_status(cell) for cell in _cells(header)]
        column = names.index("status") if "status" in names else None
        index += 2
        while index < len(lines) and _is_table_row(lines[index]):
            cells = _cells(lines[index])
            if column is not None and column < len(cells):
                known, value = status_value(cells[column])
                if known and value is not None:
                    items.append(value)
            index += 1
    return items


def status_line_items(lines: list[str]) -> list[float]:
    items = []
    for line in lines:
        for match in STATUS_LINE.finditer(line):
            known, value = status_value(match.group(1))
            if known and value is not None:
                items.append(value)
    return items


def parse_roadmap(text: str) -> tuple[Level | None, list[float]]:
    lines = _unfenced_lines(text)
    boxes = checkbox_items(lines)
    rows = table_items(lines)
    if boxes and rows:
        return Level.MIXED, boxes + rows
    if boxes:
        return Level.CHECKBOX, boxes
    if rows:
        return Level.TABLE, rows
    status_lines = status_line_items(lines)
    if status_lines:
        return Level.STATUS_LINE, status_lines
    return None, []


def count_history(text: str) -> int:
    return sum(1 for line in _unfenced_lines(text) if HISTORY_ITEM.match(line))


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def score_roadmap(project: Path) -> RoadmapScore | None:
    text = _read(project / ROADMAP_FILE)
    if text is None:
        return None
    level, items = parse_roadmap(text)
    score = RoadmapScore(file=ROADMAP_FILE, level=level, items=items)
    for name in HISTORY_FILES:
        history = _read(project / name)
        if history is not None:
            score.history_file = name
            score.history_done = count_history(history)
            break
    return score


def version_ratio(major: int, minor: int, patch: int) -> float:
    if major >= 1:
        return 1.0
    return min(minor / 10 + patch / 100, VERSION_CAP_BELOW_ONE)


def _version_from_changelog(text: str) -> str | None:
    match = CHANGELOG_VERSION.search(text)
    if not match:
        return None
    return ".".join(part or "0" for part in match.groups())


def _toml_version(text: str, *tables: tuple[str, ...]) -> str | None:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None
    for keys in tables:
        node = data
        for key in keys:
            node = node.get(key, {}) if isinstance(node, dict) else {}
        version = node.get("version") if isinstance(node, dict) else None
        if isinstance(version, str):
            return version
    return None


def _version_from_pyproject(text: str) -> str | None:
    return _toml_version(text, ("project",), ("tool", "poetry"))


def _version_from_cargo(text: str) -> str | None:
    return _toml_version(text, ("package",), ("workspace", "package"))


def _version_from_package_json(text: str) -> str | None:
    try:
        data = json.loads(text)
    except ValueError:
        return None
    version = data.get("version") if isinstance(data, dict) else None
    return version if isinstance(version, str) else None


VERSION_READERS = {
    "CHANGELOG.md": _version_from_changelog,
    "pyproject.toml": _version_from_pyproject,
    "package.json": _version_from_package_json,
    "Cargo.toml": _version_from_cargo,
}


def score_version(project: Path) -> VersionScore | None:
    for name in VERSION_FILES:
        text = _read(project / name)
        if text is None:
            continue
        version = VERSION_READERS[name](text)
        match = SEMVER.match(version) if version else None
        if not match:
            continue
        major, minor, patch = (int(part or 0) for part in match.groups())
        return VersionScore(
            file=name,
            version=f"{major}.{minor}.{patch}",
            ratio=version_ratio(major, minor, patch),
        )
    return None


def _git(project: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *args],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def git_activity(project: Path, days: int = ACTIVITY_DAYS) -> GitActivity | None:
    if not (project / ".git").exists():
        return None
    last = _git(project, "log", "-1", "--format=%ct")
    if not last:
        return GitActivity(last_commit=None, recent_commits=0)
    count = _git(project, "rev-list", "--count", f"--since={days}.days", "HEAD")
    recent = int(count) if count and count.isdigit() else 0
    return GitActivity(last_commit=float(last), recent_commits=recent)


def resolve(
    roadmap: RoadmapScore | None, version: VersionScore | None, mode: Mode
) -> tuple[float | None, str]:
    if mode in (Mode.FALLBACK, Mode.ROADMAP) and roadmap is not None and roadmap.ratio is not None:
        return roadmap.ratio, roadmap.file
    if mode in (Mode.FALLBACK, Mode.VERSION) and version is not None:
        return version.ratio, version.file
    return None, "unknown"


def with_mode(progress: Progress, mode: Mode) -> Progress:
    ratio, source = resolve(progress.roadmap, progress.version, mode)
    return replace(progress, mode=mode, ratio=ratio, source=source)


def score(path: str, mode: Mode = Mode.FALLBACK, with_activity: bool = True) -> Progress:
    project = Path(path)
    roadmap = score_roadmap(project)
    version = score_version(project)
    ratio, source = resolve(roadmap, version, mode)
    return Progress(
        path=path,
        mode=mode,
        ratio=ratio,
        source=source,
        roadmap=roadmap,
        version=version,
        activity=git_activity(project) if with_activity else None,
    )


def format_activity(activity: GitActivity | None) -> str:
    if activity is None:
        return "no git"
    if activity.last_commit is None:
        return "no commits"
    last = time.strftime("%Y-%m-%d", time.localtime(activity.last_commit))
    return f"last {last}, {activity.recent_commits} in {ACTIVITY_DAYS}d"


def main(argv: list[str] | None = None) -> int:
    from claude_tracker.detection import detect

    parser = argparse.ArgumentParser(description="Print a progress percentage per visible project.")
    parser.add_argument("--mode", choices=[mode.value for mode in Mode], default=Mode.FALLBACK.value)
    parser.add_argument("--rescan", action="store_true", help="ignore the cached drive scan")
    parser.add_argument("--no-git", action="store_true", help="skip git activity")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode = Mode(args.mode)
    projects, _ = detect(rescan=args.rescan)
    visible = [project for project in projects if not project.hidden]
    scored = 0
    for project in visible:
        result = score(project.path, mode, with_activity=not args.no_git)
        percent = "   ?" if result.percent is None else f"{result.percent:3d}%"
        scored += result.percent is not None
        print(f"{percent}\t{result.source}\t{format_activity(result.activity)}\t{project.path}")
    print(f"visible: {len(visible)}, scored: {scored}, unknown: {len(visible) - scored}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
