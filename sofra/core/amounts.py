"""Ingredient lines: reading, scaling, converting and adding them up."""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from fractions import Fraction

from .text import fold

# unit key -> (kind, size in the base unit of that kind: g or ml)
UNITS = {
    "g": ("mass", 1), "kg": ("mass", 1000), "oz": ("mass", 28.35), "lb": ("mass", 453.6),
    "ml": ("volume", 1), "l": ("volume", 1000), "tsp": ("volume", 5), "tbsp": ("volume", 15),
    "cup": ("volume", 240), "floz": ("volume", 29.57), "pint": ("volume", 473), "quart": ("volume", 946),
    "glass": ("volume", 200), "teaglass": ("volume", 100), "dessertspoon": ("volume", 10),
    "clove": ("clove", 1), "bunch": ("bunch", 1), "pinch": ("pinch", 1), "piece": ("count", 1),
    "can": ("can", 1), "pack": ("pack", 1), "slice": ("slice", 1),
}
METRIC = {"g", "kg", "ml", "l"}
US = {"oz", "lb", "tsp", "tbsp", "cup", "floz", "pint", "quart"}
SPOONS = {"tsp", "tbsp", "dessertspoon"}  # used by cooks everywhere, so never converted

# folded spellings: single words first, then expressions after each |
_SPELLINGS = {
    "g": "g gr gram grams gramm gramme grammes gramo gramos",
    "kg": "kg kilo kilos kilogram kilograms kilogramm",
    "oz": "oz ounce ounces unze unzen once onces onza onzas",
    "lb": "lb lbs pound pounds pfund livre livres libra libras",
    "ml": "ml mililitre mililitro mililitros milliliter milliliters millilitre millilitres",
    "l": "l lt litre litres liter liters litro litros",
    "tsp": "tsp teaspoon teaspoons tl teeloffel cac cucharadita cucharaditas cdta"
           "|cay kasigi|cuillere a cafe|cuilleres a cafe",
    "tbsp": "tbsp tablespoon tablespoons el essloffel cas cucharada cucharadas cda"
            "|yemek kasigi|corba kasigi|cuillere a soupe|cuilleres a soupe",
    "dessertspoon": "|tatli kasigi",
    "cup": "cup cups kupa tasse tassen tasses taza tazas",
    "glass": "bardak|su bardagi",
    "teaglass": "|cay bardagi",
    "floz": "|fl oz|fluid ounce|fluid ounces",
    "pint": "pint pints", "quart": "quart quarts",
    "clove": "clove cloves dis zehe zehen gousse gousses diente dientes",
    "bunch": "bunch bunches demet bund botte bottes bouquet manojo manojos",
    "pinch": "pinch pinches tutam prise prisen pincee pincees pizca pizcas",
    "piece": "piece pieces adet tane stuck stucke pieza piezas unidad unidades",
    "can": "can cans tin tins kutu konserve dose dosen boite boites lata latas",
    "pack": "pack packs package packages packet packets paket pakete packung paquet paquets paquete paquetes",
    "slice": "slice slices dilim scheibe scheiben tranche tranches rebanada rebanadas",
}
_LOOKUP = {}
for _key, _text in _SPELLINGS.items():
    _single, *_phrases = _text.split("|")
    _LOOKUP.update(dict.fromkeys([*_single.split(), *_phrases], _key))
_BY_LENGTH = sorted(_LOOKUP, key=len, reverse=True)

_VULGAR = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅛": "1/8", "⅜": "3/8",
           "⅝": "5/8", "⅞": "7/8", "⅕": "1/5", "⅙": "1/6"}
_NUMBER = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?"
_LEAD = re.compile(rf"^\s*({_NUMBER})(?:\s*(?:-|–|to|ila|bis|à)\s*({_NUMBER}))?\s*")
_HALF = re.compile(r"^\s*(yarım|yarim|half an?|half|halbe[rs]?|une? demie?|demi|media|medio)\s+", re.I)


@dataclass(frozen=True)
class Line:
    """One ingredient. `unit_text` keeps the word the cook wrote."""
    name: str
    low: Fraction | None = None
    high: Fraction | None = None
    unit: str = ""
    unit_text: str = ""

    @property
    def is_heading(self) -> bool:
        return self.low is None and self.name.endswith(":")


def _number(text: str) -> Fraction:
    total = Fraction(0)
    for part in text.replace(",", ".").split():
        if "/" in part:
            top, bottom = part.split("/")
            total += Fraction(int(top), int(bottom) or 1)
        else:
            total += Fraction(part)
    return total


def parse(text: str) -> Line:
    text = re.sub(r"^\s*[-•*]\s+", "", text).strip()
    for sign, plain in _VULGAR.items():
        text = re.sub(rf"(\d?)\s*{sign}", lambda m, p=plain: f"{m[1]} {p}" if m[1] else p, text)
    low = high = None
    if half := _HALF.match(text):
        low, rest = Fraction(1, 2), text[half.end():]
    elif lead := _LEAD.match(text):
        low, rest = _number(lead[1]), text[lead.end():]
        high = _number(lead[2]) if lead[2] else None
        if rest.lower().startswith("buçuk "):
            low, rest = low + Fraction(1, 2), rest[6:]
    else:
        return Line(text)
    folded = fold(rest)
    if len(folded) == len(rest):  # folding kept the positions, so the unit can be cut out of `rest`
        for name in _BY_LENGTH:
            end = len(name)
            if folded.startswith(name) and not folded[end:end + 1].isalpha():
                tail = re.sub(r"^\.?\s*(?:(?:of|de|d'|di)\b\s*)?", "", rest[end:]).strip()
                if tail:
                    return Line(tail, low, high, _LOOKUP[name], rest[:end])
                break
    return Line(rest.strip(), low, high)


def parse_all(text: str) -> list[Line]:
    return [parse(row) for row in text.splitlines() if row.strip()]


def scale(line: Line, factor: float | Fraction) -> Line:
    if line.low is None or factor == 1:
        return line
    factor = Fraction(factor).limit_denominator(1000)
    return replace(line, low=line.low * factor, high=line.high * factor if line.high else None)


def _in_unit(line: Line, unit: str) -> Line:
    ratio = Fraction(UNITS[line.unit][1] / UNITS[unit][1]).limit_denominator(100000)
    return replace(line, low=line.low * ratio, high=line.high * ratio if line.high else None,
                   unit=unit, unit_text="")


def tidy(line: Line) -> Line:
    """1500 g reads better as 1.5 kg, and 0.25 kg as 250 g."""
    if line.low is None or line.unit not in METRIC:
        return line
    small, big = ("g", "kg") if line.unit in ("g", "kg") else ("ml", "l")
    base = line.low * UNITS[line.unit][1]
    want = big if base >= 1000 else small
    return line if want == line.unit else _in_unit(line, want)


def convert(line: Line, system: str) -> Line:
    """Change to 'metric' or 'us'; anything else, and counted things, stay as written."""
    if line.low is None or line.unit not in UNITS or line.unit in SPOONS:
        return line
    kind, size = UNITS[line.unit]
    base = float(line.low) * size
    if system == "metric" and line.unit in US:
        return tidy(_in_unit(line, "g" if kind == "mass" else "ml"))
    if system == "us" and line.unit not in US:
        if kind == "mass":
            return _in_unit(line, "lb" if base >= 453 else "oz")
        if kind == "volume":
            return _in_unit(line, "cup" if base >= 59 else "tbsp" if base >= 14 else "tsp")
    return line


_NICE = {Fraction(1, 8): "⅛", Fraction(1, 4): "¼", Fraction(1, 3): "⅓", Fraction(3, 8): "⅜",
         Fraction(1, 2): "½", Fraction(5, 8): "⅝", Fraction(2, 3): "⅔", Fraction(3, 4): "¾",
         Fraction(7, 8): "⅞"}


def format_number(value: Fraction, unit: str = "", comma: bool = False) -> str:
    if unit in METRIC:
        number = float(value)
        text = f"{number:.0f}" if number >= 10 and unit in ("g", "ml") else f"{number:.2f}".rstrip("0").rstrip(".")
        if text == "0":
            text = f"{number:.2g}"
        return text.replace(".", ",") if comma else text
    whole, part = divmod(value, 1)
    near = min([Fraction(0), *_NICE, Fraction(1)], key=lambda f: abs(f - part))
    if near == 1:
        whole, near = whole + 1, Fraction(0)
    if whole == 0 and near == 0:
        near = Fraction(1, 8)
    return f"{int(whole) if whole else ''}{' ' if whole and near else ''}{_NICE.get(near, '')}"


def format_amount(line: Line, unit_name=lambda key: key, comma: bool = False) -> str:
    if line.low is None:
        return ""
    number = format_number(line.low, line.unit, comma)
    if line.high:
        number += "–" + format_number(line.high, line.unit, comma)
    unit = line.unit_text or (unit_name(line.unit) if line.unit else "")
    return f"{number} {unit}".strip()


def format_line(line: Line, unit_name=lambda key: key, comma: bool = False) -> str:
    return f"{format_amount(line, unit_name, comma)} {line.name}".strip()


def bare_name(name: str) -> str:
    """The thing to buy: 'onion, finely diced (large)' -> 'onion'."""
    return re.sub(r"\s*\(.*?\)", "", name).split(",")[0].strip() or name.strip()


def combine(lines: list[Line]) -> list[Line]:
    """Add up lines that name the same thing in units of the same kind."""
    result: list[Line] = []
    for line in lines:
        line = replace(line, name=bare_name(line.name))
        if line.high:
            line = replace(line, low=line.high, high=None)
        for index, seen in enumerate(result):
            if fold(seen.name) != fold(line.name):
                continue
            if line.low is None or seen.low is None:
                if line.low is None and seen.low is None:
                    break
                continue
            kind = UNITS.get(line.unit, ("count", 1))[0]
            if kind != UNITS.get(seen.unit, ("count", 1))[0]:
                continue
            if line.unit == seen.unit:
                total = replace(seen, low=seen.low + line.low)
            else:
                same = line if not line.unit or not seen.unit else _in_unit(line, seen.unit)
                total = replace(seen, low=seen.low + same.low)
            result[index] = tidy(total)
            break
        else:
            result.append(line)
    return result


_OVEN = re.compile(r"(\d{2,3})(\s*(?:-|–)\s*(\d{2,3}))?\s*(?:°\s*([CF])?|º\s*([CF])?|derece|degrees?\s*([CF])?)"
                   r"(?![A-Za-z])", re.I)


def convert_oven(text: str, system: str) -> str:
    """'425°F' <-> '220°C' inside a direction."""
    want = {"metric": "C", "us": "F"}.get(system)
    if not want:
        return text

    def swap(match: re.Match) -> str:
        first = int(match[1])
        have = (match[4] or match[5] or match[6] or ("F" if first > 260 else "C")).upper()
        if have == want:
            return match[0]

        def turn(value: int) -> int:
            exact = (value - 32) * 5 / 9 if want == "C" else value * 9 / 5 + 32
            return int(round(exact / 5) * 5)
        second = f"–{turn(int(match[3]))}" if match[3] else ""
        return f"{turn(first)}{second}°{want}"
    return _OVEN.sub(swap, text)
