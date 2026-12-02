from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from pathlib import PureWindowsPath

import customtkinter as ctk
from tksheet import Sheet

from claude_tracker.detection import detect
from claude_tracker.model import (
    ALL_DRIVES,
    MODE_LABELS,
    Filters,
    Row,
    build_row,
    detail_rows,
    drives,
    mode_from_label,
    percent_text,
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


@dataclass
class RowWidgets:
    frame: ctk.CTkFrame
    bar: ctk.CTkProgressBar
    percent: ctk.CTkLabel
    activity: ctk.CTkLabel


class TrackerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(TITLE)
        self.geometry("1280x760")
        self.minsize(900, 500)
        self.rows: list[Row] = []
        self.widgets: dict[str, RowWidgets] = {}
        self.shown: list[str] = []
        self.selected: str | None = None
        self.mode = Mode.FALLBACK
        self.results: queue.Queue = queue.Queue()
        self.search_job: str | None = None
        self._build_top_bar()
        self._build_body()
        self.load(rescan=False)

    def _build_top_bar(self) -> None:
        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=10, pady=(10, 5))
        ctk.CTkLabel(bar, text="Mode").pack(side="left", padx=(10, 4))
        self.mode_menu = ctk.CTkOptionMenu(
            bar, values=list(MODE_LABELS.values()), command=self.on_mode, width=130
        )
        self.mode_menu.pack(side="left", padx=4, pady=8)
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
        self.list_frame = ctk.CTkScrollableFrame(body)
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.list_frame.grid_columnconfigure(0, weight=1)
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
        for widgets in self.widgets.values():
            widgets.frame.destroy()
        self.widgets.clear()
        self.shown = []
        self.rows = rows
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
        for row in self.rows:
            if row.path in self.widgets:
                self._update_widgets(row, self.widgets[row.path])
        self._show_detail(self._row(self.selected))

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
        rows = visible_rows(self.rows, self.filters())
        order = [row.path for row in rows]
        if order != self.shown:
            for path in self.shown:
                self.widgets[path].frame.grid_forget()
            for position, row in enumerate(rows):
                widgets = self.widgets.get(row.path) or self._create_widgets(row)
                widgets.frame.grid(row=position, column=0, sticky="ew", padx=4, pady=2)
            self.shown = order
        total = sum(1 for row in self.rows if not row.project.hidden)
        self.status.configure(text=f"{len(rows)} shown, {total} visible projects")

    def _create_widgets(self, row: Row) -> RowWidgets:
        frame = ctk.CTkFrame(self.list_frame, fg_color=UNSELECTED, corner_radius=6)
        frame.grid_columnconfigure(0, weight=1)
        name = PureWindowsPath(row.path).name or row.path
        title = ctk.CTkLabel(frame, text=name, font=ctk.CTkFont(weight="bold"), anchor="w")
        title.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 0))
        path = ctk.CTkLabel(frame, text=row.path, text_color=MUTED, anchor="w")
        path.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))
        bar = ctk.CTkProgressBar(frame, width=180)
        bar.grid(row=0, column=1, padx=8, pady=(8, 0))
        percent = ctk.CTkLabel(frame, text="", width=48, anchor="e")
        percent.grid(row=0, column=2, padx=(0, 8), pady=(4, 0))
        activity = ctk.CTkLabel(frame, text="", text_color=MUTED, anchor="e")
        activity.grid(row=1, column=1, columnspan=2, sticky="e", padx=8, pady=(0, 4))
        widgets = RowWidgets(frame=frame, bar=bar, percent=percent, activity=activity)
        for widget in (frame, title, path, bar, percent, activity):
            widget.bind("<Button-1>", lambda _event, key=row.path: self.select(key))
        self._update_widgets(row, widgets)
        if row.path == self.selected:
            frame.configure(fg_color=SELECTED)
        self.widgets[row.path] = widgets
        return widgets

    def _update_widgets(self, row: Row, widgets: RowWidgets) -> None:
        ratio = row.progress.ratio
        widgets.bar.set(0 if ratio is None else ratio)
        widgets.percent.configure(text=percent_text(row.progress))
        activity = format_activity(row.progress.activity)
        if row.project.hidden:
            activity = f"hidden: {row.project.hidden_reason}, {activity}"
        widgets.activity.configure(text=f"{row.progress.source}, {activity}")

    def _row(self, path: str | None) -> Row | None:
        return next((row for row in self.rows if row.path == path), None)

    def select(self, path: str) -> None:
        previous = self.widgets.get(self.selected) if self.selected else None
        if previous is not None:
            previous.frame.configure(fg_color=UNSELECTED)
        self.selected = path
        current = self.widgets.get(path)
        if current is not None:
            current.frame.configure(fg_color=SELECTED)
        self._show_detail(self._row(path))

    def _show_detail(self, row: Row | None) -> None:
        if row is None:
            self.detail_title.configure(text="Select a project")
            self.sheet.set_sheet_data([])
            return
        self.detail_title.configure(text=PureWindowsPath(row.path).name or row.path)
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
