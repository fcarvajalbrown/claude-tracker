# 0006 Package-cache hidden reason

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

The first detection run found scan-only paths that are third-party copies, not projects: the Go
module cache, editor extension folders, `.bun`, `.cargo`, `AppData` and `vendor` folders. They
carry a `CLAUDE.md` or `ROADMAP.md` from upstream and showed as visible. ADR 0004 has no rule for
them. Research: [discovery.md](../research/discovery.md), "Telling package caches from projects".

## Decision

Extend the hidden reasons of ADR 0004 with `package-cache`. A path gets it when any of:

1. a path component is one of `AppData`, `vendor`, `site-packages`, `.bun`, `.cargo`, `.rustup`,
   `.npm`, `.pnpm-store`, `.vscode`, `.vscode-oss`, `.cursor` (case-insensitive);
2. the path or an ancestor holds a `CACHEDIR.TAG` regular file whose first 43 bytes are the
   Cache Directory Tagging Specification signature;
3. a path component contains `@v` followed by a digit (Go module cache folder naming).

The scan still descends into these folders; they stay reachable through Show hidden.

## Consequences

- The default list drops third-party copies without dropping anything silently.
- A real project kept inside one of these folders is hidden and needs Show hidden.
- Copies of marker files that match none of the rules, such as backup mirrors, stay visible.

## Alternatives considered

- Folder-name list only: what most tools do, but misses caches tagged under other names.
- `CACHEDIR.TAG` only: no source confirmed npm, Go or `.bun` writing it, so most noise stays.
- Skipping these folders in the scan: faster, but breaks ADR 0004's nothing-silently-dropped rule.
