"""Energy and nutrients: estimated from a recipe's ingredients, and a diary by day. A guide, not advice."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from . import amounts, foods
from .model import SLOTS, Eaten, Recipe
from .store import Store

KEYS = ("kcal", "protein", "carbs", "fat")


@dataclass
class Facts:
    values: tuple[float, float, float, float]  # per serving
    exact: bool
    unknown: list[str]  # ingredients that are not in the estimate


def of_recipe(recipe: Recipe) -> Facts | None:
    if len(recipe.facts) == 4:
        return Facts(tuple(recipe.facts), True, [])
    total, unknown, known = [0.0] * 4, [], 0
    for line in amounts.parse_all(recipe.ingredients):
        if line.is_heading:
            continue
        food = foods.find(line.name)
        weight = foods.grams(line, food)
        if food is None or weight is None:
            if not food or food.kcal > 20 and line.low is not None or line.low is None and food.kcal > 100:
                unknown.append(amounts.bare_name(line.name))
            continue
        known += 1
        for n, value in enumerate((food.kcal, food.protein, food.carbs, food.fat)):
            total[n] += value * weight / 100
    if not known or len(unknown) > known:
        return None  # too little to go on
    return Facts(tuple(v / max(1, recipe.servings) for v in total), False, unknown)


def on_day(store: Store, day: date) -> list[Eaten]:
    rows = [e for e in store.eaten.values() if e.day == day.isoformat()]
    return sorted(rows, key=lambda e: SLOTS.index(e.slot) if e.slot in SLOTS else 9)


def total(rows: list[Eaten]) -> dict[str, float]:
    return {key: sum(getattr(r, key) * r.portions for r in rows) for key in KEYS}


def week(store: Store, day: date) -> list[tuple[date, float]]:
    """Energy on the seven days up to `day`."""
    days = [day - timedelta(days=n) for n in range(6, -1, -1)]
    return [(d, total(on_day(store, d))["kcal"]) for d in days]
