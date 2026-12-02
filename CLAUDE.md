# claude-tracker

A Windows desktop app, written in Python, that finds every folder Claude Code has been used in across
all drives and shows how far along each project is. Vision and scope: `docs/PRD.md`. Live work:
`ROADMAP.md`. Decisions: `docs/adr/`.

## Hard rules

**THE BUILD IS PORTABLE AND LANDS ON THE DESKTOP EVERY TIME CHANGELOG.md CHANGES. HARD RULE.**
Any commit that touches `CHANGELOG.md` must produce a fresh single-file portable
`ClaudeTracker.exe` (PyInstaller `--onefile`, no installer, no files outside the exe) and copy it to
the current user's Desktop. The repo-level `.githooks/post-commit` does this through
`tools/build/build.py`; it is enabled per clone with `git config core.hooksPath .githooks`, never
user-level or global config. If the hook did not run or the build failed, run
`python tools/build/build.py` by hand and confirm the exe on the Desktop before calling the change
done. See `docs/adr/0005-post-commit-desktop-build.md`.

**The repo is public.** No personal paths, usernames, project names or emails in code, docs, tests
or fixtures. Paths come from the environment at runtime (`Path.home()`, the Windows Desktop known
folder), never hard-coded.

## Stack

- Python 3.12+, Windows first.
- GUI: CustomTkinter + tksheet (ADR 0001).
- Build: PyInstaller onefile (ADR 0002).
- Detection sources and filters: ADR 0004. Progress formula and modes: ADR 0003.

## Layout

- `src/claude_tracker/` application package.
- `tools/build/build.py` portable build and Desktop copy.
- `.githooks/post-commit` repo-level trigger.
- `tests/` pytest suite.
