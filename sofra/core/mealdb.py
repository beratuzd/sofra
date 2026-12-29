"""Recipes and ingredient pictures from TheMealDB (themealdb.com). Its texts are in English."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlencode

from . import amounts, foods, net
from .importer import Found, clean_step
from .model import Recipe

# "1" is the key TheMealDB gives out for development and learning.
API = "https://www.themealdb.com/api/json/v1/1/"
PICTURE = "https://www.themealdb.com/images/ingredients/{}-small.png"


@dataclass
class Dish:
    id: str
    name: str
    picture: str
    category: str = ""


def _ask(page: str, **query) -> list[dict]:
    data = net.fetch(f"{API}{page}.php?{urlencode(query)}").json()
    rows = data.get("meals") if isinstance(data, dict) else None
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def _dish(row: dict) -> Dish:
    return Dish(str(row.get("idMeal")), row.get("strMeal") or "", row.get("strMealThumb") or "",
                row.get("strCategory") or "")


def categories() -> list[str]:
    return sorted(row["strCategory"] for row in _ask("list", c="list") if row.get("strCategory"))


def search(words: str) -> list[Dish]:
    return [_dish(row) for row in _ask("search", s=words)]


def in_category(name: str) -> list[Dish]:
    return [_dish(row) for row in _ask("filter", c=name)]


def surprise() -> Found | None:
    rows = _ask("random")
    return to_recipe(rows[0]) if rows else None


def dish(key: str) -> Found | None:
    rows = _ask("lookup", i=key)
    return to_recipe(rows[0]) if rows else None


def split_steps(text: str) -> list[str]:
    """Its directions come in every shape: numbered, boxed, or one long paragraph."""
    steps = []
    for row in text.replace("\r", "\n").splitlines():
        row = clean_step(row.strip())
        if not row:
            continue
        if len(row) < 320:
            steps.append(row)
            continue
        part = ""
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", row):
            if part and len(part) + len(sentence) > 220:
                steps.append(part)
                part = ""
            part = f"{part} {sentence}".strip()
        steps.append(part)
    return steps


def to_recipe(row: dict) -> Found:
    lines = []
    for n in range(1, 21):
        name = (row.get(f"strIngredient{n}") or "").strip()
        measure = re.sub(r"(?i)\btb(?:l?s|lsp|sps?)\b\.?", "tbsp", (row.get(f"strMeasure{n}") or "").strip())
        if name:
            lines.append(f"{measure} {name}".strip() if re.match(r"[\d½⅓⅔¼¾⅛]", measure)
                         else f"{name}, {measure}" if measure else name)
    recipe = Recipe(row.get("strMeal") or "", ingredients="\n".join(lines),
                    directions="\n".join(split_steps(row.get("strInstructions") or "")),
                    description=", ".join(filter(None, (row.get("strArea"), row.get("strCategory")))),
                    source="TheMealDB", link=row.get("strSource") or f"https://www.themealdb.com/meal/{row.get('idMeal')}")
    return Found(recipe, row.get("strMealThumb") or "")


# pictures of ingredients
def picture_name(ingredient: str) -> str:
    """The English name TheMealDB files a picture under."""
    food = foods.find(ingredient)
    name = food.name("en") if food else amounts.bare_name(ingredient)
    return re.sub(r"[^a-z]+", "_", name.lower()).strip("_")


def picture(ingredient: str, folder: Path) -> Path | None:
    """The kept picture, downloading it the first time. A name without one is remembered too."""
    name = picture_name(ingredient)
    if not name:
        return None
    file, missing = folder / f"{name}.png", folder / f"{name}.none"
    if file.exists():
        return file
    if missing.exists():
        return None
    folder.mkdir(parents=True, exist_ok=True)
    for option in dict.fromkeys((name, name.removesuffix("s"), name + "s", *reversed(name.split("_")))):
        try:
            data = net.fetch(PICTURE.format(quote(option)), limit=2_000_000).data
        except net.NetError as problem:
            if problem.kind == "status" and problem.status == 404:
                continue
            return None  # offline: try again another day
        if data.startswith(b"\x89PNG"):
            file.write_bytes(data)
            return file
    missing.write_bytes(b"")
    return None
