# 0005 Repo-level post-commit hook builds to the Desktop

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

Every change recorded in CHANGELOG.md must leave a fresh portable exe on the Desktop.

## Decision

A versioned `.githooks/post-commit` runs `tools/build/build.py` when the commit touched
`CHANGELOG.md`, detected with `git diff-tree --no-commit-id --name-only -r HEAD`. The hook is
enabled per clone with `git config core.hooksPath .githooks`, repo level only, never user-level or
global. The build copies `ClaudeTracker.exe` to the Desktop resolved through the Windows known-folder
API.

## Consequences

- Fires on every commit, from any client, and builds only committed code.
- Each clone must run the one `git config` line; the README says so.

## Alternatives considered

- Claude Code PostToolUse hook: only inside Claude sessions, builds uncommitted code.
- Background file watcher: a process left running.
