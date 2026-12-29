"""The pantry: a fridge and a cupboard that open, and a list with the days left."""
from __future__ import annotations

import re
import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from PIL import Image, ImageDraw, ImageTk

from .. import i18n
from ..core import amounts, barcode, pantry
from ..core.foods import PLACES
from ..core.model import Recipe, Stock
from ..core.planner import add_lines
from ..i18n import t
from . import art, kit, look
from .look import font, px


def days_text(row: Stock) -> str:
    left = pantry.days_left(row)
    if left is None:
        return ""
    return t("kitchen.past") if left < 0 else {0: t("kitchen.today"), 1: t("kitchen.tomorrow")}.get(
        left, t("kitchen.days", n=left))


def days_color(row: Stock) -> str:
    return {"past": look.P.danger, "now": look.P.danger, "soon": look.P.breakfast,
            "fine": look.P.lunch}.get(pantry.state(row), look.P.muted)


class KitchenPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), 0))
        self.app, self.store = app, app.store
        self.keep = app.remember("kitchen")
        head = ttk.Frame(self)
        head.pack(fill="x", padx=(0, px(16)))
        kit.button(head, t("cookable.title"), lambda: CookableDialog(app), "", "recipes").pack(side="right")
        ttk.Label(head, text=t("nav.kitchen"), style="Title.TLabel").pack(side="left")
        self.count = ttk.Label(head, style="Muted.TLabel")
        self.count.pack(side="left", padx=px(12), pady=(px(9), 0))
        ttk.Label(self, text=t("kitchen.note"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=px(10))
        self.cabinet = Cabinet(self, self.store, self.keep, self.refresh)
        self.cabinet.pack(side="left", fill="y", pady=(px(14), 0), padx=(0, px(24)))
        self.bind("<Configure>", lambda e: self.cabinet.configure(width=min(px(400), int(e.width * .37))))
        side = ttk.Frame(self)
        side.pack(side="left", fill="both", expand=True, pady=(px(14), 0))
        row = ttk.Frame(side)
        row.pack(fill="x", padx=(0, px(16)))
        self.entry = ttk.Entry(row, font=font(15), width=10)
        kit.button(row, t("add"), self.add, "Primary").pack(side="right", padx=(px(8), 0))
        kit.icon_button(row, "barcode", t("code.title"), lambda: BarcodeDialog(self), size=22).pack(side="right", padx=(px(4), 0))
        self.entry.pack(side="left", fill="x", expand=True)
        kit.hint(self.entry, t("kitchen.add"))
        self.entry.bind("<Return>", lambda e: self.add())
        self.where = ttk.Frame(side)
        self.where.pack(fill="x", pady=(px(12), px(2)))
        self.scroller = kit.Scroller(side)
        self.scroller.pack(fill="both", expand=True)
        self.refresh()

    def add(self) -> None:
        text = self.entry.text()
        for part in filter(str.strip, re.split(r",(?!\d)|;", text)):
            line = amounts.parse(part)
            row = pantry.make(line.name, amounts.format_amount(line, **self.app.names()))
            self.store.pantry[row.id] = row
        if text:
            self.store.save()
            self.entry.delete(0, "end")
            self.keep["place"] = ""
            self.refresh()

    def refresh(self) -> None:
        self.cabinet.draw()
        place = self.keep.get("place", "")
        for child in [*self.where.winfo_children(), *self.scroller.body.winfo_children()]:
            child.destroy()
        rows = [r for r in pantry.in_order(self.store) if not place or r.place == place]
        self.count.configure(text=t("kitchen.items", n=len(self.store.pantry)))
        ttk.Label(self.where, text=t(f"place.{place}") if place else t("kitchen.all"),
                  style="Head.TLabel").pack(side="left")
        if place:
            kit.button(self.where, t("kitchen.all"), lambda: self.choose(""), "Quiet").pack(side="left", padx=px(8))
        if not rows:
            kit.wrap(ttk.Label(self.scroller.body, text=t("kitchen.empty" if self.store.pantry else "kitchen.none"),
                               style="Muted.TLabel", font=font(15))).pack(fill="x", pady=px(16))
        for row in rows:
            self._row(row)

    def choose(self, place: str) -> None:
        self.keep["place"] = place
        self.refresh()

    def _row(self, stock: Stock) -> None:
        row = ttk.Frame(self.scroller.body)
        row.pack(fill="x", padx=(0, px(16)), pady=px(1))
        for name, tip, command in (("delete", t("delete"), lambda: self.remove(stock)),
                                   ("edit", t("edit"), lambda: StockDialog(self, stock)),
                                   ("market", t("kitchen.tobuy"), lambda: self.buy(stock))):
            kit.icon_button(row, name, tip, command, look.P.muted, 18).pack(side="right")
        if pantry.state(stock) in ("past", "now", "soon"):
            kit.button(row, t("kitchen.plus3"), lambda: self.postpone(stock, 3), "Quiet").pack(side="right")
        ttk.Label(row, text=days_text(stock), foreground=days_color(stock), font=font(14, "bold"),
                  width=max(9, len(t("kitchen.past")))).pack(side="left")
        ttk.Label(row, text=stock.name, font=font(15)).pack(side="left")
        note = " · ".join(filter(None, [stock.amount, t("kitchen.guess") if stock.guessed else ""]))
        ttk.Label(row, text=note, style="Muted.TLabel").pack(side="left", padx=px(10))

    def postpone(self, stock: Stock, days: int) -> None:
        pantry.postpone(stock, days)
        self.store.save()
        self.refresh()

    def buy(self, stock: Stock) -> None:
        shop = self.app.current_list()
        count = add_lines(shop, [amounts.parse(f"{stock.amount} {stock.name}")], **self.app.names())
        self.app.charge(shop)
        self.app.say(t("shop.added", n=count), t("nav.market"), lambda: self.app.go("market"))

    def remove(self, stock: Stock) -> None:
        self.store.pantry.pop(stock.id, None)
        self.store.save()
        self.refresh()

        def undo() -> None:
            self.store.put(stock)
            if self.app.where[0] == "kitchen":
                self.app.page.refresh()
        self.app.say(stock.name, t("undo"), undo)


class Cabinet(tk.Canvas):
    """The furniture. A click opens a door; inside, a click on a shelf shows only what is on it."""

    def __init__(self, parent, store, keep: dict, changed):
        super().__init__(parent, width=px(400), background=look.P.page, highlightthickness=0, cursor="hand2",
                         takefocus=True)
        self.store, self.keep, self.changed = store, keep, changed
        keep.setdefault("open", set())
        self.zones: list[tuple[tuple, object]] = []
        self.images: list = []
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self._click)

    def _click(self, event) -> None:
        for box, action in reversed(self.zones):
            if box[0] <= event.x <= box[2] and box[1] <= event.y <= box[3]:
                action()
                return

    def toggle(self, name: str) -> None:
        self.keep["open"] ^= {name}
        if name not in self.keep["open"] and self.keep.get("place", "").split(".")[0].replace(
                "freezer", "fridge") == name:
            self.keep["place"] = ""
        self.changed()

    def choose(self, place: str) -> None:
        self.keep["place"] = "" if self.keep.get("place") == place else place
        self.changed()

    def draw(self) -> None:
        height, width = self.winfo_height() - 1, (self.winfo_width() - px(12)) // 2
        self.delete("all")
        self.zones, self.images = [], []
        if height < px(100):
            return
        for n, name in enumerate(("fridge", "cupboard")):
            places = [p for p in PLACES if p.startswith(name) or (name == "fridge" and p == "freezer")]
            x = n * (width + px(12))
            box = (x, 0, x + width, height)
            self.zones.append((box, lambda name=name: self.toggle(name)))
            if name in self.keep["open"]:
                self._inside(name, places, *box)
            else:
                self._door(name, places, *box)

    def _paint(self, image: Image.Image, x: float, y: float) -> None:
        self.images.append(ImageTk.PhotoImage(image, master=self))
        self.create_image(x, y, anchor="nw", image=self.images[-1])

    def _door(self, name: str, places: list[str], x: int, y: int, right: int, bottom: int) -> None:
        width, height = right - x, bottom - y
        k = 2
        picture = Image.new("RGBA", (width * k, height * k), (0, 0, 0, 0))
        pen = ImageDraw.Draw(picture)
        fill, line = (look.P.raised, look.P.line) if name == "fridge" else (look.P.tint, look.P.line)
        split = height * (.7 if name == "fridge" else .5)
        for top, end in ((0, split - px(3)), (split + px(3), height)):
            pen.rounded_rectangle((k, top * k + k, width * k - k, end * k - k), px(14) * k, fill=fill, outline=line,
                                  width=px(2) * k)
            grip = (end - px(80), end - px(24)) if name == "cupboard" or top == 0 else (top + px(20), top + px(60))
            side = width - px(20) if name == "fridge" else px(16)
            pen.rounded_rectangle((side * k, grip[0] * k, (side + px(6)) * k, grip[1] * k), px(3) * k,
                                  fill=look.P.accent)
        self._paint(picture.resize((width, height), Image.LANCZOS), x, y)
        rows = [r for r in self.store.pantry.values() if r.place in places]
        middle = x + width / 2
        self.create_text(middle, height * .26, text=t(f"place.{name}"), font=font(18, "bold"), fill=look.P.ink)
        self.create_text(middle, height * .26 + px(24), text=t("kitchen.items", n=len(rows)), font=font(13),
                         fill=look.P.muted)
        due = [r for r in rows if pantry.state(r) in ("past", "now", "soon")]
        if due:
            first = min(due, key=lambda r: r.expires)
            self.create_text(middle, height * .26 + px(52), text=f"{first.name}: {days_text(first)}", font=font(13, "bold"),
                             fill=days_color(first), width=width - px(36), justify="center")
        self.create_text(middle, split - px(26), text=t("kitchen.open"), font=font(13), fill=look.P.accent)

    def _inside(self, name: str, places: list[str], x: int, y: int, right: int, bottom: int) -> None:
        width, height = right - x, bottom - y
        self._paint(look.rounded(width, height, px(14), look.P.page, look.P.line, px(2)), x, y)
        self.create_text(x + px(14), px(12), anchor="nw", text=t(f"place.{name}"), font=font(14, "bold"),
                         fill=look.P.ink)
        self.create_image(right - px(12), px(12), anchor="ne", image=kit.icon(self, "close", 18, look.P.muted))
        top = px(38)
        shelf = (height - top - px(6)) / len(places)
        for n, place in enumerate(places):
            y1, y2 = top + n * shelf, top + (n + 1) * shelf
            box = (x + px(6), y1, right - px(6), y2 - px(3))
            chosen = self.keep.get("place") == place
            if chosen:
                self._paint(look.rounded(int(box[2] - box[0]), int(box[3] - box[1]), px(8), look.P.tint), box[0], y1)
            self.create_text(box[0] + px(8), y1 + px(4), anchor="nw", text=t(f"place.{place}"), font=font(12),
                             fill=look.P.accent if chosen else look.P.muted, width=box[2] - box[0] - px(12))
            self.create_line(box[0] + px(4), box[3], box[2] - px(4), box[3], fill=look.P.line, width=px(2))
            rows = [r for r in pantry.in_order(self.store) if r.place == place]
            size = int(min(px(30), max(px(12), shelf - px(28))))
            left = box[0] + px(8)
            for row in rows:
                if left + size > box[2] - px(6 if row is rows[-1] else 32):
                    self.create_text(left, box[3] - size / 2, anchor="w", text=f"+{len(rows) - rows.index(row)}",
                                     font=font(12), fill=look.P.muted)
                    break
                self._thing(row, left, box[3] - size, size)
                left += size + px(5)
            self.zones.append((box, lambda place=place: self.choose(place)))

    def _thing(self, row: Stock, x: float, y: float, size: int) -> None:
        """A jar in the color of what is in it; its lid shows how long that keeps."""
        k = 4
        picture = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
        pen = ImageDraw.Draw(picture)
        s = size * k
        pen.rounded_rectangle((s * .06, s * .24, s * .94, s - 1), s * .2, fill=art.food_colors(Recipe(row.name, id="x"))[0],
                              outline=look.P.line, width=k)
        lid = days_color(row) if pantry.state(row) else look.P.line
        pen.rounded_rectangle((s * .16, 0, s * .84, s * .26), s * .07, fill=lid)
        self._paint(picture.resize((size, size), Image.LANCZOS), x, y)


class StockDialog(kit.Dialog):
    def __init__(self, page: KitchenPage, stock: Stock):
        super().__init__(page.app, t("edit"))
        self.page, self.stock, self.place = page, stock, stock.place
        self.fields: dict[str, ttk.Entry] = {}
        body = self.body
        for key, text, value in (("name", t("name"), stock.name), ("amount", t("shop.amount"), stock.amount)):
            self._field(body, key, text, value)
        ttk.Label(body, text=t("kitchen.place")).pack(anchor="w", pady=(px(10), px(4)))
        kit.choice(body, {p: t(f"place.{p}") for p in PLACES}, stock.place,
                   lambda p: setattr(self, "place", p)).pack(anchor="w")
        self._field(body, "bought", t("kitchen.bought"), i18n.short_date(stock.bought))
        self._field(body, "expires", t("kitchen.expires"), i18n.short_date(stock.expires))
        ttk.Label(body, text=t("kitchen.date.hint"), style="Small.TLabel").pack(anchor="w", pady=(px(4), 0))
        row = ttk.Frame(body)
        row.pack(anchor="w", pady=(px(8), 0))
        for text, days in ((t("kitchen.plus3"), 3), (t("kitchen.plus7"), 7)):
            kit.button(row, text, lambda d=days: self.later(d)).pack(side="left", padx=(0, px(6)))
        self.problem = ttk.Label(body, text=t("kitchen.date.bad"), style="Danger.TLabel")
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        self.open(self.fields["name"])

    def _field(self, parent, key: str, text: str, value: str) -> None:
        ttk.Label(parent, text=text).pack(anchor="w", pady=(px(10), px(4)))
        self.fields[key] = ttk.Entry(parent, width=36, font=font(14))
        self.fields[key].insert(0, value)
        self.fields[key].pack(fill="x")

    def later(self, days: int) -> None:
        row = Stock("", expires=i18n.read_date(self.fields["expires"].get()) or "")
        pantry.postpone(row, days)
        self.fields["expires"].delete(0, "end")
        self.fields["expires"].insert(0, i18n.short_date(row.expires))

    def go(self) -> None:
        values = {k: f.get().strip() for k, f in self.fields.items()}
        dates = {k: i18n.read_date(values[k]) for k in ("bought", "expires")}
        for key, wrong in (("name", not values["name"]), *((k, v is None) for k, v in dates.items())):
            self.fields[key].state(["invalid" if wrong else "!invalid"])
        if None in dates.values():
            self.problem.pack(anchor="w", pady=(px(8), 0))
        if not values["name"] or None in dates.values():
            return
        s = self.stock
        moved = (s.name, s.place, s.bought) != (values["name"], self.place, dates["bought"])
        typed = dates["expires"] != s.expires
        s.name, s.amount, s.place = values["name"], values["amount"], self.place
        s.bought = dates["bought"] or date.today().isoformat()
        if typed and dates["expires"]:
            s.expires, s.guessed = dates["expires"], False
        elif not dates["expires"] or s.guessed and moved:
            pantry.guess(s)
        self.page.store.save()
        self.destroy()
        self.page.refresh()


class BarcodeDialog(kit.Dialog):
    """A number or a photo of the bars gives the name; unknown products are asked for once."""

    def __init__(self, page: KitchenPage):
        super().__init__(page.app, t("code.title"))
        self.page, self.store = page, page.store
        ttk.Label(self.body, text=t("code.number")).pack(anchor="w", pady=(0, px(4)))
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        self.number = ttk.Entry(row, width=20, font=font(16))
        self.number.pack(side="left")
        self.number.bind("<Return>", lambda e: self.look_up())
        kit.button(row, t("code.find"), self.look_up).pack(side="left", padx=px(8))
        kit.button(row, t("code.photo"), self.choose, "Quiet", "photo").pack(side="left")
        self.note = ttk.Label(self.body, wraplength=px(460), justify="left")
        self.note.pack(anchor="w", pady=(px(8), 0))
        ttk.Label(self.body, text=t("name")).pack(anchor="w", pady=(px(8), px(4)))
        self.name = ttk.Entry(self.body, font=font(14))
        self.name.pack(fill="x")
        self.name.bind("<Return>", lambda e: self.go())
        ttk.Label(self.body, text=t("code.credit"), style="Small.TLabel", wraplength=px(460)).pack(
            anchor="w", pady=(px(12), 0))
        self.action(t("add"), self.go, "Primary")
        self.action(t("close"), self.destroy, "Quiet")
        self.open(self.number)

    def say(self, text: str, color: str = "") -> None:
        self.note.configure(text=text, foreground=color or look.P.muted)

    def choose(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("code.photo"),
                                          filetypes=[(t("code.photo"), "*.jpg *.jpeg *.png *.webp *.bmp")])
        if name:
            self.read(name)

    def read(self, name: str) -> None:
        def got(code: str) -> None:
            if not code:
                self.say(t("code.unread"), look.P.danger)
                return
            self.number.delete(0, "end")
            self.number.insert(0, code)
            self.look_up()
        self.say(t("net.wait"))
        self.page.app.work(self, lambda: barcode.read(name), got, lambda problem: self.say(t("photo.bad"), look.P.danger))

    def code(self) -> str:
        return "".join(self.number.get().split())

    def look_up(self) -> None:
        code = self.code()
        if not barcode.is_valid(code):
            self.say(t("code.bad"), look.P.danger)
            return

        def got(name: str) -> None:
            self.name.delete(0, "end")
            self.name.insert(0, name)
            self.say("" if name else t("code.unknown"))
            self.name.focus_set()

        def failed(problem: Exception) -> None:
            self.page.app.report(problem)
            self.say(t("code.unknown"))
        known = self.store.get("barcodes", {}).get(code)
        if known:
            got(known)
        else:
            self.say(t("net.wait"))
            self.page.app.work(self, lambda: barcode.product(code), got, failed)

    def go(self) -> None:
        name, code = self.name.get().strip(), self.code()
        if not name:
            self.look_up()
            return
        if barcode.is_valid(code):
            self.store.settings["barcodes"] = {**self.store.get("barcodes", {}), code: name}
        self.store.put(pantry.make(name))
        self.page.refresh()
        self.number.delete(0, "end")
        self.name.delete(0, "end")
        self.say(t("act.stocked", names=name), look.P.lunch)
        self.number.focus_set()


class CookableDialog(kit.Dialog):
    """Recipes by how much of them is at home."""

    def __init__(self, app):
        super().__init__(app, t("cookable.title"))
        rows = [m for m in pantry.cookable(app.store) if pantry.is_safe(app.store, m.recipe)][:30]
        if not rows:
            ttk.Label(self.body, text=t("cookable.none"), style="Muted.TLabel", wraplength=px(420)).pack(anchor="w")
        else:
            scroller = kit.Scroller(self.body, width=px(560), height=px(430))
            scroller.pack_propagate(False)
            scroller.pack(fill="both", expand=True)

            def open_(recipe: Recipe) -> None:
                self.destroy()
                app.go("recipe", recipe=recipe.id)
            for match in rows:
                row = ttk.Frame(scroller.body)
                row.pack(fill="x", pady=(0, px(12)), padx=(0, px(12)))
                kit.button(row, t("wheel.open"), lambda r=match.recipe: open_(r)).pack(side="right", anchor="n")
                ttk.Label(row, text=match.recipe.name, style="Bold.TLabel").pack(anchor="w")
                size = len(match.have) + len(match.missing)
                parts = [t("cookable.have", n=len(match.have), all=size)]
                if match.missing:
                    parts.append(t("cookable.missing", names=short(match.missing)))
                if match.saves:
                    parts.append(t("cookable.saves", names=short([s.name for s in match.saves])))
                ttk.Label(row, text="\n".join(parts), style="Small.TLabel", wraplength=px(400)).pack(anchor="w")
        self.action(t("close"), self.destroy, "Primary")
        self.open()


def short(names: list[str], most: int = 5) -> str:
    return ", ".join(names[:most]) + ("…" if len(names) > most else "")
