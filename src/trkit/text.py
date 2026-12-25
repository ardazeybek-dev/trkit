"""Turkish-aware text operations.

Python's built-in ``str.upper()`` / ``str.lower()`` do not know about the
Turkish dotted/dotless ``i`` distinction::

    "istanbul".upper()   -> "ISTANBUL"   (wrong, should be "İSTANBUL")
    "IĞDIR".lower()      -> "iğdır"      (wrong, should be "ığdır")

The functions in this module apply the Turkish rules instead.
"""

from __future__ import annotations

import re
import unicodedata

__all__ = ["asciify", "lower", "search_key", "slugify", "sort_key", "title", "upper"]

# Letters that must be mapped before lower-casing. In Python "İ".lower()
# produces two code points ("i" + combining dot), so we map it up front.
_LOWER_MAP = {"I": "ı", "İ": "i"}

# Letters that must be mapped before upper-casing.
_UPPER_MAP = {"i": "İ", "ı": "I"}

# ASCII counterparts of the Turkish letters.
# fmt: off
_ASCII_MAP = {
    "ç": "c", "Ç": "C",
    "ğ": "g", "Ğ": "G",
    "ı": "i", "I": "I",
    "İ": "I", "i": "i",
    "ö": "o", "Ö": "O",
    "ş": "s", "Ş": "S",
    "ü": "u", "Ü": "U",
}
# fmt: on

# The Turkish alphabet, with q, w and x placed where they sit in the Latin one.
# Letters move to a range starting at U+2000: after digits, spaces and punctuation.
_RANK = {ch: chr(0x2000 + i) for i, ch in enumerate("abcçdefgğhıijklmnoöpqrsştuüvwxyz")}


def lower(text: str) -> str:
    """Lower-case text using Turkish rules.

    >>> lower("IĞDIR")
    'ığdır'
    >>> lower("İSTANBUL")
    'istanbul'
    """
    text = text.replace("I\u0307", "İ")  # İ stored as two characters
    return "".join(_LOWER_MAP.get(ch, ch) for ch in text).lower()


def upper(text: str) -> str:
    """Upper-case text using Turkish rules.

    >>> upper("istanbul")
    'İSTANBUL'
    >>> upper("ığdır")
    'IĞDIR'
    """
    text = text.replace("i\u0307", "i")
    return "".join(_UPPER_MAP.get(ch, ch) for ch in text).upper()


def title(text: str) -> str:
    """Capitalise the first letter of each word using Turkish rules.

    Whitespace between words is preserved.

    >>> title("izmir kuş cenneti")
    'İzmir Kuş Cenneti'
    """
    # İ may be stored as two characters: i or I and a combining dot.
    parts = re.split(r"(\s+)", re.sub("[iI]\u0307", "İ", text))
    return "".join(p if p.isspace() else upper(p[:1]) + lower(p[1:]) for p in parts)


def asciify(text: str) -> str:
    """Replace Turkish letters with ASCII counterparts and drop remaining accents.

    >>> asciify("Çiğdem Şahin")
    'Cigdem Sahin'
    """
    mapped = "".join(_ASCII_MAP.get(ch, ch) for ch in text)
    decomposed = unicodedata.normalize("NFKD", mapped)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def search_key(text: str) -> str:
    """Fold text so that different spellings of the same word compare equal.

    Case, Turkish letters, accents and extra spaces are ignored. Build the key
    of the stored text and of what the user typed, then compare the two.

    >>> search_key("SIVI Sabun") == search_key("sıvı sabun") == search_key("sivi  sabun")
    True
    >>> search_key("işık") in search_key("Işık Kliniği")
    True
    """
    return " ".join(asciify(lower(text)).casefold().split())


def sort_key(text: str) -> tuple[str, str]:
    """Key that sorts text the way a Turkish reader expects.

    ç comes after c, ğ after g, ı before i, ö after o, ş after s and ü after u.
    A letter with another accent sorts with its base letter. Case only breaks
    ties.

    >>> sorted(["şeker", "su", "çay", "zeytin", "cam"], key=sort_key)
    ['cam', 'çay', 'su', 'şeker', 'zeytin']
    >>> sorted(["Hâkim", "Habip", "Hakan"], key=sort_key)
    ['Habip', 'Hakan', 'Hâkim']
    """
    # macOS file names store ş as s and a combining cedilla: join them first.
    text = unicodedata.normalize("NFC", text)
    folded = (_RANK.get(ch) or _RANK.get(asciify(ch), ch) for ch in lower(text))
    return "".join(folded), text


def slugify(text: str, separator: str = "-") -> str:
    """Convert text into a URL-safe slug.

    Turkish letters are folded to ASCII, every run of non-alphanumeric
    characters is replaced with ``separator``, and leading, trailing and
    repeated separators are collapsed.

    >>> slugify("Çığır Açan Şeyler")
    'cigir-acan-seyler'
    >>> slugify("Merhaba  Dünya!", separator="_")
    'merhaba_dunya'
    """
    # Order matters: lower-case with Turkish rules first, then fold to ASCII.
    # The other way around, "IĞDIR" would become "IGDIR" first, then the
    # Turkish rule would turn "I" into "ı", which is not ASCII and gets dropped.
    ascii_text = asciify(lower(text)).lower()
    slug = re.sub(r"[^a-z0-9]+", separator, ascii_text)
    if separator:
        slug = slug.strip(separator)
    return slug
