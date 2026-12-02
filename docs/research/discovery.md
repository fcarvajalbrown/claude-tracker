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

## Telling package caches from projects

- No standard algorithm exists. Project finders use fixed folder-name lists: devcap-core `SKIP_DIRS`
  (`node_modules`, `vendor`, `target`, `dist`), the VS Code Project Manager `ignoredFolders` setting,
  kondo per-ecosystem artifact lists, and GitHub Linguist `vendor.yml` regexes such as
  `(^|/)node_modules/`, `(^|/)cache/`, `(^|/)dist/`.
- The one written standard is the Cache Directory Tagging Specification (`CACHEDIR.TAG`, Bryan Ford):
  a regular file whose first 43 bytes are `Signature: 8a477f597d28d172789f06886806bc55`, placed in the
  topmost cache folder and covering its whole subtree. uv, pipx, Borg and Gradle 8.1+ write it, Cargo
  writes it in `target/`; restic, Borg and GNU tar skip tagged folders with `--exclude-caches`. No
  source confirmed npm, pip or the Go module cache writing it.
- The Go module cache (`GOMODCACHE`, default `GOPATH/pkg/mod`) names every module folder
  `<path>@<version>` and makes it read-only, so a path component holding `@v` marks it.
- Sources: bford.info/cachedir, docs.rs cachedir and uv-fs, internals.rust-lang.org CACHEDIR.TAG
  pre-RFC, restic and Borg docs, Linguist `vendor.yml` (Debian 7.27.0 mirror), go.dev Go Modules
  wiki, devcap-core and kondo-lib sources, alefragnani/vscode-project-manager.

## Detection run with package-cache rule

- Full rescan, 92 s: 344 merged paths, 146 visible and 198 hidden (114 missing, 45 temp, 37
  package-cache, 1 drive root, 1 home). The Go module cache, editor extension, `.bun`, `.cargo`,
  `AppData` and `vendor` entries are all hidden.
- 81 visible paths still come from the scan alone; the largest groups are Desktop folders and a
  backup mirror of CLAUDE.md files, which no ADR 0006 rule matches.
- A scan run while pytest is running picks up test fixtures; pytest now writes them to
  `.pytest-tmp` in the repo and deletes it at session end.

## Scoring ROADMAP items across levels

- No standard says how to score a markdown roadmap. Project tools agree on one rule: progress is
  entered on leaf items only and summary rows are derived from them, never added to them. Oracle
  physical percent complete uses lowest-level tasks; Clarity makes summary percent read-only;
  Redmine first averaged leaf issues, then moved to direct children in 2015 (issue 20995); Portfolio
  for Jira ignores children once a parent is done.
- Weights by estimate or duration (Redmine 23511, Smartsheet, MS Project) need data ROADMAP files do
  not carry; unweighted done over total is the markdown baseline (GitHub task lists, Obsidian
  Checklist Progress, Project Milestone GPT Tracker, GSD "plans complete" fraction).
- Checkboxes are matched by regex: deciduous uses `^-\s+\[([ xX])\]\s+(.+)$`; Task Cascade ignores
  malformed boxes such as `- []` and `- [xyz]`; Hexfield Deck adds a third, in-progress box state.
- Status words are matched against a closed alias list after lowercasing and dropping hyphens and
  underscores (pmat roadmap schema): completed = done, finished, closed; inprogress = wip, active,
  started, working; planned = todo, open, pending, new; blocked = stuck, waiting, on-hold; cancelled =
  canceled, dropped, wontfix. ai-engineering-from-scratch maps status glyphs the same way.
- Sources: docs.oracle.com physical percent complete, knowledge.broadcom.com article 125361,
  redmine.org issues 20995, 23511, 37151, confluence.atlassian.com Portfolio "Tracking progress and
  status", docs.rs pmat roadmap-schema.md and deciduous roadmap.rs, community.obsidian.md plugin
  pages (flow-tick, goal-todo, checklist-progress, task-cascade), mintlify GSD roadmap-md reference,
  github.com/jimblom/Hexfield-Deck.

## First progress run

- Development machine, fallback mode: 146 visible projects, 75 scored (60 from `ROADMAP.md`, 6
  `CHANGELOG.md`, 5 `package.json`, 4 `pyproject.toml`) and 71 unknown, most of them Desktop
  folders and backup mirrors with no ROADMAP and no version file.
- Counting every top-level history bullet as one done item lets a long history outweigh the open
  items: one project reads 98% from 116 history bullets against 6 open table rows. History files
  that log details as bullets, not one bullet per finished item, push the number up.
- Tables whose status column is not headed `Status` (for example `| 1.1.0 | Done |` under another
  header) are not read, so those projects fall back to their version.
