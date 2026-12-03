# Chat 9

## Done

- Item 8 done check written and confirmed by Felipe; item 8 Done.
- `tools/startup_profile/` (headless phase timer), `gui_smoke.py` split into model, render, redraw
  and events with `--no-dpi-awareness` and `--scaling`, `tools/exe_launch_timing/` (exe unpack and
  window time). Findings in `docs/research/load-time.md`.
- Startup is `git_activity` (5.0 s of 7.2 s warm); DPI ruled out; no glitch seen by Felipe.
- Item 9 added: parallel `git_activity`.
- App icon (variant A, navy with three bars) drawn by `tools/icon/draw_progress_icon.py`, set on
  the exe and the window; CHANGELOG entry; exe rebuilt by hand to the Desktop.

## Flags

- Opened: post-commit build fails when `.build-venv` is first on PATH.
