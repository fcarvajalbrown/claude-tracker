# claude-tracker roadmap

## Open items

| # | Item | Release | Status | Detail |
| --- | --- | --- | --- | --- |
| 1 | Detection: merge `~/.claude.json`, session `cwd`, drive scan; clean filters + hidden flag | 0.1.0 | Not Started | [ADR 0004](docs/adr/0004-project-detection-sources.md) |
| 2 | Progress scoring: fallback chain, ROADMAP-only and version-only modes, git activity | 0.1.0 | Not Started | [ADR 0003](docs/adr/0003-progress-fallback-chain.md) |
| 3 | GUI: % list, mode dropdown, filters, Show hidden, tksheet detail view | 0.1.0 | Not Started | [ADR 0001](docs/adr/0001-customtkinter-and-tksheet.md) |
| 4 | Portable build: `tools/build/build.py` + `.githooks/post-commit`, copy to Desktop | 0.1.0 | Not Started | [ADR 0002](docs/adr/0002-pyinstaller-onefile.md), [ADR 0005](docs/adr/0005-post-commit-desktop-build.md) |
| 5 | Public release: README, LICENSE, description and topics | 0.1.0 | Not Started | [PRD](docs/PRD.md) |

## Release 0.1.0

Status: Not Started. Gate: items 1-5 Done, `pytest` green, `ClaudeTracker.exe` on the Desktop
launches and lists projects.

Research behind the plan: [docs/research/discovery.md](docs/research/discovery.md).
History: [docs/ROADMAP-HISTORY.md](docs/ROADMAP-HISTORY.md).
