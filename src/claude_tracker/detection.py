from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import string
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

SOURCE_CLAUDE_JSON = "claude.json"
SOURCE_SESSION = "session"
SOURCE_SCAN = "scan"

MARKER_FILES = ("CLAUDE.md", "ROADMAP.md")
MARKER_DIRS = (".claude",)

SKIPPED_DIR_NAMES = frozenset(
    name.casefold()
    for name in (
        "Windows",
        "Program Files",
        "Program Files (x86)",
        "node_modules",
        ".git",
        "venv",
        ".venv",
        "$Recycle.Bin",
        "System Volume Information",
    )
)
VENV_MARKER = "pyvenv.cfg"

CACHE_VERSION = 1
CHECKPOINT_SECONDS = 5.0
SESSION_LINES_LIMIT = 200

CWD_PATTERN = re.compile(r'"cwd"\s*:\s*("(?:[^"\\]|\\.)*")')

WSL_PREFIXES = ("\\\\wsl.localhost\\", "\\\\wsl$\\")

PACKAGE_CACHE_DIR_NAMES = frozenset(
    name.casefold()
    for name in (
        "AppData",
        "vendor",
        "site-packages",
        ".bun",
        ".cargo",
        ".rustup",
        ".npm",
        ".pnpm-store",
        ".vscode",
        ".vscode-oss",
        ".cursor",
    )
)
CACHEDIR_TAG_NAME = "CACHEDIR.TAG"
CACHEDIR_TAG_SIGNATURE = b"Signature: 8a477f597d28d172789f06886806bc55"
GO_MODULE_VERSION = re.compile(r"@v\d")


@dataclass
class Project:
    path: str
    sources: set[str] = field(default_factory=set)
    hidden_reason: str | None = None

    @property
    def hidden(self) -> bool:
        return self.hidden_reason is not None


def _long_path(path: str) -> str:
    if os.name != "nt" or "~" not in path:
        return path
    buffer = ctypes.create_unicode_buffer(32768)
    length = ctypes.windll.kernel32.GetLongPathNameW(path, buffer, len(buffer))
    if 0 < length < len(buffer):
        return buffer.value
    return path


def normalise(path: str) -> str:
    cleaned = path.strip().replace("/", "\\")
    if cleaned.startswith("\\\\"):
        head, tail = "\\\\", cleaned[2:]
    else:
        head, tail = "", cleaned
    while "\\\\" in tail:
        tail = tail.replace("\\\\", "\\")
    cleaned = head + tail
    if len(cleaned) >= 2 and cleaned[1] == ":":
        cleaned = cleaned[0].upper() + cleaned[1:]
        if len(cleaned) == 2:
            cleaned += "\\"
    if len(cleaned) > 3 and cleaned.endswith("\\"):
        cleaned = cleaned.rstrip("\\")
    return _long_path(cleaned)


def path_key(path: str) -> str:
    return normalise(path).casefold()


def from_claude_json(config_path: Path) -> list[str]:
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    projects = data.get("projects") if isinstance(data, dict) else None
    if not isinstance(projects, dict):
        return []
    return [key for key in projects if isinstance(key, str) and key.strip()]


def _first_cwd(session_file: Path) -> str | None:
    try:
        with session_file.open("r", encoding="utf-8", errors="replace") as handle:
            for index, line in enumerate(handle):
                if index >= SESSION_LINES_LIMIT:
                    return None
                match = CWD_PATTERN.search(line)
                if match:
                    try:
                        value = json.loads(match.group(1))
                    except ValueError:
                        continue
                    if isinstance(value, str) and value.strip():
                        return value
    except OSError:
        return None
    return None


def from_sessions(projects_dir: Path) -> list[str]:
    if not projects_dir.is_dir():
        return []
    found = []
    for session_file in projects_dir.glob("*/*.jsonl"):
        cwd = _first_cwd(session_file)
        if cwd:
            found.append(cwd)
    return found


def fixed_drives() -> list[str]:
    if os.name != "nt":
        return ["/"]
    kernel32 = ctypes.windll.kernel32
    mask = kernel32.GetLogicalDrives()
    drive_fixed = 3
    roots = []
    for index, letter in enumerate(string.ascii_uppercase):
        if mask & (1 << index):
            root = f"{letter}:\\"
            if kernel32.GetDriveTypeW(root) == drive_fixed:
                roots.append(root)
    return roots


def _is_skipped(entry: os.DirEntry) -> bool:
    if entry.name.casefold() in SKIPPED_DIR_NAMES:
        return True
    try:
        if entry.is_junction():
            return True
    except (AttributeError, OSError):
        pass
    return os.path.isfile(os.path.join(entry.path, VENV_MARKER))


def _visit(directory: str) -> tuple[bool, list[str]]:
    is_project = False
    children = []
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in MARKER_DIRS:
                            is_project = True
                        elif not _is_skipped(entry):
                            children.append(entry.path)
                    elif entry.name in MARKER_FILES and entry.is_file(follow_symlinks=False):
                        is_project = True
                except OSError:
                    continue
    except OSError:
        return False, []
    return is_project, children


def _load_cache(cache_path: Path, roots: list[str]) -> dict | None:
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != CACHE_VERSION:
        return None
    if data.get("roots") != roots:
        return None
    return data


def _save_cache(cache_path: Path, state: dict) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    partial = cache_path.with_name(cache_path.name + ".tmp")
    partial.write_text(json.dumps(state), encoding="utf-8")
    os.replace(partial, cache_path)


def default_cache_path() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home() / ".cache"
    return root / "claude-tracker" / "drive-scan.json"


def scan_drives(
    roots: list[str],
    cache_path: Path,
    rescan: bool = False,
    checkpoint_seconds: float = CHECKPOINT_SECONDS,
    max_dirs: int | None = None,
) -> tuple[list[str], bool]:
    roots = [normalise(root) for root in roots]
    state = None if rescan else _load_cache(cache_path, roots)
    if state is None:
        state = {
            "version": CACHE_VERSION,
            "roots": roots,
            "complete": False,
            "pending": list(reversed(roots)),
            "found": [],
        }
    if state["complete"]:
        return list(state["found"]), True

    pending: list[str] = state["pending"]
    found: list[str] = state["found"]
    visited = 0
    last_save = time.monotonic()
    while pending:
        if max_dirs is not None and visited >= max_dirs:
            _save_cache(cache_path, state)
            return list(found), False
        directory = pending.pop()
        is_project, children = _visit(directory)
        visited += 1
        if is_project:
            found.append(directory)
        pending.extend(reversed(children))
        if time.monotonic() - last_save >= checkpoint_seconds:
            _save_cache(cache_path, state)
            last_save = time.monotonic()

    state["complete"] = True
    state["finished_at"] = time.time()
    _save_cache(cache_path, state)
    return list(found), True


@dataclass(frozen=True)
class HideContext:
    home: str
    temp_dirs: tuple[str, ...]


def default_hide_context() -> HideContext:
    candidates = [os.environ.get("TEMP"), os.environ.get("TMP")]
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        candidates.append(os.path.join(local_appdata, "Temp"))
    temp_dirs = tuple(dict.fromkeys(path_key(item) for item in candidates if item))
    return HideContext(home=path_key(str(Path.home())), temp_dirs=temp_dirs)


def _parts(key: str) -> list[str]:
    return [part for part in key.split("\\") if part]


def _is_under(key: str, base: str) -> bool:
    return key == base or key.startswith(base.rstrip("\\") + "\\")


def _has_cachedir_tag(directory: Path) -> bool:
    tag = directory / CACHEDIR_TAG_NAME
    try:
        if not tag.is_file():
            return False
        with tag.open("rb") as handle:
            return handle.read(len(CACHEDIR_TAG_SIGNATURE)) == CACHEDIR_TAG_SIGNATURE
    except OSError:
        return False


def _is_package_cache(path: str, parts: list[str]) -> bool:
    if any(part in PACKAGE_CACHE_DIR_NAMES for part in parts):
        return True
    if any(GO_MODULE_VERSION.search(part) for part in parts):
        return True
    directory = Path(path)
    return any(_has_cachedir_tag(candidate) for candidate in (directory, *directory.parents))


def hidden_reason(path: str, context: HideContext) -> str | None:
    key = path_key(path)
    if key.startswith(WSL_PREFIXES):
        if not os.path.isdir(path):
            return "wsl-unreachable"
    elif not os.path.isdir(path):
        return "missing"
    if re.fullmatch(r"[a-z]:\\", key) or (key.startswith("\\\\") and len(_parts(key)) <= 2):
        return "drive-root"
    if key == context.home:
        return "home"
    if any(_is_under(key, temp) for temp in context.temp_dirs):
        return "temp"
    parts = _parts(key)
    if "scratchpad" in parts:
        return "scratchpad"
    if _is_package_cache(path, parts):
        return "package-cache"
    return None


def merge(sources: dict[str, Iterable[str]], context: HideContext) -> list[Project]:
    projects: dict[str, Project] = {}
    for source, paths in sources.items():
        for raw in paths:
            path = normalise(raw)
            key = path.casefold()
            project = projects.get(key)
            if project is None:
                project = projects[key] = Project(path=path)
            project.sources.add(source)
    for project in projects.values():
        project.hidden_reason = hidden_reason(project.path, context)
    return sorted(projects.values(), key=lambda project: project.path.casefold())


def detect(
    claude_home: Path | None = None,
    config_path: Path | None = None,
    roots: list[str] | None = None,
    cache_path: Path | None = None,
    rescan: bool = False,
    context: HideContext | None = None,
) -> tuple[list[Project], bool]:
    home = Path.home()
    claude_home = claude_home or home / ".claude"
    config_path = config_path or home / ".claude.json"
    scanned, complete = scan_drives(
        roots if roots is not None else fixed_drives(),
        cache_path or default_cache_path(),
        rescan=rescan,
    )
    projects = merge(
        {
            SOURCE_CLAUDE_JSON: from_claude_json(config_path),
            SOURCE_SESSION: from_sessions(claude_home / "projects"),
            SOURCE_SCAN: scanned,
        },
        context or default_hide_context(),
    )
    return projects, complete


def summarise(projects: list[Project]) -> Iterator[str]:
    visible = [project for project in projects if not project.hidden]
    hidden = Counter(project.hidden_reason for project in projects if project.hidden)
    yield f"visible: {len(visible)}"
    yield f"hidden: {sum(hidden.values())}"
    for reason, count in sorted(hidden.items()):
        yield f"  {reason}: {count}"
    sources = Counter(source for project in projects for source in project.sources)
    for source, count in sorted(sources.items()):
        yield f"source {source}: {count}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect Claude Code project folders.")
    parser.add_argument("--rescan", action="store_true", help="ignore the cached drive scan")
    parser.add_argument("--list", action="store_true", help="print every path with its status")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    started = time.monotonic()
    projects, complete = detect(rescan=args.rescan)
    if args.list:
        for project in projects:
            status = project.hidden_reason or "visible"
            print(f"{status}\t{','.join(sorted(project.sources))}\t{project.path}")
    for line in summarise(projects):
        print(line)
    print(f"drive scan complete: {complete}")
    print(f"seconds: {time.monotonic() - started:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
