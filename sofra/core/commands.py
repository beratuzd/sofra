"""Short typed requests in Turkish and English, understood without the internet."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

from ..i18n import t
from . import durations
from .actions import Actions, Mistake, Result
from .text import fold

_DAYS = (("pazartesi", "monday"), ("sali", "tuesday"), ("carsamba", "wednesday"), ("persembe", "thursday"),
         ("cuma", "friday"), ("cumartesi", "saturday"), ("pazar", "sunday"))
_DAY = re.compile(r"\b(?:(bugun|today)|(yarin|tomorrow)|(tonight|bu aksam)|(?:bu |this |next )?"
                  r"(pazartesi|sali|carsamba|persembe|cumartesi|cuma|pazar|monday|tuesday|wednesday|thursday|friday|"
                  r"saturday|sunday))(?:y[ae]|[ae]|s)?\b(?: gunu(?:ne)?)?")
_SLOT = re.compile(r"\b(?:(kahvalti\w*|breakfast|sabah\w*)|(ogle\w*|lunch)|(aksam\w*|dinner)|(ara ogun\w*|snack))\b")
_ADD = r"(?:ekle\w*|yaz\w*|koy\w*|at)"
_FILLER = re.compile(r"\b(?:lutfen|please|bana|show me|me|bir|the|a|an|tarif(?:i|ini|leri|lerini|ler)?|recipes?|yemek(?:leri)?|"
                     r"olan(?:lar)?|with|for|icin|some)\b")


def flat(text: str) -> str:
    """Like fold(), but every letter stays in its place, so positions fit the original text."""
    rows = []
    for char in text:
        plain = unicodedata.normalize("NFKD", {"ı": "i", "İ": "i", "I": "i"}.get(char, char))[0].lower()
        rows.append(plain if len(plain) == 1 else char)
    return "".join(rows)


def _cut(text: str, spans: list[tuple[int, int]]) -> str:
    """The text without those parts."""
    for start, end in sorted(spans, reverse=True):
        text = text[:start] + " " + text[end:]
    return " ".join(text.split()).strip(" ,.:!?'’")


def _items(text: str) -> list[str]:
    return [p.strip(" .'’") for p in re.split(r",(?!\d)|;|\s+(?:ve|and|ile)\s+", text) if p.strip(" .'’")]


def _when(plain: str) -> tuple[date, tuple[int, int]] | None:
    match = _DAY.search(plain)
    if not match:
        return None
    today = date.today()
    if match[1] or match[3]:
        return today, match.span()
    if match[2]:
        return today + timedelta(days=1), match.span()
    number = next(n for n, names in enumerate(_DAYS) if match[4] in names)
    return today + timedelta(days=(number - today.weekday() - 1) % 7 + 1), match.span()


def _slot(plain: str) -> tuple[str, list[tuple[int, int]]]:
    match = _SLOT.search(plain)
    if not match:
        return "dinner", []
    return ("breakfast", "lunch", "dinner", "snack")[next(n for n in range(4) if match[n + 1])], [match.span()]


def run(text: str, act: Actions) -> Result | None:
    """Carry out a request, or None when it is not one of the known kinds."""
    text = " ".join(text.replace("’", "'").split()).strip(" .!?")
    if not text:
        return None
    try:
        return _run(text, flat(text), act)
    except Mistake as problem:
        return Result(str(problem))


def _run(text: str, plain: str, act: Actions) -> Result | None:
    def has(pattern: str) -> re.Match | None:
        return re.search(pattern, plain)

    if has(r"^(yardim|help|neler yapabilirsin|what can you do|ornekler)$"):
        return Result(t("chat.examples"))

    # a timer
    if has(r"\b(sayac\w*|zamanlayici\w*|alarm\w*|timer|countdown)\b"):
        found = durations.find(text)
        if found:
            for_ = re.search(r"\bfor (?!\d)(.+)$", plain) or re.search(r"(\S.*?) icin\b", plain)
            name = text[for_.start(1):for_.end(1)] if for_ else ""
            return act.start_timer(sum(f[2] for f in found) / 60, name if not durations.find(name) else "")
        return Result(t("timer.bad"))

    # the shopping list
    match = has(r"\b(?:market |alisveris )?liste(?:ye|sine|me)\b")
    if match:
        verb = has(rf"\b{_ADD}$")
        if verb:
            return act.add_to_list(_items(_cut(text, [match.span(), verb.span()])))
    match = has(r"^(?:add|put) (.+?) (?:to|on) (?:the |my )?(?:shopping |grocery )?list$") or has(r"^buy (.+)$")
    if match:
        return act.add_to_list(_items(text[match.start(1):match.end(1)]))
    if has(r"\bliste(?:de|mde|sinde) ne\w* var\b|\bwhat'?s on (?:the|my) (?:shopping |grocery )?list\b|"
           r"^(?:market |alisveris )?liste(?:yi|sini|mi)? goster$|^show (?:the |my )?(?:shopping |grocery )?list$"):
        return act.see_list()

    # the pantry
    match = has(r"\b(?:buz)?dolab(?:a|ina|ima)\b|\bkiler(?:e|ime)\b")
    if match:
        verb = has(rf"\b{_ADD}$")
        if verb:
            return act.add_to_pantry(_items(_cut(text, [match.span(), verb.span()])))
    match = has(r"^(?:add|put) (.+?) (?:to|in|into) (?:the |my )?(?:pantry|fridge|cupboard|freezer)$") \
        or has(r"^evde (.+) var$")
    if match and not has(r"\bne(?:ler)? var$"):
        return act.add_to_pantry(_items(text[match.start(1):match.end(1)]))
    if has(r"\b(?:bitmek|bozulmak) uzere\b|\btarihi (?:yaklasan|gecen|gecmis)|\bson kullanma\b|\bexpir\w*|\buse up\b"):
        return act.see_pantry(soon=True)
    if has(r"\bne(?:ler)? pisirebilir\w*|\b(?:evdeki|elimdeki|dolaptaki)lerle\b|\bwhat can (?:i|we) (?:cook|make)\b"):
        return act.cookable()
    if has(r"\b(?:evde|dolapta|kilerde) ne(?:ler)? var\b|\bwhat'?s in (?:the|my) (?:fridge|pantry)\b|"
           r"\bwhat do (?:i|we) have\b"):
        return act.see_pantry()
    if has(r"\bsurpriz\b|\brastgele\b|\bne (?:yesek|yesem|pisirsem|pisirsek|yiyelim)\b|\bsurprise\b|\brandom\b|"
           r"\bwhat should (?:i|we) (?:eat|cook)\b"):
        return act.surprise()
    if has(r"\bbutce\w*\b|\bne kadar (?:harcadim|harcadik|kaldi)\b|\bbudget\b|\bhow much (?:did|have) (?:i|we)\b"):
        return act.money()

    # the plan
    when = _when(plain)
    if when:
        day, span = when
        verb = has(rf"\b(?:{_ADD}|planla\w*|yap\w*)$")
        slot, spans = _slot(_blank(plain, span))
        lead = has(r"^(?:add|plan|put|cook|make) ")
        if verb or lead:
            tail = [m.span() for m in re.finditer(r"\b(?:on|for|to|plana|plan'a)\b(?=\s|$)", plain)] if lead or verb else []
            name = _cut(text, [span, *spans, *tail, (verb or lead).span()])
            if not name:
                return None
            if has(r"\b(?:tonight|bu aksam)\b"):
                slot = "dinner"
            recipe = act.named(name)
            return act.plan(day.isoformat(), slot, recipe.id if recipe else "", "" if recipe else name)
        if has(r"\bne(?:ler)? var\b|\bne yiyoruz\b|\bwhat'?s (?:for|planned|on)\b|\bplan\w*\b"):
            return act.see_plan(day.isoformat(), day.isoformat())
    if has(r"\bbu hafta\b.*\bne(?:ler)?\b|\b(?:haftalik )?plan(?:i|imi)? goster\b|\bwhat'?s planned\b|\bshow (?:the |my )?"
           r"(?:meal )?plan\b"):
        return act.see_plan()

    # the diary
    match = has(r"^(?:(?:bugun|az once|ogle\w*|aksam\w*|sabah) )*(.+?) yedim$") or has(r"^i (?:just )?(?:ate|had) (.+)$")
    if match:
        name = text[match.start(1):match.end(1)]
        portions = re.match(r"(\d+(?:[.,]\d+)?)\s*(?:porsiyon|tabak|portions? of|servings? of|plates? of)?\s*", flat(name))
        amount = float(portions[1].replace(",", ".")) if portions else 1
        name = name[portions.end():] if portions else name
        recipe = act.named(name)
        return act.ate(recipe.name, amount) if recipe else Result(t("act.no.recipe", name=name))

    # recipes
    match = has(r"^(.+?)(?: tarif(?:i|ini))? ac$") or has(r"^open (?:the )?(.+?)(?: recipe)?$")
    if match:
        return act.open(text[match.start(1):match.end(1)])
    verb = has(r"\b(?:goster\w*|bul\w*|listele|oner\w*|ara)$") or has(r"^(?:show|find|search(?: for)?|suggest|list)\b")
    if verb:
        spans, minutes = [verb.span()], 0
        limit = has(r"(?:\b(?:en cok|en fazla|under|in|less than|max(?:imum)?|up to|within)\s+)?"
                    r"\d+(?:[.,]\d+)?\s*(?:saat|sa|dakika|dk|minutes?|mins?|hours?|h)\b(?:'?[dt][ae]n?|'?lik)?"
                    r"(?:\s+(?:kisa|az|hizli|or less))?")
        if limit:
            minutes = durations.minutes(re.sub(r"'.*", "", text[limit.start():limit.end()]))
            spans.append(limit.span())
        favorites = has(r"\bfavori\w*|\bfavou?rites?\b")
        if favorites:
            spans.append(favorites.span())
        rest = _blank(plain, *spans)
        spans += [m.span() for m in _FILLER.finditer(rest)]
        words, category = _cut(text, spans), ""
        for row in act.store.categories.values():
            name = fold(row.name)
            hit = next((w for w in words.split() if len(w) > 3 and (name.startswith(fold(w)) or fold(w).startswith(name))),
                       None)
            if hit:
                category = row.id
                words = " ".join(w for w in words.split() if w != hit)
                break
        return act.find(words, minutes, category, bool(favorites))
    return None


def _blank(plain: str, *spans: tuple[int, int]) -> str:
    for start, end in spans:
        plain = plain[:start] + "_" * (end - start) + plain[end:]
    return plain
