"""CSV de transmission pour le nettoyage : un fichier par source, une ligne par annonce, à partir des JSONL bruts.

Depuis la racine du projet :
    .venv/bin/python -m collecte.export_csv --horodatage 20261217-092439 --complement 20261217-115131

Sorties dans data/csv/ :
    <source>_annonces.csv     toutes les annonces exportées, avec leur statut (decision, contrôles)
    <source>_retenir.csv      même colonnes, limitées à decision = « retenir »
    dictionnaire_colonnes.csv dictionnaire des colonnes (généré depuis immo.variantes : il ne peut pas diverger)
    manifeste.json            fichiers JSONL lus (empreinte SHA-256), nombres de lignes, versions

Aucune correction métier, aucune imputation, aucune déduplication entre sources : les valeurs sont celles des
JSONL (déjà masquées par T5), sérialisées telles quelles. Une information absente reste une cellule vide.
Les JSONL restent la référence ; ils ne sont pas modifiés.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from collecte.config import PROJET, charger_config
from collecte.lancer import SOURCES
from immo.variantes import CONCEPTS, provenances_non_couvertes

DOSSIER_CSV = PROJET / 'data' / 'csv'

# ----------------------------------------------------------------------------- description des concepts
DESCRIPTION_CONCEPTS = {
    'prix': "Prix demandé affiché par l'annonce (VARIABLE CIBLE). Valeur brute : nombre ou texte (« Prix à consulter »), unité non convertie.",
    'devise': 'Devise affichée avec le prix.',
    'ancien_prix': "Prix précédent affiché par le site (historique du prix).",
    'montant_baisse': 'Montant de la baisse de prix calculé et affiché par le site.',
    'pourcentage_baisse': 'Pourcentage de baisse de prix calculé et affiché par le site.',
    'prix_m2_site': 'Prix au m² calculé et affiché par le site (fonction directe du prix).',
    'mensualite_credit_site': 'Mensualité de crédit calculée par le site à partir du prix.',
    'titre': "Titre de l'annonce (texte libre, numéros masqués <TEL>).",
    'description': "Texte de l'annonce (texte libre, numéros et e-mails masqués <TEL> / <EMAIL> ; peut contenir du HTML).",
    'transaction': 'Type de transaction déclaré par le site (vente, location…).',
    'type_bien': 'Type de bien déclaré par le site (code ou libellé selon la source).',
    's_plus_n_champ': 'Typologie « S+n » fournie dans un champ structuré.',
    'surface': 'Surface déclarée (valeur brute, unité éventuellement incluse dans le texte).',
    'pieces': 'Nombre de pièces déclaré.',
    'chambres': 'Nombre de chambres déclaré.',
    'salles_de_bain': 'Nombre de salles de bain déclaré.',
    'gouvernorat': 'Gouvernorat déclaré par le site.',
    'region_site': 'Région / province du site (Tecnocasa).',
    'delegation_ou_ville': 'Délégation ou ville déclarée.',
    'quartier': 'Quartier ou adresse approximative déclarés.',
    'localisation_affichee': 'Localisation telle qu\'affichée (« Quartier à Ville »).',
    'fil_ariane': "Fil d'Ariane de la page (liste de libellés).",
    'code_postal': 'Code postal.',
    'latitude': 'Latitude (WGS84) fournie par le site ; précision non garantie (voir gps_exact pour Tecnocasa).',
    'longitude': 'Longitude (WGS84) fournie par le site.',
    'gps_exact': 'Indique si le site affiche la position exacte (Tecnocasa).',
    'etage': 'Étage du bien (valeur brute : nombre ou libellé).',
    'etat_bien': 'État du bien (neuf, bon état, à rénover…) — distinct de l\'état du chantier.',
    'etat_chantier': 'État du chantier (projet neuf : achevé, en cours…).',
    'annee_construction': 'Année de construction.',
    'tranche_age': "Tranche d'âge du bien (« 5-10 ans »…).",
    'livraison': 'Date ou période de livraison (projet neuf).',
    'standing': 'Standing / catégorie du bien.',
    'type_sol': 'Type de sol.',
    'orientation': 'Orientation.',
    'equipements': 'Liste des équipements affichés (JSON).',
    'ascenseur': 'Ascenseur (valeur brute du site).',
    'parking': 'Parking (valeur brute du site).',
    'climatisation': 'Climatisation (valeur brute du site).',
    'chauffage': 'Chauffage (valeur brute du site).',
    'meuble': 'Meublé (valeur brute du site).',
    'disponibilite': 'Disponibilité du bien (date ou libellé).',
    'charges': 'Charges / dépenses annuelles.',
    'date_publication': "Date de publication de l'annonce (format du site).",
    'date_modification': "Date de dernière modification de l'annonce.",
    'annonceur_pro': "Annonceur professionnel (agence / boutique) ou particulier — aucune donnée nominative.",
    'mise_en_avant': 'Annonce mise en avant / sponsorisée.',
    'retiree': 'Indicateurs « vendu » / « supprimé » du site (Tayara).',
}

# Champs extraits non rattachés à un concept mais porteurs d'information : colonnes explicites « hors_concept__ ».
# (nom, provenances par priorité, description, dépendance à la cible)
HORS_CONCEPT = {
    'mubawab': [
        ('accroche_carte', ['carte.html:p.listingP'], "Accroche affichée sur la carte de liste (début du texte, masqué T5).", 'texte'),
        ('surface_habitable', ['fiche.html:adMainFeature[Surface habitable]'], 'Surface habitable (rarement renseignée).', None),
        ('surface_exterieure', ['fiche.html:adMainFeature[Surface extérieure]'], 'Surface extérieure (terrasse, jardin).', None),
        ('surface_parcelle', ['fiche.html:adMainFeature[Surface de la parcelle]'], 'Surface de la parcelle.', None),
    ],
    'tayara': [
        ('coord_latitude', ['fiche.next:adDetails.location.coordinates.latitude'], "Latitude saisie par l'annonceur (rare).", None),
        ('coord_longitude', ['fiche.next:adDetails.location.coordinates.longitude'], "Longitude saisie par l'annonceur (rare).", None),
    ],
    'tecnocasa': [
        ('pieces_services', ['fiche.vue:services.rooms[nome-macro]'], 'Pièces de service listées (cuisine équipée, salle d\'eau…).', None),
        ('annee_renovation', ['fiche.vue:features.renovation_year'], 'Année de rénovation.', None),
        ('annee_restructuration_interne', ['fiche.vue:data[Année de restructuration interne]'], 'Année de restructuration interne.', None),
        ('annee_renovation_interieure', ['fiche.vue:features.inside_renovation_year'], 'Année de rénovation intérieure.', None),
        ('jardin', ['fiche.vue:features.garden'], 'Jardin (privé…).', None),
        ('construction_conventionnelle', ['fiche.vue:data[Construction conventionnelle]'], 'Construction conventionnelle (valeur brute, en italien).', None),
        ('exclusivite', ['fiche.vue:exclusive', 'carte.vue:exclusive'], "Mandat exclusif de l'agence.", None),
        ('negociation_privee', ['fiche.vue:private_negotiation'], 'Indicateur « négociation privée » du site (0/1).', None),
        ('prix_remise_affichee', ['fiche.vue:is_discounted', 'carte.vue:is_discounted'], 'Le site signale une baisse de prix.', 'historique'),
        ('meilleure_offre', ['carte.vue:best_offer'], 'Étiquette « meilleure offre » du site.', 'directe'),
        ('visite_virtuelle', ['fiche.vue:media.virtual_tour', 'carte.vue:virtual_tour'], 'Lien de visite virtuelle.', None),
        ('video', ['fiche.vue:media.video'], 'Identifiant de vidéo.', None),
    ],
    'menzili': [],
    'affare': [
        ('slogan_url', ['fiche.next:annonce.slogan', 'carte.next:annonce.slogan'],
         "Slogan = segment texte de l'URL, dérivé du titre (masqué T5).", 'texte'),
    ],
}

# ----------------------------------------------------------------------------- colonnes fixes
COLONNES_FIXES = [
    # (colonne, bloc, description)
    ('source', 'traçabilité', 'Site d\'origine.'),
    ('id_annonce', 'traçabilité', "Identifiant de l'annonce sur le site (unique par source)."),
    ('url', 'traçabilité', "URL de la fiche (numéro éventuellement présent dans le slug masqué <TEL>)."),
    ('passage', 'traçabilité', "Exécution de collecte : « principal » ou « complement » (Mubawab collecté en deux passages)."),
    ('fichier_jsonl', 'traçabilité', 'Export JSONL de référence contenant l\'enregistrement complet.'),
    ('ligne_jsonl', 'traçabilité', 'Numéro de ligne (à partir de 1) dans ce JSONL.'),
    ('horodatage_execution', 'traçabilité', "Horodatage UTC de l'exécution (AAAAMMJJ-HHMMSS)."),
    ('zone_recherche', 'traçabilité', 'Recherche (zone) de la page de liste où l\'annonce a été découverte en premier.'),
    ('url_liste', 'traçabilité', 'URL de cette page de liste.'),
    ('page_liste', 'traçabilité', 'Numéro de page dans cette recherche.'),
    ('position_liste', 'traçabilité', 'Position de la carte dans la page.'),
    ('date_collecte_liste', 'traçabilité', 'Date UTC de lecture de la page de liste.'),
    ('date_collecte_fiche', 'traçabilité', 'Date UTC de lecture de la fiche.'),
    ('date_extraction', 'traçabilité', 'Date UTC de l\'extraction.'),
    ('statut_http', 'traçabilité', 'Statut HTTP de la fiche.'),
    ('recherche_transaction', 'traçabilité', 'Transaction visée par la recherche du site (vide si la catégorie mélange vente et location).'),
    ('recherche_type', 'traçabilité', 'Type de bien visé par la recherche.'),
    ('version_schema', 'traçabilité', 'Version du schéma d\'enregistrement.'),
    ('version_extracteur', 'traçabilité', 'Version de l\'extracteur.'),
    ('version_regles', 'traçabilité', 'Version des règles de contrôle.'),
    ('decision', 'statut', "Décision de périmètre : retenir / exclure / a_verifier (vente ET appartement ET Grand Tunis)."),
    ('utilisable_modele', 'statut', 'True si decision = retenir ET prix exploitable (indicateur, aucune ligne supprimée).'),
    ('vente_statut', 'statut', 'Contrôle « vente » : oui / non / a_verifier (le prix n\'est jamais utilisé).'),
    ('vente_justification', 'statut', 'Règles appliquées (règle, sens +/-, détail, provenance), séparées par « | ».'),
    ('appartement_statut', 'statut', 'Contrôle « appartement » : oui / non / a_verifier.'),
    ('appartement_sous_type_texte', 'statut', 'Sous-type repéré dans le texte (duplex, étage de villa…).'),
    ('appartement_justification', 'statut', 'Règles appliquées, séparées par « | ».'),
    ('grand_tunis_statut', 'statut', 'Contrôle « Grand Tunis » : oui / non / a_verifier.'),
    ('gouvernorat_reference', 'statut', 'Gouvernorat retenu par le contrôle (interprétation).'),
    ('gouvernorats_cites', 'statut', 'Gouvernorats déduits des localités citées, séparés par « | ».'),
    ('localites_homonymes', 'statut', 'Localités homonymes rencontrées, séparées par « | ».'),
    ('conflit_gouvernorat', 'statut', 'True si les emplacements désignent des gouvernorats différents.'),
    ('grand_tunis_justification', 'statut', 'Règles appliquées, séparées par « | ».'),
    ('prix_qualite_statut', 'statut', 'Qualité du prix : exploitable / a_verifier / absent (indépendant de la transaction).'),
    ('prix_categorie_valeur', 'statut', 'plausible_vente / ordre_de_loyer / unite_ambigue / absente.'),
    ('prix_valeur_controle', 'statut', 'Valeur numérique lue par le contrôle du prix (interprétation, unité non convertie).'),
    ('prix_provenance_controle', 'statut', 'Provenance de la valeur lue par le contrôle.'),
    ('prix_devise_affichee', 'statut', 'Devise affichée, si présente.'),
    ('prix_montants_cites_texte', 'statut', 'Montants cités dans le texte (JSON) — dépendance à la cible.'),
    ('prix_qualite_motifs', 'statut', 'Motifs du statut de qualité du prix, séparés par « | ».'),
    ('coherence_s_plus_n', 'statut', 'n de « S+n » repéré (titre, texte ou champ).'),
    ('coherence_s_plus_n_provenance', 'statut', 'Où « S+n » a été repéré.'),
    ('coherence_chambres_differe_de_n', 'statut', 'True si le nombre de chambres diffère de n.'),
    ('coherence_pieces_differe_de_n_plus_1', 'statut', 'True si le nombre de pièces diffère de n+1.'),
    ('coherence_prix_texte_different', 'statut', 'True si le texte cite un prix différent du prix affiché.'),
    ('coherence_montants_dt_cites', 'statut', 'Montants en DT cités dans le texte (JSON).'),
    ('nb_concepts_en_conflit', 'statut', 'Nombre de concepts dont les emplacements divergent.'),
    ('concepts_en_conflit', 'statut', 'Concepts dont les emplacements divergent, séparés par « | ».'),
]
COLONNES_FIN = [
    ('hors_concept__autres_json', 'hors concept', 'Autres champs extraits non rattachés (identifiants techniques, types, slugs), JSON {provenance: valeur}.'),
    ('nb_images', 'images', "Nombre d'URL d'images."),
    ('images_json', 'images', "URL des images (JSON). Les images ne sont pas téléchargées."),
]


def cellule(v):
    """Sérialisation sans transformation : vide si absent, JSON pour listes et dictionnaires."""
    if v is None:
        return ''
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def justification(indices):
    return ' | '.join(f"{i.get('regle')}{i.get('sens', '')} : {i.get('detail')} [{i.get('provenance')}]" for i in indices or [])


def joindre(valeurs):
    return ' | '.join(map(str, valeurs)) if valeurs else None


def concepts_de(source):
    return [c for c, (_, _, _, ps) in CONCEPTS.items() if source in ps]


def colonnes_de(source):
    cols = [c for c, _, _ in COLONNES_FIXES]
    for c in concepts_de(source):
        cols += [c, f'{c}__provenance']
        nature, dependance, mode, par_source = CONCEPTS[c]
        if len(par_source[source]) > 1:               # sinon toujours vides : une seule provenance possible
            cols += ([f'{c}__conflit'] if mode != 'aucune' else []) + [f'{c}__variantes']
    cols += [f'hors_concept__{n}' for n, _, _, _ in HORS_CONCEPT[source]]
    return cols + [c for c, _, _ in COLONNES_FIN]


def ligne(rec, passage, fichier, numero, horodatage):
    c, k = rec['controles'], rec['collecte']
    vt, ap, gt, qp, co = c['vente'], c['appartement'], c['grand_tunis'], c['qualite_prix'], c['coherence']
    conflits = sorted(x for x, v in rec['variantes'].items() if v.get('conflit'))
    L = {
        'source': rec['source'], 'id_annonce': rec['id_annonce'], 'url': rec['url'], 'passage': passage,
        'fichier_jsonl': fichier, 'ligne_jsonl': numero, 'horodatage_execution': horodatage,
        'zone_recherche': k.get('zone_recherche'), 'url_liste': k.get('url_liste'), 'page_liste': k.get('page_liste'),
        'position_liste': k.get('position_liste'), 'date_collecte_liste': k.get('date_collecte_liste'),
        'date_collecte_fiche': k.get('date_collecte_fiche'), 'date_extraction': k.get('date_extraction'),
        'statut_http': k.get('statut_http'), 'recherche_transaction': (k.get('recherche') or {}).get('transaction'),
        'recherche_type': (k.get('recherche') or {}).get('type'), 'version_schema': rec.get('version_schema'),
        'version_extracteur': k.get('version_extracteur'), 'version_regles': c.get('version_regles'),
        'decision': c['decision'], 'utilisable_modele': c['utilisable_modele'],
        'vente_statut': vt['statut'], 'vente_justification': justification(vt['indices']),
        'appartement_statut': ap['statut'], 'appartement_sous_type_texte': ap.get('sous_type_texte'),
        'appartement_justification': justification(ap['indices']),
        'grand_tunis_statut': gt['statut'], 'gouvernorat_reference': gt.get('gouvernorat_reference'),
        'gouvernorats_cites': joindre(gt.get('gouvernorats_cites')), 'localites_homonymes': joindre(gt.get('localites_homonymes')),
        'conflit_gouvernorat': gt.get('conflit_gouvernorat'), 'grand_tunis_justification': justification(gt['indices']),
        'prix_qualite_statut': qp['statut'], 'prix_categorie_valeur': qp.get('categorie_valeur'),
        'prix_valeur_controle': qp.get('valeur_principale'), 'prix_provenance_controle': qp.get('provenance'),
        'prix_devise_affichee': qp.get('devise_affichee'), 'prix_montants_cites_texte': qp.get('montants_cites_dans_le_texte') or None,
        'prix_qualite_motifs': joindre(qp.get('motifs')),
        'coherence_s_plus_n': co.get('s_plus_n'), 'coherence_s_plus_n_provenance': co.get('s_plus_n_provenance'),
        'coherence_chambres_differe_de_n': co.get('chambres_differe_de_n'),
        'coherence_pieces_differe_de_n_plus_1': co.get('pieces_differe_de_n_plus_1'),
        'coherence_prix_texte_different': co.get('prix_texte_different'),
        'coherence_montants_dt_cites': co.get('montants_dt_cites') or None,
        'nb_concepts_en_conflit': len(conflits), 'concepts_en_conflit': joindre(conflits),
    }
    for concept in concepts_de(rec['source']):
        v = rec['variantes'].get(concept)
        if not v:
            continue                                  # absent : cellules vides
        L[concept] = v['valeurs'][v['principal']]
        L[f'{concept}__provenance'] = v['principal']
        if len(v['valeurs']) > 1:                     # colonnes créées seulement si plusieurs provenances possibles
            if CONCEPTS[concept][2] != 'aucune':
                L[f'{concept}__conflit'] = v.get('conflit')
            L[f'{concept}__variantes'] = v['valeurs']
    utilisees = set()
    for nom, provs, _, _ in HORS_CONCEPT[rec['source']]:
        utilisees.update(provs)
        presente = next((p for p in provs if p in rec['champs']), None)
        if presente:
            L[f'hors_concept__{nom}'] = rec['champs'][presente]
    autres = {p: rec['champs'][p] for p in provenances_non_couvertes(rec['source'], rec['champs']) if p not in utilisees}
    L['hors_concept__autres_json'] = autres or None
    L['nb_images'] = len(rec.get('images') or [])
    L['images_json'] = rec.get('images') or None
    return {k: cellule(v) for k, v in L.items()}


def sha256(chemin):
    h = hashlib.sha256()
    with chemin.open('rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--horodatage', required=True, help='exécution complète principale')
    p.add_argument('--complement', default=None, help='horodatage d\'une collecte de complément (même source)')
    a = p.parse_args()
    brut = PROJET / charger_config()['collecte']['dossier_complete']
    DOSSIER_CSV.mkdir(parents=True, exist_ok=True)
    manifeste = {'genere_le': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'script': 'collecte/export_csv.py',
                 'format': {'encodage': 'UTF-8 sans BOM', 'separateur': ',', 'guillemets': 'si nécessaire (RFC 4180)',
                            'fin_de_ligne': '\\n', 'valeur_absente': 'cellule vide'},
                 'sources': {}}
    stats = {}
    for source in SOURCES:
        entrees = [('principal', brut / source / f'{source}_complete_{a.horodatage}.jsonl', a.horodatage)]
        if a.complement:
            c = brut / source / f'{source}_complete-complement_{a.complement}.jsonl'
            if c.exists():
                entrees.append(('complement', c, a.complement))
        cols, lignes, vus = colonnes_de(source), [], set()
        remplissage, conflits = Counter(), Counter()
        for passage, chemin, h in entrees:
            if not chemin.exists():
                raise SystemExit(f'export introuvable : {chemin}')
            rel = str(chemin.relative_to(PROJET))
            with chemin.open(encoding='utf-8') as f:
                for numero, texte in enumerate(f, start=1):
                    rec = json.loads(texte)
                    cle = str(rec['id_annonce'])
                    if cle in vus:                    # jamais observé ; refusé plutôt que choisi en silence
                        raise SystemExit(f'{source} : identifiant {cle} présent dans plusieurs exports')
                    vus.add(cle)
                    L = ligne(rec, passage, rel, numero, h)
                    assert set(L) <= set(cols), set(L) - set(cols)
                    remplissage.update(k for k, v in L.items() if v != '')
                    conflits.update(k[:-len('__conflit')] for k, v in L.items() if k.endswith('__conflit') and v == 'True')
                    lignes.append(L)
        for nom, filtre in (('annonces', lambda L: True), ('retenir', lambda L: L['decision'] == 'retenir')):
            sortie = DOSSIER_CSV / f'{source}_{nom}.csv'
            with sortie.open('w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n', extrasaction='raise')
                w.writeheader()
                w.writerows(L for L in lignes if filtre(L))
        decisions = Counter(L['decision'] for L in lignes)
        manifeste['sources'][source] = {
            'jsonl': [{'passage': ps, 'fichier': str(ch.relative_to(PROJET)), 'sha256': sha256(ch)} for ps, ch, _ in entrees],
            'csv_annonces': f'data/csv/{source}_annonces.csv', 'lignes_annonces': len(lignes),
            'csv_retenir': f'data/csv/{source}_retenir.csv', 'lignes_retenir': decisions.get('retenir', 0),
            'decisions': dict(decisions), 'colonnes': len(cols),
            'utilisables_modele': sum(L['utilisable_modele'] == 'True' for L in lignes),
        }
        stats[source] = {'n': len(lignes), 'remplissage': remplissage, 'conflits': conflits}
        print(f"{source} : {len(lignes)} annonces, {decisions.get('retenir', 0)} retenues, {len(cols)} colonnes")
    (DOSSIER_CSV / 'manifeste.json').write_text(json.dumps(manifeste, ensure_ascii=False, indent=1), encoding='utf-8')
    ecrire_dictionnaire(stats)
    print(f'Écrit dans {DOSSIER_CSV}')


def ecrire_dictionnaire(stats):
    def remplis(col, sources):
        return ' ; '.join(f"{s} {stats[s]['remplissage'][col]}/{stats[s]['n']}" for s in sources)

    lignes = []
    tous = list(SOURCES)
    for col, bloc, desc in COLONNES_FIXES:
        lignes.append({'colonne': col, 'bloc': bloc, 'sources': 'toutes', 'description': desc,
                       'remplissage': remplis(col, tous)})
    for concept, (nature, dependance, mode, par_source) in CONCEPTS.items():
        srcs = [s for s in tous if s in par_source]
        srcs_multi = [s for s in srcs if len(par_source[s]) > 1]
        priorite = ' ; '.join(f"{s} : {' > '.join(par_source[s])}" for s in srcs)
        conflits = ' ; '.join(f"{s} {stats[s]['conflits'][concept]}" for s in srcs if len(par_source[s]) > 1)
        commun = {'sources': ', '.join(srcs), 'nature': nature, 'dependance_cible': dependance or '',
                  'comparaison_variantes': mode, 'provenances_par_priorite': priorite}
        lignes += [
            {'colonne': concept, 'bloc': 'variable', 'description': DESCRIPTION_CONCEPTS[concept] +
             " Valeur d'origine de l'emplacement principal : la PREMIÈRE provenance présente dans l'ordre de priorité.",
             'remplissage': remplis(concept, srcs), **commun},
            {'colonne': f'{concept}__provenance', 'bloc': 'variante',
             'description': f"Provenance de la valeur retenue dans « {concept} » (<niveau>.<support>:<libellé>).",
             'remplissage': remplis(f'{concept}__provenance', srcs), **commun},
            *([] if mode == 'aucune' or not srcs_multi else [{'colonne': f'{concept}__conflit', 'bloc': 'variante',
             'description': f"True si au moins un autre emplacement donne une valeur incompatible (comparaison « {mode} ») ; "
                            "False si toutes concordent ; vide si une seule valeur ou concept non comparé.",
             'remplissage': remplis(f'{concept}__conflit', srcs_multi) + f' — conflits : {conflits}',
             **commun, 'sources': ', '.join(srcs_multi)}]),
            *([] if not srcs_multi else [{'colonne': f'{concept}__variantes', 'bloc': 'variante',
             'description': 'Toutes les valeurs d\'origine, JSON {provenance: valeur}, renseigné seulement s\'il y en a au moins deux.',
             'remplissage': remplis(f'{concept}__variantes', srcs_multi), **commun, 'sources': ', '.join(srcs_multi)}]),
        ]
    for source, defs in HORS_CONCEPT.items():
        for nom, provs, desc, dependance in defs:
            col = f'hors_concept__{nom}'
            lignes.append({'colonne': col, 'bloc': 'hors concept', 'sources': source, 'description': desc,
                           'nature': 'observee', 'dependance_cible': dependance or '',
                           'provenances_par_priorite': f"{source} : {' > '.join(provs)}", 'remplissage': remplis(col, [source])})
    for col, bloc, desc in COLONNES_FIN:
        lignes.append({'colonne': col, 'bloc': bloc, 'sources': 'toutes', 'description': desc, 'remplissage': remplis(col, tous)})
    champs = ['colonne', 'bloc', 'sources', 'description', 'nature', 'dependance_cible', 'comparaison_variantes',
              'provenances_par_priorite', 'remplissage']
    with (DOSSIER_CSV / 'dictionnaire_colonnes.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=champs, lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(lignes)


if __name__ == '__main__':
    main()
