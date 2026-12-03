# Changelog

All notable changes to claude-tracker are recorded here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

First release in progress: a Windows desktop app that finds every folder Claude Code has been used
in and shows how far along each project is, shipped as one portable exe.

### Added

- Project detection from `~/.claude.json`, session working directories and a cached, resumable
  drive scan, with a reason for every hidden folder.
- Progress scoring from ROADMAP items, roadmap history and the project version, with recent git
  activity beside the number.
- Desktop window with a project list, progress bars, mode selector, filters, Show hidden, Rescan
  and a detail view naming the source file.
- Portable single-file `ClaudeTracker.exe` built by `tools/build/build.py` and copied to the
  Desktop by a repo-level post-commit hook whenever `CHANGELOG.md` changes.
- Sort by menu in the top bar: recent git activity (default), percentage (highest first, unknown
  last) or path (A-Z, ignoring case).
- App icon for the exe and the window title bar: three progress bars on a navy plate, drawn by
  `tools/icon/draw_progress_icon.py`.
