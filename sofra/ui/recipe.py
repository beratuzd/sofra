"""One recipe: amounts for any number of people, directions with timers, and what to do next."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from datetime import date
from fractions import Fraction
from tkinter import filedialog, ttk

from PIL import ImageTk

from .. import i18n
from ..core import allergy, amounts, durations, foods, mealdb, nutrition, pantry, share, swaps
from ..core.planner import add_lines
from ..i18n import t
from . import art, kit, look, pdf
from .diary import EatenDialog, amount
from .look import font, px


class RecipePage(ttk.Frame):
    def __init__(self, parent, app, recipe: str):
        super().__init__(parent)
        self.app, self.store = app, app.store
        self.recipe = self.store.recipes[recipe]
        self.keep = app.remember(f"recipe {recipe}")
        self.people = self.keep.get("people", self.recipe.servings)
        self.units = self.keep.get("units", self.store.get("units", "own"))
        self._bar().pack(fill="x", padx=px(24), pady=(px(16), 0))
        self.scroller = kit.Scroller(self)
        self.scroller.pack(fill="both", expand=True, padx=(px(24), px(6)), pady=(px(8), 0))
        body = self.scroller.body
        self._warning(body)
        self._head(body).pack(fill="x", pady=(px(6), px(26)), padx=(0, px(20)))
        columns = ttk.Frame(body)
        columns.pack(fill="both", expand=True, padx=(0, px(20)))
        columns.columnconfigure(0, minsize=px(330))
        columns.columnconfigure(1, weight=1)
        self.left = ttk.Frame(columns)
        self.left.grid(row=0, column=0, sticky="nw", padx=(0, px(36)))
        self.ticks: list[tuple[tk.BooleanVar, amounts.Line]] = []
        self.at_home = {foods.identity(s.name) for s in self.store.pantry.values() if pantry.state(s) != "past"}
        self._ingredients()
        self.steps = ttk.Frame(columns)
        self.steps.grid(row=0, column=1, sticky="new")
        self._directions()

    @property
    def factor(self) -> Fraction:
        return Fraction(self.people, max(1, self.recipe.servings))

    def _bar(self) -> ttk.Frame:
        bar, r = ttk.Frame(self), self.recipe
        kit.button(bar, t("nav.recipes"), lambda: self.app.go("recipes"), "Quiet", "back").pack(side="left")

        def switch(name: str) -> None:
            setattr(r, name, not getattr(r, name))
            self.store.save()
            self.app.open("recipe", recipe=r.id)

        def delete() -> None:
            self.store.delete_recipe(r)
            self.app.open("recipes")
        for name, tip, command, color in (
                ("delete", t("delete"), lambda: kit.confirm(self, t("view.delete.ask", name=r.name), t("delete"),
                                                           delete), ""),
                ("edit", t("edit"), lambda: self.app.go("edit", recipe=r.id), ""),
                ("share", t("share"), self._share, ""),
                ("pin", t("view.unpin" if r.pinned else "view.pin"), lambda: switch("pinned"),
                 look.P.accent if r.pinned else look.P.muted),
                ("heart" if r.favorite else "heart-off", t("view.unfavorite" if r.favorite else "view.favorite"),
                 lambda: switch("favorite"), look.P.accent)):
            kit.icon_button(bar, name, tip, command, color, 22).pack(side="right", padx=(px(2), 0))
        return bar

    def _share(self) -> None:
        r = self.recipe

        def text() -> str:
            return share.as_text(r, t("ingredients"), t("directions"), t("notes"))

        def copy() -> None:
            self.clipboard_clear()
            self.clipboard_append(text())
            self.app.say(t("share.copied"))
        self.menu = kit.popup(self, [
            (t("share.pdf"), self.make_pdf), (t("share.copy"), copy),
            (t("share.mail"), lambda: webbrowser.open(share.mail_link(r.name, text()))),
            (t("share.file"), self.save_file)], at=self.winfo_toplevel().winfo_pointerxy())

    def _ask_file(self, title: str, suffix: str) -> str:
        name = "".join(c for c in self.recipe.name if c.isalnum() or c in " -_").strip() or "Sofra"
        return filedialog.asksaveasfilename(parent=self, title=title, defaultextension=suffix, initialfile=name + suffix,
                                            filetypes=[("Sofra" if suffix == share.SUFFIX else "PDF", f"*{suffix}")])

    def make_pdf(self) -> None:
        try:
            import fpdf  # noqa: only to know whether it is there
        except ImportError:
            self.app.say(t("share.library", command="pip install fpdf2"))
            return
        name = self._ask_file(t("share.pdf"), ".pdf")
        if name:
            pdf.write(self.recipe, self.store.photos, name, self.people, self.units, self.app.names)
            pdf.show(name)
            self.app.say(t("saved.as", name=name))

    def save_file(self) -> None:
        name = self._ask_file(t("share.file"), share.SUFFIX)
        if name:
            share.write(self.store, [self.recipe], name)
            self.app.say(t("saved.as", name=name))

    def _warning(self, parent) -> None:
        """Allergies come before everything else on the page."""
        found = allergy.in_recipe(self.recipe, *self.app.allergies)
        if found:
            box = tk.Frame(parent, background=look.P.danger, padx=px(16), pady=px(10))
            box.pack(fill="x", padx=(0, px(20)), pady=(0, px(6)))
            names = ", ".join(t(f"allergen.{a}") if a in allergy.ALLERGENS else a for a in found)
            for text, weight in ((t("allergy.warning", names=names), "bold"), (t("allergy.labels"), "normal")):
                tk.Label(box, text=text, font=font(15 if weight == "bold" else 13, weight), background=look.P.danger,
                         foreground=look.P.page, justify="left", wraplength=px(860)).pack(anchor="w")

    def _head(self, parent) -> ttk.Frame:
        head, r = ttk.Frame(parent), self.recipe
        size = px(250)
        picture = art.cover(r, self.store.photos, size, size, look.P.tint, look.P.plate)
        self.picture = ImageTk.PhotoImage(art.round_corners(picture, px(16)), master=self)
        ttk.Label(head, image=self.picture).pack(side="left", padx=(0, px(28)))
        side = ttk.Frame(head)
        side.pack(side="left", fill="both", expand=True)
        kit.wrap(ttk.Label(side, text=r.name, font=font(32, "bold"))).pack(fill="x")
        if r.description:
            kit.wrap(ttk.Label(side, text=r.description, style="Muted.TLabel", font=font(15))).pack(
                fill="x", pady=(px(4), 0))

        def rate(value: int) -> None:
            r.rating = value
            self.store.save()
        kit.Stars(side, r.rating, rate, 22).pack(anchor="w", pady=px(12))
        facts = [(t("prep"), self._time(r.prep)), (t("cook.time"), self._time(r.cook)),
                 (t("total"), i18n.duration(r.minutes) if r.prep and r.cook and r.minutes else ""),
                 (t("difficulty"), t(f"difficulty.{r.difficulty}") if r.difficulty else "")]
        row = ttk.Frame(side)
        row.pack(anchor="w")
        for name, value in facts:
            if value:
                cell = ttk.Frame(row)
                cell.pack(side="left", padx=(0, px(28)))
                ttk.Label(cell, text=name, style="Small.TLabel").pack(anchor="w")
                ttk.Label(cell, text=value, font=font(15, "bold")).pack(anchor="w")
        names = [self.store.categories[c].name for c in r.categories if c in self.store.categories]
        if names:
            ttk.Label(side, text="  ·  ".join(names), style="Muted.TLabel").pack(anchor="w", pady=(px(12), 0))
        row = ttk.Frame(side)
        row.pack(anchor="w", pady=(px(18), 0))
        start = kit.button(row, t("view.cook"), lambda: self.app.go("cook", recipe=r.id, people=self.people,
                                                                  units=self.units), "Primary", "play")
        start.pack(side="left")
        if not r.steps:
            start.state(["disabled"])
        kit.button(row, t("view.plan"), lambda: self.app.plan_recipe(r), "", "plan").pack(side="left", padx=px(8))
        kit.icon_button(row, "food", t("food.ate"), lambda: EatenDialog(self.app, recipe=r), size=22).pack(side="left")
        return head

    @staticmethod
    def _time(text: str) -> str:
        """'20 dk' written in the language in use; anything unclear stays as written."""
        found = durations.minutes(text)
        return i18n.duration(found) if found else text

    # ingredients
    def _ingredients(self) -> None:
        kept = [var.get() for var, _ in self.ticks]
        for child in self.left.winfo_children():
            child.destroy()
        self.ticks = []
        head = ttk.Frame(self.left)
        head.pack(fill="x")
        ttk.Label(head, text=t("ingredients"), style="Head.TLabel").pack(side="left")
        shown = self.store.get("pictures", True)
        toggle = kit.button(head, t("pictures"), self._switch_pictures, "Quiet", "photo")
        toggle.pack(side="left", padx=px(8))
        kit.Tip(toggle, t("pictures.tip"))
        self.tiles: dict[str, list] = {}
        row = ttk.Frame(self.left)
        row.pack(anchor="w", pady=(px(8), px(8)))
        less = kit.button(row, "−", lambda: self._serve(self.people - 1), width=2)
        less.pack(side="left")
        if self.people <= 1:
            less.state(["disabled"])
        ttk.Label(row, text=t("servings.n", n=self.people), font=font(14, "bold"), anchor="center",
                  width=12).pack(side="left")
        kit.button(row, "+", lambda: self._serve(self.people + 1), width=2).pack(side="left")
        kit.choice(self.left, {k: t(f"units.{k}") for k in ("own", "metric", "us")}, self.units,
                   self._measure).pack(anchor="w", pady=(0, px(10)))
        lines = amounts.parse_all(self.recipe.ingredients)
        if not lines:
            ttk.Label(self.left, text=t("no.ingredients"), style="Muted.TLabel").pack(anchor="w")
            return
        for line in lines:
            if line.is_heading:
                ttk.Label(self.left, text=line.name, style="Bold.TLabel").pack(anchor="w", pady=(px(10), px(2)))
                continue
            line = amounts.tidy(amounts.convert(amounts.scale(line, self.factor), self.units))
            n = len(self.ticks)
            home = foods.identity(line.name) in self.at_home
            bad = allergy.find(line.name, *self.app.allergies)
            var = tk.BooleanVar(self, kept[n] if n < len(kept) else not home)
            row = ttk.Frame(self.left)
            row.pack(anchor="w")
            if shown:
                tile = ttk.Label(row, image=kit.blank(self, 34))
                tile.pack(side="left", padx=(0, px(6)))
                self.tiles.setdefault(line.name, []).append(tile)
            box = ttk.Checkbutton(row, text="  " + amounts.format_line(line, **self.app.names()), variable=var,
                                  command=self._count)
            box.pack(side="left")
            if bad:
                ttk.Label(row, image=kit.icon(self, "warning", 18, look.P.danger)).pack(side="left", padx=px(6))
            if home:
                ttk.Label(row, text=t("pantry.has"), style="Small.TLabel").pack(side="left", padx=px(8))
            self.ticks.append((var, line))
        self.send = kit.button(self.left, "", self._shop, "", "market")
        self.send.pack(anchor="w", pady=(px(14), 0))
        kit.button(self.left, t("swap.title"), lambda: SwapDialog(self.app, self.recipe), "Quiet", "swap").pack(
            anchor="w", pady=(px(6), 0))
        self._count()
        self._load_pictures()

    def _switch_pictures(self) -> None:
        self.store.set("pictures", not self.store.get("pictures", True))
        self._ingredients()

    def _load_pictures(self) -> None:
        """Kept pictures at once, the others when they arrive."""
        tiles, folder = self.tiles, self.store.folder / "pictures"

        def fetch() -> dict:
            return {name: mealdb.picture(name, folder) for name in list(tiles)}

        def show(found: dict) -> None:
            for name, path in found.items():
                for tile in tiles[name]:
                    if path and tile.winfo_exists():
                        tile.picture = kit.photo(self, path, 34)
                        tile.configure(image=tile.picture)
        if tiles:
            self.app.work(self, fetch, show, lambda problem: None)

    def _count(self) -> None:
        chosen = sum(var.get() for var, _ in self.ticks)
        self.send.configure(text=" " + t("view.shop.n", n=chosen))
        self.send.state(["!disabled" if chosen else "disabled"])

    def _serve(self, people: int) -> None:
        self.people = self.keep["people"] = max(1, min(200, people))
        self._ingredients()

    def _measure(self, units: str) -> None:
        self.units = self.keep["units"] = units
        self._ingredients()
        self._directions()

    def _shop(self) -> None:
        target = self.app.current_list()
        count = add_lines(target, [line for var, line in self.ticks if var.get()], self.recipe.name,
                          **self.app.names())
        self.app.charge(target)
        self.app.say(t("shop.added", n=count), t("nav.market"), lambda: self.app.go("market"))

    # directions and the rest
    def _directions(self) -> None:
        for child in self.steps.winfo_children():
            child.destroy()
        r = self.recipe
        ttk.Label(self.steps, text=t("directions"), style="Head.TLabel").pack(anchor="w", pady=(0, px(10)))
        if not r.steps:
            ttk.Label(self.steps, text=t("no.directions"), style="Muted.TLabel").pack(anchor="w")
        for n, step in enumerate(r.steps, 1):
            row = ttk.Frame(self.steps)
            row.pack(fill="x", pady=(0, px(14)))
            ttk.Label(row, text=n, font=font(17, "bold"), foreground=look.P.accent, width=3).pack(side="left",
                                                                                                anchor="n")
            column = ttk.Frame(row)
            column.pack(side="left", fill="x", expand=True)
            kit.wrap(ttk.Label(column, text=amounts.convert_oven(step, self.units), font=font(15.5))).pack(fill="x")
            timer_buttons(column, self.app, r.name, step).pack(anchor="w")
        self._notes()
        self._facts()
        for title, text in ((t("nutrition"), r.nutrition), (t("source"), r.source)):
            if text:
                ttk.Label(self.steps, text=title, style="Head.TLabel").pack(anchor="w", pady=(px(14), px(4)))
                kit.wrap(ttk.Label(self.steps, text=text)).pack(fill="x")
        if r.link:
            kit.button(self.steps, t("link.open"), lambda: webbrowser.open(r.link)).pack(anchor="w", pady=px(10))
        ttk.Frame(self.steps, height=px(30)).pack()

    def _facts(self) -> None:
        facts = nutrition.of_recipe(self.recipe)
        if not facts:
            return
        ttk.Label(self.steps, text=t("fact.serving"), style="Head.TLabel").pack(anchor="w", pady=(px(14), px(4)))
        row = ttk.Frame(self.steps)
        row.pack(anchor="w")
        for key, value in zip(nutrition.KEYS, facts.values):
            cell = ttk.Frame(row)
            cell.pack(side="left", padx=(0, px(28)))
            ttk.Label(cell, text=t(f"fact.{key}"), style="Small.TLabel").pack(anchor="w")
            ttk.Label(cell, text=amount(key, value), font=font(15, "bold")).pack(anchor="w")
        if not facts.exact:
            note = t("fact.about") + (". " + t("fact.unknown", names=", ".join(facts.unknown)) if facts.unknown else "")
            kit.wrap(ttk.Label(self.steps, text=note, style="Small.TLabel")).pack(fill="x", pady=(px(2), 0))

    def _notes(self) -> None:
        r = self.recipe
        head = ttk.Frame(self.steps)
        head.pack(fill="x", pady=(px(14), px(4)))
        ttk.Label(head, text=t("notes"), style="Head.TLabel").pack(side="left")
        kit.button(head, t("view.note"), lambda: add_note(self.app, r, self._directions), "Quiet", "plus").pack(
            side="left", padx=px(8))
        if r.notes:
            kit.wrap(ttk.Label(self.steps, text=r.notes, font=font(15))).pack(fill="x")


class SwapDialog(kit.Dialog):
    """Replacements for what a recipe asks for; those that suit the cook's allergies come first."""

    def __init__(self, app, recipe):
        super().__init__(app, t("swap.title"))
        chosen, own = app.allergies
        rows = swaps.for_recipe(recipe, chosen, own)
        if not rows:
            ttk.Label(self.body, text=t("swap.none"), style="Muted.TLabel").pack(anchor="w")
        else:
            scroller = kit.Scroller(self.body, width=px(520), height=px(420))
            scroller.pack_propagate(False)
            scroller.pack(fill="both", expand=True)
            for name, found in rows:
                ttk.Label(scroller.body, text=i18n.capital(name), style="Bold.TLabel").pack(anchor="w", pady=(px(10), 0))
                first = found[0].instead_of.text(i18n.language, **app.names())
                ttk.Label(scroller.body, text=t("swap.instead", amount=first), style="Small.TLabel").pack(anchor="w")
                for swap in found:
                    text = "•  " + " + ".join(p.text(i18n.language, **app.names()) for p in swap.parts)
                    safe = swap.avoids(chosen)
                    if safe:
                        text += f"  ({t('swap.safe')})"
                    ttk.Label(scroller.body, text=text, wraplength=px(480),
                              foreground=look.P.lunch if safe else look.P.ink).pack(anchor="w")
        self.action(t("close"), self.destroy, "Primary")
        self.open()


def add_note(app, recipe, after) -> None:
    """Notes start with the day they were written."""
    def go(text: str) -> None:
        recipe.notes = f"{recipe.notes}\n{i18n.long_date(date.today())}: {text}".strip()
        app.store.save()
        after()
    kit.ask_name(app, t("view.note"), go, label=recipe.name)


def timer_buttons(parent, app, name: str, step: str, kind: str = "Quiet") -> ttk.Frame:
    row = ttk.Frame(parent, style="Tint.TFrame" if kind == "Tint" else "TFrame")
    for seconds in dict.fromkeys(s for _, _, s in durations.find(step)):
        text = i18n.duration(seconds // 60) if seconds % 60 == 0 else durations.clock(seconds)
        kit.button(row, t("cook.timer", time=text), lambda s=seconds: app.start_timer(name, s), kind,
                   "timer").pack(side="left", padx=(0, px(6)), pady=(px(2), 0))
    return row
