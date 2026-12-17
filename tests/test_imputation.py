"""Tests of the missing-value step (cleaning/imputation.py), offline, on small hand-made tables."""
import numpy as np
import pandas as pd
import pytest

from cleaning import imputation as I
from cleaning.text import norm_key


@pytest.mark.parametrize("text, amenity, expected", [
    ("Appartement avec ascenseur et parking", "ascenseur", "oui"),
    ("4ème étage sans ascenseur", "ascenseur", "non"),
    ("Pas de parking", "parking", "non"),
    ("Résidence avec piscine", "piscine", "oui"),
    ("Joli S+2 lumineux", "piscine", "non"),        # rarely present when not mentioned -> non
    ("Joli S+2 lumineux", "ascenseur", None),       # not mentioned, not decidable -> None
    ("Vue sur jardin", "jardin", None),             # a mention of jardin is not trusted
    ("Joli S+2 lumineux", "jardin", "non"),
    ("Appartement meublé", "meuble", "oui"),
    ("Vendu non meublé", "meuble", "non"),
    ("Climatisation centrale", "climatisation", "oui"),
    ("Cuisine entièrement équipée", "cuisine_equipee", "oui"),
])
def test_amenity_from_text(text, amenity, expected):
    assert I.amenity_from_text(norm_key(text), amenity) == expected


def frame(n=40, seed=0):
    rng = np.random.default_rng(seed)
    surface = rng.integers(40, 250, n).astype(float)
    df = pd.DataFrame({
        "source": "mubawab", "id_annonce": [str(i) for i in range(n)],
        "prix_dt": rng.integers(100_000, 900_000, n).astype(float),
        "surface_m2": surface, "nb_chambres": np.clip(surface // 50, 1, 4),
        "chambres": 2.0, "s_plus_n": 2.0,
        "salles_de_bain": np.where(surface > 120, 2.0, 1.0),
        "sous_type": "appartement", "etage": 3.0, "etage_source": "champ",
        "zone": "Ennasr", "delegation_site": "Ariana Ville", "gouvernorat": "Ariana",
        "latitude": 36.86, "longitude": 10.16, "gps_precision": "approximative",
        "anciennete_annonce_jours": 30.0,
        "titre": "S+2 à vendre", "description": "",
        "etat_bien": "Bon état / habitable", "annonceur_pro": pd.Series([True] * n, dtype=object),
        "standing": np.nan,  # never published -> dropped
    })
    for a in I.AMENITIES:
        df[a] = pd.Series([True] * n, dtype=object)  # as read from the CSV
    return df


def test_imputer_fills_flags_and_drops():
    df = frame()
    holes = [0, 1, 2]
    df.loc[holes, ["nb_chambres", "salles_de_bain", "etage", "latitude", "longitude",
                   "anciennete_annonce_jours", "etat_bien", "annonceur_pro", "ascenseur"]] = np.nan
    df.loc[0, "description"] = "Immeuble sans ascenseur"
    out, counts = I.Imputer().fit(df).transform(df)

    assert "standing" not in out and "chambres" not in out and "s_plus_n" not in out
    assert out[["nb_chambres", "salles_de_bain", "etage", "latitude", "anciennete_annonce_jours"]].notna().all().all()
    assert out.loc[holes, "nb_chambres_imputee"].all() and not out.loc[3:, "nb_chambres_imputee"].any()
    assert (out.loc[holes, "etage_source"] == "imputee").all() and out.loc[0, "etage"] == 3
    assert (out.loc[holes, "gps_precision"] == "centre_zone").all() and out.loc[0, "latitude"] == pytest.approx(36.86)
    assert out.loc[0, "ascenseur"] == "non" and out.loc[1, "ascenseur"] == "inconnu" and out.loc[5, "ascenseur"] == "oui"
    assert out.loc[0, "etat_bien"] == "inconnu" and out.loc[0, "annonceur_pro"] == "inconnu"
    assert counts["nb_chambres"] == 3 and counts["ascenseur_depuis_texte"] == 1


def test_imputer_never_uses_the_price():
    df = frame()
    df.loc[[0, 1], ["nb_chambres", "salles_de_bain", "etage"]] = np.nan
    shuffled = df.assign(prix_dt=df["prix_dt"].sample(frac=1, random_state=1).to_numpy())
    a, _ = I.Imputer().fit(df).transform(df)
    b, _ = I.Imputer().fit(shuffled).transform(shuffled)
    cols = [c for c in a.columns if c != "prix_dt"]
    pd.testing.assert_frame_equal(a[cols], b[cols])


def test_fit_on_train_transform_on_test():
    train, test = frame(seed=1), frame(n=5, seed=2)
    test.loc[:, "salles_de_bain"] = np.nan
    out, _ = I.Imputer().fit(train).transform(test)
    assert out["salles_de_bain"].notna().all() and out["salles_de_bain_imputee"].all()
