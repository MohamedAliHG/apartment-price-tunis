# Prédiction du prix de vente des appartements du Grand Tunis

Projet Data Mining (INSAT, GL4, module Machine Learning & Data Mining, 2026-2027), méthode CRISP-DM.
Annonces de vente d'appartements à Tunis, Ariana, Ben Arous et Manouba, collectées le 17/12/2026 sur cinq sites
(Mubawab, Tayara, Tecnocasa, Menzili, affare).

## Chaîne de traitement (partie 1)

![Chaîne de traitement : collecte, nettoyage, imputation, analyse descriptive](rapport/figures/pipeline.png)

Source modifiable : [`rapport/pipeline.excalidraw`](rapport/pipeline.excalidraw) (à ouvrir sur excalidraw.com).

| Étape | Code | Sortie | Documentation |
|---|---|---|---|
| Collecte | `collecte/` (Scrapy) | `data/raw/`, puis `data/csv/` (7 172 annonces) | `docs/01` à `docs/06` |
| Nettoyage | `python -m cleaning.run` | `data/cleaned/data-cleaned.csv` (3 993 × 53) | `docs/07_nettoyage.md` |
| Imputation | `python -m cleaning.imputation` | `data/cleaned/data-imputed.csv` (3 993 × 48) | `docs/08_imputation.md` |
| Construction de variables | `python -m cleaning.feature_engineering` | `data/cleaned/data-features.csv` (3 993 × 61) | `docs/09_feature_engineering.md` |
| Analyse descriptive | `notebooks/07_analyse_descriptive.ipynb` | `rapport/figures/` | `rapport/rapport.tex` |

## Installation

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Windows (Linux/macOS : .venv/bin/python)
.venv/Scripts/python -m pytest                              # tests
```

## Équipe

Mohamed Ali Hajam Gabsi, Hazem Khriji, Ahmed Ben Arbia. Encadrante : Mme Sana Hamdi.
