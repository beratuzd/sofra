"""All recipes: categories, search, and a grid of plates."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import font as tkfont
from tkinter import ttk

from PIL import Image, ImageTk

from .. import i18n
from ..core import allergy, pantry
from ..core.model import Category, Recipe
from ..i18n import t
from . import art, kit, look
from .kitchen import CookableDialog, days_text
from .look import font, px
from .wheel import WheelDialog


class RecipesPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.store = app, app.store
        self.keep = app.remember("recipes")
        self.job = None
        self._categories().pack(side="left", fill="y")
        main = ttk.Frame(self, padding=(px(20), px(22), px(8), 0))
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x", padx=(0, px(16)))
        kit.button(head, t("recipes.new"), lambda: app.go("edit"), "Primary", "plus").pack(side="right")
        for text, name, make in ((t("wheel.title"), "wheel", WheelDialog), (t("cookable.title"), "kitchen", CookableDialog)):
            kit.icon_button(head, name, text, lambda m=make: m(app), size=22).pack(side="right", padx=(0, px(4)))
        self.title = ttk.Label(head, style="Title.TLabel")
        self.title.pack(side="left")
        self.count = ttk.Label(head, style="Muted.TLabel")
        self.count.pack(side="left", padx=px(12), pady=(px(9), 0))

        self._notice(main)
        tools = ttk.Frame(main)
        tools.pack(fill="x", pady=(px(14), px(12)), padx=(0, px(16)))
        tools.columnconfigure(0, weight=1)
        seek, order = ttk.Frame(tools), ttk.Frame(tools)
        seek.grid(row=0, column=0, sticky="ew")

        def arrange(event) -> None:
            """Filters go under the search field when they do not fit beside it."""
            beside = event.width >= seek.winfo_reqwidth() + order.winfo_reqwidth() + px(120)
            order.grid(row=0 if beside else 1, column=1 if beside else 0, sticky="w", pady=(0 if beside else px(8), 0),
                       padx=(px(8) if beside else 0, 0))
        tools.bind("<Configure>", arrange)
        ttk.Label(seek, image=kit.icon(self, "search", 20, look.P.muted)).pack(side="left", padx=(0, px(6)))
        for row, key, options, default in (
                (seek, "scope", {k: t(f"scope.{k}") for k in ("all", "name", "ingredients")}, "all"),
                (order, "sort", {k: t(f"sort.{k}") for k in ("name", "rating", "date", "time")}, "name"),
                (order, "rating", {0: t("rating.any"), **{n: t("rating.min", n=n) for n in (3, 4, 5)}}, 0)):
            kit.choice(row, options, self.keep.get(key, default),
                       lambda value, key=key: self._set(key, value)).pack(
                side="right", padx=(px(8) if row is seek or key == "sort" else 0, 0))
        self.query = ttk.Entry(seek, font=font(14), width=10)
        self.query.insert(0, self.keep.get("query", ""))
        self.query.pack(side="left", fill="x", expand=True)
        kit.hint(self.query, t("recipes.search"))
        self.query.bind("<KeyRelease>", self._typed)
        self.grid_view = Grid(main, app)
        self.grid_view.pack(fill="both", expand=True)
        self.refresh()

    def _categories(self) -> ttk.Frame:
        column = ttk.Frame(self, padding=(px(16), px(26), 0, px(12)), width=px(212))
        column.pack_propagate(False)
        self.category = tk.StringVar(self, self.keep.get("category", ""))
        ttk.Button(column, text=t("cat.manage"), style="Quiet.TButton",
                   command=lambda: CategoryDialog(self.app, self)).pack(side="bottom", fill="x")
        rows = [("", t("cat.all"), 0), ("favorites", t("cat.favorites"), 0),
                *((c.id, c.name, depth) for c, depth in self.store.tree())]
        if self.category.get() not in [r[0] for r in rows]:
            self.category.set("")
        scroller = kit.Scroller(column)
        scroller.pack(fill="both", expand=True)
        for n, (key, name, depth) in enumerate(rows):
            if n == 2:
                ttk.Label(scroller.body, text=t("cat.title"), style="Small.TLabel").pack(anchor="w", padx=px(12),
                                                                                       pady=(px(16), px(4)))
            ttk.Radiobutton(scroller.body, text=name, value=key, variable=self.category,
                            style="Segment.TRadiobutton",
                            command=lambda k=key: self._set("category", k)).pack(fill="x", padx=(px(14) * depth, 0))
        return column

    def _notice(self, parent) -> None:
        """Once a day: what should be used soon, and what to cook with it."""
        today = date.today().isoformat()
        found = None if self.store.get("notice_hidden") == today else pantry.notice(self.store)
        if not found:
            return
        box = ttk.Frame(parent, style="Tint.TFrame", padding=(px(16), px(10)))
        box.pack(fill="x", pady=(px(14), 0), padx=(0, px(16)))

        def hide() -> None:
            self.store.set("notice_hidden", today)
            box.destroy()
        top = ttk.Frame(box, style="Tint.TFrame")
        top.pack(fill="x")
        kit.button(top, t("notice.hide"), hide, "Tint").pack(side="right")
        ttk.Label(top, text=t("notice.title"), style="Tint.TLabel", font=font(15, "bold")).pack(side="left")
        text = "  ·  ".join(f"{row.name}: {days_text(row)}" for row in found.due[:5])
        kit.wrap(ttk.Label(box, text=text, style="Tint.TLabel")).pack(fill="x")
        if found.recipes:
            row = ttk.Frame(box, style="Tint.TFrame")
            row.pack(fill="x", pady=(px(4), 0))
            ttk.Label(row, text=t("notice.recipes"), style="Tint.TLabel").pack(side="left")
            for recipe in found.recipes[:2]:
                name = recipe.name if len(recipe.name) < 28 else recipe.name[:26] + "…"
                kit.button(row, name, lambda r=recipe: self.app.go("recipe", recipe=r.id), "Tint").pack(side="left")
        self.notice = box

    def _set(self, key: str, value) -> None:
        self.keep[key] = value
        self.keep["scroll"] = 0
        self.refresh()

    def _typed(self, _event) -> None:
        if self.job:
            self.after_cancel(self.job)
        self.job = self.after(180, lambda: self._set("query", self.query.text()))

    def refresh(self) -> None:
        category = self.category.get()
        favorites = category == "favorites"
        found = self.store.search(self.keep.get("query", ""), self.keep.get("scope", "all"),
                                  "" if favorites else category, self.keep.get("rating", 0),
                                  "favorite" if favorites else "", self.keep.get("sort", "name"))
        name = t("cat.favorites") if favorites else self.store.categories[category].name if category else t("cat.all")
        self.title.configure(text=name if len(name) < 26 else name[:24] + "…")
        self.count.configure(text=t("recipes.count", n=len(found)))
        self.grid_view.show(found, t("recipes.none") if self.store.recipes else t("recipes.empty"),
                            self.keep.get("scroll", 0))


class Grid(ttk.Frame):
    """Recipe cards on one canvas. Pictures are drawn when they come into view."""
    GAP, LOW, HIGH = 16, 210, 270

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.recipes, self.pictures, self.chosen = app, [], {}, -1
        self.canvas = tk.Canvas(self, background=look.P.page, highlightthickness=0, takefocus=True,
                                yscrollincrement=px(4))
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=self._moved)
        self.canvas.bind("<Configure>", lambda e: self._lay_out())
        self.canvas.bind("<Motion>", lambda e: self._choose(self._at(e)))
        self.canvas.bind("<Leave>", lambda e: self._choose(-1))
        self.canvas.bind("<Button-1>", lambda e: self._open(self._at(e)))
        self.canvas.bind("<Return>", lambda e: self._open(self.chosen))
        for key, step in (("Left", -1), ("Right", 1), ("Up", None), ("Down", None)):
            self.canvas.bind(f"<{key}>", lambda e, k=key, s=step: self._step(s or (self.columns if k == "Down"
                                                                                  else -self.columns)))
        self.columns, self.card, self.width = 1, (1, 1), 0
        self.empty, self.scroll = "", 0

    def show(self, recipes: list[Recipe], empty: str, scroll: float) -> None:
        self.recipes, self.empty, self.scroll, self.chosen = recipes, empty, scroll, -1
        self.width = 0
        self._lay_out()

    def wheel(self, steps: float) -> None:
        if self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(int(-steps * 18), "units")

    def _moved(self, first: str, last: str) -> None:
        kit.show_bar(self.bar, self.canvas, first, last)
        self.app.remember("recipes")["scroll"] = float(first)
        self._draw_visible()

    def _spot(self, index: int) -> tuple[int, int]:
        row, column = divmod(index, self.columns)
        return (column * (self.card[0] + px(self.GAP)) + px(2), row * (self.card[1] + px(self.GAP)) + px(2))

    def _at(self, event) -> int:
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        column, row = int(x // (self.card[0] + px(self.GAP))), int(y // (self.card[1] + px(self.GAP)))
        index = row * self.columns + column
        if not 0 <= column < self.columns or not 0 <= index < len(self.recipes):
            return -1
        left, top = self._spot(index)
        return index if x <= left + self.card[0] and y <= top + self.card[1] else -1

    def _lay_out(self) -> None:
        width = self.canvas.winfo_width()
        if width < 50 or abs(width - self.width) <= px(12) and self.width:
            return
        self.width = width
        c, gap = self.canvas, px(self.GAP)
        room = width - px(12)
        self.columns = max(1, (room + gap) // (px(self.LOW) + gap))
        card = min(px(self.HIGH), (room - gap * (self.columns - 1)) // self.columns)
        self.card = (card, round(card * .74) + px(98))
        c.delete("all")
        self.pictures = {name: ImageTk.PhotoImage(look.rounded(*self.card, px(12), look.P.raised, line, px(stroke)),
                                                  master=c)
                         for name, line, stroke in (("card", look.P.line, 1), ("over", look.P.accent, 2))}
        bold, plain = tkfont.Font(c, font(15, "bold")), font(12.5)
        for n, recipe in enumerate(self.recipes):
            x, y = self._spot(n)
            c.create_image(x, y, anchor="nw", image=self.pictures["card"], tags=f"card{n}")
            top = y + round(card * .74) + px(10)
            c.create_text(x + px(14), top, anchor="nw", text=two_lines(recipe.name, bold, card - px(28)), font=bold,
                          fill=look.P.ink)
            facts = " · ".join(filter(None, [i18n.duration(recipe.minutes) if recipe.minutes else "",
                                             t("servings.n", n=recipe.servings)]))
            c.create_text(x + px(14), y + self.card[1] - px(27), anchor="nw", text=facts, font=plain,
                          fill=look.P.muted)
            if recipe.rating:
                c.create_image(x + card - px(46), y + self.card[1] - px(28), anchor="nw",
                               image=kit.icon(c, "star", 16, look.P.star))
                c.create_text(x + card - px(26), y + self.card[1] - px(27), anchor="nw", text=recipe.rating,
                              font=plain, fill=look.P.ink)
        if not self.recipes:
            c.create_text(px(2), px(24), anchor="nw", text=self.empty, font=font(15), fill=look.P.muted,
                          width=room)
        rows = -(-len(self.recipes) // self.columns)
        c.configure(scrollregion=(0, 0, width, rows * (self.card[1] + gap) + gap))
        c.yview_moveto(self.scroll)
        c.after_idle(self._draw_visible)

    def _draw_visible(self) -> None:
        if not self.winfo_exists() or not self.width:
            return
        top = self.canvas.canvasy(0)
        bottom = top + self.canvas.winfo_height()
        step = self.card[1] + px(self.GAP)
        first = max(0, int(top // step) - 1) * self.columns
        last = min(len(self.recipes), (int(bottom // step) + 2) * self.columns)
        for key in [k for k in self.pictures if k[0] == "cover" and not first - 60 <= k[1] < last + 60]:
            self.canvas.delete(f"cover{key[1]}")  # far out of sight: hundreds of pictures are a lot of memory
            del self.pictures[key]
        for n in range(first, last):
            if ("cover", n) in self.pictures:
                continue
            recipe = self.recipes[n]
            width, height = self.card[0] - px(4), round(self.card[0] * .74) - px(2)
            image = art.cover(recipe, self.app.store.photos, width, height, look.P.tint, look.P.plate)
            image = art.round_corners(image, px(10), (True, True, False, False))
            marks = [name for name, on in (("pin", recipe.pinned), ("heart", recipe.favorite),
                                           ("warning", allergy.in_recipe(recipe, *self.app.allergies))) if on]
            for k, name in enumerate(marks):
                size = px(28)
                badge = look.rounded(size, size, size // 2, look.P.raised)
                mark = art.icon(name, px(17), look.P.danger if name == "warning" else look.P.accent)
                badge.alpha_composite(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
                image.alpha_composite(badge, (width - (size + px(6)) * (k + 1), px(8)))
            x, y = self._spot(n)
            self.pictures["cover", n] = ImageTk.PhotoImage(image, master=self.canvas)
            self.canvas.create_image(x + px(2), y + px(2), anchor="nw", image=self.pictures["cover", n],
                                     tags=f"cover{n}")

    def _choose(self, index: int) -> None:
        if index == self.chosen:
            return
        for n, name in ((self.chosen, "card"), (index, "over")):
            if n >= 0:
                self.canvas.itemconfigure(f"card{n}", image=self.pictures[name])
        self.chosen = index
        self.canvas.configure(cursor="hand2" if index >= 0 else "")

    def _step(self, by: int) -> None:
        if self.recipes:
            self._choose(max(0, min(len(self.recipes) - 1, self.chosen + by if self.chosen >= 0 else 0)))
            _, y = self._spot(self.chosen)
            top, height = self.canvas.canvasy(0), self.canvas.winfo_height()
            if y < top or y + self.card[1] > top + height:
                rows = -(-len(self.recipes) // self.columns) * (self.card[1] + px(self.GAP)) + px(self.GAP)
                self.canvas.yview_moveto(max(0, y - px(8)) / rows)

    def _open(self, index: int) -> None:
        if index >= 0:
            self.app.go("recipe", recipe=self.recipes[index].id)
        else:
            self.canvas.focus_set()


def two_lines(text: str, face: tkfont.Font, width: int) -> str:
    """Break a name over two lines at most, ending with … when it is longer."""
    lines, line = [], ""
    for word in text.split():
        longer = f"{line} {word}".strip()
        if line and face.measure(longer) > width:
            lines.append(line)
            line = word
        else:
            line = longer
    lines.append(line)
    if len(lines) > 2:
        lines = [lines[0], " ".join(lines[1:])]
    for n, line in enumerate(lines):
        if face.measure(line) > width:
            while line and face.measure(line + "…") > width:
                line = line[:-1]
            lines[n] = line.rstrip() + "…"
    return "\n".join(lines)


class CategoryDialog(kit.Dialog):
    def __init__(self, app, page: RecipesPage | None = None):
        super().__init__(app, t("cat.manage"))
        self.app, self.store, self.page = app, app.store, page
        self.rows = ttk.Frame(self.body)
        self.rows.pack(fill="x")
        form = ttk.Frame(self.body)
        form.pack(fill="x", pady=(px(16), 0))
        ttk.Label(form, text=t("cat.new")).grid(row=0, column=0, sticky="w")
        ttk.Label(form, text=t("cat.inside")).grid(row=0, column=1, sticky="w", padx=px(8))
        self.entry = ttk.Entry(form, width=24, font=font(14))
        self.entry.grid(row=1, column=0, pady=(px(4), 0))
        self.entry.bind("<Return>", lambda e: self.add())
        self.parent_box = ttk.Frame(form)
        self.parent_box.grid(row=1, column=1, padx=px(8), pady=(px(4), 0))
        self.inside = ""
        kit.button(form, t("add"), self.add).grid(row=1, column=2, pady=(px(4), 0))
        self.action(t("close"), self.done, "Primary")
        self.protocol("WM_DELETE_WINDOW", self.done)
        self.bind("<Escape>", lambda e: self.done())
        self.fill()
        self.open(self.entry)

    def fill(self) -> None:
        for child in [*self.rows.winfo_children(), *self.parent_box.winfo_children()]:
            child.destroy()
        for category, depth in self.store.tree():
            row = ttk.Frame(self.rows)
            row.pack(fill="x")
            ttk.Label(row, text=category.name).pack(side="left", padx=(px(18) * depth, px(40)))
            kit.icon_button(row, "delete", t("delete"), lambda c=category: self.remove(c), size=18).pack(side="right")
            kit.icon_button(row, "edit", t("rename"), lambda c=category: self.rename(c), size=18).pack(side="right")

        def pick(value: str) -> None:
            self.inside = value
        options = {"": t("cat.top"), **{c.id: "   " * depth + c.name for c, depth in self.store.tree()}}
        kit.choice(self.parent_box, options, self.inside, pick, 20).pack()

    def add(self) -> None:
        name = self.entry.get().strip()
        if name:
            self.store.put(Category(name, self.inside if self.inside in self.store.categories else ""))
            self.entry.delete(0, "end")
            self.fill()

    def rename(self, category: Category) -> None:
        def go(name: str) -> None:
            category.name = name
            self.store.save()
            self.fill()
        kit.ask_name(self, t("rename"), go, category.name)

    def remove(self, category: Category) -> None:
        def go() -> None:
            self.store.delete_category(category)
            self.fill()
        kit.confirm(self, t("cat.delete.ask", name=category.name), t("delete"), go)

    def done(self) -> None:
        self.destroy()
        if self.app.where[0] == "recipes":
            self.app.open("recipes")
