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

## Window phases (gui_smoke)

Measured with `python tools/gui_smoke/gui_smoke.py` (DPI awareness on, the app default) and then
`--no-dpi-awareness`, run back to back. CustomTkinter reported a scaling factor of 1.00 in both, so
this display runs at 100% and DPI scaling changes nothing on this machine.

| Phase | DPI aware (run 1) | DPI unaware (run 2) |
| --- | --- | --- |
| Window build (`TrackerApp()`) | 0.513 s | 0.149 s |
| First paint, empty window | 0.248 s | 0.261 s |
| Load until list shown | 22.246 s | 6.216 s |
| of which model calls on the main thread | 0.001 s | 0.001 s |
| of which `render()` on the main thread | 0.320 s | 0.323 s |
| Total to list shown | 23.007 s | 6.625 s |

Rerun in reverse order:

| Phase | DPI unaware (run 3) | DPI aware (run 4) |
| --- | --- | --- |
| Window build (`TrackerApp()`) | 0.191 s | 0.222 s |
| First paint, empty window | 0.252 s | 0.344 s |
| Load until list shown | 7.356 s | 6.671 s |
| of which `render()` on the main thread | 0.263 s | 0.401 s |
| Total to list shown | 7.799 s | 7.237 s |

- DPI awareness is ruled out as a startup cause. Run first, the DPI-aware mode took 22 s, and run
  second it took 6.7 s. The 22 s was a cold first run: the headless cold run showed the same
  pattern (21 s against 5.9 s warm).
- Warm startup from source is 7.2-7.8 s, which is the reported "about 8 s". It adds up as window
  build plus first paint (0.4-0.6 s), the worker's `detect()` and scoring (5.9 s headless, 5.0 s
  of it `git_activity`), first `render()` (0.3-0.4 s) and up to 100 ms of poll latency. For run 4
  that sums to 7.0 s against a measured 7.2 s, within 10%.
- Scoring, through its per-repo `git` subprocesses, is the startup bottleneck, not rendering.

### List changes

Each step split into model calls (`visible_rows`, `switch_mode`, `drives`), `render()`, the rest of
the handler, Tk idle redraw (`update_idletasks`) and remaining events (`update`). DPI on and off
gave the same numbers within a few ms; DPI-aware values shown.

| Step | Total | Model | `render()` | Idle redraw | Events |
| --- | --- | --- | --- | --- | --- |
| mode Version only | 0.116 s | 0.002 s | 0.084 s | 0.001 s | 0.028 s |
| has CLAUDE.md on | 0.111 s | 0.001 s | 0.082 s | 0.000 s | 0.024 s |
| drive D: | 0.135 s | 0.001 s | 0.105 s | 0.000 s | 0.028 s |
| drive reset | 0.227 s | 0.001 s | 0.168 s | 0.000 s | 0.057 s |
| search 'projects' | 0.128 s | 0.001 s | 0.099 s | 0.000 s | 0.027 s |
| scroll to middle | 0.136 s | 0.000 s | 0.106 s | 0.000 s | 0.030 s |
| select a project | 0.021 s | 0.000 s | 0.006 s | 0.007 s | 0.000 s |

- Model work is 1-2 ms on every change: scoring and filtering are ruled out as the cause of slow
  or glitchy list changes.
- `render()` takes 30-170 ms whenever the visible rows change, which is 75-80% of each step. It
  reconfigures up to five CustomTkinter widgets per slot, and each `configure` redraws that
  widget's canvas. A change that alters nothing on screen (mode ROADMAP only, show hidden off)
  costs 2-3 ms, because `_fill` skips unchanged slots.
- That render cost is on the rendering side (CustomTkinter canvas redraws), not DPI: the DPI-on
  and DPI-off timings match.

## Glitch

Not reproduced: Felipe sees no glitch in the current build. The only measured redraw cost is
`render()` at 30-170 ms per list change, which is CustomTkinter canvas redraws (see List changes).

## Portable exe launch

Measured with `python tools/exe_launch_timing/exe_launch_timing.py` (3 launches of the Desktop
`ClaudeTracker.exe`, each closed after 8 s). The bootloader time is the gap between the onefile
bootloader process starting and its Python child starting, which is the unpack to a temp folder.

| Run | Bootloader to Python child (unpack) | Launch to window visible |
| --- | --- | --- |
| 1 | 0.872 s | 1.335 s |
| 2 | 0.800 s | 1.341 s |
| 3 | 0.622 s | 0.989 s |

- The onefile unpack adds 0.6-0.9 s before any app code runs; the window is up 1.0-1.3 s after
  launch, against 0.4-0.6 s from source.
- The list-shown time for the exe is derived, not measured (the tool cannot read the status label
  from outside): window visible plus the 6.7-7.4 s warm load from source gives about 8-8.5 s.

## Conclusion

- Startup is scoring, not rendering: `git_activity` (two `git` subprocesses for each of 94 repos)
  is 5.0 s of a 7.2 s warm source startup. Rendering (window build, first paint, first render)
  is about 1 s, and the exe unpack adds 0.6-0.9 s.
- DPI awareness is ruled out (scaling factor 1.00, timings equal on and off).
- List changes cost 30-230 ms, 75-80% of it in `render()` reconfiguring CustomTkinter widgets;
  model work is 1-2 ms. No glitch was seen, so no glitch cause was found.
