from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

import customtkinter as ctk
from tksheet import Sheet

from claude_tracker.detection import detect
from claude_tracker.model import (
    ALL_DRIVES,
    MODE_LABELS,
    SORT_LABELS,
    Filters,
    Row,
    Sort,
    build_row,
    detail_rows,
    drives,
    mode_from_label,
    percent_text,
    sort_from_label,
    switch_mode,
    visible_rows,
)
from claude_tracker.progress import Mode, format_activity

TITLE = "Claude Tracker"
POLL_MS = 100
SEARCH_DELAY_MS = 200
MUTED = ("gray40", "gray65")
SELECTED = ("gray80", "gray25")
UNSELECTED = "transparent"
DETAIL_HEADERS = ["Field", "Value"]
ROW_HEIGHT = 56
ROW_PAD = 2
ROW_PITCH = ROW_HEIGHT + 2 * ROW_PAD
WHEEL_NOTCH = 120
WHEEL_ROWS = 2
ICON = Path(__file__).resolve().parent / "assets" / "ClaudeTracker.ico"
ICON_DELAY_MS = 250


@dataclass
class Slot:
    frame: ctk.CTkFrame
    title: ctk.CTkLabel
    path: ctk.CTkLabel
    bar: ctk.CTkProgressBar
    percent: ctk.CTkLabel
    activity: ctk.CTkLabel
    state: tuple | None = None


def row_name(row: Row) -> str:
    return PureWindowsPath(row.path).name or row.path


def row_activity(row: Row) -> str:
    activity = format_activity(row.progress.activity)
    if row.project.hidden:
        activity = f"hidden: {row.project.hidden_reason}, {activity}"
    return f"{row.progress.source}, {activity}"


class TrackerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(TITLE)
        self.geometry("1280x760")
        self.minsize(900, 500)
        self.rows: list[Row] = []
        self.shown_rows: list[Row] = []
        self.shown: list[str] = []
        self.slots: list[Slot] = []
        self.capacity = 0
        self.top = 0
        self.selected: str | None = None
        self.mode = Mode.FALLBACK
        self.sort = Sort.ACTIVITY
        self.results: queue.Queue = queue.Queue()
        self.search_job: str | None = None
        self._build_top_bar()
        self._build_body()
        self.bind_all("<MouseWheel>", self.on_wheel)
        if ICON.is_file():
            self.after(ICON_DELAY_MS, lambda: self.iconbitmap(str(ICON)))
        self.load(rescan=False)

    def _build_top_bar(self) -> None:
        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=10, pady=(10, 5))
        ctk.CTkLabel(bar, text="Mode").pack(side="left", padx=(10, 4))
        self.mode_menu = ctk.CTkOptionMenu(
            bar, values=list(MODE_LABELS.values()), command=self.on_mode, width=130
        )
        self.mode_menu.pack(side="left", padx=4, pady=8)
        ctk.CTkLabel(bar, text="Sort by").pack(side="left", padx=(14, 4))
        self.sort_menu = ctk.CTkOptionMenu(
            bar, values=list(SORT_LABELS.values()), command=self.on_sort, width=140
        )
        self.sort_menu.set(SORT_LABELS[self.sort])
        self.sort_menu.pack(side="left", padx=4)
        ctk.CTkLabel(bar, text="Drive").pack(side="left", padx=(14, 4))
        self.drive_menu = ctk.CTkOptionMenu(
            bar, values=[ALL_DRIVES], command=lambda _: self.refresh_list(), width=120
        )
        self.drive_menu.pack(side="left", padx=4)
        self.roadmap_check = ctk.CTkCheckBox(bar, text="Has ROADMAP", command=self.refresh_list)
        self.roadmap_check.pack(side="left", padx=(14, 4))
        self.claude_check = ctk.CTkCheckBox(bar, text="Has CLAUDE.md", command=self.refresh_list)
        self.claude_check.pack(side="left", padx=4)
        self.search = ctk.CTkEntry(bar, placeholder_text="Search path", width=200)
        self.search.pack(side="left", padx=(14, 4))
        self.search.bind("<KeyRelease>", self.on_search)
        self.hidden_switch = ctk.CTkSwitch(bar, text="Show hidden", command=self.refresh_list)
        self.hidden_switch.pack(side="left", padx=(14, 4))
        self.rescan_button = ctk.CTkButton(
            bar, text="Rescan", width=90, command=lambda: self.load(rescan=True)
        )
        self.rescan_button.pack(side="right", padx=10)
        self.status = ctk.CTkLabel(bar, text="", text_color=MUTED)
        self.status.pack(side="right", padx=10)

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(5, 10))
        body.grid_columnconfigure(0, weight=3, uniform="body")
        body.grid_columnconfigure(1, weight=2, uniform="body")
        body.grid_rowconfigure(0, weight=1)
        self.list_area = ctk.CTkFrame(body)
        self.list_area.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.list_area.grid_columnconfigure(0, weight=1)
        self.list_area.grid_rowconfigure(0, weight=1)
        self.slot_area = ctk.CTkFrame(self.list_area, fg_color="transparent")
        self.slot_area.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)
        self.slot_area.grid_columnconfigure(0, weight=1)
        self.slot_area.bind("<Configure>", self.on_resize)
        self.scrollbar = ctk.CTkScrollbar(self.list_area, command=self.on_scrollbar)
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=4, pady=6)
        detail = ctk.CTkFrame(body)
        detail.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        detail.grid_rowconfigure(1, weight=1)
        detail.grid_columnconfigure(0, weight=1)
        self.detail_title = ctk.CTkLabel(
            detail, text="Select a project", font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.detail_title.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        theme = "dark blue" if ctk.get_appearance_mode() == "Dark" else "light blue"
        self.sheet = Sheet(
            detail,
            headers=DETAIL_HEADERS,
            data=[],
            show_row_index=False,
            show_top_left=False,
            theme=theme,
        )
        self.sheet.enable_bindings("single_select", "column_width_resize", "copy", "arrowkeys")
        self.sheet.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

    def load(self, rescan: bool) -> None:
        self.rescan_button.configure(state="disabled")
        self.status.configure(text="Rescanning drives..." if rescan else "Loading projects...")
        mode = self.mode
        threading.Thread(target=self._work, args=(rescan, mode), daemon=True).start()
        self.after(POLL_MS, self._poll)

    def _work(self, rescan: bool, mode: Mode) -> None:
        try:
            projects, _ = detect(rescan=rescan)
            rows = []
            for index, project in enumerate(projects, start=1):
                rows.append(build_row(project, mode))
                self.results.put(("progress", (index, len(projects))))
            self.results.put(("done", rows))
        except Exception as error:
            self.results.put(("error", error))

    def _poll(self) -> None:
        finished = False
        while not self.results.empty():
            kind, payload = self.results.get()
            if kind == "progress":
                index, total = payload
                self.status.configure(text=f"Scoring {index}/{total}")
            elif kind == "done":
                self._loaded(payload)
                finished = True
            else:
                self.status.configure(text=f"Load failed: {payload}")
                self.rescan_button.configure(state="normal")
                finished = True
        if not finished:
            self.after(POLL_MS, self._poll)

    def _loaded(self, rows: list[Row]) -> None:
        if any(row.progress.mode is not self.mode for row in rows):
            rows = switch_mode(rows, self.mode)
        self.rows = rows
        self.shown = []
        self.rescan_button.configure(state="normal")
        self.refresh_list()
        self._show_detail(self._row(self.selected))

    def filters(self) -> Filters:
        return Filters(
            drive=self.drive_menu.get(),
            has_roadmap=bool(self.roadmap_check.get()),
            has_claude_md=bool(self.claude_check.get()),
            text=self.search.get(),
            show_hidden=bool(self.hidden_switch.get()),
        )

    def on_mode(self, label: str) -> None:
        self.mode = mode_from_label(label)
        self.rows = switch_mode(self.rows, self.mode)
        if self.sort is Sort.PERCENT:
            self.refresh_list()
        else:
            by_path = {row.path: row for row in self.rows}
            self.shown_rows = [by_path[path] for path in self.shown]
            self.render()
        self._show_detail(self._row(self.selected))

    def on_sort(self, label: str) -> None:
        self.sort = sort_from_label(label)
        self.refresh_list()

    def on_search(self, _event=None) -> None:
        if self.search_job is not None:
            self.after_cancel(self.search_job)
        self.search_job = self.after(SEARCH_DELAY_MS, self.refresh_list)

    def _refresh_drives(self) -> None:
        show_hidden = bool(self.hidden_switch.get())
        options = drives(row for row in self.rows if show_hidden or not row.project.hidden)
        self.drive_menu.configure(values=options)
        if self.drive_menu.get() not in options:
            self.drive_menu.set(ALL_DRIVES)

    def refresh_list(self) -> None:
        self.search_job = None
        self._refresh_drives()
        rows = visible_rows(self.rows, self.filters(), self.sort)
        order = [row.path for row in rows]
        if order != self.shown:
            self.top = 0
        self.shown_rows = rows
        self.shown = order
        self.render()
        total = sum(1 for row in self.rows if not row.project.hidden)
        self.status.configure(text=f"{len(rows)} shown, {total} visible projects")

    def on_resize(self, event) -> None:
        capacity = max(1, event.height // ROW_PITCH)
        while len(self.slots) < capacity:
            self.slots.append(self._create_slot(len(self.slots)))
        self.capacity = capacity
        self.render()

    def _create_slot(self, index: int) -> Slot:
        frame = ctk.CTkFrame(self.slot_area, fg_color=UNSELECTED, corner_radius=6, height=ROW_HEIGHT)
        frame.grid_propagate(False)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure((0, 1), weight=1)
        title = ctk.CTkLabel(frame, text="", font=ctk.CTkFont(weight="bold"), anchor="w", height=22)
        title.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 0))
        path = ctk.CTkLabel(frame, text="", text_color=MUTED, anchor="w", height=22)
        path.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))
        bar = ctk.CTkProgressBar(frame, width=180)
        bar.grid(row=0, column=1, padx=8, pady=(4, 0))
        percent = ctk.CTkLabel(frame, text="", width=48, anchor="e", height=22)
        percent.grid(row=0, column=2, padx=(0, 8), pady=(4, 0))
        activity = ctk.CTkLabel(frame, text="", text_color=MUTED, anchor="e", height=22)
        activity.grid(row=1, column=1, columnspan=2, sticky="e", padx=8, pady=(0, 4))
        for widget in (frame, title, path, bar, percent, activity):
            widget.bind("<Button-1>", lambda _event, slot=index: self.on_slot_click(slot))
        frame.grid(row=index, column=0, sticky="ew", pady=ROW_PAD)
        return Slot(frame=frame, title=title, path=path, bar=bar, percent=percent, activity=activity)

    def _fill(self, slot: Slot, row: Row) -> None:
        state = (
            row.path,
            row_name(row),
            row.progress.ratio,
            percent_text(row.progress),
            row_activity(row),
            row.path == self.selected,
        )
        if state == slot.state:
            return
        previous = slot.state
        _, name, ratio, percent, activity, selected = state
        if previous is None or previous[1] != name:
            slot.title.configure(text=name)
        if previous is None or previous[0] != row.path:
            slot.path.configure(text=row.path)
        if previous is None or previous[2] != ratio:
            slot.bar.set(0 if ratio is None else ratio)
        if previous is None or previous[3] != percent:
            slot.percent.configure(text=percent)
        if previous is None or previous[4] != activity:
            slot.activity.configure(text=activity)
        if previous is None or previous[5] != selected:
            slot.frame.configure(fg_color=SELECTED if selected else UNSELECTED)
        slot.state = state

    def render(self) -> None:
        count = len(self.shown_rows)
        self.top = max(0, min(self.top, count - self.capacity))
        for index, slot in enumerate(self.slots):
            position = self.top + index
            if index < self.capacity and position < count:
                self._fill(slot, self.shown_rows[position])
                slot.frame.grid()
            else:
                slot.frame.grid_remove()
        if count == 0 or self.capacity == 0:
            self.scrollbar.set(0.0, 1.0)
        else:
            self.scrollbar.set(self.top / count, min(1.0, (self.top + self.capacity) / count))

    def scroll_to(self, top: int) -> None:
        if top != self.top:
            self.top = top
            self.render()

    def on_scrollbar(self, action: str, amount: str, unit: str | None = None) -> None:
        if action == "moveto":
            self.scroll_to(round(float(amount) * len(self.shown_rows)))
        elif action == "scroll":
            step = self.capacity if unit == "pages" else 1
            self.scroll_to(self.top + int(amount) * step)

    def on_wheel(self, event) -> None:
        widget = self.winfo_containing(event.x_root, event.y_root)
        if widget is None or not str(widget).startswith(str(self.list_area)):
            return
        direction = -1 if event.delta > 0 else 1
        notches = max(1, abs(event.delta) // WHEEL_NOTCH)
        self.scroll_to(self.top + direction * notches * WHEEL_ROWS)

    def on_slot_click(self, index: int) -> None:
        position = self.top + index
        if position < len(self.shown_rows):
            self.select(self.shown_rows[position].path)

    def _row(self, path: str | None) -> Row | None:
        return next((row for row in self.rows if row.path == path), None)

    def select(self, path: str) -> None:
        self.selected = path
        self.render()
        self._show_detail(self._row(path))

    def _show_detail(self, row: Row | None) -> None:
        if row is None:
            self.detail_title.configure(text="Select a project")
            self.sheet.set_sheet_data([])
            return
        self.detail_title.configure(text=row_name(row))
        self.sheet.set_sheet_data(detail_rows(row))
        self.sheet.headers(DETAIL_HEADERS)
        self.sheet.set_all_column_widths()


def main() -> int:
    ctk.set_appearance_mode("system")
    app = TrackerApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
