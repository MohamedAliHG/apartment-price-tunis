"""Step 7 — missing values: data/cleaned/data-cleaned.csv -> data/cleaned/data-imputed.csv.

    .venv/Scripts/python -m cleaning.imputation          # Windows   (Linux/macOS: .venv/bin/python)

data-cleaned.csv is read, never modified. Rules (measured in notebooks/07_analyse_descriptive.ipynb §1 and
docs/08_imputation.md):

1. Amenities (ascenseur, parking, ...): a value published by the site is kept. Otherwise the title / description
   decides: a negation (« sans ascenseur ») -> non; a mention -> oui, only for amenities whose mention agrees with
   the published value often enough; no mention -> non, only for amenities that are almost never present
   when not mentioned (piscine, meuble, jardin). Everything else -> « inconnu ». Values: oui / non / inconnu.
2. Other categorical variables (etat_bien, annonceur_pro) -> « inconnu ».
3. Numbers: nb_chambres by surface band; salles_de_bain by bedrooms x surface band; etage by sub-type;
   anciennete_annonce_jours by the global median. A flag column says which rows were filled.
4. Coordinates: centre (median) of the zone, else of the delegation, else of the governorate.
5. Columns still more than SPARSE_MAX empty after 1-4 are dropped (the site never publishes them), as are the
   two raw room counts that nb_chambres already consolidates.

The price (prix_dt) is never used: no target leakage. Statistics are learnt by `Imputer.fit` and applied by
`Imputer.transform`, so the models of part 2 can fit them on the training split only.
"""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd

from . import config as C
from .location import load_zones
from .text import norm_key

IN_FILE = C.OUT_DIR / "data-cleaned.csv"
OUT_FILE = C.OUT_DIR / "data-imputed.csv"
LOG_FILE = C.OUT_DIR / "imputation_log.json"
DICT_FILE = C.OUT_DIR / "dictionnaire_imputed.csv"

SPARSE_MAX = 0.60          # a column still emptier than this after imputation is dropped
SURFACE_BANDS = 5          # quantile bands of surface_m2 used to group rooms
MIN_GROUP = 10             # smallest group whose median is trusted (rooms, floor)
MIN_GEO_GROUP = 3          # smallest group whose coordinate centre is trusted
UNKNOWN = "inconnu"

# Words searched in norm_key(title + description) (lower case, no accents, punctuation -> space)
AMENITY_PATTERNS = {
    "ascenseur": r"ascenseur",
    "parking": r"parking|garage|place de stationnement",
    "terrasse": r"terrasse",
    "balcon": r"balcon",
    "jardin": r"jardin",
    "piscine": r"piscine",
    "climatisation": r"climatis\w*|climatiseur\w*|clim\b",
    "chauffage": r"chauffage",
    "cuisine_equipee": r"cuisine (?:\w+ )?(?:equipee|amenagee)",
    "securite": r"gardien\w*|concierge\w*|securise\w*|securite|surveillance",
    "meuble": r"meuble\b|meublee\b",
}
NEGATION = r"(?:sans|pas de|pas d|non|aucun|aucune) (?:{})"
# Measured on the rows where the site publishes the amenity (notebook 07 §1.2):
# mention -> oui when P(published oui | mention) >= 0.80 (jardin: 0.58, « vue sur jardin », excluded);
# no mention -> non when P(published oui | no mention) <= 0.05 (piscine 0.02, meuble 0.02, jardin 0.04).
TEXT_MENTION_TRUE = [a for a in AMENITY_PATTERNS if a != "jardin"]
TEXT_ABSENT_FALSE = ["piscine", "meuble", "jardin"]
AMENITIES = list(AMENITY_PATTERNS)

OTHER_CATEGORICAL = ["etat_bien", "annonceur_pro"]
REDUNDANT = ["chambres", "s_plus_n"]  # nb_chambres = s_plus_n if known, else chambres (cleaning step 3)
# Candidates for the sparse-column rule (traceability and raw-text columns are never dropped)
SPARSE_CANDIDATES = ["etat_chantier", "tranche_age", "annee_construction", "livraison", "standing",
                     "type_sol", "orientation", *AMENITIES, *OTHER_CATEGORICAL]


def _yes_no(value) -> str | None:
    """True / 'True' -> oui ; False / 'False' -> non ; empty -> None."""
    if value is None or (isinstance(value, float) and np.isnan(value)) or value is pd.NA:
        return None
    return "oui" if str(value).strip().lower() in {"true", "1", "oui"} else "non"


def amenity_from_text(text: str, amenity: str) -> str | None:
    """oui / non read in the (already normalised) text for one amenity, None when the text does not decide."""
    pattern = AMENITY_PATTERNS[amenity]
    if re.search(r"\b" + NEGATION.format(pattern), text):
        return "non"
    if amenity in TEXT_MENTION_TRUE and re.search(r"\b(?:" + pattern + ")", text):
        return "oui"
    if amenity in TEXT_ABSENT_FALSE and not re.search(r"\b(?:" + pattern + ")", text):
        return "non"
    return None


def _round_half_up(x):
    return np.floor(np.asarray(x, dtype=float) + 0.5)


class Imputer:
    """Learns the imputation statistics on one table (`fit`) and fills another (`transform`)."""

    def fit(self, df: pd.DataFrame) -> "Imputer":
        s = df["surface_m2"]
        self.surface_edges_ = np.unique(s.quantile(np.linspace(0, 1, SURFACE_BANDS + 1)).to_numpy())
        band = self._band(s)
        self.chambres_by_band_ = self._medians(df["nb_chambres"], [band])
        self.chambres_global_ = float(df["nb_chambres"].median())
        rooms = df["nb_chambres"].clip(upper=4)
        self.sdb_by_rooms_band_ = self._medians(df["salles_de_bain"], [rooms, band])
        self.sdb_by_rooms_ = self._medians(df["salles_de_bain"], [rooms])
        self.sdb_global_ = float(df["salles_de_bain"].median())
        self.etage_by_type_ = self._medians(df["etage"], [df["sous_type"]])
        self.etage_global_ = float(df["etage"].median())
        self.anciennete_global_ = float(df["anciennete_annonce_jours"].median())
        geo = df[df["latitude"].notna() & df["longitude"].notna()]
        self.geo_ = {
            "zone": self._centres(geo, geo["zone"]),
            "delegation": self._centres(geo, geo["delegation_site"].map(norm_key)),
            "gouvernorat": self._centres(geo, geo["gouvernorat"], min_count=1),
        }
        self.zones_ = load_zones()
        # Sparse columns are decided on the table after the row-wise rules (text, « inconnu » excluded)
        filled = self._fill_amenities(df.copy())
        rate = {c: float(filled[c].isna().mean() if c not in AMENITIES + OTHER_CATEGORICAL
                         else filled[c].eq(UNKNOWN).mean()) for c in SPARSE_CANDIDATES if c in filled}
        self.missing_rate_ = rate
        self.dropped_ = sorted(c for c, r in rate.items() if r > SPARSE_MAX)
        return self

    # --- statistics helpers -----------------------------------------------------------
    def _band(self, surface: pd.Series) -> pd.Series:
        edges = self.surface_edges_.copy()
        edges[0], edges[-1] = -np.inf, np.inf
        return pd.cut(surface, edges, labels=False, include_lowest=True)

    @staticmethod
    def _medians(values: pd.Series, keys: list[pd.Series]) -> dict:
        g = values.groupby(keys).agg(["median", "count"])
        g = g[g["count"] >= MIN_GROUP]
        return {k: float(v) for k, v in g["median"].items()}

    @staticmethod
    def _centres(geo: pd.DataFrame, key: pd.Series, min_count: int = MIN_GEO_GROUP) -> dict:
        g = geo.groupby(key)[["latitude", "longitude"]].agg(["median", "count"])
        g = g[g[("latitude", "count")] >= min_count]
        return {k: (float(r[("latitude", "median")]), float(r[("longitude", "median")])) for k, r in g.iterrows()}

    # --- row-wise rules ---------------------------------------------------------------
    def _fill_amenities(self, df: pd.DataFrame) -> pd.DataFrame:
        text = (df["titre"].fillna("") + " " + df["description"].fillna("")).map(norm_key)
        for a in AMENITIES:
            published = df[a].map(_yes_no)
            from_text = pd.Series([amenity_from_text(t, a) for t in text], index=df.index)
            df[a] = published.fillna(from_text).fillna(UNKNOWN)
            df[f"{a}__origine"] = np.select([published.notna(), from_text.notna()], ["site", "texte"], UNKNOWN)
        for c in OTHER_CATEGORICAL:
            df[c] = (df[c].map(_yes_no) if c == "annonceur_pro" else df[c]).fillna(UNKNOWN)
        return df

    # --- apply ------------------------------------------------------------------------
    def transform(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        df = df.copy()
        counts: dict[str, int] = {}

        # zone: the only gaps (2 Menzili ads) have a delegation that the zone table knows
        miss = df["zone"].isna()
        df.loc[miss, "zone"] = df.loc[miss, "delegation_site"].map(norm_key).map(self.zones_)
        counts["zone_depuis_delegation"] = int((miss & df["zone"].notna()).sum())

        df = self._fill_amenities(df)
        for a in AMENITIES:
            counts[f"{a}_depuis_texte"] = int(df[f"{a}__origine"].eq("texte").sum())
            counts[f"{a}_inconnu"] = int(df[a].eq(UNKNOWN).sum())
        origin_cols = [f"{a}__origine" for a in AMENITIES]
        df = df.drop(columns=origin_cols)
        for c in OTHER_CATEGORICAL:
            counts[f"{c}_inconnu"] = int(df[c].eq(UNKNOWN).sum())

        band = self._band(df["surface_m2"])
        # bedrooms (before bathrooms, which depend on them)
        miss = df["nb_chambres"].isna()
        guess = band.map(self.chambres_by_band_).fillna(self.chambres_global_)
        df["nb_chambres_imputee"] = miss
        df.loc[miss, "nb_chambres"] = _round_half_up(guess[miss])
        counts["nb_chambres"] = int(miss.sum())

        miss = df["salles_de_bain"].isna()
        rooms = df["nb_chambres"].clip(upper=4)
        by_both = pd.Series([self.sdb_by_rooms_band_.get((r, b)) for r, b in zip(rooms, band)], index=df.index)
        guess = by_both.fillna(rooms.map(self.sdb_by_rooms_)).fillna(self.sdb_global_).astype(float)
        df["salles_de_bain_imputee"] = miss
        df.loc[miss, "salles_de_bain"] = _round_half_up(guess[miss])
        counts["salles_de_bain"] = int(miss.sum())

        miss = df["etage"].isna()
        guess = df["sous_type"].map(self.etage_by_type_).fillna(self.etage_global_)
        df.loc[miss, "etage"] = _round_half_up(guess[miss])
        df.loc[miss, "etage_source"] = "imputee"
        counts["etage"] = int(miss.sum())

        miss = df["anciennete_annonce_jours"].isna()
        df["anciennete_imputee"] = miss
        df.loc[miss, "anciennete_annonce_jours"] = self.anciennete_global_
        counts["anciennete_annonce_jours"] = int(miss.sum())

        # coordinates: zone -> delegation -> governorate centre
        miss = df["latitude"].isna() | df["longitude"].isna()
        levels = [("centre_zone", df["zone"]), ("centre_delegation", df["delegation_site"].map(norm_key)),
                  ("centre_gouvernorat", df["gouvernorat"])]
        for (label, key), table in zip(levels, self.geo_.values()):
            todo = df["latitude"].isna() & key.isin(table.keys())
            counts[f"coordonnees_{label}"] = int(todo.sum())
            if not todo.any():
                continue
            centres = key[todo].map(table)
            df.loc[todo, "latitude"] = centres.map(lambda c: c[0]).astype(float)
            df.loc[todo, "longitude"] = centres.map(lambda c: c[1]).astype(float)
            df.loc[todo, "gps_precision"] = label
        df["coordonnees_imputees"] = miss

        df = df.drop(columns=[c for c in self.dropped_ + REDUNDANT if c in df])
        return df, counts


# Columns added or changed by this step (description for the dictionary; other columns: dictionnaire_cleaned)
NEW_DESCRIPTIONS = {
    "nb_chambres_imputee": "True si nb_chambres a été imputé (médiane de la tranche de surface).",
    "salles_de_bain_imputee": "True si salles_de_bain a été imputé (médiane chambres × tranche de surface).",
    "anciennete_imputee": "True si anciennete_annonce_jours a été imputée (médiane globale ; Menzili ne publie pas la date).",
    "coordonnees_imputees": "True si latitude / longitude sont un centre (zone, délégation ou gouvernorat), voir gps_precision.",
}
CHANGED_DESCRIPTIONS = {
    "etage_source": "« champ », « texte » ou « imputee » (médiane du sous-type).",
    "gps_precision": "« exacte », « approximative », ou centre imputé : « centre_zone », « centre_delegation », « centre_gouvernorat ».",
    **{a: f"Équipement « {a} » : oui / non / inconnu (site, sinon titre et description)." for a in AMENITIES},
    "etat_bien": "État du logement (Mubawab) ; « inconnu » si non publié.",
    "annonceur_pro": "oui / non / inconnu : annonce d'un professionnel.",
}


def load() -> pd.DataFrame:
    return pd.read_csv(IN_FILE, dtype={"id_annonce": str}, low_memory=False)


def main() -> None:
    df = load()
    imp = Imputer().fit(df)
    out, counts = imp.transform(df)
    csv = dict(index=False, encoding="utf-8", lineterminator="\n")
    out.to_csv(OUT_FILE, **csv)

    base = pd.read_csv(C.OUT_DIR / "dictionnaire_cleaned.csv").set_index("colonne")["description"].to_dict()
    desc = base | CHANGED_DESCRIPTIONS | NEW_DESCRIPTIONS
    pd.DataFrame({"colonne": out.columns, "description": [desc.get(c, "") for c in out.columns],
                  "remplissage": [f"{out[c].notna().mean():.0%}" for c in out.columns]}).to_csv(DICT_FILE, **csv)

    log = {
        "entree": IN_FILE.relative_to(C.ROOT).as_posix(),
        "sortie": OUT_FILE.relative_to(C.ROOT).as_posix(),
        "lignes": int(len(out)), "colonnes": int(out.shape[1]),
        "seuils": {"SPARSE_MAX": SPARSE_MAX, "SURFACE_BANDS": SURFACE_BANDS, "MIN_GROUP": MIN_GROUP,
                   "MIN_GEO_GROUP": MIN_GEO_GROUP},
        "colonnes_retirees_trop_vides": {c: round(imp.missing_rate_[c], 3) for c in imp.dropped_},
        "colonnes_retirees_redondantes": REDUNDANT,
        "taux_manquant_apres_regles_texte": {k: round(v, 3) for k, v in imp.missing_rate_.items()},
        "valeurs_imputees": counts,
        "statistiques": {
            "tranches_surface_m2": [round(float(x), 1) for x in imp.surface_edges_],
            "nb_chambres_par_tranche": {str(k): v for k, v in imp.chambres_by_band_.items()},
            "salles_de_bain_par_chambres_tranche": {str(k): v for k, v in imp.sdb_by_rooms_band_.items()},
            "etage_par_sous_type": imp.etage_by_type_, "etage_global": imp.etage_global_,
            "anciennete_globale": imp.anciennete_global_,
        },
    }
    LOG_FILE.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    remaining = out.drop(columns=["quartier_site", "date_publication", "description", "delegation_site"]).isna().sum()
    print(f"{len(out)} lignes, {out.shape[1]} colonnes -> {OUT_FILE.relative_to(C.ROOT).as_posix()}")
    print("retirées (trop vides) :", ", ".join(imp.dropped_))
    print("valeurs encore vides hors métadonnées :", remaining[remaining > 0].to_dict() or "aucune")


if __name__ == "__main__":
    main()
