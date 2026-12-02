# Chat 4

## Done

- ROADMAP item 3 done check written; item 3 set In Progress.
- `progress.resolve` and `progress.with_mode`: switching mode re-resolves the ratio without rescoring or rerunning git.
- `src/claude_tracker/model.py`: filters (drive, has ROADMAP, has CLAUDE.md, text, show hidden), order by most recent commit first (Felipe's choice), detail rows naming the source file; 8 tests (90 in the suite, all green).
- `src/claude_tracker/gui.py` and `__main__.py`: CustomTkinter window, mode dropdown, filters, Show hidden, Rescan, tksheet detail view; scoring runs on a background thread.
- Felipe checked the window: it works, but asked for speed first. Profiling showed CTk layout of hundreds of row widgets; the list is now virtualized (fixed row slots). Filters 0.5-0.9 s to 0.07-0.23 s, first Show hidden 5.4 s to 0.01 s.
- `tools/gui_smoke/gui_smoke.py [--profile]`: opens the window, drives every control, prints timings, closes.
- Dependencies pinned in `pyproject.toml`: customtkinter 5.2.2, tksheet 7.6.0.

## Flags

- Opened: item 3 still needs Felipe's on-screen confirmation of the virtualized list before it moves to history.
- Opened: ROADMAP item 7, Sort by control (Felipe's request).
- Opened: ROADMAP item 8, startup time (about 8 s) and redraw glitches, possibly video/rendering side (Felipe's request).
- Opened: the PRD's detail view lists a per-phase breakdown and Claude usage from `~/.claude.json`; neither is shown, because RoadmapScore keeps no item names and detection does not keep usage.
