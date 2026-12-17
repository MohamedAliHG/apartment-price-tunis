"""Step 2 — price, the target (notebook 01; docs/02 §3.3, docs/03 §3.4).

Output columns: `clean__prix_dt` (price in DT) and `clean__prix_regle` (which rule produced it).
"""
from __future__ import annotations

import pandas as pd

from . import config as C
from .log import CleaningLog
from .scope import full_text
from .text import parse_json, to_num


def thousands_evidence(df: pd.DataFrame, price: pd.Series) -> pd.Series:
    """The text says the advertiser counts in thousands of DT: an amount quoted in DT equals price × 1000,
    or the text uses « md », « mdt », « mille »."""
    in_text = full_text(df).str.contains(C.THOUSANDS_RE)
    cited = df["coherence_montants_dt_cites"].map(lambda v: parse_json(v) or [])
    quoted = pd.Series(
        [pd.notna(p) and any(abs(float(a) - p * 1000) < 1 for a in amounts) for p, amounts in zip(price, cited)],
        index=df.index)
    return in_text | quoted


def clean_price(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    df = log.drop(df, df["devise"].eq("EUR"), "prix_devise_eur", "prix affiché en EUR")

    df["clean__prix_dt"] = to_num(df["prix"])
    df["clean__prix_regle"] = "brut"
    p = df["clean__prix_dt"]
    df = log.drop(df, p.isna() | (p <= C.PRICE_PLACEHOLDER_MAX), "prix_absent",
                  "prix non numérique (« à consulter », « sur demande », vide) ou ≤ 10")

    # 11..999: thousands of DT only with text evidence and no rent words (docs rule); otherwise dropped
    p = df["clean__prix_dt"]
    ambiguous = (p > C.PRICE_PLACEHOLDER_MAX) & (p <= C.PRICE_THOUSANDS_MAX)
    convert = ambiguous & thousands_evidence(df, p) & ~full_text(df).str.contains(C.RENT_RE)
    df.loc[convert, "clean__prix_dt"] = p[convert] * 1000
    df.loc[convert, "clean__prix_regle"] = "x1000_milliers_texte"
    log.change(df, convert, "prix_x1000", "prix 11–999 converti en DT : milliers confirmés par le texte")
    df = log.drop(df, ambiguous & ~convert, "prix_unite_ambigue",
                  "prix 11–999 sans preuve de milliers dans le texte, ou mots de location")

    # 1 000..29 999: order of magnitude of a monthly rent
    p = df["clean__prix_dt"]
    df = log.drop(df, (p > C.PRICE_THOUSANDS_MAX) & (p <= C.PRICE_RENT_MAX), "prix_ordre_loyer",
                  "prix 1 000–29 999 DT (loyer mensuel ou valeur fantaisiste)")

    # >= 100 M: typed in millimes -> /1000 ; 5 M..100 M: unit unknown -> dropped
    p = df["clean__prix_dt"]
    millimes = p >= C.PRICE_MILLIMES_MIN
    df.loc[millimes, "clean__prix_dt"] = p[millimes] / 1000
    df.loc[millimes, "clean__prix_regle"] = "div1000_millimes"
    log.change(df, millimes, "prix_div1000", "prix ≥ 100 000 000 saisi en millimes, divisé par 1 000")
    p = df["clean__prix_dt"]
    df = log.drop(df, (p > C.PRICE_SALE_MAX) | (p <= C.PRICE_RENT_MAX), "prix_aberrant",
                  "prix > 5 000 000 DT (unité inconnue) ou < 30 000 DT après conversion")
    return df


def check_price_per_m2(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    """Control only (price/m² is derived from the target and is never a feature): catches remaining
    unit errors in price or surface."""
    m2 = df["clean__prix_dt"] / df["clean__surface_m2"]
    return log.drop(df, (m2 < C.PRICE_M2_MIN) | (m2 > C.PRICE_M2_MAX), "prix_m2_aberrant",
                    f"prix au m² hors [{C.PRICE_M2_MIN}, {C.PRICE_M2_MAX}] DT/m² (erreur d'unité probable)")
