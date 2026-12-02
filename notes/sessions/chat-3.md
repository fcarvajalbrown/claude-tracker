# Chat 3

## Done

- 12 web searches on scoring roadmap items across levels; findings in `docs/research/discovery.md`.
- Felipe set the rules: leaf items only (checkboxes and `Status` table column; `Status:` lines only when neither exists), closed alias table, cancelled left out, each top-level `ROADMAP-HISTORY.md` item counts as done, version 0.x.y = minor/10 + patch/100 capped at 99%.
- ROADMAP item 2, progress scoring: `src/claude_tracker/progress.py`, 51 tests (81 in the suite, all green).
- CLI `PYTHONPATH=src python -m claude_tracker.progress [--mode fallback|roadmap|version] [--no-git]`: 146 visible, 75 scored, 71 unknown.

## Flags

- Opened: long history files outweigh open items; one project reads 98% from 116 history bullets against 6 open rows.
- Opened: status tables not headed `Status` are not read.
