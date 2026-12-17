"""Regroupement des emplacements qui portent la même information, et détection des conflits.

Pour chaque concept, CONCEPTS donne :
  - la nature de la valeur  : « observee » (déclarée par l'annonceur ou affichée telle quelle)
                              ou « calculee_site » (calculée par le site à partir d'autres valeurs) ;
  - la dépendance à la cible : « cible » (c'est le prix), « directe » (fonction du prix),
                               « historique » (ancien prix, baisse), « texte » (le texte peut citer le prix),
                               ou None ;
  - le mode de comparaison des variantes ;
  - par source, la liste ordonnée des provenances : la PREMIÈRE présente est l'emplacement principal.

La comparaison se fait sur une forme normalisée calculée à la volée (jamais stockée comme valeur) :
c'est une vérification technique, pas une interprétation. Les valeurs conservées restent brutes.
"""
import re
import unicodedata

# ----------------------------------------------------------------------------- définition des concepts
# (nature, dependance_cible, comparaison, {source: [provenances par ordre de priorité]})
CONCEPTS = {
    'prix': ('observee', 'cible', 'nombre', {
        'mubawab': ['fiche.jsonld:offers.price', 'fiche.html:h3.orangeTit>bdi', 'fiche.html:h3.orangeTit',
                    'carte.html:.priceTag>bdi', 'carte.html:.priceTag'],
        'tayara': ['fiche.next:adDetails.price', 'carte.next:price'],
        'tecnocasa': ['fiche.vue:numeric_price', 'fiche.vue:price', 'fiche.vue:costs.price',
                      'fiche.vue:data[Prix de bien]', 'carte.vue:price'],
        'menzili': ['fiche.jsonld:offers.price', 'fiche.html:Prix de vente', 'carte.html:cellule[PRIX DE VENTE]'],
        'affare': ['fiche.next:annonce.prix', 'carte.next:annonce.prix']}),
    'devise': ('observee', None, 'texte', {
        'mubawab': ['fiche.jsonld:offers.priceCurrency', 'fiche.html:h3.orangeTit>.priceCurrency',
                    'carte.html:.priceTag>.priceCurrency'],
        'menzili': ['fiche.jsonld:offers.priceCurrency']}),
    'ancien_prix': ('observee', 'historique', 'nombre', {
        'tecnocasa': ['fiche.vue:previous_price', 'carte.vue:previous_price']}),
    'montant_baisse': ('calculee_site', 'historique', 'nombre', {
        'mubawab': ['fiche.html:.downPrice>bdi', 'carte.html:.priceDown>bdi'],
        'tecnocasa': ['fiche.vue:discount', 'carte.vue:discount']}),
    'pourcentage_baisse': ('calculee_site', 'historique', 'texte', {
        'tecnocasa': ['fiche.vue:discount_percentage', 'carte.vue:discount_percentage']}),
    'prix_m2_site': ('calculee_site', 'directe', 'nombre', {
        'menzili': ['fiche.html:prix au m²', 'carte.html:cellule[AU M²]']}),
    'mensualite_credit_site': ('calculee_site', 'directe', 'nombre', {
        'tecnocasa': ['fiche.vue:costs.mortgage_payment_value']}),
    'titre': ('observee', 'texte', 'texte_inclus', {
        'mubawab': ['fiche.jsonld:name', 'fiche.html:h1', 'carte.html:h2.listingTit'],
        'tayara': ['fiche.next:adDetails.title', 'carte.next:title'],
        'tecnocasa': ['fiche.vue:title', 'carte.vue:title'],
        'menzili': ['fiche.jsonld:name', 'fiche.html:h1', 'carte.html:h3'],
        'affare': ['fiche.next:annonce.titre', 'carte.next:annonce.titre']}),
    'description': ('observee', 'texte', 'texte_inclus', {
        'mubawab': ['fiche.jsonld:description', 'fiche.html:.blockProp'],
        'tayara': ['fiche.next:adDetails.description', 'carte.next:description'],
        'tecnocasa': ['fiche.vue:description'],
        'menzili': ['fiche.jsonld:description', 'fiche.html:Description'],
        'affare': ['fiche.next:annonce.description']}),
    'transaction': ('observee', None, 'aucune', {
        'mubawab': ['fiche.jsonld:offers.businessFunction'],
        'tayara': ['fiche.next:adParams[Type de transaction]'],
        'tecnocasa': ['fiche.vue:contract.title'],
        'menzili': ['fiche.html:Caractéristiques[Transaction]', 'carte.html:badge_photo',
                    'fiche.jsonld:offers.businessFunction'],
        'affare': ['fiche.next:annonce.categorie.nom', 'carte.next:annonce.categorie.nom']}),
    'type_bien': ('observee', None, 'aucune', {
        'mubawab': ['fiche.html:adMainFeature[Type de bien]', 'fiche.jsonld:offers.itemOffered.@type',
                    'carte.url:type_lien'],
        'tayara': ['fiche.next:adDetails.subCategoryId', 'carte.next:metadata.subCategory'],
        'tecnocasa': ['fiche.vue:type.title', 'fiche.vue:data[Typologie]'],
        'menzili': ['fiche.html:Caractéristiques[Type de bien]', 'fiche.jsonld:category'],
        'affare': ['fiche.next:annonce.categorie.nom', 'carte.next:annonce.categorie.nom']}),
    's_plus_n_champ': ('observee', None, 'texte_inclus', {
        'tecnocasa': ['fiche.vue:data[Sous-type]'],
        'menzili': ['carte.html:cellule[PIÈCES]', 'carte.html:span.type']}),
    'surface': ('observee', None, 'nombre', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.floorSize.value', 'fiche.html:adDetailFeature[surface]',
                    'carte.html:adDetailFeature[surface]'],
        'tayara': ['fiche.next:adParams[Superficie]'],
        'tecnocasa': ['fiche.vue:numeric_surface', 'fiche.vue:surface', 'fiche.vue:data[Surface]', 'carte.vue:surface'],
        'menzili': ['fiche.jsonld:additionalProperty[Surface]', 'fiche.html:Caractéristiques[Surface]',
                    'carte.html:cellule[SURFACE]'],
        'affare': ['fiche.next:params[superficie]', 'carte.next:params[superficie]']}),
    'pieces': ('observee', None, 'nombre', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.numberOfRooms', 'fiche.html:adDetailFeature[pièces]',
                    'carte.html:adDetailFeature[pièces]'],
        'tecnocasa': ['fiche.vue:data[Pièces]', 'fiche.vue:rooms', 'carte.vue:rooms', 'carte.vue:rooms_short']}),
    'chambres': ('observee', None, 'nombre', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.numberOfBedrooms', 'fiche.html:adDetailFeature[chambres]',
                    'carte.html:adDetailFeature[chambres]'],
        'tayara': ['fiche.next:adParams[Chambres]'],
        'menzili': ['fiche.jsonld:additionalProperty[Chambres]', 'fiche.html:Caractéristiques[Chambres]'],
        'affare': ['fiche.next:params[chambre]', 'carte.next:params[chambre]']}),
    'salles_de_bain': ('observee', None, 'nombre', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.numberOfBathroomsTotal',
                    'fiche.html:adDetailFeature[salles de bain]', 'carte.html:adDetailFeature[salles de bain]'],
        'tayara': ['fiche.next:adParams[Salles de bains]'],
        'menzili': ['fiche.jsonld:additionalProperty[Salles de bain]', 'fiche.html:Caractéristiques[Salles de bain]',
                    'carte.html:cellule[SDB]'],
        'affare': ['fiche.next:params[salles_de_bains]', 'carte.next:params[salles_de_bains]']}),
    'gouvernorat': ('observee', None, 'texte', {
        'tayara': ['fiche.next:adDetails.location.governorate', 'carte.next:location.governorate'],
        'menzili': ['fiche.jsonld:additionalProperty[Gouvernorat]'],
        'affare': ['fiche.next:annonce.region.ville.nom', 'carte.next:annonce.region.ville.nom']}),
    'region_site': ('observee', None, 'texte', {
        'tecnocasa': ['fiche.vue:province.title', 'fiche.vue:data[Région]']}),
    'delegation_ou_ville': ('observee', None, 'texte', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.address.addressLocality'],
        'tayara': ['fiche.next:adDetails.location.delegation', 'carte.next:location.delegation'],
        'tecnocasa': ['fiche.vue:city.title', 'fiche.vue:data[Municipalité]'],
        'menzili': ['fiche.html:Caractéristiques[Délégation]'],
        'affare': ['fiche.next:annonce.region.nom', 'carte.next:annonce.region.nom']}),
    'quartier': ('observee', None, 'texte', {
        'mubawab': ['fiche.jsonld:offers.itemOffered.containedInPlace.name'],
        'tecnocasa': ['fiche.vue:district.title'],
        # « Ville » du JSON-LD Menzili vaut le quartier quand il existe, sinon la délégation ou le gouvernorat.
        'menzili': ['fiche.html:Caractéristiques[Quartier]', 'fiche.jsonld:additionalProperty[Ville]'],
        'affare': ['fiche.next:params[adresse]', 'carte.next:params[adresse]']}),
    'localisation_affichee': ('observee', None, 'texte_loc', {
        'mubawab': ['fiche.html:h3.greyTit', 'carte.html:span.listingH3'],
        'tecnocasa': ['fiche.vue:subtitle', 'carte.vue:subtitle'],
        'menzili': ['carte.html:localisation']}),
    'fil_ariane': ('observee', None, 'aucune', {
        'menzili': ['fiche.jsonld:BreadcrumbList[noms]']}),
    'code_postal': ('observee', None, 'texte', {'tecnocasa': ['fiche.vue:data[Postal Code]']}),
    'latitude': ('observee', None, 'nombre', {
        'mubawab': ['fiche.html:@lat'], 'tecnocasa': ['fiche.vue:latitude', 'fiche.vue:media.map.latitude'],
        'menzili': ['fiche.next:lat']}),
    'longitude': ('observee', None, 'nombre', {
        'mubawab': ['fiche.html:@lon'], 'tecnocasa': ['fiche.vue:longitude', 'fiche.vue:media.map.longitude'],
        'menzili': ['fiche.next:lng']}),
    'gps_exact': ('observee', None, 'texte', {'tecnocasa': ['fiche.vue:media.map.exact']}),
    'etage': ('observee', None, 'nombre', {
        'mubawab': ['fiche.html:adMainFeature[Étage du bien]'],
        'tecnocasa': ['fiche.vue:features.floor', 'fiche.vue:data[étage]']}),
    # Trois informations distinctes, à ne pas fusionner :
    'etat_bien': ('observee', None, 'texte', {'mubawab': ['fiche.html:adMainFeature[Etat]']}),
    'etat_chantier': ('observee', None, 'texte', {
        'mubawab': ['fiche.html:adMainFeature[État]', 'carte.html:adDetailFeature[état du chantier]']}),
    'annee_construction': ('observee', None, 'nombre', {
        'tecnocasa': ['fiche.vue:dates.build_year', 'fiche.vue:features.build_year',
                      'fiche.vue:data[Année de construction]']}),
    'tranche_age': ('observee', None, 'texte', {'mubawab': ['fiche.html:adMainFeature[Années]']}),
    'livraison': ('observee', None, 'texte_inclus', {
        'mubawab': ['fiche.html:adMainFeature[Livraison:]', 'carte.html:adDetailFeature[livraison]']}),
    'standing': ('observee', None, 'texte', {
        'mubawab': ['fiche.html:adMainFeature[Standing]', 'carte.html:adDetailFeature[standing]'],
        'tecnocasa': ['fiche.vue:features.category', 'fiche.vue:data[Catégorie]']}),
    'type_sol': ('observee', None, 'texte', {'mubawab': ['fiche.html:adMainFeature[Type du sol]']}),
    'orientation': ('observee', None, 'texte', {'mubawab': ['fiche.html:adMainFeature[Orientation]']}),
    'equipements': ('observee', None, 'ensemble_inclus', {
        'mubawab': ['fiche.html:.adFeatures>.adFeature', 'carte.html:.adFeature'],
        'tecnocasa': ['fiche.vue:services.group[nome-macro]'],
        'menzili': ['fiche.html:Équipements']}),
    'ascenseur': ('observee', None, 'texte', {
        'tecnocasa': ['fiche.vue:features.elevator'], 'affare': ['fiche.next:params[ascenseur]', 'carte.next:params[ascenseur]']}),
    'parking': ('observee', None, 'texte', {'affare': ['fiche.next:params[parking]', 'carte.next:params[parking]']}),
    'climatisation': ('observee', None, 'texte', {'tecnocasa': ['fiche.vue:features.air_conditioning']}),
    'chauffage': ('observee', None, 'texte', {'tecnocasa': ['fiche.vue:features.heating']}),
    'meuble': ('observee', None, 'texte', {
        'menzili': ['fiche.html:Caractéristiques[Meublé]', 'fiche.jsonld:additionalProperty[Meublé]'],
        'affare': ['fiche.next:params[meublee]', 'carte.next:params[meublee]']}),
    'disponibilite': ('observee', None, 'texte', {
        'tecnocasa': ['fiche.vue:features.free'],
        'affare': ['fiche.next:params[disponible_le]', 'carte.next:params[disponible_le]']}),
    'charges': ('observee', None, 'nombre', {
        'tecnocasa': ['fiche.vue:costs.expenses', 'fiche.vue:data[Dépenses annuelles]']}),
    'date_publication': ('observee', None, 'texte', {
        'mubawab': ['fiche.jsonld:datePosted'],
        'tayara': ['fiche.next:adDetails.publishedOn', 'carte.next:metadata.publishedOn'],
        'tecnocasa': ['fiche.vue:last_published_at'],
        'affare': ['fiche.next:annonce.createdAt', 'carte.next:annonce.createdAt']}),
    'date_modification': ('observee', None, 'texte', {'mubawab': ['fiche.jsonld:dateModified']}),
    'annonceur_pro': ('observee', None, 'texte', {
        'mubawab': ['fiche.jsonld:offers.seller.@type'],
        'tayara': ['fiche.next:adUserData.isShop', 'carte.next:metadata.publisher.isShop'],
        'affare': ['fiche.next:annonce.boutique(présence)']}),
    'mise_en_avant': ('observee', None, 'texte', {
        'mubawab': ['carte.html:classe_mise_en_avant'], 'tayara': ['fiche.next:adDetails.level'],
        'tecnocasa': ['fiche.vue:top', 'carte.vue:top']}),
    'retiree': ('observee', None, 'texte', {'tayara': ['fiche.next:adDetails.sold', 'fiche.next:adDetails.deleted']}),
}


# ----------------------------------------------------------------------------- normalisation pour comparer
def _sans_accents(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')


def forme_texte(v):
    if isinstance(v, list):
        v = ' '.join(map(str, v))
    t = _sans_accents(str(v)).casefold()
    t = re.sub(r'<[^>]+>', ' ', t)                 # balises HTML des descriptions Tecnocasa
    return re.sub(r'\s+', ' ', t).strip(' .,:;-–')


def forme_nombre(v):
    """Premier nombre de la valeur (« 465 000 TND » -> 465000.0, « 3 (étage moyen) » -> 3.0).
    Une valeur sans nombre (« Prix à consulter », « Terre ») est comparée sous sa forme texte."""
    if isinstance(v, bool):
        return forme_texte(v)
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).replace(' ', ' ').replace('\xa0', ' ')
    m = re.search(r'-?\d+(?:[ .]\d{3})*(?:[.,]\d+)?', t)
    if not m:
        return forme_texte(v)
    n = m.group(0)
    if re.fullmatch(r'-?\d{1,3}(?:[ .]\d{3})+', n):    # séparateur de milliers
        n = re.sub(r'[ .]', '', n)
    return float(n.replace(' ', '').replace(',', '.'))


def _forme(v, mode):
    if mode == 'nombre':
        return forme_nombre(v)
    if mode == 'texte_loc':
        return forme_texte(v).replace(' a ', ', ')
    if mode == 'ensemble_inclus':
        return frozenset(forme_texte(x) for x in (v if isinstance(v, list) else [v]))
    return forme_texte(v)


def _compatibles(a, b, mode):
    if mode in ('texte_inclus', 'texte_loc'):   # « La Manouba à La Manouba » (fiche) contient « La Manouba » (carte)
        return a in b or b in a
    if mode == 'ensemble_inclus':
        return a <= b or b <= a
    return a == b


# ----------------------------------------------------------------------------- regroupement
def regrouper(source, champs):
    """Renvoie {concept: {principal, valeurs{provenance: valeur}, conflit, nature, dependance_cible}}."""
    res = {}
    for concept, (nature, dependance, mode, par_source) in CONCEPTS.items():
        provenances = [p for p in par_source.get(source, []) if p in champs]
        if not provenances:
            continue
        valeurs = {p: champs[p] for p in provenances}
        conflit = None
        if mode != 'aucune' and len(provenances) > 1:
            formes = [_forme(valeurs[p], mode) for p in provenances]
            ref = formes[0]
            divergentes = [p for p, f in zip(provenances, formes) if not _compatibles(ref, f, mode)]
            conflit = bool(divergentes)
            if divergentes:
                valeurs_conflit = divergentes
        entree = {'principal': provenances[0], 'valeurs': valeurs, 'nature': nature, 'dependance_cible': dependance}
        if conflit is not None:
            entree['conflit'] = conflit
            if conflit:
                entree['provenances_divergentes'] = valeurs_conflit
        res[concept] = entree
    return res


def provenances_non_couvertes(source, champs):
    """Provenances extraites qui ne sont rattachées à aucun concept (conservées dans « champs »)."""
    couvertes = {p for (_, _, _, ps) in CONCEPTS.values() for p in ps.get(source, [])}
    return sorted(set(champs) - couvertes)
