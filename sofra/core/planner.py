"""Weeks, menus, shopping for a week, and the calendar file."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from . import amounts
from .aisles import find_aisle
from .model import SLOTS, Item, Meal, Menu, MenuDish, Recipe, ShopList
from .store import Store
from .text import fold

SLOT_HOURS = {"breakfast": 8, "lunch": 12, "dinner": 19, "snack": 16}


def week_of(day: date) -> list[date]:
    monday = day - timedelta(days=day.weekday())
    return [monday + timedelta(days=n) for n in range(7)]


def month_grid(day: date) -> list[date]:
    """Whole weeks that cover the month."""
    first = day.replace(day=1)
    start = first - timedelta(days=first.weekday())
    after = (first + timedelta(days=32)).replace(day=1)
    weeks = -(-(after - start).days // 7)
    return [start + timedelta(days=n) for n in range(weeks * 7)]


def meals_on(store: Store, day: date) -> list[Meal]:
    rows = [m for m in store.meals.values() if m.day == day.isoformat()]
    return sorted(rows, key=lambda m: SLOTS.index(m.slot) if m.slot in SLOTS else len(SLOTS))


def meal_name(store: Store, meal: Meal | MenuDish) -> str:
    recipe = store.recipes.get(meal.recipe)
    return recipe.name if recipe else meal.title


def menu_from(store: Store, name: str, days: list[date]) -> Menu:
    return Menu(name, [MenuDish(n, m.slot, m.recipe, m.title) for n, day in enumerate(days)
                       for m in meals_on(store, day)])


def place_menu(store: Store, menu: Menu, start: date) -> int:
    for dish in menu.dishes:
        meal = Meal((start + timedelta(days=dish.offset)).isoformat(), dish.slot, dish.recipe, dish.title)
        store.meals[meal.id] = meal
    store.save()
    return len(menu.dishes)


# shopping
def add_lines(target: ShopList, lines: list[amounts.Line], recipe: str = "",
              unit_name=lambda key: key, comma: bool = False) -> int:
    """Add ingredients, joining them with what is already on the list and not bought yet."""
    count = 0
    for line in amounts.combine([x for x in lines if not x.is_heading]):
        count += 1
        for item in target.items:
            if item.done or fold(item.name) != fold(line.name):
                continue
            joined = amounts.combine([amounts.parse(f"{item.amount} {item.name}"), line])
            if len(joined) == 1:
                item.amount = amounts.format_amount(joined[0], unit_name, comma)
                if recipe and recipe not in item.recipe.split(", "):
                    item.recipe = ", ".join(filter(None, [item.recipe, recipe]))
                break
        else:
            target.items.append(Item(line.name, amounts.format_amount(line, unit_name, comma),
                                     find_aisle(line.name), recipe))
    return count


def shop_for(store: Store, target: ShopList, days: list[date], **names) -> int:
    count = 0
    for day in days:
        for meal in meals_on(store, day):
            recipe: Recipe | None = store.recipes.get(meal.recipe)
            if recipe:
                count += add_lines(target, amounts.parse_all(recipe.ingredients), recipe.name, **names)
    store.save()
    return count


# calendar file (RFC 5545)
def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold_line(line: str) -> str:
    """Lines may hold 75 bytes; longer ones go on after a line break and a space."""
    parts, part = [], ""
    for char in line:
        if len((part + char).encode()) > 73:
            parts.append(part)
            part = ""
        part += char
    return "\r\n ".join([*parts, part])


def calendar_file(store: Store, days: list[date], slot_name=lambda slot: slot) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rows = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sofra//Meal plan//EN"]
    for day in days:
        for meal in meals_on(store, day):
            recipe = store.recipes.get(meal.recipe)
            hour = SLOT_HOURS.get(meal.slot, 12)
            rows += ["BEGIN:VEVENT", f"UID:{meal.id}@sofra", f"DTSTAMP:{stamp}",
                     f"DTSTART:{day:%Y%m%d}T{hour:02}0000", f"DTEND:{day:%Y%m%d}T{hour + 1:02}0000",
                     f"SUMMARY:{_escape(slot_name(meal.slot))}: {_escape(meal_name(store, meal))}"]
            if recipe and recipe.ingredients:
                rows.append(f"DESCRIPTION:{_escape(recipe.ingredients)}")
            rows.append("END:VEVENT")
    rows.append("END:VCALENDAR")
    return "\r\n".join(_fold_line(r) for r in rows) + "\r\n"
