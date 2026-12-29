"""Pictures drawn by the app: menu icons, and a plate for each recipe in the colors of its ingredients."""
from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from ..core.model import Recipe
from ..core.text import words

# lines on a 24 x 24 grid: "l" polyline, "o" ellipse box, "p" filled polygon, "d" filled dot
_ICONS = {
    "recipes": [("l", 5, 4, 19, 4, 19, 20, 5, 20, 5, 4), ("l", 9, 4, 9, 20), ("l", 12, 9, 16, 9), ("l", 12, 13, 16, 13)],
    "plan": [("l", 4, 6, 20, 6, 20, 20, 4, 20, 4, 6), ("l", 4, 10.5, 20, 10.5), ("l", 8, 3.5, 8, 7.5),
             ("l", 16, 3.5, 16, 7.5), ("d", 9, 15, 1.3), ("d", 15, 15, 1.3)],
    "market": [("l", 4, 9, 20, 9, 18, 20, 6, 20, 4, 9), ("l", 8, 9, 11, 4), ("l", 16, 9, 13, 4), ("l", 10, 13, 10, 16),
               ("l", 14, 13, 14, 16)],
    "timer": [("o", 5, 6, 19, 20), ("l", 12, 9.5, 12, 13, 14.5, 14.5), ("l", 9.5, 3, 14.5, 3)],
    "settings": [("l", 4, 8, 20, 8), ("l", 4, 16, 20, 16), ("D", 9, 8, 2.8), ("D", 15, 16, 2.8)],
    "plus": [("l", 12, 5, 12, 19), ("l", 5, 12, 19, 12)],
    "back": [("l", 14.5, 5, 7.5, 12, 14.5, 19)],
    "next": [("l", 9.5, 5, 16.5, 12, 9.5, 19)],
    "close": [("l", 6, 6, 18, 18), ("l", 18, 6, 6, 18)],
    "search": [("o", 4, 4, 16, 16), ("l", 14.5, 14.5, 20, 20)],
    "edit": [("l", 5, 19, 6, 15, 16, 5, 19, 8, 9, 18, 5, 19)],
    "delete": [("l", 5, 7, 19, 7), ("l", 7, 7, 8, 20, 16, 20, 17, 7), ("l", 9.5, 7, 9.5, 4, 14.5, 4, 14.5, 7)],
    "pin": [("l", 9, 4, 15, 4), ("l", 10, 4, 10, 10, 7, 14, 17, 14, 14, 10, 14, 4), ("l", 12, 14, 12, 20)],
    "more": [("d", 6, 12, 1.6), ("d", 12, 12, 1.6), ("d", 18, 12, 1.6)],
    "kitchen": [("l", 6, 3.5, 18, 3.5, 18, 20.5, 6, 20.5, 6, 3.5), ("l", 6, 10, 18, 10), ("l", 9, 6, 9, 7.5),
                ("l", 9, 12.5, 9, 15.5)],
    "budget": [("l", 4, 7, 20, 7, 20, 19, 4, 19, 4, 7), ("l", 4, 7, 16, 4, 16, 7), ("d", 16, 13, 1.5)],
    "food": [("l", 7.5, 3.5, 7.5, 20.5), ("l", 4.5, 3.5, 4.5, 9, 10.5, 9, 10.5, 3.5),
             ("l", 16, 20.5, 16, 3.5, 19.5, 8, 19.5, 13.5, 16, 13.5)],
    "wheel": [("o", 4, 4, 20, 20), ("l", 12, 4, 12, 20), ("l", 4, 12, 20, 12), ("l", 6.4, 6.4, 17.6, 17.6),
              ("l", 17.6, 6.4, 6.4, 17.6)],
    "swap": [("l", 4, 9, 19, 9, 15.5, 5.5), ("l", 20, 15, 5, 15, 8.5, 18.5)],
    "warning": [("l", 12, 4, 21, 20, 3, 20, 12, 4), ("l", 12, 10, 12, 14.5), ("d", 12, 17.2, 1.1)],
    "discover": [("o", 3.5, 3.5, 20.5, 20.5), ("l", 15.5, 8.5, 13.5, 13.5, 8.5, 15.5, 10.5, 10.5, 15.5, 8.5)],
    "chat": [("l", 4, 5, 20, 5, 20, 16.5, 11, 16.5, 7, 20, 7, 16.5, 4, 16.5, 4, 5), ("l", 8, 9, 16, 9), ("l", 8, 12.5, 13, 12.5)],
    "share": [("l", 12, 14, 12, 3.5), ("l", 8, 7.5, 12, 3.5, 16, 7.5), ("l", 8, 11, 5.5, 11, 5.5, 20.5, 18.5, 20.5, 18.5, 11, 16, 11)],
    "barcode": [("l", 4, 5, 4, 19), ("l", 7.5, 5, 7.5, 19), ("l", 12, 5, 12, 19), ("l", 15, 5, 15, 19), ("l", 20, 5, 20, 19)],
    "phone": [("l", 7, 3.5, 17, 3.5, 17, 20.5, 7, 20.5, 7, 3.5), ("d", 12, 17.5, 1)],
    "speaker": [("l", 4, 9.5, 7.5, 9.5, 12, 5.5, 12, 18.5, 7.5, 14.5, 4, 14.5, 4, 9.5), ("l", 15.5, 9, 16.6, 12, 15.5, 15),
                ("l", 18.5, 6.5, 20.3, 12, 18.5, 17.5)],
    "photo": [("l", 3.5, 7, 8, 7, 9.5, 4.5, 14.5, 4.5, 16, 7, 20.5, 7, 20.5, 19, 3.5, 19, 3.5, 7), ("o", 8.5, 9, 15.5, 16)],
    "pause": [("l", 9, 6, 9, 18), ("l", 15, 6, 15, 18)],
    "play": [("p", 8, 5, 19, 12, 8, 19)],
}


def _star(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
    return [(cx + math.sin(n * math.pi / 5) * (r if n % 2 == 0 else r * .45),
             cy - math.cos(n * math.pi / 5) * (r if n % 2 == 0 else r * .45)) for n in range(10)]


def _heart(cx: float, cy: float, s: float) -> list[tuple[float, float]]:
    rows = []
    for n in range(60):
        a = n * math.tau / 60
        rows.append((cx + s * 16 * math.sin(a) ** 3 / 17,
                     cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 17))
    return rows


@lru_cache(maxsize=256)
def icon(name: str, size: int, color: str, back: str = "") -> Image.Image:
    k = 4 * size / 24
    image = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    width = max(4, round(1.7 * k))
    if name in ("star", "star-off", "heart", "heart-off"):
        points = [(x * k, y * k) for x, y in (_star(12, 12.8, 9.5) if "star" in name else _heart(12, 11.5, 9))]
        if name.endswith("-off"):
            draw.line([*points, points[0], points[1]], fill=color, width=width, joint="curve")
        else:
            draw.polygon(points, fill=color)
    for kind, *numbers in _ICONS.get(name, ()):
        n = [v * k for v in numbers]
        if kind == "l":
            points = list(zip(n[::2], n[1::2]))
            draw.line(points, fill=color, width=width, joint="curve")
            for x, y in (points[0], points[-1]):
                draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=color)
        elif kind == "o":
            draw.ellipse(n, outline=color, width=width)
        elif kind == "p":
            draw.polygon(list(zip(n[::2], n[1::2])), fill=color)
        else:
            x, y, r = n
            draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
            if kind == "D":
                r -= width
                draw.ellipse((x - r, y - r, x + r, y + r), fill=back or (0, 0, 0, 0))
    return image.resize((size, size), Image.LANCZOS)


# what a plate is painted with; the first word that matches an ingredient wins
_FOOD = {
    "#D8452E": "domates salca kiremit tomato tomatoes tomaten tomates pul kirmizibiber paprika chili sucuk cilek strawberry",
    "#E58A2B": "mercimek havuc lentil lentils carrot carrots balkabagi pumpkin portakal orange linsen lentejas",
    "#F2C230": "yumurta misir egg eggs corn limon lemon peynir cheese kasar tereyagi butter makarna pasta banana muz",
    "#4F8B3B": "biber fasulye ispanak pepper peppers beans spinach maydanoz parsley kabak bezelye peas brokoli marul "
               "lettuce salatalik cucumber cucumbers asparagus dereotu nane mint basil avocado",
    "#C98B4A": "tavuk chicken kofte patates potato potatoes ekmek bread bulgur hindi turkey nohut chickpeas",
    "#8C4A2F": "et kiyma beef lamb kuzu dana kakao cocoa cikolata chocolate mantar mushroom mushrooms ceviz",
    "#F3E7CF": "sut pirinc yogurt milk rice cream krema un flour yoghurt karnabahar balik fish tahin nisasta",
    "#6B3A66": "patlican eggplant pancar beet kirmizilahana erik plum incir fig uzum grape",
    "#E9DCE8": "sogan onion onions sarimsak garlic",
}
_COLOR_OF = {word: color for color, text in _FOOD.items() for word in text.split()}
_BASES = ("#D8452E", "#E58A2B", "#C98B4A", "#4F8B3B", "#F3E7CF")


def food_colors(recipe: Recipe) -> list[str]:
    found: list[str] = []
    for source in (recipe.name, recipe.ingredients):
        for word in words(source):
            color = _COLOR_OF.get(word) or next((_COLOR_OF[word[:n]] for n in range(len(word) - 1, 4, -1)
                                                 if word[:n] in _COLOR_OF), None)
            if color and color not in found:
                found.append(color)
    if not found:
        found = [random.Random(recipe.id).choice(_BASES)]
    return found[:5]


def _shade(color: str, amount: float) -> tuple[int, int, int]:
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return tuple(round(c + ((255 - c) if amount > 0 else c) * amount) for c in rgb)


def plate(recipe: Recipe, size: int, rim: str) -> Image.Image:
    """Seen from above. The same recipe always gets the same plate."""
    k = 3
    s = size * k
    rng = random.Random(recipe.id)
    colors = food_colors(recipe)
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((s * .07, s * .1, s * .93, s * .96), fill=(20, 10, 25, 70))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(s * .02)))
    draw = ImageDraw.Draw(image)

    def ring(inset: float, fill) -> None:
        draw.ellipse((s * inset, s * inset, s * (1 - inset), s * (1 - inset)), fill=fill)
    ring(.06, rim)
    ring(.13, _shade(rim, -.07))
    ring(.145, rim)
    ring(.2, _shade(colors[0], -.14))
    ring(.21, colors[0])
    food = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    brush = ImageDraw.Draw(food)
    for color in (colors[1:] or [_shade_hex(colors[0], .35)]) * 2:
        for _ in range(rng.randint(3, 5)):
            angle, away = rng.random() * math.tau, rng.random() ** .6 * .24
            x, y = s * (.5 + math.cos(angle) * away), s * (.5 + math.sin(angle) * away)
            r = s * rng.uniform(.03, .062)
            kind = rng.randrange(3)
            if kind == 0:  # a round slice
                brush.ellipse((x - r, y - r, x + r, y + r), fill=color)
                brush.ellipse((x - r * .62, y - r * .62, x + r * .62, y + r * .62), fill=_shade(color, .22))
            elif kind == 1:  # a cube
                turn = rng.random() * math.pi
                brush.polygon([(x + r * math.cos(turn + n * math.pi / 2), y + r * math.sin(turn + n * math.pi / 2))
                               for n in range(4)], fill=color)
            else:  # a leaf or a strip
                turn = rng.random() * math.pi
                points = [(math.cos(a) * r * 1.5, math.sin(a) * r * .55) for a in
                          [n * math.tau / 24 for n in range(24)]]
                brush.polygon([(x + px * math.cos(turn) - py * math.sin(turn),
                                y + px * math.sin(turn) + py * math.cos(turn)) for px, py in points], fill=color)
    image.alpha_composite(food)
    return image.resize((size, size), Image.LANCZOS)


def _shade_hex(color: str, amount: float) -> str:
    return "#%02X%02X%02X" % _shade(color, amount)


def cover(recipe: Recipe, photos: Path, width: int, height: int, back: str, rim: str) -> Image.Image:
    """The photo of a recipe cut to size, or its plate on a plain ground."""
    if recipe.photo:
        try:
            with Image.open(photos / recipe.photo) as photo:
                photo.draft("RGB", (width * 2, height * 2))
                return ImageOps.fit(photo.convert("RGB"), (width, height), Image.LANCZOS)
        except (OSError, ValueError):
            pass
    image = Image.new("RGBA", (width, height), back)
    side = round(min(width, height) * .92)
    image.alpha_composite(plate(recipe, side, rim), ((width - side) // 2, (height - side) // 2))
    return image.convert("RGB")


def round_corners(image: Image.Image, radius: int, corners=(True, True, True, True)) -> Image.Image:
    k = 4
    mask = Image.new("L", (image.width * k, image.height * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), radius * k, fill=255,
                                           corners=corners)
    image = image.convert("RGBA")
    image.putalpha(mask.resize(image.size, Image.LANCZOS))
    return image
