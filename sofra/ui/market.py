"""Shopping lists by aisle or by recipe."""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk

from ..core import amounts, budget, pantry
from ..core.aisles import AISLES, find_aisle
from ..core.model import Item, ShopList
from ..core.planner import add_lines
from ..core.text import fold
from ..i18n import money, t
from . import kit, look, phone
from .look import font, px


class MarketPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.store = app, app.store
        self.keep = app.remember("market")
        self.shop = app.current_list()
        side = ttk.Frame(self, padding=(px(16), px(26), 0, px(12)), width=px(212))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text=t("shop.lists"), style="Small.TLabel").pack(anchor="w", padx=px(12), pady=(0, px(4)))
        chosen = tk.StringVar(self, self.shop.id)
        self.chosen = chosen
        for row in self.store.lists.values():
            ttk.Radiobutton(side, text=row.name, value=row.id, variable=chosen, style="Segment.TRadiobutton",
                            command=lambda r=row: self.choose(r)).pack(fill="x")
        kit.button(side, t("shop.new"), lambda: kit.ask_name(self, t("shop.new"), self.new), "Quiet", "plus").pack(
            fill="x", pady=px(8))

        main = ttk.Frame(self, padding=(px(20), px(22), px(8), 0))
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x", padx=(0, px(16)))
        self.more = kit.icon_button(head, "more", t("edit"), self._more)
        self.more.pack(side="right")
        kit.segments(head, {"aisle": t("shop.by.aisle"), "recipe": t("shop.by.recipe")},
                     self.keep.get("by", "aisle"), self._by).pack(side="right", padx=px(8))
        ttk.Label(head, text=self.shop.name, style="Title.TLabel").pack(side="left")
        foot = ttk.Frame(main)
        foot.pack(side="bottom", fill="x", padx=(0, px(16)), pady=px(10))
        self.count = ttk.Label(foot, style="Muted.TLabel")
        self.count.pack(side="left")
        self.total = ttk.Label(foot, style="Bold.TLabel")
        self.total.pack(side="right")
        row = ttk.Frame(main)
        row.pack(fill="x", pady=(px(14), px(8)), padx=(0, px(16)))
        self.entry = ttk.Entry(row, font=font(15))
        self.entry.pack(side="left", fill="x", expand=True)
        kit.hint(self.entry, t("shop.add"))
        self.entry.bind("<Return>", lambda e: self.add())
        kit.button(row, t("add"), self.add, "Primary").pack(side="left", padx=(px(8), 0))
        self.scroller = kit.Scroller(main)
        self.scroller.pack(fill="both", expand=True)
        self.refresh()

    def choose(self, shop: ShopList) -> None:
        self.store.set("list", shop.id)
        self.app.open("market")

    def new(self, name: str) -> None:
        self.choose(self.store.put(ShopList(name)))

    def _by(self, by: str) -> None:
        self.keep["by"] = by
        self.refresh()

    def add(self) -> None:
        text = self.entry.text()
        if text:
            # "süt, 2 ekmek, 1,5 kg un": commas between things, but not inside numbers
            add_lines(self.shop, [amounts.parse(p) for p in re.split(r",(?!\d)|;", text) if p.strip()],
                      **self.app.names())
            self.app.charge(self.shop)
            self.entry.delete(0, "end")
            self.refresh()

    def refresh(self) -> None:
        top = self.scroller.canvas.yview()[0]
        for child in self.scroller.body.winfo_children():
            child.destroy()
        items = self.shop.items
        left = sum(not i.done for i in items)
        self.count.configure(text="" if not items else t("shop.left", n=left) if left else t("shop.alldone"))
        self.total.configure(text=t("budget.list", total=money(budget.list_total(self.store, self.shop))) if items else "")
        if not items:
            ttk.Label(self.scroller.body, text=t("shop.empty"), style="Muted.TLabel", font=font(15),
                      wraplength=px(560)).pack(anchor="w", pady=px(24))
        for title, rows in self.groups():
            ttk.Label(self.scroller.body, text=title, style="Bold.TLabel",
                      foreground=look.P.accent).pack(anchor="w", pady=(px(16), px(2)))
            for item in sorted(rows, key=lambda i: (i.done, fold(i.name))):
                self._row(item)
        ttk.Frame(self.scroller.body, height=px(24)).pack()
        self.scroller.update_idletasks()
        self.scroller.canvas.yview_moveto(top)

    def groups(self) -> list[tuple[str, list[Item]]]:
        if self.keep.get("by", "aisle") == "aisle":
            groups = [(t(f"aisle.{a}"), [i for i in self.shop.items if i.aisle == a]) for a in AISLES]
        else:
            names = sorted({i.recipe for i in self.shop.items if i.recipe}, key=fold)
            groups = [*((n, [i for i in self.shop.items if i.recipe == n]) for n in names),
                      (t("shop.other"), [i for i in self.shop.items if not i.recipe])]
        return [g for g in groups if g[1]]

    def _row(self, item: Item) -> None:
        row = ttk.Frame(self.scroller.body)
        row.pack(fill="x", padx=(0, px(16)))
        var = tk.BooleanVar(self, item.done)

        def tick() -> None:
            item.done = var.get()
            self.store.save()
            self.refresh()
        ttk.Checkbutton(row, variable=var, command=tick, text=" ").pack(side="left")
        kit.icon_button(row, "delete", t("delete"), lambda: self.remove(item), look.P.muted, 18).pack(side="right")
        kit.icon_button(row, "edit", t("edit"), lambda: ItemDialog(self, item), look.P.muted, 18).pack(side="right")
        name = ttk.Label(row, text=item.name, font=font(15, strike=item.done), cursor="hand2",
                         foreground=look.P.muted if item.done else look.P.ink)
        name.pack(side="left")
        name.bind("<Button-1>", lambda e: (var.set(not var.get()), tick()))
        note = " · ".join(filter(None, [item.amount, item.recipe if self.keep.get("by", "aisle") == "aisle" else ""]))
        ttk.Label(row, text=note, style="Muted.TLabel").pack(side="left", padx=px(10))

    def remove(self, item: Item) -> None:
        place = self.shop.items.index(item)
        self.shop.items.remove(item)
        self.app.charge(self.shop)
        self.refresh()

        def undo() -> None:
            self.shop.items.insert(place, item)
            self.app.charge(self.shop)
            if self.app.where[0] == "market":
                self.app.page.refresh()
        self.app.say(item.name, t("undo"), undo)

    # the list itself
    def clear(self) -> list[Item]:
        """Take the ticked things off the list. They stay paid for."""
        done = [i for i in self.shop.items if i.done]
        budget.keep(self.store, done)
        self.shop.items = [i for i in self.shop.items if not i.done]
        self.app.charge(self.shop)
        self.refresh()
        return done

    def put_away(self) -> None:
        count = pantry.put_away(self.store, self.clear())
        self.store.save()
        if count:
            self.app.say(t("shop.put.done", n=count), t("nav.kitchen"), lambda: self.app.go("kitchen"))
        else:
            self.app.say(t("shop.put.none"))

    def _more(self) -> None:
        def rename(name: str) -> None:
            self.shop.name = name
            self.store.save()
            self.app.open("market")

        def delete() -> None:
            self.clear()
            self.shop.items = []
            self.app.charge(self.shop)
            self.store.lists.pop(self.shop.id)
            if not self.store.lists:
                self.store.put(ShopList(t("shop.first")))
            self.store.save()
            self.app.open("market")
        self.menu = kit.popup(self.more, [
            (t("shop.put.away"), self.put_away), (t("shop.clear"), self.clear), (t("shop.copy"), self.copy),
            (t("phone.title"), lambda: phone.open_dialog(self)), None,
            (t("rename"), lambda: kit.ask_name(self, t("rename"), rename, self.shop.name)),
            (t("delete"), lambda: kit.confirm(self, t("shop.delete.ask", name=self.shop.name), t("delete"), delete))])

    def as_text(self) -> str:
        parts = [self.shop.name]
        for title, rows in self.groups():
            wanted = [i for i in rows if not i.done]
            if wanted:
                parts += ["", title, *(f"- {i.amount} {i.name}".replace("-  ", "- ") for i in wanted)]
        return "\n".join(parts)

    def copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.as_text())
        self.app.say(t("shop.copied"))


class ItemDialog(kit.Dialog):
    def __init__(self, page: MarketPage, item: Item):
        super().__init__(page.app, t("edit"))
        self.page, self.item, self.aisle = page, item, item.aisle
        self.fields = {}
        for key, text in (("name", t("name")), ("amount", t("shop.amount"))):
            ttk.Label(self.body, text=text).pack(anchor="w", pady=(px(10), px(4)))
            self.fields[key] = ttk.Entry(self.body, width=34, font=font(14))
            self.fields[key].insert(0, getattr(item, key))
            self.fields[key].pack(fill="x")
        ttk.Label(self.body, text=t("shop.aisle")).pack(anchor="w", pady=(px(10), px(4)))
        kit.choice(self.body, {a: t(f"aisle.{a}") for a in AISLES}, item.aisle,
                   lambda a: setattr(self, "aisle", a)).pack(anchor="w")
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        self.open(self.fields["name"])

    def go(self) -> None:
        name = self.fields["name"].get().strip()
        if not name:
            self.fields["name"].state(["invalid"])
            return
        moved = self.aisle != self.item.aisle
        renamed = name != self.item.name
        self.item.name, self.item.amount = name, self.fields["amount"].get().strip()
        self.item.aisle = self.aisle if moved or not renamed else find_aisle(name)
        self.page.app.charge(self.page.shop)
        self.destroy()
        self.page.refresh()
