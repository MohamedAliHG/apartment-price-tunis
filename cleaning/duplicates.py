"""Step 6 — duplicates within each source (notebook 06, strict rule).

Two ads of the same source are the same flat when they have the same price, surface, bedrooms and zone
AND at least one of: the same description, a shared image, the same title — unless both give a floor and
the floors differ (distinct units of one programme share price, surface and text).
One row is kept per group: the most complete, then the most recently published.
"""
from __future__ import annotations

import hashlib
from itertools import combinations

import pandas as pd

from .log import CleaningLog
from .text import norm_key, parse_json

MIN_TEXT = {"description": 80, "titre": 25}   # shorter texts ("Appartement a vendre") are too generic to prove anything


def _text_key(value, min_len: int) -> str | None:
    t = norm_key(value)
    return hashlib.md5(t.encode()).hexdigest() if len(t) >= min_len else None


def duplicate_pairs(df: pd.DataFrame) -> set[tuple]:
    desc = df["clean__description"].map(lambda v: _text_key(v, MIN_TEXT["description"]))
    title = df["clean__titre"].map(lambda v: _text_key(v, MIN_TEXT["titre"]))
    images = df["images_json"].map(lambda v: set(parse_json(v) or []))
    key_cols = ["source", "clean__prix_dt", "clean__surface_m2", "clean__nb_chambres", "clean__zone"]
    pairs = set()
    for _, group in df.dropna(subset=key_cols).groupby(key_cols):
        for a, b in combinations(group.index, 2):
            same_text = (desc[a] is not None and desc[a] == desc[b]) or (title[a] is not None and title[a] == title[b])
            if not (same_text or images[a] & images[b]):
                continue
            fa, fb = df.at[a, "clean__etage"], df.at[b, "clean__etage"]
            if pd.notna(fa) and pd.notna(fb) and fa != fb:
                continue
            pairs.add((a, b))
    return pairs


def groups(pairs: set[tuple]) -> dict:
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        parent[find(a)] = find(b)
    return {i: find(i) for i in parent}


def remove_duplicates(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    comp = pd.Series(groups(duplicate_pairs(df)), dtype="object")
    df["clean__groupe_doublon"] = comp.reindex(df.index)
    clean_cols = [c for c in df.columns if c.startswith("clean__")]
    ranked = df.assign(_filled=df[clean_cols].notna().sum(axis=1)).sort_values(
        ["_filled", "clean__date_publication", "id_annonce"], ascending=[False, False, True])
    in_group = ranked["clean__groupe_doublon"].notna()
    dup = in_group & ranked.duplicated("clean__groupe_doublon")
    df = log.drop(df, dup.reindex(df.index), "doublon",
                  "même prix, surface, chambres et zone + même description, image ou titre (une ligne gardée par groupe)")
    df["clean__nb_doublons_retires"] = (
        df["clean__groupe_doublon"].map(dup.groupby(ranked["clean__groupe_doublon"]).sum()).fillna(0).astype(int))
    return df
