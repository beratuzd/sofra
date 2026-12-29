"""Matching text regardless of case, accents and Turkish letters."""
import re
import unicodedata

_TURKISH = str.maketrans("ıIİ", "iii")


def fold(text: str) -> str:
    """'Şehriye Çorbası' and 'sehriye corbasi' fold to the same string."""
    plain = unicodedata.normalize("NFKD", text.translate(_TURKISH))
    return "".join(c for c in plain if not unicodedata.combining(c)).casefold().replace("ß", "ss")


def words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+", fold(text))
