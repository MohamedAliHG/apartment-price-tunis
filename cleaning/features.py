"""Step 5 — floor, building features, amenities, listing info, text (notebook 04)."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import config as C
from .log import CleaningLog
from .text import clean_text, norm_key, parse_json, to_num

MONTHS = {"janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
          "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12}

STANDING = {"haut standing": "haut", "moyen standing": "moyen", "populaire": "populaire", "ancien": "ancien"}

# Amenity -> labels used in the presence lists (Mubawab `.adFeature`, Menzili « Équipements », Tecnocasa services)
AMENITY_ITEMS = {
    "ascenseur": {"Ascenseur"},
    "parking": {"Garage", "Parking", "Place de parking"},
    "terrasse": {"Terrasse"},
    "balcon": {"Balcon"},
    "jardin": {"Jardin"},
    "piscine": {"Piscine"},
    "climatisation": {"Climatisation"},
    "chauffage": {"Chauffage central", "Chauffage"},
    "cuisine_equipee": {"Cuisine équipée"},
    "securite": {"Concierge", "Sécurité", "Gardien"},
    "meuble": {"Meublé"},
}
# Explicit fields that override the lists: column -> amenity
EXPLICIT = {"ascenseur": "ascenseur", "parking": "parking", "meuble": "meuble",
            "climatisation": "climatisation", "chauffage": "chauffage"}


def floor_number(value) -> float:
    """'1er' -> 1, '2ème' -> 2, 'Terre' / RDC -> 0, 'Sot' (sous-sol) -> -1, '3 (étage moyen)' -> 3;
    a level without a number ('Bas', 'Moyen', 'Elevé', 'Dernier') -> NaN."""
    if not isinstance(value, str):
        return np.nan
    t = norm_key(value)
    if t.startswith(("terre", "rez", "rdc")):
        return 0.0
    if t.startswith("sot"):
        return -1.0
    m = re.match(r"-?\d+", value.strip())
    return float(m.group()) if m else np.nan


def delivery_month(value) -> str | None:
    """'décembre 2028' / 'Livraison: mars 2027' -> '2028-12' / '2027-03'."""
    m = re.search(r"([a-z]+)\s+(\d{4})", norm_key(value))
    if not m or m.group(1) not in MONTHS:
        return None
    return f"{m.group(2)}-{MONTHS[m.group(1)]:02d}"


def explicit_bool(value):
    """'oui' / 'Oui' / True -> True ; 'non' / 'Non' / False -> False ; any other non-empty text
    (Tecnocasa « Centrale (Gaz) », « Autnome ») -> True ; empty -> None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    t = norm_key(value)
    if t in {"non", "false", "0"}:
        return False
    return True if t else None


def amenities(df: pd.DataFrame) -> pd.DataFrame:
    """True if listed or « oui »; False if « non », or absent from a list of a source whose vocabulary contains
    that amenity; missing otherwise (no list, or a source that never publishes it — e.g. Tayara)."""
    lists = df["equipements"].map(lambda v: set(parse_json(v) or [])) if "equipements" in df else None
    has_list = df["equipements"].notna()
    vocab = {s: set().union(*lists[df["source"] == s]) for s in df["source"].unique()}
    out = pd.DataFrame(index=df.index)
    for name, labels in AMENITY_ITEMS.items():
        published = df["source"].map(lambda s: bool(vocab[s] & labels))
        listed = lists.map(lambda items: bool(items & labels))
        out[name] = pd.Series(np.where(has_list & published, listed, None), index=df.index, dtype="object")
    for column, name in EXPLICIT.items():
        if column in df:
            explicit = df[column].map(explicit_bool)
            out[name] = explicit.where(explicit.notna(), out[name])
    return out


def clean_features(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    etage = df["etage"].map(floor_number)
    bad = etage.notna() & ~etage.between(-1, 30)
    df["clean__etage"] = etage.where(~bad)
    log.change(df, df["etage"].notna() & df["clean__etage"].isna(), "etage_sans_numero",
               "étage sans numéro (« Bas », « Moyen », « Elevé », « Dernier ») mis à vide")

    for col in ["etat_bien", "etat_chantier", "tranche_age", "type_sol", "orientation"]:
        df[f"clean__{col}"] = df[col].astype("string").str.strip() if col in df else pd.NA
    df["clean__standing"] = df["standing"].map(norm_key).map(STANDING)
    df["clean__livraison"] = df["livraison"].map(delivery_month)
    year = to_num(df["annee_construction"])
    df["clean__annee_construction"] = year.where(year.between(1850, 2030))

    for name, values in amenities(df).items():
        df[f"clean__{name}"] = values

    pro = df["annonceur_pro"].map(norm_key)
    df["clean__annonceur_pro"] = pd.Series(
        np.select([pro.eq("realestateagent") | pro.eq("true") | df["source"].eq("tecnocasa"), pro.eq("false")],
                  [True, False], default=None), index=df.index, dtype="object")

    date = pd.to_datetime(df["date_publication"], utc=True, format="mixed", errors="coerce")
    df["clean__date_publication"] = date.dt.strftime("%Y-%m-%d")
    age = (pd.Timestamp(C.SNAPSHOT_DATE, tz="UTC").normalize() - date.dt.normalize()).dt.days
    df["clean__anciennete_annonce_jours"] = age.clip(lower=0)

    df["clean__nb_images"] = pd.to_numeric(df["nb_images"], errors="coerce").astype("Int64")
    df["clean__titre"] = df["titre"].map(clean_text)
    df["clean__description"] = df["description"].map(clean_text)
    return df
