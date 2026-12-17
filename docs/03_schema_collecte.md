# Schéma de collecte et contrôles vente / appartement / Grand Tunis

Version du schéma **0.2**, extracteur **0.3**, règles de contrôle **0.3**. Le 17/12/2026.

| Version | Contenu | Évaluation |
|---|---|---|
| Règles 0.1 | mise au point sur 67 annonces | §5 (échantillon de mise au point) |
| Règles 0.2 | le prix ne participe plus à la décision « vente » ; bloc `qualite_prix` séparé (§4.4) | pilote sur un **nouvel** échantillon : [04 §3](04_collecte_pilote.md) |
| Règles 0.3 | corrections du pilote : région du site hors Grand Tunis (G2), catégories de location et de vente (V1, A1), variantes de localités et « El Menzah » homonyme | réappliquées au pilote (non indépendant) : [04 §8](04_collecte_pilote.md) ; tests `tests/` |
| Extracteur 0.3 | paquet partagé `immo/`, annonces indisponibles signalées, sélecteur construit depuis un texte (réponses Scrapy) | valeurs extraites inchangées (résultats v0.2 identiques avant/après) |

- Implémentation de référence : paquet partagé [immo/](../immo/) (`commun.py`, `extraction.py`, `variantes.py`, `controles.py`, `enregistrement.py`, `referentiel_localites.csv`), utilisé par l'exploration et par les spiders.
- Vérification : [verification_controles_v0.3.md](../exploration/resultats/verification_controles_v0.3.md) (échantillon de mise au point), tests de non-régression `tests/` (`.venv/bin/python -m pytest`).
- Prérequis : [02_inventaire_donnees.md](02_inventaire_donnees.md) (inventaire, nature des valeurs, dépendances à la cible).

---

## 1. Principes

1. **Rien n'est supprimé à la collecte.** Une location, une villa ou une annonce hors Grand Tunis est enregistrée avec un statut de contrôle. Le nettoyage décide ; le brut permet de revenir sur la décision.
2. **Valeurs brutes + provenance.** Chaque valeur est stockée telle que le site la sert, sous une clé qui dit où elle a été lue.
3. **Variantes conservées, conflits signalés.** Une information lue à plusieurs endroits garde toutes ses valeurs, un emplacement principal et un indicateur de conflit.
4. **Interprétations isolées et traçables.** Tout ce qui relève d'une règle de notre part est rangé dans `controles`, avec une version de règles et la liste des indices qui justifient chaque décision.
5. **Aucune donnée personnelle.** Clés personnelles supprimées, téléphones et e-mails masqués dans les textes (transformations T5 et T6, [02 §3.9](02_inventaire_donnees.md)).

---

## 2. Organisation des exports bruts

```
data/raw/
├── mubawab/
│   ├── mubawab_20261218-143000.jsonl       # une annonce par ligne (schéma §3)
│   └── mubawab_20261218-143000_meta.json   # résumé de l'exécution
├── tayara/  tecnocasa/  menzili/  affare/
```

- **JSONL** : les champs diffèrent d'une source à l'autre et contiennent des listes ; les descriptions sont multilignes ; on écrit au fil de la collecte.
- **Un fichier par source et par exécution, jamais réécrit.** L'horodatage (UTC) est dans le nom.
- **`_meta.json`** contient :
  - source, version du schéma, de l'extracteur et des règles ;
  - paramètres (limites de pages ou d'annonces, délai, pagination Mubawab activée) ;
  - URL de départ ;
  - nombre de pages, de cartes, de fiches, d'erreurs HTTP ;
  - début, fin, durée.
- Le fichier transmis au nettoyage sera un **CSV aplati et harmonisé**, produit à partir de ces JSONL dans `data/processed/`. Son dictionnaire des données sera défini à l'étape 2.

---

## 3. Enregistrement brut (schéma v0.2)

### 3.1 Champs

| Champ | Type | Contenu |
|---|---|---|
| `version_schema` | texte | « 0.2 » |
| `source` | texte | `mubawab`, `tayara`, `tecnocasa`, `menzili`, `affare` |
| `id_annonce` | texte | identifiant de l'annonce sur la source |
| `url` | texte | URL de la fiche (après redirection) |
| `collecte.date_collecte_fiche` / `date_collecte_liste` | texte ISO 8601 UTC | moment de lecture de la fiche et de la page de liste |
| `collecte.statut_http` | entier | statut HTTP de la fiche |
| `collecte.url_liste`, `zone_recherche`, `page_liste`, `position_liste` | texte / entier | où et à quel rang l'annonce a été découverte |
| `collecte.recherche` | objet | critères interrogés (`transaction`, `type`). Tayara : `transaction = null`, car la catégorie mélange vente et location |
| `collecte.version_extracteur`, `date_extraction` | texte | traçabilité du code |
| `champs` | objet `{provenance: valeur}` | **toutes** les valeurs extraites de la carte et de la fiche, brutes (§3.2) |
| `variantes` | objet `{concept: {...}}` | regroupement des provenances d'une même information (§3.3) |
| `images` | liste de textes | URL des images (pas les fichiers) |
| `controles` | objet | interprétations versionnées (§4) |

### 3.2 Clés de provenance

Format : `<niveau>.<support>:<libellé ou chemin d'origine>`.

| Élément | Valeurs possibles |
|---|---|
| niveau | `carte` (page de résultats), `fiche` (page détaillée) |
| support | `html`, `jsonld`, `next` (`__NEXT_DATA__`), `vue` (attribut `:estate`), `url` |

Exemples : `fiche.jsonld:offers.price`, `fiche.html:adMainFeature[Étage du bien]`, `fiche.next:adParams[Superficie]`, `carte.vue:data[Pièces]`, `carte.html:.priceDown>bdi`.

- Les libellés d'origine sont conservés tels quels, avec leurs accents et leurs fautes : « Etat » et « État » sont deux champs différents sur Mubawab.
- Une information absente de la page n'a **pas** de clé. Elle n'est jamais remplacée par `0`, `false` ou une chaîne vide.

### 3.3 Variantes

```json
"prix": {
  "principal": "fiche.next:adDetails.price",
  "valeurs": {"fiche.next:adDetails.price": 185, "carte.next:price": 185},
  "nature": "observee",
  "dependance_cible": "cible",
  "conflit": false
}
```

- **`principal`** : première provenance présente dans l'ordre de priorité du concept (`immo/variantes.py`), la plus structurée.
- **`nature`** : `observee` ou `calculee_site`.
- **`dependance_cible`** : `cible`, `directe` (fonction du prix), `historique` (ancien prix, baisse), `texte` (le texte peut citer le prix) ou `null`.
- **`conflit`** : présent dès qu'il y a au moins deux provenances.
  - Il vaut `true` si une variante diverge du principal après une normalisation technique calculée à la volée (nombre lu dans le texte, casse, espaces, accents ; inclusion pour les titres, descriptions, localisations et listes d'équipements).
  - `provenances_divergentes` liste alors les variantes en désaccord.
- 48 concepts sont définis. Les provenances qui ne sont rattachées à aucun concept restent dans `champs`.

### 3.4 Exemple (abrégé) — Tayara, prix servi en milliers

```json
{
 "version_schema": "0.2", "source": "tayara", "id_annonce": "6b22f46d83ada23b4719c8ae",
 "url": "https://www.tayara.tn/item/6b22f46d83ada23b4719c8ae/",
 "collecte": {"date_collecte_fiche": "2026-12-17T07:20:30Z", "statut_http": 200,
   "url_liste": "https://www.tayara.tn/listing/c/immobilier/appartements/l/ben-arous/",
   "zone_recherche": "ben-arous", "page_liste": 1, "position_liste": 1,
   "recherche": {"transaction": null, "type": "appartement"}, "version_extracteur": "0.3"},
 "champs": {
   "carte.next:price": 185, "fiche.next:adDetails.price": 185,
   "fiche.next:adDetails.title": "Av s+3  avec place se parking à la cité méditerranéenne de Rades",
   "fiche.next:adParams[Type de transaction]": "À Vendre", "fiche.next:adParams[Superficie]": "100",
   "fiche.next:adParams[Chambres]": "3", "fiche.next:adDetails.location.governorate": "Ben Arous",
   "fiche.next:adDetails.location.delegation": "Radès", "fiche.next:adUserData.isShop": false, "…": "…"},
 "variantes": {"prix": {"principal": "fiche.next:adDetails.price", "valeurs": {"…": "…"}, "conflit": false}, "…": "…"},
 "controles": {
   "version_regles": "0.3",
   "vente": {"statut": "oui", "indices": [
      {"regle": "V1", "sens": "+", "detail": "transaction structurée « À Vendre »", "provenance": "fiche.next:adParams[Type de transaction]"},
      {"regle": "V3", "sens": "+", "detail": "mots de vente/location dans le titre ou l'accroche", "provenance": "fiche.next:adDetails.title"}]},
   "appartement": {"statut": "oui", "sous_type_texte": null, "indices": ["…"]},
   "grand_tunis": {"statut": "oui", "gouvernorat_reference": "Ben Arous", "conflit_gouvernorat": false, "indices": ["…"]},
   "decision": "retenir",
   "qualite_prix": {"statut": "a_verifier", "categorie_valeur": "unite_ambigue", "valeur_principale": 185,
                    "motifs": ["valeur 185 < 1 000 : milliers de dinars ou loyer"]},
   "utilisable_modele": false,
   "coherence": {"s_plus_n": 3, "chambres_differe_de_n": false},
   "conflits_emplacements": []}
}
```

Le prix 185 est conservé tel quel. L'annonce est **retenue** (vente, appartement, Grand Tunis) : le prix douteux ne change pas le périmètre. Il est marqué `a_verifier`, et le nettoyage pourra le traiter comme 185 000 DT selon une règle explicite.

---

## 4. Règles de contrôle (v0.3)

Chaque règle produit un indice `{regle, sens, detail, provenance}`. Le sens vaut `+` (dans le sens du critère), `-` (contre) ou `?` (ambigu). Statuts possibles : `oui`, `non`, `a_verifier`.

### 4.1 Vente

| Règle | Indice | Sens |
|---|---|---|
| V1 | transaction structurée : Mubawab `businessFunction` (…#Sell / …#LeaseOut), Tayara `adParams[Type de transaction]`, Tecnocasa `contract.title`, Menzili « Transaction », affare.tn `categorie.nom` (« … à vendre » / « … à louer ») | `+` vente (sell, vente, vendre), `-` location (louer, location, lease, leaseout, rent) — v0.3 : toutes les catégories |
| V2 | critère de la recherche (contexte, ne décide pas seul) | `+` |
| V3 | mots du **titre** (sinon de l'**accroche** = première ligne de la description, 120 caractères) : « à vendre », « vente », « achat », « av » en début de titre / « à louer », « location », « loyer », « par mois » | `+` / `-` / `?` si les deux |

Notations : S = sens de V1, T = sens de V3. **Le prix n'intervient pas** (v0.1 utilisait une règle V4 sur le prix, supprimée en v0.2).

| Décision | Condition |
|---|---|
| **non** | signal de location non contredit : (S = `-` et T ≠ `+`) ou (T = `-` et S ≠ `+`) |
| **oui** | signal de vente non contredit : S ≠ `-`, T ∉ {`-`, `?`}, et au moins un de S ou T vaut `+` |
| **a_verifier** | tous les autres cas, en particulier les indices contradictoires (S = `-` mais T = `+`) |

*Pourquoi l'accroche ne sert qu'en second* : les descriptions de vente parlent souvent de « location » dans un autre sens (« idéal pour un investissement locatif »).

### 4.2 Appartement et règle de périmètre

| Règle | Indice | Sens |
|---|---|---|
| A1 | type structuré : « Appartement », sous-catégorie Tayara « Appartements », catégorie affare.tn « Appartements à vendre / à louer » (v0.3 : toute catégorie contenant « appartement(s) ») | `+` ; autre type `-` |
| A1b | lien Mubawab `/fr/p/` (projet ou lotissement) | `?` |
| A2 | titre : mots d'appartement (appartement, studio, S+n, duplex, triplex, penthouse, rez-de-jardin) / d'autre bien (villa, maison, immeuble, complexe, terrain, lotissement, bureau, local, dépôt, fonds de commerce) | `+` / `-` / `?` si les deux |
| A2 | titre : « étage de villa », « rez-de-chaussée de villa » | `?` (règle P2) |
| A3 | accroche, si le titre ne dit rien | comme A2 |

| Décision | Condition |
|---|---|
| **non** | titre (ou accroche) = `-`, ou A1 = `-` sans titre `+` |
| **oui** | A1 ∈ {`+`, absent}, titre ∈ {`+`, absent}, au moins un `+` |
| **a_verifier** | autres cas (A1b, mots contradictoires, étage de villa) |

**Règle de périmètre** (justification dans [02 §3.6](02_inventaire_donnees.md)) :
- **P1** : duplex, triplex, penthouses et studios sont **inclus et marqués** dans `controles.appartement.sous_type_texte`.
- **P2** : étage ou rez-de-chaussée de villa → `a_verifier`.
- **P3** : autres types de bien → `non`.

### 4.3 Grand Tunis et conflit de gouvernorat

| Règle | Indice | Sens |
|---|---|---|
| G1 | gouvernorat déclaré (Tayara, Menzili, affare.tn), normalisé (« La Manouba » → Manouba, « Ben arous » → Ben Arous) | `+` si Tunis, Ariana, Ben Arous ou Manouba ; `-` sinon |
| G2 | région du site (Tecnocasa : « Grand Tunis », « Sousse »…) | `+` si Grand Tunis, `-` sinon |
| G3 | délégation, ville, quartier ou localisation affichée rapprochés du **référentiel de localités** | `+` / `-` / `?` |
| G4 | localités citées dans le titre et l'accroche (noms d'agence retirés) | `?` si une localité hors Grand Tunis est citée |

| Décision | Condition |
|---|---|
| **non** | gouvernorat déclaré hors périmètre ; ou, sans gouvernorat déclaré, G3 = `-`, ou **G2 = `-` (région du site hors Grand Tunis) sans localité du Grand Tunis** (v0.3) |
| **a_verifier** | localité hors périmètre citée (G4) ; aucune information de localisation exploitable ; ou G2 = `-` contredit par une localité du Grand Tunis (v0.3) |
| **oui** | autres cas |

**Gouvernorat de référence** : le gouvernorat déclaré ; à défaut, celui de la délégation ou ville (Mubawab, Tecnocasa) ; à défaut, la première localité reconnue.

**`conflit_gouvernorat`** : une localité reconnue (délégation, quartier, titre, accroche) relève d'un **autre** gouvernorat du Grand Tunis que la référence. C'est un signalement pour le nettoyage, pas une exclusion.

**Homonymes** (« Cité Olympique » : Tunis et Radès ; v0.3 : « El Menzah » seul, qui désigne la délégation de Tunis ou l'ensemble des El Menzah 1 à 9) : notés dans `localites_homonymes`, ignorés pour décider et pour détecter un conflit. Conséquence assumée : « El Menzah » (municipalité Tecnocasa) / « Menzah 7 » n'est plus signalé comme conflit.

⚠ **Le référentiel `immo/referentiel_localites.csv` est une hypothèse** (connaissances générales). Il doit être validé sur le découpage administratif officiel avant le nettoyage. Les conflits « El Menzah 9 → Ariana » et « El Manar → Tunis » en dépendent.

### 4.4 Indices sur le prix et cohérence

- **`controles.qualite_prix`** (v0.2), évaluée **séparément** de la transaction et du périmètre :
  - `categorie_valeur` : `absente` (absent, non numérique, ≤ 10) | `unite_ambigue` (11–999 : milliers ou loyer) | `ordre_de_loyer` (1 000–29 999) | `plausible_vente` (≥ 30 000) ;
  - `motifs` : catégorie, texte en milliers (« mdt »), incohérence avec la transaction décidée ;
  - `statut` : `absent` | `a_verifier` | `exploitable`, avec la valeur principale, sa provenance, la devise affichée et les montants cités. **Aucune conversion.**
  - Un prix nul, faible ou ambigu ne suffit jamais à classer une annonce comme location ou hors périmètre.
- **`controles.coherence`** :
  - S+n (lu dans le champ « Sous-type » ou « PIÈCES », sinon dans le titre) ;
  - `chambres_differe_de_n` ;
  - `pieces_differe_de_n_plus_1` ;
  - `prix_texte_different` (un montant en DT ≥ 1 000 est cité, mais aucun n'est égal au prix) ;
  - montants cités.

### 4.5 Décision globale

`utilisable_modele` = `decision` vaut `retenir` **et** `qualite_prix.statut` vaut `exploitable`.

`decision` (périmètre) vaut :
- `exclure` si un des trois critères vaut `non` ;
- `retenir` si les trois valent `oui` ;
- `a_verifier` sinon.

Elle sert au nettoyage. Aucune ligne n'est retirée du brut.

---

## 5. Vérification sur l'échantillon déjà examiné (règles v0.1)

> Résultats des versions suivantes sur ce même échantillon : v0.2 et v0.3, vente 65 correctes et 2 renvoyées à vérifier (le prix ne tranche plus), appartement 67/67, Grand Tunis 67/67, conflits 5/5 sans faux positif ([v0.2](../exploration/resultats/verification_controles_v0.2.md), [v0.3](../exploration/resultats/verification_controles_v0.3.md)).

**Méthode**

1. Les 67 fiches de l'inventaire ont été **étiquetées à la main** (`exploration/attendu_echantillon.json`) **avant** l'écriture des règles, en lisant titre, description et champs.
2. Une seule étiquette a été corrigée avant la première exécution des règles : le conflit de gouvernorat de Tayara `6b22d0e9`, pour l'aligner sur le critère appliqué à `6b22d197`. La correction est notée dans le fichier.
3. Comparaison par critère :
   - **correct** : la règle donne l'étiquette attendue ;
   - **renvoyé à vérifier** : la règle dit `a_verifier` alors que l'étiquette est `oui` ou `non` (prudent, sans conséquence sur les données) ;
   - **erreur** : la règle dit `oui` ou `non` à tort.

### 5.1 Résultats

| Critère | 1er passage | Après ajustement (v0.1) |
|---|---|---|
| Vente | 66 correctes, 1 renvoyée à vérifier, 0 erreur | identique |
| Appartement | 67 correctes | identique |
| Grand Tunis | 67 correctes | identique |
| Conflit de gouvernorat | 5 vrais positifs, **3 faux positifs**, 0 faux négatif | 5 vrais positifs, 0 faux positif, 0 faux négatif |
| Conflits entre emplacements | 1 (faux : format d'affichage) | 0 |
| Test de détection (7 valeurs altérées ou témoins) | — | 7/7 |
| Tirage de l'échantillon reproduit | — | 67/67 URL identiques |

**Cas renvoyé à vérifier (vente).** Tayara `6b22d0e9` : titre « A VENDRE », prix 375 000, mais champ transaction « À Louer ». Le champ structuré est faux ; la règle le détecte (indices contradictoires) sans trancher.

**Ajustements après le 1er passage**, et leur justification :

| Faux positif | Cause | Correction |
|---|---|---|
| Deux annonces Tayara à Manouba | l'accroche cite l'agence « La Méditerranée **Bardo** », lue comme une localité (Tunis) | retrait des noms d'agence (« agence … vous propose ») avant la recherche de localités |
| Tecnocasa 74383 | « Cité Olympique » attribuée à Tunis alors que le bien est à Radès | homonymes déclarés dans le référentiel et ignorés |
| Mubawab 8358031 (conflit entre emplacements) | « La Manouba à La Manouba » (fiche) contre « La Manouba » (carte) : même information, format différent | comparaison par inclusion pour la localisation affichée |

⚠ **Les règles ont été ajustées sur le même échantillon que celui de la vérification.** Le score après ajustement est donc **optimiste**. Il doit être confirmé sur un **nouvel échantillon**, tiré après l'implémentation des spiders (étape 4).

### 5.2 Ce que la vérification a aussi montré

- **Décisions** : 59 fiches `retenir`, 6 `exclure` (4 locations, 1 villa, 1 complexe résidentiel), 2 `a_verifier` (l'étage de villa, règle P2, et la fiche Tayara « A VENDRE » / « À Louer »).
- **Cohérence** (signalée, non corrigée) :
  - chambres ≠ S+n : 4 cas sur 44 (S3 avec 4 chambres, S+3 avec 1 chambre, S1 avec 2 chambres) ;
  - pièces ≠ n+1 : 6 cas sur 20 (S3 avec « 1 pièce », S+3 avec « 3 pièces ») ;
  - montant cité ≠ prix : 3 cas sur 17, dont un montant annexe (Tecnocasa « 25 000 DT »). Cet indice est donc faible.
- **Un défaut d'extraction trouvé et corrigé** : le masquage des téléphones s'appliquait à un identifiant Tayara (`…eedf<TEL>ca1f1`), qui ne se rattachait plus à sa carte. Le masquage est désormais limité aux textes libres et borné aux mots entiers ; 9 cas de test documentés dans `commun.py`.
- **Aucune donnée personnelle** dans les résultats versionnés (recherche de numéros, d'e-mails et de clés personnelles : seuls des fragments d'identifiants d'images ressortent).

### 5.3 Limites

- Échantillon de 67 fiches, lues un seul jour ; cartes et fiches lues à quelques minutes d'intervalle. Les conflits réels entre emplacements, absents ici, apparaîtront surtout lors de collectes longues.
- Les seuils de prix (1 000 et 30 000 DT) sont des choix raisonnés, non appris. Une vente réelle à moins de 30 000 DT, ou un loyer très élevé, passerait en `a_verifier`.
- La liste des mots de V3 et A2 est en français. Les titres en arabe (vus sur immobilier.com.tn, rares ici) ne sont pas couverts.
- Le référentiel de localités est incomplet et non validé (§4.3).

---

## 6. Commandes

Depuis la racine du projet :

```bash
.venv/bin/python exploration/choisir_echantillon.py --verifier   # le tirage redonne les 67 URL en cache
.venv/bin/python exploration/verifier.py                         # régénère exploration/resultats/
```

Lecture des résultats :
- `exploration/resultats/verification_controles_v<règles>.md` : bilan, écarts avec l'étiquetage, conflits, test de détection, test de séparation, cohérence, indices de prix (un fichier par version des règles : v0.2, v0.3) ;
- `exploration/resultats/echantillon_enregistrements_v<règles>.jsonl` : les 67 enregistrements au format du schéma v0.2.
- `.venv/bin/python -m pytest` : tests de non-régression.

Les fonctions d'extraction et de contrôle sont indépendantes de Scrapy (elles prennent un sélecteur `parsel`). Elles seront appelées par les spiders à l'étape 4.
