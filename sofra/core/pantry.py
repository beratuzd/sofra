"""What is at home, how long it keeps, and what can be cooked with it."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

from . import allergy, amounts, foods
from .aisles import find_aisle
from .model import Item, Recipe, Stock
from .store import Store

SOON = 5  # days within which something should be used
_FROM_AISLE = {"produce": "fridge.vegetables", "meat": "fridge.meat", "dairy": "fridge.dairy",
               "bakery": "cupboard.grains", "pantry": "cupboard.other", "spices": "cupboard.spices",
               "frozen": "freezer", "drinks": "fridge.door"}
_KEEPS = {"fridge.vegetables": 7, "fridge.fruit": 7, "fridge.dairy": 10, "fridge.meat": 2, "fridge.door": 60,
          "freezer": 180, "cupboard.grains": 180}
_ALWAYS_THERE = {"water", "salt"}


def make(name: str, amount: str = "", bought: date | None = None, expires: str = "") -> Stock:
    """A new entry with its shelf, and a guessed date when none is given."""
    food = foods.find(name)
    place = food.place if food else _FROM_AISLE.get(find_aisle(name), "cupboard.other")
    row = Stock(name, amount, place, (bought or date.today()).isoformat(), expires)
    if not expires:
        guess(row)
    return row


def guess(row: Stock) -> None:
    """Work out a date from the kind of food and where it is kept."""
    food = foods.find(row.name)
    days = food.days if food and (row.place == food.place or row.place != "freezer") else _KEEPS.get(row.place)
    if row.place == "freezer":
        days = 180
    row.guessed = bool(days)
    row.expires = (date.fromisoformat(row.bought) + timedelta(days=days)).isoformat() if days and row.bought else ""


def days_left(row: Stock, today: date | None = None) -> int | None:
    return (date.fromisoformat(row.expires) - (today or date.today())).days if row.expires else None


def state(row: Stock, today: date | None = None) -> str:
    """'past', 'now' (0-2 days), 'soon' (3-5), 'fine', or '' without a date"""
    left = days_left(row, today)
    if left is None:
        return ""
    return "past" if left < 0 else "now" if left <= 2 else "soon" if left <= SOON else "fine"


def postpone(row: Stock, days: int) -> None:
    """Move a date on, counting from today when it has passed. The cook has looked, so it is no guess any more."""
    start = max(date.today(), date.fromisoformat(row.expires)) if row.expires else date.today()
    row.expires, row.guessed = (start + timedelta(days=days)).isoformat(), False


def in_order(store: Store) -> list[Stock]:
    """Soonest first; things without a date last."""
    return sorted(store.pantry.values(), key=lambda s: (s.expires or "9999", s.name))


def put_away(store: Store, items: list[Item]) -> int:
    for item in items:
        row = make(item.name, item.amount)
        store.pantry[row.id] = row
    return len(items)


@dataclass
class Match:
    recipe: Recipe
    have: list[str]
    missing: list[str]
    saves: list[Stock]  # what it uses that should be used soon

    @property
    def share(self) -> float:
        return len(self.have) / max(1, len(self.have) + len(self.missing))


@lru_cache(maxsize=4000)
def _needs(ingredients: str) -> tuple[tuple[str, str], ...]:
    """What a recipe asks for, as (which food it is, its name)."""
    rows = [(foods.identity(line.name), line) for line in amounts.parse_all(ingredients)]
    return tuple((key, amounts.bare_name(line.name)) for key, line in rows
                 if not line.is_heading and key not in _ALWAYS_THERE)


def match(store: Store, recipe: Recipe, today: date | None = None) -> Match:
    """Compare a recipe with the pantry. Food past its date does not count as there."""
    at_home: dict[str, list[Stock]] = {}
    for row in store.pantry.values():
        if state(row, today) != "past":
            at_home.setdefault(foods.identity(row.name), []).append(row)
    have, missing, saves = [], [], []
    for key, name in _needs(recipe.ingredients):
        if key in at_home:
            have.append(name)
            saves += [r for r in at_home[key] if state(r, today) in ("now", "soon") and r not in saves]
        else:
            missing.append(name)
    return Match(recipe, have, missing, saves)


def cookable(store: Store, today: date | None = None) -> list[Match]:
    """Recipes by how much of them is at home; what should be used soon counts extra."""
    rows = [m for r in store.recipes.values() if (m := match(store, r, today)).have]
    return sorted(rows, key=lambda m: (-(m.share + .15 * len(m.saves)), len(m.missing), m.recipe.name))


def is_safe(store: Store, recipe: Recipe) -> bool:
    return not allergy.in_recipe(recipe, store.get("allergies", []), store.get("own_allergies", []))


@dataclass
class Notice:
    due: list[Stock]
    recipes: list[Recipe]


def notice(store: Store, today: date | None = None) -> Notice | None:
    """What should be used within days, with recipes that use it and suit the cook's allergies."""
    due = [r for r in in_order(store) if state(r, today) in ("now", "soon")]
    if not due:
        return None
    rows = [m for m in cookable(store, today) if m.saves and is_safe(store, m.recipe)]
    rows.sort(key=lambda m: (-len(m.saves), -m.share))
    return Notice(due, [m.recipe for m in rows[:3]])


def draw(recipes: list[Recipe], rng: random.Random | None = None) -> Recipe | None:
    """One recipe by chance; favorites and good ratings have somewhat better odds."""
    if not recipes:
        return None
    return (rng or random).choices(recipes, [2 + r.rating + 2 * r.favorite for r in recipes])[0]
