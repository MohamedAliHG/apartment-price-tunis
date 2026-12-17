# Étape 1 — Sources de données et variables disponibles

Projet : prédiction des prix de vente d'appartements dans le Grand Tunis (Tunis, Ariana, Ben Arous, Manouba).
Observations faites le **17/12/2026** par requêtes HTTP simples (sans navigateur ni JavaScript) sur les pages listées en annexe.
Convention utilisée dans ce document :

- ✅ **observé** : vérifié sur au moins une page réelle à cette date ;
- ⚠️ **à vérifier** : déduit, partiel ou non testé ;
- ❌ **absent** : recherché sans être trouvé.

---

## 1. Analyse des deux projets de référence

### 1.1 amalsboui/House-Price-Prediction

| Aspect | Constat |
|---|---|
| Outil | Scrapy, 3 spiders : Mubawab (version anglaise, toute la Tunisie), Tayara (toute la catégorie immobilier), immobilier.com.tn |
| Variables | `titre, prix, surface, chambres, ville, type_bien, type_transaction, source` (8 champs) |
| Nettoyage | Fait **dans le pipeline Scrapy** : conversion des types, puis suppression (`DropItem`) de toute annonce à laquelle il manque un champ |
| Périmètre | Toute la Tunisie : Hammamet, Sousse, Nabeul, Monastir… figurent dans les données brutes |

**Limites constatées dans le code et dans les CSV du dépôt :**

1. Pour immobilier.com.tn, `type_transaction = "À Vendre"` est **écrit en dur**. Résultat : **443 annonces sur 726 ont un prix inférieur à 20 000 DT**, ce sont des locations (ex. « Au cœur de la Marsa », 1 600 DT).
2. Aucune URL, aucun identifiant d'annonce, aucune date de collecte : on ne peut ni retracer une ligne ni dédoublonner.
3. Le nettoyage dans le scraper détruit l'information brute : un prix mal lu devient `None`, puis la ligne est supprimée sans trace.
4. Le nombre de pages est codé en dur (`<= 280`, `<= 317`).
5. `mubawab_type_map[raw_type]` provoque une `KeyError` sur tout type inconnu.
6. `ROBOTSTXT_OBEY = False`. Or la page `/resultat-recherche` d'immobilier.com.tn est interdite par son robots.txt.

### 1.2 Chebil-Ilef/Apartment-Price-Predictor

| Aspect | Constat |
|---|---|
| Outil | Scrapy et MongoDB. Spiders Mubawab et Tayara. **Le spider Menzili est absent du dépôt** : seul le CSV est fourni |
| Variables | `gouvernorat, delegation, prix, superficie, nb_pieces, chambres, salle_de_bains, etat, etage, standing, description` |
| Périmètre | Les 4 gouvernorats, via des URL de départ par région (bonne idée, réutilisable) |
| Déduplication | Hachage SHA-256 du contenu (gouvernorat + prix + surface + … + description) |

**Limites constatées :**

1. Les sélecteurs sont **positionnels** (`div:nth-of-type(2)` pour les pièces, `[1]`/`[2]` pour la localisation Tayara). Si une annonce n'a pas de surface, la valeur des pièces glisse dans la colonne surface.
2. Pour Tayara, l'URL `/k/vendre/` est une **recherche par mot-clé**, pas un filtre de transaction. Elle ne garantit pas la vente et rate les annonces dont le texte ne contient pas « vendre » (cf. §2.2).
3. **593 annonces Mubawab sur 2 637 sont sans prix** (« Prix à consulter »).
4. Ni URL, ni identifiant source, ni date. MongoDB alourdit l'installation pour un projet étudiant.
5. Également `ROBOTSTXT_OBEY = False`. La pagination Mubawab `:p:N` est interdite par le robots.txt (cf. §2.1).

### 1.3 Ce qu'on réutilise, ce qu'on adapte

| Réutilisable | À adapter | À éviter |
|---|---|---|
| Architecture Scrapy : un spider par source, `items.py`, `settings.py` avec délai | Toutes les URL de départ (Tayara et Menzili ont changé de structure) | Nettoyer et supprimer des lignes dans le scraper |
| URL de départ par gouvernorat (dépôt 2) | Extraction depuis les **données structurées** (JSON-LD, `__NEXT_DATA__`, attributs Vue) plutôt que des positions CSS | Sélecteurs positionnels, classes Tailwind |
| Sélecteurs Mubawab `.adDetailFeature`, `.adMainFeatureContentLabel/Value` (**toujours présents**, vérifiés) | Le filtrage vente/appartement/Grand Tunis devient un **marquage** (colonnes de contrôle) plutôt qu'une suppression | Transaction écrite en dur |
| Champs `etat`, `etage`, `standing`, `description` (dépôt 2) | Identifiant : `source + id_annonce` (stable) au lieu d'un hachage du contenu | `ROBOTSTXT_OBEY = False` |

---

## 2. Examen des sources (état au 17/12/2026)

### 2.1 Mubawab — mubawab.tn

| Critère | Observation |
|---|---|
| URL de recherche | ✅ `https://www.mubawab.tn/fr/sc/appartements-a-vendre` (4 898 résultats, toute la Tunisie) |
| Couverture | ✅ `/fr/scrp/tunis/tunis-et-banlieue-nord/…` 1 886 · `/fr/scrp/ariana/ariana/…` 1 082 · `/fr/scrp/ben-arous/ben-arous/…` 263 · `/fr/st/la-manouba/…` 62. ⚠️ Les régions Mubawab ne coïncident pas avec les gouvernorats et peuvent se chevaucher (`/fr/st/tunis` = ville de Tunis seule, 801) |
| Pagination | ✅ `…/appartements-a-vendre:p:N`, ~32 annonces par page ; la page 1 contient la liste de toutes les URL de pages (2 à 154 pour la Tunisie) dans un JSON. **Techniquement possible, vérifié** par une requête unique vers `/fr/st/tunis/appartements-a-vendre:p:2` : HTTP 200, sans redirection, 33 annonces, aucune en commun avec la page 1, ni captcha ni blocage. **❗ Mais interdite par le robots.txt** (`Disallow: /*:` pour `User-agent: *`), qui couvre toutes les pages au-delà de la première. ⚠️ Conditions générales d'utilisation de Mubawab non lues |
| Filtres | Type + transaction dans le chemin. ⚠️ Les filtres de prix/surface passent par des URL contenant `:` (également interdits) |
| Carte de résultat | ✅ prix (`bdi`) + devise `TND` ou « Prix à consulter », titre, « quartier, ville », surface, pièces, chambres, SdB, équipements, extrait de description, `adId` |
| Fiche détaillée | ✅ JSON-LD `RealEstateListing` : `price`, `priceCurrency`, **`datePosted`, `dateModified`**, `numberOfRooms`, `numberOfBedrooms`, `numberOfBathroomsTotal`, `floorSize`, `containedInPlace` (quartier), `addressLocality`, nom de l'agence. Bloc HTML `adMainFeature` : Type de bien, **Etat, Années, Étage du bien, Standing, Orientation, Type du sol, Livraison**. Équipements (`.adFeature`) : Ascenseur, Climatisation, Chauffage central, Cuisine équipée, Garage, Terrasse, Piscine, Concierge… **GPS** (`lat`/`lon`) |
| Formats | Prix `465 000 TND` (espace des milliers) ; JSON-LD `465000.0`. Surface `111m²`. Localisation « El Aouina, Tunis » (quartier, ville) ; fiche : « El Aouina à Tunis » |
| JavaScript | ✅ **Non nécessaire** : HTML statique (JSF / PrimeFaces) |
| Difficultés | robots.txt (pagination). Catégorie polluée : sur la page 1 de Tunis on trouve un **lotissement** (`/fr/p/4771`), une **villa « À louer »**, des **projets neufs** (`/fr/pa/…`, livraison 2027). Environ 40 % de « Prix à consulter » sur la page 1 de Tunis (14/32). **Incohérences pièces/chambres** : « S+2 · 1 Pièce · 2 Chambres » (id 8472072), « S3 · 3 Pièces · 4 Chambres », « S+1 · 2 Chambres ». **Localisation incohérente** : annonce « Nouvelle Soukra » (Ariana) classée « El Aouina, Tunis » ; « Cité el Ghazela, Raoued » listée dans la région Ben Arous. « Baisse du prix 30 000 TND » affiché à côté du prix |

### 2.2 Tayara — tayara.tn

| Critère | Observation |
|---|---|
| URL de recherche | ✅ `https://www.tayara.tn/listing/c/immobilier/appartements/l/<gouvernorat>/` (les anciennes URL `/ads/c/…` redirigent ici) |
| Couverture | ✅ slugs `tunis` 1 638 · `ariana` 826 · `ben-arous` 395 · `la-manouba` 60 → **2 919 appartements, vente ET location mélangées**. ❗ Un slug inconnu (`manouba`) renvoie **sans erreur toute la Tunisie** (4 734) : il faut contrôler le gouvernorat de chaque annonce |
| Pagination | ✅ `?page=N`, 30 annonces par page, `totalHitsCount` fourni ; une page vide marque la fin (page 60 de Tunis : 0). robots.txt : `Allow: /` |
| Filtres | Gouvernorat dans le chemin. **❌ Pas de filtre de transaction dans l'URL** ; `/k/vendre/` = recherche plein texte (425 résultats sur 1 638 pour Tunis) |
| Carte de résultat | ✅ JSON `__NEXT_DATA__` : `id`, `title`, `description` (tronquée), `price` (entier), `location.governorate`, `location.delegation`, **`metadata.publishedOn`** (ISO 8601), type d'annonceur (`isShop`) |
| Fiche détaillée | ✅ `__NEXT_DATA__ → adDetails` : description complète, `price`, `publishedOn`, `location`, **`adParams`** = « Type de transaction » (« À Vendre »), Superficie, Chambres, Salles de bains. `sold`, `deleted`. ❌ Ni étage, ni état, ni équipements structurés (uniquement dans la description) |
| Formats | `price` entier en TND, **parfois en milliers** (« À VENDRE S+2… » à 288, soit 288 000 DT) ou factice (0, 1, 2, 100). Dans la description : « prix : 375 mdt ». Superficie en chaîne (`"92"`) |
| JavaScript | ✅ **Non nécessaire** : Next.js rendu côté serveur, JSON dans la page |
| Difficultés | Mélange vente/location : sur un échantillon de 150 annonces, ~51 % ont un prix entre 11 et 10 000 (location), ~37 % un prix > 40 000 (vente), 12 % ≤ 10. Estimation **≈ 1 100 ventes** sur les 4 gouvernorats (⚠️ à confirmer par la collecte). Il faut ouvrir la fiche pour lire la transaction. **Localisation déclarée incohérente** : « Ain Zaghouen, Tunis » pour une annonce « nouvelle Soukra » ; annonce « Chatt Mariem, Sousse » apparue dans une liste Grand Tunis. **Données personnelles** (téléphone, nom) présentes dans le JSON → ne pas les collecter |

### 2.3 Tecnocasa Tunisie — tecnocasa.tn

| Critère | Observation |
|---|---|
| URL de recherche | ✅ `https://www.tecnocasa.tn/vendre/appartement/nord-est-ne/grand-tunis.html` |
| Couverture | ✅ Région « Grand Tunis » ; le sitemap `sitemap/residentiel.xml.gz` liste **418 fiches `vendre/appartement/grand-tunis/<commune>/<id>.html`** (Ariana 47, Aouina 47, La Soukra 44, Ennasr 30, Jardins de Carthage 27, El Mourouj 24, La Manouba 20…). ⚠️ « Grand Tunis » ne précise pas le gouvernorat : une table commune → gouvernorat est nécessaire |
| Pagination | ✅ `…/grand-tunis.html/pag-N`, 15 annonces par page, 27 pages. robots.txt permissif |
| Filtres | Transaction, type et région **dans le chemin** (fiables) |
| Carte / fiche | ✅ JSON complet dans l'attribut Vue `:estate` (`<estate-card>`, `<estate-show-v2>`) : `id`, `contract` (Vente), `type` (Appartement), **`numeric_price`**, `price`, `previous_price`, **`numeric_surface`**, `rooms`, `data[]` (Région, Municipalité, Code postal, **Sous-type S+n**, Pièces, Catégorie/standing, Année de construction, Étage), `features` (étage, **ascenseur**, libre, standing), `services` (Balcon, Ascenseur…), `city`, `district`, **`latitude/longitude`**, **`last_published_at`**, description HTML |
| Formats | `535 000 DT` et `numeric_price: 535000` ; surface `"133.00"` ; étage « 2 (étage moyen) » |
| JavaScript | ✅ **Non nécessaire** : le JSON est déjà dans le HTML (Vue s'hydrate ensuite) |
| Difficultés | Une seule agence (réseau Tecnocasa) : **biais d'échantillonnage**, faible volume (~400). « Pièces » incohérent : S+2 → `2 pièces` (id 63507) **et** `3 pièces` (id 67186). `previous_price` aberrant : « 1 850 000 DT » pour un prix de 185 000 DT (id 74241). Le sitemap contient des annonces expirées (id 52907 → 404). `bedrooms` et `bathrooms` souvent `null` |

### 2.4 Menzili — menzili.tn

| Critère | Observation |
|---|---|
| URL de recherche | ✅ `https://www.menzili.tn/vente/appartement/<gouvernorat>` (site **entièrement refondu** depuis le dépôt 2 : anciennes URL et sélecteurs obsolètes) |
| Couverture | ✅ `tunis` 83 · `ariana` 49 · `ben-arous` 28 · `manouba` 8 → **168 annonces** seulement (le dépôt 2 en avait ~1 950) |
| Pagination | ✅ `?page=N`, 20 par page. robots.txt : interdit seulement les paramètres `?transaction=`, `?typeBien=`, `?prixMin=`… (non utilisés ici) |
| Carte de résultat | ✅ Prix (« 700 000 DT »), **prix au m² calculé par le site**, type et S+n (« Appartement S+2 »), titre, « quartier, ville », surface |
| Fiche détaillée | ✅ JSON-LD `Product` : `sku` (id), `offers.price`, `priceCurrency`, `businessFunction` (vente), Surface, Chambres, Salles de bain, Meublé, Ville, Gouvernorat. Fil d'Ariane : **Gouvernorat > Délégation**. Bloc « Caractéristiques » : Type de bien, **Transaction**, Délégation, **Quartier**, **Équipements** (Climatisation, Chauffage, Terrasse, Balcon, Parking, Concierge, Sécurité…). GPS approximatif (`lat 36.8 / lng 10.18`). ❌ Étage, date de publication non trouvés (le sitemap donne `lastmod`, qui est une date de modification) |
| JavaScript | ✅ **Non nécessaire** : Next.js rendu côté serveur |
| Difficultés | Faible volume. **Description et champ structuré divergent** : « superficie de 177 m² » dans le texte, 117 m² dans le champ (même annonce). Nom de l'annonceur visible → à ne pas collecter |

### 2.5 Sources complémentaires examinées

| Source | Observation | Verdict |
|---|---|---|
| **affare.tn** | ✅ `/petites-annonces/<gouvernorat>/vente-appartement` : Tunis 124 · Ariana 195 · Ben Arous 80 · Manouba 20 (**419**). JSON `__NEXT_DATA__` propre : `prix`, **`createdAt`**, chambres, SdB, superficie, `region` (quartier) + `ville` (gouvernorat), catégorie « Appartements à vendre ». Pagination ✅ **`?o=N`** (numéro de page, 30 annonces par page), vérifiée sur Tunis : `o=2` et `o=3` donnent chacune 30 nouvelles annonces, `o=5` les 4 dernières (124 au total) ; au-delà (`o=30`), la clé `listeAnnonces` disparaît du JSON, ce qui marque la fin. `?page=N` est ignoré (renvoie la page 1). robots.txt : `/petites-annonces` autorisé → **les 419 annonces sont accessibles** | Option utile (≈15 pages) |
| **immobilier.com.tn** | ✅ La page `/annonces/particulier/vente/1/appartement/3/tunis` ne renvoie que 4 cartes, dont Béja et Sfax (filtre inefficace). La page utilisée par le dépôt 1 (`/resultat-recherche`) est **interdite** par robots.txt | Écartée |
| tunisie-annonce.com | ❌ Pas de réponse (connexion échouée) | Non évaluée |

---

## 3. Tableau comparatif synthétique

| | **Tayara** | **Tecnocasa** | **Mubawab** | **Menzili** | affare.tn |
|---|---|---|---|---|---|
| Annonces appartements Grand Tunis | 2 919 (vente+loc.), ≈1 100 ventes ⚠️ | ~418 ventes | ~3 300 ventes ⚠️ (chevauchements) | 168 ventes | 419 ventes |
| Filtre vente fiable | ❌ (fiche obligatoire) | ✅ URL | ⚠️ catégorie polluée | ✅ | ✅ |
| Gouvernorat structuré | ✅ | ❌ (région + commune) | ⚠️ ville/région | ✅ | ✅ |
| Délégation / quartier | ✅ délégation | ✅ commune + quartier | ✅ quartier + ville | ✅ délégation + quartier | ✅ quartier |
| Prix numérique | ✅ (pièges ×1000, 0) | ✅ | ✅ JSON-LD (≈40 % absents) | ✅ | ✅ |
| Surface | ✅ | ✅ | ✅ | ✅ | ✅ |
| Pièces / S+n | titre seulement | ✅ Sous-type S+n | pièces (incohérent) + titre | S+n sur la carte | titre |
| Chambres / SdB | ✅ / ✅ | ⚠️ souvent null | ✅ / ✅ | ✅ / ✅ | ✅ / ✅ |
| Étage | ❌ (texte) | ✅ | ✅ | ❌ | ❌ |
| État / standing / année | ❌ | ✅ standing, année | ✅ état, années, standing | ❌ (meublé) | ❌ |
| Équipements | ❌ (texte) | ✅ partiel | ✅ liste | ✅ liste | ❌ |
| Date de publication | ✅ `publishedOn` | ✅ `last_published_at` | ✅ `datePosted` | ❌ | ✅ `createdAt` |
| GPS | ❌ (vide) | ✅ exact | ✅ | approximatif | ❌ |
| JavaScript requis | Non | Non | Non | Non | Non |
| robots.txt | ✅ autorisé | ✅ autorisé | ❗ pagination interdite (autorisation obtenue) | ✅ autorisé | ✅ autorisé (`?o=N`) |
| Difficulté | Moyenne (2 niveaux, tri vente) | Faible | Faible (pagination sur autorisation) | Faible | Faible |

## 4. Ambiguïtés à documenter pour le nettoyage

**Prix et devise**
- Absent : « Prix à consulter » (Mubawab), 0/1/2 (Tayara).
- Exprimé en milliers : 288 pour 288 000 DT (Tayara), « 375 mdt » ou « 340md » dans les descriptions.
- Prix réduit : « Baisse du prix 30 000 TND » (Mubawab), `previous_price` (Tecnocasa, parfois aberrant).
- Programme neuf : prix « à partir de », livraison future (Mubawab `/fr/pa/`, « Livraison : juin 2027 »).
- Devise : uniquement TND/DT observé. ⚠️ La version anglaise de Mubawab et les annonces en euros restent à vérifier.

**Pièces, chambres et S+n**
- Convention tunisienne : **S+n = n chambres + un salon** (« S » pour salon). Le nombre de pièces principales est donc en principe n+1 ; S+0 désigne un studio.
- Les sites n'appliquent pas cette convention de façon cohérente. On conserve donc **séparément** : le S+n extrait du titre ou du champ sous-type, les chambres déclarées et les pièces déclarées. Les écarts seront tranchés au nettoyage.

**Localisation**
- Formats hétérogènes : « quartier, ville » (Mubawab), gouvernorat + délégation (Tayara), région « Grand Tunis » + commune (Tecnocasa).
- La localisation déclarée contredit parfois le titre ou la description (exemples en §2.1 et §2.2).
- On conserve le texte original, et une **table de correspondance localité → délégation → gouvernorat** est nécessaire.

**Surface**
- Champ et description peuvent diverger (117 vs 177 m² sur Menzili). Il faut aussi distinguer surface habitable et totale (terrasse incluse).

**Type de bien et transaction**
- Locations, villas, lotissements et bureaux apparaissent dans des catégories « appartements à vendre ».
- Duplex, triplex et penthouses sont des appartements : il faut décider de leur traitement.

---

## 5. Recommandation

Toutes les sources retenues fournissent leurs données **dans le HTML initial** (JSON-LD, `__NEXT_DATA__` ou attribut Vue) : **aucun rendu JavaScript n'est nécessaire**. Scrapy seul suffit, sans Playwright ni Selenium.

| Priorité | Source | Raison |
|---|---|---|
| 1 | **Mubawab** | Variables les plus riches et gros volume. La pagination est **techniquement possible** (HTML statique, pas de blocage) mais exclue par le robots.txt pour les robots génériques. **Décision du 17/12/2026 : pagination activée, sur autorisation obtenue par le groupe** (voir encadré ci-dessous) |
| 2 | **Tayara** | Deuxième volume (≈1 100 ventes), JSON structuré, gouvernorat et délégation, date de publication. Demande deux niveaux de requêtes et un tri vente/location, mais le JSON rend ce tri fiable (`adParams`) |
| 3 | **Tecnocasa** | Meilleure qualité de données (S+n, étage, standing, année, GPS, date) et collecte la plus simple. Volume modeste et biais « une seule agence » |
| 4 | **Menzili** | Données propres et faciles, mais seulement 168 annonces |
| 5 | affare.tn (option) | 419 annonces, catégorie vente-appartement fiable, JSON propre avec date ; pagination `?o=N` autorisée. Pas d'étage ni d'équipements |
| — | immobilier.com.tn | Écartée (volume, filtre inefficace, page de recherche interdite) |

**Volume attendu : ≈ 1 700 à 1 800 ventes sans Mubawab, ≈ 5 000 avec Mubawab paginé**, avant nettoyage et dédoublonnage (⚠️ estimations ; les régions Mubawab se recoupent).

> **Décision Mubawab (17/12/2026).** Le groupe a obtenu une autorisation pour paginer Mubawab.
> - Ajouter au rapport la référence de cette autorisation (qui l'a donnée, quand, sous quelle forme).
> - L'exception est **limitée aux URL de pagination `:p:N` de Mubawab**. Le robots.txt reste respecté partout ailleurs, y compris sur les autres pages de Mubawab.
> - Dans Scrapy : `ROBOTSTXT_OBEY = True` reste le réglage global. Seules les requêtes de pagination Mubawab portent `meta={"dont_obey_robotstxt": True}`, et seulement si l'option `MUBAWAB_PAGINATION` est activée.
> - Le délai entre requêtes et l'unique requête simultanée par domaine s'appliquent aussi à Mubawab.
>
> **Mise à jour (17/12/2026, préparation de la collecte).** La pagination est commandée par le seul réglage `pagination_autorisee` de `config/collecte.toml`, **activé** dans la configuration livrée (option `MUBAWAB_PAGINATION` remplacée). Voir [05_collecte.md](05_collecte.md).

**Règles de collecte retenues**
- Respect du robots.txt.
- Délai d'au moins 2 s entre deux requêtes et une seule requête simultanée par domaine.
- Aucune donnée personnelle collectée (téléphones, noms d'annonceurs, avatars).
- Seules les pages publiques sont consultées.

---

## 6. Taille estimée des données (17/12/2026)

⚠️ Estimations construites à partir des compteurs affichés par les sites et de petits échantillons ; la collecte réelle les remplacera.

### Nombre d'annonces

| Source | Brut collecté (vente, appartement, Grand Tunis) | Exploitable estimé (prix présent et plausible) | Hypothèses |
|---|---|---|---|
| Mubawab | 2 700 – 3 300 | 1 700 – 2 500 | 3 293 annonces sur 4 régions, chevauchement inconnu ; 22 % (dépôt 2) à 40 % (page 1 Tunis) de « Prix à consulter » |
| Tayara | ≈ 1 100 ventes + ~350 ambiguës (prix ≤ 10, vente ou location) | 850 – 1 100 | 37 % de ventes sur un échantillon de 150 (2 919 annonces) ; ~350 prix ≤ 10 gardés comme ambigus |
| Tecnocasa | ~400 | ~400 | 418 URL du sitemap, dont des expirées ; 27 pages × 15 |
| Menzili | 168 | ~160 | compteurs des 4 pages gouvernorat |
| affare.tn | 419 | ~400 | compteurs des 4 pages gouvernorat |
| **Total** | **≈ 4 800 – 5 700** (dont ~350 annonces Tayara ambiguës) | **≈ 3 000 – 4 200** après dédoublonnage | doublons entre plateformes inconnus (hypothèse 5 – 15 %) |

À titre de comparaison, le jeu final du dépôt 2 compte 6 001 lignes pour 6 071 lignes brutes. Il n'a presque rien supprimé alors que 593 prix Mubawab étaient vides, ce qui laisse penser à une imputation (⚠️ à vérifier).

### Requêtes et durée (1 requête à la fois par domaine, délai de 2 s, ~0,5 s de réponse)

| Source | Pages de liste | Fiches | Durée estimée |
|---|---|---|---|
| Mubawab | ~104 | ~3 300 | ~2 h 20 |
| Tayara | ~99 | ~1 450 (avec préfiltre sur le prix) | ~1 h 05 |
| Tecnocasa | 27 | ~410 | ~18 min |
| Menzili | ~11 | 168 | ~8 min |
| affare.tn | ~15 | 0 à 419 | 1 à 18 min |
| **Total** | **~255** | **~5 300 – 5 750** | **~2 h 30 en parallèle (une source par terminal), ~4 h à la suite** |

### Stockage

| Contenu | Taille estimée |
|---|---|
| Données extraites (CSV / JSONL, avec descriptions : 745 caractères en moyenne sur Mubawab, 237 sur Tayara) | **≈ 5 – 10 Mo** par collecte complète |
| Fragments JSON bruts par annonce (JSON-LD, `adDetails`, `:estate`) pour la traçabilité | ≈ 30 – 60 Mo |
| Pages HTML complètes (Mubawab ~345 Ko par fiche, autres ~100 Ko) | ≈ 1,3 Go non compressé, ≈ 220 Mo en gzip → **à ne pas conserver** (sauf pour un échantillon de débogage) |

---

## Annexe — URL examinées

- Mubawab : `/robots.txt`, `/fr/sc/appartements-a-vendre`, `/fr/st/{tunis,ariana,ben-arous,la-manouba,la-marsa,la-soukra,el-mourouj,le-bardo}/appartements-a-vendre`, `/fr/scrp/tunis/tunis-et-banlieue-nord/appartements-a-vendre`, `/fr/scrp/ariana/ariana/appartements-a-vendre`, `/fr/scrp/ben-arous/ben-arous/appartements-a-vendre`, `/fr/ct/tunis/immobilier-a-vendre`, fiches `/fr/a/8472072/…`, `/fr/pa/7924079/…`, `/fr/a/8446915/…`. `/fr/ct/<gouv>/appartements-a-vendre` → 404 ; `/sitemap.xml` → 404.
- Tayara : `/robots.txt`, `/listing/c/immobilier/appartements/`, `…/l/{tunis,ariana,ben-arous,la-manouba,manouba}/`, `…/l/tunis/?page=2`, `?page=60`, `…/l/tunis/k/vendre/`, fiche `/item/appartements/tunis/ain-zaghouen/…/6b228073d9a026896d946295/`.
- Tecnocasa : `/robots.txt`, `/`, `/sitemap/residentiel.xml.gz`, `/sitemap/types_ville.xml.gz`, `/vendre/appartement/nord-est-ne/grand-tunis.html`, fiches `63507`, `74241`, `67186`, `59753`, `52907` (404).
- Menzili : `/robots.txt`, `/`, `/sitemap.xml`, `/vente/appartement/{tunis,ariana,ben-arous,manouba,la-manouba}`, fiche `/annonces/a-vendre-appartement-s-2-au-jardin-de-carthage-cmwcf8uej006mgsq42qsld8yl`.
- affare.tn : `/robots.txt`, `/`, `/petites-annonces/tunisie/vente-appartement`, `/petites-annonces/{tunis,ariana,ben-arous,manouba}/vente-appartement`, `…/tunis/vente-appartement?page=2` (ignoré), `…?o={1,2,3,5,30}`.
- immobilier.com.tn : `/robots.txt`, `/`, `/sitemap.xml`, `/annonces/particulier/vente/1/appartement/3/tunis`.
