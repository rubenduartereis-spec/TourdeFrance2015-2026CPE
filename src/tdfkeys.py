"""Rider identity keys.

Plain NFKD + ASCII-ignore deletes letters such as ø, ł, đ, ß, æ, œ (e.g. 'Rafał Majka' -> 'majka rafa'), which split
identities between sources in v2. Here those letters are transliterated before decomposing.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

_TRANSLIT = str.maketrans({
    "ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th",
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ı": "i", "İ": "I",
})


def asc(s) -> str:
    return unicodedata.normalize("NFKD", str(s).translate(_TRANSLIT)).encode("ascii", "ignore").decode().lower()


def key(name) -> str:
    """Sorted bag of ASCII tokens: 'Sagan Peter' == 'Peter Sagan'; accents, case and hyphens are ignored."""
    return " ".join(sorted(re.findall(r"[a-z]+", asc(name))))


def load_aliases(path: Path) -> dict[str, str]:
    """Confirmed aliases (status 'confirmed') -> canonical key. Rows marked 'rejected' document merges that must not happen."""
    a = pd.read_csv(path)
    a = a[a.status.isin(["confirmed", "confirmado"])]
    return dict(zip(a.alias_key, a.canonical_key))


def canonical_key(name, aliases: dict[str, str]) -> str:
    k = key(name)
    return aliases.get(k, k)
