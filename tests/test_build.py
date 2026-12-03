import importlib.util
import subprocess
from pathlib import Path

import pytest

BUILD_PY = Path(__file__).resolve().parents[1] / "tools" / "build" / "build.py"
_spec = importlib.util.spec_from_file_location("build_tool", BUILD_PY)
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
        check=True,
        capture_output=True,
    )


def _commit(repo: Path, name: str) -> None:
    (repo / name).write_text(name + "\n", encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "--no-verify", "-m", f"add {name}")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    return tmp_path


def test_root_commit_with_changelog_triggers(repo: Path) -> None:
    _commit(repo, "CHANGELOG.md")
    assert build.changelog_in_head(repo)


def test_commit_without_changelog_does_not_trigger(repo: Path) -> None:
    _commit(repo, "CHANGELOG.md")
    _commit(repo, "other.txt")
    assert not build.changelog_in_head(repo)


def test_nested_changelog_does_not_trigger(repo: Path) -> None:
    (repo / "docs").mkdir()
    _commit(repo, "docs/CHANGELOG.md")
    assert not build.changelog_in_head(repo)


def test_desktop_folder_is_an_existing_directory() -> None:
    assert build.desktop_folder().is_dir()


def test_hook_calls_build_with_changelog_guard() -> None:
    hook = (BUILD_PY.parents[2] / ".githooks" / "post-commit").read_text(encoding="utf-8")
    assert "tools/build/build.py --if-changelog" in hook
