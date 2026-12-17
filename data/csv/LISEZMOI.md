# CSV de la collecte complète du 17/12/2026

Un fichier par source : `<source>_annonces.csv` (toutes les annonces, avec leur statut) et `<source>_retenir.csv`
(seulement `decision = retenir`). Une ligne par annonce. Valeurs d'origine des sites : **aucune correction,
conversion, imputation ni déduplication entre sources**. Information absente = cellule vide.

- Colonnes : `dictionnaire_colonnes.csv` (description, emplacements par ordre de priorité, dépendance à la cible,
  remplissage par source).
- Fichiers sources et empreintes : `manifeste.json`. Référence : les JSONL de `data/raw/<source>/`
  (colonnes `fichier_jsonl` et `ligne_jsonl`).
- Lecture : UTF-8, virgule ; pandas : `pd.read_csv(f, dtype={'id_annonce': str}, low_memory=False)`.
- Explications complètes (choix de la valeur principale, statuts, points d'attention) :
  `docs/06_donnees_transmises.md` ; résultats et limites de la collecte : `docs/05_collecte.md` §8.

Régénération : `.venv/bin/python -m collecte.export_csv --horodatage 20261217-092439 --complement 20261217-115131`
