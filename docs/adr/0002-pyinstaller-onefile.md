# 0002 PyInstaller onefile for the portable build

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

The app must ship as one portable exe that runs without installing Python.

## Decision

Build with PyInstaller `--onefile --windowed`, collecting CustomTkinter data, from a clean virtual
environment holding only the runtime dependencies.

## Consequences

- Builds take seconds to a minute, so rebuilding on every CHANGELOG commit is practical.
- Onefile unpacks to a temp folder at start, which adds a short launch delay.
- Antivirus false positives are possible, as with any packed Python exe.

## Alternatives considered

- Nuitka: often smaller and faster, but builds take minutes, need MSVC, and draw more antivirus
  flags in some reports.
