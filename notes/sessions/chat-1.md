# Chat 1

## Done

- Research: two rounds of 12 web searches (detection, progress heuristics, GUI, packaging, forks).
- Found `~/.claude.json` `projects` map as the primary detection source (207 paths vs 136 session folders).
- Decisions picked: CustomTkinter + tksheet, PyInstaller onefile, fallback-chain progress with mode dropdown and filters, clean-plus-toggle detection, repo-level post-commit Desktop build, public repo.
- Wrote CLAUDE.md (portable Desktop build hard rule), PRD, ROADMAP 0.1.0, history, ADRs 0001-0005, research notes.
- Created public repo fcarvajalbrown/claude-tracker and pushed.

## Flags

- Opened: LICENSE choice for the public repo is undecided (ROADMAP item 5).
- Opened: `.githooks/post-commit` does not exist yet; the Desktop build rule is enforced from ROADMAP item 4 on.
