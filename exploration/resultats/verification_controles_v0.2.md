# Vérification des contrôles sur l'échantillon (règles v0.2)

Généré par `exploration/verifier.py` sur 67 fiches en cache, comparées à `exploration/attendu_echantillon.json`.

## Bilan par critère

| Critère | Correct | Renvoyé à vérifier | Erreur |
|---|---|---|---|
| vente | 65 | 2 | 0 |
| appartement | 67 | 0 | 0 |
| grand_tunis | 67 | 0 | 0 |

**Conflit de gouvernorat** — vrais positifs 5, faux positifs 0, faux négatifs 0, vrais négatifs 62.

## Décisions par source

| Source / décision | Fiches |
|---|---|
| affare/a_verifier | 2 |
| affare/retenir | 10 |
| menzili/exclure | 1 |
| menzili/retenir | 11 |
| mubawab/exclure | 1 |
| mubawab/retenir | 14 |
| tayara/a_verifier | 1 |
| tayara/exclure | 3 |
| tayara/retenir | 12 |
| tecnocasa/retenir | 12 |

## Écarts avec l'étiquetage manuel

- **tayara 6b22d0e9d9a026896d947d69** — vente : règle `a_verifier`, attendu `oui` (renvoye_a_verifier). Indices : V1- transaction structurée « À Louer »; V3+ mots de vente/location dans le titre ou l'accroche. Note : Vente réelle (titre « A VENDRE », 375 000) mais champ transaction « À Louer » : erreur du champ structuré ; une règle prudente doit renvoyer à vérification ; délégation déclarée L Aouina (Tunis) mais accroche de la description : La Nouvelle Soukra (Ariana) — même critère que 6b22d197 (correction faite avant l'exécution des règles)
- **affare 265852** — vente : règle `a_verifier`, attendu `non` (renvoye_a_verifier). Indices : V1+ transaction structurée « Appartements à vendre »; V2+ trouvée dans une recherche « vente »; V3- mots de vente/location dans le titre ou l'accroche. Note : « A louer un duplex », 7 000 : location dans la catégorie vente

## Conflits entre emplacements

| Source / concept | Fiches en conflit |
|---|---|
| — | 0 |

### Détail


## Test de détection des conflits (valeurs altérées volontairement)

| Cas | Conflit attendu | Détecté | Résultat |
|---|---|---|---|
| mubawab/prix : carte.html:.priceTag>bdi = '999 000' | True | True | ok |
| mubawab/equipements : carte.html:.adFeature = ['Piscine', 'Vue sur mer'] | True | True | ok |
| menzili/surface : carte.html:cellule[SURFACE] = '177 m²' | True | True | ok |
| tecnocasa/pieces : carte.vue:rooms = '9 pièces' | True | True | ok |
| tayara/prix : carte.next:price = 185 | True | True | ok |
| mubawab/prix : valeurs d'origine | False | False | ok |
| menzili/localisation_affichee : valeurs d'origine | False | False | ok |

## Test de séparation transaction / qualité du prix

Même annonce Tayara ; seul le prix ou la transaction varie. Le prix ne doit changer ni la décision vente, ni le périmètre.

| Cas | Vente | Périmètre | Qualité du prix | Grand Tunis | Attendu (vente, périmètre) | Résultat |
|---|---|---|---|---|---|---|
| vente déclarée, prix 0 | oui | retenir | absent | oui | oui, retenir | ok |
| vente déclarée, prix 185 | oui | retenir | a_verifier | oui | oui, retenir | ok |
| vente déclarée, prix 750 | oui | retenir | a_verifier | oui | oui, retenir | ok |
| vente déclarée, prix 1200 | oui | retenir | a_verifier | oui | oui, retenir | ok |
| vente déclarée, prix 350000 | oui | retenir | exploitable | oui | oui, retenir | ok |
| aucun signal de transaction, prix 0 | a_verifier | a_verifier | absent | oui | a_verifier, a_verifier | ok |
| aucun signal de transaction, prix 750 | a_verifier | a_verifier | a_verifier | oui | a_verifier, a_verifier | ok |
| aucun signal de transaction, prix 1200 | a_verifier | a_verifier | a_verifier | oui | a_verifier, a_verifier | ok |
| location déclarée, prix 350000 | non | exclure | exploitable | oui | non, exclure | ok |

## Cohérence entre informations différentes (indices, non corrigés)

| Indice = valeur | Fiches |
|---|---|
| chambres_differe_de_n=False | 40 |
| chambres_differe_de_n=True | 4 |
| pieces_differe_de_n_plus_1=False | 14 |
| pieces_differe_de_n_plus_1=True | 6 |
| prix_texte_different=False | 14 |
| prix_texte_different=True | 3 |

- mubawab 8044306 — **chambres_differe_de_n** : S+n=3, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 4, "fiche.html:adDetailFeature[chambres]": "4 Chambres", "carte.html:adDetailFeature[chambres]": "4 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 3, "fiche.html:adDetailFeature[pièces]": "3 Pièces", "carte.html:adDetailFeature[pièces]": "3 Pièces"}, prix=325000.0, montants DT cités=[325000.0]
- mubawab 8044306 — **pieces_differe_de_n_plus_1** : S+n=3, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 4, "fiche.html:adDetailFeature[chambres]": "4 Chambres", "carte.html:adDetailFeature[chambres]": "4 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 3, "fiche.html:adDetailFeature[pièces]": "3 Pièces", "carte.html:adDetailFeature[pièces]": "3 Pièces"}, prix=325000.0, montants DT cités=[325000.0]
- mubawab 8438334 — **pieces_differe_de_n_plus_1** : S+n=3, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 3, "fiche.html:adDetailFeature[chambres]": "3 Chambres", "carte.html:adDetailFeature[chambres]": "3 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 1, "fiche.html:adDetailFeature[pièces]": "1 Pièce", "carte.html:adDetailFeature[pièces]": "1 Pièce"}, prix=430000.0, montants DT cités=[]
- mubawab 8426077 — **pieces_differe_de_n_plus_1** : S+n=3, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 3, "fiche.html:adDetailFeature[chambres]": "3 Chambres", "carte.html:adDetailFeature[chambres]": "3 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 1, "fiche.html:adDetailFeature[pièces]": "1 Pièce", "carte.html:adDetailFeature[pièces]": "1 Pièce"}, prix=190000.0, montants DT cités=[]
- mubawab 8111784 — **prix_texte_different** : S+n=None, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 3, "fiche.html:adDetailFeature[chambres]": "3 Chambres", "carte.html:adDetailFeature[chambres]": "3 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 4, "fiche.html:adDetailFeature[pièces]": "4 Pièces", "carte.html:adDetailFeature[pièces]": "4 Pièces"}, prix=415000.0, montants DT cités=[407000.0]
- mubawab 8408798 — **chambres_differe_de_n** : S+n=3, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 4, "fiche.html:adDetailFeature[chambres]": "4 Chambres", "carte.html:adDetailFeature[chambres]": "4 Chambres"}, pièces=null, prix=325000.0, montants DT cités=[]
- mubawab 7924079 — **pieces_differe_de_n_plus_1** : S+n=2, chambres={"fiche.jsonld:offers.itemOffered.numberOfBedrooms": 2, "fiche.html:adDetailFeature[chambres]": "2 Chambres", "carte.html:adDetailFeature[chambres]": "2 Chambres"}, pièces={"fiche.jsonld:offers.itemOffered.numberOfRooms": 4, "fiche.html:adDetailFeature[pièces]": "4 Pièces", "carte.html:adDetailFeature[pièces]": "4 Pièces"}, prix=Prix à consulter, montants DT cités=[]
- tayara 6b22cdf2d9a026896d947c71 — **chambres_differe_de_n** : S+n=3, chambres={"fiche.next:adParams[Chambres]": "1"}, pièces=null, prix=350000, montants DT cités=[350000.0]
- tayara 6b1dab246e3f411b920e5ae2 — **prix_texte_different** : S+n=2, chambres={"fiche.next:adParams[Chambres]": "2"}, pièces=null, prix=195000, montants DT cités=[167000.0]
- tecnocasa 74286 — **pieces_differe_de_n_plus_1** : S+n=3, chambres=null, pièces={"fiche.vue:data[Pièces]": 3, "fiche.vue:rooms": "3 pièces", "carte.vue:rooms": "3 pièces", "carte.vue:rooms_short": "3 pièces"}, prix=250000, montants DT cités=[]
- tecnocasa 74526 — **pieces_differe_de_n_plus_1** : S+n=3, chambres=null, pièces={"fiche.vue:data[Pièces]": 3, "fiche.vue:rooms": "3 pièces", "carte.vue:rooms": "3 pièces", "carte.vue:rooms_short": "3 pièces"}, prix=455000, montants DT cités=[]
- tecnocasa 60262 — **prix_texte_different** : S+n=2, chambres=null, pièces={"fiche.vue:data[Pièces]": 3, "fiche.vue:rooms": "3 pièces", "carte.vue:rooms": "3 pièces", "carte.vue:rooms_short": "3 pièces"}, prix=456000, montants DT cités=[25000.0]
- affare 255118 — **chambres_differe_de_n** : S+n=1, chambres={"fiche.next:params[chambre]": "2", "carte.next:params[chambre]": "2"}, pièces=null, prix=106000, montants DT cités=[]

## Indices sur l'unité ou la présence du prix

- mubawab 8443552 — prix `Prix à consulter` (absent) : prix non numérique « Prix à consulter »
- mubawab 8346412 — prix `Prix à consulter` (absent) : prix non numérique « Prix à consulter »
- mubawab 8461232 — prix `Prix à consulter` (absent) : prix non numérique « Prix à consulter »
- mubawab 7924079 — prix `Prix à consulter` (absent) : prix non numérique « Prix à consulter »
- tayara 6b237cd7d9a026896d94ab7d — prix `750` (a_verifier) : valeur 750 < 1 000 : milliers de dinars ou loyer ; montants cités : 750 dt, 20 dt
- tayara 6b22c22bd9a026896d9477f9 — prix `270000` (exploitable) : le texte exprime un montant en milliers (mdt / md / mille) ; montants cités : 270 MD
- tayara 6b2379ba83ada23b4719e512 — prix `750` (a_verifier) : valeur 750 < 1 000 : milliers de dinars ou loyer ; montants cités : 750 dt, 20 dt
- tayara 6b22f46d83ada23b4719c8ae — prix `185` (a_verifier) : valeur 185 < 1 000 : milliers de dinars ou loyer
- tayara 6b16783f967dc94f142d33a9 — prix `130000` (exploitable) : le texte exprime un montant en milliers (mdt / md / mille) ; montants cités : 130 000 MD
- tayara 6ad22c0405d5690b8c1253cc — prix `1200` (a_verifier) : valeur 1200 entre 1 000 et 29 999 : ordre de grandeur d'un loyer
- affare 265852 — prix `7000` (a_verifier) : valeur 7000 entre 1 000 et 29 999 : ordre de grandeur d'un loyer ; montants cités : 7 000 DT

## Provenances extraites non rattachées à un concept

Conservées dans `champs` ; à examiner si elles portent une information utile.

- **mubawab** : `carte.html:input.adId` (15), `carte.html:p.listingP` (15), `fiche.jsonld:@type` (15), `fiche.jsonld:offers.@type` (15), `fiche.jsonld:offers.availability` (15), `fiche.jsonld:offers.itemOffered.address.@type` (15), `fiche.jsonld:offers.itemOffered.address.addressCountry` (15), `fiche.jsonld:offers.itemOffered.containedInPlace.@type` (15), `fiche.jsonld:offers.itemOffered.floorSize.@type` (15), `fiche.jsonld:offers.itemOffered.floorSize.unitCode` (15)
- **tayara** : `carte.next:id` (16), `carte.next:metadata.state` (16), `fiche.next:adDetails.category` (16), `fiche.next:adDetails.id` (16), `fiche.next:adDetails.state` (16)
- **tecnocasa** : `carte.vue:best_offer` (12), `carte.vue:detail_url` (12), `carte.vue:exclusive` (12), `carte.vue:id` (12), `carte.vue:is_discounted` (12), `carte.vue:virtual_tour` (2), `fiche.vue:city.id` (12), `fiche.vue:city.slug` (12), `fiche.vue:contract.id` (12), `fiche.vue:contract.slug` (12), `fiche.vue:contract.slug_estate` (12), `fiche.vue:contract.slug_seohub` (12), `fiche.vue:detail_url` (12), `fiche.vue:district.id` (12), `fiche.vue:district.slug` (12), `fiche.vue:exclusive` (12), `fiche.vue:features.id` (12), `fiche.vue:id` (12), `fiche.vue:is_discounted` (12), `fiche.vue:is_tag` (12), `fiche.vue:media.has_realistico` (12), `fiche.vue:media.has_smartvt360` (12), `fiche.vue:media.virtual_tour` (2), `fiche.vue:private_negotiation` (12), `fiche.vue:province.id` (12), `fiche.vue:province.slug` (12), `fiche.vue:publish_map` (12), `fiche.vue:region.slug` (12), `fiche.vue:region.title` (12), `fiche.vue:services.rooms[nome-macro]` (8), `fiche.vue:show_map` (12), `fiche.vue:type.id` (12), `fiche.vue:type.slug` (12)
- **menzili** : `carte.html:href` (12), `fiche.jsonld:@type` (12), `fiche.jsonld:offers.@type` (12), `fiche.jsonld:offers.availability` (12), `fiche.jsonld:sku` (12)
- **affare** : `carte.next:annonce.id` (12), `carte.next:annonce.slogan` (12), `fiche.next:annonce.id` (12), `fiche.next:annonce.slogan` (12)
