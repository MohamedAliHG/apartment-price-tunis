"""Tests de non-régression des contrôles (règles v0.3).

Chaque cas reproduit, sous forme d'enregistrement minimal, une annonce réelle de la mise au point ou du
pilote (identifiant cité dans le nom ou la docstring). Les tests sont autonomes : ils n'ont pas besoin du
cache HTML (non versionné).

    .venv/bin/python -m pytest
"""
import pytest

from immo.controles import ID_TAYARA_APPARTEMENTS, accroche_sans_agence, controler, localites
from immo.enregistrement import assembler

VENTE = {'transaction': 'vente', 'type': 'appartement'}


def controles(source, champs, recherche=VENTE):
    r = assembler(source, 'test', 'https://exemple.test', {}, champs, [], {'recherche': recherche})
    return controler(r)['controles']


def tecnocasa(region, ville, quartier, contrat='Vente', titre='S+2 en vente'):
    return {'fiche.vue:contract.title': contrat, 'fiche.vue:type.title': 'Appartement', 'fiche.vue:title': titre,
            'fiche.vue:province.title': region, 'fiche.vue:city.title': ville, 'fiche.vue:district.title': quartier,
            'fiche.vue:numeric_price': 235000}


def tayara(titre, transaction='À Vendre', prix=300000, gouv='Ariana', deleg='Ariana', description='', sous_cat=ID_TAYARA_APPARTEMENTS):
    c = {'fiche.next:adDetails.title': titre, 'fiche.next:adDetails.price': prix,
         'fiche.next:adDetails.location.governorate': gouv, 'fiche.next:adDetails.location.delegation': deleg,
         'fiche.next:adDetails.subCategoryId': sous_cat, 'fiche.next:adDetails.description': description}
    if transaction is not None:
        c['fiche.next:adParams[Type de transaction]'] = transaction
    return c


def affare(titre, categorie='Appartements à vendre', gouv='Ariana', region='Ariana Ville', prix=300000):
    return {'fiche.next:annonce.titre': titre, 'fiche.next:annonce.categorie.nom': categorie,
            'fiche.next:annonce.region.ville.nom': gouv, 'fiche.next:annonce.region.nom': region,
            'fiche.next:annonce.prix': prix}


# ----------------------------------------------------------------------------- corrections v0.3 (pilote)
def test_tecnocasa_region_hors_grand_tunis_exclue():
    """Pilote, témoin Tecnocasa 74256 (Hergla, Sousse) : retenue à tort en v0.2."""
    c = controles('tecnocasa', tecnocasa('Sousse', 'Hergla', 'Hergla'))
    assert c['grand_tunis']['statut'] == 'non'
    assert c['decision'] == 'exclure'


def test_tecnocasa_region_hors_grand_tunis_contredite_par_une_localite():
    c = controles('tecnocasa', tecnocasa('Sousse', 'Ariana', 'Ennasr 2'))
    assert c['grand_tunis']['statut'] == 'a_verifier'


def test_tecnocasa_grand_tunis_retenue():
    c = controles('tecnocasa', tecnocasa('Grand Tunis', 'Ennasr', 'Ennasr 2', titre='S+3 en vente'))
    assert (c['vente']['statut'], c['appartement']['statut'], c['grand_tunis']['statut']) == ('oui', 'oui', 'oui')


def test_tecnocasa_location_exclue():
    c = controles('tecnocasa', tecnocasa('Grand Tunis', 'Aouina', 'Aouina 2', contrat='Location', titre='S+3 en location'))
    assert c['vente']['statut'] == 'non'


def test_mubawab_leaseout_reconnu_comme_location():
    """Pilote, témoins Mubawab 8234341 : « …#LeaseOut » non reconnu par V1 en v0.2 ; titre neutre."""
    c = controles('mubawab', {'fiche.jsonld:offers.businessFunction': 'http://purl.org/goodrelations/v1#LeaseOut',
                              'fiche.jsonld:name': 'Appartement S1 lac 1', 'fiche.jsonld:description': 'Bel appartement.',
                              'fiche.html:adMainFeature[Type de bien]': 'Appartement',
                              'fiche.jsonld:offers.itemOffered.address.addressLocality': 'Tunis'})
    assert c['vente']['statut'] == 'non'
    assert any(i['regle'] == 'V1' and i['sens'] == '-' for i in c['vente']['indices'])


def test_affare_categorie_location_reconnue():
    """Pilote, témoin affare 261718 : « Appartements à louer » non reconnu comme appartement en v0.2."""
    c = controles('affare', affare('Duplex S2 vue mer meublé au Golden Tulip', 'Appartements à louer', 'Tunis', 'Gammarth', 3000))
    assert c['vente']['statut'] == 'non'
    assert c['appartement']['statut'] == 'oui'


def test_affare_categorie_maison_exclue():
    """Pilote, témoin affare 266864 : « Maisons à vendre »."""
    c = controles('affare', affare('A vendre Villa S+3 à El agba Diar Ben Mahmoud', 'Maisons à vendre', 'Tunis', 'Hraïria'))
    assert c['vente']['statut'] == 'oui'
    assert c['appartement']['statut'] == 'non'


def test_hammam_chatt_reconnu():
    """Pilote, Mubawab 8465438 : « Hammam Chatt » absent du référentiel en v0.2 (Grand Tunis à vérifier)."""
    c = controles('mubawab', {'fiche.jsonld:offers.businessFunction': 'http://purl.org/goodrelations/v1#Sell',
                              'fiche.jsonld:name': 'Vend appartement à Hammam Chatt. 1 Pièce. Meublé',
                              'fiche.html:adMainFeature[Type de bien]': 'Appartement',
                              'fiche.jsonld:offers.itemOffered.address.addressLocality': 'Hammam Chatt'})
    assert c['grand_tunis']['statut'] == 'oui'
    assert c['grand_tunis']['gouvernorat_reference'] == 'Ben Arous'


def test_boumhal_detecte_le_conflit():
    """Pilote, témoin Tayara 6b229ded… : Boumhal (Ben Arous) déclaré Tunis ; conflit manqué en v0.2."""
    c = controles('tayara', tayara('A louer S+2  à Boumhal BEL AIR', 'À Louer', 1200, 'Tunis', 'Tunis'))
    assert c['grand_tunis']['conflit_gouvernorat'] is True


@pytest.mark.parametrize('titre', [
    'À Vendre Appartement S+4 RDC avec Terrasse El Menzah 9C',   # affare 269874
    'A Vendre Appartement S+2 à Jardin d el Menzah',             # affare 263115
    "A Vendre Appartement S+2 à Jardin d'el Menzah",             # affare 257834
    'A Vendre Un Appartement en s+4 à Manzah 9C',                # affare 267878
])
def test_pas_de_faux_conflit_el_menzah(titre):
    """Pilote : faux conflits « El Menzah → Tunis » pour des annonces déclarées en Ariana (v0.2)."""
    c = controles('affare', affare(titre, gouv='Ariana', region='Menzah'))
    assert c['grand_tunis']['conflit_gouvernorat'] is False
    assert c['grand_tunis']['statut'] == 'oui'


def test_el_menzah_seul_est_homonyme():
    """Choix v0.3 : « El Menzah » seul (Tecnocasa 72471) ne permet plus de détecter un conflit."""
    assert localites('El Menzah') == [('el menzah', None, 'Tunis|Ariana')]
    c = controles('tecnocasa', tecnocasa('Grand Tunis', 'El Menzah', 'Menzah 7', titre='S+3 en vente'))
    assert c['grand_tunis']['conflit_gouvernorat'] is False
    assert 'el menzah' in c['grand_tunis']['localites_homonymes']


def test_el_menzah_numerote_reste_distingue():
    assert localites('El Menzah 9')[0][2] == 'Ariana'
    assert localites('El Menzah 1')[0][2] == 'Tunis'


# ----------------------------------------------------------------------------- acquis de la mise au point (v0.1-v0.2)
def test_vente_declaree_mais_champ_location_renvoyee():
    """Mise au point, Tayara 6b22d0e9… : titre « A VENDRE », champ « À Louer »."""
    c = controles('tayara', tayara('A VENDRE : Un appartement S+2 à L Aouina', 'À Louer', 375000, 'Tunis', 'L Aouina'))
    assert c['vente']['statut'] == 'a_verifier'


def test_villa_classee_appartement_exclue():
    """Mise au point, Menzili cmtkfgh6… : villa dans la catégorie appartement."""
    c = controles('menzili', {'fiche.jsonld:name': 'À vendre – Villa à Menzah 1', 'fiche.html:Caractéristiques[Transaction]': 'Vente',
                              'fiche.html:Caractéristiques[Type de bien]': 'Appartement',
                              'fiche.jsonld:additionalProperty[Gouvernorat]': 'Tunis'})
    assert c['appartement']['statut'] == 'non'


def test_etage_de_villa_a_verifier():
    c = controles('affare', affare('A vendre étage de villa à Manouba centre ville', gouv='Manouba', region='Manouba Ville'))
    assert c['appartement']['statut'] == 'a_verifier'


def test_duplex_inclus_et_marque():
    c = controles('affare', affare('Duplex S+3 neuf à vendre à Ennasr', region='Ennasr'))
    assert c['appartement']['statut'] == 'oui'
    assert c['appartement']['sous_type_texte'] == 'duplex'


def test_nom_d_agence_ignore_dans_l_accroche():
    """Mise au point : « La Méditerranée Bardo » est un nom d'agence, pas la localisation du bien."""
    assert 'Bardo' not in accroche_sans_agence('Agence immobilière La Méditerranée Bardo vous propose à la vente un appartement')


def test_cite_olympique_homonyme():
    """Mise au point, Tecnocasa 74383 : Cité Olympique existe à Tunis et à Radès."""
    c = controles('tecnocasa', tecnocasa('Grand Tunis', 'Radés', 'Cité Olympique', titre='S+3 en vente'))
    assert c['grand_tunis']['conflit_gouvernorat'] is False


def test_gouvernorat_hors_perimetre_exclu():
    c = controles('tayara', tayara('À vendre: S+2 à cité el wafa, Nabeul.', gouv='Nabeul', deleg='Mrezga'))
    assert c['grand_tunis']['statut'] == 'non'


# ----------------------------------------------------------------------------- séparation transaction / prix (v0.2)
@pytest.mark.parametrize('prix,statut_prix', [(0, 'absent'), (185, 'a_verifier'), (750, 'a_verifier'),
                                              (1200, 'a_verifier'), (350000, 'exploitable')])
def test_le_prix_ne_change_pas_la_decision(prix, statut_prix):
    c = controles('tayara', tayara('A vendre S+2 à La Soukra', prix=prix, deleg='La Soukra'))
    assert (c['vente']['statut'], c['decision'], c['qualite_prix']['statut']) == ('oui', 'retenir', statut_prix)


@pytest.mark.parametrize('prix', [0, 750, 1200])
def test_prix_faible_sans_signal_ne_fait_pas_une_location(prix):
    c = controles('tayara', tayara('Appartement S+2 Manouba', transaction=None, prix=prix, gouv='La Manouba', deleg='La Manouba',
                                   description='Bel appartement S+2.'))
    assert c['vente']['statut'] == 'a_verifier'


def test_location_declaree_au_prix_eleve_reste_location():
    c = controles('tayara', tayara('Appartement S+2 Manouba', transaction='À Louer', prix=350000, gouv='La Manouba', deleg='La Manouba'))
    assert c['vente']['statut'] == 'non'
    assert any('incohérence' in m for m in c['qualite_prix']['motifs'])
