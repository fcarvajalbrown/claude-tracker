import json
import subprocess
from pathlib import Path

import pytest

from claude_tracker import progress
from claude_tracker.progress import (
    DONE,
    IN_PROGRESS,
    TODO,
    Level,
    Mode,
    count_history,
    parse_roadmap,
    score,
    score_version,
    status_value,
    version_ratio,
)


def write(base: Path, name: str, text: str) -> Path:
    target = base / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Done", (True, DONE)),
        ("**DONE.**", (True, DONE)),
        ("Done (on `main`, untagged)", (True, DONE)),
        ("In Progress", (True, IN_PROGRESS)),
        ("in-progress", (True, IN_PROGRESS)),
        ("WIP", (True, IN_PROGRESS)),
        ("Not Started", (True, TODO)),
        ("Blocked on SKP Forge UV phase", (True, TODO)),
        ("on_hold", (True, TODO)),
        ("Cancelled", (True, None)),
        ("wontfix", (True, None)),
        ("SPEC DONE", (False, None)),
        ("Doneness", (False, None)),
        ("", (False, None)),
    ],
)
def test_status_value_uses_closed_alias_table(text, expected):
    assert status_value(text) == expected


def test_checkboxes_count_leaves_only():
    text = "\n".join(
        [
            "- [x] parent done",
            "  - [x] child one",
            "  - [ ] child two",
            "- [~] in progress",
            "- [/] also in progress",
            "* [X] upper case",
            "1. [ ] numbered",
            "- [-] unknown state",
            "- [] malformed",
        ]
    )
    level, items = parse_roadmap(text)
    assert level is Level.CHECKBOX
    assert items == [DONE, TODO, IN_PROGRESS, IN_PROGRESS, DONE, TODO]


def test_table_uses_status_column_and_skips_other_tables():
    text = "\n".join(
        [
            "| # | Item | Status | Done check |",
            "| --- | --- | --- | --- |",
            "| 1 | Alpha | Done | done means done |",
            "| 2 | Beta | In Progress | |",
            "| 3 | Gamma | Not Started | |",
            "| 4 | Delta | Dropped | |",
            "| 5 | Epsilon | ??? | |",
            "",
            "| Version | Notes |",
            "|:---|---:|",
            "| 1.0 | Done |",
        ]
    )
    level, items = parse_roadmap(text)
    assert level is Level.TABLE
    assert items == [DONE, IN_PROGRESS, TODO]


def test_status_lines_ignored_when_leaf_items_exist():
    text = "\n".join(
        [
            "| # | Item | Status |",
            "| --- | --- | --- |",
            "| 2 | Item | Not Started |",
            "",
            "Status: In Progress. Gate: items Done.",
        ]
    )
    assert parse_roadmap(text) == (Level.TABLE, [TODO])


def test_status_lines_used_when_no_leaf_items():
    text = "\n".join(
        [
            "## Phase 1",
            "**Status: DONE.** Built.",
            "## Phase 2",
            "- Phase 2.1 Harness. Status: Not Started.",
            "Status: In Progress",
            "**Status: SPEC DONE (2026-01-01).**",
        ]
    )
    assert parse_roadmap(text) == (Level.STATUS_LINE, [DONE, TODO, IN_PROGRESS])


def test_checkboxes_and_tables_together_are_mixed():
    text = "\n".join(
        [
            "- [x] one",
            "| Item | Status |",
            "| --- | --- |",
            "| two | Blocked |",
        ]
    )
    assert parse_roadmap(text) == (Level.MIXED, [DONE, TODO])


def test_fenced_code_is_ignored():
    text = "\n".join(["```", "- [x] example", "Status: Done", "```", "- [ ] real"])
    assert parse_roadmap(text) == (Level.CHECKBOX, [TODO])


def test_empty_roadmap_has_no_items():
    assert parse_roadmap("# Roadmap\n\nNothing yet.\n") == (None, [])


def test_count_history_counts_top_level_items_only():
    text = "\n".join(
        [
            "# History",
            "Intro paragraph.",
            "- Item one",
            "  - nested detail",
            "* Item two",
            "1. Gate item: Done",
            "-not a bullet",
            "```",
            "- inside fence",
            "```",
        ]
    )
    assert count_history(text) == 3


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ((0, 0, 0), 0.0),
        ((0, 1, 0), 0.10),
        ((0, 3, 2), 0.32),
        ((0, 9, 5), 0.95),
        ((0, 12, 0), 0.99),
        ((0, 9, 99), 0.99),
        ((1, 0, 0), 1.0),
        ((3, 2, 1), 1.0),
    ],
)
def test_version_ratio(version, expected):
    assert version_ratio(*version) == pytest.approx(expected)


def test_version_prefers_changelog_and_skips_unreleased(tmp_path: Path):
    write(tmp_path, "CHANGELOG.md", "# Changelog\n\n## [Unreleased]\n\n## [0.3.2] - x\n\n## [0.3.1]\n")
    write(tmp_path, "pyproject.toml", '[project]\nversion = "0.9.0"\n')
    found = score_version(tmp_path)
    assert (found.file, found.version) == ("CHANGELOG.md", "0.3.2")
    assert found.ratio == pytest.approx(0.32)


@pytest.mark.parametrize(
    ("name", "text", "version"),
    [
        ("pyproject.toml", '[project]\nversion = "0.4.0"\n', "0.4.0"),
        ("pyproject.toml", '[tool.poetry]\nversion = "1.2"\n', "1.2.0"),
        ("package.json", json.dumps({"version": "v0.2.1-beta"}), "0.2.1"),
        ("Cargo.toml", '[package]\nname = "x"\nversion = "0.7.3"\n', "0.7.3"),
        ("Cargo.toml", '[workspace.package]\nversion = "2.0.0"\n', "2.0.0"),
    ],
)
def test_version_from_each_manifest(tmp_path: Path, name, text, version):
    write(tmp_path, name, text)
    assert score_version(tmp_path).version == version


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("pyproject.toml", "not = = toml"),
        ("pyproject.toml", '[project]\nname = "x"\n'),
        ("package.json", "{broken"),
        ("package.json", json.dumps({"version": "latest"})),
        ("CHANGELOG.md", "# Changelog\n\n## Unreleased\n"),
    ],
)
def test_version_tolerates_bad_or_missing_values(tmp_path: Path, name, text):
    write(tmp_path, name, text)
    assert score_version(tmp_path) is None


def test_fallback_uses_roadmap_with_history(tmp_path: Path):
    write(
        tmp_path,
        "ROADMAP.md",
        "| # | Item | Status |\n| --- | --- | --- |\n| 2 | A | In Progress |\n| 3 | B | Not Started |\n",
    )
    write(tmp_path, "docs/ROADMAP-HISTORY.md", "# History\n\n- Item 1 done\n- Item 6 done\n")
    write(tmp_path, "pyproject.toml", '[project]\nversion = "0.1.0"\n')
    result = score(str(tmp_path), Mode.FALLBACK, with_activity=False)
    assert result.source == "ROADMAP.md"
    assert result.roadmap.history_done == 2
    assert (result.roadmap.done, result.roadmap.in_progress, result.roadmap.todo) == (2, 1, 1)
    assert result.ratio == pytest.approx(2.5 / 4)
    assert result.percent == 62


def test_fallback_falls_to_version_when_roadmap_has_no_items(tmp_path: Path):
    write(tmp_path, "ROADMAP.md", "# Roadmap\n\nIdeas only.\n")
    write(tmp_path, "package.json", json.dumps({"version": "0.5.0"}))
    result = score(str(tmp_path), Mode.FALLBACK, with_activity=False)
    assert (result.source, result.percent) == ("package.json", 50)


def test_fallback_unknown_without_sources(tmp_path: Path):
    result = score(str(tmp_path), Mode.FALLBACK, with_activity=False)
    assert (result.source, result.ratio, result.percent) == ("unknown", None, None)


def test_roadmap_mode_never_uses_version(tmp_path: Path):
    write(tmp_path, "pyproject.toml", '[project]\nversion = "0.5.0"\n')
    result = score(str(tmp_path), Mode.ROADMAP, with_activity=False)
    assert result.source == "unknown"
    assert result.version.version == "0.5.0"


def test_version_mode_ignores_roadmap(tmp_path: Path):
    write(tmp_path, "ROADMAP.md", "- [x] done\n")
    write(tmp_path, "Cargo.toml", '[package]\nversion = "1.0.0"\n')
    result = score(str(tmp_path), Mode.VERSION, with_activity=False)
    assert (result.source, result.percent) == ("Cargo.toml", 100)
    assert result.roadmap.ratio == 1.0


def test_history_without_roadmap_is_not_a_roadmap_source(tmp_path: Path):
    write(tmp_path, "docs/ROADMAP-HISTORY.md", "- done\n")
    assert score(str(tmp_path), Mode.ROADMAP, with_activity=False).source == "unknown"


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        check=True,
        capture_output=True,
    )


def test_git_activity_counts_recent_commits(tmp_path: Path):
    git(tmp_path, "init", "-q")
    for index in range(3):
        write(tmp_path, "file.txt", str(index))
        git(tmp_path, "add", "file.txt")
        git(tmp_path, "commit", "-q", "-m", f"c{index}")
    activity = progress.git_activity(tmp_path)
    assert activity.recent_commits == 3
    assert activity.last_commit is not None
    assert progress.format_activity(activity).endswith("3 in 30d")


def test_git_activity_on_repo_without_commits(tmp_path: Path):
    git(tmp_path, "init", "-q")
    activity = progress.git_activity(tmp_path)
    assert activity == progress.GitActivity(last_commit=None, recent_commits=0)
    assert progress.format_activity(activity) == "no commits"


def test_git_activity_none_outside_repo(tmp_path: Path):
    assert progress.git_activity(tmp_path) is None
    assert progress.format_activity(None) == "no git"


def test_activity_is_separate_from_ratio(tmp_path: Path):
    git(tmp_path, "init", "-q")
    write(tmp_path, "ROADMAP.md", "- [ ] todo\n")
    git(tmp_path, "add", "ROADMAP.md")
    git(tmp_path, "commit", "-q", "-m", "c")
    result = score(str(tmp_path))
    assert result.ratio == 0.0
    assert result.activity.recent_commits == 1


def test_with_mode_matches_fresh_score(tmp_path: Path):
    write(tmp_path, "ROADMAP.md", "- [x] a\n- [ ] b\n")
    write(tmp_path, "pyproject.toml", '[project]\nversion = "0.3.0"\n')
    base = score(str(tmp_path), Mode.FALLBACK, with_activity=False)
    for mode in Mode:
        switched = progress.with_mode(base, mode)
        fresh = score(str(tmp_path), mode, with_activity=False)
        assert (switched.mode, switched.ratio, switched.source) == (fresh.mode, fresh.ratio, fresh.source)
