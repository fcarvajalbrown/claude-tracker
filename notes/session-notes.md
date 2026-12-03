# Session notes

## Current state

- Items 1-8 Done. Next open item: 9 (parallel `git_activity`). Load-time findings: `docs/research/load-time.md`.
- Drive scan cache lives at `%LOCALAPPDATA%\claude-tracker\drive-scan.json`; `--rescan` rebuilds it.
- CLIs need `PYTHONPATH=src` until the package is installed.
- `python tools/gui_smoke/gui_smoke.py [--profile] [--no-dpi-awareness]` opens a window for about 15 s; ask before running it. `tools/startup_profile/startup_profile.py` is headless.
- `.githooks/post-commit` builds `ClaudeTracker.exe` to the Desktop on any commit touching `CHANGELOG.md` (about 1 min); each clone enables it with `git config core.hooksPath .githooks`.

## Open flags

- `.githooks/post-commit` runs `python`; when `.build-venv` is first on PATH, the build tries to delete its own running `python.exe` and fails (WinError 5). Workaround: run `tools/build/build.py` with the system Python.
- Backup mirrors of CLAUDE.md files show as visible scan-only projects; no rule matches them.
- Long `ROADMAP-HISTORY.md` files outweigh open items (one project reads 98% from 116 history bullets against 6 open rows).
- Status tables whose column is not headed `Status` are not read.
- Detail view has no per-phase breakdown or Claude usage, both of which the PRD lists.
- No prebuilt download: the README tells users to build the exe themselves; no GitHub Release exists yet.
- Plain bullets under an `## Open items` heading are not read as items: a ROADMAP with only such bullets plus a history file scores 100% (seen on a real repo with blocked open bullets).
- `tools/build/build.py` is not in the script index: the index spec skips every folder named `build`.
