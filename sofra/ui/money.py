"""The food budget: what is left, where the money goes, and what was really paid."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from datetime import date, timedelta
from tkinter import ttk
from urllib.parse import quote

from .. import i18n
from ..core import budget, foods
from ..core.aisles import AISLES
from ..core.model import Expense
from ..i18n import money, t
from . import kit, look
from .look import font, px


class BudgetPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), 0))
        self.app, self.store = app, app.store
        self.keep = app.remember("budget")
        self.keep.setdefault("day", date.today())
        head = ttk.Frame(self)
        head.pack(fill="x", padx=(0, px(16)))
        kit.button(head, t("budget.extra"), lambda: ExpenseDialog(self), "Primary", "plus").pack(side="right")
        kit.button(head, t("budget.set"), lambda: BudgetDialog(self)).pack(side="right", padx=px(8))
        ttk.Label(head, text=t("nav.budget"), style="Title.TLabel").pack(side="left")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(px(10), px(6)))
        kit.icon_button(bar, "back", t("back"), lambda: self.turn(-1)).pack(side="left")
        kit.icon_button(bar, "next", t("cook.next"), lambda: self.turn(1)).pack(side="left")
        kit.button(bar, t("today"), lambda: self.go_to(date.today()), "Quiet").pack(side="left", padx=px(4))
        self.label = ttk.Label(bar, style="Head.TLabel")
        self.label.pack(side="left", padx=px(8))
        ttk.Label(self, text=t("budget.note"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=px(10))
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def go_to(self, day: date) -> None:
        self.keep["day"] = day
        self.refresh()

    def turn(self, by: int) -> None:
        first, last = budget.period(self.store, self.keep["day"])
        self.go_to(last + timedelta(days=1) if by > 0 else first - timedelta(days=1))

    def refresh(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        day = self.keep["day"]
        first, last = budget.period(self.store, day)
        monthly = self.store.get("budget_period", "month") == "month"
        self.label.configure(text=f"{i18n.month_name(day)} {day.year}" if monthly else i18n.span(first, last))
        rows = budget.spent(self.store, day)
        used, total = sum(r.price for r in rows), self.store.get("budget", 0)
        left = ttk.Frame(self.body, width=px(380))
        left.pack(side="left", fill="y", padx=(0, px(32)))
        left.pack_propagate(False)
        if total:
            over = used > total
            ttk.Label(left, text=t("budget.over" if over else "budget.left"), style="Muted.TLabel").pack(anchor="w")
            ttk.Label(left, text=money(abs(total - used)), font=font(40, "bold"),
                      foreground=look.P.danger if over else look.P.accent).pack(anchor="w")
            self._bar(left, used / total, look.P.danger if over else look.P.accent, 12).pack(fill="x", pady=px(8))
            kit.wrap(ttk.Label(left, text=t("budget.spent", spent=money(used), total=money(total)),
                               style="Muted.TLabel")).pack(fill="x")
        else:
            ttk.Label(left, text=money(used), font=font(40, "bold")).pack(anchor="w")
            ttk.Label(left, text=t("budget.unset"), style="Muted.TLabel").pack(anchor="w")
        groups = budget.by_aisle(rows)
        if groups:
            ttk.Label(left, text=t("budget.by"), style="Head.TLabel").pack(anchor="w", pady=(px(24), px(6)))
        for aisle, price in groups:
            row = ttk.Frame(left)
            row.pack(fill="x", pady=(px(4), 0))
            ttk.Label(row, text=t(f"aisle.{aisle}")).pack(side="left")
            ttk.Label(row, text=money(price), style="Bold.TLabel").pack(side="right")
            self._bar(left, price / groups[0][1], look.P.accent, 6).pack(fill="x")
        side = ttk.Frame(self.body)
        side.pack(side="left", fill="both", expand=True)
        ttk.Label(side, text=t("budget.items"), style="Head.TLabel").pack(anchor="w", pady=(0, px(6)))
        scroller = kit.Scroller(side)
        scroller.pack(fill="both", expand=True)
        if not rows:
            kit.wrap(ttk.Label(scroller.body, text=t("budget.none"), style="Muted.TLabel", font=font(15))).pack(fill="x")
        for expense in rows:
            self._row(scroller.body, expense)

    def _bar(self, parent, share: float, color: str, height: int) -> tk.Canvas:
        canvas = tk.Canvas(parent, height=px(height + 4), background=look.P.page, highlightthickness=0)

        def draw(event) -> None:
            canvas.delete("all")
            y, r = px(height + 4) / 2, px(height) / 2
            for width, fill in ((1, look.P.line), (min(1, share), color)):
                canvas.create_line(r, y, max(r + 1, event.width * width - r), y, width=px(height), capstyle="round",
                                   fill=fill)
        canvas.bind("<Configure>", draw)
        return canvas

    def _row(self, parent, expense: Expense) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", padx=(0, px(16)), pady=px(1))
        kit.icon_button(row, "delete", t("budget.not.bought"), lambda: self.refund(expense), look.P.muted, 18).pack(
            side="right")
        kit.button(row, money(expense.price), lambda: ExpenseDialog(self, expense), "Quiet").pack(side="right")
        if expense.guessed:
            ttk.Label(row, text=t("budget.guess"), style="Small.TLabel").pack(side="right", padx=px(4))
        ttk.Label(row, text=expense.name, font=font(15)).pack(side="left")
        ttk.Label(row, text=" · ".join(filter(None, [expense.amount, i18n.short_date(expense.day)[:5]])),
                  style="Muted.TLabel").pack(side="left", padx=px(10))

    def refund(self, expense: Expense) -> None:
        """Not bought after all: the money comes back, and the thing leaves its list."""
        self.store.expenses.pop(expense.id, None)
        for shop in self.store.lists.values():
            shop.items = [i for i in shop.items if i.id != expense.item]
        self.store.save()
        self.refresh()


class ExpenseDialog(kit.Dialog):
    def __init__(self, page: BudgetPage, expense: Expense | None = None):
        super().__init__(page.app, t("budget.paid" if expense else "budget.extra"))
        self.page, self.expense = page, expense
        self.aisle = expense.aisle if expense else "other"
        self.fields = {}
        for key, text, value in (("name", t("name"), expense.name if expense else ""),
                                 ("price", t("budget.paid"), i18n.number(expense.price, 2) if expense else "")):
            ttk.Label(self.body, text=text).pack(anchor="w", pady=(px(10), px(4)))
            self.fields[key] = ttk.Entry(self.body, width=32, font=font(14))
            self.fields[key].insert(0, value)
            self.fields[key].pack(fill="x")
        ttk.Label(self.body, text=t("shop.aisle")).pack(anchor="w", pady=(px(10), px(4)))
        kit.choice(self.body, {a: t(f"aisle.{a}") for a in AISLES}, self.aisle,
                   lambda a: setattr(self, "aisle", a)).pack(anchor="w")
        kit.button(self.body, t("price.look"), self.look, "Quiet", "search").pack(anchor="w", pady=(px(8), 0))
        self.problem = ttk.Label(self.body, text=t("budget.bad"), style="Danger.TLabel")
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        field = self.fields["price" if expense else "name"]
        field.select_range(0, "end")
        self.open(field)

    def look(self) -> None:
        """Open the public price comparison site; its terms do not allow programs to copy its prices."""
        food = foods.find(self.fields["name"].get())
        name = food.name("tr") if food else self.fields["name"].get().strip()
        if name:
            webbrowser.open("https://marketfiyati.org.tr/ara?q=" + quote(name))

    def go(self) -> None:
        name, price = self.fields["name"].get().strip(), i18n.read_number(self.fields["price"].get())
        self.fields["name"].state(["!invalid" if name else "invalid"])
        self.fields["price"].state(["!invalid" if price else "invalid"])
        if not price:
            self.problem.pack(anchor="w", pady=(px(8), 0))
        if not name or not price:
            return
        row = self.expense or Expense(self.page.keep["day"].isoformat(), name, price)
        row.name, row.price, row.aisle, row.guessed = name, price, self.aisle, False
        budget.learn(self.page.store, row)
        self.page.store.put(row)
        self.destroy()
        self.page.refresh()


class BudgetDialog(kit.Dialog):
    def __init__(self, page: BudgetPage):
        super().__init__(page.app, t("budget.set"))
        self.page = page
        ttk.Label(self.body, text=f"{t('budget.amount')} (₺)").pack(anchor="w", pady=(0, px(4)))
        self.entry = ttk.Entry(self.body, width=24, font=font(16))
        self.entry.insert(0, i18n.number(page.store.get("budget", 0)) if page.store.get("budget") else "")
        self.entry.pack(fill="x")
        ttk.Label(self.body, text=t("budget.period")).pack(anchor="w", pady=(px(12), px(4)))
        self.period = kit.segments(self.body, {k: t(f"budget.{k}") for k in ("week", "month")},
                                   page.store.get("budget_period", "month"), lambda v: None)
        self.period.pack(anchor="w")
        self.problem = ttk.Label(self.body, text=t("budget.bad"), style="Danger.TLabel")
        self.action(t("save"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.bind("<Return>", lambda e: self.go())
        self.open(self.entry)

    def go(self) -> None:
        text = self.entry.get().strip()
        amount = i18n.read_number(text) if text else 0  # empty: no budget
        if amount is None or text and not amount:
            self.entry.state(["invalid"])
            self.problem.pack(anchor="w", pady=(px(8), 0))
            return
        self.page.store.settings.update(budget=amount, budget_period=self.period.variable.get())
        self.page.store.save()
        self.destroy()
        self.page.refresh()
