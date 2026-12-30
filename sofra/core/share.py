"""Recipes on their way out and in: plain text, email and recipe files."""
from __future__ import annotations

import base64
import binascii
import io
import json
from pathlib import Path
from urllib.parse import quote

from .model import Recipe, new_id
from .store import Store

SUFFIX = ".sofra"
_KEPT_HOME = ("id", "photo", "categories", "favorite", "pinned", "rating", "added")


class BadFile(Exception):
    pass


def as_text(recipe: Recipe, ingredients: str, directions: str, notes: str) -> str:
    parts = [recipe.name]
    if recipe.description:
        parts.append(recipe.description)
    if recipe.ingredients:
        parts.append(f"{ingredients}\n" + "\n".join(row if row.endswith(":") else f"- {row}"
                                                    for row in recipe.ingredients.splitlines() if row.strip()))
    if recipe.steps:
        parts.append(f"{directions}\n" + "\n".join(f"{n}. {step}" for n, step in enumerate(recipe.steps, 1)))
    if recipe.notes:
        parts.append(f"{notes}\n{recipe.notes}")
    if recipe.link:
        parts.append(recipe.link)
    return "\n\n".join(parts)


def mail_link(subject: str, text: str) -> str:
    """Opens the computer's own mail program. Some of them cut long links, so the text has a limit."""
    if len(quote(text)) > 7000:
        while len(quote(text)) > 7000:
            text = text[:-200]
        text += "…"
    return f"mailto:?subject={quote(subject)}&body={quote(text)}"


def write(store: Store, recipes: list[Recipe], target: str | Path) -> None:
    """A file for another Sofra. Ratings, favorites and categories stay at home."""
    rows = []
    for recipe in recipes:
        row = {k: v for k, v in recipe.dump().items() if k not in _KEPT_HOME}
        photo = store.photos / recipe.photo if recipe.photo else None
        if photo and photo.exists():
            row["picture"] = base64.b64encode(photo.read_bytes()).decode("ascii")
        rows.append(row)
    Path(target).write_text(json.dumps({"sofra": 1, "recipes": rows}, ensure_ascii=False, indent=1), "utf-8")


_KINDS = {"name": str, "description": str, "ingredients": str, "directions": str, "notes": str, "nutrition": str,
          "source": str, "link": str, "prep": str, "cook": str, "servings": int, "difficulty": str}


def checked(row: dict) -> Recipe:
    """A recipe from data that somebody else wrote; what does not fit is left out."""
    recipe = Recipe(**{"name": "", **{k: row[k] for k, kind in _KINDS.items() if isinstance(row.get(k), kind)}})
    if not recipe.name.strip():
        raise BadFile
    recipe.servings = max(1, min(200, recipe.servings))
    if not recipe.link.startswith(("http://", "https://")):
        recipe.link = ""
    facts = row.get("facts")
    if isinstance(facts, list) and len(facts) == 4 and all(isinstance(v, (int, float)) for v in facts):
        recipe.facts = [float(v) for v in facts]
    return recipe


def read(store: Store, source: str | Path) -> list[Recipe]:
    """Add the recipes of a file. Everything is checked before anything is kept."""
    try:
        if Path(source).stat().st_size > 100_000_000:
            raise BadFile
        rows = json.loads(Path(source).read_text("utf-8"))["recipes"]
        made = []
        for row in rows:
            recipe = checked(row)
            picture = row.get("picture")
            made.append((recipe, base64.b64decode(picture, validate=True) if isinstance(picture, str) else b""))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, binascii.Error):
        raise BadFile from None
    if not made:
        raise BadFile
    return [keep(store, recipe, picture) for recipe, picture in made]


def keep(store: Store, recipe: Recipe, picture: bytes = b"", shelf: str = "", save: bool = True) -> Recipe:
    """Save a recipe that came from outside; a picture that can't be read is left out."""
    recipe.id = new_id()
    if picture:
        try:
            store.set_photo(recipe, io.BytesIO(picture))
        except Exception:  # Pillow raises many kinds for damaged pictures
            recipe.photo = ""
    if shelf:
        recipe.categories = [store.shelf(shelf).id]
    store.recipes[recipe.id] = recipe
    if save:
        store.save()
    return recipe
