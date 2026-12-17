"""Tests des transformations techniques et de la détection des conflits entre emplacements."""
import pytest

from immo.commun import masquer, selecteur
from immo.variantes import regrouper


@pytest.mark.parametrize('texte,attendu', [
    ('tél 22 222 222 / 33 333 333', 'tél <TEL> / <TEL>'),
    ('+216 55 555 555', '<TEL>'),
    ('22.22.22.22', '<TEL>'),
    ('whatsapp :55555555.', 'whatsapp :<TEL>.'),
    ('WhatsApp +21655555555', 'WhatsApp <TEL>'),             # préfixe collé (manqué avant le correctif)
    ('☎️+21655555555', '☎️<TEL>'),
    ('Tel/whatsapp : +21655555555 et 0021699999999', 'Tel/whatsapp : <TEL> et <TEL>'),
    ('+216-55-555-555', '<TEL>'),
    ('contact@agence.tn', '<EMAIL>'),
    ('prix 13 000 000 DT', 'prix 13 000 000 DT'),        # montant suivi d'une devise : non masqué
    ('prix : 375 000 DT', 'prix : 375 000 DT'),
    ('6ad6330eedf12345678ca1f1', '6ad6330eedf12345678ca1f1'),  # identifiant Tayara (défaut corrigé)
    ('36.8533886', '36.8533886'),
])
def test_masquage(texte, attendu):
    assert masquer(texte) == attendu


def test_selecteur_retire_la_declaration_xml():
    """Les pages Mubawab commencent par <?xml …?> : sans retrait, lxml ne lit pas le document."""
    s = selecteur('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html><html><head><title>T</title></head><body><h1>Ok</h1></body></html>')
    assert s.css('title::text').get() == 'T'


def test_conflit_detecte_entre_carte_et_fiche():
    e = regrouper('mubawab', {'fiche.jsonld:offers.price': 325000.0, 'carte.html:.priceTag>bdi': '999 000'})['prix']
    assert e['conflit'] is True and e['provenances_divergentes'] == ['carte.html:.priceTag>bdi']


def test_meme_valeur_formats_differents_pas_de_conflit():
    e = regrouper('mubawab', {'fiche.jsonld:offers.price': 325000.0, 'carte.html:.priceTag>bdi': '325 000'})['prix']
    assert e['conflit'] is False


def test_localisation_affichee_par_inclusion():
    """Mise au point, Mubawab 8358031 : « La Manouba à La Manouba » (fiche) / « La Manouba » (carte)."""
    e = regrouper('mubawab', {'fiche.html:h3.greyTit': 'La Manouba à La Manouba', 'carte.html:span.listingH3': 'La Manouba'})
    assert e['localisation_affichee']['conflit'] is False


def test_nature_et_dependance_cible():
    v = regrouper('menzili', {'fiche.html:prix au m²': '3 510 DT le m²', 'fiche.jsonld:offers.price': 695000})
    assert v['prix_m2_site']['nature'] == 'calculee_site' and v['prix_m2_site']['dependance_cible'] == 'directe'
    assert v['prix']['dependance_cible'] == 'cible'


@pytest.mark.parametrize('url,ident,attendu', [
    ('https://www.affare.tn/annonce/a-vendre-s-3-quartier-tel-55555555-100001', '100001',
     'https://www.affare.tn/annonce/a-vendre-s-3-quartier-tel-<TEL>-100001'),
    ('https://www.mubawab.tn/fr/a/8000002/appartement-ville-tel-55-555-555', '8000002',
     'https://www.mubawab.tn/fr/a/8000002/appartement-ville-tel-<TEL>'),
    ('https://www.mubawab.tn/fr/a/8000003/appartement-s3-99999999', '8000003',
     'https://www.mubawab.tn/fr/a/8000003/appartement-s3-<TEL>'),
    # identifiant de 8 chiffres : segment purement numérique, jamais masqué ; ni dans le slug quand c'est l'identifiant
    ('https://www.mubawab.tn/fr/a/92345678/appartement-s2', '92345678', 'https://www.mubawab.tn/fr/a/92345678/appartement-s2'),
    ('https://www.affare.tn/annonce/appartement-s2-92345678', '92345678', 'https://www.affare.tn/annonce/appartement-s2-92345678'),
    # préfixe 6 (inexistant en Tunisie), UUID d'image, dates : non masqués
    ('https://www.menzili.tn/annonce/6000-1234-m2-divisible', None, 'https://www.menzili.tn/annonce/6000-1234-m2-divisible'),
    ('https://www.tecnocasa.tn/vendre/appartement/grand-tunis/la-marsa/65333.html', '65333',
     'https://www.tecnocasa.tn/vendre/appartement/grand-tunis/la-marsa/65333.html'),
])
def test_masquage_url(url, ident, attendu):
    from immo.commun import masquer_url
    assert masquer_url(url, ident) == attendu


def test_masquage_url_identifiant_hexadecimal():
    from immo.commun import masquer_url
    url = 'https://www.tayara.tn/item/6ab9b33992145678e24ce856/'
    assert masquer_url(url, '6ab9b33992145678e24ce856') == url
    assert masquer_url('https://www.tayara.tn/item/6ab9b33992145678e24ce856/x', None).endswith('6ab9b33992145678e24ce856/x')


def test_masquage_url_montants_et_encodage():
    from immo.commun import masquer_url
    url = 'https://www.mubawab.tn/fr/a/8000001/appartement-%E2%9C%85-350-000-dt'
    assert masquer_url(url, '8000001') == url
    assert masquer_url('https://www.affare.tn/annonce/s2-a-vendre-350-000-dt-123456', '123456').endswith('350-000-dt-123456')
