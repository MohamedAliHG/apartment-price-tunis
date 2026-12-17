"""Extraction des informations brutes, par source, pour les cartes de liste et les fiches.

Chaque extracteur renvoie un dict « champs » : {provenance: valeur brute}.

Format de la provenance : « <niveau>.<support>:<libellé ou chemin d'origine> »
  niveau  : carte (page de résultats) | fiche (page détaillée)
  support : html | jsonld | next (__NEXT_DATA__) | vue (attribut :estate) | url
Exemples : « fiche.jsonld:offers.price », « fiche.html:adMainFeature[Étage du bien] »,
           « fiche.next:adParams[Superficie] », « carte.vue:data[Pièces] ».

Les valeurs sont celles du site : texte HTML aux espaces normalisés (T4) ou valeur JSON telle quelle (T3).
Textes libres masqués (T5), clés personnelles supprimées (T6). Voir commun.py.
Ces fonctions ne dépendent pas de Scrapy : elles prennent un Selector parsel et seront réutilisées
telles quelles par les spiders.
"""
import re

from .commun import (aplatir, blocs_jsonld, est_texte_libre, est_url, json_attribut, masquer, masquer_url, next_data,
                    sans_donnees_personnelles, texte_normalise)

# 0.2 schéma v0.2 ; 0.3 annonces indisponibles signalées (AnnonceIndisponible), paquet immo/, sélecteur depuis un texte
VERSION_EXTRACTEUR = '0.3'


def _prefixes(champs):
    """« fiche.jsonld:.offers » -> « fiche.jsonld:offers » (artefact d'aplatir), sans toucher aux sélecteurs CSS."""
    return {re.sub(r'^((?:carte|fiche)\.(?:jsonld|next|vue):)\.', r'\1', k): v for k, v in champs.items()}


def _nettoyer(champs):
    """Retire les valeurs vides et applique le masquage T5 aux seuls champs de texte libre."""
    propre = {}
    for k, v in _prefixes(champs).items():
        if v is None or v == '' or v == []:
            continue
        if isinstance(v, str) and est_texte_libre(k):
            v = masquer(v)
        elif isinstance(v, str) and est_url(k):
            v = masquer_url(v)
        propre[k] = v
    return propre


# =========================================================================== Mubawab
# Icônes de .adDetailFeature -> libellé lisible (le site n'affiche que l'icône et la valeur).
ICONES_MUBAWAB = {
    'icon-triangle': 'surface', 'icon-house-boxes': 'pièces', 'icon-bed': 'chambres',
    'icon-bath': 'salles de bain', 'icon-award': 'standing', 'icon-crane': 'état du chantier',
    'icon-hand-key': 'livraison',
}


def _icone(noeud):
    classes = (noeud.css('i::attr(class)').get() or '').split()
    icone = next((c for c in classes if c.startswith('icon-')), 'icône inconnue')
    return ICONES_MUBAWAB.get(icone, icone)


def mubawab_id_depuis_url(url):
    m = re.search(r'/fr/[a-z]+/(\d+)', url or '')
    return m.group(1) if m else None


def mubawab_carte(b):
    lien = b.attrib.get('linkref', '')
    c = {
        'carte.html:input.adId': b.css('input.adId::attr(value)').get(),
        'carte.url:type_lien': (re.search(r'/fr/([a-z]+)/', lien) or [None, None])[1],
        'carte.html:.priceTag': texte_normalise(b.css('.priceTag')),
        'carte.html:.priceTag>bdi': texte_normalise(b.css('.priceTag > bdi')),
        'carte.html:.priceTag>.priceCurrency': texte_normalise(b.css('.priceTag .priceCurrency')),
        'carte.html:.priceDown>bdi': texte_normalise(b.css('.priceDown bdi')),
        'carte.html:h2.listingTit': texte_normalise(b.css('h2.listingTit')),
        'carte.html:span.listingH3': texte_normalise(b.css('span.listingH3')),
        'carte.html:p.listingP': texte_normalise(b.css('p.listingP')),
        'carte.html:classe_mise_en_avant': ' '.join(x for x in b.attrib.get('class', '').split() if 'remium' in x) or None,
        'carte.html:.adFeature': [texte_normalise(x) for x in b.css('.adFeature')],
    }
    for f in b.css('.adDetailFeature'):
        c.setdefault(f'carte.html:adDetailFeature[{_icone(f)}]', texte_normalise(f))
    return _nettoyer(c), lien


def mubawab_fiche(s):
    c = {
        'fiche.html:h1': texte_normalise(s.css('h1')),
        'fiche.html:h3.orangeTit': texte_normalise(s.css('h3.orangeTit')),
        'fiche.html:h3.orangeTit>bdi': texte_normalise(s.css('h3.orangeTit > bdi')),
        'fiche.html:h3.orangeTit>.priceCurrency': texte_normalise(s.css('h3.orangeTit > .priceCurrency')),
        'fiche.html:.downPrice>bdi': texte_normalise(s.css('.downPrice bdi')),
        'fiche.html:h3.greyTit': texte_normalise(s.css('h3.greyTit')),
        'fiche.html:.blockProp': texte_normalise(s.css('.blockProp')),
        'fiche.html:.adFeatures>.adFeature': [texte_normalise(x) for x in s.css('.adFeatures .adFeature')],
    }
    for f in s.css('.adDetailFeature'):
        c.setdefault(f'fiche.html:adDetailFeature[{_icone(f)}]', texte_normalise(f))
    for f in s.css('.adMainFeature'):
        lab = texte_normalise(f.css('.adMainFeatureContentLabel'))
        if lab:
            c[f'fiche.html:adMainFeature[{lab}]'] = texte_normalise(f.css('.adMainFeatureContentValue'))
    geo = s.xpath('//*[@lat and @lon]')
    if geo:
        c['fiche.html:@lat'] = geo[0].attrib['lat']
        c['fiche.html:@lon'] = geo[0].attrib['lon']
    images = []
    for j in blocs_jsonld(s):
        if j.get('@type') == 'RealEstateListing':
            vendeur = (j.get('offers') or {}).get('seller') or {}
            c['fiche.jsonld:offers.seller.@type'] = vendeur.get('@type')   # type seulement, jamais le nom
            images = j.get('image') or []
            aplatir(j, 'fiche.jsonld:', c, ignorer=('@context', 'image', 'url'))
    return _nettoyer(c), images


# =========================================================================== Tayara
def tayara_carte(hit):
    h = dict(hit)
    images = h.pop('images', []) or []
    c = {'carte.next:metadata.publisher.isShop': (h.get('metadata') or {}).get('publisher', {}).get('isShop')}
    aplatir(sans_donnees_personnelles(h), 'carte.next:', c, ignorer=('meiliSynced', 'producttype'))
    return _nettoyer(c), images


class AnnonceIndisponible(Exception):
    """La page de la fiche ne contient pas l'annonce (retirée, redirigée vers une liste, 404)."""


def tayara_fiche(s):
    pp = next_data(s)['props']['pageProps']
    if 'adDetails' not in pp:
        raise AnnonceIndisponible('page sans adDetails (annonce retirée : redirection vers une page de liste)')
    ad = dict(pp['adDetails'])
    images = ad.pop('images', []) or []
    params = ad.pop('adParams', []) or []
    c = {'fiche.next:adUserData.isShop': (pp.get('adUserData') or {}).get('isShop')}
    aplatir(sans_donnees_personnelles(ad), 'fiche.next:adDetails', c)
    for p in params:
        c[f'fiche.next:adParams[{p["label"]}]'] = p['value']
    return _nettoyer(c), images


# =========================================================================== Tecnocasa
# Clés non conservées : techniques, personnelles, adresse précise, ou volumineuses (gardées dans le fragment source).
TECNOCASA_IGNORER = (
    'images', 'gallery', 'gallery_preview', 'gallery_media', 'agency', 'pdf', 'detail_url_qr', 'energy_data',
    'mortgage_data', 'data_pdf', 'points_of_interest', 'address', 'is_saved', 'tecnovalore', 'network',
    'country', 'ad_type', 'mortgage_payment', 'sector', 'fund_id', 'status_internal',
)


def _tecnocasa(j, niveau):
    j = dict(j)
    data = j.pop('data', None) or []
    services = j.pop('services', None) or {}
    c = {}
    aplatir(j, f'{niveau}.vue:', c, ignorer=TECNOCASA_IGNORER)
    for d in data:
        if d.get('label') != 'Adresse':          # adresse précise : non conservée
            c[f'{niveau}.vue:data[{d["label"]}]'] = d['valore']
    if isinstance(services, dict):
        groupe = services.get('group') or []
        groupe = list(groupe.values()) if isinstance(groupe, dict) else groupe
        c[f'{niveau}.vue:services.group[nome-macro]'] = [x.get('nome-macro') for x in groupe if isinstance(x, dict)]
        pieces = services.get('rooms') or []
        pieces = list(pieces.values()) if isinstance(pieces, dict) else pieces
        c[f'{niveau}.vue:services.rooms[nome-macro]'] = [x.get('nome-macro') for x in pieces if isinstance(x, dict)]
    return _nettoyer(c)


def tecnocasa_carte(noeud):
    j = json_attribut(noeud, ':estate')
    images = [(x.get('url') or {}).get('gallery_media') for x in (j.get('images') or []) if isinstance(x, dict)]
    return _tecnocasa(j, 'carte'), [u for u in images if u]


def tecnocasa_fiche(s):
    el = s.xpath('//estate-show-v2')
    if not el:
        raise AnnonceIndisponible('page sans estate-show-v2 (annonce expirée)')
    j = json_attribut(el[0], ':estate')
    return _tecnocasa(j, 'fiche'), []        # pas d'images dans :estate de la fiche (elles sont sur la carte)


# =========================================================================== Menzili
def menzili_id_depuis_url(url):
    m = re.search(r'-([a-z0-9]{20,})/?$', url or '')
    return m.group(1) if m else None


def menzili_carte(a):
    lien = a.css('a[href^="/annonces/"]::attr(href)').get()
    badge = a.css('a span')
    c = {
        'carte.html:href': lien,
        'carte.html:badge_photo': texte_normalise(badge[0]) if badge else None,
        'carte.html:span.type': texte_normalise(a.css('span.truncate.font-bold')[:1] or None),
        'carte.html:h3': texte_normalise(a.css('h3')),
        'carte.html:localisation': texte_normalise(a.css('span.truncate.text-\\[13px\\]')[:1] or None),
    }
    # Cellules « LIBELLÉ / valeur » (PRIX DE VENTE, AU M², SURFACE, PIÈCES, SDB)
    for d in a.css('div'):
        enfants = d.xpath('./div')
        if len(enfants) == 2 and not enfants[0].xpath('./div'):
            lab, val = texte_normalise(enfants[0]), texte_normalise(enfants[1])
            if lab and lab.isupper() and val:
                c[f'carte.html:cellule[{lab}]'] = val
    return _nettoyer(c), lien


def menzili_fiche(s):
    c = {'fiche.html:h1': texte_normalise(s.css('h1'))}
    images = []
    for j in blocs_jsonld(s):
        if j.get('@type') == 'Product':
            images = j.get('image') or []
            for p in j.get('additionalProperty') or []:
                c[f'fiche.jsonld:additionalProperty[{p["name"]}]'] = p['value']
            aplatir(j, 'fiche.jsonld:', c, ignorer=('@context', 'image', 'brand', 'url', 'additionalProperty'))
        elif j.get('@type') == 'BreadcrumbList':
            c['fiche.jsonld:BreadcrumbList[noms]'] = [x['name'] for x in j['itemListElement']]
    bloc = s.xpath('//h2[normalize-space(text())="Caractéristiques"]/..')
    if bloc:
        for d in bloc[0].css('div.flex.items-baseline'):
            parts = d.xpath('./div')
            if len(parts) == 2:
                c[f'fiche.html:Caractéristiques[{texte_normalise(parts[0])}]'] = texte_normalise(parts[1])
    eq = s.xpath('//*[contains(normalize-space(text()),"quipements")]/following-sibling::*[1]')
    if eq:
        c['fiche.html:Équipements'] = [t.strip() for t in eq[0].css('::text').getall() if t.strip()]
    corps = texte_normalise(s.css('main')) or ''
    m = re.search(r'Prix de vente (.+?DT) (.+?DT le m²)', corps)
    if m:
        c['fiche.html:Prix de vente'] = m.group(1)
        c['fiche.html:prix au m²'] = m.group(2)
    elif 'Prix sur demande' in corps:
        c['fiche.html:Prix de vente'] = 'Prix sur demande'
    m = re.search(r'Description (.*?) Caractéristiques', corps)
    if m:
        c['fiche.html:Description'] = m.group(1)
    m = re.search(r'"lat":([-\d.]+),"lng":([-\d.]+)', s.get().replace('\\"', '"'))
    if m:
        c['fiche.next:lat'], c['fiche.next:lng'] = m.group(1), m.group(2)
    return _nettoyer(c), images


# =========================================================================== affare.tn
AFFARE_IGNORER = ('images', 'image', 'imagesCount', 'active', 'etat', 'categorie_id', 'region_id', 'insertedVia',
                  'versionApp', 'similarAnnonces', 'boutique_id', 'slogan')


def _affare(a, niveau):
    a = dict(a)
    params = a.pop('params', []) or []
    c = {f'{niveau}.next:annonce.boutique(présence)': bool(a.get('boutique')) if niveau == 'fiche' else None,
         f'{niveau}.next:annonce.slogan': a.get('slogan')}
    aplatir(sans_donnees_personnelles(a), f'{niveau}.next:annonce', c, ignorer=AFFARE_IGNORER)
    for p in params:
        c[f'{niveau}.next:params[{p["slogan"]}]'] = p['valeur']
    return _nettoyer(c)


def affare_carte(a):
    return _affare(a, 'carte'), ([a['image']] if a.get('image') else [])


def affare_fiche(s):
    a = next_data(s)['props']['pageProps']['ox']['annonce']
    return _affare(a, 'fiche'), [x.get('image') for x in (a.get('images') or []) if isinstance(x, dict)]


# =========================================================================== Pages de liste
def cartes_de_la_liste(source, s):
    """Renvoie [(id_annonce, url_fiche, champs_carte, images), ...] dans l'ordre d'affichage."""
    res = []
    if source == 'mubawab':
        for b in s.css('div.listingBox'):
            if b.attrib.get('linkref'):
                champs, lien = mubawab_carte(b)
                res.append((champs.get('carte.html:input.adId') or mubawab_id_depuis_url(lien), lien, champs, []))
    elif source == 'tayara':
        nd = next_data(s) or {}
        hits = (((nd.get('props') or {}).get('pageProps') or {}).get('searchedListingsAction') or {}).get('newHits') or []
        for h in hits:
            champs, images = tayara_carte(h)
            res.append((h['id'], f"https://www.tayara.tn/item/{h['id']}/", champs, images))
    elif source == 'tecnocasa':
        for e in s.xpath('//estate-card'):
            champs, images = tecnocasa_carte(e)
            res.append((str(champs.get('carte.vue:id')), champs.get('carte.vue:detail_url'), champs, images))
    elif source == 'menzili':
        for a in s.css('article'):
            if a.css('a[href^="/annonces/"]'):
                champs, lien = menzili_carte(a)
                res.append((menzili_id_depuis_url(lien), 'https://www.menzili.tn' + lien, champs, []))
    elif source == 'affare':
        nd = next_data(s) or {}
        # Au-delà de la dernière page (?o=N), « listeAnnonces » disparaît : liste vide, fin de pagination.
        annonces = ((((nd.get('props') or {}).get('pageProps') or {}).get('ox') or {}).get('annonces') or {}).get('listeAnnonces') or []
        for a in annonces:
            champs, images = affare_carte(a)
            res.append((str(a['id']), 'https://www.affare.tn/annonce/' + a['slogan'], champs, images))
    return res


def extraire_fiche(source, s, url=None):
    """Renvoie (id_annonce, champs_fiche, images). L'URL sert à lire l'identifiant quand la page ne le sert pas."""
    if source == 'mubawab':
        champs, images = mubawab_fiche(s)
        ident = mubawab_id_depuis_url(url)
    elif source == 'tayara':
        champs, images = tayara_fiche(s)
        ident = champs.get('fiche.next:adDetails.id')
    elif source == 'tecnocasa':
        champs, images = tecnocasa_fiche(s)
        ident = champs.get('fiche.vue:id')
    elif source == 'menzili':
        champs, images = menzili_fiche(s)
        ident = champs.get('fiche.jsonld:sku')
    else:
        champs, images = affare_fiche(s)
        ident = champs.get('fiche.next:annonce.id')
    return (str(ident) if ident is not None else None), champs, images


def compteur_annonces(source, s):
    """Nombre total d'annonces que le site annonce pour la recherche (ESTIMATION du site, non vérifiée), ou None."""
    texte = ' '.join(s.css('body ::text').getall())
    try:
        if source in ('mubawab', 'menzili', 'tecnocasa'):
            motif = {'mubawab': r'(\d[\d\s]*)\s*résultats', 'menzili': r'(\d[\d\s]*)\s*annonces',
                     'tecnocasa': r'(\d[\d\s]*)\s*(?:biens|annonces|résultats)'}[source]
            m = re.search(motif, texte)
            return int(re.sub(r'\s', '', m.group(1))) if m else None
        nd = next_data(s) or {}
        pp = (nd.get('props') or {}).get('pageProps') or {}
        if source == 'tayara':
            return (pp.get('searchedListingsAction') or {}).get('totalHitsCount')
        if source == 'affare':
            return ((pp.get('ox') or {}).get('annonces') or {}).get('tout')
    except (ValueError, AttributeError):
        return None
    return None
