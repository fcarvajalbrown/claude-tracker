# Load time and redraw glitches (ROADMAP item 8)

Investigation into whether the about 8 s startup and the glitches when the list changes come from
the rendering side (DPI scaling, GPU driver, CustomTkinter canvas redraws) or from scoring.

## Headless startup phases

Measured with `python tools/startup_profile/startup_profile.py` on the development machine:
344 detected projects, 94 with a `.git` folder, drive scan cache complete. No window is opened.

| Phase | Cold run (first after boot of the session) | Warm run |
| --- | --- | --- |
| import customtkinter | 0.312 s | 0.180 s |
| import tksheet | 0.053 s | 0.036 s |
| import claude_tracker | 0.018 s | 0.016 s |
| `detect()` | 13.414 s | 0.142 s |
| score all (`build_row`) | 7.539 s | 5.486 s |
| `visible_rows` | 0.000 s | 0.000 s |
| Total | 21.335 s | 5.860 s |

Warm `detect()` split: `from_sessions` 0.112 s, `merge` 0.031 s, `from_claude_json` 0.006 s,
`scan_drives` (cache read) 0.001 s.

Warm scoring split over all 344 projects:

| Part | Time |
| --- | --- |
| `git_activity` (two `git` subprocesses per repo) | 5.004 s |
| `score_roadmap` | 0.071 s |
| `score_version` | 0.057 s |
| `CLAUDE.md` check | 0.017 s |

### Findings

- Warm, the non-window part of startup is about 5.9 s, and 5.0 s of it (85%) is `git_activity`:
  94 repos times two `git` calls (`log -1` and `rev-list --count --since`), about 27 ms per
  process spawn on Windows. Roadmap and version parsing together take 0.13 s.
- Imports cost 0.2-0.4 s; CustomTkinter and tksheet are not the bottleneck.
- The one cold run spent 13.4 s in `detect()`; warm it is 0.14 s. The cold cost was not split by
  part on that run (the split was added afterwards), so which source dominated cold is open.
- The "Scoring i/n" status is posted once per project into the queue and drained every 100 ms;
  this costs nothing measurable headless, but the window side is not yet measured.
