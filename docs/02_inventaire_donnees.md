# Inventaire des informations disponibles par source

Préalable au schéma de collecte (étape 2). Observations du **17/12/2026**. Révision 2 du même jour.

## Révisions

| Révision | Changement | Justification |
|---|---|---|
| 2 | Exploration rapatriée dans [exploration/](../exploration/) : scripts, URL, paramètres de tirage, manifestes, résultats | Rendre l'inventaire reproductible et vérifiable par les coéquipiers ; séparer confirmé et hypothèse ([exploration/README.md](../exploration/README.md)) |
| 2 | §2.1 : on garde **toutes** les variantes d'une information avec leur provenance, plus un emplacement principal et un indicateur de conflit | Une copie identique aujourd'hui peut diverger demain (carte et fiche lues à des moments différents) ; supprimer les copies effacerait la preuve du conflit |
| 2 | §3.3 à §3.6 : prix conservés tels que fournis + indices d'unité ; montant de baisse ≠ ancien prix ; année de construction, état du bien et état du chantier séparés ; règle explicite pour les duplex | La révision 1 mélangeait des informations différentes (baisse rangée sous « ancien prix », « neuf » déduit dans les correspondances) |
| 2 | §3.2 : prix au m² et mensualité **conservés** (et non plus exclus), marqués « calculé par le site » et « dépend de la cible » | Utiles en EDA et pour contrôler la cible ; c'est leur usage comme prédicteur qui est interdit |
| 2 | §3.9 : transformations faites pendant l'extraction listées (T1–T6) | Distinguer les opérations techniques des interprétations métier, isolées dans `controles` |
| 2 | §4 : remplacée par le schéma de collecte v0.2 ([03_schema_collecte.md](03_schema_collecte.md)) | Le schéma a été implémenté et vérifié sur l'échantillon |

## 0. Méthode

**Échantillon examiné**

| Source | Cartes de résultats analysées | Fiches détaillées analysées | Couverture |
|---|---|---|---|
| Mubawab | 198 (6 pages de liste) | 15 | 4 régions + page 2 de Tunis ; 2 annonces classiques (`/fr/a/`) et 1 annonce promoteur (`/fr/pa/`) par région |
| Tayara | 150 (5 pages) | 16 | 3 ventes probables et 1 location probable par gouvernorat |
| Tecnocasa | 30 (2 pages) | 12 | 1 annonce sur 2 des pages 1 et 2 |
| Menzili | 110 (5 pages) | 12 | 3 par gouvernorat |
| affare.tn | 170 (6 pages, dont `?o=2`, `?o=3`) | 12 | 3 par gouvernorat |

- Fiches tirées au hasard dans les listes (graine 7, paramètres dans `exploration/choisir_echantillon.py`), une requête toutes les 2 s.
- Toutes les fiches ont répondu HTTP 200.
- **Reproduire** : `.venv/bin/python exploration/choisir_echantillon.py --verifier` (redonne les 67 URL), puis `.venv/bin/python exploration/verifier.py`.
- Présence de chaque provenance, recalculée par le script : [exploration/resultats/inventaire_resume.json](../exploration/resultats/inventaire_resume.json).

**Lecture des tableaux**

- **Disponibilité** = nombre d'annonces de l'échantillon où l'information est présente (ex. `13/15`). Sur 12 à 16 fiches, ce sont des **ordres de grandeur**, pas des taux précis.
- **Valeurs observées** : copiées telles quelles. Les données personnelles sont remplacées par `<masqué>`.
- Les champs purement techniques (`@type`, `meiliSynced`, `producttype`, `ad_type`, `country`, `network`, identifiants internes de catégorie…) sont recensés mais omis des tableaux.

---

## 1. Inventaire par source

### 1.1 Mubawab

Supports : HTML statique + un bloc JSON-LD `RealEstateListing` sur la fiche.

| Libellé d'origine | Emplacement | Valeurs observées | Cartes | Fiches | Remarques |
|---|---|---|---|---|---|
| `adId` | carte `input.adId` ; URL `/fr/a/<id>/` | `8364580` | 193/198 | URL | absent sur les 5 cartes « projet » `/fr/p/` |
| type de lien | URL | `a` (149), `pa` (44), `p` (5) | 198/198 | — | `pa` = annonce promoteur (neuf), `p` = projet/lotissement |
| prix | carte `.priceTag` ; fiche `h3.orangeTit` | « 325 000 TND », « Prix à consulter » | 198/198 | 15/15 | **« Prix à consulter » : 47/198 cartes, 4/15 fiches** |
| `offers.price`, `priceCurrency` | JSON-LD | `325000.0`, `TND` | — | 11/15 | absent quand le prix est « à consulter » |
| « Baisse du prix » | carte, mention | « Baisse du prix 30 000 TND » | ~10/198 | — | à côté du prix courant |
| titre | carte `h2.listingTit` ; fiche `h1` ; JSON-LD `name` | « S+2 en vente », « Duplex en vente » | 198/198 | 15/15 | souvent générique |
| localisation | carte `span.listingH3` « quartier, ville » ; fiche `h3.greyTit` « quartier à ville » | « El Aouina, Tunis », « Bou Mhel Bassatine » | 198/198 | 15/15 | parfois un seul niveau |
| `containedInPlace.name` / `address.addressLocality` | JSON-LD | « El Aouina » / « Tunis », « La Marsa », « Ezzahra » | — | 15/15 | `addressLocality` = **ville** au sens Mubawab (municipalité), pas le gouvernorat |
| `lat` / `lon` | fiche, attributs HTML | `36.8533886, 10.2504908` | — | 15/15 | précision inconnue |
| surface (icône `icon-triangle`) | `.adDetailFeature` ; JSON-LD `floorSize.value` (`MTR`) | « 101m² » ; `101` | 191/198 | 15/15 | habitable ou totale : non précisé |
| pièces (`icon-house-boxes`) | `.adDetailFeature` ; JSON-LD `numberOfRooms` | « 4 Pièces », « 1 Pièce » | 165/198 | 13/15 | **incohérent avec S+n** (voir §2.2) |
| chambres (`icon-bed`) | `.adDetailFeature` ; JSON-LD `numberOfBedrooms` | « 3 Chambres », « 1 Ch. » | 189/198 | 15/15 | |
| salles de bain (`icon-bath`) | `.adDetailFeature` ; JSON-LD `numberOfBathroomsTotal` | « 2 Salles de bains » | 173/198 | 13/15 | |
| « Type de bien » | `.adMainFeature` ; JSON-LD `itemOffered.@type` | Appartement ; `Apartment` | — | 15/15 | toujours « Appartement », même pour un « complexe résidentiel » de 500 m² |
| « Etat » | `.adMainFeature` | Jamais habité / rénové ; Bon état / habitable ; À rénover | — | 13/15 | état du logement |
| « État » (avec accent) | `.adMainFeature` ; carte icône `icon-crane` | En cours de construction ; Finalisé | 5/198 | 5/15 | **état du chantier** (neuf), libellé presque identique à « Etat » |
| « Années » | `.adMainFeature` | Moins d'un an ; 1-5 ans ; 10-20 ans | — | 3/15 | âge par tranche |
| « Étage du bien » | `.adMainFeature` | 1er ; 2ème ; 5ème | — | 7/15 | |
| « Standing » | `.adMainFeature` ; carte `icon-award` | Haut standing | 4/198 | 5/15 | |
| « Livraison: » | `.adMainFeature` ; carte `icon-hand-key` | décembre 2028 ; juin 2027 | 4/198 | 4/15 | programmes neufs |
| « Type du sol » | `.adMainFeature` | Marbre ; Carrelage | — | 4/15 | |
| « Orientation » | `.adMainFeature` | Nord | — | 0/15 (vu à l'étape 1) | rare |
| équipements | `.adFeature` (carte et fiche) | Terrasse, Garage, Ascenseur, Concierge, Climatisation, Chauffage central, Double vitrage, Porte blindée, Cuisine équipée, Jardin, Piscine… | 181/198 | 14/15 | **liste de présence** : une absence ne veut pas dire « non » |
| description | carte `p.listingP` (extrait) ; fiche `.blockProp` ; JSON-LD `description` | — | 198/198 | 15/15 | |
| `datePosted` / `dateModified` | JSON-LD | 2024-11-26 / 2026-12-16 | — | 15/15 | `datePosted` peut remonter à 2024 |
| mise en avant | carte, classe CSS | `premium`, `sPremium` | 111/198 | — | promotion payante |
| `offers.seller` | JSON-LD | `@type` RealEstateAgent, nom `<masqué>` | — | 15/15 | toujours « agence » dans l'échantillon |

### 1.2 Tayara

Supports : JSON `__NEXT_DATA__` (cartes : `searchedListingsAction.newHits[]` ; fiche : `adDetails`).

| Libellé d'origine | Emplacement | Valeurs observées | Cartes | Fiches | Remarques |
|---|---|---|---|---|---|
| `id` | hit / `adDetails` | `6b228073d9a026896d946295` | 150/150 | 16/16 | |
| `title` | hit / `adDetails` | « A vendre S+1 jamais habité à la Nouvelle médina » | 150/150 | 16/16 | |
| `description` | hit / `adDetails` | texte avec émojis | 150/150 | 16/16 | carte jusqu'à 1 796 caractères (⚠️ complétude à vérifier) |
| `price` | hit / `adDetails` | `0`, `185`, `750`, `465000` | 150/150 | 16/16 | entier sans devise ; **0 = absent**, **185 = 185 000 DT** (milliers), loyers mensuels |
| `adParams` « Type de transaction » | fiche | « À Vendre », « À Louer » | — | 16/16 | **absent de la carte** ; une erreur constatée (§2.3) |
| `adParams` « Superficie » | fiche | `"80"`, `"200"` | — | 14/16 | chaîne ; manque 2 fois alors que la description donne « 110.27 m² », « 101,5 » |
| `adParams` « Chambres » | fiche | `"2"` | — | 16/16 | |
| `adParams` « Salles de bains » | fiche | `"1"`, `"2"` | — | 16/16 | |
| `location.governorate` | hit / `adDetails` | Tunis, Ariana, Ben Arous, La Manouba | 150/150 | 16/16 | |
| `location.delegation` | hit / `adDetails` | L Aouina, Medina Jedida, **Tunis**, **Ariana** | 150/150 | 16/16 | **= nom du gouvernorat dans 41/150 cas** (imprécis) |
| `location.coordinates` | `adDetails` | `{}` | — | 0/16 renseignées | |
| `publishedOn` | hit `metadata` / `adDetails` | `2026-12-16T12:13:39.000Z` | 150/150 | 16/16 | ⚠️ première publication ou republication : à vérifier |
| `publisher.isShop` | hit `metadata` / fiche `adUserData` | `true` 43/150 | 150/150 | 16/16 | annonceur professionnel (boutique) ; nom et avatar non conservés |
| `sold`, `deleted`, `state` | `adDetails` | `false`, `false`, `2` | — | 16/16 | utiles pour écarter les annonces retirées |
| `images[]` | hit / `adDetails` | URL `cdn.tayara.tn` | 150/150 | 16/16 | |
| `phone`, `adUserData` (nom, téléphone) | `adDetails` | `<masqué>` | — | 16/16 | **données personnelles, exclues** |

### 1.3 Tecnocasa

Supports : attribut Vue `:estate` (carte : `<estate-card>` ; fiche : `<estate-show-v2>`, beaucoup plus riche).

| Libellé d'origine | Emplacement | Valeurs observées | Cartes | Fiches | Remarques |
|---|---|---|---|---|---|
| `id` | `:estate` | `74286` | 30/30 | 12/12 | |
| `detail_url` | `:estate` | `…/vendre/appartement/grand-tunis/aouina/74241.html` | 30/30 | 12/12 | contrat, type et commune dans l'URL |
| `title` | `:estate` | « S+3 en vente », « Duplex en vente » | 30/30 | 12/12 | généré par le site (sous-type + contrat) |
| `price` / `numeric_price` / `costs.price` / data « Prix de bien » | `:estate` | « 250 000 DT » / `250000` | 30/30 | 12/12 | 4 copies du même prix |
| `previous_price` | `:estate` | « 410 000 DT » | 12/30 | 5/12 | **la valeur peut augmenter** (380 000 → 395 000) ; aberration ×10 vue à l'étape 1 |
| `discount`, `discount_percentage`, `is_discounted` | `:estate` | « 10 000 DT », « 3% », « -15 000 DT » | 30/30 | 12/12 | dérivés de `previous_price` |
| `costs.mortgage_payment_value` | fiche | « 4.410 » (DT/mois) | — | 12/12 | **calculé à partir du prix** |
| `surface` / `numeric_surface` / data « Surface » | `:estate` | « 82 m² » / `"82.00"` / « 82 m2 » | 30/30 | 12/12 | |
| `rooms` / `rooms_short` / data « Pièces » | `:estate` | « 3 pièces » / `3` | 28/30 | 11/12 | **incohérent** avec le sous-type (§2.2) |
| data « Sous-type » | fiche | S+1, S+2, S+3 | — | 12/12 | source la plus fiable du S+n |
| `type.title` / data « Typologie » | `:estate` | Appartement | — | 12/12 | |
| `contract.title` | `:estate` | Vente | — | 12/12 | |
| `province.title` / data « Région » | fiche | Grand Tunis | — | 12/12 | ne distingue pas les 4 gouvernorats |
| `city.title` / data « Municipalité » | fiche | Ain Zaghouan, Aouina, Ennasr, Ariana | — | 12/12 | |
| `district.title` | fiche | Ain Zaghouane, Pôle Technologique, Ennasr 2 | — | 12/12 | quartier |
| `subtitle` | `:estate` | « Ariana - Pôle Technologique » | 30/30 | 12/12 | concaténation commune / adresse / quartier |
| `address` / data « Adresse » / data « Postal Code » | fiche | « Rue …, 39 » / `2080` | — | 12/12 ; 8/12 ; 12/12 | adresse précise : **non conservée** ; code postal ⚠️ à vérifier (1100 pour Aouina et Ain Zaghouan) |
| `latitude`, `longitude`, `media.map.exact` | fiche | `36.8609, 10.277`, `true` | — | 12/12 | **`exact = false` sur 4/12** |
| `features.floor` / data « étage » | fiche | « 3 (étage moyen) », « Terre », « Bas » / `3` | — | 12/12 ; 8/12 | « Terre » = rez-de-chaussée ; « Bas » ambigu ; data « étage » absent pour Terre/Bas |
| `features.elevator` | fiche | Oui | — | 2/12 | absence ≠ non |
| `features.air_conditioning` | fiche | « Autnome (Climatisation Split) » | — | 5/12 | |
| `features.heating` | fiche | « Centrale (Gaz) » | — | 6/12 | |
| `features.category` / data « Catégorie » | fiche | Moyen standing, Haut standing, **Ancien** | — | 12/12 | « Ancien » mélange âge et standing |
| `build_year` (×3) | fiche | 2000, 2014, 2026 | — | 12/12 | |
| `features.free` | fiche | Oui / Non | — | 12/12 | logement libre d'occupation |
| `services` (nome-macro) | fiche | Balcon, Ascenseur, Interphone, Gardien, Parking public, Terrasse | — | 7/12 | |
| `services.rooms` | fiche | « Chambre à coucher : Fr_tecnocasa.PAROLE.luminoso » | — | 8/12 | libellés non traduits, peu exploitables |
| `costs.expenses` / data « Dépenses annuelles » | fiche | 65 DT | — | 1/12 | rare |
| `points_of_interest.*` | fiche | listes (école, marché, pharmacie, transport…) avec distance | — | 12/12 | calculées par le site |
| `description` | fiche | HTML (`<p>…</p>`) | — | 12/12 | |
| `last_published_at` | fiche | `2026-12-16 17:42:45` | — | 12/12 | dernière (re)publication |
| `virtual_tour` | `:estate` | URL | 6/30 | 2/12 | |
| `agency` | `:estate` | `<masqué>` | — | — | agence Tecnocasa, non nécessaire |

### 1.4 Menzili

Supports : HTML rendu côté serveur + JSON-LD `Product` et `BreadcrumbList` sur la fiche.

| Libellé d'origine | Emplacement | Valeurs observées | Cartes | Fiches | Remarques |
|---|---|---|---|---|---|
| identifiant | fin du slug d'URL ; JSON-LD `sku` | `cmwcf8uej006mgsq42qsld8yl` | 110/110 | 12/12 | |
| badge « Vente » / « Transaction » / `businessFunction` | carte / Caractéristiques / JSON-LD | Vente ; `…#Sell` | 110/110 | 12/12 | |
| type + S+n | carte `span` | « Appartement S+3 », « Appartement » | 110/110 | — | |
| « Type de bien » / `category` | Caractéristiques / JSON-LD | Appartement | — | 12/12 | **une villa de 400 m² classée « Appartement »** |
| « PRIX DE VENTE » / « Prix de vente » / `offers.price` | carte / fiche / JSON-LD | « 230 000 DT », « Prix sur demande » ; `230000` | 110/110 | 12/12 | « Prix sur demande » : 5/110 |
| « AU M² » / « … DT le m² » | carte / fiche | « 575 DT le m² » | 102/110 | 12/12 | **= prix ÷ surface (vérifié 12/12)** |
| « SURFACE » / « Surface » / additionalProperty « Surface » (`MTK`) | carte / Caractéristiques / JSON-LD | « 98 m² » ; `98` | 110/110 | 12/12 | la description peut donner une autre valeur |
| « PIÈCES » | carte | « S+3 », « — » | 110/110 (6 « — ») | — | **libellé « Pièces » mais valeur S+n** |
| « Chambres » | Caractéristiques / JSON-LD | `3` | — | 12/12 | |
| « SDB » / « Salles de bain » | carte / Caractéristiques / JSON-LD | `1`, « — » | 110/110 | 12/12 | « — » = non renseigné |
| « Meublé » | Caractéristiques / JSON-LD | Non | — | 12/12 | |
| additionalProperty « Gouvernorat » ; fil d'Ariane niveau 1 | JSON-LD | Tunis, Ariana, Ben Arous, Manouba | — | 12/12 | |
| « Délégation » ; fil d'Ariane niveau 2 | Caractéristiques / JSON-LD | Ariana Ville, Le Kram, Radès | — | 12/12 | |
| « Quartier » | Caractéristiques | El Menzah 7, Jardins de Carthage | — | 9/12 | |
| additionalProperty « Ville » | JSON-LD | El Menzah 7, **Ben Arous** | — | 12/12 | = quartier s'il existe, sinon délégation ou gouvernorat |
| localisation carte | carte | « Jardins de Carthage, Jardins de Carthage », « Tunis » | 110/110 | — | |
| `lat` / `lng` | JSON embarqué | `36.86569, 10.16873` | — | 12/12 | **souvent le centre de la délégation** : 3 annonces d'Ariana Ville partagent ces coordonnées ; « 36.81, 10.1 » pour Manouba ; le site indique « Position approximative » |
| « Équipements » | fiche, liste | Climatisation, Chauffage, Jardin, Terrasse, Balcon, Parking, Garage, Ascenseur, Concierge, Sécurité, Wifi, Cuisine équipée | — | 8/12 | liste de présence |
| « Description » / JSON-LD `description` | fiche | — | — | 12/12 | |
| nom de l'annonceur | fiche | `<masqué>` | — | 12/12 | personne ou agence, non structuré → **non conservé** |
| date de publication, étage, état | — | — | ❌ | ❌ | non trouvés |

### 1.5 affare.tn

Supports : JSON `__NEXT_DATA__` (cartes : `ox.annonces.listeAnnonces[]` ; fiche : `ox.annonce`).

| Libellé d'origine | Emplacement | Valeurs observées | Cartes | Fiches | Remarques |
|---|---|---|---|---|---|
| `id` / `slogan` | annonce | `269764` / `a-vendre-appartement-s-2-…-269764` | 170/170 | 12/12 | |
| `titre` | annonce | « A vendre », « Appartement S+4 À L aouina » | 170/170 | 12/12 | parfois sans contenu |
| `description` | fiche | — | — | 12/12 | **contient des numéros de téléphone** → masquage |
| `prix` | annonce | `695000`, `7000` | 161/170 | 12/12 | 7 000 = location dans la catégorie vente |
| `createdAt` | annonce | `2026-11-16T13:48:38.804+00:00` | 170/170 | 12/12 | |
| `categorie.nom` | annonce | « Appartements à vendre » | 170/170 | 12/12 | contient une location et un « étage de villa » (1/12 chacun) |
| `region.ville.nom` | annonce | Tunis, Ariana, Ben arous, Manouba | 170/170 | 12/12 | = **gouvernorat** |
| `region.nom` | annonce | La Marsa, Manar, Medina Jedida | 170/170 | 12/12 | = délégation ou zone |
| params `adresse` | annonce | « Jardin de Carthage », « borj cedria » | 121/170 | 9/12 | texte libre, contredit parfois `region.nom` |
| params `chambre` | annonce | `"3"` | 170/170 | 12/12 | |
| params `salles_de_bains` | annonce | `"2"` | 166/170 | 12/12 | |
| params `superficie` | annonce | `"150"` | 163/170 | 11/12 | |
| params `meublee` / `ascenseur` / `parking` | annonce | `oui` / `non` | 137 / 139 / 146 sur 170 | 9 / 9 / 10 sur 12 | **« non » explicite possible** |
| params `disponible_le` | annonce | « Immédiatement », « 1/11/2026 », « oui » | 58/170 | 7/12 | texte libre |
| `active` | annonce | carte `false`, fiche `true` | 170/170 | 12/12 | non fiable sur la carte |
| `boutique` (présence) | fiche | `<masqué>` | — | 3/12 | indicateur d'annonceur professionnel |
| `user_id`, `user`, `numero`, `numeroWhatsApp`, `prefix`, `ip` | annonce | `<masqué>` | — | 12/12 | **données personnelles, exclues** (y compris l'IP présente dans `similarAnnonces`) |

---

## 2. Informations en double et ambiguïtés

### 2.1 Même information à plusieurs emplacements

| Source | Information | Emplacements | Concordance mesurée |
|---|---|---|---|
| Mubawab | prix, surface, pièces, chambres, SdB | HTML (carte et fiche) et JSON-LD | **identiques 15/15** : même donnée, le JSON-LD est déjà numérique |
| Mubawab | titre, description | `h1` / JSON-LD `name` ; `.blockProp` / JSON-LD `description` | identiques |
| Tecnocasa | prix | `price`, `numeric_price`, `costs.price`, data « Prix de bien » | identiques 12/12 |
| Tecnocasa | surface ; pièces ; année ; standing | 3 copies ; `rooms` = data « Pièces » ; 3 copies ; `features.category` = data « Catégorie » | identiques |
| Tecnocasa | étage | `features.floor` (texte) vs data « étage » (nombre) | identiques quand l'étage est un nombre ; data absent pour « Terre » ou « Bas » |
| Menzili | prix, surface, chambres, SdB | carte, Caractéristiques, JSON-LD | identiques 12/12 |
| Menzili | délégation ; gouvernorat | Caractéristiques = fil d'Ariane niveau 2 ; JSON-LD = fil niveau 1 | identiques |
| Tayara | prix, localisation, date | carte et fiche | identiques |
| affare.tn | paramètres | carte et fiche | identiques ; la fiche ajoute la description |

**Conséquence (révisée).** Pour chaque information :
- on définit un **emplacement principal** (le plus structuré, listé en premier dans `immo/variantes.py`) ;
- on **conserve toutes les variantes** avec leur provenance ;
- on **signale un conflit** quand elles divergent après une normalisation purement technique (nombre lu dans le texte, espaces, casse).

Sur l'échantillon, aucun conflit réel n'est apparu, car cartes et fiches ont été lues le même jour. Le mécanisme de détection a été vérifié sur 7 cas altérés volontairement (7/7, voir [verification_controles_v0.3.md](../exploration/resultats/verification_controles_v0.3.md)).

### 2.2 S+n, chambres et pièces

Convention tunisienne : **S+n = n chambres + un salon**, soit n+1 pièces principales.

| Source | Annonces avec S+n lisible | Chambres = n | Pièces = n+1 | Cas divergents observés |
|---|---|---|---|---|
| Mubawab | 10/15 (titre) | 8/10 | 6/9 | S3 avec 4 chambres (2 fois) ; S3 avec « 1 Pièce » (2 fois) ; S2 avec 4 pièces |
| Tecnocasa | 12/12 (« Sous-type ») | — (`bedrooms` toujours vide) | 9/11 | S+3 avec « 3 pièces » (2 fois) |
| Menzili | 11/12 (titre) ; carte « PIÈCES » | 9/11 | — | S+2 avec 3 chambres ; S+3 avec 4 chambres |
| Tayara | 14/16 (titre) | 13/14 | — | S+3 avec 1 chambre |
| affare.tn | 6/12 (titre) | 5/6 | — | S1 avec 2 chambres |

**Recommandation.** Conserver séparément :
- le texte source du S+n (titre ou champ « Sous-type » / « PIÈCES ») ;
- les chambres déclarées ;
- les pièces déclarées.

Ne pas déduire l'un de l'autre au moment de la collecte : l'arbitrage se fait au nettoyage.

### 2.3 Prix, transaction et type de bien

| Problème | Cas observés |
|---|---|
| Prix absent | Mubawab « Prix à consulter » 47/198 ; Menzili « Prix sur demande » 5/110 ; Tayara `price = 0` ; affare.tn sans prix 9/170 |
| Prix en milliers | Tayara `185` pour un S+3 à vendre ; descriptions « 270 MD », « 130 000 MD » (sic) |
| Champ et description en conflit | Tayara : `price` 195 000, description « 167 000 DT » |
| Transaction erronée | Tayara : titre « A VENDRE : appartement S+2 », prix 375 000, mais `Type de transaction` = « À Louer » |
| Location dans une catégorie vente | affare.tn « A louer un duplex neuf », prix 7 000 ; Mubawab villa « À louer » (étape 1) |
| Autre bien dans la catégorie « appartement » | Menzili villa de 400 m² ; Mubawab « complexe résidentiel » 500 m² ; affare.tn « étage de villa » ; duplex (Mubawab, Tecnocasa) |
| Ancien prix | Tecnocasa : l'ancien prix peut être inférieur au prix courant (`discount` « -15 000 DT ») |

### 2.4 Localisation : mêmes mots, niveaux différents

| Niveau administratif | Mubawab | Tayara | Tecnocasa | Menzili | affare.tn |
|---|---|---|---|---|---|
| Gouvernorat | ❌ (à déduire) | `governorate` | ❌ (« Grand Tunis ») | « Gouvernorat » | `region.ville` |
| Délégation / municipalité | `addressLocality` (« ville ») | `delegation` (parfois = gouvernorat) | `city` / « Municipalité » | « Délégation » | `region.nom` |
| Quartier | `containedInPlace` | ❌ | `district` | « Quartier » (9/12) ; « Ville » | params `adresse` (texte libre) |
| GPS | `lat`/`lon` | ❌ | exact ou approximatif | centre de délégation | ❌ |

- Le mot « ville » désigne une municipalité sur Mubawab, un quartier dans le JSON-LD de Menzili, et un gouvernorat sur affare.tn.
- Erreurs constatées :
  - Tayara : annonce « Nouvelle Médina » (Ben Arous) déclarée Tunis / Tunis ;
  - affare.tn : `region.nom` La Marsa mais adresse « El Aouina », `region.nom` Ben Arous mais adresse « borj cedria » ;
  - Mubawab : exemples relevés à l'étape 1.
- **Homonymes** (révision 2) : « Cité Olympique » existe à El Menzah (Tunis) et à Radès (Ben Arous). Tecnocasa 74383 situe le bien à Radès, quartier Cité Olympique. Une localité homonyme ne doit servir ni à décider ni à détecter un conflit.
- **Noms d'agence** (révision 2) : « Agence immobilière La Méditerranée **Bardo** » en tête de description n'indique pas la localisation du bien. Ces mentions sont retirées avant la recherche de localités.

### 2.5 Dates

| Source | Champ | Sens probable |
|---|---|---|
| Mubawab | `datePosted`, `dateModified` | première publication, dernière modification |
| Tayara | `publishedOn` | ⚠️ publication ou republication |
| Tecnocasa | `last_published_at` | dernière (re)publication |
| affare.tn | `createdAt` | création de l'annonce |
| Menzili | — | absente |

Ces dates n'ont pas la même signification d'une source à l'autre. Il faut garder le libellé d'origine.

### 2.6 Doublons entre plateformes

Cas confirmé dans l'échantillon : la même annonce figure sur **Menzili** et **affare.tn**.

| Élément | Menzili | affare.tn |
|---|---|---|
| Titre | « A vendre appartement S+2 aux Jardins de Carthage » | identique |
| Prix | 695 000 DT | 695 000 DT |
| Surface | 198 m² | 198 m² |
| Chambres / SdB | 2 / 2 | 2 / 2 |
| Annonceur | même agence | même agence |

- Les identifiants diffèrent d'une plateforme à l'autre.
- La détection des doublons reposera donc sur des informations conservées dans le brut : prix, surface, chambres, localisation, titre et description normalisés, URL des images.

---

## 3. Données brutes recommandées (révisé)

### 3.1 Nature des valeurs et lieu de stockage

| Nature | Définition | Où elle est stockée | Exemples |
|---|---|---|---|
| **Observée** | affichée ou servie par le site, déclarée par l'annonceur | brut : `champs` | « 465 000 TND », `465000.0`, « 2ème », « S+2 en vente » |
| **Calculée par le site** | calculée par le site à partir d'autres valeurs | brut : `champs`, marquée `calculee_site` dans `variantes` | prix au m² (Menzili), mensualité de crédit (Tecnocasa), montant et pourcentage de baisse |
| **Interprétée** | obtenue par une règle de notre part | bloc `controles` (versionné, chaque décision justifiée par des indices), puis notebooks | statut vente / appartement / Grand Tunis, gouvernorat déduit, S+n lu dans le titre, indices d'unité du prix |
| **Calculée par nous** | dérivée par nous | notebooks seulement | prix au m² recalculé, âge, booléen « ascenseur » |

**Règles**
- Le brut ne contient que des valeurs **observées** ou **calculées par le site**, chacune avec sa provenance.
- Les interprétations sont isolées dans `controles` : on peut les relire, les contester et les recalculer sans recollecter.

### 3.2 Dépendances à la cible

| Valeur | Source et provenance | Nature | Dépendance au prix | EDA | Modélisation |
|---|---|---|---|---|---|
| prix demandé | toutes (concept `prix`) | observée | **c'est la cible** | oui | cible |
| prix au m² affiché | Menzili `carte.html:cellule[AU M²]`, `fiche.html:prix au m²` | calculée par le site | **directe** : = prix ÷ surface (vérifié 12/12) | oui (descriptif, cartes) | **interdit** |
| prix au m² recalculé | notebooks | calculée par nous | directe | oui | **interdit** |
| mensualité de crédit | Tecnocasa `fiche.vue:costs.mortgage_payment_value` | calculée par le site | **directe** (prix, durée, taux) | contrôle seulement | **interdit** |
| ancien prix | Tecnocasa `previous_price` | observée | **historique** : prix antérieur du même bien | oui (dynamique des prix) | **interdit** |
| montant de baisse | Mubawab `.priceDown>bdi` / `.downPrice>bdi`, Tecnocasa `discount` | calculée par le site | historique | oui | **interdit** |
| pourcentage / indicateur de baisse | Tecnocasa `discount_percentage`, `is_discounted` | calculée par le site | historique | oui | **interdit** |
| montants cités dans le titre ou la description | toutes | observée | **texte** : contient souvent le prix (« prix : 375 mdt ») | oui | si l'on tire des variables du texte, **masquer d'abord les montants** |

Ces dépendances sont portées par chaque enregistrement (`variantes.<concept>.dependance_cible`). Elles seront reportées dans le dictionnaire des données.

### 3.3 Prix : conserver tel que fourni, documenter l'unité

**Dans le brut**, on garde toutes les variantes : nombre JSON, texte affiché, devise affichée. Aucune multiplication par 1 000, aucune mise à `null`.

**Indices d'unité** relevés par `controles.prix` (aucune conversion) :

| Indice | Signification possible | Cas de l'échantillon |
|---|---|---|
| prix non numérique (« Prix à consulter », « Prix sur demande ») | non communiqué | 4 fiches Mubawab |
| valeur ≤ 10 | valeur factice | 0 fiche (fréquent sur les cartes Tayara : `0`) |
| valeur < 1 000 | milliers de dinars **ou** loyer | Tayara `185` (vente S+3 → 185 000 DT) ; `750` (location) |
| 1 000 ≤ valeur < 30 000 | ordre de grandeur d'un loyer | Tayara `1200`, affare.tn `7000` (locations) |
| texte en « mdt », « md », « mille » | le texte compte en milliers | Tayara « 270 MD », « 130 000 MD » (sic : mélange) |
| montant en DT cité ≠ prix | prix modifié, autre montant (avance, parking) ou erreur | Mubawab 415 000 vs « 407 000 TND » ; Tayara 195 000 vs « 167 000 DT » ; Tecnocasa « 25 000 DT » (montant annexe) |

La règle de conversion sera écrite et justifiée au nettoyage. Par exemple : multiplier par 1 000 seulement si la vente est confirmée, la valeur < 1 000 et le texte exprime des milliers.

### 3.4 Montant de baisse ≠ ancien prix

| Concept | Mubawab | Tecnocasa |
|---|---|---|
| `ancien_prix` | **non affiché** (prix + baisse serait un calcul, fait au nettoyage) | `previous_price` « 410 000 DT » (observé) |
| `montant_baisse` | « Baisse du prix **30 000** TND » (`.priceDown>bdi` sur la carte, `.downPrice>bdi` sur la fiche) | `discount` « 10 000 DT », **parfois négatif** (« -15 000 DT » : le prix a augmenté) |
| `pourcentage_baisse` | — | `discount_percentage` « 3% » (« % » seul quand il n'y en a pas) |

La révision 1 rangeait « Baisse du prix 30 000 TND » sous « ancien prix ». C'était faux : 30 000 est le montant de la baisse, pas l'ancien prix.

### 3.5 Âge et état : informations distinctes

| Concept | Mubawab | Tecnocasa | Valeurs observées |
|---|---|---|---|
| `annee_construction` | — | `dates.build_year` (= `features.build_year` = data « Année de construction ») | 1999, 2014, 2026 |
| `tranche_age` | « Années » | — | Moins d'un an ; 1-5 ans ; 10-20 ans |
| `etat_bien` | « Etat » (sans accent) | — | Jamais habité / rénové ; Bon état / habitable ; À rénover |
| `etat_chantier` | « État » (avec accent) ; carte, icône `icon-crane` | — | En cours de construction ; Finalisé |
| `livraison` | « Livraison: » ; carte, icône `icon-hand-key` | — | décembre 2028 ; juin 2027 |
| `standing` | « Standing » | `features.category` (= data « Catégorie ») | Haut standing ; Moyen standing ; **Ancien** |

- « Ancien » est rangé par Tecnocasa dans la catégorie de standing. On le garde tel quel, sans en déduire un âge à la collecte.
- « Neuf » est une **interprétation**, à construire au nettoyage à partir de l'année, de la livraison, de l'état du chantier et du lien `/fr/pa/`. La révision 1 l'avait placé à tort dans les correspondances (« `build_year` ≥ année de collecte »).

### 3.6 Périmètre : règle pour les duplex et les cas voisins

**P1 — Inclus.** Appartements de S+0 (studio) à S+n, **y compris duplex, triplex et penthouses**, vendus comme logement dans un immeuble ou une résidence. Conditions : catégorie « appartement » du site, et aucun mot désignant un autre type de bien dans le titre. Ces biens sont **marqués** (`controles.appartement.sous_type_texte`) pour une analyse de sensibilité (modèle avec / sans).

*Justification*
- Les cinq sites les rangent dans « appartements ».
- Ils relèvent du même marché (résidences, promoteurs) ; la surface et les pièces captent déjà leur taille.
- Les exclure retirerait surtout des biens haut de gamme et tronquerait la distribution de la cible.
- Le marquage permet d'en mesurer l'effet pendant l'EDA.

**P2 — Cas limites, renvoyés à vérification** (hors du jeu principal par défaut, décision du groupe au nettoyage) :
- étage ou rez-de-chaussée de villa ;
- titre contradictoire (« villa duplex », « appartement dans une maison »).

**P3 — Exclus** : villa, maison, immeuble ou complexe entier, terrain, lotissement, bureau, local, dépôt, fonds de commerce. Projets `/fr/p/` de Mubawab : à vérifier.

*Dans l'échantillon* : 3 duplex (Mubawab 8308360 et 8461232, affare.tn 265852, ce dernier en location), 1 étage de villa (affare.tn 268942), 1 villa (Menzili), 1 complexe résidentiel (Mubawab 7974145).

### 3.7 À conserver

| Information | Pertinence | Disponibilité | Qualité | Conservation |
|---|---|---|---|---|
| Identifiant, URL, découverte (page, position, zone, date) | traçabilité, doublons | 100 % | sûre | enveloppe `collecte` |
| **Prix** (cible) | cible | 75–100 % | pièges ×1000, 0, « sur demande » | toutes les variantes + indices d'unité (§3.3) |
| Ancien prix, montant et pourcentage de baisse | EDA, contrôle de la cible ; **interdits comme prédicteurs** | Mubawab ~5 %, Tecnocasa ~40 % | valeurs négatives, aberrations | concepts séparés (§3.4) |
| Prix au m², mensualité affichés | EDA, contrôle ; **interdits comme prédicteurs** | Menzili, Tecnocasa | calculés par le site | conservés, marqués (§3.2) |
| Titre, description | S+n, surface, étage, équipements, neuf… | 100 % | bruit ; téléphones masqués | texte brut ; description JSON prioritaire (sauts de ligne conservés) |
| Surface | très forte | 85–100 % | habitable / totale ambigu | variantes |
| S+n, chambres, pièces, SdB | forte | variable | incohérences (§2.2) | chacun séparément ; incohérences signalées dans `controles.coherence` |
| Localisation (tous niveaux) | très forte | 100 % | erreurs, niveaux confondus, homonymes | libellés d'origine ; gouvernorat de référence et conflits dans `controles.grand_tunis` |
| GPS + précision | forte | Mubawab, Tecnocasa, Menzili | approximatif selon la source | lat, lon, `map.exact` |
| Transaction, type, catégorie | filtrage | 100 % (sauf carte Tayara) | erreurs | valeurs d'origine + critères de la recherche |
| Étage, état du bien, état du chantier, année, tranche d'âge, livraison, standing, type de sol, orientation | moyenne à forte | Mubawab, Tecnocasa | formats variés | concepts séparés (§3.5) |
| Équipements, ascenseur, parking, meublé, disponibilité | moyenne | variable | présence seulement sauf affare.tn | listes et valeurs d'origine |
| Dates de publication / modification | contrôle temporel | 4 sources sur 5 | sens différent | avec libellé d'origine |
| Type d'annonceur, mise en avant | moyenne / faible | Tayara, affare.tn, Mubawab, Tecnocasa | bonne | indicateur seulement, jamais de nom |
| URL des images | doublons entre plateformes | 100 % (Tecnocasa : carte seulement) | — | liste d'URL |

### 3.8 À ne pas conserver

| Information | Raison |
|---|---|
| Téléphones, noms, e-mails, avatars, IP, `user_id`, informations de boutique ou d'agence | données personnelles, sans utilité pour le modèle (supprimées par T6, masquées dans les textes par T5) |
| Adresse postale précise (Tecnocasa `address`, data « Adresse ») | trop précise ; quartier et GPS suffisent |
| Champs techniques (`meiliSynced`, `producttype`, `network`, `tecnovalore`, `ad_type`…) | aucune information sur le bien |
| `active` des cartes affare.tn | non fiable (toujours `false` sur la carte) |

Ce qui n'est **pas** exclu, mais n'est rattaché à aucun concept (identifiants internes, `services.rooms` non traduits, `publish_map`…) reste dans `champs`. La liste figure dans le rapport de vérification.

**Valeurs manquantes.**
- Une information non mentionnée est **absente** de `champs`, jamais remplacée par `false` ou `0`.
- Les équipements sont des listes de présence : seul affare.tn fournit un « non » explicite.

### 3.9 Transformations faites pendant l'extraction

| Code | Transformation | Original préservé ? |
|---|---|---|
| T1 | Décodage UTF-8 de la réponse | — (technique) |
| T2 | Analyse HTML ; entités (`&quot;`, `&amp;`) décodées | — (technique) |
| T3 | Décodage JSON (JSON-LD, `__NEXT_DATA__`, attribut `:estate`) ; nombres et chaînes gardent leur type JSON | oui, valeur JSON telle quelle |
| T4 | Espaces normalisés (suite d'espaces → une espace, extrémités supprimées) pour les **textes lus dans le HTML** | non pour l'HTML (mise en page sans valeur) ; les chaînes JSON, dont les descriptions, gardent leurs sauts de ligne |
| T5 | Masquage des téléphones et e-mails (`<TEL>`, `<EMAIL>`) dans les **champs de texte libre** (dont le slogan affare) et dans le **texte des URL** (slug ; l'identifiant n'est jamais masqué) | **non, irréversible** (protection des données). Un montant suivi d'une devise n'est pas masqué. Les identifiants sont protégés par des bornes de mot : un défaut a été corrigé sur un identifiant Tayara. Révision du 17/12/2026 après la collecte complète : numéros au format `+216XXXXXXXX` collé, numéros dans les URL, 1 numéro saisi dans un champ structuré (masquage ponctuel) — exports corrigés par `collecte/masquage_correctif.py`, voir [05 §8](05_collecte.md) |
| T6 | Suppression des clés personnelles et de l'adresse précise | non, volontairement |
| — | Aplatissement des JSON en chemins (`offers.itemOffered.floorSize.value`) ; listes d'objets utiles converties en `libellé[...]` (Tayara `adParams`, affare.tn `params`, Menzili `additionalProperty`, Tecnocasa `data` et `services`) | oui (chemin et libellé d'origine dans la clé) |

**Non fait à l'extraction** : conversion d'unité, conversion texte → nombre stockée, déduction métier.

La conversion texte → nombre utilisée pour **comparer** des variantes est calculée à la volée et n'est jamais stockée.

---

## 4. Schéma de collecte et correspondances

Le schéma d'export (enregistrement v0.2), les règles de contrôle et leur vérification sont décrits dans [03_schema_collecte.md](03_schema_collecte.md). La table des concepts, avec les provenances principales et secondaires par source, se trouve dans `immo/variantes.py`. En voici la synthèse (emplacement principal en premier) :

| Concept | Mubawab | Tayara | Tecnocasa | Menzili | affare.tn |
|---|---|---|---|---|---|
| `prix` (cible) | JSON-LD `offers.price` ; `h3.orangeTit>bdi` ; `.priceTag` | `adDetails.price` ; carte `price` | `numeric_price` ; `price` ; `costs.price` ; data « Prix de bien » | JSON-LD `offers.price` ; « Prix de vente » ; carte « PRIX DE VENTE » | `annonce.prix` (fiche, carte) |
| `devise` | `priceCurrency` ; `.priceCurrency` | — | — (« DT » dans le texte du prix) | `priceCurrency` | — |
| `ancien_prix` | — | — | `previous_price` | — | — |
| `montant_baisse` | `.downPrice>bdi` ; carte `.priceDown>bdi` | — | `discount` | — | — |
| `pourcentage_baisse` | — | — | `discount_percentage` | — | — |
| `prix_m2_site` ⚠ cible | — | — | — | « prix au m² » ; carte « AU M² » | — |
| `mensualite_credit_site` ⚠ cible | — | — | `costs.mortgage_payment_value` | — | — |
| `titre` / `description` | JSON-LD `name` / `description` | `title` / `description` | `title` / `description` | JSON-LD `name` / `description` | `titre` / `description` |
| `transaction` | JSON-LD `businessFunction` + recherche | `adParams[Type de transaction]` | `contract.title` | « Transaction » | `categorie.nom` |
| `type_bien` | « Type de bien » ; lien `a`/`pa`/`p` | `subCategoryId` | `type.title` | « Type de bien » | `categorie.nom` |
| `s_plus_n_champ` | — (titre) | — (titre) | data « Sous-type » | carte « PIÈCES » | — (titre) |
| `surface` | `floorSize.value` | `adParams[Superficie]` | `numeric_surface` | additionalProperty « Surface » | `params[superficie]` |
| `pieces` | `numberOfRooms` | — | data « Pièces » | — | — |
| `chambres` | `numberOfBedrooms` | `adParams[Chambres]` | — | additionalProperty « Chambres » | `params[chambre]` |
| `salles_de_bain` | `numberOfBathroomsTotal` | `adParams[Salles de bains]` | — | additionalProperty « Salles de bain » | `params[salles_de_bains]` |
| `gouvernorat` | — (déduit dans `controles`) | `location.governorate` | — (déduit) | additionalProperty « Gouvernorat » | `region.ville.nom` |
| `region_site` | — | — | `province.title` (« Grand Tunis ») | — | — |
| `delegation_ou_ville` | `addressLocality` | `location.delegation` | `city.title` | « Délégation » | `region.nom` |
| `quartier` | `containedInPlace.name` | — | `district.title` | « Quartier » ; additionalProperty « Ville » | `params[adresse]` |
| `latitude` / `longitude` / `gps_exact` | `@lat` / `@lon` | — | `latitude` / `longitude` / `media.map.exact` | `lat` / `lng` (approximatif) | — |
| `etage` | « Étage du bien » | — | `features.floor` ; data « étage » | — | — |
| `etat_bien` / `etat_chantier` | « Etat » / « État » | — | — | — | — |
| `annee_construction` / `tranche_age` / `livraison` | — / « Années » / « Livraison: » | — | `dates.build_year` / — / — | — | — |
| `standing` | « Standing » | — | `features.category` | — | — |
| `equipements` | `.adFeatures>.adFeature` ; carte `.adFeature` | — | `services.group[nome-macro]` | « Équipements » | — |
| `ascenseur` / `parking` / `meuble` | (dans équipements) | — | `features.elevator` / services / — | (équipements) / « Meublé » | `params[ascenseur]` / `params[parking]` / `params[meublee]` |
| `date_publication` / `date_modification` | `datePosted` / `dateModified` | `publishedOn` | `last_published_at` | — | `createdAt` |
| `annonceur_pro` | `seller.@type` | `adUserData.isShop` | (toujours agence) | — | `boutique(présence)` |

---

## Annexe — Reproduire l'inventaire

Voir [exploration/README.md](../exploration/README.md) : installation, commandes, paramètres du tirage, résultats de référence, observations confirmées et hypothèses.
