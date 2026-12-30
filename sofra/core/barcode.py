"""EAN-13 and EAN-8 barcodes: reading them from a photo, and the name of the product."""
from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from . import net

if TYPE_CHECKING:
    from PIL import Image

PRODUCT = "https://world.openfoodfacts.org/api/v2/product/{}?fields=product_name,product_name_tr,brands,quantity"
_LEFT = ("0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011")
_FIRST = ("LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL")


def _widths(bits: str) -> tuple[int, ...]:
    rows, last = [], ""
    for bit in bits:
        if bit == last:
            rows[-1] += 1
        else:
            rows.append(1)
        last = bit
    return tuple(rows)


# the widths of the four stripes of a digit: L starts with a gap; G is L read backwards; R has the widths of L
_CODES = {**{("L", _widths(bits)): n for n, bits in enumerate(_LEFT)},
          **{("G", _widths(bits)[::-1]): n for n, bits in enumerate(_LEFT)}}


def is_valid(code: str) -> bool:
    if not (code.isdigit() and code.isascii() and len(code) in (8, 13)):
        return False
    return sum(int(d) * (3 if n % 2 else 1) for n, d in enumerate(reversed(code))) % 10 == 0


def _digit(runs: list[int], sets: str) -> tuple[str, int] | None:
    total, best, choice = sum(runs), 1.3, None
    for (kind, widths), number in _CODES.items():
        if kind in sets:
            off = sum(abs(run * 7 / total - width) for run, width in zip(runs, widths))
            if off < best:
                best, choice = off, (kind, number)
    return choice


def _read_runs(runs: list[int], start: int, half: int) -> str:
    """Try to read a code whose first bar is at `start`; half is the number of digits on each side."""
    need = 3 + half * 4 + 5 + half * 4 + 3
    part = runs[start:start + need]
    if len(part) < need:
        return ""
    guard = part[:3]
    unit = sum(part) / (half * 14 + 11)
    if any(not .4 * unit < run < 1.9 * unit for run in (*guard, *part[-3:])):
        return ""
    kinds, digits = "", ""
    for n in range(half * 2):
        at = 3 + n * 4 + (5 if n >= half else 0)
        found = _digit(part[at:at + 4], "L" if n >= half or half == 4 else "LG")
        if not found:
            return ""
        if n < half:
            kinds += found[0]
        digits += str(found[1])
    if half == 6:
        if kinds not in _FIRST:
            return ""
        digits = str(_FIRST.index(kinds)) + digits
    return digits if is_valid(digits) else ""


def _read_row(values: list[int]) -> str:
    low, high = min(values), max(values)
    if high - low < 40:
        return ""
    # a threshold that follows the light: the middle of the neighborhood
    size = max(12, len(values) // 12)
    dark = []
    for n in range(0, len(values), size // 2 or 1):
        around = values[max(0, n - size):n + size + size // 2]
        a, b = min(around), max(around)
        middle = (a + b) / 2 if b - a > (high - low) * .3 else (low + high) / 2
        dark += [v < middle for v in values[n:n + (size // 2 or 1)]]
    runs, colors = [], []
    for value in dark:
        if colors and colors[-1] == value:
            runs[-1] += 1
        else:
            runs.append(1)
            colors.append(value)
    for start, color in enumerate(colors):
        if color:
            for half in (6, 4):
                code = _read_runs(runs, start, half)
                if code:
                    return code
    return ""


def read(source) -> str:
    """The number in a picture (a path, a file or a PIL image), or ''."""
    from PIL import Image, ImageOps
    image = source if isinstance(source, Image.Image) else Image.open(source)
    image = ImageOps.exif_transpose(image).convert("L")
    image.thumbnail((1800, 1800))
    if image.width < 700:
        image = image.resize((image.width * 3, image.height * 3), Image.BICUBIC)
    votes: Counter[str] = Counter()
    for angle in (0, 90, 5, -5, 10, -10, 85, 95, 45, -45):
        turned = image.rotate(angle, expand=True, fillcolor=255, resample=Image.BICUBIC) if angle else image
        strip = 5
        for n in range(1, 40):
            y = turned.height * n // 40
            band = turned.crop((0, y, turned.width, min(turned.height, y + strip))).resize((turned.width, 1), Image.BOX)
            row = list(band.tobytes())
            code = _read_row(row) or _read_row(row[::-1])
            if code:
                votes[code] += 1
        if votes and votes.most_common(1)[0][1] >= 2:
            break
    if not votes:
        return ""
    code, count = votes.most_common(1)[0]
    return code if count >= 2 or len(code) == 13 else ""


def product(code: str) -> str:
    """The name in Open Food Facts, or ''. Only the number is sent."""
    try:
        data = net.fetch(PRODUCT.format(code)).json()
    except net.NetError as problem:
        if problem.status == 404:
            return ""
        raise
    row = data.get("product") if isinstance(data, dict) and data.get("status") else None
    if not isinstance(row, dict):
        return ""
    return " ".join(str(row.get("product_name_tr") or row.get("product_name") or "").split())[:80]
