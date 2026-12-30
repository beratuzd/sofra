"""Sofra on a phone, inside Pydroid 3: one window, large targets, and nothing needed but Python.

A second window ends up behind the first one there, and long presses do not arrive, so every question is a screen of
its own and everything happens with a tap. Pictures are shown when Pillow is installed.
"""
from __future__ import annotations

import gc
import sys
import tkinter as tk
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

from . import i18n
from .core import allergy, amounts, assistant, barcode, budget, durations, foods, nutrition, pantry, planner, samples
from .core.actions import Actions, Mistake
from .core.assistant import AIError, Entry, Session
from .core.foods import PLACES
from .core.model import SLOTS, Item, Recipe, ShopList, Stock
from .core.store import Store
from .core.timers import Timers
from .i18n import t
from .ui.shapes import DARK, ICONS, LIGHT

TABS = ("recipes", "plan", "market", "kitchen", "chat")
PART = 60  # recipes on one page
WIDTH = 380  # the screens are designed for this many units across


class Mobile:
    def __init__(self, root: tk.Tk, folder=None, size: tuple[int, int] | None = None):
        self.root = root
        root.title("Sofra")
        self.store = Store(folder)
        i18n.use(self.store.get("language") or i18n.computer_language())
        if self.store.is_new:
            samples.fill(self.store, i18n.language)
        if not self.store.lists:
            self.store.put(ShopList(t("shop.first")))
        self.actions = Actions(self.store, lambda r: self.go("recipe", r.id), self.start_timer, self.list, self.names)
        self.session = Session(self.actions)
        self.timers = Timers()
        self.trail: list[tuple] = [("recipes",)]  # the screens behind the current one
        self.kept: dict = {"week": date.today()}
        self.results: list = []
        self.jobs: dict[str, str] = {}
        self.pictures: list = []
        self.width, self.height = size or (root.winfo_screenwidth(), root.winfo_screenheight())
        root.geometry(f"{self.width}x{self.height}+0+0")
        root.configure(background=self.colors.page)
        root.bind("<Configure>", self._resized)
        root.bind("<Escape>", lambda e: self.back())  # the back key of Android
        for event, command in (("<ButtonPress-1>", self._press), ("<B1-Motion>", self._drag),
                               ("<ButtonRelease-1>", self._release)):
            root.bind_all(event, command)
        root.bind_all("<MouseWheel>", lambda e: self._scroll(-e.delta / 120 * 60))
        root.bind_all("<Button-4>", lambda e: self._scroll(-60))
        root.bind_all("<Button-5>", lambda e: self._scroll(60))
        self.build()
        self._tick()

    # sizes and colors: everything follows the width of the screen, never the density Android reports
    @property
    def colors(self):
        return DARK if self.store.get("theme", "system") == "dark" else LIGHT

    def px(self, units: float) -> int:
        return max(1, round(units * min(self.width, self.height) / WIDTH))

    def font(self, size: float = 16, weight: str = "normal", strike: bool = False) -> tuple:
        style = (weight, "overstrike") if strike else (weight,)
        return (self.family, -self.px(size), *style)

    @property
    def family(self) -> str:
        from tkinter import font as tkfont
        if "family" not in self.kept:
            self.kept["family"] = tkfont.nametofont("TkDefaultFont").actual("family")
        return self.kept["family"]

    def names(self) -> dict:
        return {"unit_name": i18n.unit_name, "comma": i18n.comma()}

    def list(self) -> ShopList:
        return self.store.lists.get(self.store.get("list", "")) or next(iter(self.store.lists.values()))

    @property
    def allergies(self) -> tuple[list[str], list[str]]:
        return self.store.get("allergies", []), self.store.get("own_allergies", [])

    # the frame around every screen
    def build(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()
        c = self.colors
        self.root.configure(background=c.page)
        self.top = tk.Frame(self.root, background=c.page, height=self.px(56))
        self.top.pack(fill="x")
        self.top.pack_propagate(False)
        self.tabs = tk.Frame(self.root, background=c.menu)
        self.tabs.pack(side="bottom", fill="x")
        self.bar = tk.Frame(self.root, background=c.tint)
        self.canvas = tk.Canvas(self.root, background=c.page, highlightthickness=0, borderwidth=0)
        self.canvas.pack(fill="both", expand=True)
        self.body = tk.Frame(self.canvas, background=c.page, padx=self.px(16))
        self.window = self.canvas.create_window(0, 0, window=self.body, anchor="nw", width=self.width)
        self.body.bind("<Configure>", lambda e: self._measure())
        self.canvas.bind("<Configure>", lambda e: self._measure())
        self.message = None
        self.show()

    def _measure(self) -> None:
        self.canvas.itemconfigure(self.window, width=self.canvas.winfo_width())
        self.canvas.configure(scrollregion=(0, 0, self.canvas.winfo_width(),
                                            max(self.canvas.winfo_height(), self.body.winfo_reqheight())))

    def _resized(self, event) -> None:
        """Turning the phone builds everything again. The keyboard only takes height, and must not wipe what is typed."""
        if event.widget is self.root and abs(event.width - self.width) > 20 and event.width > 100:
            self.width, self.height = event.width, event.height
            self.later("build", 100, self.build)

    def later(self, name: str, delay: int, command) -> None:
        if name in self.jobs:
            self.root.after_cancel(self.jobs[name])

        def run() -> None:
            self.jobs.pop(name, None)
            command()
        self.jobs[name] = self.root.after(delay, run)

    def close(self) -> None:
        for job in self.jobs.values():
            self.root.after_cancel(job)
        self.jobs = {}
        self.root.destroy()

    # touch: a finger that moves scrolls, one that does not taps
    def _press(self, event) -> None:
        self.touch = [event.y_root, event.y_root, False]

    def _drag(self, event) -> None:
        if not getattr(self, "touch", None):
            return
        first, last, moving = self.touch
        if moving or abs(event.y_root - first) > self.px(9):
            self._scroll(last - event.y_root)
            self.touch = [first, event.y_root, True]

    def _release(self, event) -> None:
        touch, self.touch = getattr(self, "touch", None), None
        if not touch or touch[2]:
            return
        self.tap(event.widget)

    def tap(self, widget) -> bool:
        """The nearest part around `widget` that does something, does it."""
        while isinstance(widget, tk.Misc):
            command = getattr(widget, "on_tap", None)
            if command:
                command()
                return True
            widget = widget.master
        return False

    def _scroll(self, by: float) -> None:
        room = self.body.winfo_reqheight() - self.canvas.winfo_height()
        if room > 0:
            place = self.canvas.canvasy(0) + by
            self.canvas.yview_moveto(max(0, min(room, place)) / max(1, self.body.winfo_reqheight()))

    # going around
    def go(self, *screen) -> None:
        if self.trail[-1] != screen:
            self.trail.append(screen)
        self.show()

    def tab(self, name: str) -> None:
        self.trail = [(name,)]
        self.show()

    def back(self) -> None:
        if len(self.trail) > 1:
            self.trail.pop()
            self.show()

    def show(self, stay: bool = False) -> None:
        """Draw the current screen; with `stay` the place in it is kept."""
        place = self.canvas.yview()[0] if stay else 0
        for part in (self.top, self.body, self.tabs):
            for child in part.winfo_children():
                child.destroy()
        self.pictures = []
        name, *values = self.trail[-1]
        self._tabs(self.trail[0][0])
        if len(self.trail) > 1:
            self.icon_button(self.top, "back", self.back).pack(side="left")
        if name != "more":
            self.icon_button(self.top, "more", lambda: self.go("more")).pack(side="right")
        self.title = tk.Label(self.top, background=self.colors.page, foreground=self.colors.ink, anchor="w",
                              font=self.font(21, "bold"), padx=self.px(6 if len(self.trail) > 1 else 16))
        self.title.pack(side="left", fill="both", expand=True)
        getattr(self, f"_{name}")(*values)
        tk.Frame(self.body, background=self.colors.page, height=self.px(30)).pack()
        self.root.update_idletasks()
        self._measure()
        self.canvas.yview_moveto(place)

    def _tabs(self, chosen: str) -> None:
        for name in TABS:
            color = self.colors.accent if name == chosen else self.colors.muted
            box = tk.Frame(self.tabs, background=self.colors.menu, pady=self.px(7), width=self.width // len(TABS),
                           height=self.px(58))
            box.pack(side="left", fill="both", expand=True)
            box.pack_propagate(False)
            box.on_tap = lambda n=name: self.tab(n)
            self.icon(box, name, 24, color, self.colors.menu).pack()
            tk.Label(box, text=t(f"nav.{name}"), font=self.font(11.5), foreground=color, background=self.colors.menu).pack()

    def say(self, text: str) -> None:
        if self.message:
            self.message.destroy()
        self.message = tk.Label(self.root, text=text, background=self.colors.ink, foreground=self.colors.page,
                                font=self.font(15), wraplength=self.width - self.px(70), justify="left", padx=self.px(16),
                                pady=self.px(11))
        self.message.place(relx=.5, rely=1, y=-self.px(74), anchor="s")

        def gone() -> None:
            if self.message:
                self.message.destroy()
                self.message = None
        self.message.on_tap = gone
        self.later("message", 4500, gone)

    # building blocks
    def icon(self, parent, name: str, size: float, color: str = "", back: str = "") -> tk.Canvas:
        side, back = self.px(size), back or parent.cget("background")
        made = tk.Canvas(parent, width=side, height=side, background=back, highlightthickness=0, borderwidth=0)
        color, k, line = color or self.colors.ink, side / 24, max(2, round(side / 24 * 1.7))
        for kind, *numbers in ICONS.get(name, ()):
            n = [v * k for v in numbers]
            if kind == "l":
                made.create_line(*n, fill=color, width=line, capstyle="round", joinstyle="round")
            elif kind == "o":
                made.create_oval(*n, outline=color, width=line)
            elif kind == "p":
                made.create_polygon(*n, fill=color)
            else:
                x, y, r = n
                made.create_oval(x - r, y - r, x + r, y + r, fill=back if kind == "D" else color, outline=color, width=line
                                 if kind == "D" else 1)
        return made

    def icon_button(self, parent, name: str, command, color: str = "") -> tk.Frame:
        """At least as large as a fingertip."""
        box = tk.Frame(parent, background=parent.cget("background"), width=self.px(46), height=self.px(46))
        box.pack_propagate(False)
        self.icon(box, name, 24, color).place(relx=.5, rely=.5, anchor="center")
        box.on_tap = command
        return box

    def text(self, text: str, size: float = 16, weight: str = "normal", color: str = "", parent=None, gap: float = 4,
             inset: float = 32) -> tk.Label:
        parent = parent or self.body
        made = tk.Label(parent, text=text, font=self.font(size, weight), foreground=color or self.colors.ink, justify="left",
                        background=parent.cget("background"), anchor="w", wraplength=self.width - self.px(inset))
        made.pack(fill="x", pady=(0, self.px(gap)))
        return made

    def heading(self, text: str) -> tk.Label:
        tk.Frame(self.body, background=self.colors.page, height=self.px(16)).pack()
        return self.text(text, 18, "bold")

    def button(self, text: str, command, kind: str = "", parent=None, side: str = "") -> tk.Label:
        """kind: '' or main"""
        c = self.colors
        made = tk.Label(parent or self.body, text=text, font=self.font(16, "bold" if kind else "normal"), padx=self.px(16),
                        pady=self.px(12), background=c.accent if kind else c.tint, foreground=c.on_accent if kind else c.ink)
        made.on_tap = command
        if side:
            made.pack(side=side, padx=(0, self.px(8)))
        else:
            made.pack(fill="x", pady=self.px(5))
        return made

    def entry(self, value: str = "", hint: str = "", enter=None, parent=None, secret: bool = False) -> tk.Entry:
        c = self.colors
        frame = tk.Frame(parent or self.body, background=c.line, padx=self.px(1), pady=self.px(1))
        made = tk.Entry(frame, font=self.font(17), background=c.raised, foreground=c.ink, relief="flat", insertbackground=c.ink,
                        highlightthickness=0, borderwidth=self.px(10), show="•" if secret else "", width=8)
        made.pack(fill="both", expand=True)
        made.frame = frame
        if parent is None:
            if hint:
                self.text(hint, 14, color=c.muted, gap=3)
            frame.pack(fill="x", pady=(0, self.px(8)))
        made.insert(0, value)
        made.bind("<Return>", lambda e: enter() if enter else None)
        return made

    def ask(self, hint: str, command, value: str = "", label: str = "") -> tk.Entry:
        """A field with its button beside it."""
        self.text(hint, 14, color=self.colors.muted, gap=3)
        row = tk.Frame(self.body, background=self.colors.page)
        row.pack(fill="x", pady=(0, self.px(8)))

        def go() -> None:
            words = made.get().strip()
            if words:
                command(words)
        made = self.entry(value, enter=go, parent=row)
        self.button(label or t("add"), go, "main", row, "right").pack_configure(padx=(self.px(8), 0), fill="y")
        made.frame.pack(side="left", fill="both", expand=True)
        made.go = go
        return made

    def pills(self, rows: list[tuple]) -> None:
        """(text, command, strong) side by side; what does not fit goes onto the next line."""
        c, row, room = self.colors, None, 0
        for text, command, strong in rows:
            made = tk.Label(self.body, text=text, font=self.font(15), padx=self.px(13), pady=self.px(9),
                            background=c.accent if strong else c.tint, foreground=c.on_accent if strong else c.ink)
            made.on_tap = command
            size = made.winfo_reqwidth() + self.px(8)
            if row is None or size > room:
                row = tk.Frame(self.body, background=c.page)
                row.pack(fill="x", pady=self.px(3))
                room = self.width - self.px(24)
            room -= size
            made.pack(in_=row, side="left", padx=(0, self.px(8)))
            made.lift()

    def choices(self, options: dict, chosen, command) -> None:
        """Pills of which one, or several, are chosen."""
        self.pills([(text, lambda k=key: command(k),
                     key in chosen if isinstance(chosen, (list, set, tuple)) else key == chosen)
                    for key, text in options.items()])

    def row(self, text: str, command=None, note: str = "", right: str = "", color: str = "", mark: bool | None = None,
            strike: bool = False, icon: str = "", icon_command=None) -> tk.Frame:
        """A line in a list. `mark` puts a box in front of it, `icon` a button behind it."""
        c = self.colors
        made = tk.Frame(self.body, background=c.page)
        made.pack(fill="x")
        if command:
            made.on_tap = command
        inside = tk.Frame(made, background=c.page, pady=self.px(9))
        inside.pack(fill="x")
        room = self.width - self.px(36)
        if mark is not None:
            side = self.px(24)
            box = tk.Canvas(inside, width=side, height=side, background=c.page, highlightthickness=0)
            box.create_rectangle(2, 2, side - 3, side - 3, outline=c.accent if mark else c.muted, width=self.px(2),
                                 fill=c.accent if mark else c.page)
            if mark:
                box.create_line(side * .24, side * .52, side * .43, side * .7, side * .77, side * .3, fill=c.on_accent,
                                width=self.px(2.6), capstyle="round", joinstyle="round")
            box.pack(side="left", padx=(0, self.px(12)))
            room -= self.px(36)
        if icon:
            self.icon_button(inside, icon, icon_command, c.muted).pack(side="right")
            room -= self.px(46)
        if right:
            label = tk.Label(inside, text=right, font=self.font(15, "bold"), foreground=color or c.muted, background=c.page)
            label.pack(side="right", padx=(self.px(8), 0))
            room -= label.winfo_reqwidth() + self.px(8)
        side = tk.Frame(inside, background=c.page)
        side.pack(side="left", fill="x", expand=True)
        tk.Label(side, text=text, font=self.font(16, strike=strike), foreground=c.muted if strike else c.ink, justify="left",
                 background=c.page, anchor="w", wraplength=room).pack(fill="x")
        if note:
            tk.Label(side, text=note, font=self.font(13.5), foreground=c.muted, background=c.page, anchor="w", justify="left",
                     wraplength=room).pack(fill="x")
        tk.Frame(made, background=c.line, height=1).pack(fill="x")
        return made

    # recipes
    def _part(self, recipes: list[Recipe]) -> list[Recipe]:
        """The recipes of the page being looked at: a phone can't show hundreds of rows at once."""
        start = self.kept.get("from", 0)
        if start >= len(recipes):
            start = self.kept["from"] = 0
        return recipes[start:start + PART]

    def _turn(self, recipes: list[Recipe]) -> None:
        """Buttons for the recipes before and after the ones shown."""
        start = self.kept.get("from", 0)
        if len(recipes) <= PART:
            return

        def turn(to: int) -> None:
            self.kept["from"] = to
            self.show()
        row = tk.Frame(self.body, background=self.colors.page)
        row.pack(fill="x", pady=self.px(10))
        if start:
            self.icon_button(row, "back", lambda: turn(start - PART)).pack(side="left")
        if start + PART < len(recipes):
            self.icon_button(row, "next", lambda: turn(start + PART)).pack(side="right")
        tk.Label(row, text=f"{start + 1}–{min(start + PART, len(recipes))} / {len(recipes)}", font=self.font(15),
                 background=self.colors.page, foreground=self.colors.muted).pack(side="left", expand=True)

    def _recipe_rows(self, recipes: list[Recipe]) -> None:
        for r in self._part(recipes):
            bad = allergy.in_recipe(r, *self.allergies)
            self.row(r.name, lambda key=r.id: self.go("recipe", key),
                     " · ".join(filter(None, [i18n.duration(r.minutes) if r.minutes else "", t("servings.n", n=r.servings)])),
                     "!" if bad else "★ " + str(r.rating) if r.rating else "", self.colors.danger if bad else self.colors.star)
        self._turn(recipes)

    def _recipes(self) -> None:
        self.title.configure(text=t("nav.recipes"))
        found = pantry.notice(self.store) if self.store.get("notice_hidden") != date.today().isoformat() else None
        if found:
            box = tk.Frame(self.body, background=self.colors.tint, padx=self.px(12), pady=self.px(10))
            box.pack(fill="x", pady=(0, self.px(12)))
            self.text(t("notice.title"), 16, "bold", parent=box, inset=60)
            self.text(", ".join(f"{row.name}: {self.days(row)}" for row in found.due[:5]), 15, parent=box, inset=60)
            for recipe in found.recipes[:2]:
                self.text("→ " + recipe.name, 15, "bold", self.colors.accent, box, inset=60).on_tap = \
                    lambda key=recipe.id: self.go("recipe", key)

            def hide() -> None:
                self.store.set("notice_hidden", date.today().isoformat())
                self.show(True)
            self.text(t("notice.hide"), 14, color=self.colors.muted, parent=box, gap=0, inset=60).on_tap = hide
        def search(words: str) -> None:
            self.kept.update({"words": words, "from": 0})
            self.show()
        self.search = self.ask(t("recipes.search"), search, self.kept.get("words", ""), "OK")

        def surprise() -> None:
            found_ = self.actions.surprise().recipes
            if found_:
                self.go("recipe", found_[0].id)
        words = self.kept.get("words", "")
        self.pills([(t("cookable.title"), lambda: self.go("cookable"), False), (t("find.surprise"), surprise, False),
                    *([("×", lambda: search(""), False)] if words else [])])
        rows = self.store.search(words)
        if not rows:
            self.text(t("act.found.none"), color=self.colors.muted)
        self._recipe_rows(rows)

    def _cookable(self) -> None:
        self.title.configure(text=t("cookable.title"))
        rows = [m for m in pantry.cookable(self.store) if pantry.is_safe(self.store, m.recipe)][:30]
        if not rows:
            self.text(t("cookable.none"), color=self.colors.muted)
        for m in rows:
            note = t("cookable.missing", names=", ".join(m.missing[:5])) if m.missing else ""
            self.row(m.recipe.name, lambda key=m.recipe.id: self.go("recipe", key), note,
                     f"{len(m.have)}/{len(m.have) + len(m.missing)}")

    def _picture(self, recipe: Recipe) -> None:
        if not recipe.photo:
            return
        try:
            from PIL import Image, ImageOps, ImageTk
            with Image.open(self.store.photos / recipe.photo) as photo:
                side = self.width - self.px(32)
                self.pictures.append(ImageTk.PhotoImage(ImageOps.fit(photo.convert("RGB"), (side, side * 9 // 16)),
                                                        master=self.root))
        except (ImportError, OSError, ValueError):
            return
        tk.Label(self.body, image=self.pictures[-1], borderwidth=0).pack(pady=(0, self.px(10)))

    def _recipe(self, key: str) -> None:
        r = self.store.recipes.get(key)
        if not r:
            self.back()
            return
        c, state = self.colors, self.kept.setdefault(("recipe", key), {"people": r.servings, "got": set(), "done": set()})
        self.title.configure(text=r.name)
        bad = allergy.in_recipe(r, *self.allergies)
        if bad:
            box = tk.Frame(self.body, background=c.danger, padx=self.px(12), pady=self.px(10))
            box.pack(fill="x", pady=(0, self.px(10)))
            names = ", ".join(t(f"allergen.{a}") if a in allergy.ALLERGENS else a for a in bad)
            self.text(t("allergy.warning", names=names), 16, "bold", c.page, box, inset=60)
            self.text(t("allergy.labels"), 14, color=c.page, parent=box, gap=0, inset=60)
        self._picture(r)
        self.text(r.name, 25, "bold")
        if r.description:
            self.text(r.description, color=c.muted)
        facts = nutrition.of_recipe(r)
        self.text(" · ".join(filter(None, [i18n.duration(r.minutes) if r.minutes else "",
                                           t(f"difficulty.{r.difficulty}") if r.difficulty else "",
                                           f"{i18n.number(facts.values[0])} kcal" if facts else ""])), 15, color=c.muted)

        def favorite() -> None:
            r.favorite = not r.favorite
            self.store.save()
            self.show(True)
        self.pills([(t("view.plan"), lambda: self.go("day", key), True), ("♥" if r.favorite else "♡", favorite, False),
                    (t("food.ate"), lambda: self.do(lambda: self.actions.ate(r.name)), False)])

        self.heading(t("ingredients"))
        row = tk.Frame(self.body, background=c.page)
        row.pack(fill="x", pady=(0, self.px(6)))

        def serve(by: int) -> None:
            state["people"] = max(1, min(200, state["people"] + by))
            self.show(True)
        self.button("−", lambda: serve(-1), "", row, "left")
        tk.Label(row, text=t("servings.n", n=state["people"]), font=self.font(16, "bold"), background=c.page,
                 foreground=c.ink).pack(side="left", padx=self.px(8))
        self.button("+", lambda: serve(1), "", row, "left")
        factor = Fraction(state["people"], max(1, r.servings))
        home = {foods.identity(s.name) for s in self.store.pantry.values() if pantry.state(s) != "past"}
        lines = []

        def flip(group: str, n: int) -> None:
            state[group].symmetric_difference_update({n})
            self.show(True)
        for n, line in enumerate(amounts.parse_all(r.ingredients)):
            if line.is_heading:
                self.text(line.name, 16, "bold")
                continue
            line = amounts.tidy(amounts.convert(amounts.scale(line, factor), self.store.get("units", "own")))
            got = n in state["got"]
            if not got:
                lines.append(line)
            self.row(amounts.format_line(line, **self.names()), lambda n=n: flip("got", n),
                     t("pantry.has") if foods.identity(line.name) in home else "", mark=got, strike=got)

        def shop() -> None:
            count = planner.add_lines(self.list(), lines, r.name, **self.names())
            self.charge()
            self.say(t("shop.added", n=count))
        if lines:
            self.button(t("view.shop.n", n=len(lines)), shop)
        if r.steps:
            self.heading(t("directions"))
        for n, step in enumerate(r.steps):
            done = n in state["done"]
            self.row(f"{n + 1}. {amounts.convert_oven(step, self.store.get('units', 'own'))}", lambda n=n: flip("done", n),
                     strike=done)
            for _, _, seconds in durations.find(step)[:2] if not done else []:
                name = i18n.duration(round(seconds / 60)) if seconds >= 60 else durations.clock(seconds)
                self.button(f"⏱ {name}", lambda s=seconds: self.start_timer(r.name, s))
        self.heading(t("notes"))
        if r.notes:
            self.text(r.notes)

        def note(words: str) -> None:
            r.notes = f"{r.notes}\n{i18n.short_date(date.today().isoformat())}: {words}".strip()
            self.store.save()
            self.show(True)
        self.ask(t("view.note"), note)

    def do(self, action) -> None:
        try:
            self.say(action().text)
        except Mistake as problem:
            self.say(str(problem))

    def charge(self) -> None:
        budget.charge(self.store, self.list())
        self.store.save()

    # the plan
    def _day(self, key: str) -> None:
        """Choose when to eat a recipe."""
        self.title.configure(text=t("mob.day"))
        self.kept.setdefault("slot", "dinner")

        def slot(name: str) -> None:
            self.kept["slot"] = name
            self.show(True)

        def plan(day: date) -> None:
            self.trail.pop()
            self.show()
            self.do(lambda: self.actions.plan(day.isoformat(), self.kept["slot"], key))
        self.choices({s: t(f"slot.{s}") for s in SLOTS}, self.kept["slot"], slot)
        for n in range(14):
            day = date.today() + timedelta(days=n)
            self.row(i18n.long_date(day), lambda d=day: plan(d),
                     ", ".join(planner.meal_name(self.store, m) for m in planner.meals_on(self.store, day)))

    def _plan(self) -> None:
        self.title.configure(text=t("nav.plan"))
        c, days = self.colors, planner.week_of(self.kept["week"])

        def turn(by: int) -> None:
            self.kept["week"] += timedelta(days=by)
            self.show()

        def shop() -> None:
            count = planner.shop_for(self.store, self.list(), days, **self.names())
            self.charge()
            self.say(t("shop.added", n=count))
        row = tk.Frame(self.body, background=c.page)
        row.pack(fill="x")
        self.icon_button(row, "back", lambda: turn(-7)).pack(side="left")
        tk.Label(row, text=i18n.span(days[0], days[-1]), font=self.font(16, "bold"), background=c.page, foreground=c.ink).pack(
            side="left", expand=True)
        self.icon_button(row, "next", lambda: turn(7)).pack(side="right")
        for day in days:
            today = day == date.today()
            self.text(i18n.long_date(day), 15, "bold", c.accent if today else c.muted, gap=0).pack_configure(
                pady=(self.px(14), 0))
            for meal in planner.meals_on(self.store, day):
                self.row(planner.meal_name(self.store, meal), lambda k=meal.id: self.go("meal", k), t(f"slot.{meal.slot}"))
            self.text("+ " + t("mob.add.meal"), 15, color=c.accent, gap=0).on_tap = lambda d=day: self.go("title", d.isoformat())
        tk.Frame(self.body, background=c.page, height=self.px(12)).pack()
        self.button(t("plan.shop"), shop)

    def _title(self, day: str) -> None:
        """Something to eat that is no recipe, or a recipe by its name."""
        self.title.configure(text=i18n.long_date(date.fromisoformat(day)))
        self.kept.setdefault("slot", "dinner")

        def slot(name: str) -> None:
            self.kept["slot"] = name
            self.show(True)

        def add(words: str) -> None:
            recipe = self.actions.named(words)
            self.trail.pop()
            self.show()
            self.do(lambda: self.actions.plan(day, self.kept["slot"], recipe.id if recipe else "", "" if recipe else words))
        self.choices({s: t(f"slot.{s}") for s in SLOTS}, self.kept["slot"], slot)
        self.ask(t("plan.what"), add)
        rows = self.store.search()
        for recipe in self._part(rows):
            self.row(recipe.name, lambda r=recipe: add(r.name))
        self._turn(rows)

    def _meal(self, key: str) -> None:
        meal = self.store.meals.get(key)
        if not meal:
            self.back()
            return
        self.title.configure(text=planner.meal_name(self.store, meal))
        self.text(i18n.long_date(date.fromisoformat(meal.day)), color=self.colors.muted)

        def slot(name: str) -> None:
            meal.slot = name
            self.store.save()
            self.show(True)
        self.choices({s: t(f"slot.{s}") for s in SLOTS}, meal.slot, slot)
        if meal.recipe in self.store.recipes:
            self.button(t("wheel.open"), lambda: self.go("recipe", meal.recipe), "main")

        def drop() -> None:
            self.store.meals.pop(key, None)
            self.store.save()
            self.back()
        self.button(t("delete"), drop)

    # the shopping list
    def _market(self) -> None:
        shop = self.list()
        self.title.configure(text=shop.name)
        if len(self.store.lists) > 1:
            self.choices({k: s.name for k, s in self.store.lists.items()}, shop.id,
                         lambda k: (self.store.set("list", k), self.show()))

        def add(words: str) -> None:
            self.do(lambda: self.actions.add_to_list([p for p in words.replace(";", ",").split(", ") if p.strip()]))
            self.show()
            self.field.focus_set()
        self.field = self.ask(t("shop.add"), add)

        def tick(item: Item) -> None:
            item.done = not item.done
            self.store.save()
            self.show(True)
        groups: dict[str, list[Item]] = {}
        for item in shop.items:
            groups.setdefault("done" if item.done else item.aisle, []).append(item)
        done = groups.pop("done", [])
        if not shop.items:
            self.text(t("act.list.empty"), color=self.colors.muted)
        from .core.aisles import AISLES
        for aisle in sorted(groups, key=lambda a: AISLES.index(a) if a in AISLES else len(AISLES)):
            self.text(t(f"aisle.{aisle}"), 14, "bold", self.colors.accent, gap=0).pack_configure(pady=(self.px(12), 0))
            for item in groups[aisle]:
                self.row(item.name, lambda i=item: tick(i), right=item.amount, mark=False)
        if done:
            self.text(t("mob.done.items"), 14, "bold", self.colors.accent, gap=0).pack_configure(pady=(self.px(12), 0))
            for item in done:
                self.row(item.name, lambda i=item: tick(i), right=item.amount, mark=True, strike=True)

            def clear(keep: bool) -> None:
                budget.keep(self.store, done)
                if keep:
                    self.say(t("shop.put.done", n=pantry.put_away(self.store, done)))
                shop.items = [i for i in shop.items if not i.done]
                self.charge()
                self.show()
            tk.Frame(self.body, background=self.colors.page, height=self.px(10)).pack()
            self.button(t("shop.put.away"), lambda: clear(True), "main")
            self.button(t("shop.clear"), lambda: clear(False))
        if shop.items:
            self.text(t("budget.list", total=i18n.money(budget.list_total(self.store, shop))), 15, "bold").pack_configure(
                pady=(self.px(14), 0))
            used, total = sum(e.price for e in budget.spent(self.store, date.today())), self.store.get("budget", 0)
            if total:
                self.text(t("budget.spent", spent=i18n.money(used), total=i18n.money(total)), 14, color=self.colors.muted)

    # the pantry
    @staticmethod
    def days(row: Stock) -> str:
        left = pantry.days_left(row)
        if left is None:
            return ""
        return t("kitchen.past") if left < 0 else {0: t("kitchen.today"), 1: t("kitchen.tomorrow")}.get(
            left, t("kitchen.days", n=left))

    def day_color(self, row: Stock) -> str:
        c = self.colors
        return {"past": c.danger, "now": c.danger, "soon": c.breakfast, "fine": c.lunch}.get(pantry.state(row), c.muted)

    def _kitchen(self) -> None:
        self.title.configure(text=t("nav.kitchen"))

        def add(words: str) -> None:
            if barcode.is_valid(words.replace(" ", "")):
                self._code(words.replace(" ", ""))
                return
            self.do(lambda: self.actions.add_to_pantry([p for p in words.replace(";", ",").split(", ") if p.strip()]))
            self.show()
        self.field = self.ask(t("kitchen.add"), add)
        used = {r.place for r in self.store.pantry.values()}
        place = self.kept.get("place", "")
        if place not in used:
            place = ""

        def choose(name: str) -> None:
            self.kept["place"] = name
            self.show(True)
        if len(used) > 1:
            self.choices({"": t("kitchen.all"), **{p: t(f"place.{p}") for p in PLACES if p in used}}, place, choose)
        rows = [r for r in pantry.in_order(self.store) if not place or r.place == place]
        if not rows:
            self.text(t("act.pantry.empty"), color=self.colors.muted)
        for row in rows:
            note = " · ".join(filter(None, [row.amount, t("kitchen.guess") if row.guessed else ""]))
            self.row(row.name, lambda k=row.id: self.go("stock", k), note, self.days(row), self.day_color(row))
        self.text(t("kitchen.note"), 13.5, color=self.colors.muted).pack_configure(pady=(self.px(14), 0))

    def _code(self, code: str) -> None:
        """A barcode number typed into the pantry field."""
        known = self.store.get("barcodes", {}).get(code)
        if known:
            self.do(lambda: self.actions.add_to_pantry([known]))
            self.show()
            return
        self.say(t("net.wait"))
        self.work(lambda: barcode.product(code), lambda name: self.go("product", code, name),
                  lambda problem: self.go("product", code, ""))

    def _product(self, code: str, name: str) -> None:
        self.title.configure(text=code)
        if not name:
            self.text(t("code.unknown"))

        def save(words: str) -> None:
            self.store.settings["barcodes"] = {**self.store.get("barcodes", {}), code: words}
            self.trail.pop()
            self.do(lambda: self.actions.add_to_pantry([words]))
            self.show()
        self.ask(t("name"), save, name)

    def _stock(self, key: str) -> None:
        row = self.store.pantry.get(key)
        if not row:
            self.back()
            return
        self.title.configure(text=row.name)
        self.text(self.days(row), 20, "bold", self.day_color(row))
        name = self.entry(row.name, t("name"))
        amount = self.entry(row.amount, t("shop.amount"))
        expires = self.entry(i18n.short_date(row.expires), t("kitchen.expires"))
        self.fields = {"name": name, "amount": amount, "expires": expires}

        def save() -> None:
            day = i18n.read_date(expires.get())
            if day is None:
                self.say(t("kitchen.date.bad"))
                return
            if not name.get().strip():
                self.say(t("name.needed"))
                return
            row.name, row.amount = name.get().strip(), amount.get().strip()
            if not day:
                pantry.guess(row)
            elif day != row.expires:
                row.expires, row.guessed = day, False
            self.store.save()
            self.back()

        def later(days: int) -> None:
            pantry.postpone(row, days)
            self.store.save()
            self.show(True)

        def move(place: str) -> None:
            row.place = place
            if row.guessed:
                pantry.guess(row)
            self.store.save()
            self.show(True)

        def drop() -> None:
            self.store.pantry.pop(key, None)
            self.store.save()
            self.back()
        self.button(t("save"), save, "main")
        self.pills([(t("kitchen.plus3"), lambda: later(3), False), (t("kitchen.plus7"), lambda: later(7), False),
                    (t("mob.used"), drop, False)])
        self.button(t("kitchen.tobuy"), lambda: self.do(lambda: self.actions.add_to_list([row.name])))
        self.heading(t("kitchen.place"))
        self.choices({p: t(f"place.{p}") for p in PLACES}, row.place, move)

    # the assistant
    def _chat(self) -> None:
        self.title.configure(text=t("nav.chat"))
        c = self.colors
        if not self.session.log:
            self.text(t("chat.examples"))
        for entry in self.session.log[-20:]:
            mine = entry.who == "user"
            box = tk.Frame(self.body, background=c.tint if mine else c.page, padx=self.px(12) if mine else 0, pady=self.px(8))
            box.pack(anchor="e" if mine else "w", pady=self.px(4))
            tk.Label(box, text=entry.text, font=self.font(16), background=box.cget("background"), justify="left",
                     foreground=c.danger if entry.who == "problem" else c.ink, wraplength=self.width - self.px(70)).pack(anchor="w")
            for r in [r for r in entry.recipes if r.id in self.store.recipes][:6]:
                self.text("→ " + r.name, 16, "bold", c.accent, box, inset=70).on_tap = lambda key=r.id: self.go("recipe", key)
        if self.session.busy:
            self.text(t("chat.thinking"), color=c.muted)
        else:
            self.field = self.ask(t("chat.hint.ai" if assistant.is_ready(self.store) else "chat.hint"), self.send,
                                  label=t("chat.send"))
        self.root.after_idle(lambda: self.trail[-1][0] == "chat" and self.canvas.yview_moveto(1))

    def send(self, text: str) -> None:
        from .core import commands
        log = self.session.log
        log.append(Entry("user", text))
        result = commands.run(text, self.actions)
        if result:
            log.append(Entry("sofra", result.text, result.recipes))
        elif not assistant.is_ready(self.store):
            log.append(Entry("sofra", t("chat.unknown")))
        else:
            try:
                self.session.begin(text, [])
                self._ask_ai()
            except AIError as problem:
                self.session.fail(problem)
        if self.trail[-1][0] == "chat":
            self.show()

    def _ask_ai(self) -> None:
        session = self.session
        chat, facts = session.chat, session.facts()

        def got(reply) -> None:
            if session.take(reply):
                self._ask_ai()
            if self.trail[-1][0] == "chat":
                self.show()

        def failed(problem: Exception) -> None:
            session.fail(problem if isinstance(problem, AIError) else AIError("ai.answer", str(problem)[:200]))
            if self.trail[-1][0] == "chat":
                self.show()
        self.work(lambda: chat.request(facts), got, failed)

    def work(self, job, done, failed) -> None:
        """Slow things happen in another thread; what follows them happens here."""
        import threading
        box: list = []

        def run() -> None:
            try:
                box.append((done, job()))
            except Exception as problem:
                box.append((failed, problem))

        def look() -> None:
            if box:
                self.results.remove(box)
                command, value = box[0]
                command(value)
            else:
                self.later(f"work{id(box)}", 80, look)
        self.results.append(box)
        threading.Thread(target=run, daemon=True).start()
        look()

    # timers
    def start_timer(self, name: str, seconds: float) -> None:
        self.timers.start(name, seconds)
        self._paint_timers(True)

    def _paint_timers(self, fresh: bool = False) -> None:
        if fresh:
            for child in self.bar.winfo_children():
                child.destroy()
            self.clocks = {}
            if not self.timers.all:
                self.bar.pack_forget()
                return
            self.bar.pack(side="bottom", fill="x", before=self.canvas)
            for timer in self.timers.all:
                row = tk.Frame(self.bar, background=self.colors.tint, padx=self.px(16))
                row.pack(fill="x")
                clock = tk.Label(row, font=self.font(20, "bold"), background=self.colors.tint, width=7, anchor="w")
                clock.pack(side="left")
                tk.Label(row, text=timer.name[:22], font=self.font(14), background=self.colors.tint,
                         foreground=self.colors.ink).pack(side="left")
                for icon, what in (("close", self.timers.remove), ("play" if timer.ends is None else "pause", self.timers.toggle)):
                    self.icon_button(row, icon, lambda w=what, x=timer: (w(x), self._paint_timers(True))).pack(side="right")
                self.clocks[timer.id] = clock
        for timer in self.timers.all:
            if timer.id in getattr(self, "clocks", {}):
                left = self.timers.left(timer)
                self.clocks[timer.id].configure(text=durations.clock(left + .9 if left else 0),
                                                foreground=self.colors.danger if left <= 0 else self.colors.accent)

    def _tick(self) -> None:
        for timer in self.timers.ringing():
            for n in range(4):
                self.later(f"bell{n}", n * 600 + 1, self.root.bell)
            self.say(t("timer.over", name=timer.name))
        self._paint_timers()
        self.ticks = getattr(self, "ticks", 0) + 1
        if not gc.isenabled() and self.ticks % 80 == 0:
            gc.collect()
        self.later("tick", 250, self._tick)

    # everything else
    def _more(self) -> None:
        self.title.configure(text=t("mob.more"))
        c, store = self.colors, self.store

        def language(code: str) -> None:
            store.set("language", code)
            i18n.use(code)
            self.build()

        def theme(name: str) -> None:
            store.set("theme", name)
            self.build()

        def allergen(name: str) -> None:
            chosen = self.allergies[0]
            store.set("allergies", [a for a in allergy.ALLERGENS if (a in chosen) != (a == name)])
            self.show(True)

        def own(words: str) -> None:
            if words not in self.allergies[1]:
                store.set("own_allergies", [*self.allergies[1], words])
            self.show(True)
        self.text(t("nav.timer"), 18, "bold")
        self.choices({n: i18n.duration(n) for n in (1, 3, 5, 10, 15, 30, 60)}, None,
                     lambda n: self.start_timer(t("nav.timer"), n * 60))
        self.heading(t("set.language"))
        self.choices(i18n.LANGUAGES, i18n.language, language)
        self.heading(t("set.theme"))
        self.choices({k: t(f"theme.{k}") for k in ("light", "dark")}, "dark" if self.colors is DARK else "light", theme)
        self.heading(t("set.units"))
        self.choices({k: t(f"units.{k}") for k in ("own", "metric", "us")}, store.get("units", "own"),
                     lambda k: (store.set("units", k), self.show(True)))
        self.heading(t("allergy.title"))
        self.text(t("allergy.labels"), 14, color=c.muted)
        self.choices({a: t(f"allergen.{a}") for a in allergy.ALLERGENS}, self.allergies[0], allergen)
        for word in self.allergies[1]:
            self.row(word, icon="close", icon_command=lambda w=word: (
                store.set("own_allergies", [x for x in self.allergies[1] if x != w]), self.show(True)))
        self.ask(t("allergy.own"), own)
        self.heading(t("set.ai"))
        self.text(t("set.ai.hint"), 14, color=c.muted)
        self.button(t("nav.settings"), lambda: self.go("ai"))
        self.heading(t("set.data"))
        self.text(t("mob.separate"), 14, color=c.muted)
        self.button(t("mob.backup"), self.backup)
        self.button(t("mob.restore"), lambda: self.go("restore"))

    def _ai(self) -> None:
        self.title.configure(text=t("set.ai"))
        store, service = self.store, self.store.get("ai_service", "")

        def choose(name: str) -> None:
            store.set("ai_service", name)
            self.session.reset()
            self.show()
        self.choices({"": t("set.ai.off"), **{k: v[0] or t("set.ai.custom") for k, v in assistant.SERVICES.items()}}, service,
                     choose)
        if not service:
            return
        address = self.entry(store.get("ai_address", ""), t("set.ai.address")) if service == "custom" else None
        key = self.entry(store.secret(f"ai_{service}"), t("set.ai.key"), secret=True)
        self.text(t("set.ai.key.hint"), 13.5, color=self.colors.muted)
        model = self.entry(store.get("ai_models", {}).get(service, "") or (
            assistant.CLAUDE_MODELS[0] if service == "claude" else ""), t("set.ai.model"))
        self.fields = {"key": key, "model": model, "address": address}

        def save() -> None:
            store.set_secret(f"ai_{service}", key.get().strip())
            store.settings["ai_models"] = {**store.get("ai_models", {}), service: model.get().strip()}
            if address:
                store.settings["ai_address"] = address.get().strip()
            store.save()
            self.session.reset()

        def find() -> None:
            save()
            base = store.get("ai_address", "") if service == "custom" else assistant.SERVICES[service][1]
            secret = store.secret(f"ai_{service}")

            def failed(problem: Exception) -> None:
                self.say(t(problem.key) if isinstance(problem, AIError) else str(problem))
            self.say(t("net.wait"))
            self.work(lambda: assistant.models(base, secret), lambda names: self.go("models", service, tuple(names)), failed)
        if service != "claude":
            self.button(t("set.ai.models"), find)
        self.button(t("save"), lambda: (save(), self.back()), "main")

    def _models(self, service: str, names: tuple[str, ...]) -> None:
        self.title.configure(text=t("set.ai.model"))

        def choose(name: str) -> None:
            self.store.set("ai_models", {**self.store.get("ai_models", {}), service: name})
            self.session.reset()
            self.back()
        for name in names:
            self.row(name, lambda n=name: choose(n))

    @property
    def beside(self) -> Path:
        """The folder of main.py, which the phone's file manager can reach."""
        return Path(sys.argv[0] or ".").resolve().parent

    def backup(self) -> None:
        name = f"sofra-{date.today().isoformat()}.zip"
        for folder in (self.beside, self.store.folder):
            try:
                self.store.backup(folder / name)
            except OSError:
                continue
            self.say(t("mob.backup.where", name=folder / name))
            return

    def _restore(self, name: str = "") -> None:
        self.title.configure(text=t("mob.restore"))
        if name:
            self.text(t("set.restore.ask"))
            self.text(Path(name).name, weight="bold")
            self.button(t("set.restore"), lambda: self.restore(name), "main")
            self.button(t("cancel"), self.back)
            return
        self.text(t("mob.restore.hint"), color=self.colors.muted)
        for path in sorted({*self.beside.glob("*.zip"), *self.store.folder.glob("*.zip")}, reverse=True):
            self.row(path.name, lambda p=path: self.go("restore", str(p)))

    def restore(self, name: str) -> None:
        try:
            self.store.restore(name)
        except Exception:  # not a zip, no data inside, or damaged data: all mean the same to the reader
            self.say(t("set.restore.bad"))
            return
        i18n.use(self.store.get("language") or i18n.language)
        if not self.store.lists:
            self.store.put(ShopList(t("shop.first")))
        self.trail = [("recipes",)]
        self.build()
        self.say(t("set.restore.done"))


def main() -> None:
    gc.disable()  # else it may run in a helper thread, and Tk's things must be thrown away in this one; see _tick
    root = tk.Tk(className="Sofra")
    on_phone = "--phone" not in sys.argv
    app = Mobile(root, size=None if on_phone else (400, 780))
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()
