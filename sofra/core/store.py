"""Keeps everything in one JSON file, plus a folder of photos."""
from __future__ import annotations

import json
import os
import re
import shutil
import zipfile
from datetime import date
from pathlib import Path

from .model import Category, Eaten, Expense, Meal, Menu, Recipe, ShopList, Stock, new_id
from .text import fold

KINDS = {"recipes": Recipe, "categories": Category, "meals": Meal, "menus": Menu, "lists": ShopList,
         "pantry": Stock, "expenses": Expense, "eaten": Eaten}


def default_folder() -> Path:
    return Path(os.environ.get("SOFRA_DATA") or Path.home() / ".sofra-defter")


class Store:
    def __init__(self, folder: str | Path | None = None):
        self.folder = Path(folder or default_folder())
        self.photos = self.folder / "photos"
        self.photos.mkdir(parents=True, exist_ok=True)
        self.file = self.folder / "sofra.json"
        self.settings: dict = {}
        self.recipes: dict[str, Recipe] = {}
        self.categories: dict[str, Category] = {}
        self.meals: dict[str, Meal] = {}
        self.menus: dict[str, Menu] = {}
        self.lists: dict[str, ShopList] = {}
        self.pantry: dict[str, Stock] = {}
        self.expenses: dict[str, Expense] = {}
        self.eaten: dict[str, Eaten] = {}
        self.is_new = not self.file.exists()
        self.recovered = False
        self._read()

    # reading and writing
    def _read(self) -> None:
        for path in (self.file, self.file.with_suffix(".bak")):
            if not path.exists():
                continue
            try:
                self._fill(json.loads(path.read_text("utf-8")))
            except (ValueError, KeyError, TypeError, AttributeError):
                shutil.copy2(path, path.with_name(f"{path.name}.broken"))
                self.recovered = True
                continue
            return

    def _fill(self, data: dict) -> None:
        loaded = {name: {row["id"]: kind.load(row) for row in data.get(name, [])} for name, kind in KINDS.items()}
        self.settings = dict(data.get("settings", {}))
        for name, rows in loaded.items():
            setattr(self, name, rows)

    def save(self) -> None:
        data = {"version": 1, "settings": self.settings,
                **{name: [row.dump() for row in getattr(self, name).values()] for name in KINDS}}
        fresh = self.file.with_suffix(".new")
        fresh.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        if self.file.exists():
            shutil.copy2(self.file, self.file.with_suffix(".bak"))
        os.replace(fresh, self.file)

    def put(self, row):
        """Add or change a record of any kind."""
        name = next(n for n, kind in KINDS.items() if isinstance(row, kind))
        getattr(self, name)[row.id] = row
        self.save()
        return row

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value) -> None:
        self.settings[key] = value
        self.save()

    # API keys live in a file of their own, which no backup or recipe file contains
    @property
    def _secrets(self) -> Path:
        return self.folder / "secrets.json"

    def secret(self, name: str) -> str:
        try:
            return str(json.loads(self._secrets.read_text("utf-8")).get(name, ""))
        except (OSError, ValueError, AttributeError):
            return ""

    def set_secret(self, name: str, value: str) -> None:
        try:
            data = dict(json.loads(self._secrets.read_text("utf-8")))
        except (OSError, ValueError, TypeError):
            data = {}
        data[name] = value
        fresh = self._secrets.with_suffix(".new")
        fresh.unlink(missing_ok=True)
        with os.fdopen(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
            json.dump({k: v for k, v in data.items() if v}, file)
        os.replace(fresh, self._secrets)

    # recipes
    def delete_recipe(self, recipe: Recipe) -> None:
        """Planned meals and menus keep the name, so past weeks stay readable."""
        self.recipes.pop(recipe.id, None)
        for dish in [*self.meals.values(), *(d for m in self.menus.values() for d in m.dishes)]:
            if dish.recipe == recipe.id:
                dish.recipe, dish.title = "", dish.title or recipe.name
        if recipe.photo:
            (self.photos / recipe.photo).unlink(missing_ok=True)
        self.save()

    def set_photo(self, recipe: Recipe, source: str | Path | None) -> None:
        """Copy a picture in at a sensible size; None removes it."""
        old, recipe.photo = recipe.photo, ""
        if source:
            from PIL import Image, ImageOps
            with Image.open(source) as image:
                image = ImageOps.exif_transpose(image).convert("RGB")
                image.thumbnail((1600, 1600))
                recipe.photo = f"{recipe.id}-{new_id()[:4]}.jpg"
                image.save(self.photos / recipe.photo, quality=88)
        if old:
            (self.photos / old).unlink(missing_ok=True)

    def search(self, query: str = "", scope: str = "all", category: str = "", rating: int = 0,
               only: str = "", sort: str = "name") -> list[Recipe]:
        wanted = fold(query).split()
        family = self.family(category) if category else set()

        def text(r: Recipe) -> str:
            if scope == "name":
                return r.name
            if scope == "ingredients":
                return r.ingredients
            names = " ".join(self.categories[c].name for c in r.categories if c in self.categories)
            return " ".join((r.name, r.description, r.ingredients, r.directions, r.notes, r.source, names))
        rows = [r for r in self.recipes.values()
                if (not category or family & set(r.categories)) and r.rating >= rating
                and (only != "favorite" or r.favorite) and all(w in fold(text(r)) for w in wanted)]
        rows.sort(key=lambda r: fold(r.name))
        if sort == "rating":
            rows.sort(key=lambda r: -r.rating)
        elif sort == "date":
            rows.sort(key=lambda r: r.added, reverse=True)
        elif sort == "time":
            rows.sort(key=lambda r: r.minutes or 10**6)
        rows.sort(key=lambda r: not r.pinned)
        return rows

    # categories
    def children(self, parent: str = "") -> list[Category]:
        return sorted((c for c in self.categories.values() if c.parent == parent), key=lambda c: fold(c.name))

    def family(self, category: str) -> set[str]:
        """A category together with everything nested in it."""
        found = {category}
        for child in self.children(category):
            found |= self.family(child.id)
        return found

    def tree(self, parent: str = "", depth: int = 0) -> list[tuple[Category, int]]:
        rows = []
        for category in self.children(parent):
            rows += [(category, depth), *self.tree(category.id, depth + 1)]
        return rows

    def shelf(self, name: str) -> Category:
        """The category with this name, made when there is none."""
        for category in self.categories.values():
            if fold(category.name) == fold(name):
                return category
        return self.put(Category(name))

    def delete_category(self, category: Category) -> None:
        for child in self.children(category.id):
            child.parent = category.parent
        for recipe in self.recipes.values():
            recipe.categories = [c for c in recipe.categories if c != category.id]
        self.categories.pop(category.id, None)
        self.save()

    # backup
    def backup(self, target: str | Path) -> None:
        self.save()
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(self.file, "sofra.json")
            for photo in self.photos.iterdir():
                archive.write(photo, f"photos/{photo.name}")

    @property
    def backup_folder(self) -> Path:
        return Path(self.get("backup_folder") or self.folder / "backups")

    def daily_backup(self, today: date | None = None) -> Path | None:
        """At most one a day; the newest five are kept. Files with other names are never touched."""
        if not self.get("auto_backup", True):
            return None
        folder = self.backup_folder
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"sofra-{(today or date.today()).isoformat()}.zip"
        if target.exists():
            return None
        fresh = target.with_suffix(".part")
        self.backup(fresh)
        os.replace(fresh, target)
        old = sorted(p for p in folder.glob("sofra-*.zip") if re.fullmatch(r"sofra-\d{4}-\d\d-\d\d\.zip", p.name))
        for path in old[:-5]:
            path.unlink(missing_ok=True)
        return target

    def restore(self, source: str | Path) -> None:
        """Replace everything with a backup. The file is checked before anything changes."""
        with zipfile.ZipFile(source) as archive:
            data = json.loads(archive.read("sofra.json").decode("utf-8"))
            self._fill(data)
            for name in archive.namelist():
                photo = Path(name)
                if photo.parent.as_posix() == "photos" and photo.name:
                    (self.photos / photo.name).write_bytes(archive.read(name))
        self.save()
