"""Tests of the cleaning rules (cleaning/), offline, on small hand-made tables."""
import json

import numpy as np
import pandas as pd
import pytest

from cleaning.duplicates import remove_duplicates
from cleaning.features import delivery_month, explicit_bool, floor_from_text, floor_number
from cleaning.location import load_zones
from cleaning.log import CleaningLog
from cleaning.price import clean_price
from cleaning.scope import rescued_a_verifier
from cleaning.size import surface_from_text
from cleaning.text import clean_text, first_number, norm_key


# --- text helpers -----------------------------------------------------------------------
@pytest.mark.parametrize("value, expected", [
    ("465 000 TND", 465000.0), (350000.0, 350000.0), ("82,5 m²", 82.5), ("Prix à consulter", None),
    (None, None), (np.nan, None), ("—", None), ("-11", -11.0),
])
def test_first_number(value, expected):
    assert first_number(value) == expected


def test_norm_key_and_clean_text():
    assert norm_key("L'Aouina") == "l aouina"
    assert norm_key("Radès") == norm_key("Rades") == "rades"
    assert clean_text("<p>À vendre &amp; S+2</p><p>2ème</p>") == "À vendre & S+2 2ème"


# --- price ------------------------------------------------------------------------------
def price_frame(rows):
    base = {"source": "tayara", "devise": None, "titre": "A vendre S+2", "description": "",
            "coherence_montants_dt_cites": None}
    df = pd.DataFrame([base | r for r in rows])
    df["id_annonce"] = [str(i) for i in range(len(df))]
    return df


def test_price_rules():
    df = price_frame([
        {"prix": "Prix à consulter"},                                     # 0 dropped: no price
        {"prix": 0},                                                      # 1 dropped: placeholder
        {"prix": 185, "description": "Prix : 185 MD"},                    # 2 x1000 (thousands in text)
        {"prix": 350, "coherence_montants_dt_cites": json.dumps([350000.0])},  # 3 x1000 (quoted amount)
        {"prix": 185},                                                    # 4 dropped: no evidence
        {"prix": 185, "description": "185 md, à louer"},                  # 5 dropped: rent words
        {"prix": 1500},                                                   # 6 dropped: rent-like
        {"prix": 450_000_000},                                            # 7 /1000 (millimes)
        {"prix": 12_000_000},                                             # 8 dropped: unit unknown
        {"prix": 250_000},                                                # 9 kept as is
        {"prix": 120_000, "devise": "EUR"},                               # 10 dropped: EUR
    ])
    log = CleaningLog()
    out = clean_price(df, log).set_index("id_annonce")
    assert sorted(out.index) == ["2", "3", "7", "9"]
    assert out.loc["2", "clean__prix_dt"] == 185_000 and out.loc["2", "clean__prix_regle"] == "x1000_milliers_texte"
    assert out.loc["3", "clean__prix_dt"] == 350_000
    assert out.loc["7", "clean__prix_dt"] == 450_000 and out.loc["7", "clean__prix_regle"] == "div1000_millimes"
    assert out.loc["9", "clean__prix_regle"] == "brut"
    rules = log.dropped_rows().set_index("id_annonce")["regle"]
    assert rules["0"] == rules["1"] == "prix_absent"
    assert rules["4"] == rules["5"] == "prix_unite_ambigue"
    assert rules["6"] == "prix_ordre_loyer"
    assert rules["8"] == "prix_aberrant"
    assert rules["10"] == "prix_devise_eur"


# --- scope ------------------------------------------------------------------------------
def test_a_verifier_rescued_only_when_text_says_sale():
    base = {"decision": "a_verifier", "vente_statut": "a_verifier", "appartement_statut": "oui",
            "grand_tunis_statut": "oui", "prix_categorie_valeur": "plausible_vente", "description": ""}
    df = pd.DataFrame([
        base | {"titre": "A vendre S+3 au Bardo"},                      # sale words only -> rescued
        base | {"titre": "A louer S+3 au Bardo"},                       # rent words -> not rescued
        base | {"titre": "A vendre ou à louer S+2"},                    # both -> not rescued
        base | {"titre": "A vendre S+3", "prix_categorie_valeur": "ordre_de_loyer"},
        base | {"titre": "A vendre étage de villa", "appartement_statut": "a_verifier"},
    ])
    assert rescued_a_verifier(df).tolist() == [True, False, False, False, False]


# --- surface and floor ------------------------------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("Appartement S+2 de 98 m² au 2ème étage", 98.0),
    ("superficie 120m2, terrasse", 120.0),
    ("S+3 de 140 m², soit 140 m2 habitables", 140.0),     # same value twice: unambiguous
    ("S+3 de 140 m² + terrasse de 30 m²", None),          # two values: ambiguous
    ("à 200 m de la plage", None),                        # a distance, not a surface
    ("studio de 12 m²", None),                            # below 20 m²
])
def test_surface_from_text(text, expected):
    assert surface_from_text(text) == expected


@pytest.mark.parametrize("value, expected", [
    ("1er", 1), ("2ème", 2), ("Terre", 0), ("3 (étage moyen)", 3), ("-1 (étage sot)", -1), ("Sot", -1),
])
def test_floor_number(value, expected):
    assert floor_number(value) == expected


@pytest.mark.parametrize("value", ["Moyen", "Bas", "Elevé", "Dernier", None])
def test_floor_without_number_is_missing(value):
    assert np.isnan(floor_number(value))


@pytest.mark.parametrize("text, expected", [
    ("Appartement S+2 au 3ème étage avec ascenseur", 3),
    ("A vendre s1 borj louzir 3eme étage", 3),
    ("situé au deuxième étage d'une résidence", 2),
    ("S+2 1er étage, résidence R+4", 1),                              # R+4 is the building
    ("appartement S+3 situé au rez-de-chaussée avec jardin", 0),
    ("S+2 au RDC", 0),
    ("immeuble de 5 étages", None),                                   # cardinal: the building
    ("la résidence dispose au rdc d'un local syndic", None),          # ground floor of the building
    ("Etage de villa, rez de chaussée de villa", None),
    ("deux appartements au 1er et au 2ème étage", None),              # two values: ambiguous
    ("au 2ème étage ... situé au 2e étage", 2),                       # same value twice
])
def test_floor_from_text(text, expected):
    value = floor_from_text(text)
    assert (np.isnan(value) if expected is None else value == expected)


def test_delivery_month_and_explicit_bool():
    assert delivery_month("décembre 2028") == "2028-12"
    assert delivery_month("Livraison: mars 2027") == "2027-03"
    assert delivery_month("bientôt") is None
    assert [explicit_bool(v) for v in ["oui", "Non", "Oui", "Centrale (Gaz)", None]] == [True, False, True, True, None]


# --- location ---------------------------------------------------------------------------
def test_zone_table():
    zones = load_zones()
    assert zones["l aouina"] == zones["el aouina"] == zones["aouina 2"] == "Aouina"
    assert zones["rades"] == zones["chouchet rades"] == "Rades"
    assert zones["les berges du lac 1"] != zones["les berges du lac 2"]
    assert zones["autres villes"] == ""


# --- duplicates -------------------------------------------------------------------------
def dup_frame(rows):
    base = {"source": "tayara", "clean__prix_dt": 200000.0, "clean__surface_m2": 60.0, "clean__nb_chambres": 1.0,
            "clean__zone": "Medina Jedida", "clean__etage": np.nan, "clean__titre": "Appartement S+1 direct promoteur",
            "clean__description": "x" * 100, "images_json": None, "clean__date_publication": "2026-11-01"}
    df = pd.DataFrame([base | r for r in rows])
    df["id_annonce"] = [str(i) for i in range(len(df))]
    return df


def test_same_ad_reposted_is_removed_once():
    df = dup_frame([{}, {"clean__date_publication": "2026-11-10"}, {"clean__date_publication": "2026-11-20"}])
    out = remove_duplicates(df, CleaningLog())
    assert len(out) == 1 and out["id_annonce"].iloc[0] == "2"   # the most recent is kept
    assert out["clean__nb_doublons_retires"].iloc[0] == 2


def test_not_duplicates():
    df = dup_frame([
        {"clean__etage": 1.0}, {"clean__etage": 2.0},                         # same programme, other floor
        {"clean__prix_dt": 210000.0},                                         # other price
        {"clean__titre": "Autre texte que personne ne copie", "clean__description": "y" * 100,
         "clean__surface_m2": 75.0},
    ])
    out = remove_duplicates(df, CleaningLog())
    assert len(out) == 4


def test_generic_title_is_not_evidence():
    df = dup_frame([{"clean__titre": "Appartement a vendre", "clean__description": "a" * 100},
                    {"clean__titre": "Appartement a vendre", "clean__description": "b" * 100}])
    assert len(remove_duplicates(df, CleaningLog())) == 2
