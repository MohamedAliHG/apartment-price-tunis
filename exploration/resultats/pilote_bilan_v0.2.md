# Collecte pilote — bilan mesuré (règles v0.2)

Généré par `exploration/pilote.py analyser`. Données brutes exportées :

- `data/raw/affare/affare_pilote_20261217-084043.jsonl`
- `data/raw/menzili/menzili_pilote_20261217-084043.jsonl`
- `data/raw/mubawab/mubawab_pilote_20261217-084043.jsonl`
- `data/raw/tayara/tayara_pilote_20261217-084043.jsonl`
- `data/raw/tecnocasa/tecnocasa_pilote_20261217-084043.jsonl`

## Strate « périmètre » (pages de recherche du périmètre, toutes les annonces de la page)

| Source | Collectées | Retenues | Exclues | À vérifier | Prix exploitable | Prix à vérifier | Prix absent | Utilisables pour le modèle |
|---|---|---|---|---|---|---|---|---|
| affare | 30 | 29 | 0 | 1 | 24 | 1 | 5 | 23 |
| menzili | 23 | 22 | 1 | 0 | 21 | 0 | 2 | 20 |
| mubawab | 33 | 31 | 0 | 2 | 26 | 0 | 7 | 26 |
| tayara | 59 | 21 | 32 | 6 | 23 | 28 | 8 | 20 |
| tecnocasa | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 15 |

**Comparaison avec l'étiquetage manuel**

| Source / critère | Correct | Renvoyé à vérifier | Erreur |
|---|---|---|---|
| affare/appartement | 29 | 1 | 0 |
| affare/decision | 29 | 1 | 0 |
| affare/grand_tunis | 30 | 0 | 0 |
| affare/vente | 30 | 0 | 0 |
| menzili/appartement | 23 | 0 | 0 |
| menzili/decision | 23 | 0 | 0 |
| menzili/grand_tunis | 23 | 0 | 0 |
| menzili/vente | 23 | 0 | 0 |
| mubawab/appartement | 33 | 0 | 0 |
| mubawab/decision | 32 | 1 | 0 |
| mubawab/grand_tunis | 32 | 1 | 0 |
| mubawab/vente | 33 | 0 | 0 |
| tayara/appartement | 59 | 0 | 0 |
| tayara/decision | 54 | 5 | 0 |
| tayara/grand_tunis | 59 | 0 | 0 |
| tayara/vente | 54 | 5 | 0 |
| tecnocasa/appartement | 15 | 0 | 0 |
| tecnocasa/decision | 15 | 0 | 0 |
| tecnocasa/grand_tunis | 15 | 0 | 0 |
| tecnocasa/vente | 15 | 0 | 0 |

| Source | Conflit de gouvernorat : VP / FP / FN / VN |
|---|---|
| affare | 2 / 3 / 0 / 25 |
| menzili | 0 / 0 / 0 / 23 |
| mubawab | 0 / 0 / 0 / 33 |
| tayara | 1 / 0 / 0 / 58 |
| tecnocasa | 1 / 0 / 0 / 14 |

## Strate « témoins » (pages choisies pour contenir des cas hors périmètre)

| Source | Collectées | Retenues | Exclues | À vérifier | Prix exploitable | Prix à vérifier | Prix absent | Utilisables pour le modèle |
|---|---|---|---|---|---|---|---|---|
| affare | 8 | 0 | 8 | 0 | 4 | 2 | 2 | 0 |
| menzili | 7 | 0 | 7 | 0 | 3 | 4 | 0 | 0 |
| mubawab | 6 | 0 | 6 | 0 | 3 | 3 | 0 | 0 |
| tayara | 6 | 0 | 6 | 0 | 2 | 3 | 1 | 0 |
| tecnocasa | 6 | 1 | 5 | 0 | 3 | 3 | 0 | 1 |

**Comparaison avec l'étiquetage manuel**

| Source / critère | Correct | Renvoyé à vérifier | Erreur |
|---|---|---|---|
| affare/appartement | 5 | 3 | 0 |
| affare/decision | 8 | 0 | 0 |
| affare/grand_tunis | 8 | 0 | 0 |
| affare/vente | 8 | 0 | 0 |
| menzili/appartement | 7 | 0 | 0 |
| menzili/decision | 7 | 0 | 0 |
| menzili/grand_tunis | 7 | 0 | 0 |
| menzili/vente | 7 | 0 | 0 |
| mubawab/appartement | 6 | 0 | 0 |
| mubawab/decision | 6 | 0 | 0 |
| mubawab/grand_tunis | 6 | 0 | 0 |
| mubawab/vente | 6 | 0 | 0 |
| tayara/appartement | 4 | 2 | 0 |
| tayara/decision | 6 | 0 | 0 |
| tayara/grand_tunis | 5 | 0 | 1 |
| tayara/vente | 5 | 0 | 1 |
| tecnocasa/appartement | 6 | 0 | 0 |
| tecnocasa/decision | 5 | 0 | 1 |
| tecnocasa/grand_tunis | 5 | 0 | 1 |
| tecnocasa/vente | 6 | 0 | 0 |

| Source | Conflit de gouvernorat : VP / FP / FN / VN |
|---|---|
| affare | 0 / 0 / 0 / 8 |
| menzili | 0 / 0 / 0 / 7 |
| mubawab | 0 / 0 / 0 / 6 |
| tayara | 0 / 0 / 1 / 5 |
| tecnocasa | 1 / 0 / 0 / 5 |

## Écarts avec l'étiquetage manuel

- [perimetre] **mubawab 8465438** « Vend appartement à Hammam Chatt. 1 Pièce. Meublé » — grand_tunis : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : grand_tunis=a_verifier (aucun indice exploitable). Note : « Hammam Chatt » = Hammam Chott (Ben Arous), orthographe absente du référentiel
- [perimetre] **tayara 6b040ccc93934e16d5b841d6** « s+1 jamais habité  » — vente : règle `a_verifier`, attendu `non` (renvoye_a_verifier). Motifs : vente=a_verifier (V3 mots de vente/location dans le titre ou l'accroche). Note : Champ « À Vendre » mais description « met à la location », prix 1 200 : location
- [perimetre] **tayara 6b225779d9a026896d9450d4** « A VENDRE – S+3 VIDE – 470 MDT  – SOUKRA – TEL <TEL> – T2.130 » — vente : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=a_verifier (V1 transaction structurée « À Louer »). Note : Titre « A VENDRE – S+3 – 470 MDT », prix 470 000, mais champ transaction « À Louer » : vente réelle, champ erroné
- [perimetre] **tayara 6b2249ebd9a026896d944c33** « ENNASR 2 | ÉLÉGANCE, CONFORT & ESPACE VERT – APPARTEMENT S+2 AVEC JARD » — vente : règle `a_verifier`, attendu `non` (renvoye_a_verifier). Motifs : vente=a_verifier (V3 mots de vente/location dans le titre ou l'accroche). Note : Champ « À Vendre » mais description « A LOUER », prix 1 650 : location
- [perimetre] **tayara 6afdaaeb28cf9f77de90df36** « affaire dinvestissment a ne pas raté  » — vente : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=a_verifier (aucun indice exploitable). Note : Titre sans transaction, description en arabe : appartement à Sprols Manouba « pour habiter ou investir » (vente) ; prix 135 = milliers
- [perimetre] **tayara 6aabbe6592f69e6be2455c71** « A vendre un appartement S+3 à manouba Cité Les Orangers » — vente : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=a_verifier (V1 transaction structurée « À Louer »). Note : Titre « A vendre », prix 260 000, mais champ transaction « À Louer » : vente réelle, champ erroné
- [perimetre] **affare 269874** « À Vendre Appartement S+4 RDC avec Terrasse El Menzah 9C » — conflit_gouvernorat : règle `True`, attendu `False` (erreur). Motifs : gouvernorat déclaré « Ariana » | localités citées : el menzah→Tunis, el menzah→Tunis. Note : Prix 0 (non communiqué)
- [perimetre] **affare 268938** « Bureau s2 à ariana » — appartement : règle `a_verifier`, attendu `non` (renvoye_a_verifier). Motifs : appartement=a_verifier (A2 mots contradictoires : « s2 » et « bureau »). Note : Titre « Bureau s2 », description « à vendre un bureau » : pas un appartement
- [perimetre] **affare 263115** « A Vendre Appartement S+2 à Jardin d el Menzah » — conflit_gouvernorat : règle `True`, attendu `False` (erreur). Motifs : gouvernorat déclaré « Ariana » | localités du référentiel : jardins d el menzah→Ariana, el menzah→Tunis | localités citées : el menzah→Tunis, el menzah→Tunis. Note : —
- [perimetre] **affare 257834** « A Vendre Appartement S+2 à Jardin d'el Menzah » — conflit_gouvernorat : règle `True`, attendu `False` (erreur). Motifs : gouvernorat déclaré « Ariana » | localités du référentiel : jardins d el menzah→Ariana, el menzah→Tunis | localités citées : el menzah→Tunis, el menzah→Tunis. Note : —
- [temoin] **tayara 6b229ded83ada23b4719a700** « A louer S+2  à Boumhal BEL AIR  » — appartement : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) | appartement=a_verifier (A1 type structuré « 60be84bd50ab95b45b08a09d »). Note : Catégorie maisons et villas ; « A louer S+2 », appartements ; Boumhal (Ben Arous) déclaré Tunis/Tunis
- [temoin] **tayara 6b229ded83ada23b4719a700** « A louer S+2  à Boumhal BEL AIR  » — conflit_gouvernorat : règle `False`, attendu `True` (erreur). Motifs : gouvernorat déclaré « Tunis » | localités du référentiel : tunis→Tunis. Note : Catégorie maisons et villas ; « A louer S+2 », appartements ; Boumhal (Ben Arous) déclaré Tunis/Tunis
- [temoin] **tayara 6b225d416e3f411b920fc9f5** « Duplex meublé S+2 avec jardin à louer à Gammarth MDL0764 » — appartement : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) | appartement=a_verifier (A1 type structuré « 60be84bd50ab95b45b08a09d »). Note : Catégorie maisons et villas ; duplex S+2 en résidence (appartement, P1) à louer
- [temoin] **tayara 6b228c6bd9a026896d9466a0** « وسيط عقاري » — vente : règle `oui`, attendu `a_verifier` (erreur). Motifs : appartement=non (A1 type structuré « 60be84bd50ab95b45b08a09d »). Note : Annonce d'un intermédiaire (« وسيط عقاري ») pour toute la Tunisie : aucun bien
- [temoin] **tayara 6b228c6bd9a026896d9466a0** « وسيط عقاري » — grand_tunis : règle `oui`, attendu `a_verifier` (erreur). Motifs : appartement=non (A1 type structuré « 60be84bd50ab95b45b08a09d »). Note : Annonce d'un intermédiaire (« وسيط عقاري ») pour toute la Tunisie : aucun bien
- [temoin] **tecnocasa 74256** « S+2 en vente » — grand_tunis : règle `oui`, attendu `non` (erreur). Motifs : . Note : Hergla (Sousse)
- [temoin] **affare 270974** « Centre urbain Nord à louer appt S2 » — appartement : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) | appartement=a_verifier (A1 type structuré « Appartements à louer »). Note : Location
- [temoin] **affare 261718** « Duplex S2 vue mer meublé au Golden Tulip » — appartement : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) | appartement=a_verifier (A1 type structuré « Appartements à louer »). Note : Location ; duplex
- [temoin] **affare 271183** « A louer studio indépendant à la Marsa » — appartement : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Motifs : vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) | appartement=a_verifier (A1 type structuré « Appartements à louer »). Note : Location

## Décisions annonce par annonce (motifs)

| Strate | Source | Id | Titre | Prix | Décision | Attendu | Qualité du prix | Motifs |
|---|---|---|---|---|---|---|---|---|
| perimetre | mubawab | 8111785 | Fabuleux appartement S2 à vendre à Bou Mhel | 335000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8361830 | Appartement à l'achat à El Mourouj 3.2 belles cham | Prix à consulter | retenir | retenir | absent | prix non numérique « Prix à consulter » |
| perimetre | mubawab | 8441292 | Opportunité d'un S1 à la Nouvelle Medina | 180000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8462708 | Nous vous proposons un bel appartement S+3 | 315000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8458687 | À vendre un bel appartement S+2 | 245000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8439917 | S+2 en vente | 239700.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8440184 | S+2 en vente | 320000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 4086 | Le projet immobilier Résidence Emna | Prix à consulter | a_verifier | a_verifier | absent | vente=a_verifier (aucun indice exploitable) ; appartement=a_verifier (A1 type structuré « p »; A1b lien Mubawab /fr/p/ (projet ou lotissement)) ; prix non numérique « Prix à consulter » |
| perimetre | mubawab | 8447848 | S+1 en vente | 243600.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8312660 | Vente d'un bel appartement à S2 de 104m² Ben Arous | Prix à consulter | retenir | retenir | absent | prix non numérique « Prix à consulter » |
| perimetre | mubawab | 7934677 | Appartement à l'achat à Bou Mhel | Prix à consulter | retenir | retenir | absent | prix non numérique « Prix à consulter » |
| perimetre | mubawab | 8445355 | Superbe appartement à vendre à Mornag. 3 belles ch | 288000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8053643 | Appartement en vente à Rades A 4 7 | Prix à consulter | retenir | retenir | absent | prix non numérique « Prix à consulter » |
| perimetre | mubawab | 8053648 | Superbe appartement à vendre à Rades A 3 11 | Prix à consulter | retenir | retenir | absent | prix non numérique « Prix à consulter » |
| perimetre | mubawab | 8465067 | S+2 en vente | 135000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8447843 | S+2 en vente | 120000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8447852 | S+2 en vente | 336000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8447855 | S+2 en vente | 341600.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8447859 | S+3 en vente | 350000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8440151 | S+2 en vente | 220000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8450353 | S+2 en vente | 140000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8386944 | S+3 en vente | 220000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8459195 | S+2 en vente | 170000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8450416 | S+3 en vente | 260000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8410115 | S+2 en vente | 250000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8467065 | A vendre un appartement s+1 à la Nouvelle Medina | 170000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8464462 | A Vendre un appartement S2 Rades Meliane | 160000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8377394 | A vendre Appartement S2 Medina Jadida | 250000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8465976 | Appartement à l'achat à El Mourouj 5.6 pièces | 185000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8317919 | Appartement S2 de 100m² à La Nouvelle Médina | 240000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8465552 | Appartement s+3 à Mégrine coteaux 120m² | 230000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8465540 | Duplex s+3 150m² à Mégrine Jawhra | 450000.0 | retenir | retenir | exploitable |  |
| perimetre | mubawab | 8465438 | Vend appartement à Hammam Chatt. 1 Pièce. Meublé | Prix à consulter | a_verifier | retenir | absent | grand_tunis=a_verifier (aucun indice exploitable) ; prix non numérique « Prix à consulter » |
| perimetre | tayara | 6b228d7dd9a026896d9466f9 | À VENDRE – APPARTEMENT S+4 TRANSFORME EN S+3 À EL  | 335000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b2288526e3f411b920fdc55 | A vendre un appartement s+2 bonne orientation chez | 375000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6b22870b6e3f411b920fdbcf | À LOUER BEL APPARTEMENT S+2 À ENNKHILET | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 677d70a6b7de28167ed0a01a | A vendre un appartement style duplex à Ennasr ❤️ | 600000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6b2282786e3f411b920fda4e | location appartement s1 haut standing à Ennaser  | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 6b22766a83ada23b4719989b | Ennasr 2 à Louer joli Appt S+1 | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 6af1b1cd28cf9f77de8b2583 | À VENDRE – Appartement S+1 à La Soukra | 220000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b226d486e3f411b920fd1aa | A louer bel appartement s+2 ariana ville  | 700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 700 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6b040ccc93934e16d5b841d6 | s+1 jamais habité  | 1200 | a_verifier | exclure | a_verifier | vente=a_verifier (V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1200 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b226beb6e3f411b920fd109 | S+1/2/3 luxueux meublés par nuitée  | 70 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer ») ; valeur 70 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6ab6e3d226fc672960dbcb15 | À vendre S3 à Riadh andalous  | 390000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b226767d9a026896d94579b | A louer bel appartement s0 meublé manzah8 climatis | 700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 700 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6b22656383ada23b47198ffe | A louer bel appartement s0 meublé manzah8 climatis | 700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 700 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6b22622b6e3f411b920fcbb2 | A louer s+2 ariana borj louzir rue Mostafa Mouhsen | 700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 700 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6b00001228cf9f77de91ea0d | location ain zaghouane s+3 haut standing | 1850 | exclure | exclure | a_verifier | vente=non (V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1850 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b2259966e3f411b920fc8a7 | location  ennasr2 s+1 haut standing  | 1000 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1000 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b2257fe83ada23b47198ab0 | À louer magnifique appartement S+1 HS à La Nouvell | 1 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1 ≤ 10 (factice probable) |
| perimetre | tayara | 6b225779d9a026896d9450d4 | A VENDRE – S+3 VIDE – 470 MDT  – SOUKRA – TEL <TEL | 470000 | a_verifier | retenir | exploitable | vente=a_verifier (V1 transaction structurée « À Louer ») ; le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6a646a837b31d9554f448ccb | a vendre S+3 a ennasr | 325000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6a646b6e4956ba003a479387 | a vendre S+3 a ennasr | 325000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b084e3028cf9f77de9555f8 | a louer s1 jamais habité a ennasr | 1250 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1250 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b016897856ce79226c12d6a | Riadh el Andalous à louer s+1 meublé | 1250 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1250 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b1f79cb6e3f411b920ef707 | Riadh el Andalous à louer s+1 | 800 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 800 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6aeeede193934e16d5aed512 | location  ennasr2 s+2 avec suite haut standing  | 1699 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1699 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6a608d8a7b31d9554f42b2e7 | À Vendre – Magnifique S+2 avec vue panoramique sur | 400000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6ad8d1dfedf59475163db6de | Appartement S+3 à vendre à La Soukra  | 380000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b224a06d9a026896d944c40 | 📍LA SOUKRA  : APPARTEMENT S+2 A VENDRE | 410000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6b2249ebd9a026896d944c33 | ENNASR 2 / ÉLÉGANCE, CONFORT & ESPACE VERT – APPAR | 1650 | a_verifier | exclure | a_verifier | vente=a_verifier (V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1650 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b2249d683ada23b471985ba | ENNASR 2 – APPARTEMENT S+2 DE HAUT STANDING À LOUE | 2000 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 2000 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b059e2a93934e16d5b90533 | A louer un appartement S+2 à manouba | 1300 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1300 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| perimetre | tayara | 6b015c1528cf9f77de925c4d | Bel Appt S+1 | 95000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6b00657828cf9f77de921713 | Appartement neuf à louer à Manouba 140m | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 6adf83fc93934e16d5a83324 | A louer appartement S+1 hst à denden | 750 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 750 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6afed3ba93934e16d5b64bc4 | S+1  pour activité  commerciale ou médicale | 700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 700 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6afdaaeb28cf9f77de90df36 | affaire dinvestissment a ne pas raté  | 135 | a_verifier | retenir | a_verifier | vente=a_verifier (aucun indice exploitable) ; valeur 135 < 1 000 : milliers de dinars ou loyer ; le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6aabbe6592f69e6be2455c71 | A vendre un appartement S+3 à manouba Cité Les Ora | 260000 | a_verifier | retenir | exploitable | vente=a_verifier (V1 transaction structurée « À Louer ») |
| perimetre | tayara | 6af4a4bc93934e16d5b18d50 | À louer  Superbe appartement S+3  | 900 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 900 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6af9f9d028cf9f77de8f3128 | Appartement s2  | 750 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 750 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6af1b58093934e16d5b00bf8 | a vendre grand S+1 ksar said | 55000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6af0a59828cf9f77de8ab6e2 | S+1 à vendre Mannouba neuf 270000 | 270000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6aeec84e28cf9f77de89e2ef | S+3 au RDC à la Manouba | 949 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 949 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6aeb24ad93934e16d5ad2573 | appartement a cite el mechtel | 0 | retenir | retenir | absent | valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 6ae98e7a28cf9f77de878e52 | S+2 Haut Standing, Manouba | 850 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 850 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6ae6e1aa93934e16d5ab5b11 | S+3 au RDC Manouba | 950 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 950 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6ae3335193934e16d5a9b9c9 | Etage de villa à vendre  | 245000 | a_verifier | a_verifier | exploitable | appartement=a_verifier (A2 étage de villa (cas limite, règle P2)) |
| perimetre | tayara | 6ae1080028cf9f77de83f512 | À LOUER : Bel appartement S+2 neuf à Jedaida – Man | 600 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 600 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 69e115518e208f398164e840 | À vendre des appartements direct promoteur manouba | 273000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6a367cec11fc36f5d733440d | A louer appartement S+1 meublé à manouba  | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tayara | 6adf149828cf9f77de830b39 | Bel Appartement  | 750 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 750 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6add12b928cf9f77de826b03 | a vendre S +3 résidence Aïcha Manoubia  | 265000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6ab64e2a92f69e6be24ad8bb | A vendre un appartement S+2 hst situé au Rdc à man | 344000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6a5fcf937b31d9554f426de7 | Appartement S+3 à Vendre | 234000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6ab7f91e26fc672960dc3f47 | Appartement tranquille, bien situé, propre. | 115000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | tayara | 6ab765eb92f69e6be24b5fc4 | Vente Appartement S+2 | 180000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6ab4c65426fc672960da9d04 | Étage de villa, S+2, Manouba  | 850 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A2 étage de villa (cas limite, règle P2)) ; valeur 850 < 1 000 : milliers de dinars ou lo |
| perimetre | tayara | 6ab46d6192f69e6be24a00bc | s+1 a louer | 480 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 480 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6ab038db26fc672960d84496 | un jolie appartement idéal pour les étudiantes ou  | 400 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer ») ; valeur 400 < 1 000 : milliers de dinars ou loyer |
| perimetre | tayara | 6915ba7f265523b710e3e03a | A vendre appartement s3 hst à manouba | 320000 | retenir | retenir | exploitable |  |
| perimetre | tayara | 6a2d4007ec535ff6e15559ce | A louer un appartement S+3 hst meublé à denden | 0 | exclure | exclure | absent | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 0 ≤ 10 (factice probable) |
| perimetre | tecnocasa | 72872 | S+3 en vente | 385000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 73168 | S+4 en vente | 390000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 73709 | S+3 en vente | 375000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 74183 | S+2 en vente | 320000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 73566 | S+1 en vente | 160000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 72263 | S+4 en vente | 450000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 74308 | Studio en vente | 120000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 71217 | S+2 en vente | 190000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 66465 | S+2 en vente | 460000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 72471 | S+3 en vente | 255000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 74219 | S+3 en vente | 220000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 73752 | S+2 en vente | 710000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 74087 | Studio en vente | 300000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 73348 | Duplex en vente | 430000 | retenir | retenir | exploitable |  |
| perimetre | tecnocasa | 71419 | S+2 en vente | 150000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmu70ote204amxf0hc0ph4m35 | A vendre appartement S+2 situé au Rdc au bardo 2 r | 220000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmu5sp7rv026axf0hk06zcoxj | À vendre – Appartement S+2 à Ras Tabia, Bardo 2 | 215000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmu3yuerj052awdn3e3wdh86u | À vendre – Appartement S+2 avec parking à Beb Saad | 270000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmu2h8iyn033iwdn31a5jkuf0 | A Vendre Magnifique Appartement S+2 à Montfleury | 450000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtwy8fpp004fbzxqehos1ae4 | À vendre – Appartements neufs en première occupati | Prix sur demande | retenir | retenir | absent | prix non numérique « Prix sur demande » |
| perimetre | menzili | cmtvrv9uv00lumft8umdpn31s | À vendre appartement s+4 - les jardins de carthage | 580000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtst2mhr01fmpc9uri7lnhj6 | A Vendre Coquet Appartement S+1 à Ain Zaghouan Nor | 330000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtst1kl801fhpc9u7ry1yxiz | A Vendre Appartement S+2 à Ain Zaghouan Nord | 646000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtsszv3w01fdpc9uu40462mp | A Vendre Appartement S+3 à Ain Zaghouan Nord | 767000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtssymwi01f9pc9utd4ff18c | A Vendre Luxueux Duplex à Ain Zaghouan Nord | 1329000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtkfot8u00as10bebgsuv1ud | À vendre – S+2 avec jardin et piscine à Gammarth | Prix sur demande | retenir | retenir | absent | prix non numérique « Prix sur demande » |
| perimetre | menzili | cmtkfgpcl002n10bet7p4p6s9 | À vendre – S+1 avec Jardin | 388000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtk6m5gw008022oyvnhz27wv | A vendre s+3 avec jardin au coeur de La Marsa | 950000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtk5z4un005c22oyoduyimn3 | A vendre appartement S+2 avec jardins et piscine à | 1700000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtk2qri201fibn6snu4hqnu4 | À vendre – Appartement S+3 de 213 m² au Lac 2 | 1000000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtk13a5i017wbn6sb1ih5nsj | À vendre – Appartement S+2 neuf au 5ème étage à Ai | 535000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtjzneah011mbn6sfrdiktst | À vendre – Appartement S+1 avec jardin aux Jardins | 388000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmthnn4qw05ug5kfx618rdx40 | Appartement au deuxième étage avec parking à vendr | 298000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtf09z5k01vz5kfxnqcmom51 | À vendre un appartement en S+1 aux jardins de l'ao | 188000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmtbqqcsc0001lh51v1cejeru | À vendre : Appartement S+2 de 120 m² dans une rési | 340000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmt43vksj000xrk4hbjf923sn | V260104 -  A V LOCAL 6259/3018 M2 R2  DIVISIBLE EN | 62590000 | exclure | exclure | exploitable | appartement=non (A2 autre type de bien : « local ») |
| perimetre | menzili | cmt1ikifr006qf2zwqtjh568l | À vendre appartement S2 haut standing Ain Zaghouan | 350000 | retenir | retenir | exploitable |  |
| perimetre | menzili | cmt1bxv340039f2zw0tjrhnx1 | A vendre un appartement S2 rénové La Marsa | 320000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269874 | À Vendre Appartement S+4 RDC avec Terrasse El Menz | 0 | retenir | retenir | absent | valeur 0 ≤ 10 (factice probable) |
| perimetre | affare | 270073 | Appartement S+2 À Ariana Essoghra | 290000 | retenir | retenir | exploitable |  |
| perimetre | affare | 266118 | À vendre appartement S+3 à Riadh Landalous | 385000 | retenir | retenir | exploitable |  |
| perimetre | affare | 266114 | À vendre appartement S+2 à Ennasr 2 | 320000 | retenir | retenir | exploitable |  |
| perimetre | affare | 266132 | À vendre appartement S+1 à Riadh Landalous | 208000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269712 | APPARTEMENT S+4 AVEC SUITE PARENTALE MENZAH 7 BIS | 475000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269498 | À VENDRE SUPERBE APPARTEMENT S+2 DE HAUT STANDING  | 450000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269419 | A coté école René Descartes S+2 DE 131 M² À VENDRE | 445000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269371 | A vendre appartement S+2 à La Nouvelle Soukra | 457000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269372 | A vendre appartement S+1 à La Nouvelle Soukra | 298000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269351 | S+2 avec grande terrasse Ennasr 2 | 370000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269293 | RIADH ANDALOUS À VENDRE APPARTEMENT S+3 | 385 | retenir | retenir | a_verifier | valeur 385 < 1 000 : milliers de dinars ou loyer ; le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | affare | 269257 | Appartement S2 Ennasr 2 | 370000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269246 | POUR LABORATOIRE CABINET MEDICAL OU AUTRES | 390000 | retenir | retenir | exploitable |  |
| perimetre | affare | 269212 | TRES BONNE OPPORTUNITE PRIX CHOC SEULEMENT A 280 M | 280000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | affare | 269214 | Charmant Appartement mis à la vente à Ennaser | 430000 | retenir | retenir | exploitable |  |
| perimetre | affare | 268937 | Appartement s3 à cité Naser | 390000 | retenir | retenir | exploitable |  |
| perimetre | affare | 268938 | Bureau s2 à ariana | 210000 | a_verifier | exclure | exploitable | appartement=a_verifier (A2 mots contradictoires : « s2 » et « bureau ») |
| perimetre | affare | 267819 | ENNASR 2 à Vendre appt S+1 avec Terrasse | None | retenir | retenir | absent | aucun prix servi ; le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | affare | 268906 | A vendre un appartement S+3 à cité ennasr | 275000 | retenir | retenir | exploitable |  |
| perimetre | affare | 266252 | À Vendre Appartement S+3 à Ennasr 2 | 270000 | retenir | retenir | exploitable |  |
| perimetre | affare | 268246 | À VENDRE Appartement S+2 au Manar 2 | 260000 | retenir | retenir | exploitable |  |
| perimetre | affare | 268218 | A vendre un appartement S+4 à la Soukra | 375000 | retenir | retenir | exploitable |  |
| perimetre | affare | 266079 | Menzah 7 à vendre appt S+3 bien situé | None | retenir | retenir | absent | aucun prix servi |
| perimetre | affare | 267003 | MENZAH 7 à VENDRE APPT S+3 | None | retenir | retenir | absent | aucun prix servi |
| perimetre | affare | 268157 | Joli s2 a vendre | 260000 | retenir | retenir | exploitable | le texte exprime un montant en milliers (mdt / md / mille) |
| perimetre | affare | 267878 | A Vendre Un Appartement en s+4 à Manzah 9C | None | retenir | retenir | absent | aucun prix servi |
| perimetre | affare | 263115 | A Vendre Appartement S+2 à Jardin d el Menzah | 280000 | retenir | retenir | exploitable |  |
| perimetre | affare | 257834 | A Vendre Appartement S+2 à Jardin d'el Menzah | 270000 | retenir | retenir | exploitable |  |
| perimetre | affare | 267659 | Appartement s1 à chotrana 1 | 270000 | retenir | retenir | exploitable |  |
| temoin | mubawab | 8418226 | Offre Exceptionnelle – S2 à 400 m de la Mer | 560000.0 | exclure | exclure | exploitable | grand_tunis=non (G3 localités du référentiel : hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul) |
| temoin | mubawab | 8408877 | À vendre s+3 avec deux terrasses cité el wafa – af | 595000.0 | exclure | exclure | exploitable | grand_tunis=non (G3 localités du référentiel : hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul) |
| temoin | mubawab | 8434274 | A vendre appartement s3 | 690000.0 | exclure | exclure | exploitable | grand_tunis=non (G3 localités du référentiel : hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul, hammamet→Nabeul; G4 localités citées : hammamet→Nabeul) |
| temoin | mubawab | 8471904 | Appartement Location Les berges du lac 1 Tunis | 4500.0 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « http://purl.org/goodrelations/v1#LeaseOut »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 4500 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | mubawab | 8234341 | Appartement S1 lac 1 | 1500.0 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « http://purl.org/goodrelations/v1#LeaseOut »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1500 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | mubawab | 8443161 | Loft S2 meublé à louer aux Berges du Lac 2 | 2900.0 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « http://purl.org/goodrelations/v1#LeaseOut »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 2900 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | tayara | 6b1189e9edaeba2eed2cd601 | À vendre: S+2 dans une résidence à cité el wafa,Na | 370000 | exclure | exclure | exploitable | grand_tunis=non (G1 gouvernorat déclaré « Nabeul »; G4 localités citées : nabeul→Nabeul) |
| temoin | tayara | 6b1960c2920e23c64e94da6f | Location Annuelle: S+2 meublé dans une résidence à | 950 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; grand_tunis=non (G1 gouvernorat déclaré « Nabeul »; G4 localités citées : nabeul→Nabeul, nabeul→Nabeul) ; valeur  |
| temoin | tayara | 6b2100026e3f411b920f6648 | Appartement S+2 avec terrasse a Jinen Mansoura Kel | 200000 | exclure | exclure | exploitable | grand_tunis=non (G1 gouvernorat déclaré « Nabeul »; G3 localités du référentiel : kelibia→Nabeul; G4 localités citées : kelibia→Nabeul, kelibia→Nabeul) |
| temoin | tayara | 6b229ded83ada23b4719a700 | A louer S+2  à Boumhal BEL AIR  | 1200 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A1 type structuré « 60be84bd50ab95b45b08a09d ») ; valeur 1200 entre 1 000 et 29 999 : ord |
| temoin | tayara | 6b225d416e3f411b920fc9f5 | Duplex meublé S+2 avec jardin à louer à Gammarth M | 4000 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « À Louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A1 type structuré « 60be84bd50ab95b45b08a09d ») ; valeur 4000 entre 1 000 et 29 999 : ord |
| temoin | tayara | 6b228c6bd9a026896d9466a0 | وسيط عقاري | 0 | exclure | exclure | absent | appartement=non (A1 type structuré « 60be84bd50ab95b45b08a09d ») ; valeur 0 ≤ 10 (factice probable) |
| temoin | tecnocasa | 74577 | S+1 en location | 1650 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1650 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | tecnocasa | 74627 | Duplex en location | 2400 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 2400 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | tecnocasa | 74541 | S+3 en location | 1700 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1700 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | tecnocasa | 74256 | S+2 en vente | 235000 | retenir | exclure | exploitable |  |
| temoin | tecnocasa | 74249 | S+5 en vente | 760000 | exclure | exclure | exploitable | grand_tunis=non (G2 région du site « Sousse »; G3 localités du référentiel : sousse→Sousse, sousse→Sousse) |
| temoin | tecnocasa | 72915 | S+1 en vente | 200000 | exclure | exclure | exploitable | grand_tunis=non (G2 région du site « Sousse »; G3 localités du référentiel : sahloul→Sousse, sahloul→Sousse, sahloul→Sousse, sahloul→Sousse) |
| temoin | menzili | cmx7le0wu006i1316kbgt0y2l | A Louer Appartement S+1 Vide à Ain Zaghouan Nord | 1350 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1350 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | menzili | cmxdfyx7i00rkv4ddhronwoh7 | Partage un appartement de 3 pièces pour une fille | 300 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location ») ; valeur 300 < 1 000 : milliers de dinars ou loyer |
| temoin | menzili | cmxg44k0o005y7ghjrfkkl2hk | À LOUER / APPARTEMENT S+1 – HAUT STANDING,Ain Zagh | 1500 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Location »; V3 mots de vente/location dans le titre ou l'accroche) ; valeur 1500 entre 1 000 et 29 999 : ordre de grandeur d'un loyer |
| temoin | menzili | cmxd4pgsz00lzjfg6ccdxwxuu | (S+3) à Bouhsina el Ghazali Direct Promoteur | 445000 | exclure | exclure | exploitable | grand_tunis=non (G1 gouvernorat déclaré « Sousse »; G3 localités du référentiel : sousse→Sousse, sousse→Sousse, sousse→Sousse) |
| temoin | menzili | cmx4qhp8a001jwt8zya7can0v | (S+1) à Sahloul 4 avec Place de Parking au Sous So | 1000 | exclure | exclure | a_verifier | grand_tunis=non (G1 gouvernorat déclaré « Sousse »; G3 localités du référentiel : hammam sousse→Sousse, sahloul→Sousse, sahloul→Sousse, sousse→Sousse; G4 localités citées : sahloul→Sousse) ; valeur 1000 entre 1 000 et 29 |
| temoin | menzili | cmubclibz01hqel2n5evori42 | A vendre Villa 2S+5 avec grand jardin à cité romen | 820000 | exclure | exclure | exploitable | appartement=non (A1 type structuré « Villa »; A2 autre type de bien : « villa ») |
| temoin | menzili | cmxorcafp00la4q6ypg0e54hn | Villa avec piscine et jardin à Gammarth Supérieur | 1900000 | exclure | exclure | exploitable | appartement=non (A1 type structuré « Villa »; A2 autre type de bien : « villa ») |
| temoin | affare | 271125 | S+2 avec meubles Prés de la Mer à Hammam Sousse | 319000 | exclure | exclure | exploitable | grand_tunis=non (G1 gouvernorat déclaré « Sousse »; G3 localités du référentiel : hammam sousse→Sousse; G4 localités citées : hammam sousse→Sousse) |
| temoin | affare | 248860 | Appartement S+2 dans Une Résidance Pieds dans l Ea | 450000 | exclure | exclure | exploitable | grand_tunis=non (G1 gouvernorat déclaré « Sousse »; G3 localités du référentiel : chatt mariem→Sousse) ; le texte exprime un montant en milliers (mdt / md / mille) |
| temoin | affare | 268059 | A vendre appartement S+2 à Hammam Sousse plage | None | exclure | exclure | absent | grand_tunis=non (G1 gouvernorat déclaré « Sousse »; G3 localités du référentiel : hammam sousse→Sousse; G4 localités citées : hammam sousse→Sousse, hammam sousse→Sousse) ; aucun prix servi |
| temoin | affare | 270974 | Centre urbain Nord à louer appt S2 | None | exclure | exclure | absent | vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A1 type structuré « Appartements à louer ») ; aucun prix servi |
| temoin | affare | 261718 | Duplex S2 vue mer meublé au Golden Tulip | 3000 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A1 type structuré « Appartements à louer ») ; valeur 3000 entre 1 000 et 29  |
| temoin | affare | 271183 | A louer studio indépendant à la Marsa | 1300 | exclure | exclure | a_verifier | vente=non (V1 transaction structurée « Appartements à louer »; V3 mots de vente/location dans le titre ou l'accroche) ; appartement=a_verifier (A1 type structuré « Appartements à louer ») ; valeur 1300 entre 1 000 et 29  |
| temoin | affare | 266879 | À vendre villa avec jardin et studio à saint cléme | 580000 | exclure | exclure | exploitable | appartement=non (A1 type structuré « Maisons à vendre »; A2 mots contradictoires : « studio » et « villa ») |
| temoin | affare | 266864 | A vendre Villa S+3 à El agba Diar Ben Mahmoud | 450000 | exclure | exclure | exploitable | appartement=non (A1 type structuré « Maisons à vendre »; A2 mots contradictoires : « s+3 » et « villa ») |

## Compteurs affichés par les sites (estimations, non mesurées)

| Strate | Source | Zone | Page | Total annoncé par le site | Cartes sur la page |
|---|---|---|---|---|---|
| perimetre | mubawab | ben-arous | 2 | 263 | 33 |
| perimetre | tayara | ariana | 2 | 827 | 30 |
| perimetre | tayara | la-manouba | 2 | 60 | 30 |
| perimetre | tecnocasa | grand-tunis | 3 | 404 | 15 |
| perimetre | menzili | tunis | 3 | 83 | 24 |
| perimetre | affare | ariana | 2 | 195 | 30 |
| temoin | mubawab | hammamet | 1 | 305 | 33 |
| temoin | mubawab | tunis-location | 1 | 904 | 33 |
| temoin | tayara | nabeul | 1 | 328 | 30 |
| temoin | tayara | tunis-maisons | 1 | 670 | 30 |
| temoin | tecnocasa | grand-tunis-location | 1 | 320 | 15 |
| temoin | tecnocasa | sousse | 1 | 165 | 15 |
| temoin | menzili | tunis-location | 1 | 290 | 26 |
| temoin | menzili | sousse | 1 | 39 | 26 |
| temoin | menzili | tunis-villa | 1 | 37 | 26 |
| temoin | affare | sousse | 1 | 480 | 30 |
| temoin | affare | tunis-location | 1 | 1256 | 30 |
| temoin | affare | tunis-maison | 1 | 90 | 30 |

## Erreurs de collecte

- tayara https://www.tayara.tn/item/6b2253ad83ada23b4719894d/ : annonce indisponible : page sans adDetails (annonce retirée : redirection vers une page de liste)
