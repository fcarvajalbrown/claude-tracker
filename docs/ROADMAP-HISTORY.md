# claude-tracker roadmap history

Finished items move here from `ROADMAP.md`.

## Scope

- Scope brainstorm finished; PRD, ROADMAP and ADRs 0001-0005 written.

## Release 0.1.0

- Item 1, detection: `src/claude_tracker/detection.py` merges `~/.claude.json`, session `cwd` and a
  cached, resumable drive scan, with hidden reasons; pytest suite on synthetic fixtures.
- Item 6, `package-cache` hidden reason: folder-name list, `CACHEDIR.TAG` and Go `@v` naming
  (ADR 0006).
- Item 2, progress scoring: `src/claude_tracker/progress.py` with fallback, ROADMAP-only and
  version-only modes over ROADMAP leaf items (checkboxes, `Status` table column, `Status:` lines
  only when neither exists), top-level `ROADMAP-HISTORY.md` items as done, version 0.x.y as
  minor/10 + patch/100 capped at 99%, and git activity beside the number; 51 tests.
- Item 3, GUI: `src/claude_tracker/gui.py` (CustomTkinter window with a virtualized project list,
  bar and percentage, mode dropdown, filters, Show hidden, Rescan, tksheet detail view naming the
  source file) over `src/claude_tracker/model.py`; confirmed on screen by Felipe.
- Item 4, portable build: `tools/build/build.py` builds a onefile `ClaudeTracker.exe` from a
  clean venv and copies it to the Desktop known folder; `.githooks/post-commit` runs it when a commit
  touches `CHANGELOG.md`, enabled per clone in `.git/config`; shown firing on the first `CHANGELOG.md`
  commit and skipping another; Desktop exe confirmed listing projects by Felipe.
- Item 5, public release: `README.md` (what it does, running the exe, building from source, the
  `git config core.hooksPath .githooks` line), MIT `LICENSE` detected by GitHub, a 108-character
  description and 8 topics each with a populated topic page; personal-data grep of tracked files
  clean; 95 tests green.
- Item 7, Sort by: top-bar menu with Recent activity (default), Percentage (highest first, unknown
  last) and Path (A-Z, ignoring case), ties on path; `model.Sort` and `visible_rows(..., sort)`;
  selection kept across sort and filter changes; a mode change re-sorts under Percentage; 101 tests
  green.
- Item 8, load time and glitches: startup is scoring, not rendering. `git_activity` is 5.0 s of a
  7.2 s warm source startup; window build, first paint and first render about 1 s; exe unpack
  0.6-0.9 s. DPI ruled out. List changes 30-230 ms, mostly `render()`; model 1-2 ms. Glitch not
  seen by Felipe, so no cause named; exe list-shown time derived, not measured. Findings in
  `docs/research/load-time.md`; fix is item 9.
