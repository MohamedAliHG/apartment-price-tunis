"""Collecte pilote : test des contrôles de périmètre sur un nouvel échantillon, distinct des 67 annonces de mise au point.

Phases (depuis la racine du projet) :
    .venv/bin/python exploration/pilote.py listes     # 1. télécharge les pages de liste (strates périmètre + témoins)
    .venv/bin/python exploration/pilote.py fiches     # 2. sélectionne et télécharge les fiches
    .venv/bin/python exploration/pilote.py faits      # 3. affiche les faits SANS les décisions (pour l'étiquetage manuel)
    .venv/bin/python exploration/pilote.py analyser   # 4. contrôles, export daté dans data/raw/, bilan

Deux strates :
  - « perimetre » : pages de recherche du périmètre (celles que la collecte réelle parcourra), pages jamais
    utilisées pour la mise au point ; TOUTES les annonces de la page sont collectées -> bilan non biaisé ;
  - « temoin » : pages choisies pour contenir des cas hors périmètre (autre gouvernorat, location, villa) ;
    quelques annonces tirées au hasard -> test de la capacité d'exclusion.
Les 67 annonces de mise au point (exploration/attendu_echantillon.json) sont exclues.
"""
import hashlib
import json
import logging
import random
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemins import PROJET, RACINE                                    # noqa: E402
from immo.commun import charger_html, next_data                       # noqa: E402
from immo.extraction import AnnonceIndisponible, cartes_de_la_liste, compteur_annonces   # noqa: E402

CACHE = RACINE / 'cache_pilote'
DELAI_S = 2
GRAINE = 2026
USER_AGENT = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'

V, A = 'vente', 'appartement'
# (strate, source, zone, page, url, recherche, nombre d'annonces : 'toutes' ou k tirées au hasard)
PAGES = [
    ('perimetre', 'mubawab', 'ben-arous', 2, 'https://www.mubawab.tn/fr/scrp/ben-arous/ben-arous/appartements-a-vendre:p:2',
     {'transaction': V, 'type': A, 'zone': 'Ben Arous'}, 'toutes'),
    ('perimetre', 'tayara', 'ariana', 2, 'https://www.tayara.tn/listing/c/immobilier/appartements/l/ariana/?page=2',
     {'transaction': None, 'type': A, 'zone': 'Ariana'}, 'toutes'),
    ('perimetre', 'tayara', 'la-manouba', 2, 'https://www.tayara.tn/listing/c/immobilier/appartements/l/la-manouba/?page=2',
     {'transaction': None, 'type': A, 'zone': 'Manouba'}, 'toutes'),
    ('perimetre', 'tecnocasa', 'grand-tunis', 3, 'https://www.tecnocasa.tn/vendre/appartement/nord-est-ne/grand-tunis.html/pag-3',
     {'transaction': V, 'type': A, 'zone': 'Grand Tunis'}, 'toutes'),
    ('perimetre', 'menzili', 'tunis', 3, 'https://www.menzili.tn/vente/appartement/tunis?page=3',
     {'transaction': V, 'type': A, 'zone': 'Tunis'}, 'toutes'),
    ('perimetre', 'affare', 'ariana', 2, 'https://www.affare.tn/petites-annonces/ariana/vente-appartement?o=2',
     {'transaction': V, 'type': A, 'zone': 'Ariana'}, 'toutes'),
    # Témoins hors périmètre
    ('temoin', 'mubawab', 'hammamet', 1, 'https://www.mubawab.tn/fr/st/hammamet/appartements-a-vendre',
     {'transaction': V, 'type': A, 'zone': 'Hammamet (hors Grand Tunis)'}, 3),
    ('temoin', 'mubawab', 'tunis-location', 1, 'https://www.mubawab.tn/fr/st/tunis/appartements-a-louer',
     {'transaction': 'location', 'type': A, 'zone': 'Tunis'}, 3),
    ('temoin', 'tayara', 'nabeul', 1, 'https://www.tayara.tn/listing/c/immobilier/appartements/l/nabeul/',
     {'transaction': None, 'type': A, 'zone': 'Nabeul (hors Grand Tunis)'}, 3),
    ('temoin', 'tayara', 'tunis-maisons', 1, 'https://www.tayara.tn/listing/c/immobilier/maisons-et-villas/l/tunis/',
     {'transaction': None, 'type': 'maison/villa', 'zone': 'Tunis'}, 3),
    ('temoin', 'tecnocasa', 'grand-tunis-location', 1, 'https://www.tecnocasa.tn/louer/appartement/nord-est-ne/grand-tunis.html',
     {'transaction': 'location', 'type': A, 'zone': 'Grand Tunis'}, 3),
    ('temoin', 'tecnocasa', 'sousse', 1, 'https://www.tecnocasa.tn/vendre/appartement/centre-est-ce/sousse.html',
     {'transaction': V, 'type': A, 'zone': 'Sousse (hors Grand Tunis)'}, 3),
    ('temoin', 'menzili', 'tunis-location', 1, 'https://www.menzili.tn/location/appartement/tunis',
     {'transaction': 'location', 'type': A, 'zone': 'Tunis'}, 3),
    ('temoin', 'menzili', 'sousse', 1, 'https://www.menzili.tn/vente/appartement/sousse',
     {'transaction': V, 'type': A, 'zone': 'Sousse (hors Grand Tunis)'}, 2),
    ('temoin', 'menzili', 'tunis-villa', 1, 'https://www.menzili.tn/vente/villa/tunis',
     {'transaction': V, 'type': 'villa', 'zone': 'Tunis'}, 2),
    ('temoin', 'affare', 'sousse', 1, 'https://www.affare.tn/petites-annonces/sousse/vente-appartement',
     {'transaction': V, 'type': A, 'zone': 'Sousse (hors Grand Tunis)'}, 3),
    ('temoin', 'affare', 'tunis-location', 1, 'https://www.affare.tn/petites-annonces/tunis/location-appartement',
     {'transaction': 'location', 'type': A, 'zone': 'Tunis'}, 3),
    ('temoin', 'affare', 'tunis-maison', 1, 'https://www.affare.tn/petites-annonces/tunis/vente-maison',
     {'transaction': V, 'type': 'maison', 'zone': 'Tunis'}, 2),
]

journal = logging.getLogger('pilote')


def configurer_journal():
    (RACINE / 'resultats').mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.FileHandler(RACINE / 'resultats/pilote_journal.log', encoding='utf-8'),
                                  logging.StreamHandler()])


def telecharger(url, chemin):
    """Télécharge une page ; renvoie (statut, url_finale). Les erreurs sont journalisées, jamais bloquantes."""
    try:
        rep = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': USER_AGENT}), timeout=60)
        chemin.write_bytes(rep.read())
        return rep.status, rep.geturl()
    except urllib.error.HTTPError as e:
        journal.warning('HTTP %s %s', e.code, url)
        return e.code, url
    except Exception as e:                                   # noqa: BLE001
        journal.error('échec %s : %s', url, e)
        return str(e), url
    finally:
        time.sleep(DELAI_S)


def maintenant():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def compteur_site(source, sel):
    """Compteur affiché par le site (ESTIMATION) : voir immo.extraction.compteur_annonces."""
    return compteur_annonces(source, sel)


def phase_listes():
    (CACHE / 'listes').mkdir(parents=True, exist_ok=True)
    manifeste = []
    for strate, source, zone, page, url, recherche, nombre in PAGES:
        fichier = f'cache_pilote/listes/{source}__{zone}__p{page}.html'
        statut, finale = telecharger(url, RACINE / fichier)
        entree = {'strate': strate, 'source': source, 'zone': zone, 'page': page, 'url': url, 'url_finale': finale,
                  'recherche': recherche, 'nombre': nombre, 'fichier': fichier, 'statut_http': statut,
                  'date_telechargement': maintenant()}
        if statut == 200:
            sel = charger_html(RACINE / fichier)
            entree['cartes_sur_la_page'] = len(cartes_de_la_liste(source, sel))
            entree['compteur_site'] = compteur_site(source, sel)
        journal.info('liste %s %s %s p%s -> %s, %s cartes, compteur site %s', strate, source, zone, page, statut,
                     entree.get('cartes_sur_la_page'), entree.get('compteur_site'))
        manifeste.append(entree)
    (CACHE / 'listes.json').write_text(json.dumps(manifeste, ensure_ascii=False, indent=1), encoding='utf-8')


def ids_mise_au_point():
    return set(json.loads((RACINE / 'attendu_echantillon.json').read_text(encoding='utf-8'))['etiquettes'])


def phase_fiches():
    exclus = ids_mise_au_point()
    vus = set()
    hasard = random.Random(GRAINE)
    selection = []
    for page in json.loads((CACHE / 'listes.json').read_text(encoding='utf-8')):
        if page['statut_http'] != 200:
            continue
        cartes = [(i, u) for i, u, _, _ in cartes_de_la_liste(page['source'], charger_html(RACINE / page['fichier']))
                  if i and (page['source'], i) not in vus and i not in exclus]
        retires = page.get('cartes_sur_la_page', 0) - len(cartes)
        choisies = cartes if page['nombre'] == 'toutes' else hasard.sample(cartes, min(page['nombre'], len(cartes)))
        for i, u in choisies:
            vus.add((page['source'], i))
            selection.append({'strate': page['strate'], 'source': page['source'], 'id_carte': i, 'url': u, 'zone': page['zone']})
        journal.info('sélection %s %s %s : %s fiches (%s cartes exclues : mise au point ou doublon)',
                     page['strate'], page['source'], page['zone'], len(choisies), retires)
    manifeste = []
    for s in selection:
        (CACHE / 'fiches' / s['source']).mkdir(parents=True, exist_ok=True)
        fichier = f"cache_pilote/fiches/{s['source']}/{hashlib.md5(s['url'].encode()).hexdigest()[:10]}.html"
        if not (RACINE / fichier).exists():
            statut, finale = telecharger(s['url'], RACINE / fichier)
        else:
            statut, finale = 200, s['url']
        manifeste.append({**s, 'fichier': fichier, 'statut_http': statut, 'url_finale': finale, 'date_telechargement': maintenant()})
    (CACHE / 'fiches.json').write_text(json.dumps(manifeste, ensure_ascii=False, indent=1), encoding='utf-8')
    journal.info('fiches : %s', Counter((m['source'], m['statut_http']) for m in manifeste))


def enregistrements():
    from enregistrement import construire, index_des_cartes
    cartes = index_des_cartes('cache_pilote/listes.json')
    recs, erreurs = [], []
    for f in json.loads((CACHE / 'fiches.json').read_text(encoding='utf-8')):
        if f['statut_http'] != 200:
            erreurs.append({**f, 'erreur': f'HTTP {f["statut_http"]}'})
            continue
        try:
            r = construire(f, cartes)
            r['collecte']['strate'] = f['strate']
            recs.append(r)
        except AnnonceIndisponible as e:
            erreurs.append({**f, 'erreur': f'annonce indisponible : {e}'})
            journal.warning('annonce indisponible %s : %s', f['url'], e)
        except Exception as e:                               # noqa: BLE001
            erreurs.append({**f, 'erreur': f'extraction : {e!r}'})
            journal.error('extraction %s : %r', f['url'], e)
    return recs, erreurs


def _v(r, c):
    e = r['variantes'].get(c)
    return e['valeurs'][e['principal']] if e else None


def phase_faits():
    """Faits bruts pour l'étiquetage manuel : AUCUNE décision des règles n'est affichée."""
    recs, erreurs = enregistrements()
    for r in recs:
        d = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(_v(r, 'description') or '')))[:130]
        print(f"{r['collecte']['strate'][:4]}|{r['source'][:4]}|{r['id_annonce']}|T={str(_v(r, 'titre'))[:75]}|tr={_v(r, 'transaction')}"
              f"|ty={_v(r, 'type_bien')}|g={_v(r, 'gouvernorat')}|reg={_v(r, 'region_site')}|d={_v(r, 'delegation_ou_ville')}"
              f"|q={_v(r, 'quartier')}|loc={_v(r, 'localisation_affichee')}|p={_v(r, 'prix')}|D={d}")
    for e in erreurs:
        print('ERREUR', e['source'], e['url'], e['erreur'])


CRITERES = ('vente', 'appartement', 'grand_tunis')


def decision_attendue(a):
    s = tuple(a[c] for c in CRITERES)
    return 'exclure' if 'non' in s else 'retenir' if s == ('oui',) * 3 else 'a_verifier'


def motifs(r):
    """Motif principal d'une exclusion ou d'un renvoi : critère(s) concerné(s) + indices qui vont contre."""
    c = r['controles']
    res = []
    for k in CRITERES:
        if c[k]['statut'] != 'oui':
            contre = [i for i in c[k]['indices'] if i['sens'] in ('-', '?')]
            detail = '; '.join(f"{i['regle']} {i['detail']}" for i in contre) or 'aucun indice exploitable'
            res.append(f"{k}={c[k]['statut']} ({detail})")
    return res


def exporter(recs, erreurs):
    """Un fichier JSONL daté par source dans data/raw/<source>/, avec son résumé _meta.json."""
    from immo.controles import VERSION_REGLES
    from immo.enregistrement import VERSION_SCHEMA
    from immo.extraction import VERSION_EXTRACTEUR
    horodatage = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    listes = json.loads((CACHE / 'listes.json').read_text(encoding='utf-8'))
    chemins = {}
    for source in sorted({r['source'] for r in recs}):
        dossier = PROJET / 'data/raw' / source
        dossier.mkdir(parents=True, exist_ok=True)
        lot = [r for r in recs if r['source'] == source]
        chemin = dossier / f'{source}_pilote_{horodatage}.jsonl'
        with open(chemin, 'w', encoding='utf-8') as f:
            for r in lot:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        meta = {
            'source': source, 'type_collecte': 'pilote', 'horodatage_export': horodatage,
            'version_schema': VERSION_SCHEMA, 'version_extracteur': VERSION_EXTRACTEUR, 'version_regles': VERSION_REGLES,
            'parametres': {'delai_s': DELAI_S, 'graine_temoins': GRAINE, 'exclusion': '67 annonces de mise au point',
                           'pagination_mubawab': 'autorisée par le groupe (:p:N)'},
            'pages_de_liste': [{k: p.get(k) for k in ('strate', 'zone', 'page', 'url', 'statut_http', 'cartes_sur_la_page',
                                                      'compteur_site', 'nombre', 'date_telechargement')}
                               for p in listes if p['source'] == source],
            'fiches_exportees': len(lot),
            'erreurs': [{k: e.get(k) for k in ('url', 'erreur')} for e in erreurs if e['source'] == source],
            'decisions': dict(Counter(r['controles']['decision'] for r in lot)),
        }
        (dossier / f'{source}_pilote_{horodatage}_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
        chemins[source] = str(chemin.relative_to(PROJET))
    return chemins


def phase_analyser(exporter_brut=True):
    from immo.controles import VERSION_REGLES, controler
    recs, erreurs = enregistrements()
    recs = [controler(r) for r in recs]
    attendu = json.loads((RACINE / 'attendu_pilote.json').read_text(encoding='utf-8'))['etiquettes']
    manquants = [r['id_annonce'] for r in recs if r['id_annonce'] not in attendu]
    if manquants:
        sys.exit(f'Étiquettes manquantes : {manquants}')
    chemins = exporter(recs, erreurs) if exporter_brut else {}
    listes = json.loads((CACHE / 'listes.json').read_text(encoding='utf-8'))

    bilan = defaultdict(lambda: defaultdict(Counter))   # bilan[strate][source][clé]
    comparaison = defaultdict(lambda: defaultdict(Counter))
    ecarts, lignes = [], []
    for r in recs:
        st, src, c = r['collecte']['strate'], r['source'], r['controles']
        a = attendu[r['id_annonce']]
        b = bilan[st][src]
        b['collectees'] += 1
        b[c['decision']] += 1
        b[f"prix_{c['qualite_prix']['statut']}"] += 1
        b['utilisable_modele'] += c['utilisable_modele']
        for k in CRITERES:
            res = 'correct' if c[k]['statut'] == a[k] else 'renvoye_a_verifier' if c[k]['statut'] == 'a_verifier' else 'erreur'
            comparaison[st][f'{src}/{k}'][res] += 1
            if res != 'correct':
                ecarts.append({'strate': st, 'source': src, 'id': r['id_annonce'], 'critere': k, 'regle': c[k]['statut'],
                               'attendu': a[k], 'classe': res, 'titre': _v(r, 'titre'), 'motifs': motifs(r), 'note': a.get('note')})
        da = decision_attendue(a)
        comparaison[st][f'{src}/decision'][('correct' if c['decision'] == da else 'renvoye_a_verifier'
                                            if c['decision'] == 'a_verifier' else 'erreur')] += 1
        obs, att = c['grand_tunis']['conflit_gouvernorat'], a['conflit_gouvernorat']
        comparaison[st][f'{src}/conflit_gouvernorat']['vrai_positif' if obs and att else 'faux_positif' if obs
                                                       else 'faux_negatif' if att else 'vrai_negatif'] += 1
        if obs != att:
            ecarts.append({'strate': st, 'source': src, 'id': r['id_annonce'], 'critere': 'conflit_gouvernorat', 'regle': obs,
                           'attendu': att, 'classe': 'erreur', 'titre': _v(r, 'titre'),
                           'motifs': [i['detail'] for i in c['grand_tunis']['indices']], 'note': a.get('note')})
        lignes.append({'strate': st, 'source': src, 'id': r['id_annonce'], 'titre': _v(r, 'titre'), 'prix': _v(r, 'prix'),
                       'decision': c['decision'], 'attendu': da, 'qualite_prix': c['qualite_prix']['statut'],
                       'motifs': motifs(r), 'motifs_prix': c['qualite_prix']['motifs']})
    res = {'version_regles': VERSION_REGLES, 'exports': chemins, 'erreurs_collecte': erreurs,
           'bilan': {st: {s: dict(v) for s, v in d.items()} for st, d in bilan.items()},
           'comparaison': {st: {k: dict(v) for k, v in d.items()} for st, d in comparaison.items()},
           'ecarts': ecarts, 'decisions': lignes,
           'compteurs_sites': [{k: p.get(k) for k in ('strate', 'source', 'zone', 'page', 'url', 'compteur_site', 'cartes_sur_la_page')}
                               for p in listes]}
    (RACINE / f'resultats/pilote_bilan_v{VERSION_REGLES}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    ecrire_bilan(res)
    for st in ('perimetre', 'temoin'):
        for s, v in sorted(res['bilan'].get(st, {}).items()):
            print(st, s, v)
    print('écarts :', len(ecarts), Counter((e['strate'], e['critere'], e['classe']) for e in ecarts))


def ecrire_bilan(res):
    L = [f"# Collecte pilote — bilan mesuré (règles v{res['version_regles']})", '',
         'Généré par `exploration/pilote.py analyser`. Données brutes exportées :', '']
    L += [f'- `{c}`' for c in res['exports'].values()] or ['- aucune (règles réappliquées aux données brutes déjà exportées, option `--sans-export`)']
    for st, titre in (('perimetre', 'Strate « périmètre » (pages de recherche du périmètre, toutes les annonces de la page)'),
                      ('temoin', 'Strate « témoins » (pages choisies pour contenir des cas hors périmètre)')):
        L += ['', f'## {titre}', '', '| Source | Collectées | Retenues | Exclues | À vérifier | Prix exploitable | Prix à vérifier | Prix absent | Utilisables pour le modèle |',
              '|---|---|---|---|---|---|---|---|---|']
        for s, v in sorted(res['bilan'].get(st, {}).items()):
            L.append(f"| {s} | {v.get('collectees', 0)} | {v.get('retenir', 0)} | {v.get('exclure', 0)} | {v.get('a_verifier', 0)} | "
                     f"{v.get('prix_exploitable', 0)} | {v.get('prix_a_verifier', 0)} | {v.get('prix_absent', 0)} | {v.get('utilisable_modele', 0)} |")
        L += ['', '**Comparaison avec l\'étiquetage manuel**', '', '| Source / critère | Correct | Renvoyé à vérifier | Erreur |', '|---|---|---|---|']
        for k, v in sorted(res['comparaison'].get(st, {}).items()):
            if 'conflit' in k:
                continue
            L.append(f"| {k} | {v.get('correct', 0)} | {v.get('renvoye_a_verifier', 0)} | {v.get('erreur', 0)} |")
        L += ['', '| Source | Conflit de gouvernorat : VP / FP / FN / VN |', '|---|---|']
        for k, v in sorted(res['comparaison'].get(st, {}).items()):
            if 'conflit' in k:
                L.append(f"| {k.split('/')[0]} | {v.get('vrai_positif', 0)} / {v.get('faux_positif', 0)} / {v.get('faux_negatif', 0)} / {v.get('vrai_negatif', 0)} |")
    L += ['', '## Écarts avec l\'étiquetage manuel', '']
    for e in res['ecarts'] or []:
        L.append(f"- [{e['strate']}] **{e['source']} {e['id']}** « {str(e['titre'])[:70]} » — {e['critere']} : règle `{e['regle']}`, "
                 f"attendu `{e['attendu']}` ({e['classe']}). Motifs : {' | '.join(e['motifs'])}. Note : {e.get('note') or '—'}")
    if not res['ecarts']:
        L.append('Aucun.')
    L += ['', '## Décisions annonce par annonce (motifs)', '', '| Strate | Source | Id | Titre | Prix | Décision | Attendu | Qualité du prix | Motifs |', '|---|---|---|---|---|---|---|---|---|']
    for d in res['decisions']:
        L.append(f"| {d['strate']} | {d['source']} | {d['id']} | {str(d['titre'])[:50].replace('|', '/')} | {d['prix']} | {d['decision']} | {d['attendu']} | "
                 f"{d['qualite_prix']} | {' ; '.join(d['motifs'] + d['motifs_prix']).replace('|', '/')[:220]} |")
    L += ['', '## Compteurs affichés par les sites (estimations, non mesurées)', '',
          '| Strate | Source | Zone | Page | Total annoncé par le site | Cartes sur la page |', '|---|---|---|---|---|---|']
    L += [f"| {p['strate']} | {p['source']} | {p['zone']} | {p['page']} | {p['compteur_site']} | {p['cartes_sur_la_page']} |" for p in res['compteurs_sites']]
    if res['erreurs_collecte']:
        L += ['', '## Erreurs de collecte', ''] + [f"- {e['source']} {e['url']} : {e['erreur']}" for e in res['erreurs_collecte']]
    (RACINE / f"resultats/pilote_bilan_v{res['version_regles']}.md").write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    configurer_journal()
    phase = sys.argv[1] if len(sys.argv) > 1 else ''
    if phase == 'analyser':
        phase_analyser(exporter_brut='--sans-export' not in sys.argv)
    else:
        {'listes': phase_listes, 'fiches': phase_fiches, 'faits': phase_faits}.get(phase, lambda: print(__doc__))()
