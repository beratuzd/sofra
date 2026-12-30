"""Recipes and ingredient pictures from TheMealDB (themealdb.com). Its texts are in English."""
from __future__ import annotations

import re
import string
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, urlencode

from . import amounts, foods, net
from .importer import Found, clean_step
from .model import Recipe

# "1" is the key TheMealDB gives out for development and learning.
API = "https://www.themealdb.com/api/json/v1/1/"
PICTURE = "https://www.themealdb.com/images/ingredients/{}-small.png"
WAITS = (1, 4, 12)  # seconds before asking again when many questions in a row were too much
LIMIT = 100  # a list never has more rows than this


@dataclass
class Dish:
    id: str
    name: str
    picture: str
    category: str = ""
    row: dict | None = field(default=None, repr=False, compare=False)  # the whole recipe, when the answer had it


def _ask(page: str, **query) -> list[dict]:
    data = net.fetch(f"{API}{page}.php?{urlencode(query)}").json()
    rows = data.get("meals") if isinstance(data, dict) else None
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def _dish(row: dict) -> Dish:
    return Dish(str(row.get("idMeal")), row.get("strMeal") or "", row.get("strMealThumb") or "",
                row.get("strCategory") or "", row if row.get("strInstructions") else None)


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
    return Found(recipe, row.get("strMealThumb") or "", row.get("strCategory") or "")


# many at once
def _patiently(job, *values, **named):
    for wait in (*WAITS, None):
        try:
            return job(*values, **named)
        except net.NetError as problem:
            if wait is None or problem.kind not in ("status", "offline") or 400 <= problem.status < 429:
                raise
            time.sleep(wait)


def _side_by_side(job, values) -> list:
    pool = ThreadPoolExecutor(5)
    try:
        return list(pool.map(lambda value: _patiently(job, value), values))
    finally:
        pool.shutdown(cancel_futures=True)


def everything() -> list[Dish]:
    """All there is. The lists are cut off at LIMIT, so it is asked in more than one way."""
    found: dict[str, Dish] = {}
    names = categories()
    letters = _side_by_side(lambda letter: [_dish(row) for row in _ask("search", f=letter)],
                            string.ascii_lowercase + string.digits)
    kinds = _side_by_side(in_category, names)
    if any(len(rows) >= LIMIT for rows in kinds):
        areas = [row["strArea"] for row in _patiently(_ask, "list", a="list") if row.get("strArea")]
        kinds += _side_by_side(lambda area: [_dish(row) for row in _ask("filter", a=area)], areas)
    for rows in (*letters, *kinds):
        for dish_ in rows:
            found.setdefault(dish_.id, dish_)
    return sorted(found.values(), key=lambda d: d.name.lower())


def bring(dishes: list[Dish]) -> list[tuple[Found, bytes]]:
    """Whole recipes with pictures of a middling size. One that is gone by now is left out."""
    def one(dish_: Dish) -> tuple[Found, bytes] | None:
        found = to_recipe(dish_.row) if dish_.row else dish(dish_.id)
        if not found:
            return None
        try:
            return found, _patiently(net.fetch, f"{found.photo}/large").data if found.photo else b""
        except net.NetError:
            return found, b""
    return [pair for pair in _side_by_side(one, dishes) if pair]


# pictures of ingredients
_PICTURED = {"pepper": "red pepper", "chili": "red pepper flakes"}  # where the plain name shows something else


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKD", text.lower().replace("ı", "i")).encode("ascii", "ignore").decode()


def picture_names(ingredient: str) -> list[str]:
    """The names TheMealDB may file a picture under. Its own ingredients have one under exactly their name."""
    food = foods.find(ingredient)
    names = [_PICTURED.get(food.key, food.name("en"))] if food else []
    if not foods.is_exactly(ingredient):
        names.insert(0, amounts.bare_name(ingredient))
    names = [re.sub(r"[^a-z]+", "_", _plain(n)).strip("_") for n in names]
    return [n for n in dict.fromkeys(names) if n]


def picture(ingredient: str, folder: Path) -> Path | None:
    """The kept picture, downloading it the first time. A name without one is remembered too."""
    names = picture_names(ingredient)
    if not names:
        return None
    name = names[0]
    file, missing = folder / f"{name}.png", folder / f"{name}.none"
    if file.exists():
        return file
    if missing.exists():
        return None
    folder.mkdir(parents=True, exist_ok=True)
    options = [o for n in names for o in (n, n.removesuffix("s"), n + "s")] + name.split("_")[::-1]
    for option in dict.fromkeys(options):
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
