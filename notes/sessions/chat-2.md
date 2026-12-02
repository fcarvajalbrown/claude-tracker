# Chat 2

## Done

- ROADMAP item 1, detection: `src/claude_tracker/detection.py` with `pyproject.toml` and 20 pytest tests on synthetic fixtures.
- CLI `PYTHONPATH=src python -m claude_tracker.detection [--rescan] [--list]` on the development machine: 183 visible, 131 hidden; full scan 203 s, cached rerun 0.2 s. Findings in `docs/research/discovery.md`.
- Item 1 moved to `docs/ROADMAP-HISTORY.md`; release 0.1.0 marked In Progress.

- 12 web searches on telling package caches from projects; findings in `docs/research/discovery.md`.
- ADR 0006 and ROADMAP item 6: `package-cache` hidden reason (folder names, `CACHEDIR.TAG`, Go `@v`); 30 tests. Rescan: 146 visible, 198 hidden.

## Flags

- Opened: package caches and vendor copies (Go module cache, `.vscode-oss`, `.bun`, `.cargo`, `AppData`, `vendor`, backup mirrors) appear as visible scan-only projects; ADR 0004 has no rule for them.
- Closed: package-cache noise, by ADR 0006.
- Opened: backup mirrors of CLAUDE.md files still show as visible scan-only projects; no rule matches them.
