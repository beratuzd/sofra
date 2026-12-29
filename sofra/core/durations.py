"""Times written inside a sentence, such as '1 saat 20 dakika' or '10-12 minutes'."""
from __future__ import annotations

import re

_H = r"(?:saat|sa\.?|hours?|hrs?|h|stunden?|std\.?|heures?|horas?)"
_M = r"(?:dakika|dk\.?|minutes?|mins?\.?|minuten?|min\.?|minutos?|mn)"
_S = r"(?:saniye|sn\.?|seconds?|secs?\.?|sekunden?|sek\.?|secondes?|segundos?)"
_N = r"(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|to|ila|bis|à|a)\s*(\d+(?:[.,]\d+)?))?"
# Turkish endings: "20 dakikada", "10 dakikalık"
_END = r"(?:ya|ye|da|de|dan|den|l[ıi]k|n[ıi]n|kadar)?(?![^\W\d_])"
_ONE = re.compile(rf"{_N}\s*(?:({_H})|({_M})|({_S})){_END}", re.I)
_HALF = re.compile(r"\b(yarım saat|half an hour|halbe stunde|demi-heure|media hora)", re.I)


def find(text: str) -> list[tuple[int, int, int]]:
    """(start, end, seconds) for each time; '1 hr 15 min' counts as one, a range by its longer end."""
    found: list[tuple[int, int, int]] = []
    for match in _ONE.finditer(text):
        value = float((match[2] or match[1]).replace(",", "."))
        size = 3600 if match[3] else 60 if match[4] else 1
        seconds = int(value * size)
        if found and size < 3600 and re.fullmatch(r"\s*(?:ve|and|und|et|y|,)?\s*", text[found[-1][1]:match.start()]):
            start, _, before = found[-1]
            if before % 3600 == 0 or size == 1:
                found[-1] = (start, match.end(), before + seconds)
                continue
        found.append((match.start(), match.end(), seconds))
    found += [(m.start(), m.end(), 1800) for m in _HALF.finditer(text)]
    return sorted(f for f in found if 0 < f[2] <= 48 * 3600)


def minutes(text: str) -> int:
    """Total minutes in a field such as 'Hazırlama: 20 dk'; a bare number means minutes."""
    if text.strip().isdigit():
        return int(text)
    return sum(seconds for _, _, seconds in find(text)) // 60


def clock(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60:02}:{rest % 60:02}"
