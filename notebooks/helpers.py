"""Shared helpers for the exploration notebooks.

Read-only: the notebooks never write to data/raw or data/csv. Every function here
works on a copy and returns new objects; nothing is cleaned "for real" here — the
cleaning rules decided in the notebooks are implemented in cleaning/.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "data" / "csv"
SOURCES = ["mubawab", "tayara", "tecnocasa", "menzili", "affare"]
GRAND_TUNIS = ["Tunis", "Ariana", "Ben Arous", "Manouba"]

# Display defaults used by every notebook
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_colwidth", 120)
pd.set_option("display.width", 200)


def load_source(source: str, retenir_only: bool = False) -> pd.DataFrame:
    """Load one source CSV exactly as transmitted (id kept as text)."""
    df = pd.read_csv(CSV_DIR / f"{source}_annonces.csv", dtype={"id_annonce": str}, low_memory=False)
    if retenir_only:
        df = df[df["decision"] == "retenir"]
    return df.reset_index(drop=True)


def load_all(retenir_only: bool = False) -> pd.DataFrame:
    """Concatenate all sources (union of columns; a column a source lacks is NaN)."""
    return pd.concat([load_source(s, retenir_only) for s in SOURCES], ignore_index=True, sort=False)


def load_dictionary() -> pd.DataFrame:
    return pd.read_csv(CSV_DIR / "dictionnaire_colonnes.csv")


_NUM_RE = re.compile(r"-?\d[\d\s  ]*(?:[.,]\d+)?")


def first_number(value) -> float | None:
    """First number found in a value: 465000 -> 465000.0, '465 000 TND' -> 465000.0,
    '82,5 m²' -> 82.5, 'Prix à consulter' -> None. Same reading the scraper used to compare variants."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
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
    """Vectorised first_number (float, NaN when nothing numeric)."""
    return series.map(first_number).astype("float64")


def parse_json(value):
    """json.loads for the *_json / __variantes / equipements columns; None when empty."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or value == "":
        return None
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


def fill_rate(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Share of non-empty cells per source for the given columns (NaN when the source lacks the column)."""
    out = {}
    for src, g in df.groupby("source"):
        out[src] = {c: (g[c].notna().mean() if c in g and g[c].notna().any() else float("nan")) for c in columns}
    return pd.DataFrame(out).reindex(columns=[s for s in SOURCES if s in out])


def snippet(text, n: int = 160) -> str:
    """Single-line beginning of a long text, for readable tables."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    return re.sub(r"\s+", " ", str(text))[:n]
