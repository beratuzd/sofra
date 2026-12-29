"""What to use when something is missing or not wanted.

Each row: food = amount > replacement (+ replacement ...) ; next choice
"""
from __future__ import annotations

from dataclasses import dataclass

from . import allergy, amounts, foods
from .model import Recipe

_TABLE = """
butter = 100 g > 80 ml olive_oil ; 80 ml oil
milk = 1 cup > 0.5 cup yogurt + 0.5 cup water ; 1 cup water + 1 tbsp butter
yogurt = 1 cup > 1 cup ayran ; 0.75 cup milk + 1 tbsp lemon ; 200 g tofu + 1 tbsp lemon
ayran = 1 cup > 0.5 cup yogurt + 0.5 cup water ; 1 cup milk + 1 tbsp vinegar
cream = 1 cup > 0.75 cup milk + 60 g butter ; 1 cup yogurt ; 200 g tofu + 3 tbsp water
cheese = 100 g > 100 g tofu + 1 tsp lemon ; 40 g nuts + 1 pinch salt
egg = 1 piece > 60 g yogurt ; 0.5 piece banana ; 1 tbsp starch + 2 tbsp water
flour = 100 g > 70 g corn_flour + 30 g starch ; 90 g oats
breadcrumbs = 50 g > 50 g oats ; 50 g corn_flour
starch = 1 tbsp > 2 tbsp flour ; 1 tbsp corn_flour
pasta = 100 g > 100 g rice ; 200 g zucchini
bulgur = 1 cup > 1 cup rice ; 1 cup lentils
bread = 1 slice > 60 g potato
wrap = 1 piece > 2 piece lettuce
mince = 250 g > 1 cup lentils ; 250 g mushroom ; 250 g chicken
beef = 250 g > 250 g mushroom ; 250 g chicken ; 1 cup chickpeas
lamb = 250 g > 250 g beef ; 250 g chicken
chicken = 250 g > 250 g tofu ; 1.5 cup chickpeas ; 250 g mushroom
sausage = 100 g > 100 g mince + 1 tsp chili ; 100 g mushroom + 1 tsp chili
fish = 200 g > 200 g chicken ; 200 g tofu
tuna = 160 g > 1 cup chickpeas ; 160 g chicken
shrimp = 200 g > 200 g chicken ; 200 g mushroom
soy_sauce = 1 tbsp > 1 tsp salt + 1 tbsp water + 1 tsp vinegar
mayonnaise = 1 tbsp > 1 tbsp yogurt ; 1 tbsp avocado
nuts = 50 g > 50 g oats ; 50 g raisins ; 40 g tahini
peanut = 2 tbsp > 2 tbsp tahini ; 2 tbsp nuts
tahini = 2 tbsp > 2 tbsp peanut ; 2 tbsp yogurt
chocolate = 50 g > 3 tbsp cocoa + 1 tbsp butter + 1 tbsp sugar ; 3 tbsp cocoa + 1 tbsp oil + 1 tbsp sugar
sugar = 100 g > 75 g honey ; 100 g jam
honey = 1 tbsp > 1 tbsp sugar + 1 tsp water ; 1 tbsp jam
lemon = 1 tbsp > 1 tbsp vinegar
vinegar = 1 tbsp > 1 tbsp lemon
tomato = 3 piece > 400 g canned_tomato ; 3 tbsp tomato_paste + 1 cup water
canned_tomato = 400 g > 4 piece tomato ; 3 tbsp tomato_paste + 1 cup water
tomato_paste = 1 tbsp > 3 tbsp canned_tomato ; 1 piece tomato
stock = 1 cup > 1 cup water + 1 tsp salt
onion = 1 piece > 3 piece spring_onion ; 1 piece leek
garlic = 1 clove > 1 piece spring_onion
baking_powder = 1 tsp > 1 tsp yeast
olive_oil = 1 tbsp > 1 tbsp oil ; 1 tbsp butter
oil = 1 tbsp > 1 tbsp olive_oil ; 1 tbsp butter
rice = 1 cup > 1 cup bulgur ; 1 cup lentils
eggplant = 1 piece > 1 piece zucchini
zucchini = 1 piece > 1 piece eggplant
spinach = 200 g > 200 g leek ; 200 g lettuce
"""


@dataclass(frozen=True)
class Part:
    line: amounts.Line  # its name is a food key

    def text(self, language: str, **names) -> str:
        return f"{amounts.format_amount(self.line, **names)} {foods.FOODS[self.line.name].name(language)}"


@dataclass(frozen=True)
class Swap:
    food: str
    instead_of: Part
    parts: tuple[Part, ...]

    def avoids(self, chosen) -> bool:
        """Free of the chosen allergens, while the food itself is not."""
        found = {a for p in self.parts for a in foods.FOODS[p.line.name].allergens}
        return bool(set(foods.FOODS[self.food].allergens) & set(chosen)) and not found & set(chosen)


def _part(text: str) -> Part:
    number, unit, key = text.split()
    line = amounts.parse(f"{number} {unit} x")
    return Part(amounts.Line(key, line.low, None, "" if unit == "piece" else unit))


SWAPS: dict[str, list[Swap]] = {}
for _row in _TABLE.strip().splitlines():
    _food, _rest = _row.split(" = ")
    _own, _choices = _rest.split(" > ")
    SWAPS[_food] = [Swap(_food, _part(f"{_own} {_food}"), tuple(_part(p.strip()) for p in choice.split(" + ")))
                    for choice in _choices.split(" ; ")]


def for_name(name: str, chosen=(), own=()) -> list[Swap]:
    """Swaps for an ingredient; those that avoid the cook's allergies come first."""
    food = foods.find(name)
    rows = SWAPS.get(food.key, []) if food else []
    blocked = [r for r in rows if any(allergy.find(foods.FOODS[p.line.name].name("en"), (), own) for p in r.parts)]
    return sorted((r for r in rows if r not in blocked), key=lambda s: not s.avoids(chosen))


def for_recipe(recipe: Recipe, chosen=(), own=()) -> list[tuple[str, list[Swap]]]:
    seen, rows = set(), []
    for line in amounts.parse_all(recipe.ingredients):
        food = foods.find(line.name)
        if food and food.key not in seen and (found := for_name(line.name, chosen, own)):
            seen.add(food.key)
            rows.append((amounts.bare_name(line.name), found))
    return rows
