"""Which ingredients name something the cook is allergic to.

Only names are read, so a hit is certain to be worth a look, but silence is no promise: labels decide.
Every word is checked, not only the main food, because a missed warning is worse than one too many.
"""
from __future__ import annotations

from functools import lru_cache

from .foods import _BY_WORDS, _LONGEST, _stems, FOODS
from .model import Recipe
from .text import words

ALLERGENS = ("dairy", "gluten", "eggs", "nuts", "peanuts", "fish", "shellfish", "soy", "sesame")

_ALSO = {  # things made with an allergen that are not foods of their own in the table
    "dairy": "whey|casein|ghee|sadeyag|besamel|bechamel|pesto|puding|pudding|dondurma|ice cream|muhallebi|cacik|"
             "sutlu|kremali|peynirli|yogurtlu|condensed milk|custard|milchpulver|quark|mascarpone|halloumi|hellim|"
             "gruyere|brie|camembert|gouda|paneer|cokelek|cheesecake",
    "gluten": "bugday|wheat|arpa|barley|cavdar|rye|seitan|biskuvi|biscuit|biscuits|cookies|cracker|crackers|kek|cake|"
              "borek|kadayif|kuskus|galeta|weizen|gerste|roggen|ble|orge|seigle|trigo|cebada|centeno|malt|bira|beer|"
              "ramen|udon|gnocchi|croutons|puff pastry|milfoy|lasagna|lasagne|spelt|siyez|farro",
    "eggs": "meringue|beze|aioli|yumurtali|hollandaise|albumin|mayo",
    "nuts": "praline|nougat|nuga|marzipan|badem unu|badem sutu|almond flour|almond milk|nutella|frangipane|pesto|"
            "macadamia|brazil nuts|antep fistikli|cevizli|findikli|bademli|baklava|fistik",
    "peanuts": "fistik|satay|fistikli",
    "fish": "ancuez|anchovy|anchovies|hamsi|sardalya|sardine|sardines|fish sauce|worcestershire|caviar|havyar|surimi|"
            "ton baligi|sushi",
    "shellfish": "istakoz|lobster|yengec|crab|clam|clams|oyster|oysters|scallop|scallops|ahtapot|octopus|kalamar|"
                 "midye|krabben|homard|langosta",
    "soy": "soya|soy|soja|miso|tempeh|edamame|soy sauce|teriyaki|lecithin|lesitin",
    "sesame": "susam|susamli|sesame|humus|hummus|simit|helva|halva|tahin|tahini",
}
_FREE = {  # expressions that contain a word of the allergen but not the allergen
    "dairy": "coconut milk|hindistan cevizi sutu|almond milk|badem sutu|soy milk|soya sutu|oat milk|yulaf sutu|"
             "peanut butter|cocoa butter|kakao yagi|kokosmilch|lait de coco|leche de coco|cream of tartar|"
             "coconut cream|dark chocolate|bitter cikolata|nut butter|almond butter|lactose free",
    "gluten": "rice noodles|pirinc eristesi|gluten free|glutensiz|glutenfrei|sans gluten|sin gluten|badem unu|"
              "nohut unu|chickpea flour|almond flour|coconut flour|pirinc unu|misir unu|rice flour|corn flour|"
              "corn tortilla|corn tortillas|maismehl|reismehl",
    "eggs": "egg free|eggless|vegan mayonnaise",
    "nuts": "coconut|hindistan cevizi|muskat cevizi|nutmeg|butternut|kucuk hindistan cevizi|noix de coco|noix de muscade",
    "peanuts": "antep fistigi|cam fistigi|sam fistigi",
}


def _lists(table: dict) -> dict[str, set[tuple]]:
    return {name: {tuple(words(p)) for p in text.split("|")} for name, text in table.items()}


_NAMES = _lists(_ALSO)
_FREE_NAMES = _lists(_FREE)
for _words, _key in _BY_WORDS.items():
    for _allergen in FOODS[_key].allergens:
        _NAMES[_allergen].add(_words)


def _without(parts: list[str], phrases: set[tuple]) -> list[str]:
    """Blank out expressions, keeping their place so that no new ones form."""
    parts = list(parts)
    for phrase in sorted(phrases, key=len, reverse=True):
        size = len(phrase)
        for start in range(len(parts) - size + 1):
            if tuple(parts[start:start + size]) == phrase or (
                    tuple(parts[start:start + size - 1]) == phrase[:-1] and phrase[-1] in _stems(parts[start + size - 1])):
                parts[start:start + size] = [""] * size
    return parts


def _names_one_of(parts: list[str], names: set[tuple]) -> bool:
    for start in range(len(parts)):
        for end in range(start + 1, min(start + _LONGEST, len(parts)) + 1):
            *head, last = parts[start:end]
            if any((*head, stem) in names for stem in _stems(last)):
                return True
    return False


def find(name: str, chosen, own=()) -> list[str]:
    """The chosen allergens (and the cook's own words) that an ingredient names."""
    parts = words(name)
    text = f" {' '.join(parts)}"
    return [a for a in chosen if _names_one_of(_without(parts, _FREE_NAMES.get(a, set())), _NAMES[a])] + \
           [word for word in own if words(word) and f" {' '.join(words(word))}" in text]


def in_recipe(recipe: Recipe, chosen, own=()) -> list[str]:
    return list(_in_text(recipe.ingredients, tuple(chosen), tuple(own))) if chosen or own else []


@lru_cache(maxsize=4000)
def _in_text(ingredients: str, chosen: tuple[str, ...], own: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(a for row in ingredients.splitlines() for a in find(row, chosen, own)))
