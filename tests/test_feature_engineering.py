"""Tests of the part-1 features (cleaning/feature_engineering.py)."""
import numpy as np
import pandas as pd

from cleaning import feature_engineering as F
from cleaning.imputation import AMENITIES


def frame():
    df = pd.DataFrame({
        "prix_dt": [200_000.0, 300_000.0, 400_000.0, 500_000.0],
        "surface_m2": [80.0, 100.0, 120.0, 150.0],
        "zone": ["Ennasr", "Ennasr", "Ennasr", "Rades"],
        "gouvernorat": ["Ariana", "Ariana", "Ariana", "Ben Arous"],
        "sous_type": ["appartement", "appartement", "duplex", "appartement"],
    })
    for a in AMENITIES:
        df[a] = "inconnu"
    df["piscine"] = ["oui", "non", "oui", "inconnu"]
    df["parking"] = "oui"
    return df


def test_features():
    out = F.add_features(frame())
    assert np.allclose(out["log_prix"], np.log([200_000, 300_000, 400_000, 500_000]))
    assert np.allclose(out["log_surface"], np.log([80, 100, 120, 150]))
    assert out["nb_equipements"].tolist() == [2, 1, 2, 1]
    assert out["sous_type_duplex"].tolist() == [0, 0, 1, 0]
    assert out["gouvernorat_ben_arous"].tolist() == [0, 0, 0, 1]


def test_rare_zones_grouped_by_count_only():
    df = frame()
    zones = F.group_rare_zones(df, min_count=2)
    assert zones.tolist() == ["Ennasr", "Ennasr", "Ennasr", "Autre Ben Arous"]
    # the price plays no role
    shuffled = df.assign(prix_dt=df["prix_dt"][::-1].to_numpy())
    assert F.group_rare_zones(shuffled, min_count=2).equals(zones)
