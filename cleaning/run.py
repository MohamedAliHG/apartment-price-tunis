"""Clean the transmitted CSVs (data/csv) into data/cleaned.

    .venv/Scripts/python -m cleaning.run          # Windows   (Linux/macOS: .venv/bin/python)

Reads only data/csv/<source>_annonces.csv (never modified). Writes:
    data/cleaned/<source>_cleaned.csv     one per source, same columns everywhere
    data/cleaned/data-cleaned.csv         all sources together
    data/cleaned/dictionnaire_cleaned.csv one line per column
    data/cleaned/lignes_retirees.csv      every dropped ad with the rule that dropped it
    data/cleaned/cleaning_log.json        counts per rule and per source, thresholds used
Deterministic: the same input gives the same output.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from . import config as C
from .duplicates import remove_duplicates
from .features import clean_features
from .location import clean_location
from .log import CleaningLog
from .price import check_price_per_m2, clean_price
from .scope import select_scope
from .size import clean_rooms, clean_surface

# (output column, internal column, description). Order = column order of the output files.
COLUMNS = [
    # traceability
    ("source", "source", "Site d'origine."),
    ("id_annonce", "id_annonce", "Identifiant de l'annonce sur le site (texte)."),
    ("url", "url", "URL de la fiche."),
    ("passage", "passage", "Exécution de collecte (Mubawab : principal le matin, complement l'après-midi)."),
    ("fichier_jsonl", "fichier_jsonl", "Export brut de référence (data/raw)."),
    ("ligne_jsonl", "ligne_jsonl", "Ligne de l'enregistrement complet dans ce JSONL."),
    ("date_collecte", "date_collecte_fiche", "Date et heure UTC de lecture de la fiche."),
    ("decision_origine", "clean__decision_origine", "« retenir » ou « a_verifier_repris » (vente confirmée par le texte, notebook 05)."),
    # target
    ("prix_dt", "clean__prix_dt", "CIBLE. Prix demandé en dinars (DT)."),
    ("prix_regle", "clean__prix_regle", "« brut », « x1000_milliers_texte » (11–999 + milliers dans le texte) ou « div1000_millimes » (≥ 100 M)."),
    # size and type
    ("surface_m2", "clean__surface_m2", "Surface en m² (20–1 000). Habitable ou totale : non précisé par les sites."),
    ("surface_source", "clean__surface_source", "« champ » (champ structuré) ou « texte » (lue dans le titre / la description)."),
    ("s_plus_n", "clean__s_plus_n", "n de « S+n » (n chambres + 1 salon) ; studio = 0. Champ du site, sinon titre."),
    ("chambres", "clean__chambres", "Nombre de chambres déclaré (0–8). Absent pour Tecnocasa."),
    ("nb_chambres", "clean__nb_chambres", "Chambres retenues : s_plus_n s'il est connu, sinon chambres."),
    ("salles_de_bain", "clean__salles_de_bain", "Salles de bain (1–6)."),
    ("sous_type", "clean__sous_type", "appartement, duplex, triplex, penthouse ou studio (règle P1 de la collecte)."),
    # location
    ("gouvernorat", "clean__gouvernorat", "Tunis, Ariana, Ben Arous ou Manouba (gouvernorat de référence de la collecte)."),
    ("zone", "clean__zone", "Quartier / zone harmonisé entre sources (cleaning/zones.csv)."),
    ("delegation_site", "clean__delegation_site", "Délégation ou ville telle que publiée (niveau variable selon le site)."),
    ("quartier_site", "clean__quartier_site", "Quartier tel que publié."),
    ("latitude", "clean__latitude", "Latitude, vide hors Grand Tunis. Souvent le centre du quartier (voir gps_precision)."),
    ("longitude", "clean__longitude", "Longitude, vide hors Grand Tunis."),
    ("gps_precision", "clean__gps_precision", "« exacte » (Tecnocasa exact), « approximative » (centre de quartier possible) ou vide."),
    ("conflit_gouvernorat", "clean__conflit_gouvernorat", "Une localité citée relève d'un autre gouvernorat (signalement de la collecte, référentiel non validé)."),
    # building
    ("etage", "clean__etage", "Étage (0 = rez-de-chaussée, -1 = sous-sol)."),
    ("etage_source", "clean__etage_source", "« champ » (Mubawab, Tecnocasa) ou « texte » (ordinal explicite dans le titre / la description)."),
    ("etat_bien", "clean__etat_bien", "État du logement (Mubawab)."),
    ("etat_chantier", "clean__etat_chantier", "État du chantier, programmes neufs (Mubawab)."),
    ("tranche_age", "clean__tranche_age", "Âge du bien par tranche (Mubawab)."),
    ("annee_construction", "clean__annee_construction", "Année de construction (Tecnocasa)."),
    ("livraison", "clean__livraison", "Mois de livraison AAAA-MM, programmes neufs (Mubawab)."),
    ("standing", "clean__standing", "haut, moyen, populaire, ancien (Mubawab, Tecnocasa)."),
    ("type_sol", "clean__type_sol", "Revêtement de sol (Mubawab)."),
    ("orientation", "clean__orientation", "Orientation (Mubawab)."),
    # amenities
    *[(a, f"clean__{a}", f"Équipement « {a} » : True / False ; vide si la source ne le publie pas.")
      for a in ["ascenseur", "parking", "terrasse", "balcon", "jardin", "piscine", "climatisation", "chauffage",
                "cuisine_equipee", "securite", "meuble"]],
    # listing
    ("annonceur_pro", "clean__annonceur_pro", "Annonceur professionnel (agence, boutique) ; vide si inconnu."),
    ("date_publication", "clean__date_publication", "Date affichée par le site (sens différent selon le site : publication ou republication). Absente pour Menzili."),
    ("anciennete_annonce_jours", "clean__anciennete_annonce_jours", "Jours entre date_publication et la collecte (17/12/2026)."),
    ("nb_images", "clean__nb_images", "Nombre de photos (Tecnocasa : toujours 1)."),
    ("nb_doublons_retires", "clean__nb_doublons_retires", "Nombre d'annonces identiques de la même source retirées au profit de celle-ci."),
    # text (may quote the price: mask amounts before deriving features)
    ("titre", "clean__titre", "Titre, texte brut. ⚠ peut citer le prix (fuite) : masquer les montants avant usage."),
    ("description", "clean__description", "Description, balises HTML retirées. ⚠ peut citer le prix (fuite)."),
]


def load() -> pd.DataFrame:
    frames = [pd.read_csv(C.CSV_DIR / f"{s}_annonces.csv", dtype={"id_annonce": str}, low_memory=False)
              for s in C.SOURCES]
    return pd.concat(frames, ignore_index=True, sort=False)


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, CleaningLog]:
    log = CleaningLog()
    df = select_scope(raw.copy(), log)
    df = clean_price(df, log)
    df = clean_surface(df, log)
    df = check_price_per_m2(df, log)
    df = clean_rooms(df, log)
    df = clean_location(df, log)
    df = clean_features(df, log)
    df = remove_duplicates(df, log)
    log.count(df, "sortie")
    out = df[[internal for _, internal, _ in COLUMNS]].copy()
    out.columns = [name for name, _, _ in COLUMNS]
    out = out.sort_values(["source", "id_annonce"]).reset_index(drop=True)
    return out, log


def write(out: pd.DataFrame, log: CleaningLog) -> None:
    C.OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv = dict(index=False, encoding="utf-8", lineterminator="\n")
    for source in C.SOURCES:
        out[out["source"] == source].to_csv(C.OUT_DIR / f"{source}_cleaned.csv", **csv)
    out.to_csv(C.OUT_DIR / "data-cleaned.csv", **csv)
    pd.DataFrame(COLUMNS, columns=["colonne", "interne", "description"]).drop(columns="interne").assign(
        remplissage=lambda d: d["colonne"].map(lambda c: f"{out[c].notna().mean():.0%}")
    ).to_csv(C.OUT_DIR / "dictionnaire_cleaned.csv", **csv)
    log.dropped_rows().sort_values(["source", "id_annonce"]).to_csv(C.OUT_DIR / "lignes_retirees.csv", **csv)

    thresholds = {k: v for k, v in vars(C).items() if k.isupper() and isinstance(v, (int, float, str, dict, list))
                  and not k.endswith("_DIR")}
    summary = {
        "genere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entree": "data/csv/<source>_annonces.csv",
        "lignes_sortie": int(len(out)),
        "par_source": {k: int(v) for k, v in out["source"].value_counts().items()},
        "seuils": thresholds,
        "etapes": log.steps,
    }
    (C.OUT_DIR / "cleaning_log.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    out, log = clean(load())
    write(out, log)
    pd.set_option("display.width", 200)
    print(log.as_table().fillna(0).to_string(index=False))
    print(f"\n{len(out)} lignes -> {C.OUT_DIR}")


if __name__ == "__main__":
    main()
