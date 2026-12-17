"""Vérifie l'extraction, les variantes et les règles de contrôle sur l'échantillon en cache.

Usage (depuis la racine du projet) :
    .venv/bin/python exploration/verifier.py

Sorties dans exploration/resultats/ :
    echantillon_enregistrements.jsonl   67 enregistrements au format du schéma de collecte v0.2
    verification_controles.md           comparaison règles / étiquetage manuel, conflits, indices de prix
    verification_controles.json         mêmes résultats, lisibles par programme
    inventaire_resume.json              présence de chaque provenance sur les cartes et les fiches
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemins import RACINE                                            # noqa: E402
from enregistrement import enregistrements_echantillon               # noqa: E402
from immo.controles import VERSION_REGLES, controler                  # noqa: E402
from immo.variantes import provenances_non_couvertes, regrouper      # noqa: E402

SORTIE = RACINE / 'resultats'
CRITERES = ('vente', 'appartement', 'grand_tunis')


def comparer(regle, attendu):
    if regle == attendu:
        return 'correct'
    if regle == 'a_verifier':
        return 'renvoye_a_verifier'
    return 'erreur'


def test_detection_conflits(recs):
    """Altère volontairement une valeur dans une copie d'enregistrement et vérifie que le conflit est signalé.

    Nécessaire car l'échantillon réel ne contient presque pas de désaccord entre emplacements
    (cartes et fiches téléchargées le même jour).
    """
    cas = [
        ('mubawab', 'prix', 'carte.html:.priceTag>bdi', '999 000', True),
        ('mubawab', 'equipements', 'carte.html:.adFeature', ['Piscine', 'Vue sur mer'], True),
        ('menzili', 'surface', 'carte.html:cellule[SURFACE]', '177 m²', True),
        ('tecnocasa', 'pieces', 'carte.vue:rooms', '9 pièces', True),
        ('tayara', 'prix', 'carte.next:price', 185, True),
        # Contrôles négatifs : même valeur sous un autre format -> pas de conflit
        ('mubawab', 'prix', 'carte.html:.priceTag>bdi', None, False),          # valeur d'origine inchangée
        ('menzili', 'localisation_affichee', None, None, False),
    ]
    res = []
    for source, concept, provenance, valeur, attendu in cas:
        r = next((x for x in recs if x['source'] == source and concept in x['variantes']
                  and (provenance is None or provenance in x['champs'])), None)
        if r is None:
            res.append({'cas': f'{source}/{concept}', 'resultat': 'non testable (aucun enregistrement)'}); continue
        champs = dict(r['champs'])
        if provenance and valeur is not None:
            champs[provenance] = valeur
        obs = bool(regrouper(source, champs)[concept].get('conflit'))
        res.append({'cas': f'{source}/{concept} : {provenance} = {valeur!r}' if valeur is not None else f'{source}/{concept} : valeurs d\'origine',
                    'conflit_attendu': attendu, 'conflit_detecte': obs, 'resultat': 'ok' if obs == attendu else 'ECHEC'})
    return res


def test_separation_prix(recs):
    """Vérifie que le prix ne décide ni de la transaction ni du périmètre.

    Sur une copie d'une annonce Tayara, on fait varier SEULEMENT le prix, puis SEULEMENT la transaction,
    et on compare les décisions.
    """
    from immo.controles import controler as _controler
    base = next(r for r in recs if r['source'] == 'tayara' and r['controles']['decision'] == 'retenir')

    def variante(prix=None, transaction='inchangee', titre=None, description=None):
        champs = dict(base['champs'])
        if prix is not None:
            champs['fiche.next:adDetails.price'] = champs['carte.next:price'] = prix
        if transaction is None:
            champs.pop('fiche.next:adParams[Type de transaction]', None)
        elif transaction != 'inchangee':
            champs['fiche.next:adParams[Type de transaction]'] = transaction
        if titre is not None:
            champs['fiche.next:adDetails.title'] = champs['carte.next:title'] = titre
        if description is not None:
            champs['fiche.next:adDetails.description'] = champs['carte.next:description'] = description
        r = {**base, 'champs': champs, 'variantes': regrouper('tayara', champs)}
        c = _controler(r)['controles']
        return c['vente']['statut'], c['decision'], c['qualite_prix']['statut'], c['grand_tunis']['statut']

    cas = []
    for prix in (0, 185, 750, 1200, 350000):     # vente déclarée, titre de vente : seul le prix change
        cas.append((f'vente déclarée, prix {prix}', variante(prix=prix), ('oui', 'retenir')))
    neutre = dict(transaction=None, titre='Appartement S+2 Manouba', description='Bel appartement S+2.')
    for prix in (0, 750, 1200):                  # aucun signal de transaction : un prix faible ne fait PAS une location
        cas.append((f'aucun signal de transaction, prix {prix}', variante(prix=prix, **neutre), ('a_verifier', 'a_verifier')))
    cas.append(('location déclarée, prix 350000', variante(prix=350000, transaction='À Louer', titre='Appartement S+2 Manouba',
                                                           description='Bel appartement S+2.'), ('non', 'exclure')))
    res = []
    for nom, (vente, decision, qprix, gt), attendu in cas:
        ok = (vente, decision) == attendu and gt == base['controles']['grand_tunis']['statut']
        res.append({'cas': nom, 'vente': vente, 'decision_perimetre': decision, 'qualite_prix': qprix,
                    'grand_tunis': gt, 'attendu_vente_decision': list(attendu), 'resultat': 'ok' if ok else 'ECHEC'})
    return res


def inventaire(recs, cartes):
    """Présence de chaque provenance : sur toutes les cartes en cache et sur les fiches de l'échantillon."""
    res = defaultdict(lambda: {'cartes': Counter(), 'fiches': Counter(), 'n_cartes': 0, 'n_fiches': 0, 'exemples': {}})
    for (src, _), c in cartes.items():
        res[src]['n_cartes'] += 1
        for k, v in c['champs'].items():
            res[src]['cartes'][k] += 1
            res[src]['exemples'].setdefault(k, v if not isinstance(v, str) else v[:80])
    for r in recs:
        res[r['source']]['n_fiches'] += 1
        for k, v in r['champs'].items():
            if k.startswith('fiche.'):
                res[r['source']]['fiches'][k] += 1
                res[r['source']]['exemples'].setdefault(k, v if not isinstance(v, str) else v[:80])
    return {src: {'cartes_analysees': d['n_cartes'], 'fiches_analysees': d['n_fiches'],
                  'provenances': {k: {'presence': f"{d['cartes'][k] or d['fiches'][k]}/{d['n_cartes'] if k.startswith('carte.') else d['n_fiches']}",
                                      'exemple': d['exemples'][k]}
                                  for k in sorted(set(d['cartes']) | set(d['fiches']))}}
            for src, d in res.items()}


def main():
    SORTIE.mkdir(exist_ok=True)
    recs, cartes = enregistrements_echantillon()
    recs = [controler(r) for r in recs]
    attendu = json.loads((RACINE / 'attendu_echantillon.json').read_text(encoding='utf-8'))['etiquettes']

    with open(SORTIE / f'echantillon_enregistrements_v{VERSION_REGLES}.jsonl', 'w', encoding='utf-8') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    # --- comparaison avec l'étiquetage manuel
    bilan = {c: Counter() for c in CRITERES}
    par_source = defaultdict(lambda: {c: Counter() for c in CRITERES})
    ecarts, conflit_gouv = [], Counter()
    for r in recs:
        a = attendu[r['id_annonce']]
        for c in CRITERES:
            res = comparer(r['controles'][c]['statut'], a[c])
            bilan[c][res] += 1
            par_source[r['source']][c][res] += 1
            if res != 'correct':
                ecarts.append({'source': r['source'], 'id': r['id_annonce'], 'critere': c,
                               'regle': r['controles'][c]['statut'], 'attendu': a[c], 'classe': res,
                               'titre': (r['variantes'].get('titre') or {}).get('valeurs', {}).get(r['variantes']['titre']['principal']) if r['variantes'].get('titre') else None,
                               'indices': r['controles'][c]['indices'], 'note': a.get('note')})
        obs, att = r['controles']['grand_tunis']['conflit_gouvernorat'], a['conflit_gouvernorat']
        conflit_gouv['vrai_positif' if obs and att else 'faux_positif' if obs else 'faux_negatif' if att else 'vrai_negatif'] += 1
        if obs != att:
            ecarts.append({'source': r['source'], 'id': r['id_annonce'], 'critere': 'conflit_gouvernorat', 'regle': obs,
                           'attendu': att, 'classe': 'erreur', 'indices': r['controles']['grand_tunis']['indices'], 'note': a.get('note')})

    # --- conflits entre emplacements et non-couverture
    conflits = Counter()
    exemples_conflits = []
    non_couverts = defaultdict(Counter)
    for r in recs:
        for concept in r['controles']['conflits_emplacements']:
            conflits[(r['source'], concept)] += 1
            e = r['variantes'][concept]
            exemples_conflits.append({'source': r['source'], 'id': r['id_annonce'], 'concept': concept,
                                      'valeurs': {p: (v[:90] + '…' if isinstance(v, str) and len(v) > 90 else v)
                                                  for p, v in e['valeurs'].items()}})
        for p in provenances_non_couvertes(r['source'], r['champs']):
            non_couverts[r['source']][p] += 1

    coh = Counter()
    exemples_coh = []
    for r in recs:
        c = r['controles']['coherence']
        for k in ('chambres_differe_de_n', 'pieces_differe_de_n_plus_1', 'prix_texte_different'):
            if c[k] is not None:
                coh[(k, c[k])] += 1
                if c[k]:
                    exemples_coh.append({'source': r['source'], 'id': r['id_annonce'], 'indice': k, **{x: c[x] for x in ('s_plus_n', 'montants_dt_cites')},
                                         'chambres': (r['variantes'].get('chambres') or {}).get('valeurs'),
                                         'pieces': (r['variantes'].get('pieces') or {}).get('valeurs'),
                                         'prix': r['controles']['qualite_prix']['valeur_principale']})
    resultats = {
        'version_regles': VERSION_REGLES, 'n_fiches': len(recs),
        'test_detection_conflits': test_detection_conflits(recs),
        'coherence': {f'{k}={v}': n for (k, v), n in sorted(coh.items())},
        'exemples_coherence': exemples_coh,
        'bilan': {c: dict(v) for c, v in bilan.items()},
        'par_source': {s: {c: dict(v) for c, v in d.items()} for s, d in par_source.items()},
        'conflit_gouvernorat': dict(conflit_gouv),
        'decisions': dict(Counter((r['source'], r['controles']['decision']) for r in recs).most_common()),
        'ecarts': ecarts,
        'conflits_emplacements': {f'{s}/{c}': n for (s, c), n in sorted(conflits.items())},
        'exemples_conflits': exemples_conflits,
        'indices_prix': [{'source': r['source'], 'id': r['id_annonce'], **r['controles']['qualite_prix']}
                         for r in recs if r['controles']['qualite_prix']['motifs']],
        'test_separation_prix': test_separation_prix(recs),
        'provenances_non_couvertes': {s: dict(c) for s, c in non_couverts.items()},
    }
    resultats['decisions'] = {f'{s}/{d}': n for (s, d), n in Counter((r['source'], r['controles']['decision']) for r in recs).items()}
    (SORTIE / f'verification_controles_v{VERSION_REGLES}.json').write_text(json.dumps(resultats, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    (SORTIE / 'inventaire_resume.json').write_text(json.dumps(inventaire(recs, cartes), ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    ecrire_rapport(resultats)
    # résumé console
    print(f"{len(recs)} fiches | règles v{VERSION_REGLES}")
    for c in CRITERES:
        print(f"  {c:<12} {dict(bilan[c])}")
    print(f"  conflit_gouvernorat {dict(conflit_gouv)}")
    print(f"  conflits entre emplacements : {sum(conflits.values())} ({len(conflits)} couples source/concept)")
    print(f"  test de détection : {Counter(c['resultat'] for c in resultats['test_detection_conflits'])}")
    print(f"  cohérence : {resultats['coherence']}")
    print(f"  test séparation prix : {Counter(c['resultat'] for c in resultats['test_separation_prix'])}")


def ecrire_rapport(r):
    L = [f"# Vérification des contrôles sur l'échantillon (règles v{r['version_regles']})", '',
         f"Généré par `exploration/verifier.py` sur {r['n_fiches']} fiches en cache, comparées à `exploration/attendu_echantillon.json`.", '',
         '## Bilan par critère', '', '| Critère | Correct | Renvoyé à vérifier | Erreur |', '|---|---|---|---|']
    for c in CRITERES:
        b = r['bilan'][c]
        L.append(f"| {c} | {b.get('correct', 0)} | {b.get('renvoye_a_verifier', 0)} | {b.get('erreur', 0)} |")
    g = r['conflit_gouvernorat']
    L += ['', f"**Conflit de gouvernorat** — vrais positifs {g.get('vrai_positif', 0)}, faux positifs {g.get('faux_positif', 0)}, "
              f"faux négatifs {g.get('faux_negatif', 0)}, vrais négatifs {g.get('vrai_negatif', 0)}.", '',
          '## Décisions par source', '', '| Source / décision | Fiches |', '|---|---|']
    L += [f'| {k} | {v} |' for k, v in sorted(r['decisions'].items())]
    L += ['', "## Écarts avec l'étiquetage manuel", '']
    if not r['ecarts']:
        L.append('Aucun.')
    for e in r['ecarts']:
        ind = '; '.join(f"{i['regle']}{i['sens']} {i['detail']}" for i in e['indices'])
        L.append(f"- **{e['source']} {e['id']}** — {e['critere']} : règle `{e['regle']}`, attendu `{e['attendu']}` ({e['classe']}). "
                 f"Indices : {ind}. Note : {e.get('note') or '—'}")
    L += ['', '## Conflits entre emplacements', '', '| Source / concept | Fiches en conflit |', '|---|---|']
    L += [f'| {k} | {v} |' for k, v in r['conflits_emplacements'].items()] or ['| — | 0 |']
    L += ['', '### Détail', '']
    for e in r['exemples_conflits']:
        L.append(f"- {e['source']} {e['id']} — **{e['concept']}** : " + ' ; '.join(f'`{p}` = {json.dumps(v, ensure_ascii=False)}' for p, v in e['valeurs'].items()))
    L += ['', '## Test de détection des conflits (valeurs altérées volontairement)', '', '| Cas | Conflit attendu | Détecté | Résultat |', '|---|---|---|---|']
    L += [f"| {c['cas']} | {c.get('conflit_attendu', '—')} | {c.get('conflit_detecte', '—')} | {c['resultat']} |" for c in r['test_detection_conflits']]
    L += ['', '## Test de séparation transaction / qualité du prix', '',
          'Même annonce Tayara ; seul le prix ou la transaction varie. Le prix ne doit changer ni la décision vente, ni le périmètre.', '',
          '| Cas | Vente | Périmètre | Qualité du prix | Grand Tunis | Attendu (vente, périmètre) | Résultat |', '|---|---|---|---|---|---|---|']
    L += [f"| {c['cas']} | {c['vente']} | {c['decision_perimetre']} | {c['qualite_prix']} | {c['grand_tunis']} | {', '.join(c['attendu_vente_decision'])} | {c['resultat']} |"
          for c in r['test_separation_prix']]
    L += ['', '## Cohérence entre informations différentes (indices, non corrigés)', '', '| Indice = valeur | Fiches |', '|---|---|']
    L += [f'| {k} | {v} |' for k, v in r['coherence'].items()]
    L += ['']
    for e in r['exemples_coherence']:
        L.append(f"- {e['source']} {e['id']} — **{e['indice']}** : S+n={e['s_plus_n']}, chambres={json.dumps(e['chambres'], ensure_ascii=False)}, "
                 f"pièces={json.dumps(e['pieces'], ensure_ascii=False)}, prix={e['prix']}, montants DT cités={e['montants_dt_cites']}")
    L += ['', '## Indices sur l\'unité ou la présence du prix', '']
    for e in r['indices_prix']:
        L.append(f"- {e['source']} {e['id']} — prix `{e['valeur_principale']}` ({e['statut']}) : {' ; '.join(e['motifs'])}"
                 + (f" ; montants cités : {', '.join(e['montants_cites_dans_le_texte'])}" if e['montants_cites_dans_le_texte'] else ''))
    L += ['', '## Provenances extraites non rattachées à un concept', '',
          'Conservées dans `champs` ; à examiner si elles portent une information utile.', '']
    for s, c in r['provenances_non_couvertes'].items():
        L.append(f"- **{s}** : " + ', '.join(f'`{p}` ({n})' for p, n in sorted(c.items())))
    (SORTIE / f"verification_controles_v{r['version_regles']}.md").write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
