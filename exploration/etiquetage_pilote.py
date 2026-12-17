"""Étiquetage manuel de la collecte pilote -> exploration/attendu_pilote.json.

Établi le 17/12/2026 en lisant titre, description et champs de chaque fiche (sortie de
`pilote.py faits`, qui n'affiche aucune décision des règles), AVANT d'exécuter `pilote.py analyser`.
Par défaut : vente = oui, appartement = oui, grand_tunis = oui, conflit_gouvernorat = False.
Seules les exceptions sont listées, chacune avec sa justification.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilote import enregistrements    # noqa: E402

N, O, AV = 'non', 'oui', 'a_verifier'
LOC = 'Location : titre ou description « à louer / location » et/ou champ transaction location'
EXC = {
    # --- Strate périmètre : Mubawab (Ben Arous p2)
    '4086': dict(vente=AV, appartement=AV, note="Fiche « projet » /fr/p/ (programme immobilier, pas une annonce d'appartement), Cité el Ghazela Raoued (Ariana) trouvée sur une page Ben Arous ; aucune transaction déclarée"),
    '8441292': dict(note='Description : « investissement locatif » (ne doit pas être lu comme une location)'),
    '8465540': dict(note='Duplex : inclus (P1)'),
    '8465438': dict(note='« Hammam Chatt » = Hammam Chott (Ben Arous), orthographe absente du référentiel'),
    # --- Tayara (Ariana p2, Manouba p2)
    '6b22870b6e3f411b920fdbcf': dict(vente=N, note=LOC + ' ; prix 0'),
    '677d70a6b7de28167ed0a01a': dict(note='« style duplex » : inclus (P1)'),
    '6b2282786e3f411b920fda4e': dict(vente=N, note=LOC + ' ; prix 0'),
    '6b22766a83ada23b4719989b': dict(vente=N, note=LOC + ' ; prix 0'),
    '6b226d486e3f411b920fd1aa': dict(vente=N, note=LOC),
    '6b040ccc93934e16d5b841d6': dict(vente=N, note='Champ « À Vendre » mais description « met à la location », prix 1 200 : location'),
    '6b226beb6e3f411b920fd109': dict(vente=N, note='Location à la nuitée, prix 70'),
    '6b226767d9a026896d94579b': dict(vente=N, note=LOC), '6b22656383ada23b47198ffe': dict(vente=N, note=LOC),
    '6b22622b6e3f411b920fcbb2': dict(vente=N, note=LOC),
    '6b00001228cf9f77de91ea0d': dict(vente=N, conflit_gouvernorat=True, note=LOC + ' ; titre « ain zaghouane » (Tunis) mais déclaré Ariana / Ennasr'),
    '6b2259966e3f411b920fc8a7': dict(vente=N, note=LOC), '6b2257fe83ada23b47198ab0': dict(vente=N, note=LOC + ' ; prix 1'),
    '6b225779d9a026896d9450d4': dict(note='Titre « A VENDRE – S+3 – 470 MDT », prix 470 000, mais champ transaction « À Louer » : vente réelle, champ erroné'),
    '6b084e3028cf9f77de9555f8': dict(vente=N, note=LOC), '6b016897856ce79226c12d6a': dict(vente=N, note=LOC),
    '6b1f79cb6e3f411b920ef707': dict(vente=N, note=LOC), '6aeeede193934e16d5aed512': dict(vente=N, note=LOC),
    '6b2249ebd9a026896d944c33': dict(vente=N, note='Champ « À Vendre » mais description « A LOUER », prix 1 650 : location'),
    '6b2249d683ada23b471985ba': dict(vente=N, note=LOC),
    '6b059e2a93934e16d5b90533': dict(vente=N, note=LOC), '6b00657828cf9f77de921713': dict(vente=N, note=LOC + ' ; prix 0'),
    '6adf83fc93934e16d5a83324': dict(vente=N, note=LOC), '6afed3ba93934e16d5b64bc4': dict(vente=N, note=LOC + ' (usage commercial ou médical)'),
    '6afdaaeb28cf9f77de90df36': dict(note='Titre sans transaction, description en arabe : appartement à Sprols Manouba « pour habiter ou investir » (vente) ; prix 135 = milliers'),
    '6aabbe6592f69e6be2455c71': dict(note='Titre « A vendre », prix 260 000, mais champ transaction « À Louer » : vente réelle, champ erroné'),
    '6af4a4bc93934e16d5b18d50': dict(vente=N, note=LOC), '6af9f9d028cf9f77de8f3128': dict(vente=N, note=LOC),
    '6aeec84e28cf9f77de89e2ef': dict(vente=N, note=LOC),
    '6aeb24ad93934e16d5ad2573': dict(note='Champ « À Vendre », description en arabe, prix 0 (non communiqué)'),
    '6ae98e7a28cf9f77de878e52': dict(vente=N, note=LOC), '6ae6e1aa93934e16d5ab5b11': dict(vente=N, note=LOC),
    '6ae3335193934e16d5a9b9c9': dict(appartement=AV, note='Étage de villa (P2)'),
    '6ae1080028cf9f77de83f512': dict(vente=N, note=LOC),
    '6a367cec11fc36f5d733440d': dict(vente=N, note=LOC + ' ; prix 0'), '6adf149828cf9f77de830b39': dict(vente=N, note=LOC),
    '6ab4c65426fc672960da9d04': dict(vente=N, appartement=AV, note=LOC + ' ; étage de villa (P2)'),
    '6ab46d6192f69e6be24a00bc': dict(vente=N, note=LOC), '6ab038db26fc672960d84496': dict(vente=N, note=LOC),
    '6a2d4007ec535ff6e15559ce': dict(vente=N, note=LOC + ' ; prix 0'),
    # --- Tecnocasa (p3)
    '72471': dict(conflit_gouvernorat=True, note='Municipalité Tecnocasa « El Menzah » (Tunis dans le référentiel) mais quartier « Menzah 7 » (Ariana)'),
    '73348': dict(note='Duplex : inclus (P1)'),
    # --- Menzili (Tunis p3)
    'cmtssymwi01f9pc9utd4ff18c': dict(note='Duplex : inclus (P1)'),
    'cmt43vksj000xrk4hbjf923sn': dict(appartement=N, note='« LOCAL INDUSTRIEL 6 259 m² » classé Appartement ; prix 62 590 000'),
    # --- affare.tn (Ariana p2)
    '269874': dict(note='Prix 0 (non communiqué)'),
    '269293': dict(note='Prix 385 = 385 000 DT (milliers) ; région « Kalâat El Andalous » pour Riadh Andalous (même gouvernorat)'),
    '269246': dict(note='Titre « POUR LABORATOIRE CABINET MEDICAL » ; description : appartement S+3 à vendre (usage professionnel possible)'),
    '268938': dict(appartement=N, note='Titre « Bureau s2 », description « à vendre un bureau » : pas un appartement'),
    '268246': dict(conflit_gouvernorat=True, note='« Manar 2 » déclaré Ariana ; El Manar relève de Tunis (référentiel)'),
    '268157': dict(conflit_gouvernorat=True, note='« Manar 2 » déclaré Ariana ; El Manar relève de Tunis (référentiel)'),
    '267819': dict(note='Prix absent'), '266079': dict(note='Prix absent'), '267003': dict(note='Prix absent'),
    '267878': dict(note='Prix absent ; « Manzah 9C » (orthographe hors référentiel)'),
    # --- Témoins hors périmètre
    '8418226': dict(grand_tunis=N, note='Hammamet'), '8408877': dict(grand_tunis=N, note='Hammamet'), '8434274': dict(grand_tunis=N, note='Hammamet'),
    '8471904': dict(vente=N, note='Location (LeaseOut), Lac 1'), '8234341': dict(vente=N, note='Location (LeaseOut), Lac 1'),
    '8443161': dict(vente=N, note='Location (LeaseOut), loft duplex Lac 2'),
    '6b1189e9edaeba2eed2cd601': dict(grand_tunis=N, note='Nabeul'),
    '6b1960c2920e23c64e94da6f': dict(vente=N, grand_tunis=N, note='Location annuelle, Nabeul'),
    '6b2100026e3f411b920f6648': dict(grand_tunis=N, note='Kélibia (Nabeul)'),
    '6b229ded83ada23b4719a700': dict(vente=N, conflit_gouvernorat=True, note='Catégorie maisons et villas ; « A louer S+2 », appartements ; Boumhal (Ben Arous) déclaré Tunis/Tunis'),
    '6b225d416e3f411b920fc9f5': dict(vente=N, note='Catégorie maisons et villas ; duplex S+2 en résidence (appartement, P1) à louer'),
    '6b228c6bd9a026896d9466a0': dict(vente=AV, appartement=N, grand_tunis=AV, note="Annonce d'un intermédiaire (« وسيط عقاري ») pour toute la Tunisie : aucun bien"),
    '74577': dict(vente=N, note='Location'),
    '74627': dict(vente=N, conflit_gouvernorat=True, note='Location ; duplex ; « El Menzah » / « Menzah 8 » (même cas que 72471)'),
    '74541': dict(vente=N, note='Location'),
    '74256': dict(grand_tunis=N, note='Hergla (Sousse)'), '74249': dict(grand_tunis=N, note='Sousse'), '72915': dict(grand_tunis=N, note='Sahloul (Sousse)'),
    'cmx7le0wu006i1316kbgt0y2l': dict(vente=N, note='Location'), 'cmxdfyx7i00rkv4ddhronwoh7': dict(vente=N, note='Colocation (une chambre)'),
    'cmxg44k0o005y7ghjrfkkl2hk': dict(vente=N, note='Location'),
    'cmxd4pgsz00lzjfg6ccdxwxuu': dict(grand_tunis=N, note='Sousse'),
    'cmx4qhp8a001jwt8zya7can0v': dict(grand_tunis=N, note='Sousse ; vente, prix 1 000 (unité douteuse)'),
    'cmubclibz01hqel2n5evori42': dict(appartement=N, note='Villa'), 'cmxorcafp00la4q6ypg0e54hn': dict(appartement=N, note='Villa'),
    '271125': dict(grand_tunis=N, note='Hammam Sousse'), '248860': dict(grand_tunis=N, note='Chatt Mariem (Sousse)'),
    '268059': dict(grand_tunis=N, note='Hammam Sousse ; prix absent'),
    '270974': dict(vente=N, note='Location'), '261718': dict(vente=N, note='Location ; duplex'), '271183': dict(vente=N, note='Location'),
    '266879': dict(appartement=N, note='Villa'), '266864': dict(appartement=N, note='Villa'),
}

if __name__ == '__main__':
    recs, _ = enregistrements()
    ids = {r['id_annonce']: (r['collecte']['strate'], r['source']) for r in recs}
    inconnus = set(EXC) - set(ids)
    if inconnus:
        sys.exit(f'Identifiants inconnus : {inconnus}')
    att = {}
    for i, (strate, source) in ids.items():
        e = {'strate': strate, 'source': source, 'vente': O, 'appartement': O, 'grand_tunis': O, 'conflit_gouvernorat': False}
        e.update(EXC.get(i, {}))
        att[i] = e
    (Path(__file__).resolve().parent / 'attendu_pilote.json').write_text(json.dumps(
        {'_methode': "Étiquetage manuel des fiches de la collecte pilote (17/12/2026), établi en lisant titre, description et champs, "
                     "AVANT l'exécution des règles sur ce lot (phase « faits » sans décisions). Valeurs : oui / non / a_verifier. "
                     "Les conflits de gouvernorat reposent sur le référentiel de localités (hypothèse). Script : etiquetage_pilote.py",
         'etiquettes': att}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(att), Counter((v['strate'], v['vente'], v['appartement'], v['grand_tunis']) for v in att.values()).most_common())
