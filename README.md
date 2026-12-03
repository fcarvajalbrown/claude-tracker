# claude-tracker

A portable Windows desktop app that finds every folder you have used Claude Code in, on every drive, and shows how far along each project is.

Claude Code work ends up scattered across drives. Some folders have a `CLAUDE.md`, many don't, and nothing lists them in one place. claude-tracker builds that list and puts a completion percentage next to each project, with a detail view that names the file the number came from.

## What it does

- Projects come from three sources, merged by path: the `projects` map in `~/.claude.json`, the working directory recorded in each session file under `~/.claude/projects/`, and a walk of every fixed drive looking for `CLAUDE.md`, `.claude/` or `ROADMAP.md`. The drive walk is cached and resumable; Rescan rebuilds it.
- Hidden by default: folders that no longer exist, temp and scratchpad folders, drive roots, the home folder, package caches and unreachable WSL paths. Every hidden folder carries a reason, and the Show hidden switch brings them back.
- Progress comes from a fallback chain. A `ROADMAP.md` with checkboxes (`[x]`, `[~]`, `[ ]`) or a `Status` column (`Done`, `In Progress`, `Not Started`, `Blocked`) comes first; items in `docs/ROADMAP-HISTORY.md` count as done. Without a ROADMAP, the version in `CHANGELOG.md`, `pyproject.toml`, `package.json` or `Cargo.toml` is measured toward 1.0.0. Otherwise the project reads as unknown.
- Git activity (last commit, commits in the last 30 days) sits beside the percentage and is never mixed into it.

The top bar has a mode selector (fallback, ROADMAP only, version only), a drive filter, Has ROADMAP and Has CLAUDE.md filters, a path search, Show hidden and Rescan.

## Run it

Windows. There is no installer: `ClaudeTracker.exe` is a single file that runs from wherever you put it and writes nothing next to itself. Its only state is the drive scan cache in `%LOCALAPPDATA%\claude-tracker\drive-scan.json`.

There is no prebuilt download yet. Build the exe with the steps below, then double-click `ClaudeTracker.exe` on your Desktop.

## Build from source

Needs Python 3.12 or newer and Git for Windows.

```
git clone https://github.com/fcarvajalbrown/claude-tracker.git
cd claude-tracker
git config core.hooksPath .githooks
python tools/build/build.py
```

`tools/build/build.py` creates a clean venv in `.build-venv/` with only the runtime dependencies and PyInstaller, builds a onefile `ClaudeTracker.exe` and copies it to your Desktop (the real Desktop folder, OneDrive redirection included). It takes about a minute.

The `git config core.hooksPath .githooks` line turns on the repo's post-commit hook for this clone only. From then on, every commit that touches `CHANGELOG.md` rebuilds the exe and puts a fresh copy on the Desktop. Run it once per clone. It writes to that clone's `.git/config` only.

## Develop

```
python -m pip install -e . pytest
python -m pytest
python -m claude_tracker
```

The detection and scoring modules also run on their own and print to the console:

```
python -m claude_tracker.detection --list
python -m claude_tracker.progress --mode roadmap
```

Both take `--rescan` to ignore the cached drive scan.

## Docs

- [Product requirements](docs/PRD.md)
- [Roadmap](ROADMAP.md) and [changelog](CHANGELOG.md)
- [Architecture decisions](docs/adr/README.md)

## License

[MIT](LICENSE)
