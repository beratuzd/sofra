"""Recipes from web pages and from pasted text."""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from . import net
from .model import Recipe
from .text import fold


class NoRecipe(Exception):
    pass


@dataclass
class Found:
    recipe: Recipe
    photo: str = ""  # address of a picture
    kind: str = ""  # the shelf it comes from, when the source has shelves


def from_address(address: str) -> Found:
    address = address.strip()
    if "://" not in address:
        address = "https://" + address
    page = net.fetch(address, headers={"Accept": "text/html,application/xhtml+xml"})
    return from_page(page.text, page.address)


# web pages: most recipe sites describe the recipe for search engines, as JSON or as marked up HTML
class _Page(HTMLParser):
    _EMPTY = {"meta", "link", "img", "br", "input", "hr", "source"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts: list[str] = []
        self.props: dict[str, list[str]] = {}
        self.site = ""
        self._script: list[str] | None = None
        self._open: list[list] = []  # [tag, property name, collected text]

    def handle_starttag(self, tag, attributes):
        known = {k: v or "" for k, v in attributes}
        if tag == "script":
            self._script = [] if "ld+json" in known.get("type", "") else None
            return
        if tag == "meta" and known.get("property") == "og:site_name":
            self.site = known.get("content", "")
        names = known.get("itemprop", "").split()
        value = known.get("content") or known.get("datetime") or (known.get("src") if tag == "img" else "")
        for name in names:
            if value:
                self.props.setdefault(name, []).append(value)
        if tag in ("br", "p", "li", "div"):
            for row in self._open:
                row[2].append("\n")
        if tag not in self._EMPTY:
            self._open.append([tag, "" if value else " ".join(names), []])

    def handle_endtag(self, tag):
        if tag == "script":
            if self._script is not None:
                self.scripts.append("".join(self._script))
            self._script = None
            return
        if any(row[0] == tag for row in self._open):
            while True:
                name, props, text = self._open.pop()
                for prop in props.split():
                    self.props.setdefault(prop, []).append("".join(text))
                if name == tag:
                    return

    def handle_data(self, data):
        if self._script is not None:
            self._script.append(data)
        for row in self._open:
            if row[1]:
                row[2].append(data)


def _plain(value) -> str:
    """Text without tags; a list becomes its first entry."""
    if isinstance(value, list):
        value = value[0] if value else ""
    if isinstance(value, dict):
        value = value.get("name") or value.get("text") or value.get("@value") or ""
    text = re.sub(r"(?i)<\s*(br|/p|/li|/div)[^>]*>", "\n", str(value or ""))
    text = html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", text))).replace("\xa0", " ")
    rows = (re.sub(r"[ \t]+", " ", row).strip() for row in text.splitlines())
    return "\n".join(row for row in rows if row)


def _recipes(data) -> list[dict]:
    if isinstance(data, list):
        return [r for part in data for r in _recipes(part)]
    if not isinstance(data, dict):
        return []
    kind = data.get("@type")
    if "Recipe" in (kind if isinstance(kind, list) else [kind]):
        return [data]
    return [r for key in ("@graph", "mainEntity", "mainEntityOfPage", "itemListElement", "item")
            for r in _recipes(data.get(key))]


def _steps(value) -> list[str]:
    if isinstance(value, str):
        return [clean_step(row) for row in _plain(value).splitlines() if clean_step(row)]
    if isinstance(value, dict):
        inner = value.get("itemListElement") or value.get("steps")
        if inner:
            return _steps(inner)
        return _steps(str(value.get("text") or value.get("name") or ""))
    return [step for part in value or [] for step in _steps(part)]


def clean_step(text: str) -> str:
    """Without the number, bullet or box in front of it; '' for a bare 'Step 2'."""
    text = re.sub(r"^[\s▢□•*\-–]+", "", text).strip()
    text = re.sub(r"(?i)^(step|adım|schritt|étape|etape|paso)\s*\d+\s*[.:)\-]?\s*", "", text)
    text = re.sub(r"^\d+\s*[.)]\s*", "", text)
    return "" if text.isdigit() else text


def _minutes(value) -> int:
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:[\d.]+S)?)?", _plain(value).upper())
    return sum(int(match[n] or 0) * size for n, size in ((1, 1440), (2, 60), (3, 1))) if match else 0


def _picture(value) -> str:
    if isinstance(value, list):
        return next(filter(None, map(_picture, value)), "")
    if isinstance(value, dict):
        return _picture(value.get("url") or value.get("contentUrl"))
    return str(value or "").strip()


def _facts(data) -> list[float]:
    if not isinstance(data, dict):
        return []
    values = []
    for key in ("calories", "proteinContent", "carbohydrateContent", "fatContent"):
        match = re.search(r"\d+(?:[.,]\d+)?", str(data.get(key) or ""))
        if not match:
            return []
        values.append(float(match[0].replace(",", ".")))
    return values if values[0] else []


def from_page(text: str, address: str = "") -> Found:
    page = _Page()
    page.feed(text)
    page.close()
    found: list[dict] = []
    for script in page.scripts:
        script = script.strip().removeprefix("<![CDATA[").removesuffix("]]>").strip().rstrip(";")
        try:
            found += _recipes(json.loads(script, strict=False))
        except (ValueError, RecursionError):
            continue
    p = page.props
    if p.get("recipeIngredient") or p.get("ingredients"):
        found.append({"name": p.get("name"), "description": p.get("description"),
                      "recipeIngredient": p.get("recipeIngredient") or p.get("ingredients"),
                      "recipeInstructions": p.get("recipeInstructions"), "image": p.get("image"),
                      "prepTime": p.get("prepTime"), "cookTime": p.get("cookTime"), "recipeYield": p.get("recipeYield")})
    for data in found:
        ingredients = data.get("recipeIngredient") or data.get("ingredients") or []
        if isinstance(ingredients, str):
            ingredients = _plain(ingredients).splitlines()
        rows = [re.sub(r"\(\((.*?)\)\)", r"(\1)", " ".join(_plain(row).split())) for row in ingredients]
        steps = _steps(data.get("recipeInstructions"))
        name = " ".join(_plain(data.get("name")).split())
        if not name or not (any(rows) or steps):
            continue
        prep, cook = _minutes(data.get("prepTime")), _minutes(data.get("cookTime"))
        if not prep and not cook:
            cook = _minutes(data.get("totalTime"))
        people = re.search(r"\d+", " ".join(map(str, data["recipeYield"])) if isinstance(data.get("recipeYield"), list)
                           else str(data.get("recipeYield") or ""))
        description = " ".join(_plain(data.get("description")).split())
        picture = _picture(data.get("image"))
        return Found(Recipe(
            name[:200], description if len(description) <= 300 else description[:297].rsplit(" ", 1)[0] + "…",
            "\n".join(filter(None, rows)), "\n".join(steps), facts=_facts(data.get("nutrition")),
            source=page.site or urlsplit(address).netloc.removeprefix("www."), link=address,
            prep=f"{prep} min" if prep else "", cook=f"{cook} min" if cook else "",
            servings=min(100, max(1, int(people[0][:4]))) if people else 4), urljoin(address, picture) if picture else "")
    raise NoRecipe


# pasted text
_INGREDIENTS = {"malzemeler", "malzeme", "icindekiler", "gerekli malzemeler", "ingredients", "what you need", "zutaten",
                "ingredientes", "les ingredients"}
_DIRECTIONS = {"yapilisi", "hazirlanisi", "tarif", "yapimi", "directions", "instructions", "method", "steps",
               "preparation", "zubereitung", "anleitung", "preparacion", "elaboracion", "etapes", "instrucciones"}
_NOTES = {"not", "notlar", "puf noktasi", "puf noktalari", "note", "notes", "tips", "notizen", "tipps", "notas"}


def _heading(row: str) -> str:
    plain = re.sub(r"\(.*?\)", "", fold(row)).strip(" :*#-–\t").strip()
    for name, words in (("ingredients", _INGREDIENTS), ("directions", _DIRECTIONS), ("notes", _NOTES)):
        if plain in words:
            return name
    return ""


def from_text(text: str) -> Recipe:
    """The first line is the name. Headings are used when there are some; without them, short lines that start
    with an amount are ingredients and the rest is what to do."""
    rows = [row.strip() for row in text.replace("\r", "").splitlines()]
    rows = [row for row in rows if row]
    if not rows:
        raise NoRecipe
    recipe = Recipe("")
    if not _heading(rows[0]):
        recipe.name = rows.pop(0).strip("#* ")[:200]
    parts: dict[str, list[str]] = {"": [], "ingredients": [], "directions": [], "notes": []}
    now = ""
    for row in rows:
        heading = _heading(row)
        now = heading or now
        if not heading:
            parts[now].append(row)
    if not parts["ingredients"] and not parts["directions"]:
        for row in parts[""]:
            bare = re.sub(r"^[•*\-–▢]\s*", "", row)
            listed = len(bare) < 60 and (re.match(r"[\d½⅓⅔¼¾⅛]+(?![.)]\s)", bare) or bare != row)
            parts["ingredients" if listed else "directions"].append(row)
    else:
        for row in parts[""]:
            people = re.search(r"(?i)(\d+)\s*(kişilik|porsiyon|servings|portionen|personen|personnes|porciones)", row) \
                or re.search(r"(?i)(?:serves|yields?)\s*:?\s*(\d+)", row)
            if people:
                recipe.servings = max(1, min(100, int(people[1][:4])))
            elif not recipe.description:
                recipe.description = row
    recipe.ingredients = "\n".join(re.sub(r"^[•*\-–▢]\s*", "", row) for row in parts["ingredients"])
    recipe.directions = "\n".join(filter(None, map(clean_step, parts["directions"])))
    recipe.notes = "\n".join(parts["notes"])
    if not recipe.ingredients and not recipe.directions:
        raise NoRecipe
    return recipe
