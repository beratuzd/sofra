"""Pictures with a name under them, side by side. The pictures arrive one by one."""
from __future__ import annotations

import io
import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from ..i18n import t
from . import kit, look
from .look import font, px

SIZE = 168


@dataclass
class Tile:
    key: str
    name: str
    note: str = ""


class Tiles(ttk.Frame):
    """`fetch(key)` runs in another thread and returns the bytes of a picture; `kept` remembers them."""

    def __init__(self, parent, app, fetch, open_, kept: dict[str, bytes]):
        super().__init__(parent)
        self.app, self.fetch, self.open_, self.kept = app, fetch, open_, kept
        self.scroller = kit.Scroller(self)
        self.scroller.pack(fill="both", expand=True)
        self.grid_ = ttk.Frame(self.scroller.body)
        self.grid_.pack(anchor="nw")
        self.boxes: list[ttk.Frame] = []
        self.columns, self.button = 0, None
        self.scroller.canvas.bind("<Configure>", lambda e: self._arrange(e.width), add="+")

    def clear(self) -> None:
        for box in self.boxes:
            box.destroy()
        self.boxes = []
        self._offer(None)

    def _offer(self, more) -> None:
        if self.button:
            self.button.destroy()
        self.button = kit.button(self.scroller.body, t("find.more"), more) if more else None
        if self.button:
            self.button.pack(anchor="w", pady=px(12))

    def add(self, tiles: list[Tile], more=None) -> None:
        """More tiles after those already there; with `more` a button asks for the next ones."""
        waiting = []
        for tile in tiles:
            box = ttk.Frame(self.grid_)
            face = tk.Label(box, image=kit.blank(self, SIZE), background=look.P.page, cursor="hand2", borderwidth=0)
            face.pack()
            name = ttk.Label(box, text=tile.name, font=font(14, "bold"), wraplength=px(SIZE), cursor="hand2")
            name.pack(anchor="w", pady=(px(4), 0))
            if tile.note:
                ttk.Label(box, text=tile.note, style="Small.TLabel", wraplength=px(SIZE)).pack(anchor="w")
            for part in (face, name):
                part.bind("<Button-1>", lambda e, key=tile.key: self.open_(key))
            self.boxes.append(box)
            waiting.append((tile.key, face))
        self._offer(more)
        self.columns = 0
        self._arrange(self.scroller.canvas.winfo_width())
        for _ in range(4):
            self._next(waiting)

    def _arrange(self, width: int) -> None:
        columns = max(1, width // px(SIZE + 18))
        if columns != self.columns:
            self.columns = columns
            for n, box in enumerate(self.boxes):
                box.grid(row=n // columns, column=n % columns, sticky="n", padx=(0, px(18)), pady=(0, px(18)))

    def _next(self, waiting: list) -> None:
        """Four of these run side by side, each taking the next picture when it is done."""
        if not waiting:
            return
        key, face = waiting.pop(0)

        def show(data: bytes) -> None:
            if data:
                try:
                    face.picture = kit.photo(face, io.BytesIO(data), SIZE)
                    face.configure(image=face.picture)
                    self.kept[key] = data
                except Exception:  # Pillow raises many kinds for damaged pictures
                    pass
            self._next(waiting)
        if key in self.kept:
            data = self.kept[key]
            self.app.work(face, lambda: data, show)
        else:
            self.app.work(face, lambda: self.fetch(key), show, lambda problem: show(b""))
