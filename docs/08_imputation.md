# 08 — Valeurs manquantes : de `data-cleaned.csv` à `data-imputed.csv`

Ce document décrit le traitement des valeurs manquantes appliqué après le nettoyage ([07](07_nettoyage.md)).
Suite : construction de variables ([09](09_feature_engineering.md)).

- **Entrée** : `data/cleaned/data-cleaned.csv` (3 993 lignes, 53 colonnes). Jamais modifiée.
- **Mesures** : `notebooks/07_analyse_descriptive.ipynb` §1 (manquants avant / après, validation des règles « texte »,
  distributions avant / après).
- **Code** : `cleaning/imputation.py` ; tests dans `tests/test_imputation.py`.
- **Commande** : `.venv/Scripts/python -m cleaning.imputation` (Linux/macOS : `.venv/bin/python`). Déterministe.

---

## 1. Fichiers produits (`data/cleaned/`)

| Fichier | Contenu |
|---|---|
| `data-imputed.csv` | **3 993 lignes, 48 colonnes**, sans valeur vide dans les variables explicatives |
| `dictionnaire_imputed.csv` | une ligne par colonne : description et taux de remplissage |
| `imputation_log.json` | seuils, colonnes retirées, nombre de valeurs imputées par règle, statistiques apprises |

Restent vides, par construction : `quartier_site`, `date_publication` (Menzili), `delegation_site` (1 ligne) et
`description` (1 ligne). Ce sont des métadonnées ou du texte, pas des variables du modèle.

---

## 2. Nature des manquants

Presque tous les manquants sont **structurels** : la valeur manque parce que **le site ne publie pas le champ**, pas
par oubli (Tayara : aucun équipement ; affare et Tayara : aucune coordonnée ; Tecnocasa : ni chambres ni salles de
bain ; Menzili : aucune date). Le manque dépend donc de la source. On en tire deux principes :

1. On n'invente pas une valeur qu'aucune information ne soutient. Un équipement non publié et non mentionné reste
   « inconnu », sauf si les données montrent que l'absence de mention veut presque toujours dire « absent ».
2. On signale chaque valeur imputée (colonne `*_imputee`, `etage_source = imputee`, `gps_precision = centre_*`) pour
   que l'analyse et les modèles puissent la distinguer d'une valeur observée.

---

## 3. Règles, dans l'ordre d'application

| Variable | Manquant | Règle | Valeurs imputées |
|---|---|---|---|
| `zone` | 0,1 % | zone tirée de la délégation (table `cleaning/zones.csv`) | 2 |
| Équipements (11) | 25 à 92 % | valeur du site, sinon titre et description (§3.1), sinon « inconnu » | voir §3.1 |
| `etat_bien`, `annonceur_pro` | 41 %, 10 % | modalité « inconnu » | 1 652, 383 |
| `nb_chambres` | 1,3 % | médiane de la tranche de surface (5 quantiles) | 50 |
| `salles_de_bain` | 15 % | médiane du groupe chambres (plafonné à 4) × tranche de surface ; sinon chambres seules ; sinon globale | 612 |
| `etage` | 40 % | médiane du sous-type (penthouse 6, duplex 1, autres 2) | 1 601 |
| `anciennete_annonce_jours` | 3,3 % | médiane globale (99 jours) : Menzili ne publie aucune date | 132 |
| `latitude`, `longitude` | 25 % | centre (médiane) de la zone, sinon de la délégation, sinon du gouvernorat | 966 / 12 / 22 |

Une médiane n'est retenue que pour un groupe d'au moins 10 annonces (3 annonces pour un centre géographique). Sinon
on passe au niveau suivant. Les valeurs entières (chambres, salles de bain, étage) sont arrondies.

### 3.1 Équipements

Ordre de priorité : **valeur publiée par le site** → **négation dans le texte** (« sans ascenseur », « non meublé »)
= non → **mention dans le texte** = oui → **absence de mention** = non → « inconnu ».

Les deux dernières règles ne s'appliquent que si elles sont fiables. On les a mesurées sur les annonces où le site
publie l'équipement (notebook 07 §1.2) :

| Équipement | P(oui \| mention) | P(oui \| pas de mention) | Mention → oui | Pas de mention → non | Exactitude de la règle |
|---|---|---|---|---|---|
| ascenseur | 0,81 | 0,54 | oui | — | 0,93 |
| parking | 0,94 | 0,23 | oui | — | 0,95 |
| terrasse | 0,94 | 0,55 | oui | — | 0,94 |
| balcon | 0,82 | 0,47 | oui | — | 0,82 |
| jardin | **0,58** | 0,04 | — (« vue sur jardin ») | oui | 0,96 |
| piscine | 0,97 | 0,02 | oui | oui | 0,98 |
| climatisation | 0,93 | 0,61 | oui | — | 0,93 |
| chauffage | 1,00 | 0,69 | oui | — | 1,00 |
| cuisine équipée | 0,88 | 0,66 | oui | — | 0,88 |
| sécurité | 0,82 | 0,59 | oui | — | 0,82 |
| meublé | 0,93 | 0,02 | oui | oui | 0,98 |

Seuils : mention → oui si P(oui | mention) ≥ 0,80 ; pas de mention → non si P(oui | pas de mention) ≤ 0,05. Les
équipements sont codés **oui / non / inconnu**. Après imputation, la part d'« inconnu » va de 0 % (piscine, meublé) à
27 % (terrasse), et 54 % pour le balcon.

### 3.2 Colonnes retirées

- **Trop vides** (plus de `SPARSE_MAX` = 60 % de vide après les règles ci-dessus) : `annee_construction` (90 %),
  `etat_chantier` (94 %), `livraison` (94 %), `orientation` (81 %), `standing` (84 %), `tranche_age` (68 %),
  `type_sol` (73 %). Chacune n'est publiée que par un site (Mubawab, ou Tecnocasa). Imputer 70 à 94 % des valeurs
  reviendrait à fabriquer la variable. Elles restent disponibles dans `data-cleaned.csv`.
- **Redondantes** : `chambres` et `s_plus_n`, résumées par `nb_chambres` (étape 3 du nettoyage).

---

## 4. Fuite de la cible et réutilisation dans la partie 2

- Le prix (`prix_dt`) n'est **jamais** utilisé pour imputer (test `test_imputer_never_uses_the_price`). Les règles
  « texte » cherchent des mots (équipements), pas des montants.
- Les statistiques (médianes, tranches, centres) sont apprises par `Imputer.fit` et appliquées par
  `Imputer.transform`. Pour les modèles, il faut **apprendre l'imputation sur l'échantillon d'apprentissage seulement**
  (dans chaque pli de validation croisée) :

```python
from cleaning.imputation import Imputer
imp = Imputer().fit(train)              # train / test : lignes de data-cleaned.csv
train_imp, _ = imp.transform(train)
test_imp, _ = imp.transform(test)
```

`data-imputed.csv` (statistiques apprises sur les 3 993 lignes) sert à l'analyse descriptive de la partie 1.

---

## 5. Points d'attention

- **Étage** : 40 % imputés, presque tous à 2. Cela crée un pic artificiel ; utiliser `etage_source != "imputee"`
  pour étudier l'étage. Il n'a de toute façon aucun lien avec le prix au m² (ρ = −0,08).
- **Coordonnées imputées** (1 000 lignes) : elles sont précises au niveau de la zone, pas plus. `gps_precision` le dit.
- **« inconnu » dépend de la source** : `etat_bien = inconnu` signifie presque toujours « annonce hors Mubawab ».
  Ce n'est pas une information sur le bien.
