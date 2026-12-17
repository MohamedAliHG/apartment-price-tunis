"""Assemblage des enregistrements bruts (schéma de collecte v0.2) à partir du cache de l'échantillon.

Un enregistrement réunit la carte de liste (si l'annonce y a été vue) et la fiche détaillée :
    source, id_annonce, url, collecte{...}, champs{provenance: valeur}, variantes{concept: ...}, images[]
Les contrôles vente / appartement / Grand Tunis sont ajoutés ensuite par controles.py.
"""
import json
from chemins import RACINE
from immo.commun import charger_html
from immo.enregistrement import VERSION_SCHEMA, assembler   # noqa: F401 (VERSION_SCHEMA réexporté)
from immo.extraction import cartes_de_la_liste, extraire_fiche

# Critères de recherche interrogés, par source (ce que la page de liste est censée contenir).
RECHERCHE = {
    'mubawab': {'transaction': 'vente', 'type': 'appartement'},
    'tayara': {'transaction': None, 'type': 'appartement'},      # la catégorie Tayara mélange vente et location
    'tecnocasa': {'transaction': 'vente', 'type': 'appartement'},
    'menzili': {'transaction': 'vente', 'type': 'appartement'},
    'affare': {'transaction': 'vente', 'type': 'appartement'},
}


def index_des_cartes(manifeste='cache/listes.json'):
    """{(source, id): infos de découverte + champs de la carte} pour les pages de liste d'un manifeste."""
    index = {}
    for page in json.loads((RACINE / manifeste).read_text(encoding='utf-8')):
        if page.get('statut_http') != 200:
            continue
        cartes = cartes_de_la_liste(page['source'], charger_html(RACINE / page['fichier']))
        for position, (ident, url, champs, images) in enumerate(cartes, start=1):
            index.setdefault((page['source'], ident), {
                'url_liste': page['url'], 'zone_recherche': page['zone'], 'page_liste': page['page'],
                'position_liste': position, 'date_liste': page['date_telechargement'],
                'url_fiche': url, 'champs': champs, 'images': images,
                'recherche': page.get('recherche'), 'strate': page.get('strate')})
    return index


def construire(fiche, cartes):
    source = fiche['source']
    ident, champs_fiche, images_fiche = extraire_fiche(source, charger_html(RACINE / fiche['fichier']), fiche['url'])
    carte = cartes.get((source, ident)) or {}
    collecte = {
        'date_collecte_fiche': fiche['date_telechargement'],
        'statut_http': fiche['statut_http'],
        'date_collecte_liste': carte.get('date_liste'),
        'url_liste': carte.get('url_liste'),
        'zone_recherche': carte.get('zone_recherche'),
        'page_liste': carte.get('page_liste'),
        'position_liste': carte.get('position_liste'),
        'recherche': carte.get('recherche') or RECHERCHE[source],
        'strate': carte.get('strate'),
    }
    return assembler(source, ident, fiche.get('url_finale') or fiche['url'], carte.get('champs'), champs_fiche,
                     images_fiche or carte.get('images'), collecte)


def enregistrements_echantillon():
    cartes = index_des_cartes()
    fiches = json.loads((RACINE / 'cache/fiches.json').read_text(encoding='utf-8'))
    return [construire(f, cartes) for f in fiches], cartes
