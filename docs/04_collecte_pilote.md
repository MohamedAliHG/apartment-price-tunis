# Collecte pilote — test des contrôles sur un nouvel échantillon

Le 17/12/2026. Bilan initial (§1 à §6) avec les règles de contrôle **v0.2** ; résultats **après correction (v0.3)** présentés séparément au §8. Schéma **v0.2**.

- Détail annonce par annonce : [pilote_bilan_v0.2.md](../exploration/resultats/pilote_bilan_v0.2.md) (bilan initial), [pilote_bilan_v0.3.md](../exploration/resultats/pilote_bilan_v0.3.md) (après correction).
- Données brutes : `data/raw/<source>/<source>_pilote_20261217-084043.jsonl` (+ `_meta.json`). Elles ont été produites avec les règles v0.2 (champ `controles`). Les règles v0.3 ont été réappliquées à ces mêmes données, sans nouvel export.

---

## 1. Ce qui a changé avant le test : transaction et prix séparés

Dans les règles v0.1, le prix intervenait dans la décision « vente » (règle V4) :
- un prix de 1 000 à 29 999 DT empêchait une vente d'être retenue ;
- un prix bas, associé à un titre de location, suffisait à exclure l'annonce.

**Règles v0.2** :
- **Transaction** : décidée uniquement par les signaux déclarés, c'est-à-dire le champ de transaction (V1) et les mots du titre ou de l'accroche (V3). Si ces signaux se contredisent ou sont absents, l'annonce est `a_verifier`.
- **Qualité du prix** : évaluée dans un bloc séparé `qualite_prix`.
  - Catégorie de la valeur : `absente` (absent, non numérique ou ≤ 10), `unite_ambigue` (< 1 000), `ordre_de_loyer` (1 000 à 29 999), `plausible_vente` (≥ 30 000).
  - Indices : texte en milliers (« mdt »), incohérence avec la transaction.
  - Statut : `exploitable`, `a_verifier` ou `absent`.
  - Ce statut **ne modifie ni la décision vente, ni la décision de périmètre**. Il s'ajoute à `utilisable_modele` (retenue **et** prix exploitable).

**Vérifications de la séparation**

| Vérification | Résultat |
|---|---|
| Test synthétique : même annonce, seul le prix varie (0, 185, 750, 1 200, 350 000) ou seule la transaction | 9/9. Une vente déclarée reste « retenir » quel que soit le prix ; sans signal de transaction, un prix bas donne `a_verifier`, jamais « location » |
| Pilote : annonces classées « location » sans signal de transaction (V1 ou V3) | **0** |
| Pilote : annonces exclues du Grand Tunis à cause du prix | **0** (la règle Grand Tunis n'utilise pas le prix) |
| Pilote : ventes au prix absent | 16 annonces « vente = oui » avec prix « absent », et non exclues |

**Conséquence assumée** : une annonce « A louer un duplex » publiée dans la catégorie vente d'affare.tn passe de `exclure` à `a_verifier`. Le titre contredit la catégorie, et le prix ne sert plus à trancher.

---

## 2. Protocole du test

**Nouvel échantillon.** Pages de liste jamais utilisées pour la mise au point. Les 67 annonces de mise au point en sont exclues : une seule a été rencontrée (Menzili) et retirée.

| Strate | Rôle | Pages | Annonces |
|---|---|---|---|
| **Périmètre** | ce que la collecte réelle parcourra ; **toutes** les annonces de la page sont prises → bilan non biaisé | Mubawab Ben Arous p2 ; Tayara Ariana p2 et Manouba p2 ; Tecnocasa Grand Tunis p3 ; Menzili Tunis p3 ; affare.tn Ariana `?o=2` | 161 fiches, dont 160 exploitables |
| **Témoins** | cas hors périmètre choisis exprès : autre gouvernorat (Hammamet, Nabeul, Sousse), location, villa ou maison | 12 pages, 2 ou 3 annonces tirées au hasard par page (graine 2026) | 33 fiches |

**Pagination Mubawab.** La page Mubawab Ben Arous p2 (`:p:2`) a été lue grâce à l'autorisation de pagination obtenue par le groupe.

**Étiquetage manuel.** Les 193 annonces exploitables ont été étiquetées **avant** l'exécution des règles, à partir d'un affichage des faits sans décision (`exploration/etiquetage_pilote.py`, chaque exception justifiée).

**Collecte.**
- Une requête toutes les 2 s.
- 6 fiches Tecnocasa ont d'abord dépassé le délai d'attente (30 s), puis ont été récupérées à la relance (60 s).
- 1 annonce Tayara avait été retirée entre la lecture de la liste et celle de la fiche : elle est enregistrée comme « annonce indisponible ».

---

## 3. Bilan mesuré par source

### 3.1 Strate périmètre (pages de recherche du périmètre)

| Source | Page | Annonces collectées | Retenues | Exclues | À vérifier | Prix exploitable* | Utilisables pour le modèle |
|---|---|---|---|---|---|---|---|
| Mubawab | Ben Arous p2 | 33 | 31 | 0 | 2 | 26 | 26 |
| Tayara | Ariana p2 | 29 | 10 | 16 | 3 | — | — |
| Tayara | Manouba p2 | 30 | 11 | 16 | 3 | — | — |
| **Tayara** (total) | | **59** | **21** | **32** | **6** | 23 | 20 |
| Tecnocasa | Grand Tunis p3 | 15 | 15 | 0 | 0 | 15 | 15 |
| Menzili | Tunis p3 | 23 | 22 | 1 | 0 | 21 | 20 |
| affare.tn | Ariana `?o=2` | 30 | 29 | 0 | 1 | 24 | 23 |
| **Total** | | **160** | **118** | **33** | **9** | 109 | **104** |

\* Sur toutes les annonces collectées, y compris les exclues.

**Principaux motifs**

| Décision | Source | Motif | Nombre |
|---|---|---|---|
| Exclue | Tayara | location (champ « À Louer » et/ou titre « à louer / location ») | 32 |
| Exclue | Menzili | « local industriel » de 6 259 m² classé Appartement | 1 |
| À vérifier | Tayara | champ transaction contredit par le texte : 2 ventes réelles marquées « À Louer », 2 locations marquées « À Vendre » | 4 |
| À vérifier | Tayara | annonce rédigée en arabe, sans signal de transaction en français (prix 135 = milliers) | 1 |
| À vérifier | Tayara | « étage de villa » (règle P2) | 1 |
| À vérifier | Mubawab | fiche « projet » `/fr/p/` (programme immobilier, pas une annonce) | 1 |
| À vérifier | Mubawab | « Hammam Chatt » absent du référentiel de localités | 1 |
| À vérifier | affare.tn | titre « Bureau s2 » (mots contradictoires) | 1 |

**Prix des annonces retenues** : 104 sur 118 ont un prix exploitable.

| Source | Prix absent (retenues) | Motif |
|---|---|---|
| Mubawab | 5 | « Prix à consulter » |
| affare.tn | 5 | prix vide (4) ou 0 (1) |
| Menzili | 2 | « Prix sur demande » |
| Tayara | 1 | prix 0 |

À vérifier : 1 annonce retenue dont le prix est en milliers (affare.tn `385`).

### 3.2 Strate témoins (cas hors périmètre choisis exprès)

| Source | Collectées | Retenues | Exclues | Motifs d'exclusion |
|---|---|---|---|---|
| Mubawab | 6 | 0 | 6 | Hammamet (3), location (3) |
| Tayara | 6 | 0 | 6 | Nabeul (3), location (3, dont une à Nabeul), intermédiaire sans bien (1) |
| Tecnocasa | 6 | **1** | 5 | location (3), Sousse (2) ; **1 annonce d'Hergla (Sousse) retenue à tort** |
| Menzili | 7 | 0 | 7 | location (3), Sousse (2), villa (2) |
| affare.tn | 8 | 0 | 8 | location (3), Sousse (3), maison (2) |

### 3.3 Comparaison avec l'étiquetage manuel

| | Décisions correctes | Renvoyées à vérifier | **Erreurs** |
|---|---|---|---|
| Strate périmètre (160) | 153 | 7 | **0** |
| Strate témoins (33) | 32 | 0 | **1** |

*Correct* : même décision que l'étiquette. *Renvoyée à vérifier* : la règle dit `a_verifier` alors que l'étiquette tranche (prudent, aucune perte de données). *Erreur* : la règle retient ou exclut à tort.

---

## 4. Erreurs constatées

| Gravité | Cas | Cause | Correction proposée (appliquée en v0.3, §8) |
|---|---|---|---|
| **Décision fausse** | Tecnocasa 74256, Hergla (Sousse) : **retenue** | la règle G2 relève la région « Sousse » (`-`), mais la décision ne tient compte que d'un G2 positif ; Hergla est absente du référentiel | G2 = `-` → `non` |
| Critère faux, sans effet | Tayara « وسيط عقاري » (intermédiaire, aucun bien) : vente et Grand Tunis à `oui` au lieu de `a_verifier` | le champ « À Vendre » et le gouvernorat déclaré sont pris au pied de la lettre | aucune (exclue par le critère appartement) |
| Faux conflit de gouvernorat (3) | affare.tn « El Menzah 9C », « Jardin d'el Menzah » (×2) | « el menzah » reconnu avant « menzah 9c » (clés de même longueur) ; « jardin » au singulier absent du référentiel | « El Menzah » déclaré homonyme (Tunis / Ariana) ; ajout des variantes |
| Conflit manqué (1) | Tayara « Boumhal » déclaré Tunis | orthographe « boumhal » absente | ajout des variantes orthographiques |
| Lacunes sans effet sur les décisions | Mubawab `…#LeaseOut` non reconnu par V1 (exclusion assurée par le titre) ; catégorie affare.tn « Appartements à louer » non reconnue comme appartement par A1 ; sous-catégorie Tayara « maisons et villas » contenant des appartements | règles écrites sur des pages de vente seulement | compléter V1 et A1 |

Ces corrections ont ensuite été appliquées en v0.3 (§8). Les mesurer sur ce même échantillon reproduit le biais de la mise au point : le §8 n'est donc **pas** une validation indépendante. Il faudra un troisième échantillon.

---

## 5. Mesures et estimations : à ne pas confondre

| Page | **Compteur du site** (estimation affichée) | Annonces sur la page | **Mesuré** : retenues / collectées |
|---|---|---|---|
| Mubawab Ben Arous | 263 | 33 | 31 / 33 |
| Tayara Ariana | 827 (vente **et** location) | 30 | 10 / 29 |
| Tayara Manouba | 60 (vente **et** location) | 30 | 11 / 30 |
| Tecnocasa Grand Tunis | 404 | 15 | 15 / 15 |
| Menzili Tunis | 83 | 24 (dont des annonces mises en avant) | 22 / 23 |
| affare.tn Ariana | 195 | 30 | 29 / 30 |

- Les **compteurs** sont annoncés par les sites et n'ont pas été vérifiés. Ceux de Tayara mêlent vente et location.
- Les **mesures** portent sur **une page par source** (deux pour Tayara), un seul jour. Ce sont des taux sur 15 à 33 annonces, pas des estimations du volume total.
- Confrontation avec les estimations de l'étape 1 (qui étaient des **hypothèses**) :

| Estimation de l'étape 1 | Mesure du pilote |
|---|---|
| Tayara : ≈ 37 % de ventes (d'après les prix de 150 cartes) | 21 retenues sur 59 (36 %), plus 6 à vérifier (10 %) : compatible |
| Mubawab : 22 à 40 % de « Prix à consulter » | 7 sur 33 (21 %) sur la page Ben Arous |
| Menzili, affare.tn, Tecnocasa : catégorie vente-appartement fiable | 22/23, 29/30, 15/15 retenues : confirmé sur ces pages |

---

## 6. Limites

- **Une page par source et par gouvernorat.** Les taux varieront d'une zone et d'une page à l'autre ; Tunis-ville et les pages profondes ne sont pas couvertes pour toutes les sources.
- **Un seul annotateur** (l'auteur des règles), même s'il a étiqueté avant d'exécuter les règles. Un coéquipier devrait réétiqueter un sous-ensemble à l'aveugle pour mesurer l'accord.
- **Témoins peu nombreux** (33). Ils montrent la capacité d'exclusion, pas un taux d'erreur précis.
- Le **référentiel de localités** reste une hypothèse : 3 des 4 erreurs de conflit en viennent.

---

## 7. Reproduire

```bash
.venv/bin/python exploration/pilote.py listes     # pages de liste (déjà en cache local, non versionné)
.venv/bin/python exploration/pilote.py fiches     # fiches (seules les absentes sont téléchargées)
.venv/bin/python exploration/pilote.py faits      # faits sans décisions, pour l'étiquetage
.venv/bin/python exploration/etiquetage_pilote.py # étiquettes -> exploration/attendu_pilote.json
.venv/bin/python exploration/pilote.py analyser   # contrôles, export daté dans data/raw/, bilan versionné
.venv/bin/python exploration/pilote.py analyser --sans-export   # réappliquer de nouvelles règles sans réexporter
.venv/bin/python -m pytest                        # tests de non-régression (dont les cas du pilote)
.venv/bin/python exploration/verifier.py          # test de séparation et non-régression sur l'échantillon de mise au point
```

Le journal de collecte est dans `exploration/resultats/pilote_journal.log`. Les pages HTML restent dans `exploration/cache_pilote/`, non versionné (données personnelles).

---

## 8. Après correction (règles v0.3) — résultats non indépendants

Corrections appliquées (détail dans [03 §4](03_schema_collecte.md)) :
- **G2** : une région du site hors Grand Tunis (Tecnocasa « Sousse ») donne `non`, ou `a_verifier` si une localité du Grand Tunis la contredit ;
- **V1** : toutes les catégories de location et de vente (`…#LeaseOut`, « … à louer », « Maisons à vendre ») ;
- **A1** : toute catégorie d'appartements, y compris « Appartements à louer » ;
- **Référentiel** : variantes Boumhal, Hammam Chatt, Manzah, Jardin d'el Menzah, Hergla ; « El Menzah » seul déclaré homonyme (Tunis / Ariana).

Les données brutes et l'étiquetage sont inchangés ; seules les règles diffèrent.

| | v0.2 (bilan initial) | v0.3 (après correction) |
|---|---|---|
| Strate périmètre : décisions correctes / renvoyées / erreurs | 153 / 7 / 0 | 154 / 6 / 0 (« Hammam Chatt » reconnu) |
| Strate témoins : décisions correctes / renvoyées / erreurs | 32 / 0 / **1** | **33 / 0 / 0** (Hergla exclue) |
| Conflits de gouvernorat : VP / FP / FN | 5 / 3 / 1 | 4 / **0** / 2 |
| Critère appartement, témoins en catégorie location : renvoyés | 5 | 2 (catégories « à louer » reconnues ; restent 2 appartements de la catégorie Tayara « maisons et villas ») |
| Mise au point (67) : vente / appartement / Grand Tunis | 65+2 renvoyées / 67 / 67 | identique |

**Restent après correction**
- Les 2 conflits « El Menzah / Menzah 7 » et « El Menzah / Menzah 8 » (Tecnocasa), étiquetés comme conflits, ne sont plus détectés. C'est la contrepartie voulue de l'homonyme « El Menzah » : l'étiquetage a été gardé tel quel plutôt qu'ajusté.
- Tayara « وسيط عقاري » (intermédiaire sans bien) : vente et Grand Tunis à `oui`, sans effet (exclue par le critère appartement).
- Les renvois prudents de Tayara (champ transaction contredit par le texte, annonce en arabe) sont inchangés : c'est le comportement voulu.

**Tests de non-régression** (`tests/`, 45 tests, tous passants) : chaque correction est couverte par un cas tiré du pilote (Hergla, LeaseOut, « Appartements à louer », « Maisons à vendre », Hammam Chatt, Boumhal, El Menzah 9C, Jardin d'el Menzah, Manzah 9C, El Menzah homonyme). S'y ajoutent les acquis de la mise au point (agence « Bardo », Cité Olympique, villa, étage de villa, duplex, champ « À Louer » contredit), la séparation transaction / prix et le masquage.

**Versions** : les exports du pilote portent `version_extracteur = 0.2`. Ils ont été produits juste après l'ajout du signalement des annonces indisponibles (devenu l'extracteur 0.3 avec le paquet `immo/`). Les valeurs extraites sont identiques, vérification faite champ par champ sur l'échantillon de mise au point.

**Validation indépendante encore à faire** : sur les premières pages de la collecte complète, un sous-échantillon étiqueté à l'aveugle, idéalement par un coéquipier.
