"""The meal plan: a week by meal, or a month, with drag and drop; menus that can be used again."""
from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from tkinter import filedialog
from tkinter import font as tkfont
from tkinter import ttk

from .. import i18n
from ..core import planner
from ..core.model import SLOTS, Meal, Menu
from ..core.text import fold
from ..i18n import t
from . import kit, look
from .look import font, px


class PlanPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(24), px(16)))
        self.app, self.store = app, app.store
        self.keep = app.remember("plan")
        self.keep.setdefault("day", date.today())
        self.keep.setdefault("view", "week")
        head = ttk.Frame(self)
        head.pack(fill="x")
        ttk.Label(head, text=t("nav.plan"), style="Title.TLabel").pack(side="left")
        kit.button(head, t("plan.add"), lambda: MealDialog(app, self.keep["day"]), "Primary", "plus").pack(side="right")
        kit.button(head, t("plan.shop"), self.shop, "", "market").pack(side="right", padx=px(8))
        kit.button(head, t("plan.menus"), lambda: MenusDialog(app)).pack(side="right")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(px(12), px(10)))
        kit.icon_button(bar, "back", t("back"), lambda: self.turn(-1)).pack(side="left")
        kit.icon_button(bar, "next", t("cook.next"), lambda: self.turn(1)).pack(side="left")
        kit.button(bar, t("today"), lambda: self.go_to(date.today()), "Quiet").pack(side="left", padx=px(4))
        self.label = ttk.Label(bar, style="Head.TLabel")
        kit.button(bar, t("plan.export"), self.export, "Quiet").pack(side="right")
        kit.segments(bar, {"week": t("plan.week"), "month": t("plan.month")}, self.keep["view"],
                     self._view).pack(side="right", padx=px(8))
        self.label.pack(side="left", padx=px(8))  # last, so that it gives way first
        ttk.Label(self, text=t("plan.hint"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=(px(8), 0))
        self.board = Board(self, app, self.refresh)
        self.board.pack(fill="both", expand=True)
        self.refresh()

    @property
    def week(self) -> list[date]:
        return planner.week_of(self.keep["day"])

    @property
    def days(self) -> list[date]:
        """The days on show, without those of other months."""
        if self.keep["view"] == "week":
            return self.week
        return [d for d in planner.month_grid(self.keep["day"]) if d.month == self.keep["day"].month]

    def refresh(self) -> None:
        day = self.keep["day"]
        if self.keep["view"] == "week":
            self.label.configure(text=i18n.span(self.week[0], self.week[-1]))
            self.board.show(self.week, True, day)
        else:
            self.label.configure(text=f"{i18n.month_name(day)} {day.year}")
            self.board.show(planner.month_grid(day), False, day)

    def _view(self, view: str) -> None:
        self.keep["view"] = view
        self.refresh()

    def go_to(self, day: date) -> None:
        self.keep["day"] = day
        self.refresh()

    def turn(self, by: int) -> None:
        day = self.keep["day"]
        if self.keep["view"] == "week":
            self.go_to(day + timedelta(days=7 * by))
        else:
            self.go_to((day.replace(day=15) + timedelta(days=30 * by)).replace(day=1))

    def shop(self) -> None:
        shop = self.app.current_list()
        count = planner.shop_for(self.store, shop, self.week, **self.app.names())
        self.app.charge(shop)
        if count:
            self.app.say(t("shop.added", n=count), t("nav.market"), lambda: self.app.go("market"))
        else:
            self.app.say(t("plan.shop.none"))

    def export(self) -> None:
        name = filedialog.asksaveasfilename(parent=self, title=t("plan.export"), defaultextension=".ics",
                                            initialfile="sofra.ics", filetypes=[("iCalendar", "*.ics")])
        if name:
            text = planner.calendar_file(self.store, self.days, lambda slot: t(f"slot.{slot}"))
            with open(name, "w", encoding="utf-8", newline="") as file:
                file.write(text)
            self.app.say(t("saved.as", name=name))


class Board(tk.Canvas):
    """Days as columns, meals as colored strips that can be dragged."""

    def __init__(self, parent, app, changed):
        super().__init__(parent, background=look.P.page, highlightthickness=0)
        self.app, self.store, self.changed = app, app.store, changed
        self.days, self.weekly, self.now = [], True, date.today()
        self.cells: list[tuple[date, str, tuple]] = []  # day, slot ('' in a month), box
        self.meals: dict[int, Meal] = {}  # canvas item -> meal
        self.held: tuple | None = None
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._drop)
        self.bind("<Button-3>", lambda e: self._menu(e, self._meal_at(e)))
        self.bind("<Motion>", lambda e: self.configure(cursor="hand2" if self._cell_at(e) else ""))

    def show(self, days: list[date], weekly: bool, now: date) -> None:
        self.days, self.weekly, self.now = days, weekly, now
        self.draw()

    def draw(self) -> None:
        width, height = self.winfo_width() - 1, self.winfo_height() - 1
        self.delete("all")
        self.cells, self.meals = [], {}
        if width < px(200) or not self.days:
            return
        small, bold = tkfont.Font(self, font(12.5)), tkfont.Font(self, font(13, "bold"))
        side = max(small.measure(t(f"slot.{s}")) for s in SLOTS) + px(16) if self.weekly else 0
        head = px(46) if self.weekly else px(26)
        column = (width - side) / 7
        rows = len(SLOTS) if self.weekly else len(self.days) // 7
        row = (height - head) / rows
        today = date.today()
        for n in range(7):
            x, day = side + n * column, self.days[n]
            if self.weekly:
                on = day == today
                self.create_text(x + px(8), px(4), anchor="nw", text=i18n.day_name(day, column < px(110)), font=small,
                                 fill=look.P.accent if on else look.P.muted)
                self.create_text(x + px(8), px(19), anchor="nw", text=day.day, font=font(18, "bold"),
                                 fill=look.P.accent if on else look.P.ink)
            else:
                self.create_text(x + px(8), px(4), anchor="nw", text=i18n.day_name(day, column < px(110)), font=small,
                                 fill=look.P.muted)
        for r in range(rows):
            y = head + r * row
            self.create_line(0, y, width, y, fill=look.P.line)
            if self.weekly:
                slot = SLOTS[r]
                self.create_text(0, y + px(10), anchor="nw", text=t(f"slot.{slot}"), font=small,
                                 fill=getattr(look.P, slot))
            for n in range(7):
                x = side + n * column
                day = self.days[n if self.weekly else r * 7 + n]
                box = (x, y, x + column, y + row)
                slot = SLOTS[r] if self.weekly else ""
                self.cells.append((day, slot, box))
                if day == today:
                    self.create_rectangle(x + 1, y + 1, x + column, y + row, fill=look.P.tint, outline="")
                if n:
                    self.create_line(x, y, x, y + row, fill=look.P.line)
                top = y + px(6)
                if not self.weekly:
                    other = day.month != self.now.month
                    self.create_text(x + px(8), y + px(5), anchor="nw", text=day.day, font=bold,
                                     fill=look.P.accent if day == today else look.P.muted if other else look.P.ink)
                    top = y + px(25)
                meals = [m for m in planner.meals_on(self.store, day) if not slot or m.slot == slot]
                self._strips(meals, x + px(5), top, column - px(10), y + row - px(4), small)

    def _strips(self, meals: list[Meal], x: float, y: float, width: float, bottom: float, face) -> None:
        line = face.metrics("linespace")
        for n, meal in enumerate(meals):
            left = len(meals) - n
            lines = 2 if self.weekly and (bottom - y) >= left * (2 * line + px(12)) else 1
            height = lines * line + px(8)
            if y + height + (line if left > 1 else 0) > bottom and n:
                self.create_text(x + px(4), y, anchor="nw", text=t("plan.more", n=left), font=face, fill=look.P.muted)
                return
            color = getattr(look.P, meal.slot, look.P.accent)
            name = planner.meal_name(self.store, meal)
            text = fit(name, face, width - px(16), lines)
            tag = f"meal-{meal.id}"
            items = [self.create_rectangle(x, y, x + width, y + height, fill=look.P.raised, outline=look.P.line,
                                           tags=tag),
                     self.create_rectangle(x, y, x + px(4), y + height, fill=color, outline="", tags=tag),
                     self.create_text(x + px(10), y + px(4), anchor="nw", text=text, font=face, fill=look.P.ink,
                                      tags=tag)]
            for item in items:
                self.meals[item] = meal
            y += height + px(4)

    # the pointer
    def _cell_at(self, event) -> tuple | None:
        return next((c for c in self.cells if c[2][0] <= event.x < c[2][2] and c[2][1] <= event.y < c[2][3]), None)

    def _meal_at(self, event) -> Meal | None:
        for item in reversed(self.find_overlapping(event.x, event.y, event.x, event.y)):
            if item in self.meals:
                return self.meals[item]
        return None

    def _press(self, event) -> None:
        self.held = (self._meal_at(event), event.x, event.y, False)

    def _drag(self, event) -> None:
        if not self.held or not self.held[0]:
            return
        meal, x, y, moving = self.held
        if not moving and abs(event.x - x) + abs(event.y - y) < px(6):
            return
        tag = f"meal-{meal.id}"
        self.tag_raise(tag)
        self.move(tag, event.x - x, event.y - y)
        self.delete("goal")
        cell = self._cell_at(event)
        if cell:
            self.create_rectangle(*cell[2], outline=look.P.accent, width=px(2), tags="goal")
        self.held = (meal, event.x, event.y, True)

    def _drop(self, event) -> None:
        held, self.held = self.held, None
        if not held:
            return
        meal, _, _, moved = held
        cell = self._cell_at(event)
        if moved:
            if cell:
                meal.day, meal.slot = cell[0].isoformat(), cell[1] or meal.slot
                self.store.save()
            self.draw()
        elif meal:
            self._menu(event, meal)
        elif cell:
            MealDialog(self.app, cell[0], cell[1] or "dinner")

    def _menu(self, event, meal: Meal | None) -> None:
        if not meal:
            return
        rows = []
        if meal.recipe in self.store.recipes:
            rows.append((t("plan.open"), lambda: self.app.go("recipe", recipe=meal.recipe)))
        rows += [(t("edit"), lambda: MealDialog(self.app, meal=meal)), None, (t("plan.remove"), lambda: self._take(meal))]
        self.menu = kit.popup(self, rows, event)

    def _take(self, meal: Meal) -> None:
        self.store.meals.pop(meal.id, None)
        self.store.save()
        self.draw()

        def undo() -> None:
            self.store.put(meal)
            if self.app.where[0] == "plan":
                self.app.page.refresh()
        self.app.say(planner.meal_name(self.store, meal), t("undo"), undo)


def fit(text: str, face, width: float, lines: int) -> str:
    from .recipes import two_lines
    if lines == 2:
        return two_lines(text, face, int(width))
    if face.measure(text) <= width:
        return text
    while text and face.measure(text + "…") > width:
        text = text[:-1]
    return text.rstrip() + "…"


class MealDialog(kit.Dialog):
    """Choose a day, a meal, and a recipe or any dish name."""

    def __init__(self, app, day: date | None = None, slot: str = "dinner", recipe=None, meal: Meal | None = None):
        super().__init__(app, t("plan.add"))
        self.app, self.store, self.meal = app, app.store, meal
        if meal:
            day, slot = date.fromisoformat(meal.day), meal.slot
        self.day = day or date.today()
        self.slot = slot
        body = self.body
        ttk.Label(body, text=t("plan.what")).pack(anchor="w", pady=(0, px(4)))
        self.entry = ttk.Entry(body, width=44, font=font(14))
        self.entry.pack(fill="x")
        if meal or recipe:
            self.entry.insert(0, planner.meal_name(self.store, meal) if meal else recipe.name)
        self.names = tk.Listbox(body, height=6, activestyle="none", font=font(14), background=look.P.page,
                                foreground=look.P.ink, selectbackground=look.P.tint, selectforeground=look.P.ink,
                                highlightthickness=px(1), highlightbackground=look.P.line, relief="flat",
                                borderwidth=0, exportselection=False)
        self.names.pack(fill="x", pady=(px(6), 0))
        self.names.bind("<<ListboxSelect>>", self._picked)
        self.names.bind("<Double-Button-1>", lambda e: self.go())
        self.entry.bind("<KeyRelease>", self._typed)
        self.entry.bind("<Down>", lambda e: (self.names.focus_set(), self.names.selection_set(0)))
        ttk.Label(body, text=t("plan.day")).pack(anchor="w", pady=(px(14), px(4)))
        start = min(self.day, date.today()) - timedelta(days=7)
        days = [start + timedelta(days=n) for n in range((max(self.day, date.today()) - start).days + 43)]
        kit.choice(body, {d: i18n.long_date(d) for d in days}, self.day,
                   lambda d: setattr(self, "day", d), 30).pack(anchor="w")
        ttk.Label(body, text=t("plan.meal")).pack(anchor="w", pady=(px(14), px(4)))
        kit.segments(body, {s: t(f"slot.{s}") for s in SLOTS}, slot, lambda s: setattr(self, "slot", s)).pack(anchor="w")
        self.action(t("save") if meal else t("add"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        self._typed()
        self.open(self.entry)

    def _typed(self, event=None) -> None:
        if event and event.keysym in ("Return", "Down", "Up"):
            return
        self.entry.state(["!invalid"])
        wanted = fold(self.entry.get())
        self.found = [r for r in self.store.search() if wanted in fold(r.name)]
        self.names.delete(0, "end")
        for recipe in self.found:
            self.names.insert("end", f"  {recipe.name}")

    def _picked(self, _event) -> None:
        chosen = self.names.curselection()
        if chosen:
            self.entry.delete(0, "end")
            self.entry.insert(0, self.found[chosen[0]].name)
            self.entry.state(["!invalid"])

    def go(self) -> None:
        name = self.entry.get().strip()
        if not name:
            self.entry.state(["invalid"])
            self.entry.focus_set()
            return
        recipe = next((r for r in self.store.recipes.values() if fold(r.name) == fold(name)), None)
        meal = self.meal or Meal("")
        meal.day, meal.slot = self.day.isoformat(), self.slot
        meal.recipe, meal.title = (recipe.id, "") if recipe else ("", name)
        self.store.put(meal)
        self.destroy()
        if self.app.where[0] == "plan":
            self.app.page.refresh()
        else:
            self.app.say(t("plan.added", name=name), t("nav.plan"), lambda: self.app.go("plan"))


class MenusDialog(kit.Dialog):
    """Weeks worth repeating."""

    def __init__(self, app):
        super().__init__(app, t("plan.menus"))
        self.app, self.store, self.page = app, app.store, app.page
        self.rows = ttk.Frame(self.body)
        self.rows.pack(fill="both", expand=True)
        self.problem = ttk.Label(self.body, text=t("menu.empty"), style="Danger.TLabel")
        self.action(t("close"), self.destroy, "Primary")
        self.action(t("menu.save"), self.keep_week)
        self.fill()
        self.open()

    def fill(self) -> None:
        for child in self.rows.winfo_children():
            child.destroy()
        if not self.store.menus:
            ttk.Label(self.rows, text=t("menu.none"), style="Muted.TLabel", wraplength=px(420)).pack(anchor="w")
        for menu in sorted(self.store.menus.values(), key=lambda m: fold(m.name)):
            head = ttk.Frame(self.rows)
            head.pack(fill="x", pady=(px(4), 0))
            ttk.Label(head, text=menu.name, style="Bold.TLabel").pack(side="left")
            ttk.Label(head, text=t("menu.count", n=len(menu.dishes)), style="Small.TLabel").pack(side="left", padx=px(8))
            kit.icon_button(head, "delete", t("delete"), lambda m=menu: self.remove(m), size=18).pack(side="right")
            kit.icon_button(head, "edit", t("rename"), lambda m=menu: self.rename(m), size=18).pack(side="right")
            kit.button(head, t("menu.use"), lambda m=menu: self.use(m)).pack(side="right", padx=(px(24), px(4)))
            names = [f"{t('menu.day', n=d.offset + 1)}: {planner.meal_name(self.store, d)}" for d in menu.dishes]
            text = "  ·  ".join(names[:5]) + ("  …" if len(names) > 5 else "")
            ttk.Label(self.rows, text=text, style="Small.TLabel", wraplength=px(520)).pack(anchor="w", pady=(0, px(10)))

    def keep_week(self) -> None:
        menu = planner.menu_from(self.store, "", self.page.week)
        if not menu.dishes:
            self.problem.pack(anchor="w", pady=(px(8), 0))
            return

        def go(name: str) -> None:
            menu.name = name
            self.store.put(menu)
            self.fill()
        kit.ask_name(self, t("menu.save"), go, i18n.span(self.page.week[0], self.page.week[-1]))

    def use(self, menu: Menu) -> None:
        planner.place_menu(self.store, menu, self.page.week[0])
        self.destroy()
        self.page.refresh()

    def rename(self, menu: Menu) -> None:
        def go(name: str) -> None:
            menu.name = name
            self.store.save()
            self.fill()
        kit.ask_name(self, t("rename"), go, menu.name)

    def remove(self, menu: Menu) -> None:
        self.store.menus.pop(menu.id, None)
        self.store.save()
        self.fill()
