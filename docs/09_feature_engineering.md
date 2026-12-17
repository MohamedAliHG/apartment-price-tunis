# 09 — Construction de variables (partie 1)

Dans CRISP-DM, la phase de préparation des données comprend la **construction de variables** (*construct data*). Ce
document décrit les variables construites en partie 1, après l'imputation ([08](08_imputation.md)).

- **Entrée** : `data/cleaned/data-imputed.csv` (3 993 × 48). Jamais modifiée.
- **Code** : `cleaning/feature_engineering.py` ; tests dans `tests/test_feature_engineering.py`.
- **Commande** : `.venv/Scripts/python -m cleaning.feature_engineering`.
- **Sortie** : `data/cleaned/data-features.csv` (**3 993 × 61**) et `feature_engineering_log.json`.

## Variables ajoutées

| Variable | Définition | Justification (notebook 07) |
|---|---|---|
| `log_prix` | ln(`prix_dt`) | **cible de modélisation** : le prix est très asymétrique (asymétrie 2,37), son logarithme est presque normal (0,12) |
| `log_surface` | ln(`surface_m2`) | le prix est presque proportionnel à la surface : relation linéaire en log-log (pente 0,97) |
| `nb_equipements` | nombre d'équipements à « oui » (0 à 11 ; médiane 5) | résume les 11 équipements ; corrélé au prix au m² (ρ = 0,35) |
| `zone_groupee` | la zone, ou « Autre <gouvernorat> » si la zone a moins de 10 annonces | 54 des 95 zones ont moins de 10 annonces : 95 → 45 modalités, 203 annonces regroupées (Tunis 99, Ariana 49, Ben Arous 44, Manouba 11) |
| `sous_type_*` (5) | codage disjonctif (0/1) de `sous_type` | variable catégorielle utilisable par tous les modèles |
| `gouvernorat_*` (4) | codage disjonctif (0/1) de `gouvernorat` | idem |

Les indicateurs d'imputation (`nb_chambres_imputee`, `salles_de_bain_imputee`, `anciennete_imputee`,
`coordonnees_imputees`) sont déjà des variables 0/1 et sont conservés.

## Pourquoi pas de fuite de la cible

Chaque variable se calcule **ligne par ligne** (log, comptage, codage disjonctif) ou à partir d'**effectifs**
(regroupement des zones rares). Le prix n'est jamais utilisé, sauf pour la cible `log_prix` elle-même : un test le
vérifie. On peut donc les calculer une fois sur tout le tableau.

Le prix au m² n'est **pas** une variable explicative : il contient la cible.

## Laissé pour la partie 2 (dans la validation croisée)

Ces transformations apprennent quelque chose de la cible ou de la distribution, et doivent donc être apprises sur
l'échantillon d'apprentissage de chaque pli :

- encodage de `zone_groupee` par la cible (*target encoding*), ou codage disjonctif ;
- standardisation des variables numériques (modèles linéaires, k plus proches voisins) ;
- sélection de variables.

Les modèles linéaires devront aussi retirer une modalité de chaque codage disjonctif (`drop="first"`), pour éviter
une colinéarité parfaite. Les arbres n'en ont pas besoin.
