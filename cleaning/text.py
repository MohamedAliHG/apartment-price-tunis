"""Small parsing helpers shared by the cleaning steps."""
from __future__ import annotations

import html
import json
import re
import unicodedata

import pandas as pd

_NUM_RE = re.compile(r"-?\d[\d\s  ]*(?:[.,]\d+)?")


def is_missing(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA


def first_number(value) -> float | None:
    """First number in a value: 465000 -> 465000.0, '465 000 TND' -> 465000.0, '82,5' -> 82.5,
    'Prix à consulter' -> None. Same reading as the collection step uses to compare variants."""
    if is_missing(value) or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    m = _NUM_RE.search(str(value))
    if not m:
        return None
    text = re.sub(r"[\s  ]", "", m.group()).replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def to_num(series: pd.Series) -> pd.Series:
    return series.map(first_number).astype("float64")


def norm_key(value) -> str:
    """Accent-, case- and punctuation-insensitive key: "L'Aouina" -> 'l aouina'."""
    if is_missing(value):
        return ""
    s = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def parse_json(value):
    if is_missing(value) or value == "":
        return None
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


_TAG_RE = re.compile(r"<[^>]+>")


def clean_text(value) -> str | None:
    """Plain text: HTML tags removed (affare / Tecnocasa descriptions), entities decoded, spaces normalised."""
    if is_missing(value):
        return None
    t = html.unescape(_TAG_RE.sub(" ", str(value)))
    t = re.sub(r"[ \t  ]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t).strip()
    return t or None
