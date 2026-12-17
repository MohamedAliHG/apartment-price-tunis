# 07 — Nettoyage : de `data/csv` à `data/cleaned`

Ce document décrit le jeu nettoyé et les règles qui le produisent. Il s'adresse à la personne qui fera l'EDA et
les modèles.

- **Entrée** : `data/csv/<source>_annonces.csv` (collecte du 17/12/2026, [06](06_donnees_transmises.md)). Jamais modifiée.
- **Exploration** : `notebooks/00…06` (lecture seule). Chaque règle ci-dessous y est mesurée ; chaque notebook se termine
  par ses constats et la règle proposée.
- **Code** : paquet `cleaning/`, une étape par module ; seuils dans `cleaning/config.py` ; tests dans `tests/test_cleaning.py`.
- **Commande** : `.venv/Scripts/python -m cleaning.run` (Linux/macOS : `.venv/bin/python`). Le résultat est déterministe.
- **Suite** : les valeurs manquantes sont traitées ensuite, dans `data/cleaned/data-imputed.csv` ([08](08_imputation.md)).

---

## 1. Fichiers produits (`data/cleaned/`)

| Fichier | Contenu |
|---|---|
| `<source>_cleaned.csv` | annonces nettoyées d'une source ; mêmes colonnes pour toutes les sources |
| `data-cleaned.csv` | les cinq sources réunies (**3 993 lignes, 53 colonnes**) |
| `dictionnaire_cleaned.csv` | une ligne par colonne : description et taux de remplissage |
| `lignes_retirees.csv` | chaque annonce retirée (`source`, `id_annonce`) et la règle qui l'a retirée |
| `cleaning_log.json` | nombre de lignes retirées ou modifiées par règle et par source ; seuils utilisés |

Lecture : UTF-8, virgule ; pandas : `pd.read_csv(f, dtype={"id_annonce": str})`. Chaque ligne garde `fichier_jsonl` et
`ligne_jsonl` pour retrouver l'enregistrement brut complet.

---

## 2. Bilan

| Étape | Règle | Lignes | Mubawab | Tayara | Tecnocasa | Menzili | affare |
|---|---|---|---|---|---|---|---|
| Entrée | | 7 172 | 3 302 | 2 883 | 404 | 164 | 419 |
| Périmètre | `exclure` (location, autre bien, hors Grand Tunis) | −1 949 | −43 | −1 888 | 0 | −11 | −7 |
| | `a_verifier` non repris | −181 | −108 | −52 | 0 | −2 | −19 |
| Prix | devise EUR | −1 | −1 | | | | |
| | prix absent (« à consulter », vide, ≤ 10) | −737 | −588 | −104 | 0 | −6 | −39 |
| | 11–999 sans preuve de milliers | −68 | | −55 | | | −13 |
| | 1 000–29 999 (ordre d'un loyer) | −21 | −1 | −17 | | −2 | −1 |
| | > 5 M DT ou < 30 000 après conversion | −2 | −2 | | | | |
| Surface | aucune surface valide | −143 | −50 | −64 | 0 | −11 | −18 |
| Contrôle | prix/m² hors [500 ; 15 000] | −5 | −2 | −3 | | | |
| Doublons | règle stricte | −72 | −11 | −55 | 0 | 0 | −6 |
| **Sortie** | | **3 993** | **2 496** | **645** | **404** | **132** | **316** |

Valeurs modifiées sans retirer de ligne : 25 `a_verifier` repris comme ventes, 25 prix ×1 000, 12 prix ÷1 000,
35 surfaces lues dans le texte, 965 étages lus dans le texte, 20 nombres de chambres et 29 de salles de bain mis à vide,
37 coordonnées hors Grand Tunis mises à vide.

---

## 3. Règles, dans l'ordre d'application

### 3.1 Périmètre ([notebook 05](../notebooks/05_review_a_verifier.ipynb))

- `exclure` → retiré.
- `a_verifier` → retiré, **sauf** quand seul le contrôle « vente » est incertain (appartement et Grand Tunis = `oui`),
  que le titre ou la description contient des mots de vente **et aucun** mot de location, et que le prix est dans la
  gamme d'une vente. Cas type : annonce Tayara dont le champ « Type de transaction » dit « À Louer » alors que le titre
  dit « À vendre ». 25 annonces reprises (`decision_origine = a_verifier_repris`).
- Les autres `a_verifier` sont des locations, des étages ou rez-de-chaussée de villa (règle P2), des villas, des bureaux,
  des projets Mubawab `/fr/p/` ou des localités hors référentiel.

### 3.2 Prix, la cible ([notebook 01](../notebooks/01_price.ipynb) ; [02 §3.3](02_inventaire_donnees.md))

| Valeur lue | Traitement | `prix_regle` |
|---|---|---|
| non numérique, vide, ≤ 10 | retiré | |
| 11–999 **et** milliers attestés par le texte (« 205 MD », « mdt », « mille », ou montant cité = prix × 1 000) **et** aucun mot de location | × 1 000 | `x1000_milliers_texte` |
| 11–999 sans cette preuve | retiré (règle de la doc, décision du groupe) | |
| 1 000–29 999 | retiré (loyers mensuels) | |
| ≥ 100 000 000 | ÷ 1 000 : prix saisi en millimes (ex. 450 000 000 ↔ « 450 000 DT » dans le texte) | `div1000_millimes` |
| 5 000 000 – 99 999 999 | retiré (unité inconnue) | |
| devise EUR | retiré | |

Puis, une fois la surface nettoyée, **contrôle** : prix/m² hors [500 ; 15 000] DT/m² → retiré (erreur d'unité restante).
Le prix au m² ne sert qu'à ce contrôle : il n'est pas dans le fichier de sortie.

### 3.3 Surface, chambres, salles de bain ([notebook 02](../notebooks/02_surface_rooms.ipynb))

- **Surface** valide dans [20 ; 1 000] m². Sinon (« 0 », « 1 », « — », 6 485 au lieu de 64,85, prix saisi dans la
  surface…), surface lue dans le texte **si le texte en donne une seule** (« 120 m² », « 98 m2 » ; un « 200 m » seul est une
  distance, pas une surface) ; sinon la ligne est **retirée** (décision du groupe).
- **`s_plus_n`** : n lu par la collecte (champ « Sous-type » / « PIÈCES », sinon titre) ; studio = 0.
- **`chambres`** : valeur déclarée si 0–8 ; 0 alors que S+n ≥ 1 → vide. **`nb_chambres`** = `s_plus_n` s'il est connu,
  sinon `chambres` (les deux concordent dans 84 à 100 % des cas ; l'écart habituel est une suite parentale comptée en plus).
- **`salles_de_bain`** : 1–6, sinon vide.
- Le nombre de **pièces** n'est pas repris : deux sources seulement, et 25 % d'incohérences avec S+n.
- **`sous_type`** : duplex, triplex, penthouse, studio (règle P1 : inclus et marqués), sinon appartement.

### 3.4 Localisation ([notebook 03](../notebooks/03_location.ipynb))

- **`gouvernorat`** : gouvernorat de référence de la collecte, normalisé (Tunis, Ariana, Ben Arous, Manouba).
- **`zone`** : niveau le plus précis et fiable de chaque source (Mubawab, Tecnocasa, Menzili : quartier ; Tayara,
  affare : délégation), ramené à un nom unique par la table **`cleaning/zones.csv`** (245 graphies → 95 zones présentes
  dans la sortie). Les numéros de sous-quartier sont regroupés (« El Menzah 1…9 » → El Menzah, « Ennasr 1/2 » → Ennasr),
  sauf Berges du Lac 1 / 2, très différents en prix. Un nom absent de la table est repris tel quel et compté
  (`zone_hors_table` dans le journal) : il suffit de l'ajouter à la table.
- `delegation_site` et `quartier_site` gardent les libellés d'origine.
- **GPS** : vidé hors du Grand Tunis. `gps_precision` = `exacte` (Tecnocasa, `map.exact`), sinon `approximative` :
  sur Mubawab et Menzili, plus de 80 % des annonces partagent leur point avec au moins 5 autres (centre du quartier).
  Absent pour Tayara et affare.
- `conflit_gouvernorat` : conservé comme signalement (il dépend du référentiel de localités, non validé).

### 3.5 Autres variables ([notebook 04](../notebooks/04_categoricals.ipynb))

- **`etage`** : nombre ; « Terre » / RDC = 0, « Sot » = −1 ; niveaux sans numéro (« Bas », « Moyen », « Elevé »,
  « Dernier ») → vide. Quand le champ est vide (toujours le cas pour Tayara, affare et Menzili), l'étage est **lu dans
  le texte** s'il y est donné sans ambiguïté (`etage_source = texte`) :
  - seulement les ordinaux explicites (« au 3ème étage », « 2e étage », « deuxième étage ») ; un cardinal (« immeuble de
    5 étages », « R+4 ») décrit l'immeuble ;
  - rez-de-chaussée seulement s'il est dit du logement (« appartement … au RDC », « situé au rez-de-chaussée »), pas de
    l'immeuble (« la résidence dispose au RDC d'un local ») ni d'une villa ;
  - deux étages différents (« au 1er et au 2ème étage ») → vide ; duplex, triplex et penthouses exclus (plusieurs niveaux).

  **Mesure** : sur les 688 annonces qui ont à la fois le champ et un étage dans le texte, les deux concordent à **94,5 %**
  (les écarts restants sont souvent une erreur du champ : texte « situé au deuxième étage », champ 1). Le champ reste
  prioritaire. Remplissage de `etage` : 36 % → 60 % (Tayara 0 → 51 %, affare 0 → 43 %, Menzili 0 → 48 %).
- Catégories conservées telles que publiées : `etat_bien`, `etat_chantier`, `tranche_age`, `type_sol`, `orientation`.
  `standing` harmonisé (haut, moyen, populaire, ancien). `livraison` → AAAA-MM. `annee_construction` numérique.
- **Équipements** (`ascenseur`, `parking`, `terrasse`, `balcon`, `jardin`, `piscine`, `climatisation`, `chauffage`,
  `cuisine_equipee`, `securite`, `meuble`) : `True` si listé ou « oui » ; `False` si « non », ou absent de la liste d'une
  source qui publie cet équipement ; **vide** si la source ne le publie pas (Tayara, et affare hors ascenseur / parking /
  meublé).
- `annonceur_pro` booléen ; `date_publication` (AAAA-MM-JJ) et `anciennete_annonce_jours` ; `nb_images`.
- `titre`, `description` : texte brut, balises HTML retirées.

### 3.6 Doublons dans une même source ([notebook 06](../notebooks/06_duplicates.ipynb), règle stricte)

Deux annonces d'une même source sont le même bien si elles ont **le même prix, la même surface, le même nombre de
chambres et la même zone**, **et** au moins l'un de : même description (≥ 80 caractères), une image en commun, même
titre (≥ 25 caractères, pour écarter « Appartement a vendre »). Exception : deux étages renseignés et différents
(lots distincts d'un même programme). On garde l'annonce la plus complète, puis la plus récente ;
`nb_doublons_retires` indique combien d'annonces elle remplace. Cas typique : un promoteur Tayara qui republie la même
annonce tous les quelques jours (jusqu'à 17 fois).

Une même description seule ne suffit pas : les promoteurs réutilisent un texte pour tous les lots d'un programme, à des
prix différents. Les doublons **entre** sources ne sont pas traités (décision du groupe).

---

## 4. Points d'attention pour l'EDA et les modèles

- **Fuite de la cible** : les colonnes calculées à partir du prix (prix au m², mensualité, ancien prix, baisse) ne sont
  pas reprises. `titre` et `description` citent souvent le prix : **masquer les montants** avant d'en tirer des variables.
- **Sources très inégales** : Mubawab = 63 % des lignes. Prévoir `source` comme variable de contrôle ou une validation
  par source.
- **Remplissage inégal** : état, standing, âge, orientation viennent surtout de Mubawab (et Tecnocasa) ; Tayara
  et affare n'ont que prix, surface, chambres, salles de bain, localisation et (lu dans le texte) l'étage. Une valeur
  manquante dépend donc souvent de la source.
- **Équipements** : listes de présence ; `False` veut dire « non listé », pas forcément « absent ».
- **Dates** : sens différent selon le site (Tayara : republication de moins de 90 jours ; Mubawab : jusqu'à 5 ans) ;
  absentes pour Menzili.
- **Prix demandés**, pas prix de transaction, observés un seul jour.
- Les règles de périmètre de la collecte (v0.3) n'ont pas encore été validées de façon indépendante ([05 §7](05_collecte.md)).
