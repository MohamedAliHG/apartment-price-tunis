"""Bilan d'une exécution de collecte : vérification des exports et des journaux, couverture par recherche.

Depuis la racine du projet :
    .venv/bin/python -m collecte.bilan                     # dernière collecte complète
    .venv/bin/python -m collecte.bilan --horodatage 20261217-092439
    .venv/bin/python -m collecte.bilan --mode essai

Sorties : <dossier>/bilan_collecte_<mode>_<horodatage>.md et .json. Lecture seule : aucun export n'est modifié.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from collecte.config import PROJET, charger_config
from collecte.lancer import SOURCES
from immo.commun import _RE_TEL, est_texte_libre, est_url, masquer_url

CLES_PERSO = re.compile(r'"(phone|phonenumber|numero|numeroWhatsApp|email|login|fullname|avatar|ip|user_id)"\s*:')
SEUIL_COUVERTURE = 0.95


def derniere_execution(dossier, mode):
    metas = sorted(dossier.glob(f'*/*_{mode}_*_meta.json'), key=lambda p: p.name.rsplit('_', 2)[-2])
    if not metas:
        raise SystemExit(f'Aucun résumé {mode} dans {dossier}')
    return metas[-1].name.rsplit('_', 2)[-2]


def verifier_export(chemin, meta):
    """Lit le JSONL : lignes valides, identifiants uniques, versions, champs obligatoires, données personnelles."""
    res = {'fichier': str(chemin.relative_to(PROJET)), 'lignes': 0, 'lignes_invalides': 0, 'ids_dupliques': 0,
           'champs_manquants': Counter(), 'versions': Counter(), 'cles_personnelles': 0, 'telephones_residuels': 0,
           'telephones_dans_url': 0,
           'taille_octets': chemin.stat().st_size if chemin.exists() else 0}
    if not chemin.exists():
        res['absent'] = True
        return res, []
    ids, recs = Counter(), []
    for ligne in chemin.open(encoding='utf-8'):
        res['lignes'] += 1
        try:
            r = json.loads(ligne)
        except json.JSONDecodeError:
            res['lignes_invalides'] += 1
            continue
        ids[r.get('id_annonce')] += 1
        for k in ('source', 'id_annonce', 'url', 'collecte', 'champs', 'variantes', 'controles'):
            if not r.get(k):
                res['champs_manquants'][k] += 1
        res['versions'][(r.get('version_schema'), r['collecte'].get('version_extracteur'), r['controles'].get('version_regles'))] += 1
        if CLES_PERSO.search(json.dumps(r['champs'], ensure_ascii=False)):
            res['cles_personnelles'] += 1
        # même règle et mêmes champs que le masquage T5 (immo.commun) : tout numéro trouvé ici a échappé au masquage
        res['telephones_residuels'] += sum(len(_RE_TEL.findall(v)) for k, v in r['champs'].items()
                                           if isinstance(v, str) and est_texte_libre(k))
        urls = [r.get('url')] + [v for k, v in r['champs'].items() if isinstance(v, str) and est_url(k)]
        res['telephones_dans_url'] += sum(1 for u in urls if masquer_url(u, r.get('id_annonce')) != u)
        recs.append(r)
    res['ids_dupliques'] = sum(n - 1 for n in ids.values() if n > 1)
    res['champs_manquants'] = dict(res['champs_manquants'])
    res['versions'] = {' / '.join(map(str, k)): v for k, v in res['versions'].items()}
    res['coherent_avec_meta'] = res['lignes'] == meta['bilan']['fiches_exportees']
    return res, recs


def analyser_journal(chemin):
    if not chemin.exists():
        return {'absent': True}
    niveaux, messages = Counter(), Counter()
    for ligne in chemin.open(encoding='utf-8', errors='replace'):
        m = re.match(r'\S+ \S+ \[([^\]]+)\] (WARNING|ERROR|CRITICAL): (.*)', ligne)
        if m:
            niveaux[m.group(2)] += 1
            messages[re.sub(r'https?://\S+', '<url>', m.group(3))[:120]] += 1
    return {'niveaux': dict(niveaux), 'messages_frequents': messages.most_common(10)}


def couverture(meta):
    """Couverture par recherche et signalements de couverture partielle."""
    lignes, partielles = [], []
    arrets = {a.split(' : ', 1)[0]: a.split(' : ', 1)[1] for a in meta['arret_pagination']}
    for d in meta['departs']:
        z = d['zone']
        c = meta['couverture_par_recherche'][z]
        pages = [p for p in meta['pages'] if p['zone'] == z]
        cartes = sum(p['cartes'] for p in pages)
        raison = arrets.get(z, 'aucune raison enregistrée (recherche interrompue ?)')
        motifs = []
        if 'limite de' in raison or 'limite d\'annonces' in raison:
            motifs.append(f'arrêt sur une limite : {raison}')
        if 'pagination désactivée' in raison:
            motifs.append('pagination désactivée : page 1 seulement')
        if 'aucune raison' in raison:
            motifs.append(raison)
        if c['compteur_site'] and max(c['annonces_distinctes_vues'], cartes) < SEUIL_COUVERTURE * c['compteur_site']:
            motifs.append(f"cartes vues ({cartes}) et annonces distinctes ({c['annonces_distinctes_vues']}) < {int(SEUIL_COUVERTURE * 100)} % du compteur du site ({c['compteur_site']})")
        err = [e for e in meta['erreurs'] if e['url'].startswith(d['url'])]
        if err:
            motifs.append(f'{len(err)} page(s) de liste en erreur')
        lignes.append({'zone': z, 'pages': len(pages), 'cartes': cartes, 'distinctes_recherche': c['annonces_distinctes_vues'],
                       'compteur_site': c['compteur_site'], 'raison_arret': raison, 'partielle': bool(motifs), 'motifs': motifs})
        if motifs:
            partielles.append({'zone': z, 'motifs': motifs})
    return lignes, partielles


def analyser_source(dossier, source, base):
    """Bilan d'un export <source>/<base>.jsonl et de son résumé <base>_meta.json (None si absent)."""
    chemin_meta = dossier / source / f'{base}_meta.json'
    if not chemin_meta.exists():
        return None, []
    meta = json.loads(chemin_meta.read_text(encoding='utf-8'))
    export, recs = verifier_export(dossier / source / f'{base}.jsonl', meta)
    distinctes = sum(pg['nouvelles_pour_la_source'] for pg in meta['pages'])
    lignes, partielles = couverture(meta)
    b = meta['bilan']
    erreurs_listes = [e for e in meta['erreurs'] if any(e['url'].startswith(d['url']) for d in meta['departs'])]
    erreurs_fiches = len(meta['erreurs']) - len(erreurs_listes)
    non_expliquees = b['fiches_demandees'] - b['fiches_exportees'] - len(meta['annonces_indisponibles']) - erreurs_fiches
    if non_expliquees > 0:
        partielles.append({'zone': '(fiches)', 'motifs': [f'{non_expliquees} fiche(s) demandée(s) jamais reçue(s) '
                                                          f'(exécution interrompue : {meta["raison_fin"]})']})
    return {
        'raison_fin': meta['raison_fin'], 'debut': meta['debut'], 'fin': meta['fin'],
        'complement_de': meta.get('complement_de', []),
        'deja_exportes_ignores': b.get('deja_exportes_ignores', 0),
        'duree_s': meta['stats_scrapy'].get('elapsed_time_seconds'),
        'requetes': meta['stats_scrapy'].get('downloader/request_count'),
        'nouvelles_tentatives': meta['stats_scrapy'].get('retry/count', 0),
        'statuts_http': {k.rsplit('/', 1)[-1]: v for k, v in meta['stats_scrapy'].items()
                         if k.startswith('downloader/response_status_count/')},
        'motifs_nouvelles_tentatives': {k.split('/', 2)[-1]: v for k, v in meta['stats_scrapy'].items()
                                        if k.startswith('retry/reason_count/')},
        'delai_s': meta['parametres'].get('delai_s'),
        'retry_after': {k.split('/', 1)[1]: v for k, v in meta['stats_scrapy'].items() if k.startswith('retry_after/')},
        'refus_robots': meta['stats_scrapy'].get('robotstxt/forbidden', 0),
        'pages_liste': b['pages_liste'], 'cartes_vues': b['cartes_vues'],
        'annonces_distinctes': distinctes, 'doublons_entre_recherches': b['doublons_ignores'],
        'repetitions_meme_recherche': b['repetitions_meme_recherche'],
        'fiches_demandees': b['fiches_demandees'], 'fiches_exportees': b['fiches_exportees'],
        'annonces_indisponibles': len(meta['annonces_indisponibles']),
        'urls_indisponibles': [i['url'] for i in meta['annonces_indisponibles']],
        'motifs_indisponibles': dict(Counter(re.sub(r'\d+', 'N', i['motif'])[:80] for i in meta['annonces_indisponibles'])),
        'erreurs': len(meta['erreurs']), 'erreurs_pages_liste': len(erreurs_listes), 'erreurs_fiches': erreurs_fiches,
        'types_erreurs': dict(Counter(re.sub(r'https?://\S+|\d+', '…', e['erreur'])[:90] for e in meta['erreurs'])),
        'fiches_sans_suite': non_expliquees,
        'decisions': meta['decisions_perimetre'], 'qualite_prix': meta['qualite_prix'],
        'utilisables_modele': sum(1 for r in recs if r['controles']['utilisable_modele']),
        'conflits_gouvernorat': sum(1 for r in recs if r['controles']['grand_tunis']['conflit_gouvernorat']),
        'export': export, 'recherches': lignes, 'couverture_partielle': partielles,
    }, recs


def cumuler(principal, recs_p, complement, recs_c):
    """Exécution principale + complément : fiches exportées sans double compte, couverture lue sur le complément
    (qui a relu toutes les listes)."""
    ids_p = {str(r['id_annonce']) for r in recs_p}
    ids_c = {str(r['id_annonce']) for r in recs_c}
    tous = {str(r['id_annonce']): r for r in recs_p + recs_c}
    exportees = set(ids_p | ids_c)
    indispo = {u for u in principal['urls_indisponibles'] + complement['urls_indisponibles']}
    return {
        'fiches_exportees': len(exportees), 'exportees_principal': len(ids_p), 'exportees_complement': len(ids_c),
        'ids_dans_les_deux_exports': len(ids_p & ids_c),
        'annonces_distinctes': max(complement['annonces_distinctes'], principal['annonces_distinctes']),
        'annonces_indisponibles': len(indispo),
        'erreurs': principal['erreurs'] + complement['erreurs'],
        'decisions': dict(Counter(r['controles']['decision'] for r in tous.values())),
        'qualite_prix': dict(Counter(r['controles']['qualite_prix']['statut'] for r in tous.values())),
        'utilisables_modele': sum(1 for r in tous.values() if r['controles']['utilisable_modele']),
        'conflits_gouvernorat': sum(1 for r in tous.values() if r['controles']['grand_tunis']['conflit_gouvernorat']),
        'couverture_partielle': complement['couverture_partielle'],
        'recherches': complement['recherches'],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', default='complete', choices=['complete', 'essai'])
    p.add_argument('--horodatage', default=None)
    p.add_argument('--complement', default=None, metavar='HORODATAGE',
                   help='horodatage d\'une collecte de complément (<source>_complete-complement_<h>) à cumuler')
    a = p.parse_args()
    conf = charger_config()['collecte']
    dossier = PROJET / conf['dossier_complete' if a.mode == 'complete' else 'dossier_essai']
    h = a.horodatage or derniere_execution(dossier, a.mode)
    journal = analyser_journal(dossier / 'journaux' / f'collecte_{a.mode}_{h}.log')
    res = {'mode': a.mode, 'horodatage': h, 'journal': journal, 'sources': {}}
    if a.complement:
        res['complement'] = a.complement
        res['journal_complement'] = analyser_journal(dossier / 'journaux' / f'collecte_{a.mode}_{a.complement}.log')
    for source in SOURCES:
        r, recs = analyser_source(dossier, source, f'{source}_{a.mode}_{h}')
        if r is None:
            res['sources'][source] = {'absent': True}
            continue
        if a.complement:
            rc, recs_c = analyser_source(dossier, source, f'{source}_{a.mode}-complement_{a.complement}')
            if rc is not None:
                r['complement'] = rc
                r['cumul'] = cumuler(r, recs, rc, recs_c)
        res['sources'][source] = r
    suffixe = f'+complement_{a.complement}' if a.complement else ''
    sortie = dossier / f'bilan_collecte_{a.mode}_{h}{suffixe}'
    Path(f'{sortie}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    ecrire_md(res, Path(f'{sortie}.md'))
    print(f'Bilan écrit : {sortie}.md / .json')


def ecrire_md(res, chemin):
    S = res['sources']
    L = [f"# Bilan de la collecte {res['mode']} {res['horodatage']}", '',
         'Généré par `collecte/bilan.py` à partir des exports, des résumés `_meta.json` et du journal (lecture seule).', '',
         '## Synthèse par source', '',
         '| Source | Fin | Durée | Annonces distinctes découvertes | Fiches exportées | Indisponibles | Erreurs | Retenir | Exclure | À vérifier | Utilisables modèle | Couverture |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for s, r in S.items():
        if r.get('absent'):
            L.append(f'| {s} | **absent** | | | | | | | | | | |'); continue
        if 'cumul' in r:
            c = r['cumul']; d = c['decisions']
            L.append(f"| {s} (principal + complément) | {r['raison_fin']} puis {r['complement']['raison_fin']} | "
                     f"{round(((r['duree_s'] or 0) + (r['complement']['duree_s'] or 0)) / 60)} min | {c['annonces_distinctes']} | "
                     f"{c['fiches_exportees']} | {c['annonces_indisponibles']} | {c['erreurs']} | {d.get('retenir', 0)} | "
                     f"{d.get('exclure', 0)} | {d.get('a_verifier', 0)} | {c['utilisables_modele']} | "
                     f"{'**partielle**' if c['couverture_partielle'] else 'complète'} |")
            continue
        d = r['decisions']
        L.append(f"| {s} | {r['raison_fin']} | {round((r['duree_s'] or 0) / 60)} min | {r['annonces_distinctes']} | {r['fiches_exportees']} | "
                 f"{r['annonces_indisponibles']} | {r['erreurs']} | {d.get('retenir', 0)} | {d.get('exclure', 0)} | {d.get('a_verifier', 0)} | "
                 f"{r['utilisables_modele']} | {'**partielle**' if r['couverture_partielle'] else 'complète'} |")
    L += ['', '## Couverture partielle signalée', '']
    partielles = [(s, x) for s, r in S.items() if not r.get('absent')
                  for x in (r['cumul'] if 'cumul' in r else r)['couverture_partielle']]
    L += [f"- **{s} / {x['zone']}** : {' ; '.join(x['motifs'])}" for s, x in partielles] or ['Aucune.']
    sections = []
    for s, r in S.items():
        if r.get('absent'):
            continue
        sections.append((s, r))
        if 'complement' in r:
            sections.append((f'{s} — complément {res["complement"]}', r['complement']))
    for s, r in sections:
        e = r['export']
        L += ['', f'## {s}', '',
              *([f"- Complément de : {r['complement_de']} ; fiches déjà exportées non redemandées : {r['deja_exportes_ignores']}"]
                if r.get('complement_de') else []),
              f"- Fin : {r['raison_fin']} ({r['debut']} → {r['fin']})",
              f"- Délai entre requêtes : {r['delai_s']} s ; statuts HTTP : {r['statuts_http'] or 'non enregistrés'} ; "
              f"motifs des nouvelles tentatives : {r['motifs_nouvelles_tentatives'] or 'non enregistrés'} ; "
              f"pauses Retry-After : {r['retry_after'] or 'aucune'}",
              f"- Requêtes : {r['requetes']} ; nouvelles tentatives : {r['nouvelles_tentatives']} ; refus robots.txt : {r['refus_robots']}",
              f"- Pages de liste : {r['pages_liste']} ; cartes vues : {r['cartes_vues']} ; doublons entre recherches : {r['doublons_entre_recherches']} ; "
              f"répétitions dans une même recherche : {r['repetitions_meme_recherche']}",
              f"- Fiches demandées : {r['fiches_demandees']} ; exportées : {r['fiches_exportees']} ; indisponibles : {r['annonces_indisponibles']} ; "
              f"erreurs : {r['erreurs']} (pages de liste {r['erreurs_pages_liste']}, fiches {r['erreurs_fiches']}) ; demandées sans suite non expliquées : {r['fiches_sans_suite']}",
              f"- Décisions de périmètre : {r['decisions']} ; qualité du prix : {r['qualite_prix']} ; conflits de gouvernorat : {r['conflits_gouvernorat']}",
              f"- Indisponibles (motifs) : {r['motifs_indisponibles'] or '—'}",
              f"- Erreurs (types) : {r['types_erreurs'] or '—'}",
              f"- **Export** `{e['fichier']}` : {e['lignes']} lignes ({round(e['taille_octets'] / 1e6, 1)} Mo), invalides {e['lignes_invalides']}, "
              f"identifiants dupliqués {e['ids_dupliques']}, champs manquants {e['champs_manquants'] or 'aucun'}, versions {e['versions']}, "
              f"clés personnelles {e['cles_personnelles']}, numéros résiduels dans les textes {e['telephones_residuels']}, "
              f"dans les URL {e['telephones_dans_url']}, "
              f"cohérent avec le résumé : {e.get('coherent_avec_meta')}", '',
              '| Recherche | Pages | Cartes | Distinctes (recherche) | Compteur du site (estimation) | Raison d\'arrêt | Couverture |',
              '|---|---|---|---|---|---|---|']
        L += [f"| {x['zone']} | {x['pages']} | {x['cartes']} | {x['distinctes_recherche']} | {x['compteur_site']} | {x['raison_arret']} | "
              f"{'**partielle**' if x['partielle'] else 'complète'} |" for x in r['recherches']]
    for s, r in S.items():
        if 'cumul' in r:
            c = r['cumul']
            L += ['', f'## {s} — cumul principal + complément', '',
                  f"- Fiches exportées sans double compte : {c['fiches_exportees']} (principal {c['exportees_principal']}, "
                  f"complément {c['exportees_complement']}, identifiants présents dans les deux exports {c['ids_dans_les_deux_exports']})",
                  f"- Annonces distinctes découvertes : {c['annonces_distinctes']} ; indisponibles (URL distinctes) : {c['annonces_indisponibles']} ; erreurs : {c['erreurs']}",
                  f"- Décisions : {c['decisions']} ; qualité du prix : {c['qualite_prix']} ; utilisables modèle : {c['utilisables_modele']} ; "
                  f"conflits de gouvernorat : {c['conflits_gouvernorat']}",
                  '- Couverture des recherches : celle du complément, qui a relu toutes les pages de liste.']
    journaux = [('Journal', res['journal'])] + ([(f"Journal du complément {res['complement']}", res['journal_complement'])]
                                               if res.get('complement') else [])
    for titre, j in journaux:
        L += ['', f'## {titre}', '', f"- Niveaux : {j.get('niveaux')}", '- Messages les plus fréquents :']
        L += [f'  - {n} × {m}' for m, n in j.get('messages_frequents', [])] or ['  - aucun avertissement ni erreur']
    chemin.write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
