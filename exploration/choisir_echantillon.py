"""Tire l'échantillon de fiches à examiner à partir des pages de liste en cache.

Usage (depuis la racine du projet) :
    .venv/bin/python exploration/choisir_echantillon.py            # écrit exploration/echantillon.json
    .venv/bin/python exploration/choisir_echantillon.py --verifier # compare au cache existant

Paramètres de sélection (17/12/2026) :
  - graine aléatoire 7 ; ordre des tirages : Mubawab, Tayara, Tecnocasa, Menzili, affare.tn ;
  - Mubawab   : par page de région (5 pages), 2 annonces /fr/a/ tirées au hasard + la 1re annonce /fr/pa/ ;
  - Tayara    : par gouvernorat (page 1), 3 annonces à prix > 40 000 tirées au hasard + la 1re à prix ≤ 10 000 ;
  - Tecnocasa : une carte sur deux des pages 1 et 2, 12 au plus ;
  - Menzili   : par gouvernorat (page 1), 3 annonces au hasard ;
  - affare.tn : par gouvernorat (page 1), 3 annonces au hasard.
Les seuils de prix Tayara servent seulement à mélanger ventes probables et locations probables.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemins import RACINE                                            # noqa: E402
from immo.commun import charger_html, json_attribut, next_data         # noqa: E402

GRAINE = 7
PAGES = {
    'mubawab': ['tunis-et-banlieue-nord', 'ariana', 'ben-arous', 'la-manouba', 'tunis-ville'],
    'tayara': ['tunis', 'ariana', 'ben-arous', 'la-manouba'],
    'tecnocasa': ['grand-tunis'],
    'menzili': ['tunis', 'ariana', 'ben-arous', 'manouba'],
    'affare': ['tunis', 'ariana', 'ben-arous', 'manouba'],
}


def page(source, zone, numero=1):
    return charger_html(RACINE / 'cache/listes' / f'{source}__{zone}__p{numero}.html')


def tirer():
    random.seed(GRAINE)
    ech = {}
    mub = []
    for zone in PAGES['mubawab']:
        liens = [b.attrib['linkref'] for b in page('mubawab', zone).css('div.listingBox') if b.attrib.get('linkref')]
        a = [l for l in liens if '/fr/a/' in l]
        pa = [l for l in liens if '/fr/pa/' in l]
        mub += random.sample(a, min(2, len(a))) + pa[:1]
    ech['mubawab'] = list(dict.fromkeys(mub))
    tay = []
    for zone in PAGES['tayara']:
        hits = next_data(page('tayara', zone))['props']['pageProps']['searchedListingsAction']['newHits']
        vente = [h for h in hits if h['price'] > 40000]
        loc = [h for h in hits if h['price'] <= 10000]
        tay += [f"https://www.tayara.tn/item/{h['id']}/" for h in random.sample(vente, min(3, len(vente))) + loc[:1]]
    ech['tayara'] = tay
    tec = []
    for numero in (1, 2):
        tec += [json_attribut(e, ':estate')['detail_url'] for e in page('tecnocasa', 'grand-tunis', numero).xpath('//estate-card')][::2]
    ech['tecnocasa'] = tec[:12]
    men = []
    for zone in PAGES['menzili']:
        liens = list(dict.fromkeys(page('menzili', zone).css('article a[href^="/annonces/"]::attr(href)').getall()))
        men += ['https://www.menzili.tn' + l for l in random.sample(liens, min(3, len(liens)))]
    ech['menzili'] = men
    aff = []
    for zone in PAGES['affare']:
        annonces = next_data(page('affare', zone))['props']['pageProps']['ox']['annonces']['listeAnnonces']
        aff += ['https://www.affare.tn/annonce/' + x['slogan'] for x in random.sample(annonces, min(3, len(annonces)))]
    ech['affare'] = aff
    return ech


if __name__ == '__main__':
    ech = tirer()
    if '--verifier' in sys.argv:
        en_cache = {f['url'] for f in json.loads((RACINE / 'cache/fiches.json').read_text(encoding='utf-8'))}
        tirees = {u for urls in ech.values() for u in urls}
        print(f'URL tirées : {len(tirees)} | en cache : {len(en_cache)} | identiques : {tirees == en_cache}')
        if tirees != en_cache:
            print('Différences :', sorted(tirees ^ en_cache))
            sys.exit(1)
    else:
        (RACINE / 'echantillon.json').write_text(json.dumps({'graine': GRAINE, 'urls': ech}, ensure_ascii=False, indent=1), encoding='utf-8')
        print({k: len(v) for k, v in ech.items()})
