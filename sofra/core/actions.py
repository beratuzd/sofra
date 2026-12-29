"""What a typed command or the assistant may do, in one place. Nothing here deletes anything."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from .. import i18n
from ..i18n import t
from . import allergy, amounts, budget, nutrition, pantry, planner
from .model import SLOTS, Eaten, Meal, Recipe
from .store import Store
from .text import fold


@dataclass
class Result:
    """`text` is for the person, `data` for an AI service; `recipes` are shown as links."""
    text: str
    recipes: list[Recipe] = field(default_factory=list)
    data: object = None


class Mistake(Exception):
    """The request can't be carried out; the text says why."""


def _alike(word: str, part: str) -> bool:
    """'menemeni' names 'menemen', and 'mercimek' starts 'mercimekli'."""
    return part.startswith(word) or len(part) >= 3 and word.startswith(part) and len(word) - len(part) <= 5


class Actions:
    def __init__(self, store: Store, show=None, timer=None, current_list=None, names=dict):
        self.store, self.show, self.timer, self.names = store, show, timer, names
        self.current_list = current_list or (lambda: next(iter(store.lists.values())))

    @property
    def allergies(self) -> tuple[list[str], list[str]]:
        return self.store.get("allergies", []), self.store.get("own_allergies", [])

    # recipes
    def named(self, words: str) -> Recipe | None:
        """The recipe a person means by a few words."""
        wanted = fold(words).split()
        if not wanted:
            return None
        best, choice = 0.0, None
        for recipe in self.store.recipes.values():
            parts = fold(recipe.name).split()
            if parts == wanted:
                return recipe
            if all(any(_alike(w, p) for p in parts) for w in wanted):
                score = len(wanted) / len(parts)
                if score > best:
                    best, choice = score, recipe
        return choice

    def _known(self, key: str) -> Recipe:
        recipe = self.store.recipes.get(key) or self.named(key)
        if not recipe:
            raise Mistake(t("act.no.recipe", name=key))
        return recipe

    def find(self, words: str = "", minutes: int = 0, category: str = "", favorites: bool = False) -> Result:
        rows = self.store.search(category=category, only="favorite" if favorites else "")
        wanted = fold(words).split()

        def fits(recipe: Recipe) -> bool:
            parts = fold(f"{recipe.name} {recipe.ingredients}").split()
            return all(any(_alike(w, p) for p in parts) for w in wanted)
        rows = [r for r in rows if fits(r) and (not minutes or 0 < r.minutes <= minutes)]
        text = t("act.found", n=len(rows)) if rows else t("act.found.none")
        return Result(text, rows[:12], [self._brief(r) for r in rows[:30]])

    def _brief(self, recipe: Recipe) -> dict:
        return {"id": recipe.id, "name": recipe.name, "minutes": recipe.minutes or None, "rating": recipe.rating or None,
                "favorite": recipe.favorite,
                "contains_users_allergens": allergy.in_recipe(recipe, *self.allergies)}

    def read(self, recipe: str) -> Result:
        row = self._known(recipe)
        facts = nutrition.of_recipe(row)
        return Result(row.name, [row], {
            **self._brief(row), "servings": row.servings, "ingredients": row.ingredients, "directions": row.directions,
            "notes": row.notes, "per_serving_estimate": dict(zip(nutrition.KEYS, map(round, facts.values)))
            if facts else None})

    def open(self, recipe: str) -> Result:
        row = self._known(recipe)
        if self.show:
            self.show(row)
        return Result(t("act.opened", name=row.name), [], {"opened": row.name})

    def save_recipe(self, name: str, ingredients: list[str], directions: list[str], servings: int = 4,
                    prep_minutes: int = 0, cook_minutes: int = 0, description: str = "") -> Result:
        name = str(name).strip()
        if not name or not ingredients and not directions:
            raise Mistake(t("name.needed"))
        row = self.store.put(Recipe(
            name[:200], str(description), "\n".join(map(str, ingredients)), "\n".join(map(str, directions)),
            servings=max(1, min(100, int(servings))), prep=f"{int(prep_minutes)} min" if prep_minutes else "",
            cook=f"{int(cook_minutes)} min" if cook_minutes else ""))
        return Result(t("act.saved", name=row.name), [row], {"saved": row.name, "id": row.id})

    # plan
    def plan(self, day: str, slot: str = "dinner", recipe: str = "", title: str = "") -> Result:
        when = _day(day)
        if slot not in SLOTS:
            slot = "dinner"
        row = self._known(recipe) if recipe else None
        if not row and not title.strip():
            raise Mistake(t("act.no.recipe", name=recipe))
        self.store.put(Meal(when.isoformat(), slot, row.id if row else "", "" if row else title.strip()))
        name = row.name if row else title.strip()
        text = t("act.planned", name=name, day=i18n.long_date(when), slot=t(f"slot.{slot}"))
        found = allergy.in_recipe(row, *self.allergies) if row else []
        if found:
            text += "\n" + t("allergy.warning", names=", ".join(
                t(f"allergen.{a}") if a in allergy.ALLERGENS else a for a in found))
        return Result(text, [row] if row else [], {"planned": name, "day": when.isoformat(), "slot": slot,
                                                   "contains_users_allergens": found})

    def see_plan(self, first: str = "", last: str = "") -> Result:
        start = _day(first) if first else date.today()
        end = _day(last) if last else start + timedelta(days=6)
        lines, data = [], []
        for n in range(max(0, min(62, (end - start).days)) + 1):
            day = start + timedelta(days=n)
            for meal in planner.meals_on(self.store, day):
                name = planner.meal_name(self.store, meal)
                lines.append(f"{i18n.long_date(day)}, {t(f'slot.{meal.slot}')}: {name}")
                data.append({"day": day.isoformat(), "slot": meal.slot, "name": name})
        return Result("\n".join(lines) or t("act.plan.empty"), [], data)

    # shopping, pantry, money
    def _lines(self, items: list[str]) -> list[amounts.Line]:
        lines = [amounts.parse(str(item)) for item in items if str(item).strip()]
        lines = [line for line in lines if line.name]
        if not lines:
            raise Mistake(t("act.no.items"))
        return lines

    def _names(self, lines: list[amounts.Line]) -> str:
        return ", ".join(amounts.format_line(line, **self.names()) for line in lines)

    def add_to_list(self, items: list[str]) -> Result:
        lines, shop = self._lines(items), self.current_list()
        planner.add_lines(shop, lines, **self.names())
        budget.charge(self.store, shop)
        self.store.save()
        return Result(t("act.listed", names=self._names(lines), list=shop.name), [], {"added": len(lines)})

    def see_list(self) -> Result:
        shop = self.current_list()
        rows = [f"{i.amount} {i.name}".strip() for i in shop.items if not i.done]
        return Result("\n".join([shop.name + ":", *rows]) if rows else t("act.list.empty"), [], rows)

    def add_to_pantry(self, items: list[str]) -> Result:
        lines = self._lines(items)
        for line in lines:
            row = pantry.make(line.name, amounts.format_amount(line, **self.names()))
            self.store.pantry[row.id] = row
        self.store.save()
        return Result(t("act.stocked", names=self._names(lines)), [], {"added": len(lines)})

    def see_pantry(self, soon: bool = False) -> Result:
        rows = [r for r in pantry.in_order(self.store) if not soon or pantry.state(r) in ("past", "now", "soon")]
        lines, data = [], []
        for row in rows:
            left = pantry.days_left(row)
            when = "" if left is None else t("kitchen.past") if left < 0 else t("kitchen.today") if not left \
                else t("kitchen.days", n=left)
            lines.append(f"{row.amount} {row.name}".strip() + (f": {when}" if when else ""))
            data.append({"name": row.name, "amount": row.amount, "days_left": left, "date_is_estimated": row.guessed})
        found = pantry.notice(self.store) if soon else None
        return Result("\n".join(lines) or t("act.nothing.due" if soon else "act.pantry.empty"),
                      found.recipes if found else [], data)

    def cookable(self) -> Result:
        rows = [m for m in pantry.cookable(self.store) if pantry.is_safe(self.store, m.recipe)][:8]
        text = "\n".join(f"{m.recipe.name}: {t('cookable.have', n=len(m.have), all=len(m.have) + len(m.missing))}"
                         for m in rows)
        return Result(text or t("cookable.none"), [m.recipe for m in rows],
                      [{"id": m.recipe.id, "name": m.recipe.name, "missing": m.missing} for m in rows])

    def surprise(self) -> Result:
        import random
        rows = [r for r in self.store.recipes.values() if pantry.is_safe(self.store, r)]
        if not rows:
            return Result(t("act.found.none"))
        row = random.choice(rows)
        return Result(t("act.surprise", name=row.name), [row], self._brief(row))

    def money(self) -> Result:
        rows, total = budget.spent(self.store, date.today()), self.store.get("budget", 0)
        used = sum(r.price for r in rows)
        text = t("budget.spent", spent=i18n.money(used), total=i18n.money(total)) if total else \
            f"{i18n.money(used)}. {t('budget.unset')}"
        return Result(text, [], {"spent": used, "budget": total or None, "currency": "TRY"})

    # clock and diary
    def start_timer(self, minutes: float, name: str = "") -> Result:
        minutes = float(minutes)
        if not 0 < minutes <= 1440:
            raise Mistake(t("timer.bad"))
        if self.timer:
            self.timer(name.strip() or t("nav.timer"), minutes * 60)
        return Result(t("act.timer", time=i18n.duration(round(minutes)) if minutes >= 1 else f"{minutes * 60:.0f} s"),
                      [], {"started_minutes": minutes})

    def ate(self, name: str, portions: float = 1, slot: str = "", kcal: float = 0, protein: float = 0, carbs: float = 0,
            fat: float = 0) -> Result:
        from datetime import datetime
        hour = datetime.now().hour
        slot = slot if slot in SLOTS else "breakfast" if hour < 11 else "lunch" if hour < 16 else "dinner"
        values = [float(kcal), float(protein), float(carbs), float(fat)]
        row = self.named(name)
        facts = nutrition.of_recipe(row) if row and not kcal else None
        if facts:
            values = [float(round(v)) for v in facts.values]
        portions = float(portions)
        if not 0 < portions <= 50 or any(not 0 <= v < 20000 for v in values):
            raise Mistake(t("fact.bad"))
        eaten = self.store.put(Eaten(date.today().isoformat(), slot, row.name if row else name.strip(), *values,
                                     portions=portions))
        return Result(t("act.ate", name=eaten.name, kcal=i18n.number(eaten.kcal * portions)), [],
                      {"logged": eaten.name, "kcal": eaten.kcal * portions})


def _day(text: str) -> date:
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        raise Mistake(t("kitchen.date.bad")) from None
