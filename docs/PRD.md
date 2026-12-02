# claude-tracker PRD

## Problem

Claude Code gets used in many folders spread across several drives. Some have a `CLAUDE.md`, many do
not, and nothing shows them all in one place or says how far along each one is.

## Goal

One portable Windows app that lists every folder Claude Code has worked in and shows a completion
percentage per project, with a click-through detail view explaining where the number comes from.

## Users

Anyone running Claude Code on Windows. The repo is public; nothing personal is shipped.

## Detection (ADR 0004)

Three sources, merged by normalised path and checked against the disk:

1. `~/.claude.json`, `projects` map: exact paths, plus last-session cost and lines added/removed.
2. `~/.claude/projects/*/*.jsonl`: the `cwd` field of any session file still present. Folder names
   there are a lossy encoding of the path and are never decoded.
3. A walk of every fixed drive with `os.scandir` for `CLAUDE.md`, `.claude/` or `ROADMAP.md`,
   skipping system and dependency folders (`Windows`, `Program Files`, `node_modules`, `.git`,
   virtualenvs and similar).

Hidden by default, shown with a "Show hidden" toggle: paths that no longer exist, anything under
`AppData\Local\Temp` or a scratchpad, drive roots, the home folder, and `wsl.localhost` paths when
WSL is not reachable.

## Progress (ADR 0003)

Default mode is a fallback chain, one source per project, named in the detail view:

1. ROADMAP checkboxes and phase statuses: done = 1, in progress = 0.5, todo = 0
   (`[x]` / `[~]` / `[ ]`, `Done` / `In Progress` / `Not Started` / `Blocked`).
2. Otherwise the version from `CHANGELOG.md`, `pyproject.toml`, `package.json` or `Cargo.toml`,
   measured toward 1.0.0.
3. Otherwise "unknown".

A dropdown at the top switches the mode (Fallback, ROADMAP only, Version only). Git activity (last
commit, commits in the last 30 days) is shown beside the percentage and never mixed into it.

## GUI (ADR 0001)

- Top bar: mode dropdown, filters (drive, has ROADMAP, has CLAUDE.md, text search), Show hidden,
  Rescan.
- Main list: one row per project with a progress bar and percentage.
- Clicking a project opens a detail view: per-phase breakdown in a tksheet table, the source used,
  version, git activity, Claude usage from `~/.claude.json`.

## Build (ADR 0002, ADR 0005)

PyInstaller onefile `ClaudeTracker.exe`. A repo-level post-commit hook rebuilds it whenever a commit
touches `CHANGELOG.md` and copies it to the user's Desktop, resolved through the Windows known-folder
API so a OneDrive-redirected Desktop works.

## Non-goals

- Token or cost analytics (ccusage and similar tools already cover it).
- Editing projects or ROADMAPs from the app.
- macOS and Linux in v0.1.0.
