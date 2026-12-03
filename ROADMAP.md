# claude-tracker roadmap

## Open items

| # | Item | Release | Status | Detail |
| --- | --- | --- | --- | --- |
| 7 | GUI "Sort by" control: switch the list order between recent git activity (default), percentage and path. Done when: the top bar has a "Sort by" menu with Recent activity (default), Percentage and Path; model tests show Recent activity puts the newest commit first and no-git last, Percentage puts the highest first and unknown last, Path goes A-Z ignoring case, and ties break on path A-Z; changing the sort or filters keeps the selected project; `pytest` green | 0.1.0 | In Progress | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |
| 8 | GUI load time and redraw glitches: investigate whether the about 8 s startup and visual glitches when the list changes come from the video/rendering side (DPI scaling, GPU driver, CustomTkinter canvas redraws) rather than scoring | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |

## Release 0.1.0

Status: In Progress. Gate: items 1-5 Done, `pytest` green, `ClaudeTracker.exe` on the Desktop
launches and lists projects.

Research behind the plan: [docs/research/discovery.md](docs/research/discovery.md).
History: [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md).
