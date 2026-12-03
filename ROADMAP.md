# claude-tracker roadmap

## Open items

| # | Item | Release | Status | Detail |
| --- | --- | --- | --- | --- |
| 5 | Public release: README, LICENSE, description and topics. Done when: README.md covers what the app does, running the exe, building from source and the `git config core.hooksPath .githooks` line; LICENSE file present and `gh repo view --json licenseInfo` names it; `gh repo view` shows a description of at most 150 characters and 6-10 topics whose topic pages each show a nonzero public repo count; a grep of tracked files finds no personal paths, usernames or emails; `pytest` green | 0.1.0 | In Progress | [PRD](docs/PRD.md) |
| 7 | GUI "Sort by" control: switch the list order between recent git activity (default), percentage and path | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |
| 8 | GUI load time and redraw glitches: investigate whether the about 8 s startup and visual glitches when the list changes come from the video/rendering side (DPI scaling, GPU driver, CustomTkinter canvas redraws) rather than scoring | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |

## Release 0.1.0

Status: In Progress. Gate: items 1-5 Done, `pytest` green, `ClaudeTracker.exe` on the Desktop
launches and lists projects.

Research behind the plan: [docs/research/discovery.md](docs/research/discovery.md).
History: [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md).
