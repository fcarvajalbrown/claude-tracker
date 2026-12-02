# 0003 Progress as a fallback chain with selectable modes

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

Projects record progress differently: ROADMAP checkboxes, phase status words, a version number, or
nothing. The percentage must be explainable.

## Decision

Default mode is a fallback chain with one source per project:

1. ROADMAP items: done = 1, in progress = 0.5, todo or blocked = 0.
2. Otherwise version from CHANGELOG, pyproject, package.json or Cargo.toml, toward 1.0.0.
3. Otherwise unknown.

A dropdown at the top switches between Fallback, ROADMAP only and Version only, and filter controls
narrow the list. Git activity is shown beside the percentage, never mixed into it. The detail view
names the source used.

## Consequences

- Every number traces back to one file.
- Projects with no ROADMAP and no version show unknown.

## Alternatives considered

- Weighted blend of ROADMAP, version and git activity: arbitrary weights, hard to trust.
- ROADMAP only: too many projects left without a number.
