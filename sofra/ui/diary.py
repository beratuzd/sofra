"""The food diary: a day with its goals, and the last seven days."""
from __future__ import annotations

import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from .. import i18n
from ..core import nutrition
from ..core.model import SLOTS, Eaten
from ..core.nutrition import KEYS
from ..core.text import fold
from ..i18n import t
from . import kit, look
from .look import font, px


def amount(key: str, value: float) -> str:
    return i18n.number(value) + ("" if key == "kcal" else " g")


class FoodPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), 0))
        self.app, self.store = app, app.store
        self.keep = app.remember("food")
        self.keep.setdefault("day", date.today())
        head = ttk.Frame(self)
        head.pack(fill="x", padx=(0, px(16)))
        kit.button(head, t("food.add"), lambda: EatenDialog(app, self.keep["day"]), "Primary", "plus").pack(side="right")
        kit.button(head, t("food.goals"), lambda: GoalsDialog(self)).pack(side="right", padx=px(8))
        ttk.Label(head, text=t("nav.food"), style="Title.TLabel").pack(side="left")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(px(10), px(6)))
        kit.icon_button(bar, "back", t("back"), lambda: self.turn(-1)).pack(side="left")
        kit.icon_button(bar, "next", t("cook.next"), lambda: self.turn(1)).pack(side="left")
        kit.button(bar, t("today"), lambda: self.go_to(date.today()), "Quiet").pack(side="left", padx=px(4))
        self.label = ttk.Label(bar, style="Head.TLabel")
        self.label.pack(side="left", padx=px(8))
        ttk.Label(self, text=t("food.note"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=px(10))
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def go_to(self, day: date) -> None:
        self.keep["day"] = day
        self.refresh()

    def turn(self, by: int) -> None:
        self.go_to(self.keep["day"] + timedelta(days=by))

    def refresh(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        day = self.keep["day"]
        self.label.configure(text=i18n.long_date(day))
        rows = nutrition.on_day(self.store, day)
        sums, goals = nutrition.total(rows), self.store.get("goals", {})
        left = ttk.Frame(self.body, width=px(400))
        left.pack(side="left", fill="y", padx=(0, px(32)))
        left.pack_propagate(False)
        top = ttk.Frame(left)
        top.pack(fill="x")
        self._ring(top, sums["kcal"], goals.get("kcal", 0)).pack(side="left", padx=(0, px(20)))
        side = ttk.Frame(top)
        side.pack(side="left", fill="x", expand=True)
        for key, color in (("protein", look.P.dinner), ("carbs", look.P.breakfast), ("fat", look.P.snack)):
            row = ttk.Frame(side)
            row.pack(fill="x", pady=(px(8), 0))
            ttk.Label(row, text=t(f"fact.{key}")).pack(side="left")
            ttk.Label(row, text=amount(key, sums[key]), style="Bold.TLabel").pack(side="right")
            goal = goals.get(key, 0)
            if goal:
                bar = tk.Canvas(side, height=px(9), background=look.P.page, highlightthickness=0)
                bar.pack(fill="x")
                bar.bind("<Configure>", lambda e, b=bar, s=sums[key] / goal, c=color: self._bar(b, e.width, s, c))
                ttk.Label(side, text=t("food.of", goal=amount(key, goal)), style="Small.TLabel").pack(anchor="w")
        ttk.Label(left, text=t("food.week"), style="Head.TLabel").pack(anchor="w", pady=(px(28), px(8)))
        chart = tk.Canvas(left, height=px(190), background=look.P.page, highlightthickness=0)
        chart.pack(fill="x")
        chart.bind("<Configure>", lambda e: self._week(chart, e.width, px(190), goals.get("kcal", 0)))
        scroller = kit.Scroller(self.body)
        scroller.pack(side="left", fill="both", expand=True)
        if not rows:
            ttk.Label(scroller.body, text=t("food.none"), style="Muted.TLabel", font=font(15)).pack(anchor="w")
        for slot in SLOTS:
            part = [r for r in rows if r.slot == slot]
            if part:
                ttk.Label(scroller.body, text=t(f"slot.{slot}"), style="Bold.TLabel",
                          foreground=getattr(look.P, slot)).pack(anchor="w", pady=(px(8), px(2)))
            for eaten in part:
                self._row(scroller.body, eaten)

    def _ring(self, parent, value: float, goal: float) -> tk.Canvas:
        size, k = px(160), 4
        canvas = tk.Canvas(parent, width=size, height=size, background=look.P.page, highlightthickness=0)
        picture = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
        pen = ImageDraw.Draw(picture)
        box, width = (px(4) * k, px(4) * k, (size - px(4)) * k, (size - px(4)) * k), px(13) * k
        pen.arc(box, 0, 360, fill=look.P.line, width=width)
        if value:
            pen.arc(box, -90, -90 + 360 * (min(1, value / goal) if goal else 1), fill=look.P.accent, width=width)
        self.ring = ImageTk.PhotoImage(picture.resize((size, size), Image.LANCZOS), master=self)
        canvas.create_image(0, 0, anchor="nw", image=self.ring)
        canvas.create_text(size / 2, size / 2 - px(6), text=i18n.number(value), font=font(28, "bold"), fill=look.P.ink)
        canvas.create_text(size / 2, size / 2 + px(20), text="kcal", font=font(13), fill=look.P.muted)
        if goal:
            canvas.create_text(size / 2, size / 2 + px(38), text=t("food.of", goal=i18n.number(goal)), font=font(12),
                               fill=look.P.muted)
        return canvas

    @staticmethod
    def _bar(canvas: tk.Canvas, width: int, share: float, color: str) -> None:
        canvas.delete("all")
        for part, fill in ((1, look.P.line), (min(1, share), color)):
            canvas.create_line(px(3), px(5), max(px(4), width * part - px(3)), px(5), width=px(6), capstyle="round",
                               fill=fill)

    def _week(self, canvas: tk.Canvas, width: int, height: int, goal: float) -> None:
        canvas.delete("all")
        rows = nutrition.week(self.store, self.keep["day"])
        most = max([goal, *(v for _, v in rows), 1])
        floor, room, step = height - px(24), height - px(24) - px(22), width / 7
        if goal:
            y = floor - room * goal / most
            canvas.create_line(0, y, width, y, fill=look.P.muted, dash=(4, 4))
        for n, (day, value) in enumerate(rows):
            x = n * step + step / 2
            on = day == self.keep["day"]
            if value:
                top = floor - max(px(3), room * value / most)
                canvas.create_rectangle(x - step * .3, top, x + step * .3, floor, outline="",
                                        fill=look.P.accent if on else look.P.tint)
                canvas.create_text(x, top - px(9), text=i18n.number(value), font=font(12), fill=look.P.muted)
            canvas.create_text(x, height - px(10), text=i18n.day_name(day, True), font=font(12.5, "bold" if on
                                                                                            else "normal"),
                               fill=look.P.accent if on else look.P.muted)
        canvas.create_line(0, floor, width, floor, fill=look.P.line)

    def _row(self, parent, eaten: Eaten) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", padx=(0, px(16)))
        kit.icon_button(row, "delete", t("delete"), lambda: self.remove(eaten), look.P.muted, 18).pack(side="right")
        kit.icon_button(row, "edit", t("edit"), lambda: EatenDialog(self.app, eaten=eaten), look.P.muted, 18).pack(
            side="right")
        ttk.Label(row, text=f"{i18n.number(eaten.kcal * eaten.portions)} kcal", style="Bold.TLabel").pack(
            side="right", padx=px(8))
        ttk.Label(row, text=eaten.name, font=font(15)).pack(side="left")
        if eaten.portions != 1:
            ttk.Label(row, text=f"× {i18n.number(eaten.portions, 2).rstrip('0').rstrip(',.')}",
                      style="Muted.TLabel").pack(side="left", padx=px(8))

    def remove(self, eaten: Eaten) -> None:
        self.store.eaten.pop(eaten.id, None)
        self.store.save()
        self.refresh()

        def undo() -> None:
            self.store.put(eaten)
            if self.app.where[0] == "food":
                self.app.page.refresh()
        self.app.say(eaten.name, t("undo"), undo)


def value_fields(parent, values: dict) -> dict[str, ttk.Entry]:
    """Four small number fields: energy, protein, carbohydrate, fat."""
    row, fields = ttk.Frame(parent), {}
    row.pack(anchor="w")
    for n, key in enumerate(KEYS):
        ttk.Label(row, text=t(f"fact.{key}") + (" (kcal)" if key == "kcal" else " (g)"), style="Small.TLabel").grid(
            row=0, column=n, sticky="w", padx=(0, px(10)))
        fields[key] = ttk.Entry(row, width=9, font=font(14))
        value = values.get(key)
        fields[key].insert(0, i18n.number(value, 1).removesuffix(",0").removesuffix(".0") if value else "")
        fields[key].grid(row=1, column=n, sticky="w", padx=(0, px(10)))
    return fields


def read_fields(fields: dict[str, ttk.Entry]) -> dict[str, float] | None:
    """None when something is not a number; empty fields count as 0."""
    values = {k: i18n.read_number(f.get()) if f.get().strip() else 0.0 for k, f in fields.items()}
    for key, field in fields.items():
        field.state(["invalid" if values[key] is None else "!invalid"])
    return None if None in values.values() else values


class EatenDialog(kit.Dialog):
    def __init__(self, app, day: date | None = None, recipe=None, eaten: Eaten | None = None):
        super().__init__(app, t("food.add"))
        self.app, self.store, self.eaten = app, app.store, eaten
        self.day = eaten.day if eaten else (day or date.today()).isoformat()
        hour = datetime.now().hour
        self.slot = eaten.slot if eaten else "breakfast" if hour < 11 else "lunch" if hour < 16 else "dinner"
        body = self.body
        ttk.Label(body, text=t("plan.what")).pack(anchor="w", pady=(0, px(4)))
        self.name = ttk.Combobox(body, width=42, font=font(14), values=[r.name for r in self.store.search()])
        self.name.set(eaten.name if eaten else recipe.name if recipe else "")
        self.name.pack(fill="x")
        self.name.bind("<<ComboboxSelected>>", lambda e: self.fill())
        self.name.bind("<FocusOut>", lambda e: self.fill())
        ttk.Label(body, text=t("plan.meal")).pack(anchor="w", pady=(px(12), px(4)))
        kit.segments(body, {s: t(f"slot.{s}") for s in SLOTS}, self.slot, lambda s: setattr(self, "slot", s)).pack(
            anchor="w")
        ttk.Label(body, text=t("food.portions")).pack(anchor="w", pady=(px(12), px(4)))
        self.portions = ttk.Entry(body, width=9, font=font(14))
        self.portions.insert(0, i18n.number(eaten.portions, 2).rstrip("0").rstrip(",.") if eaten else "1")
        self.portions.pack(anchor="w")
        ttk.Label(body, text=t("food.per")).pack(anchor="w", pady=(px(12), px(4)))
        self.fields = value_fields(body, eaten.dump() if eaten else {})
        self.problem = ttk.Label(body, text=t("fact.bad"), style="Danger.TLabel")
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        if recipe:
            self.fill()
        self.open(self.name)

    def fill(self) -> None:
        """Copy the values of a recipe, unless something was typed already."""
        recipe = next((r for r in self.store.recipes.values() if fold(r.name) == fold(self.name.get())), None)
        facts = nutrition.of_recipe(recipe) if recipe else None
        if facts and not any(f.get().strip() for f in self.fields.values()):
            for field, value in zip(self.fields.values(), facts.values):
                field.insert(0, str(round(value)))

    def go(self) -> None:
        name, portions = self.name.get().strip(), i18n.read_number(self.portions.get())
        self.fill()
        values = read_fields(self.fields)
        self.portions.state(["!invalid" if portions else "invalid"])
        self.name.state(["!invalid" if name else "invalid"])
        if values is None:
            self.problem.pack(anchor="w", pady=(px(8), 0))
        if not name or not portions or values is None:
            return
        row = self.eaten or Eaten(self.day, self.slot, name, 0)
        row.name, row.slot, row.portions = name, self.slot, portions
        for key, value in values.items():
            setattr(row, key, value)
        self.store.put(row)
        self.destroy()
        if self.app.where[0] == "food":
            self.app.page.refresh()
        else:
            self.app.say(t("food.added", name=name), t("nav.food"), lambda: self.app.go("food"))


class GoalsDialog(kit.Dialog):
    def __init__(self, page: FoodPage):
        super().__init__(page.app, t("food.goals"))
        self.page = page
        ttk.Label(self.body, text=t("food.goals.hint"), style="Muted.TLabel", wraplength=px(420)).pack(
            anchor="w", pady=(0, px(12)))
        self.fields = value_fields(self.body, page.store.get("goals", {}))
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        self.open(self.fields["kcal"])

    def go(self) -> None:
        values = read_fields(self.fields)
        if values is not None:
            self.page.store.set("goals", {k: v for k, v in values.items() if v})
            self.destroy()
            self.page.refresh()
