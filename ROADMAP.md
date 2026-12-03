# claude-tracker roadmap

## Open items

| # | Item | Release | Status | Detail |
| --- | --- | --- | --- | --- |
| 4 | Portable build: `tools/build/build.py` + `.githooks/post-commit`, copy to Desktop. Done when: `python tools/build/build.py` builds a single-file `ClaudeTracker.exe` with PyInstaller `--onefile --windowed` from a clean venv holding only the runtime dependencies and copies it to the Desktop known folder resolved at runtime; `.githooks/post-commit` runs it only when the commit touches `CHANGELOG.md` (shown by the first `CHANGELOG.md` commit producing a fresh Desktop exe, and a commit without it not building); enabled with `git config core.hooksPath .githooks` in this clone's `.git/config` only (`git config --show-origin` confirms), never `--global` or `--system`; `pytest` green; Felipe confirms the Desktop exe launches and lists projects | 0.1.0 | In Progress | [ADR 0002](docs/adr/0002-pyinstaller-onefile.md), [ADR 0005](docs/adr/0005-post-commit-desktop-build.md) |
| 5 | Public release: README, LICENSE, description and topics | 0.1.0 | Not Started | [PRD](docs/PRD.md) |
| 7 | GUI "Sort by" control: switch the list order between recent git activity (default), percentage and path | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |
| 8 | GUI load time and redraw glitches: investigate whether the about 8 s startup and visual glitches when the list changes come from the video/rendering side (DPI scaling, GPU driver, CustomTkinter canvas redraws) rather than scoring | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |

## Release 0.1.0

Status: In Progress. Gate: items 1-5 Done, `pytest` green, `ClaudeTracker.exe` on the Desktop
launches and lists projects.

Research behind the plan: [docs/research/discovery.md](docs/research/discovery.md).
History: [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md).
