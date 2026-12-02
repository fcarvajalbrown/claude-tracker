import json
from pathlib import Path

import pytest

from claude_tracker import detection
from claude_tracker.detection import (
    HideContext,
    from_claude_json,
    from_sessions,
    hidden_reason,
    merge,
    normalise,
    scan_drives,
)


def make_dir(base: Path, *parts: str) -> Path:
    target = base.joinpath(*parts)
    target.mkdir(parents=True, exist_ok=True)
    return target


@pytest.fixture
def context(tmp_path: Path) -> HideContext:
    home = make_dir(tmp_path, "home")
    temp = make_dir(tmp_path, "systemp")
    return HideContext(
        home=detection.path_key(str(home)),
        temp_dirs=(detection.path_key(str(temp)),),
    )


def test_normalise_slashes_case_and_trailing_separator():
    assert normalise("c:/Work/Alpha/") == "C:\\Work\\Alpha"
    assert normalise("C:\\Work\\\\Alpha") == "C:\\Work\\Alpha"
    assert normalise("d:") == "D:\\"
    assert normalise("D:\\") == "D:\\"
    assert normalise("//wsl.localhost/distro/root/x") == "\\\\wsl.localhost\\distro\\root\\x"


def test_path_key_is_case_insensitive():
    assert detection.path_key("C:/Work/ALPHA") == detection.path_key("c:\\work\\alpha\\")


def test_from_claude_json_reads_project_keys(tmp_path: Path):
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps({"projects": {"C:/Work/Alpha": {"lastCost": 1}, "D:/Beta": {}}}),
        encoding="utf-8",
    )
    assert from_claude_json(config) == ["C:/Work/Alpha", "D:/Beta"]


@pytest.mark.parametrize("content", ["not json", "[]", '{"projects": []}', "{}"])
def test_from_claude_json_tolerates_bad_input(tmp_path: Path, content: str):
    config = tmp_path / "config.json"
    config.write_text(content, encoding="utf-8")
    assert from_claude_json(config) == []


def test_from_claude_json_missing_file(tmp_path: Path):
    assert from_claude_json(tmp_path / "absent.json") == []


def test_from_sessions_reads_first_cwd(tmp_path: Path):
    projects = make_dir(tmp_path, "projects")
    first = make_dir(projects, "C--Work-Alpha")
    (first / "one.jsonl").write_text(
        '{"type":"mode"}\n{"cwd":"C:\\\\Work\\\\Alpha","x":1}\n{"cwd":"C:\\\\Other"}\n',
        encoding="utf-8",
    )
    second = make_dir(projects, "D--Beta")
    (second / "two.jsonl").write_text('{"type":"mode"}\n', encoding="utf-8")
    nested = make_dir(second, "subagents")
    (nested / "three.jsonl").write_text('{"cwd":"E:/Nested"}\n', encoding="utf-8")
    assert from_sessions(projects) == ["C:\\Work\\Alpha"]


def test_from_sessions_missing_dir(tmp_path: Path):
    assert from_sessions(tmp_path / "nope") == []


def build_tree(root: Path) -> None:
    (make_dir(root, "alpha") / "CLAUDE.md").write_text("x", encoding="utf-8")
    make_dir(root, "beta", ".claude")
    (make_dir(root, "group", "gamma") / "ROADMAP.md").write_text("x", encoding="utf-8")
    make_dir(root, "plain", "deeper")
    (make_dir(root, "node_modules", "pkg") / "CLAUDE.md").write_text("x", encoding="utf-8")
    (make_dir(root, "Windows", "inner") / "CLAUDE.md").write_text("x", encoding="utf-8")
    (make_dir(root, "Program Files", "app") / "ROADMAP.md").write_text("x", encoding="utf-8")
    (make_dir(root, "alpha", ".git", "hooks") / "CLAUDE.md").write_text("x", encoding="utf-8")
    env = make_dir(root, "custom-env")
    (env / "pyvenv.cfg").write_text("home = x", encoding="utf-8")
    (make_dir(env, "Lib", "pkg") / "CLAUDE.md").write_text("x", encoding="utf-8")
    (make_dir(root, ".venv", "pkg") / "CLAUDE.md").write_text("x", encoding="utf-8")


def found_names(found: list[str], root: Path) -> set[str]:
    base = normalise(str(root))
    return {path[len(base) + 1 :] for path in found}


def test_scan_finds_markers_and_skips_excluded(tmp_path: Path):
    root = make_dir(tmp_path, "drive")
    build_tree(root)
    found, complete = scan_drives([str(root)], tmp_path / "cache.json")
    assert complete
    assert found_names(found, root) == {"alpha", "beta", "group\\gamma"}


def test_scan_uses_cache_when_complete(tmp_path: Path):
    root = make_dir(tmp_path, "drive")
    build_tree(root)
    cache = tmp_path / "cache.json"
    scan_drives([str(root)], cache)
    (make_dir(root, "late") / "CLAUDE.md").write_text("x", encoding="utf-8")
    found, _ = scan_drives([str(root)], cache)
    assert "late" not in found_names(found, root)
    found, _ = scan_drives([str(root)], cache, rescan=True)
    assert "late" in found_names(found, root)


def test_scan_ignores_cache_for_other_roots(tmp_path: Path):
    first = make_dir(tmp_path, "first")
    second = make_dir(tmp_path, "second")
    (make_dir(second, "proj") / "CLAUDE.md").write_text("x", encoding="utf-8")
    cache = tmp_path / "cache.json"
    scan_drives([str(first)], cache)
    found, _ = scan_drives([str(second)], cache)
    assert found_names(found, second) == {"proj"}


def test_scan_resumes_after_interruption(tmp_path: Path):
    root = make_dir(tmp_path, "drive")
    build_tree(root)
    cache = tmp_path / "cache.json"
    partial, complete = scan_drives([str(root)], cache, max_dirs=3)
    assert not complete
    saved = json.loads(cache.read_text(encoding="utf-8"))
    assert saved["complete"] is False
    assert saved["pending"]
    found, complete = scan_drives([str(root)], cache)
    assert complete
    assert found_names(found, root) == {"alpha", "beta", "group\\gamma"}
    assert len(found) == len(set(found))


def test_hidden_reasons(tmp_path: Path, context: HideContext):
    real = make_dir(tmp_path, "work", "real")
    temp_child = make_dir(tmp_path, "systemp", "claude", "x")
    scratch = make_dir(tmp_path, "elsewhere", "scratchpad")
    assert hidden_reason(str(real), context) is None
    assert hidden_reason(str(tmp_path / "gone"), context) == "missing"
    assert hidden_reason(str(tmp_path / "home"), context) == "home"
    assert hidden_reason(str(temp_child), context) == "temp"
    assert hidden_reason(str(scratch), context) == "scratchpad"


def test_default_context_includes_local_appdata_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    local = make_dir(tmp_path, "Local")
    make_dir(local, "Temp")
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.delenv("TEMP", raising=False)
    monkeypatch.delenv("TMP", raising=False)
    context = detection.default_hide_context()
    assert context.temp_dirs == (detection.path_key(str(local / "Temp")),)
    child = make_dir(local, "Temp", "claude", "session")
    assert hidden_reason(str(child), context) == "temp"


def test_hidden_drive_root(context: HideContext):
    anchor = Path.cwd().anchor
    assert hidden_reason(anchor, context) == "drive-root"


def test_hidden_unreachable_wsl(context: HideContext, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(detection.os.path, "isdir", lambda path: False)
    assert hidden_reason("//wsl.localhost/nodistro/root/x", context) == "wsl-unreachable"
    assert hidden_reason("\\\\wsl$\\nodistro\\x", context) == "wsl-unreachable"


def test_merge_combines_sources_by_normalised_path(tmp_path: Path, context: HideContext):
    real = make_dir(tmp_path, "Work", "Alpha")
    forward = str(real).replace("\\", "/")
    projects = merge(
        {
            "claude.json": [forward.lower(), str(tmp_path / "missing")],
            "session": [str(real) + "\\"],
            "scan": [str(real).upper()],
        },
        context,
    )
    by_hidden = {project.hidden: project for project in projects}
    assert len(projects) == 2
    assert by_hidden[False].sources == {"claude.json", "session", "scan"}
    assert by_hidden[True].hidden_reason == "missing"


def test_detect_end_to_end(tmp_path: Path, context: HideContext):
    drive = make_dir(tmp_path, "drive")
    build_tree(drive)
    claude_home = make_dir(tmp_path, "home", ".claude")
    session_dir = make_dir(claude_home, "projects", "encoded")
    (session_dir / "s.jsonl").write_text(
        json.dumps({"cwd": str(drive / "plain")}) + "\n", encoding="utf-8"
    )
    config = tmp_path / "home" / ".claude.json"
    config.write_text(
        json.dumps({"projects": {str(tmp_path / "home").replace("\\", "/"): {}}}),
        encoding="utf-8",
    )
    projects, complete = detection.detect(
        claude_home=claude_home,
        config_path=config,
        roots=[str(drive)],
        cache_path=tmp_path / "cache.json",
        context=context,
    )
    assert complete
    visible = {Path(project.path).name for project in projects if not project.hidden}
    hidden = {project.hidden_reason for project in projects if project.hidden}
    assert visible == {"alpha", "beta", "gamma", "plain"}
    assert hidden == {"home"}
    lines = list(detection.summarise(projects))
    assert lines[0] == "visible: 4"
    assert lines[1] == "hidden: 1"


@pytest.mark.parametrize(
    "parts",
    [
        ("u", "AppData", "Roaming", "tool"),
        ("repo", "vendor", "lib"),
        ("py", "Lib", "site-packages", "pkg"),
        ("u", ".bun", "install", "pkg"),
        ("u", ".cargo", "registry", "crate"),
        ("u", ".vscode-oss", "extensions", "ext"),
        ("u", "go", "pkg", "mod", "example.com", "mod@v1.2.3"),
    ],
)
def test_package_cache_by_folder_name(tmp_path: Path, context: HideContext, parts):
    target = make_dir(tmp_path, *parts)
    assert hidden_reason(str(target), context) == "package-cache"


def test_package_cache_by_cachedir_tag(tmp_path: Path, context: HideContext):
    cache = make_dir(tmp_path, "build-output")
    (cache / "CACHEDIR.TAG").write_bytes(
        b"Signature: 8a477f597d28d172789f06886806bc55\n# cache\n"
    )
    nested = make_dir(cache, "deep", "pkg")
    assert hidden_reason(str(cache), context) == "package-cache"
    assert hidden_reason(str(nested), context) == "package-cache"


def test_cachedir_tag_without_signature_is_ignored(tmp_path: Path, context: HideContext):
    folder = make_dir(tmp_path, "notcache")
    (folder / "CACHEDIR.TAG").write_text("hello", encoding="utf-8")
    assert hidden_reason(str(folder), context) is None


def test_at_sign_without_version_is_not_cache(tmp_path: Path, context: HideContext):
    folder = make_dir(tmp_path, "team@home", "project")
    assert hidden_reason(str(folder), context) is None
