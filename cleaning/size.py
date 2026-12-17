"""Step 3 — surface, bedrooms, bathrooms, S+n and sub-type (notebook 02)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .log import CleaningLog
from .scope import full_text
from .text import to_num

SUB_TYPES = {"duplex", "triplex", "penthouse", "studio"}


def surface_from_text(text: str) -> float | None:
    """The surface written in the text, when it gives exactly one plausible value."""
    values = {round(float(v.replace(",", ".")), 1) for v in C.SURFACE_TEXT_RE.findall(text or "")}
    values = {v for v in values if C.SURFACE_MIN <= v <= C.SURFACE_MAX}
    return values.pop() if len(values) == 1 else None


def clean_surface(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    s = to_num(df["surface"])
    valid = s.between(C.SURFACE_MIN, C.SURFACE_MAX)
    df["clean__surface_m2"] = s.where(valid)
    df["clean__surface_source"] = np.where(valid, "champ", None)

    from_text = full_text(df[~valid]).map(surface_from_text)
    recovered = from_text.dropna()
    df.loc[recovered.index, "clean__surface_m2"] = recovered
    df.loc[recovered.index, "clean__surface_source"] = "texte"
    log.change(df, pd.Series(df.index.isin(recovered.index), index=df.index), "surface_depuis_texte",
               f"surface absente ou hors [{C.SURFACE_MIN}, {C.SURFACE_MAX}] m² remplacée par la surface du texte")
    return log.drop(df, df["clean__surface_m2"].isna(), "surface_absente",
                    f"aucune surface valide ({C.SURFACE_MIN}–{C.SURFACE_MAX} m²), ni dans le champ ni dans le texte")


def clean_rooms(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    # Sub-type: duplex / triplex / penthouse / studio (collection rule P1), else plain apartment
    sub = df["appartement_sous_type_texte"].fillna("").str.lower()
    tecno = df["s_plus_n_champ"].fillna("").str.lower()
    sub = sub.where(sub.isin(SUB_TYPES), tecno.where(tecno.isin(SUB_TYPES), "appartement"))
    df["clean__sous_type"] = sub

    # S+n read by the collection rules (field « Sous-type » / « PIÈCES » first, else the title); studio = 0
    n = to_num(df["coherence_s_plus_n"])
    n = n.where(~(n.isna() & sub.eq("studio")), 0)
    bad_n = n.notna() & ~n.between(0, C.BEDROOMS_MAX)
    log.change(df, bad_n, "s_plus_n_invalide", f"S+n hors 0–{C.BEDROOMS_MAX} mis à vide")
    df["clean__s_plus_n"] = n.where(~bad_n)

    ch = to_num(df["chambres"]) if "chambres" in df else pd.Series(np.nan, index=df.index)
    bad_ch = ch.notna() & (~ch.between(0, C.BEDROOMS_MAX) | ((ch == 0) & (df["clean__s_plus_n"] >= 1)))
    log.change(df, bad_ch, "chambres_invalides",
               f"chambres hors 0–{C.BEDROOMS_MAX}, ou 0 alors que le S+n est ≥ 1 : mis à vide")
    df["clean__chambres"] = ch.where(~bad_ch)
    df["clean__nb_chambres"] = df["clean__s_plus_n"].fillna(df["clean__chambres"])

    sdb = to_num(df["salles_de_bain"])
    bad_sdb = sdb.notna() & ~sdb.between(C.BATHROOMS_MIN, C.BATHROOMS_MAX)
    log.change(df, bad_sdb, "salles_de_bain_invalides",
               f"salles de bain hors {C.BATHROOMS_MIN}–{C.BATHROOMS_MAX} (0, négatif, « — », 30) mis à vide")
    df["clean__salles_de_bain"] = sdb.where(~bad_sdb)
    return df
