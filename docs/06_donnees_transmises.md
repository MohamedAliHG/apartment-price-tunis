# 06 — Données transmises pour le nettoyage

Ce document accompagne les CSV de la collecte complète du 17/12/2026. Il s'adresse à la personne chargée du
nettoyage : il dit ce que contiennent les fichiers, comment les lire, et ce qui **n'a pas** été fait.

**Rien n'a été corrigé, converti, imputé ni dédoublonné entre sources.** Les valeurs sont celles des sites, telles
qu'extraites (texte ou nombre, unités non converties). Une information absente est une cellule **vide**.

---

## 1. Fichiers

Dossier `data/csv/` (généré par `collecte/export_csv.py`, relançable à l'identique) :

| Fichier | Contenu |
|---|---|
| `<source>_annonces.csv` | **toutes** les annonces exportées de la source, une ligne par annonce, avec leur statut |
| `<source>_retenir.csv` | les mêmes colonnes, limitées à `decision = retenir` |
| `dictionnaire_colonnes.csv` | une ligne par colonne : bloc, sources, description, nature, dépendance à la cible, ordre de priorité des emplacements, remplissage par source |
| `manifeste.json` | JSONL lus et leur empreinte SHA-256, nombres de lignes et de colonnes, décisions |

| Source | Annonces | Retenir | Exclure | À vérifier | Utilisables modèle¹ | Colonnes |
|---|---|---|---|---|---|---|
| Mubawab | 3 302 | 3 151 | 43 | 108 | 2 562 | 142 |
| Tayara | 2 883 | 918 | 1 888 | 77 | 725 | 98 |
| Tecnocasa | 404 | 404 | 0 | 0 | 404 | 160 |
| Menzili | 164 | 151 | 11 | 2 | 143 | 113 |
| affare.tn | 419 | 393 | 7 | 19 | 332 | 114 |
| **Total** | **7 172** | **5 017** | **1 949** | **206** | **4 166** | |

¹ `utilisable_modele` = `retenir` **et** prix exploitable. C'est un indicateur : aucune ligne n'a été retirée pour
cette raison. Parmi les 5 017 retenues, 737 ont un prix absent ou « à consulter » et 114 un prix à vérifier
(unité ambiguë ou ordre de grandeur d'un loyer).

**Référence** : les exports JSONL de `data/raw/<source>/` (avec leur `_meta.json`) restent la source de vérité.
Chaque ligne de CSV indique `fichier_jsonl` et `ligne_jsonl` : l'enregistrement complet (tous les champs extraits,
tous les indices de contrôle) s'y retrouve directement.

### Lecture

- UTF-8 sans BOM, séparateur virgule, guillemets si nécessaire (textes multilignes), fin de ligne `\n`.
- pandas : `pd.read_csv(f, dtype={'id_annonce': str}, low_memory=False)` — les cellules vides deviennent `NaN`,
  `True`/`False` deviennent des booléens. Garder `id_annonce` en texte (identifiants hexadécimaux Tayara).
- Excel : importer en précisant UTF-8 et la virgule (Données > À partir d'un fichier texte).
- Les colonnes JSON (`*__variantes`, `equipements`, `images_json`, `hors_concept__autres_json`…) se lisent avec
  `json.loads`.

---

## 2. Organisation des colonnes

Les colonnes sont dans le même ordre pour toutes les sources ; une source n'a que les variables qu'elle publie.

1. **Traçabilité** (20 colonnes, toutes sources) : `source`, `id_annonce`, `url`, `passage`, `fichier_jsonl`,
   `ligne_jsonl`, `horodatage_execution`, recherche et page de liste d'origine, dates de collecte, statut HTTP,
   versions du schéma, de l'extracteur et des règles.
2. **Statuts** (28 colonnes) : `decision`, `utilisable_modele`, statut et **justification** de chaque contrôle
   (vente, appartement, Grand Tunis), qualité du prix, contrôles de cohérence (S+n, chambres, prix cité dans le
   texte), `conflit_gouvernorat`, `concepts_en_conflit`.
3. **Variables** (une par concept publié par la source, 48 concepts au total) : valeur d'origine retenue, puis ses
   colonnes de variantes (§3).
4. **Hors concept** : champs extraits non rattachés à un concept mais porteurs d'information, en colonnes
   explicites `hors_concept__<nom>` (ex. surfaces habitable/extérieure Mubawab, coordonnées saisies sur Tayara,
   année de rénovation Tecnocasa) ; les autres (identifiants techniques, types, slugs) dans
   `hors_concept__autres_json`.
5. **Images** : `nb_images`, `images_json` (URL ; les images ne sont pas téléchargées).

Le détail de chaque colonne est dans `dictionnaire_colonnes.csv`.

---

## 3. Valeur principale et variantes

Une même information apparaît souvent à plusieurs endroits d'une annonce : carte de liste et fiche, données
structurées (JSON-LD, JSON de la page) et texte affiché. Exemple Mubawab pour le prix :
`fiche.jsonld:offers.price`, `fiche.html:h3.orangeTit>bdi`, `carte.html:.priceTag>bdi`…

**Règle de choix** : pour chaque concept et chaque source, les emplacements sont rangés dans un **ordre de priorité
fixe**, défini lors de l'inventaire ([02 §2.1](02_inventaire_donnees.md), [03](03_schema_collecte.md)) et codé dans
`immo/variantes.py`. La colonne `provenances_par_priorite` du dictionnaire en donne le détail. La valeur principale
est celle du **premier emplacement présent** dans cet ordre.

L'ordre place d'abord l'emplacement le plus structuré et le plus complet : en général la **fiche** avant la
**carte** de liste, la **donnée structurée** (JSON-LD, JSON de la page) avant le **texte affiché**, et le champ le
plus spécifique avant le plus général (ex. `numeric_price` avant `price` chez Tecnocasa). Il y a quelques
exceptions, quand le champ affiché est plus précis :
- Menzili `quartier` : le champ « Quartier » de la fiche passe avant le « Ville » du JSON-LD, qui vaut parfois la
  délégation ;
- Menzili `transaction` et Mubawab `type_bien` : le libellé affiché passe avant le code JSON-LD.

Le choix ne dépend **jamais de la valeur** : on ne prend pas « la plus plausible ». Les conflits restent visibles et
sont arbitrés au nettoyage.

Pour chaque variable `<concept>` :

| Colonne | Contenu |
|---|---|
| `<concept>` | valeur d'origine de l'emplacement principal (texte ou nombre, tel que sur le site) |
| `<concept>__provenance` | emplacement retenu (`<niveau>.<support>:<libellé>`) |
| `<concept>__conflit` | `True` si un autre emplacement donne une valeur incompatible, `False` s'ils concordent, vide s'il n'y a qu'une valeur |
| `<concept>__variantes` | **toutes** les valeurs d'origine, JSON `{provenance: valeur}`, quand il y en a au moins deux |

Les colonnes `__conflit` et `__variantes` n'existent que si la source publie le concept à plusieurs endroits ;
`__conflit` est absente pour les concepts non comparés (transaction, type de bien : codes et libellés différents).

**Comparaison** (technique, jamais stockée comme valeur) : nombres comparés après lecture du premier nombre
(« 465 000 TND » = 465000) ; textes sans accents ni casse ; textes inclus l'un dans l'autre compatibles (titre de
carte tronqué) ; listes d'équipements compatibles si l'une contient l'autre.

**Conflits observés** (peu nombreux) :

| Source | Concepts en conflit (nombre d'annonces) |
|---|---|
| Mubawab | titre 4, prix 2, description 1 |
| Tayara | date_publication 14, prix 2, description 1, annonceur_pro 1 |
| Tecnocasa | prix 1, localisation_affichee 1 |
| Menzili | quartier 28, s_plus_n_champ 11 |
| affare.tn | aucun |

Les conflits de **gouvernorat** (488 annonces, colonne `conflit_gouvernorat`) sont d'une autre nature : ils
comparent le gouvernorat déclaré aux localités citées dans les textes, via le référentiel de localités.

---

## 4. Statuts

`decision` résume trois contrôles indépendants, chacun avec sa **justification** lisible (règle, sens, détail,
emplacement) :

- `vente_statut` (règles V1 champ structuré, V3 titre ou accroche ; **le prix n'est jamais utilisé**) ;
- `appartement_statut` (A1 type structuré, A2/A3 texte ; duplex inclus et signalé, étage de villa → `a_verifier`) ;
- `grand_tunis_statut` (G1 gouvernorat déclaré, G2 région, G3 référentiel des localités, G4 localités citées ;
  homonymes signalés).

`decision` = `retenir` si les trois sont « oui », `exclure` si l'un est « non », sinon `a_verifier`.
La **qualité du prix** est évaluée à part (`prix_qualite_statut`, `prix_categorie_valeur`, `prix_qualite_motifs`) :
un prix faible ou ambigu ne fait jamais exclure une annonce. `prix_valeur_controle` est la valeur lue par ce
contrôle (une interprétation) ; la valeur d'origine est dans `prix`.

Règles v0.3 : ajustées sur le pilote, **pas encore validées de façon indépendante** ; le référentiel de localités
reste une hypothèse. Les 206 annonces `a_verifier` sont à trancher au nettoyage.

---

## 5. Points d'attention pour le nettoyage

- **Variables dépendantes de la cible** (fuite) : `prix_m2_site` (Menzili), `mensualite_credit_site`,
  `ancien_prix`, `montant_baisse`, `pourcentage_baisse`, `hors_concept__prix_remise_affichee`,
  `hors_concept__meilleure_offre`, `prix_montants_cites_texte`, `coherence_montants_dt_cites`, et les textes
  (titre, description, accroche, slogan) qui citent souvent le prix. La colonne `dependance_cible` du dictionnaire
  les signale.
- **Unités du prix** : DT, milliers (« 350 MD », « 350 mille ») ou millions selon les annonces ; non converties.
- **Formats hétérogènes** (exemples réels) : étages « 1er », « 2ème », « Terre », « 2 (étage moyen) » ; dates
  « 2026-05-12 » (Mubawab), « 2026-07-15 14:46:33 » (Tecnocasa), « 2026-12-13T08:27:09.000Z » (Tayara),
  « 2025-12-20T13:27:33.236+00:00 » (affare) ; booléens « Oui »/« Non », « oui »/« non » ou `True`/`False` selon la
  source ; prix en entier (« 250000 ») ou en décimal (« 350000.0 », JSON-LD Mubawab).
- **Valeurs de remplissage des sites**, conservées telles quelles : « Prix à consulter », « Prix sur demande », prix
  « 0 », surface « 1 » ou « — ». Ce ne sont pas des valeurs manquantes au sens du CSV (la cellule n'est pas vide) :
  à traiter au nettoyage.
- **Doublons** : aucune déduplication entre sources (un même bien publié sur plusieurs sites) ; à l'intérieur d'une
  source, un identifiant n'apparaît qu'une fois, mais une agence peut publier le même bien sous deux identifiants.
- **Mubawab** : deux passages (`passage` = `principal` le matin, `complement` l'après-midi).
- **Données personnelles** : téléphones et e-mails masqués (`<TEL>`, `<EMAIL>`) dans les textes et les URL ; aucun
  nom, aucune clé personnelle. Ne pas réintroduire de données personnelles à partir des pages en ligne.

Résultats et limites de la collecte : [05_collecte.md §8](05_collecte.md).
