# 0001 CustomTkinter with tksheet for the GUI

- Status: Accepted
- Date: 2026-12-02
- Deciders: Felipe Carvajal Brown

## Context

The app needs a modern-looking dashboard of per-project percentages with a click-through detail
table, shipped as a light portable exe.

## Decision

Use upstream CustomTkinter for the window, controls and progress bars, and tksheet for the detail
table.

## Consequences

- Built on stdlib tkinter, so the exe stays light.
- CustomTkinter has no table widget; tksheet fills that gap with sorting and a treeview mode.
- No charting library is bundled; bars are drawn with CustomTkinter widgets.

## Alternatives considered

- PySide6 / PySide6-Essentials: richest widgets, exe around 30-80 MB even after excludes and UPX.
- ttkbootstrap: built-in Meter and Tableview, but its 2.0 API is mid-rename and users report bugs.
- CustomTkinter + CTkTable: native look, but no sorting.
- CustomTkinter forks (ctkmaker-core, Custom2kinter): tied to other tools or unmaintained.
- Flet: heavier, less mature portable single-exe path.
