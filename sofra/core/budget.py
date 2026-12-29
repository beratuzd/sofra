"""What shopping costs. Things on a list are charged at a rough price until the real one is typed in."""
from __future__ import annotations

import math
from datetime import date, timedelta

from . import amounts, foods
from .model import Expense, Item, ShopList
from .planner import week_of
from .store import Store

_PLAIN = {"produce": 60, "meat": 450, "dairy": 120, "bakery": 60, "pantry": 90, "spices": 50, "frozen": 150,
          "drinks": 50, "household": 120, "other": 80}  # lira, when the food is not known
# sold in packs, yet a bare number counts the pieces inside
_LOOSE = {"egg", "sausage", "wrap", "baking_powder", "vanilla", "yeast", "stock", "nuts", "peanut", "raisins", "olives",
          "pickles"}


def estimate(name: str, amount: str = "", aisle: str = "other") -> float:
    """A rough shelf price in lira. Packed food is charged by whole packs: nobody buys a spoon of cumin."""
    food = foods.find(name)
    if not food:
        return float(_PLAIN.get(aisle, 80))
    line = amounts.parse(f"{amount} {name}")
    weight = foods.grams(line, food) if amount else None
    if food.pack and line.low and not line.unit and food.key not in _LOOSE:
        weight = float(line.low) * food.pack  # "2 bread" on a list means two loaves
    elif food.pack:
        weight = max(1, math.ceil((weight or 1) / food.pack - .05)) * food.pack
    price = (weight or max(food.piece, 500)) / 1000 * food.price
    return float(max(5, round(price)))


def charge(store: Store, shop: ShopList) -> None:
    """Bring the expenses in line with a list: new things are added, changed amounts priced again,
    and things taken off before they were bought are refunded."""
    linked = {e.item: e for e in store.expenses.values() if e.item}
    for item in shop.items:
        expense = linked.get(item.id)
        if expense is None:
            expense = Expense(date.today().isoformat(), item.name, 0, item=item.id, guessed=True)
            store.expenses[expense.id] = expense
            expense.price = estimate(item.name, item.amount, item.aisle)
        elif expense.guessed and (expense.name, expense.amount) != (item.name, item.amount):
            expense.price = estimate(item.name, item.amount, item.aisle)
        expense.name, expense.amount, expense.aisle = item.name, item.amount, item.aisle
    on_lists = {i.id for row in store.lists.values() for i in row.items} | {i.id for i in shop.items}
    for item_id, expense in linked.items():
        if item_id not in on_lists:
            del store.expenses[expense.id]


def keep(store: Store, items: list[Item]) -> None:
    """Bought things leave the list, but the money is spent."""
    ids = {i.id for i in items}
    for expense in store.expenses.values():
        if expense.item in ids:
            expense.item = ""


def period(store: Store, day: date) -> tuple[date, date]:
    """First and last day of the budget's week or month."""
    if store.get("budget_period", "month") == "week":
        days = week_of(day)
        return days[0], days[-1]
    first = day.replace(day=1)
    return first, (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)


def spent(store: Store, day: date) -> list[Expense]:
    first, last = (d.isoformat() for d in period(store, day))
    return sorted((e for e in store.expenses.values() if first <= e.day <= last), key=lambda e: e.day, reverse=True)


def by_aisle(rows: list[Expense]) -> list[tuple[str, float]]:
    sums: dict[str, float] = {}
    for row in rows:
        sums[row.aisle] = sums.get(row.aisle, 0) + row.price
    return sorted(sums.items(), key=lambda pair: -pair[1])


def list_total(store: Store, shop: ShopList) -> float:
    ids = {i.id for i in shop.items}
    return sum(e.price for e in store.expenses.values() if e.item in ids)
