"""Step 1 — scope: sales of apartments in Greater Tunis (notebooks 00 and 05)."""
from __future__ import annotations

import pandas as pd

from .config import RENT_RE, SALE_RE
from .log import CleaningLog


def full_text(df: pd.DataFrame) -> pd.Series:
    return df["titre"].fillna("").astype(str) + " \n " + df["description"].fillna("").astype(str)


def rescued_a_verifier(df: pd.DataFrame) -> pd.Series:
    """`a_verifier` rows kept as sales: only the sale check was uncertain (apartment and Greater Tunis = oui),
    the text has sale words and no rent words, and the price is in the sale range.
    Typical case: Tayara ads whose structured field says « À Louer » while the ad is a sale."""
    text = full_text(df)
    return (
        df["decision"].eq("a_verifier")
        & df["vente_statut"].eq("a_verifier")
        & df["appartement_statut"].eq("oui")
        & df["grand_tunis_statut"].eq("oui")
        & text.str.contains(SALE_RE)
        & ~text.str.contains(RENT_RE)
        & df["prix_categorie_valeur"].eq("plausible_vente")
    )


def select_scope(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    log.count(df, "entree")
    df = log.drop(df, df["decision"].eq("exclure"), "hors_perimetre",
                  "decision = exclure (location, autre type de bien ou hors Grand Tunis)")
    rescue = rescued_a_verifier(df)
    df = log.drop(df, df["decision"].eq("a_verifier") & ~rescue, "a_verifier_non_repris",
                  "decision = a_verifier, non repris après revue (notebook 05)")
    rescue = rescued_a_verifier(df)
    log.change(df, rescue, "a_verifier_repris", "a_verifier repris comme vente (mots de vente seuls, prix de vente)")
    df["clean__decision_origine"] = rescue.map({True: "a_verifier_repris", False: "retenir"})
    return df
