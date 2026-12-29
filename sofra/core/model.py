"""What Sofra remembers."""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field, fields
from datetime import date

SLOTS = ("breakfast", "lunch", "dinner", "snack")
DIFFICULTIES = ("", "easy", "medium", "hard")


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class Record:
    @classmethod
    def load(cls, data: dict):
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def dump(self) -> dict:
        return asdict(self)


@dataclass
class Category(Record):
    name: str
    parent: str = ""
    id: str = field(default_factory=new_id)


@dataclass
class Recipe(Record):
    name: str
    description: str = ""
    ingredients: str = ""  # one per line; a line ending in ':' is a heading
    directions: str = ""  # one step per line
    notes: str = ""
    nutrition: str = ""
    source: str = ""
    link: str = ""
    prep: str = ""
    cook: str = ""
    servings: int = 4
    difficulty: str = ""
    rating: int = 0
    favorite: bool = False
    pinned: bool = False
    categories: list[str] = field(default_factory=list)
    photo: str = ""  # a file name in the photos folder
    added: str = field(default_factory=lambda: date.today().isoformat())
    id: str = field(default_factory=new_id)

    @property
    def steps(self) -> list[str]:
        return [row.strip() for row in self.directions.splitlines() if row.strip()]

    @property
    def minutes(self) -> int:
        from .durations import minutes
        return minutes(self.prep) + minutes(self.cook)


@dataclass
class Meal(Record):
    day: str  # YYYY-MM-DD
    slot: str = "dinner"
    recipe: str = ""  # recipe id, or empty for a plain title
    title: str = ""
    id: str = field(default_factory=new_id)


@dataclass
class MenuDish(Record):
    offset: int  # days after the day the menu starts
    slot: str
    recipe: str = ""
    title: str = ""


@dataclass
class Menu(Record):
    name: str
    dishes: list[MenuDish] = field(default_factory=list)
    id: str = field(default_factory=new_id)

    @classmethod
    def load(cls, data: dict):
        return cls(data["name"], [MenuDish.load(d) for d in data.get("dishes", [])], data["id"])


@dataclass
class Item(Record):
    """Something to buy. The amount is written text such as '2 kg'."""
    name: str
    amount: str = ""
    aisle: str = "other"
    recipe: str = ""
    done: bool = False
    id: str = field(default_factory=new_id)


@dataclass
class ShopList(Record):
    name: str
    items: list[Item] = field(default_factory=list)
    id: str = field(default_factory=new_id)

    @classmethod
    def load(cls, data: dict):
        return cls(data["name"], [Item.load(i) for i in data.get("items", [])], data["id"])
