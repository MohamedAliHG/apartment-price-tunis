"""Tests hors ligne de l'export CSV (enregistrements de l'échantillon de vérification, aucune requête réseau)."""
import json

from collecte.config import PROJET
from collecte.export_csv import HORS_CONCEPT, cellule, colonnes_de, ligne
from immo.variantes import CONCEPTS

ECHANTILLON = PROJET / 'exploration' / 'resultats' / 'echantillon_enregistrements_v0.3.jsonl'


def enregistrements():
    return [json.loads(l) for l in ECHANTILLON.open(encoding='utf-8')]


def test_cellule_sans_transformation():
    assert cellule(None) == '' and cellule(0) == '0' and cellule(False) == 'False'
    assert cellule(['a', 'é']) == '["a", "é"]' and cellule('Prix à consulter') == 'Prix à consulter'


def test_lignes_conformes_aux_colonnes_et_aux_variantes():
    for rec in enregistrements():
        L = ligne(rec, 'principal', 'x.jsonl', 1, 'h')
        cols = colonnes_de(rec['source'])
        assert set(L) <= set(cols)
        for concept, v in rec['variantes'].items():
            assert L[concept] == cellule(v['valeurs'][v['principal']])        # valeur d'origine du principal
            assert L[f'{concept}__provenance'] == v['principal']
            if len(v['valeurs']) > 1:
                assert json.loads(L[f'{concept}__variantes']) == v['valeurs']
        for concept in CONCEPTS:                       # concept absent de l'annonce : aucune cellule renseignée
            if concept not in rec['variantes']:
                assert L.get(concept, '') == ''


def test_hors_concept_ne_reprend_pas_un_concept():
    rattachees = {p for (_, _, _, ps) in CONCEPTS.values() for l in ps.values() for p in l}
    for defs in HORS_CONCEPT.values():
        for _, provs, _, _ in defs:
            assert not set(provs) & rattachees
