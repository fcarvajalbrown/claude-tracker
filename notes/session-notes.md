# Session notes

## Current state

- Items 1, 2 and 6 Done: detection with `package-cache` hidden reason, and progress scoring
  (`src/claude_tracker/progress.py`). Next: item 3, GUI (ADR 0001).
- Drive scan cache lives at `%LOCALAPPDATA%\claude-tracker\drive-scan.json`; `--rescan` rebuilds it.
- CLIs need `PYTHONPATH=src` until the package is installed.

## Open flags

- Backup mirrors of CLAUDE.md files show as visible scan-only projects; no rule matches them.
- Long `ROADMAP-HISTORY.md` files outweigh open items (each top-level bullet counts as one done
  item; one project reads 98% from 116 bullets against 6 open rows).
- Status tables whose column is not headed `Status` are not read.
- LICENSE for the public repo undecided (item 5).
- Desktop build hook not built yet (item 4).
