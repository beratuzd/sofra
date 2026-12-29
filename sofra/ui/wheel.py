"""What should we eat today? A wheel of recipes decides."""
from __future__ import annotations

import math
import random
import tkinter as tk
from tkinter import ttk

from .. import i18n
from ..core import pantry
from ..core.model import Recipe
from ..i18n import t
from . import art, kit, look
from .look import font, px

SLICES = 10


class WheelDialog(kit.Dialog):
    def __init__(self, app, rng: random.Random | None = None):
        super().__init__(app, t("wheel.title"))
        self.app, self.store, self.rng = app, app.store, rng or random.Random()
        self.category, self.minutes = "", 0
        self.angle, self.job, self.result = 0.0, None, None
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        options = {"": t("cat.all"), "favorites": t("cat.favorites"),
                   **{c.id: "   " * d + c.name for c, d in self.store.tree()}}
        kit.choice(row, options, "", lambda v: self.choose(category=v)).pack(side="left")
        times = {0: t("wheel.time.any"), **{m: t("wheel.time", time=i18n.duration(m)) for m in (20, 30, 45, 60)}}
        kit.choice(row, times, 0, lambda v: self.choose(minutes=v)).pack(side="left", padx=px(8))
        self.canvas = tk.Canvas(self.body, width=px(420), height=px(400), background=look.P.page, highlightthickness=0)
        self.canvas.pack(pady=(px(12), 0))
        self.answer = ttk.Label(self.body, font=font(18, "bold"), anchor="center", wraplength=px(420),
                                justify="center")
        self.answer.pack(fill="x")
        self.spin_button = self.action(t("wheel.spin"), self.spin, "Primary")
        self.open_button = self.action(t("wheel.open"), self.show)
        self.action(t("close"), self.destroy, "Quiet")
        self.choose()
        self.open()

    def pool(self) -> list[Recipe]:
        favorites = self.category == "favorites"
        rows = self.store.search(category="" if favorites else self.category, only="favorite" if favorites else "")
        return [r for r in rows if (not self.minutes or 0 < r.minutes <= self.minutes)
                and pantry.is_safe(self.store, r)]

    def choose(self, category: str | None = None, minutes: int | None = None) -> None:
        self.category = self.category if category is None else category
        self.minutes = self.minutes if minutes is None else minutes
        self.stop()
        self.result = None
        rows = self.pool()
        self.on_wheel = self.rng.sample(rows, min(SLICES, len(rows)))
        self.answer.configure(text="" if rows else t("wheel.none"))
        self.spin_button.state(["!disabled" if rows else "disabled"])
        self.open_button.state(["disabled"])
        self.draw()

    def draw(self) -> None:
        c = self.canvas
        c.delete("all")
        middle, r = px(210), px(180)
        top = middle + px(4)
        count = len(self.on_wheel)
        if not count:
            c.create_oval(middle - r, top - r, middle + r, top + r, outline=look.P.line, width=px(2))
            return
        step = 360 / count
        for n, recipe in enumerate(self.on_wheel):
            start = 90 - self.angle - (n + 1) * step
            color = art.food_colors(recipe)[0]
            box = (middle - r, top - r, middle + r, top + r)
            if count == 1:
                c.create_oval(*box, fill=color, outline=look.P.page, width=px(2))
            else:
                c.create_arc(*box, start=start, extent=step, fill=color, outline=look.P.page, width=px(2))
            turn = math.radians(start + step / 2)
            light = sum(int(color[i:i + 2], 16) * w for i, w in ((1, .3), (3, .59), (5, .11))) > 150
            name = recipe.name if len(recipe.name) <= 20 else recipe.name[:19] + "…"
            degrees = (start + step / 2) % 360
            flip = 90 < degrees < 270
            c.create_text(middle + math.cos(turn) * r * .6, top - math.sin(turn) * r * .6, text=name,
                          angle=degrees - 180 if flip else degrees, font=font(12, "bold"),
                          fill="#231A2B" if light else "#FFFFFF")
        c.create_oval(middle - px(20), top - px(20), middle + px(20), top + px(20), fill=look.P.plate,
                      outline=look.P.line, width=px(2))
        c.create_polygon(middle - px(13), px(2), middle + px(13), px(2), middle, px(34), fill=look.P.accent,
                         outline=look.P.page, width=px(2))

    def spin(self) -> None:
        self.stop()
        self.result = None
        chosen = pantry.draw(self.on_wheel, self.rng)
        step = 360 / len(self.on_wheel)
        n = self.on_wheel.index(chosen)
        # the pointer is at the top, so the middle of slice n has to come there
        goal = -(n + .5 + self.rng.uniform(-.35, .35)) * step
        self.begin = self.angle % 360
        self.way = 360 * 4 + (goal - self.begin) % 360
        self.answer.configure(text="")
        self.spin_button.state(["disabled"])
        self.open_button.state(["disabled"])
        self.turn(chosen, 0)

    def turn(self, chosen: Recipe, frame: int, frames: int = 75) -> None:
        self.angle = self.begin + self.way * (1 - (1 - frame / frames) ** 3)
        self.draw()
        if frame < frames:
            self.job = self.after(24, lambda: self.turn(chosen, frame + 1, frames))
            return
        self.job, self.result = None, chosen
        self.answer.configure(text=chosen.name)
        self.spin_button.state(["!disabled"])
        self.open_button.state(["!disabled"])

    def under_pointer(self) -> Recipe:
        step = 360 / len(self.on_wheel)
        return self.on_wheel[int((-self.angle % 360) // step)]

    def show(self) -> None:
        self.destroy()
        self.app.go("recipe", recipe=self.result.id)

    def stop(self) -> None:
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def destroy(self) -> None:
        self.stop()
        super().destroy()
