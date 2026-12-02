# Session notes

## Current state

- Items 1, 2 and 6 Done. Item 3, GUI, In Progress: built and virtualized; waiting on Felipe to confirm the done check on screen with `PYTHONPATH=src python -m claude_tracker`, then move it to `docs/ROADMAP-HISTORY.md`.
- Drive scan cache lives at `%LOCALAPPDATA%\claude-tracker\drive-scan.json`; `--rescan` rebuilds it.
- CLIs need `PYTHONPATH=src` until the package is installed.
- `python tools/gui_smoke/gui_smoke.py [--profile]` opens a window for about 15 s; ask before running it.

## Open flags

- Backup mirrors of CLAUDE.md files show as visible scan-only projects; no rule matches them.
- Long `ROADMAP-HISTORY.md` files outweigh open items (one project reads 98% from 116 history bullets against 6 open rows).
- Status tables whose column is not headed `Status` are not read.
- Detail view has no per-phase breakdown or Claude usage, both of which the PRD lists.
- LICENSE for the public repo undecided (item 5).
- Desktop build hook not built yet (item 4).
