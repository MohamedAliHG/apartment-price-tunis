"""Step 8 — feature engineering (part 1): data-imputed.csv -> data-features.csv.

    .venv/Scripts/python -m cleaning.feature_engineering          # Windows (Linux/macOS: .venv/bin/python)

Only transformations that are computed row by row, or from counts, never from the price. They can be done once on
the whole table without leakage (docs/09_feature_engineering.md). Transformations learnt from the target or from the
distribution of a variable (target encoding of `zone`, scaling, feature selection) are left to part 2, inside
cross-validation.

Added columns:
    log_prix                  ln(prix_dt): the modelling target (its distribution is close to normal, notebook 07 §3.1)
    log_surface               ln(surface_m2): price is almost proportional to surface (log-log slope 0.97)
    nb_equipements            number of amenities equal to « oui » (0-11)
    zone_groupee              zone, or « Autre <gouvernorat> » when the zone has fewer than MIN_ZONE ads
    sous_type_<v>             one-hot encoding of sous_type (0/1)
    gouvernorat_<v>           one-hot encoding of gouvernorat (0/1)
The imputation flags (*_imputee, coordonnees_imputees) are kept as they are: they are already 0/1 features.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config as C
from .imputation import AMENITIES

IN_FILE = C.OUT_DIR / "data-imputed.csv"
OUT_FILE = C.OUT_DIR / "data-features.csv"
LOG_FILE = C.OUT_DIR / "feature_engineering_log.json"

MIN_ZONE = 10  # a zone with fewer ads is merged into « Autre <gouvernorat> »
ONE_HOT = ["sous_type", "gouvernorat"]


def group_rare_zones(df: pd.DataFrame, min_count: int = MIN_ZONE) -> pd.Series:
    """Zone name, or « Autre <gouvernorat> » for zones with fewer than `min_count` ads. Counts only: no target."""
    counts = df["zone"].map(df["zone"].value_counts())
    return df["zone"].where(counts >= min_count, "Autre " + df["gouvernorat"])


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["log_prix"] = np.log(out["prix_dt"])
    out["log_surface"] = np.log(out["surface_m2"])
    out["nb_equipements"] = (out[AMENITIES] == "oui").sum(axis=1)
    out["zone_groupee"] = group_rare_zones(out)
    dummies = pd.get_dummies(out[ONE_HOT], prefix=ONE_HOT, dtype=int)
    dummies.columns = [c.replace(" ", "_").lower() for c in dummies.columns]
    return pd.concat([out, dummies], axis=1)


def main() -> None:
    df = pd.read_csv(IN_FILE, dtype={"id_annonce": str}, low_memory=False)
    out = add_features(df)
    out.to_csv(OUT_FILE, index=False, encoding="utf-8", lineterminator="\n")
    new = [c for c in out.columns if c not in df.columns]
    zones = out["zone"].nunique()
    grouped = out["zone_groupee"].nunique()
    merged = int((out["zone"] != out["zone_groupee"]).sum())
    log = {"entree": IN_FILE.relative_to(C.ROOT).as_posix(), "sortie": OUT_FILE.relative_to(C.ROOT).as_posix(),
           "lignes": int(len(out)), "colonnes": int(out.shape[1]), "colonnes_ajoutees": new,
           "MIN_ZONE": MIN_ZONE, "zones_avant": int(zones), "zones_apres": int(grouped),
           "annonces_dans_zones_regroupees": merged}
    LOG_FILE.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out)} lignes, {out.shape[1]} colonnes -> {OUT_FILE.relative_to(C.ROOT).as_posix()}")
    print(f"zones : {zones} -> {grouped} ({merged} annonces regroupées) ; ajoutées : {', '.join(new)}")


if __name__ == "__main__":
    main()
