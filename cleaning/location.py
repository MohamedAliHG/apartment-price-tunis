"""Step 4 — location: governorate, harmonised zone, GPS (notebook 03)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .log import CleaningLog
from .text import norm_key


def load_zones() -> dict[str, str]:
    """cleaning/zones.csv: normalised location name -> canonical zone ('' = no usable location)."""
    table = pd.read_csv(C.ZONES_CSV, dtype=str, keep_default_na=False)
    return dict(zip(table["cle"], table["zone"]))


def zone_key(df: pd.DataFrame) -> pd.Series:
    """Most precise reliable location field of each source (ZONE_FIELD), falling back on the delegation."""
    raw = pd.Series(
        [row[C.ZONE_FIELD[row["source"]]] for _, row in df[["source", "quartier", "delegation_ou_ville"]].iterrows()],
        index=df.index)
    raw = raw.where(raw.notna() & raw.astype(str).str.strip().ne(""), df["delegation_ou_ville"])
    return raw.map(norm_key)


def clean_location(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    df["clean__gouvernorat"] = df["gouvernorat_reference"].map(norm_key).map(C.GOVERNORATES)

    zones = load_zones()
    key = zone_key(df)
    unknown = ~key.isin(zones.keys())
    log.change(df, unknown, "zone_hors_table",
               "nom de lieu absent de cleaning/zones.csv : repris tel quel (à ajouter à la table)")
    zone = key.map(zones).where(~unknown, key.str.title())
    df["clean__zone"] = zone.replace("", np.nan)
    log.change(df, df["clean__zone"].isna(), "zone_absente", "aucune localisation exploitable (zone vide)")

    df["clean__delegation_site"] = df["delegation_ou_ville"]
    df["clean__quartier_site"] = df["quartier"]

    lat = pd.to_numeric(df["latitude"], errors="coerce")
    lon = pd.to_numeric(df["longitude"], errors="coerce")
    inside = lat.between(*C.GPS_BOX["lat"]) & lon.between(*C.GPS_BOX["lon"])
    log.change(df, lat.notna() & ~inside, "gps_hors_grand_tunis", "coordonnées hors du Grand Tunis mises à vide")
    df["clean__latitude"] = lat.where(inside)
    df["clean__longitude"] = lon.where(inside)
    exact = df["gps_exact"].astype(str).str.lower().eq("true")
    df["clean__gps_precision"] = np.select(
        [df["clean__latitude"].isna(), df["source"].eq("tecnocasa") & exact],
        [None, "exacte"], default="approximative")

    df["clean__conflit_gouvernorat"] = df["conflit_gouvernorat"].astype(str).str.lower().eq("true")
    return df
