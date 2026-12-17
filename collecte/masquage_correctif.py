"""Correctif T5 sur des exports déjà écrits : masque les numéros de téléphone que l'ancienne règle laissait passer.

Défaut corrigé le 17/12/2026 dans immo/commun.py : un numéro au format international collé (« +21655555555 »,
« 0021655555555 ») n'était pas masqué. Ce script réapplique immo.commun.masquer (version corrigée) aux mêmes
endroits que la collecte :
  - champs[<provenance>] quand la provenance est un champ de texte libre (est_texte_libre) ;
  - variantes[<concept>]['valeurs'][<provenance>], copie de ces mêmes champs ;
  - l'URL de l'annonce et les champs d'URL (masquer_url : numéro dans le slug, identifiant jamais masqué) ;
  - les masquages ponctuels de MASQUAGES_PONCTUELS.
Rien d'autre n'est modifié : mêmes lignes, mêmes identifiants, mêmes clés, mêmes contrôles. Le fichier est
réécrit en place (aucune copie non masquée n'est conservée) et la correction est consignée dans le _meta.json.

Depuis la racine du projet :
    .venv/bin/python -m collecte.masquage_correctif              # analyse seulement (aucune écriture)
    .venv/bin/python -m collecte.masquage_correctif --appliquer  # réécrit les exports concernés
"""
import argparse
import json
import os
from datetime import datetime, timezone

from collecte.config import PROJET
from immo.commun import est_texte_libre, est_url, masquer, masquer_url

DOSSIERS = ['data/raw', 'data/essais', 'exploration/resultats']

# Masquages ponctuels : numéro de téléphone saisi dans un champ STRUCTURÉ (hors texte libre, donc hors règle T5).
# Repérés à la main lors de la préparation des CSV ; une règle générale risquerait d'altérer des identifiants.
# (source, id_annonce, provenance, motif)
MASQUAGES_PONCTUELS = [
    ('tayara', '6abab33992f69e6be24ce856', 'fiche.next:adParams[Superficie]',
     'numéro de téléphone (8 chiffres) saisi dans le champ Superficie ; annonce de location, exclue'),
]


def corriger(rec):
    """Renvoie (enregistrement corrigé, nombre de valeurs modifiées dans champs, dans variantes)."""
    n_champs = n_var = 0
    url = masquer_url(rec.get('url'), rec.get('id_annonce'))
    if url != rec.get('url'):
        rec['url'] = url
        n_champs += 1
    for k, v in rec['champs'].items():
        if isinstance(v, str) and (est_texte_libre(k) or est_url(k)):
            m = masquer(v) if est_texte_libre(k) else masquer_url(v, rec.get('id_annonce'))
            if m != v:
                rec['champs'][k] = m
                n_champs += 1
    for source, ident, prov, _ in MASQUAGES_PONCTUELS:
        if rec.get('source') == source and str(rec.get('id_annonce')) == ident and rec['champs'].get(prov) not in (None, '<TEL>'):
            rec['champs'][prov] = '<TEL>'
            n_champs += 1
            for concept in rec.get('variantes', {}).values():
                if concept.get('valeurs', {}).get(prov) not in (None, '<TEL>'):
                    concept['valeurs'][prov] = '<TEL>'
                    n_var += 1
    for concept in rec.get('variantes', {}).values():
        for k, v in concept.get('valeurs', {}).items():
            if isinstance(v, str) and (est_texte_libre(k) or est_url(k)):
                m = masquer(v) if est_texte_libre(k) else masquer_url(v, rec.get('id_annonce'))
                if m != v:
                    concept['valeurs'][k] = m
                    n_var += 1
    return rec, n_champs, n_var


def verifier_identique_hors_masquage(avant, apres):
    """Même structure ; les seules chaînes qui diffèrent contiennent <TEL> ou <EMAIL> en plus."""
    if type(avant) is not type(apres):
        return False
    if isinstance(avant, dict):
        return avant.keys() == apres.keys() and all(verifier_identique_hors_masquage(avant[k], apres[k]) for k in avant)
    if isinstance(avant, list):
        return len(avant) == len(apres) and all(verifier_identique_hors_masquage(a, b) for a, b in zip(avant, apres))
    if isinstance(avant, str) and avant != apres:
        return apres.count('<TEL>') + apres.count('<EMAIL>') > avant.count('<TEL>') + avant.count('<EMAIL>')
    return avant == apres


def traiter(chemin, appliquer):
    lignes = [l for l in chemin.read_text(encoding='utf-8').split('\n') if l]   # pas splitlines() : U+2028 dans les textes
    sorties, annonces, n_champs, n_var = [], [], 0, 0
    for ligne in lignes:
        avant = json.loads(ligne)
        apres, c, v = corriger(json.loads(ligne))
        if c or v:
            assert verifier_identique_hors_masquage(avant, apres), f'{chemin} : modification inattendue'
            annonces.append(str(apres['id_annonce']))
        n_champs += c
        n_var += v
        sorties.append(json.dumps(apres, ensure_ascii=False))
    res = {'fichier': str(chemin.relative_to(PROJET)), 'lignes': len(lignes), 'annonces_corrigees': len(annonces),
           'valeurs_champs': n_champs, 'valeurs_variantes': n_var}
    if appliquer and annonces:
        tmp = chemin.with_suffix('.jsonl.tmp')
        tmp.write_text('\n'.join(sorties) + '\n', encoding='utf-8')
        os.replace(tmp, chemin)
        meta = chemin.with_name(chemin.stem + '_meta.json')
        if meta.exists():
            m = json.loads(meta.read_text(encoding='utf-8'))
            m.setdefault('corrections', []).append({
                'date': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'transformation': 'T5 corrigé : masquage des numéros au format international collé (+216XXXXXXXX, 00216XXXXXXXX)'
                                  ', numéros dans les URL (masquer_url) et masquages ponctuels de champs structurés',
                'script': 'collecte/masquage_correctif.py', 'annonces_corrigees': len(annonces),
                'valeurs_champs': n_champs, 'valeurs_variantes': n_var,
                'note': 'champs de texte libre et leurs copies dans variantes ; aucune autre valeur modifiée'})
            meta.write_text(json.dumps(m, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
            res['meta_mis_a_jour'] = str(meta.relative_to(PROJET))
    return res


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--appliquer', action='store_true', help='réécrire les exports concernés (sinon : analyse seule)')
    a = p.parse_args()
    for d in DOSSIERS:
        for chemin in sorted((PROJET / d).rglob('*.jsonl')):
            res = traiter(chemin, a.appliquer)
            if res['annonces_corrigees']:
                print(json.dumps(res, ensure_ascii=False))
    print('appliqué' if a.appliquer else 'analyse seulement (ajouter --appliquer pour réécrire)')


if __name__ == '__main__':
    main()
