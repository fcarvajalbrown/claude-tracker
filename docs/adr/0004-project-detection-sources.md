# 0004 Project detection sources and default filters

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

Many Claude Code projects have no CLAUDE.md, session files get pruned, and the folder names under
`~/.claude/projects` cannot be decoded back to paths.

## Decision

Merge three sources by normalised path: the `projects` map in `~/.claude.json`, the `cwd` of any
session `.jsonl`, and a drive scan for `CLAUDE.md`, `.claude/` or `ROADMAP.md`. Hide by default,
behind a Show hidden toggle: missing paths, Temp and scratchpad folders, drive roots, the home
folder, and unreachable `wsl.localhost` paths.

## Consequences

- Projects without a CLAUDE.md are still found.
- The list is clean by default and nothing is silently dropped.
- A full drive scan takes time, so it runs in the background and its results are cached.

## Alternatives considered

- Marker files only: drops projects with no docs.
- Everything found: list fills with Temp scratchpads and one-off folders.
