from pathlib import Path

from claude_tracker.detection import Project
from claude_tracker.model import (
    ALL_DRIVES,
    Filters,
    Row,
    Sort,
    build_row,
    detail_rows,
    drive_of,
    drives,
    mode_from_label,
    sort_from_label,
    switch_mode,
    visible_rows,
)
from claude_tracker.progress import GitActivity, Mode, Progress, RoadmapScore


def make_row(
    path: str,
    last_commit: float | None = None,
    hidden_reason: str | None = None,
    has_roadmap: bool = False,
    has_claude_md: bool = False,
    ratio: float | None = None,
) -> Row:
    progress = Progress(
        path=path,
        mode=Mode.FALLBACK,
        ratio=ratio,
        source="unknown",
        roadmap=RoadmapScore(file="ROADMAP.md", level=None) if has_roadmap else None,
        version=None,
        activity=None if last_commit is None else GitActivity(last_commit, 0),
    )
    project = Project(path=path, sources={"scan"}, hidden_reason=hidden_reason)
    return Row(project=project, progress=progress, has_claude_md=has_claude_md)


def paths(rows: list[Row]) -> list[str]:
    return [row.path for row in rows]


def test_drive_of_local_and_unc():
    assert drive_of("c:\\Projects\\a") == "C:"
    assert drive_of("\\\\wsl.localhost\\kali-linux\\home\\a") == "\\\\WSL.LOCALHOST\\KALI-LINUX"


def test_drives_lists_all_first_then_sorted():
    rows = [make_row("D:\\a"), make_row("C:\\b"), make_row("D:\\c")]
    assert drives(rows) == [ALL_DRIVES, "C:", "D:"]


def test_hidden_rows_need_show_hidden():
    rows = [make_row("C:\\a"), make_row("C:\\gone", hidden_reason="missing")]
    assert paths(visible_rows(rows, Filters())) == ["C:\\a"]
    assert set(paths(visible_rows(rows, Filters(show_hidden=True)))) == {"C:\\a", "C:\\gone"}


def test_filters_drive_roadmap_claude_md_and_text():
    rows = [
        make_row("C:\\alpha", has_roadmap=True),
        make_row("D:\\beta", has_claude_md=True),
        make_row("D:\\Gamma", has_roadmap=True, has_claude_md=True),
    ]
    assert paths(visible_rows(rows, Filters(drive="D:"))) == ["D:\\beta", "D:\\Gamma"]
    assert paths(visible_rows(rows, Filters(has_roadmap=True))) == ["C:\\alpha", "D:\\Gamma"]
    assert paths(visible_rows(rows, Filters(has_claude_md=True))) == ["D:\\beta", "D:\\Gamma"]
    assert paths(visible_rows(rows, Filters(text="  gam "))) == ["D:\\Gamma"]


def test_order_is_most_recent_commit_first_then_no_git_by_path():
    rows = [
        make_row("C:\\b"),
        make_row("C:\\old", last_commit=100.0),
        make_row("C:\\a"),
        make_row("C:\\new", last_commit=200.0),
    ]
    assert paths(visible_rows(rows, Filters())) == ["C:\\new", "C:\\old", "C:\\a", "C:\\b"]


def test_default_sort_is_activity():
    rows = [make_row("C:\\a"), make_row("C:\\b", last_commit=1.0)]
    assert paths(visible_rows(rows, Filters())) == paths(visible_rows(rows, Filters(), Sort.ACTIVITY))
    assert paths(visible_rows(rows, Filters())) == ["C:\\b", "C:\\a"]


def test_percent_sort_is_highest_first_then_unknown_ties_by_path():
    rows = [
        make_row("C:\\unknown"),
        make_row("C:\\low", ratio=0.1),
        make_row("C:\\Tie-b", ratio=0.8),
        make_row("C:\\full", ratio=1.0),
        make_row("C:\\tie-a", ratio=0.8),
        make_row("C:\\also-unknown"),
    ]
    assert paths(visible_rows(rows, Filters(), Sort.PERCENT)) == [
        "C:\\full",
        "C:\\tie-a",
        "C:\\Tie-b",
        "C:\\low",
        "C:\\also-unknown",
        "C:\\unknown",
    ]


def test_path_sort_is_a_to_z_ignoring_case():
    rows = [
        make_row("D:\\beta", last_commit=5.0),
        make_row("C:\\Zeta"),
        make_row("C:\\alpha", ratio=0.5),
        make_row("c:\\Mid"),
    ]
    assert paths(visible_rows(rows, Filters(), Sort.PATH)) == [
        "C:\\alpha",
        "c:\\Mid",
        "C:\\Zeta",
        "D:\\beta",
    ]


def test_activity_ties_break_on_path():
    rows = [make_row("C:\\b", last_commit=7.0), make_row("C:\\A", last_commit=7.0)]
    assert paths(visible_rows(rows, Filters(), Sort.ACTIVITY)) == ["C:\\A", "C:\\b"]


def test_sort_filters_still_apply():
    rows = [make_row("C:\\a", ratio=0.2), make_row("D:\\b", ratio=0.9)]
    assert paths(visible_rows(rows, Filters(drive="C:"), Sort.PERCENT)) == ["C:\\a"]


def test_sort_labels_round_trip():
    assert sort_from_label("Recent activity") is Sort.ACTIVITY
    assert sort_from_label("Percentage") is Sort.PERCENT
    assert sort_from_label("Path") is Sort.PATH


def test_mode_labels_round_trip():
    assert mode_from_label("Fallback") is Mode.FALLBACK
    assert mode_from_label("ROADMAP only") is Mode.ROADMAP
    assert mode_from_label("Version only") is Mode.VERSION


def write(base: Path, name: str, text: str) -> None:
    (base / name).write_text(text, encoding="utf-8")


def test_switch_mode_and_detail_name_the_source(tmp_path: Path):
    write(tmp_path, "ROADMAP.md", "- [x] a\n- [ ] b\n")
    write(tmp_path, "pyproject.toml", '[project]\nversion = "0.3.0"\n')
    write(tmp_path, "CLAUDE.md", "x\n")
    project = Project(path=str(tmp_path), sources={"scan", "session"})
    row = build_row(project, Mode.FALLBACK, with_activity=False)
    assert row.has_claude_md and row.has_roadmap
    detail = dict(detail_rows(row))
    assert detail["Source file"] == "ROADMAP.md"
    assert detail["Percentage"] == "50%"
    assert detail["Items done"] == "1"
    assert detail["Detected by"] == "scan, session"
    [version_row] = switch_mode([row], Mode.VERSION)
    detail = dict(detail_rows(version_row))
    assert detail["Mode"] == "Version only"
    assert detail["Source file"] == "pyproject.toml"
    assert detail["Version"] == "0.3.0"


def test_detail_for_project_with_nothing(tmp_path: Path):
    row = build_row(Project(path=str(tmp_path), sources={"scan"}), Mode.FALLBACK, with_activity=False)
    detail = dict(detail_rows(row))
    assert detail["Percentage"] == "?"
    assert detail["Source file"] == "unknown"
    assert detail["ROADMAP"] == "none"
    assert detail["Version"] == "none"
    assert detail["Git activity"] == "no git"
