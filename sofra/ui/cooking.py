"""Cooking a recipe: large type, one step at a time or all of them, nothing moves on by itself."""
from __future__ import annotations

import subprocess
import sys
import tkinter as tk
from fractions import Fraction
from tkinter import ttk

from .. import i18n
from ..core import amounts
from ..core.speech import Speaker
from ..i18n import t
from . import kit, look
from .look import font, px
from .recipe import add_note, timer_buttons


class Awake:
    """Keeps the screen on while cooking."""

    def __init__(self):
        self.helper = None
        if sys.platform == "win32":
            self._windows(0x80000003)  # continuous, display and system required
        elif sys.platform == "darwin":
            try:
                self.helper = subprocess.Popen(["caffeinate", "-d"])
            except OSError:
                pass

    @staticmethod
    def _windows(flags: int) -> None:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(flags))

    def stop(self) -> None:
        if sys.platform == "win32":
            self._windows(0x80000000)
        elif self.helper:
            self.helper.terminate()
            self.helper = None


class CookPage(ttk.Frame):
    def __init__(self, parent, app, recipe: str, people: int = 0, units: str = "own"):
        super().__init__(parent)
        self.app, self.recipe, self.units = app, app.store.recipes[recipe], units
        self.people = people or self.recipe.servings
        self.keep = app.remember(f"cook {recipe}")
        self.step = min(self.keep.get("step", 0), len(self.recipe.steps) - 1)
        self.awake = Awake()
        self.bind("<Destroy>", lambda e: self.awake.stop() if e.widget is self else None)
        bar = ttk.Frame(self, padding=(px(24), px(16), px(24), px(8)))
        bar.pack(fill="x")
        kit.button(bar, t("back"), self.leave, "Quiet", "back").pack(side="left")
        ttk.Label(bar, text=self.recipe.name, style="Head.TLabel").pack(side="left", padx=px(12))
        self.speaker = Speaker()
        self.bind("<Destroy>", lambda e: self.speaker.stop() if e.widget is self else None, add="+")
        self.aloud = kit.icon_button(bar, "speaker", t("read.on"), self._switch_voice, size=22)
        self._paint_voice()
        self.aloud.pack(side="right", padx=(px(6), 0))
        kit.segments(bar, {"one": t("cook.one"), "all": t("cook.whole")}, self.keep.get("mode", "one"),
                     self._mode).pack(side="right")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=px(24), pady=(px(8), px(16)))
        side = kit.Scroller(body, width=px(300))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side.body, text=t("ingredients"), style="Head.TLabel").pack(anchor="w")
        ttk.Label(side.body, text=t("servings.n", n=self.people), style="Muted.TLabel").pack(anchor="w",
                                                                                            pady=(0, px(8)))
        self._ingredients(side.body)
        ttk.Frame(body, style="Line.TFrame", width=px(1)).pack(side="left", fill="y", padx=px(24))
        self.main = ttk.Frame(body)
        self.main.pack(side="left", fill="both", expand=True)
        for key, by in (("<Right>", 1), ("<Left>", -1), ("<Next>", 1), ("<Prior>", -1)):
            self.bind(key, lambda e, by=by: self.move(by))
        self.draw()

    def _ingredients(self, parent) -> None:
        crossed = self.keep.setdefault("crossed", set())
        factor = Fraction(self.people, max(1, self.recipe.servings))
        for n, line in enumerate(amounts.parse_all(self.recipe.ingredients)):
            if line.is_heading:
                ttk.Label(parent, text=line.name, style="Bold.TLabel").pack(anchor="w", pady=(px(10), px(2)))
                continue
            line = amounts.tidy(amounts.convert(amounts.scale(line, factor), self.units))
            label = tk.Label(parent, text=amounts.format_line(line, **self.app.names()), background=look.P.page,
                             anchor="w", justify="left", wraplength=px(270), cursor="hand2", takefocus=True,
                             highlightthickness=px(1), highlightbackground=look.P.page,
                             highlightcolor=look.P.accent)

            def paint(n=n, label=label) -> None:
                label.configure(font=font(16, strike=n in crossed),
                                foreground=look.P.muted if n in crossed else look.P.ink)

            def cross(_event, n=n, paint=paint) -> None:
                crossed.symmetric_difference_update({n})
                paint()
            paint()
            for event in ("<Button-1>", "<space>", "<Return>"):
                label.bind(event, cross)
            label.pack(fill="x", pady=px(2))

    def _paint_voice(self) -> None:
        color = look.P.accent if self.keep.get("aloud") else look.P.muted
        self.aloud.configure(image=kit.icon(self, "speaker", 22, color))

    def _switch_voice(self) -> None:
        self.keep["aloud"] = not self.keep.get("aloud")
        self._paint_voice()
        if self.keep["aloud"]:
            self._read()
        else:
            self.speaker.stop()

    def _read(self) -> None:
        step = amounts.convert_oven(self.recipe.steps[self.step], self.units)
        if not self.speaker.say(step, i18n.language):
            self.keep["aloud"] = False
            self._paint_voice()
            self.app.say(t("read.none"))

    def _mode(self, mode: str) -> None:
        self.keep["mode"] = mode
        self.draw()

    def move(self, by: int) -> None:
        self.go_to(self.step + by)

    def go_to(self, step: int) -> None:
        if step >= len(self.recipe.steps):
            self.finish()
        elif step >= 0:
            self.step = self.keep["step"] = step
            self.draw()
            if self.keep.get("aloud"):
                self._read()

    def leave(self) -> None:
        self.app.open("recipe", recipe=self.recipe.id)

    def finish(self) -> None:
        self.app.state_of.pop(f"cook {self.recipe.id}", None)
        self.leave()
        self.app.say(t("cook.done"), t("view.note"),
                     lambda: add_note(self.app, self.recipe, lambda: self.app.open("recipe", recipe=self.recipe.id)))

    def draw(self) -> None:
        for child in self.main.winfo_children():
            child.destroy()
        if self.keep.get("mode", "one") == "one":
            self._one()
        else:
            self._all()
        self.focus_set()

    def _one(self) -> None:
        steps = self.recipe.steps
        line = tk.Canvas(self.main, height=px(8), background=look.P.page, highlightthickness=0)
        line.pack(fill="x")

        def progress(event) -> None:
            line.delete("all")
            gap, width = px(6), event.width
            size = (width - gap * (len(steps) - 1)) / len(steps)
            for n in range(len(steps)):
                x = n * (size + gap)
                line.create_line(x + px(3), px(4), x + size - px(3), px(4), width=px(6), capstyle="round",
                                 fill=look.P.accent if n <= self.step else look.P.line)
        line.bind("<Configure>", progress)
        ttk.Label(self.main, text=t("cook.step", n=self.step + 1, all=len(steps)), style="Muted.TLabel",
                  font=font(15)).pack(anchor="w", pady=(px(18), px(6)))
        foot = ttk.Frame(self.main)
        foot.pack(side="bottom", fill="x", pady=(px(12), 0))
        ttk.Label(self.main, text=t("cook.keys"), style="Small.TLabel").pack(side="bottom", anchor="w")
        last = self.step == len(steps) - 1
        self.next = kit.button(foot, t("cook.finish" if last else "cook.next"), lambda: self.move(1), "Primary")
        self.next.pack(side="right")
        previous = kit.button(foot, t("cook.previous"), lambda: self.move(-1))
        previous.pack(side="left")
        if self.step == 0:
            previous.state(["disabled"])
        text = kit.Scroller(self.main)
        text.pack(fill="both", expand=True)
        step = amounts.convert_oven(steps[self.step], self.units)
        size = 34 if len(step) < 140 else 28 if len(step) < 280 else 22
        kit.wrap(ttk.Label(text.body, text=step, font=font(size)), px(8)).pack(fill="x")
        timer_buttons(text.body, self.app, self.recipe.name, step, "").pack(anchor="w", pady=px(18))

    def _all(self) -> None:
        text = kit.Scroller(self.main)
        text.pack(fill="both", expand=True)
        for n, step in enumerate(self.recipe.steps):
            now = n == self.step
            row = ttk.Frame(text.body, style="Tint.TFrame" if now else "TFrame", padding=px(14))
            row.pack(fill="x", pady=(0, px(4)), padx=(0, px(10)))
            step = amounts.convert_oven(step, self.units)
            label = kit.wrap(ttk.Label(row, text=f"{n + 1}.  {step}", cursor="hand2", font=font(21),
                                       style="Tint.TLabel" if now else "TLabel",
                                       foreground=look.P.ink if n >= self.step else look.P.muted))
            label.pack(fill="x")
            label.bind("<Button-1>", lambda e, n=n: self.go_to(n))
            if now:
                timer_buttons(row, self.app, self.recipe.name, step, "Tint").pack(anchor="w", pady=(px(6), 0))
