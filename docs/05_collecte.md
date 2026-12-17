# Collecte complète : spiders et configuration

État au 17/12/2026 : **spiders prêts et vérifiés sur des essais limités ; la collecte complète n'a pas été lancée.**
Versions : schéma 0.2, extracteur 0.3, règles de contrôle 0.3, Scrapy 2.20.

**Pagination Mubawab activée** (`pagination_autorisee = true`, autorisation obtenue par le groupe). Elle ne dépend que de ce réglage ; `false` limite Mubawab à la première page de chaque recherche.

---

## 1. Organisation

| Élément | Rôle |
|---|---|
| `immo/` | **Paquet partagé** : extraction, transformations techniques et masquage, variantes, contrôles, assemblage, référentiel de localités, compteur affiché par les sites |
| `collecte/` | Projet Scrapy : `spiders/base.py` (logique commune), un spider par source, `pipelines.py` (contrôles puis export), `settings.py`, `lancer.py` |
| `config/collecte.toml` | Paramètres : délais, limites, départs par source, autorisation de pagination Mubawab |
| `tests/` | 64 tests hors ligne : contrôles (dont les cas du pilote), extraction, spiders |
| `data/raw/` | Exports de la collecte complète (et du pilote) |
| `data/essais/` | Exports des essais (non versionnés) |

Les spiders n'ont pas de logique d'extraction propre : ils appellent les fonctions de `immo/` vérifiées pendant l'exploration et le pilote.

---

## 2. Déroulement pour une source

1. **Départs** : une recherche (page 1) par zone (`config/collecte.toml`).
2. **Pages de liste** : chaque carte passe par **deux contrôles distincts**.

   | Contrôle | Portée | Question | Effet |
   |---|---|---|---|
   | Nouveauté pour la recherche | ensemble `vus_par_recherche[zone]` | l'annonce a-t-elle déjà été vue **dans cette recherche** ? | décide de la **suite de la pagination** |
   | Nouveauté pour la source | ensemble `vus` | l'annonce a-t-elle déjà été découverte **dans une recherche quelconque** ? | décide si la **fiche** est demandée (jamais deux fois) |

3. **Arrêt de la pagination d'une recherche**, au premier des cas suivants :

   | Raison | Signification |
   |---|---|
   | page vide | fin des résultats (Tayara, affare.tn, Menzili) |
   | page sans annonce nouvelle **pour cette recherche** | le site répète une page déjà lue (Tecnocasa et Mubawab renvoient la page 1 au-delà de la dernière) |
   | pagination désactivée | Mubawab avec `pagination_autorisee = false` : page 1 seulement |
   | limite de pages (`pages_max_par_depart`, 200) | garde-fou |
   | limite d'annonces | essais |

   **Une page composée uniquement d'annonces déjà découvertes dans une autre recherche n'arrête pas la pagination.** Ses fiches ne sont pas redemandées, et la recherche continue (§5.1).

   | Source | Pagination |
   |---|---|
   | Mubawab | `:p:N` |
   | Tayara | `?page=N` |
   | Tecnocasa | `/pag-N` |
   | Menzili | `?page=N` |
   | affare.tn | `?o=N` |

4. **Fiche** : extraction, puis assemblage avec la carte (page, position, zone, dates).
5. **Contrôles** (pipeline) : bloc `controles` v0.3. **Aucune annonce n'est supprimée.**
6. **Export** : une ligne JSON par annonce, puis un résumé `_meta.json` écrit à la fermeture du spider.

**Règles de collecte**
- `ROBOTSTXT_OBEY = True`.
- Délai de 2 s, à ±50 % près.
- Une requête à la fois par site, cookies désactivés.

**Exception robots.txt** : uniquement pour les pages de liste Mubawab `:p:N`, si `pagination_autorisee = true` (réglage livré). Elle passe par `meta={'dont_obey_robotstxt': True}`, posé sur ces seules requêtes. Fiches et autres sites : robots.txt respecté.

**Erreurs**
- Délai d'attente : 60 s, avec 2 nouvelles tentatives.
- Annonce retirée (redirection, page sans données, HTTP 404/410) : `annonces_indisponibles`.
- Erreurs d'extraction et échecs réseau : journalisés et listés dans `erreurs`. La collecte continue.

**Tayara** : toutes les fiches sont ouvertes. La transaction est décidée par les contrôles, jamais par le prix.

---

## 3. Sorties

```
data/raw/<source>/<source>_complete_<AAAAMMJJ-HHMMSS>.jsonl      une annonce par ligne (schéma v0.2 + controles v0.3)
data/raw/<source>/<source>_complete_<AAAAMMJJ-HHMMSS>_meta.json  résumé de l'exécution
data/raw/journaux/collecte_complete_<AAAAMMJJ-HHMMSS>.log        journal Scrapy commun
```

Contenu du `_meta.json` :
- versions, paramètres et politique robots.txt ;
- bilan chiffré : pages, cartes, doublons entre recherches, répétitions dans une même recherche, fiches demandées et exportées ;
- **journal page par page** : cartes, annonces nouvelles pour la recherche et pour la source, doublons, répétitions ;
- **couverture par recherche** : compteur annoncé par le site / annonces distinctes vues / pages lues ;
- raisons d'arrêt de la pagination ;
- décisions de périmètre, qualité du prix, annonces indisponibles, erreurs ;
- statistiques Scrapy, raison de fin.

En mode `--listes-seulement` (essai de pagination), seul le résumé est écrit.

---

## 4. Commandes

```bash
.venv/bin/python -m pytest                                                       # 90 tests hors ligne
.venv/bin/python -m collecte.lancer --essai                                      # 3 annonces, 1 page par source -> data/essais/
.venv/bin/python -m collecte.lancer menzili --essai --listes-seulement --limite-pages 8   # essai de pagination, sans fiches
.venv/bin/python -m collecte.lancer --complete                                   # COLLECTE COMPLÈTE -> data/raw/
.venv/bin/python -m collecte.lancer menzili affare --complete                    # sources choisies
# complément d'une source interrompue : relit toutes les listes, ne redemande pas les fiches déjà exportées,
# export séparé <source>_complete-complement_<horodatage>.jsonl ; arrêt propre après S s sans fiche
.venv/bin/python -m collecte.lancer mubawab --complete \
    --complement-de data/raw/mubawab/mubawab_complete_<horodatage>.jsonl --arret-inactivite 2400
.venv/bin/python -m collecte.bilan --horodatage <h> [--complement <h2>]          # bilan : exports, journaux, couverture
.venv/bin/python -m collecte.masquage_correctif [--appliquer]                    # correctif T5 sur des exports déjà écrits
.venv/bin/python -m collecte.export_csv --horodatage <h> [--complement <h2>]     # CSV de transmission (docs/06)
```

---

## 5. Vérifications effectuées (sans lancer la collecte complète)

### 5.1 Dédoublonnage et arrêt de la pagination : défaut corrigé

**Défaut** : l'arrêt de la pagination reposait sur la nouveauté **pour la source**. Une page composée uniquement d'annonces déjà découvertes dans une autre recherche arrêtait donc cette recherche, alors que les pages suivantes pouvaient contenir de nouvelles annonces.

**Cas réel concerné** : Mubawab, où les recherches se recoupent. Sur la page 1 de « Tunis ville », 14 annonces sur 33 avaient déjà été vues dans « Tunis et banlieue nord ».

**Correction** : la pagination dépend de la nouveauté **pour la recherche** ; le dédoublonnage des fiches reste global (§2).

**Tests**

| Test | Ce qu'il vérifie |
|---|---|
| `test_recherches_qui_se_recoupent_ne_s_arretent_pas_sur_des_doublons` | Recherche A, page 1 : [a, b]. Recherche B, page 1 : [a, b] (que des doublons) → **la page 2 est demandée** ; page 2 : [c] → seule la fiche c est demandée. Le test **échouait** avant la correction |
| `test_arret_sur_page_repetee_par_le_site` | arrêt quand une page répète la même recherche |
| `test_arret_sur_page_vide` | arrêt sur une page vide |
| `test_mode_listes_seulement_ne_demande_aucune_fiche` | mode « listes seulement » |
| `test_pagination_mubawab_ne_depend_que_de_pagination_autorisee`, `test_configuration_livree_avec_pagination_mubawab`, `test_raison_d_arret_mubawab_sans_pagination` | pagination Mubawab commandée par `pagination_autorisee` seul ; activée dans la configuration livrée ; raison d'arrêt explicite si elle est désactivée |

### 5.2 Essai limité de pagination (pages de liste seulement, aucune fiche)

| Source | Recherches | Pages lues | Raisons d'arrêt | Couverture : annonces distinctes vues / compteur du site |
|---|---|---|---|---|
| affare.tn | 4 | 20 | **page vide** pour les 4 recherches (Tunis p6, Ariana p8, Ben Arous p4, Manouba p2) | **419 / 419** (124/124, 195/195, 80/80, 20/20) |
| Menzili | 4 | 13 | **page vide** pour les 4 recherches (Tunis p5, Ariana p3, Ben Arous p3, Manouba p2) | 163 distinctes / 168 cartes ; compteurs 83, 49, 28, 8 = **nombre de cartes affichées**, dont 5 répétitions d'annonces mises en avant (« Coup de pouce ») : aucune annonce manquée |
| Tayara | 4 | 12 (limite 3) | La Manouba : **page vide** (p3, 60/60) ; Tunis, Ariana, Ben Arous : limite de 3 pages | 330 vues ; compteurs 1 635, 826, 393, 60 (vente **et** location) |
| Tecnocasa | 1 | 3 (limite 3) | limite de 3 pages | 45 / 405. Au-delà de la dernière page (`pag-28`), le site renvoie la page 1 : arrêt sur « page répétée » (vérifié par une requête) |
| Mubawab, pagination désactivée (1er essai) | 5 | 5 | pagination désactivée (page 1 seulement) | 150 distinctes sur 165 cartes ; 15 doublons entre recherches (14 « Tunis ville » / « Tunis et banlieue nord », 1 « Ariana ») |
| **Mubawab, pagination activée** (La Manouba, Ben Arous ; limite 10 pages) | 2 | 13 | La Manouba : **page répétée** (`:p:3` renvoie la page 1) ; Ben Arous : **page vide** (`:p:10`) | La Manouba **62 / 62** ; Ben Arous **267 distinctes / 263** annoncées (le compteur du site n'inclut pas toutes les cartes affichées) ; 37 répétitions dans une même recherche (dont les 33 de la page répétée), aucune erreur |

- Aucun refus robots.txt (l'exception ne porte que sur les pages `:p:N` de Mubawab), aucune erreur.
- **Essai complet avec fiches** après la correction (3 annonces par source) : 15 annonces exportées, aucun avertissement, raison de fin « finished » partout.

### 5.3 Essais antérieurs (avant cette correction)

- Essai à 5 sources du 17/12 : 15 annonces, aucune erreur.
- Essai Mubawab avec fiches sur 2 pages (La Manouba, page `:p:2` lue, 34 annonces).
- Défauts trouvés par ces essais et corrigés :
  - Scrapy 2.20 n'appelle plus `start_requests()` ;
  - raison de fin absente du résumé ;
  - messages d'arrêt trompeurs ;
  - dépréciations de Scrapy.

---

## 6. Couverture attendue et limites

| Source | Couverture de la collecte complète (configuration livrée) |
|---|---|
| affare.tn | **complète** (vérifiée sur les pages de liste : 419/419) |
| Menzili | **complète** (toutes les cartes vues ; les répétitions sont des annonces mises en avant) |
| Tayara | complète **attendue** (pagination jusqu'à la page vide, vérifiée à La Manouba ; non parcourue jusqu'au bout pour Tunis, Ariana et Ben Arous pendant l'essai) |
| Tecnocasa | complète **attendue** (27 pages ; arrêt sur la répétition de la page 1, vérifié par une requête) |
| Mubawab | complète **attendue** avec la pagination activée (vérifiée jusqu'au bout pour La Manouba et Ben Arous). Les 5 recherches se recoupent : les fiches sont dédoublonnées, mais les pages de liste en double sont parcourues. Sans pagination (`false`), couverture limitée à ≈ 150 annonces sur ≈ 3 300 (biais de sélection) |

**Autres limites**
- **Ordre des listes pendant la collecte** : une annonce retirée pendant le parcours décale les pages suivantes et peut faire manquer une annonce ; une annonce ajoutée crée une répétition (sans perte). Le journal page par page permet d'en estimer l'ampleur.
- **Pas de reprise après interruption** : relancer la source ; le `_meta.json` indique la raison de fin.
- **Changement de structure d'un site** : visible dans `erreurs` et `annonces_indisponibles` du résumé, à relire après chaque collecte.

### Durée estimée (estimation)

| Source | Requêtes estimées | Temps mesuré par requête | Durée estimée |
|---|---|---|---|
| Tayara | ≈ 3 000 (toutes les fiches) | ≈ 2,2 s | ≈ 1 h 50 |
| Tecnocasa | ≈ 430 | ≈ 14 s | ≈ 1 h 40 |
| Mubawab (avec pagination) | ≈ 3 400 (pages de liste en double comprises) | ≈ 2,4 s | ≈ 2 h 15 |
| affare.tn | ≈ 440 | ≈ 2,4 s | ≈ 17 min |
| Menzili | ≈ 180 | ≈ 1,9 s | ≈ 6 min |

En parallèle : **≈ 2 h 15 à 2 h 30**, fixé par Mubawab (≈ 1 h 50, fixé par Tayara, si la pagination Mubawab est désactivée).

---

## 7. Avant de lancer la collecte complète

- [ ] **Mubawab** : pagination activée sur la base de l'autorisation du groupe ; noter dans le rapport qui l'a donnée, quand et sous quelle forme.
- [ ] Lancer `pytest`, puis `--essai`, et relire le `_meta.json` et le journal.
- [ ] Prévoir environ 2 h 30 de machine allumée et connectée.
- [ ] **Validation indépendante des règles v0.3** : après la collecte, faire étiqueter à l'aveugle un sous-échantillon par source, idéalement par un coéquipier, puis le comparer aux décisions (méthode du pilote, [04](04_collecte_pilote.md)).

---

## 8. Collecte complète du 17/12/2026 : résultats mesurés

Exécution principale `20261217-092439` (5 sources en parallèle), puis complément Mubawab `20261217-115131`.
Bilan détaillé (généré, lecture seule) : `data/raw/bilan_collecte_complete_20261217-092439+complement_20261217-115131.md`.
Tous les exports bruts sont conservés dans `data/raw/<source>/` avec leur `_meta.json`.

| Source | Fin | Annonces distinctes découvertes | Fiches exportées | Indisponibles | Erreurs | Retenir | Exclure | À vérifier | Utilisables modèle | Couverture |
|---|---|---|---|---|---|---|---|---|---|---|
| Mubawab (principal + complément) | arrêt manuel (`shutdown`) puis `finished` | 3 302 | 3 302 (1 734 + 1 568, 0 en double) | 0 | 0 | 3 151 | 43 | 108 | 2 562 | complète, en **deux passages** |
| Tayara | `finished` | 2 914 | 2 883 | 1 (+ 30 perdues) | 0 | 918 | 1 888 | 77 | 725 | **partielle : 30 fiches perdues** |
| Tecnocasa | `finished` | 405 | 404 | 1 (HTTP 404) | 0 | 404 | 0 | 0 | 404 | complète |
| Menzili | `finished` | 164 | 164 | 0 | 0 | 151 | 11 | 2 | 143 | complète |
| affare.tn | `finished` | 419 | 419 | 0 | 0 | 393 | 7 | 19 | 332 | complète |
| **Total** | | | **7 172** | | **0** | **5 017** | **1 949** | **206** | **4 166** | |

Toutes les recherches se sont arrêtées sur une fin naturelle (page vide ou page 1 répétée par le site) : aucune n'a été
arrêtée par une limite. Les compteurs des sites restent des **estimations** ; les annonces distinctes sont mesurées.
Les exclusions Tayara (1 888) sont attendues : la catégorie mélange vente et location.

### Incidents et corrections

1. **Mubawab : limitation de débit (HTTP 429).** À 2 s entre requêtes, 1 152 réponses 429 sur 3 024 requêtes (aucune
   sur les essais courts), avec `retry-after: 593`. Scrapy n'honorait pas Retry-After et réessayait au délai normal.
   À 11:45 (heure locale), le spider s'est figé (connexion ouverte sans réponse, délai d'attente non déclenché ; cause
   exacte non établie). Arrêt propre après la fin de Tayara : 1 734 fiches exportées, 1 568 demandées et non reçues,
   listes entièrement lues.
   Corrections : délai propre à Mubawab de 5 s (`delai_s` dans `[sources.mubawab]`) ; middleware
   `collecte/middlewares.py` qui met la source en pause pendant la durée Retry-After puis réessaie ; option
   `--arret-inactivite` (fermeture propre sans fiche pendant S s) ; statuts HTTP et motifs des nouvelles tentatives
   enregistrés dans le `_meta.json`.
   Complément : 1 708 requêtes, 0 réponse 429, 1 568 fiches exportées. 5 annonces exportées le matin n'étaient plus
   en liste l'après-midi. **Les deux passages ne sont pas simultanés** (matin / après-midi) : un prix ou un statut a pu
   changer entre les deux.
2. **Masquage T5 incomplet.** Les numéros au format international collé (`+21655555555`, `0021655555555`) n'étaient
   pas masqués : 24 annonces Tayara, 7 affare (collecte complète) et 1 affare (pilote). Règle corrigée
   (`immo/commun.py`, tests ajoutés) ; exports corrigés en place par `collecte/masquage_correctif.py` (mêmes lignes,
   seules les valeurs de texte libre et leurs copies dans `variantes` changent ; correction consignée dans
   `corrections` du `_meta.json` ; aucune copie non masquée conservée). Vérification après correction : 0 numéro.
   **Compléments découverts en préparant les CSV** (même correctif, même consignation) :
   - numéros présents dans le **texte des URL** (slug dérivé du titre) : 6 URL Mubawab, 2 affare → `masquer_url`
     (segments de texte seulement, identifiant jamais masqué ; faux positifs écartés : identifiants hexadécimaux
     Tayara, caractères encodés `%XX`, montants suivis de « dt ») ;
   - **slogan affare** (copie du slug) ajouté aux champs de texte libre : 2 annonces ;
   - **1 numéro saisi dans le champ « Superficie »** d'une annonce Tayara (location, exclue) : masquage ponctuel
     documenté (`MASQUAGES_PONCTUELS`), une règle générale risquant d'altérer des identifiants.
   Le bilan vérifie désormais aussi les URL (`telephones_dans_url`) : 0 partout.
3. **Tayara : 30 fiches perdues sans signalement.** 31 réponses 302 : une annonce retirée redirigée vers une page de
   liste a été classée « indisponible » ; 30 autres, redirigées vers une page déjà visitée, ont été écartées par le
   filtre de doublons de Scrapy (`dupefilter/filtered: 30`). Très probablement des annonces retirées pendant la
   collecte, mais leurs identifiants n'ont pas été enregistrés. Corrigé pour les prochaines exécutions : fiches
   demandées avec `dont_filter` (le dédoublonnage reste fait par identifiant) et fiche redirigée vers une page de
   liste classée « indisponible ».

Pour l'exécution principale, les statuts HTTP ne figurent pas dans les `_meta.json` (ajoutés ensuite) : ceux de
Mubawab ci-dessus viennent des statistiques Scrapy du journal `data/raw/journaux/collecte_complete_20261217-092439.log`.

### Limites de la collecte (à garder en tête pour le nettoyage et le rapport)

| Limite | Effet | Mesure / où la voir |
|---|---|---|
| Instantané du 17/12/2026 | Annonces actives ce jour-là, pas des transactions : prix **demandés**, pas prix de vente réels | toutes les sources |
| Mubawab en deux passages (matin / après-midi) | un prix ou un statut a pu changer entre les passages | colonne `passage` des CSV |
| Tayara : 30 fiches perdues | très probablement des annonces retirées ; non identifiables | §8, incident 3 |
| Tayara mélange vente et location | 1 888 annonces exclues (location, autres biens) ; la décision repose sur les contrôles | `decision`, `vente_statut` |
| Prix « à consulter » ou d'unité ambiguë | prix présent mais non exploitable sans interprétation (milliers, millions, loyer) | `prix_qualite_statut` : 4 304 exploitables sur 7 172 |
| Règles de périmètre v0.3 | ajustées sur le pilote, **non validées de façon indépendante** ; référentiel de localités = hypothèse | `decision`, `*_justification` ; 206 annonces `a_verifier` |
| Conflits de gouvernorat | les emplacements d'une même annonce désignent parfois des gouvernorats différents | `conflit_gouvernorat` : 488 annonces |
| Annonces multi-publiées | un même bien peut figurer sur plusieurs sites, ou deux fois sur un même site sous deux identifiants | **non traité** (nettoyage) |
| Variables dépendantes de la cible | prix au m², mensualité, ancien prix, baisse, montants cités dans les textes | colonne `dependance_cible` du dictionnaire |
| Couverture des sites | sites d'annonces en ligne seulement ; ni notaires, ni ventes hors ligne ; poids très inégal des sources (Mubawab 46 %, Tayara 40 % des fiches) | biais de sélection possible |
| Robots.txt Mubawab | pagination `:p:N` lue sur autorisation du groupe, exception limitée aux pages de liste | `config/collecte.toml` |

### Transmission pour le nettoyage

CSV par source (toutes les annonces et vue « retenir »), dictionnaire des colonnes et manifeste : voir
[06_donnees_transmises.md](06_donnees_transmises.md).

### Reste à faire (hors collecte)

- Doublons **entre sources** (même bien publié sur plusieurs sites) : non traités, relèvent du nettoyage.
- Validation indépendante des règles v0.3 sur un sous-échantillon par source (voir §7).

