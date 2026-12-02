# Discovery research

## Where Claude Code records projects

- `~/.claude.json` has a `projects` map keyed by the real path (forward slashes). It keeps paths
  after their session files are pruned, and stores per-project `lastCost`, `lastLinesAdded`,
  `lastLinesRemoved`, `lastSessionId`. On the development machine it held 207 paths against 136
  folders in `~/.claude/projects`, most of which held only `memory/`.
- `~/.claude/projects/<encoded>/<session>.jsonl`: each line carries `cwd`. The folder-name encoding
  replaces separators, dashes, dots and non-ASCII with `-` and cannot be decoded reliably
  (anthropics/claude-code issues 9221, 7009, 18829). Tools such as ccm read `cwd` instead.
- `cwd` may appear with forward or back slashes, and as `\\wsl.localhost\<distro>\...` UNC paths.

## Scanning drives

- `os.scandir` avoids per-entry stat calls on Windows; PEP 471 measured `os.walk` 8-9x faster after
  switching to it. Threading helps mainly on network shares.

## Progress heuristics

- No standard exists. The common baseline is checked items over total (markdown task-list tools,
  Obsidian project-tracker). Redmine and Jira weight items by estimate when present.

## GUI and packaging

- CustomTkinter is built on stdlib tkinter; recent PyInstaller collects its theme and font data, so
  `--onefile` works. Forks (ctkmaker-core, Custom2kinter) add nothing needed here.
- tksheet is the mature table widget usable inside a CustomTkinter window; CTkTable lacks sorting.
- PySide6-Essentials with excludes and UPX still lands around 30-80 MB per onefile build.

## Rebuild trigger

- `git diff-tree --no-commit-id --name-only -r HEAD` lists files in the last commit, including the
  first commit, so a post-commit hook can rebuild only when `CHANGELOG.md` is among them.

## First detection run

- Development machine, three fixed drives: 314 merged paths, 183 visible and 131 hidden (114
  missing, 15 temp, 1 drive root, 1 home). By source: 180 from `~/.claude.json` (207 keys before
  case and slash merging), 87 from session `cwd`, 186 from the drive scan.
- Full drive scan took 203 s; a cached rerun takes 0.2 s.
- Session files total 9.9 GB, so only the first 200 lines of each top-level `.jsonl` are searched
  for `cwd`; subagent `.jsonl` files one level deeper are skipped.
- Of 118 visible paths found only by the scan, a share are third-party copies, not projects: the Go
  module cache, editor extension folders (`.vscode-oss`), `.bun`, `.cargo`, `AppData` and `vendor`
  folders, plus backup mirrors of CLAUDE.md files. ADR 0004 has no rule for these yet.
- `\\wsl.localhost` paths show as visible while the distro is running.
