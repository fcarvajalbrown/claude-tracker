# claude-tracker roadmap

## Open items

| # | Item | Release | Status | Detail |
| --- | --- | --- | --- | --- |
| 8 | GUI load time and redraw glitches: investigate whether the about 8 s startup and visual glitches when the list changes come from the video/rendering side (DPI scaling, GPU driver, CustomTkinter canvas redraws) rather than scoring. Done when: startup is timed by phase, for both the source run and the Desktop exe (exe launch to Python start, which includes the onefile unpack; imports; window build; `detect()`; scoring; first list render; first paint), and the phases add up to the measured total within 10%; each list change in `gui_smoke` (mode, filters, drive, search, scroll) is timed with render time kept apart from model time; the glitch is reproduced and its cause named with evidence (DPI awareness on/off, scaling factor, slot `grid_remove`/`grid` churn, CTk canvas redraws); a rendering cause and a scoring cause are each confirmed or ruled out by a measurement; the findings, with tables, are in `docs/research/load-time.md`, and each fix is a new ROADMAP item | 0.1.0 | In Progress | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |

## Release 0.1.0

Status: In Progress. Gate: items 1-5 Done, `pytest` green, `ClaudeTracker.exe` on the Desktop
launches and lists projects.

Research behind the plan: [docs/research/discovery.md](docs/research/discovery.md).
History: [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md).
