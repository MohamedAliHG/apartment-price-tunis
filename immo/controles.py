"""Règles de contrôle vente / appartement / Grand Tunis, et indices sur le prix.

Ces contrôles sont des INTERPRÉTATIONS : ils ne modifient ni ne suppriment aucune valeur brute.
Ils ajoutent à l'enregistrement un bloc « controles » versionné, où chaque décision est justifiée
par une liste d'indices {regle, sens, detail, provenance} :
    sens « + » : va dans le sens du critère ; « - » : va contre ; « ? » : indice ambigu.
Décisions possibles : « oui », « non », « a_verifier ». Une annonce n'est jamais supprimée à la collecte.

Règles documentées dans docs/03_schema_collecte.md (section « Règles de contrôle »).
"""
import csv
import re
import unicodedata

from .commun import PAQUET

# Historique : 0.1 mise au point ; 0.2 prix séparé de la transaction (qualite_prix) ;
# 0.3 corrections du pilote (région du site hors Grand Tunis, catégories location/vente, variantes de localités).
VERSION_REGLES = '0.3'
GRAND_TUNIS = {'Tunis', 'Ariana', 'Ben Arous', 'Manouba'}
ID_TAYARA_APPARTEMENTS = '60be84bd50ab95b45b08a09c'   # sous-catégorie « Appartements » (observée)


# ----------------------------------------------------------------------------- outils texte
def norm(t):
    """Forme de recherche : minuscules, sans accents, ponctuation -> espace."""
    t = ''.join(c for c in unicodedata.normalize('NFD', str(t)) if unicodedata.category(c) != 'Mn').casefold()
    return ' ' + re.sub(r'[^a-z0-9+]+', ' ', t).strip() + ' '


def _valeur(rec, concept):
    e = rec['variantes'].get(concept)
    return (e['valeurs'][e['principal']], e['principal']) if e else (None, None)


# Nom d'agence en tête de description (« Agence immobilière La Méditerranée Bardo vous propose… ») :
# retiré avant la recherche de localités, sinon « Bardo » serait pris pour la localisation du bien.
RE_AGENCE = re.compile(r"(agence|immobili\w*|immo)\b.{0,60}?\b(vous propose|propose|met|presente|vous presente|offre)\b", re.I)


def accroche(description, n=120):
    """Début de la description (première ligne, au plus n caractères) : souvent un résumé type « À VENDRE | S+2 | LIEU »."""
    if not description:
        return ''
    d = re.sub(r'<[^>]+>', ' ', str(description)).strip()
    return d.split('\n')[0][:n]


def accroche_sans_agence(description):
    a = ''.join(c for c in unicodedata.normalize('NFD', accroche(description)) if unicodedata.category(c) != 'Mn')
    return RE_AGENCE.sub(' ', a)


# ----------------------------------------------------------------------------- référentiel de localités
def charger_referentiel():
    lignes = [l for l in (PAQUET / 'referentiel_localites.csv').read_text(encoding='utf-8').splitlines()
              if l and not l.startswith('#')]
    ref = {}
    for r in csv.DictReader(lignes, delimiter=';'):
        ref[norm(r['localite']).strip()] = (r['delegation'] or None, r['gouvernorat'])
    # les clés les plus longues d'abord : « ain zaghouan » doit l'emporter sur « zaghouan »
    return dict(sorted(ref.items(), key=lambda kv: -len(kv[0])))


REFERENTIEL = charger_referentiel()


def gouvernorats(g):
    """« Tunis|Ben Arous » -> {'Tunis', 'Ben Arous'} (homonyme)."""
    return set(g.split('|'))


def dans_perimetre(g):
    return gouvernorats(g) <= GRAND_TUNIS


def localites(texte):
    """Localités du référentiel citées dans un texte : [(clé, délégation, gouvernorat)], sans chevauchement."""
    t = norm(texte)
    trouvees = []
    for cle, (deleg, gouv) in REFERENTIEL.items():
        motif = ' ' + cle + ' '
        while motif in t:
            trouvees.append((cle, deleg, gouv))
            t = t.replace(motif, ' # ', 1)
    return trouvees


def gouvernorat_declare(valeur):
    if not valeur:
        return None
    n = norm(valeur).strip()
    return {'tunis': 'Tunis', 'ariana': 'Ariana', 'ben arous': 'Ben Arous', 'manouba': 'Manouba',
            'la manouba': 'Manouba'}.get(n, valeur.strip())


# ----------------------------------------------------------------------------- VENTE
# « av » (abréviation de « à vendre ») seulement en tout début de titre : ailleurs, c'est souvent « avenue ».
RE_VENTE = re.compile(r'^ av | (?:a vendre|vente|en vente|vend|vends|achat|a l achat) ')
RE_LOCATION = re.compile(r' (?:a louer|location|loyer|par mois|dt mois|a l annee) ')


def _signe_texte(texte, positif, negatif):
    t = norm(texte)
    p, n = bool(positif.search(t)), bool(negatif.search(t))
    return '+' if p and not n else '-' if n and not p else '?' if p and n else None


def controle_vente(rec):
    src, ind = rec['source'], []
    # V1 — transaction structurée
    val, prov = _valeur(rec, 'transaction')
    s = None
    if val is not None:
        n = norm(val)
        # v0.3 : toutes les catégories du site (« Appartements à louer », « Maisons à vendre », …#LeaseOut)
        if any(k in n for k in (' sell ', ' vente ', ' vendre ')):
            s = '+'
        elif any(k in n for k in (' louer ', ' location ', ' lease ', ' leaseout ', ' rent ')):
            s = '-'
        ind.append({'regle': 'V1', 'sens': s or '?', 'detail': f'transaction structurée « {val} »', 'provenance': prov})
    # V2 — catégorie interrogée (information de contexte, ne décide pas seule)
    crit = rec['collecte']['recherche'].get('transaction')
    if crit:
        ind.append({'regle': 'V2', 'sens': '+', 'detail': f'trouvée dans une recherche « {crit} »', 'provenance': 'collecte.recherche'})
    # V3 — titre, sinon accroche de la description
    titre, ptitre = _valeur(rec, 'titre')
    t = _signe_texte(titre or '', RE_VENTE, RE_LOCATION)
    source_t = ptitre
    if t is None:
        desc, pdesc = _valeur(rec, 'description')
        t = _signe_texte(accroche(desc), RE_VENTE, RE_LOCATION)
        source_t = f'{pdesc} (accroche)' if t else None
    if t:
        ind.append({'regle': 'V3', 'sens': t, 'detail': 'mots de vente/location dans le titre ou l\'accroche', 'provenance': source_t})
    # Décision : uniquement sur les signaux de transaction déclarés (V1, V3).
    # Le prix n'intervient PAS : un prix nul, faible ou ambigu ne suffit jamais à classer une annonce
    # comme location. Il est évalué à part dans qualite_prix().
    if (s == '-' and t != '+') or (t == '-' and s != '+'):
        statut = 'non'          # signal de location non contredit
    elif s != '-' and t not in ('-', '?') and (s == '+' or t == '+'):
        statut = 'oui'          # signal de vente non contredit
    else:
        statut = 'a_verifier'   # signaux contradictoires (ex. champ « À Louer », titre « A VENDRE ») ou absents
    return {'statut': statut, 'indices': ind}


# ----------------------------------------------------------------------------- APPARTEMENT
RE_APPART = re.compile(r' (appartement|appartements|appart|studio|duplex|triplex|penthouse|s ?\+ ?\d|s\d|s plus \d|rez de jardin) ')
RE_AUTRE = re.compile(r' (villa|maison|immeuble|terrain|lotissement|bureau|local commercial|local|depot|entrepot|fonds de commerce|complexe|ferme|lot de terrain) ')
RE_ETAGE_VILLA = re.compile(r' (etage de villa|etage villa|niveau de villa|rdc de villa|rez de chaussee de villa) ')
RE_SOUS_TYPE = re.compile(r' (duplex|triplex|penthouse|studio) ')


def controle_appartement(rec):
    src, ind = rec['source'], []
    # A1 — type structuré
    val, prov = _valeur(rec, 'type_bien')
    a = None
    if val is not None:
        n = norm(val)
        if src == 'tayara':
            a = '+' if val == ID_TAYARA_APPARTEMENTS else '-'
        elif any(k in n for k in (' appartement ', ' appartements ', ' apartment ')):   # v0.3 : toute catégorie d'appartements
            a = '+'
        else:
            a = '-'
        ind.append({'regle': 'A1', 'sens': a, 'detail': f'type structuré « {val} »', 'provenance': prov})
    lien = rec['champs'].get('carte.url:type_lien')
    if lien == 'p':
        a = '?'
        ind.append({'regle': 'A1b', 'sens': '?', 'detail': 'lien Mubawab /fr/p/ (projet ou lotissement)', 'provenance': 'carte.url:type_lien'})
    # A2 — titre ; A3 — accroche si le titre ne dit rien
    titre, ptitre = _valeur(rec, 'titre')
    desc, pdesc = _valeur(rec, 'description')

    def signe(texte):
        t = norm(texte or '')
        if RE_ETAGE_VILLA.search(t):
            return '?', 'étage de villa (cas limite, règle P2)'
        app, autre = RE_APPART.search(t), RE_AUTRE.search(t)
        if autre and not app:
            return '-', f'autre type de bien : « {autre.group(1)} »'
        if autre and app:
            return '?', f'mots contradictoires : « {app.group(1)} » et « {autre.group(1)} »'
        if app:
            return '+', f'« {app.group(1)} »'
        return None, None

    t, detail = signe(titre)
    prov_t = ptitre
    if t is None:
        t, detail = signe(accroche(desc))
        prov_t = f'{pdesc} (accroche)'
    if t:
        ind.append({'regle': 'A2' if prov_t == ptitre else 'A3', 'sens': t, 'detail': detail, 'provenance': prov_t})
    # Sous-type (règle de périmètre P1 : duplex, triplex, penthouse, studio inclus mais marqués)
    m = RE_SOUS_TYPE.search(norm(f'{titre} {accroche(desc)} {_valeur(rec, "s_plus_n_champ")[0] or ""}'))
    sous_type = m.group(1) if m else None
    # Décision
    if t == '-' or (a == '-' and t != '+'):
        statut = 'non'
    elif a in ('+', None) and t in ('+', None) and (a == '+' or t == '+'):
        statut = 'oui'
    else:
        statut = 'a_verifier'
    return {'statut': statut, 'sous_type_texte': sous_type, 'indices': ind}


# ----------------------------------------------------------------------------- GRAND TUNIS
def controle_grand_tunis(rec):
    ind = []
    # G1 — gouvernorat structuré
    val, prov = _valeur(rec, 'gouvernorat')
    g_decl = gouvernorat_declare(val)
    if g_decl:
        ind.append({'regle': 'G1', 'sens': '+' if g_decl in GRAND_TUNIS else '-', 'detail': f'gouvernorat déclaré « {val} »', 'provenance': prov})
    # G2 — région du site (Tecnocasa « Grand Tunis »)
    reg, preg = _valeur(rec, 'region_site')
    g2 = None
    if reg:
        g2 = '+' if 'grand tunis' in norm(reg) else '-'
        ind.append({'regle': 'G2', 'sens': g2, 'detail': f'région du site « {reg} »', 'provenance': preg})
    # G3 — délégation / ville / quartier rapprochés du référentiel (hypothèse)
    deduits = []                       # (gouvernorat, localité, concept, provenance)
    for concept in ('delegation_ou_ville', 'quartier', 'localisation_affichee'):
        v, p = _valeur(rec, concept)
        if v:
            for cle, deleg, gouv in localites(v):
                deduits.append((gouv, cle, concept, p))
    g3 = None
    if deduits:
        hors = [d for d in deduits if not dans_perimetre(d[0])]
        g3 = '-' if hors and len(hors) == len(deduits) else '+' if not hors else '?'
        ind.append({'regle': 'G3', 'sens': g3, 'detail': 'localités du référentiel : ' + ', '.join(f'{c}→{g}' for g, c, _, _ in deduits),
                    'provenance': ', '.join(sorted({p for _, _, _, p in deduits}))})
    # G4 — localités citées dans le titre et l'accroche
    titre, ptitre = _valeur(rec, 'titre')
    desc, pdesc = _valeur(rec, 'description')
    cites = [(g, c) for c, _, g in localites(f'{titre or ""} | {accroche_sans_agence(desc)}')]
    hors_titre = [c for g, c in cites if not dans_perimetre(g)]
    if cites:
        ind.append({'regle': 'G4', 'sens': '?' if hors_titre else '+', 'detail': 'localités citées : ' + ', '.join(f'{c}→{g}' for g, c in cites),
                    'provenance': f'{ptitre} + {pdesc} (accroche)'})
    # Décision
    # v0.3 : une région du site hors Grand Tunis (G2 « - », ex. Tecnocasa « Sousse ») exclut l'annonce,
    # sauf si une localité du Grand Tunis la contredit (alors : à vérifier).
    if (g_decl and g_decl not in GRAND_TUNIS) or (not g_decl and (g3 == '-' or (g2 == '-' and g3 != '+'))):
        statut = 'non'
    elif hors_titre or (not g_decl and g2 is None and g3 is None) or (not g_decl and g2 == '-' and g3 == '+'):
        statut = 'a_verifier'
    else:
        statut = 'oui'
    # Gouvernorat de référence et conflit (signalé, n'exclut pas)
    # Référence : gouvernorat déclaré, sinon celui de la délégation/ville, sinon la première localité reconnue.
    # Les homonymes (« Tunis|Ben Arous ») sont ignorés ici.
    surs = [(g, c, k) for g, c, k, _ in deduits if '|' not in g]
    g_ref = g_decl or next((g for g, _, k in surs if k == 'delegation_ou_ville'), None) or (surs[0][0] if surs else None)
    autres = sorted({g for g, _, _ in surs} | {g for g, _ in cites if '|' not in g})
    homonymes = sorted({c for g, c, _, _ in deduits if '|' in g} | {c for g, c in cites if '|' in g})
    conflit = bool(g_ref) and any(g != g_ref for g in autres if g in GRAND_TUNIS)
    return {'statut': statut, 'gouvernorat_reference': g_ref, 'gouvernorats_cites': autres,
            'localites_homonymes': homonymes, 'conflit_gouvernorat': conflit, 'indices': ind}


# ----------------------------------------------------------------------------- PRIX : indices d'unité
RE_MONTANT = re.compile(r'(\d{1,3}(?:[ .]\d{3})+|\d+(?:[.,]\d+)?)\s*(mdt|md|mille dinars|mille|dt|tnd|dinars?)\b', re.I)


def _prix_numerique(rec):
    v, _ = _valeur(rec, 'prix')
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str):
        d = re.sub(r'[^\d]', '', v)
        return float(d) if d else None
    return None


def qualite_prix(rec, statut_vente):
    """Évalue la valeur du prix, SÉPARÉMENT de la transaction et du périmètre.

    Q1 catégorie de la valeur : absente (absent, non numérique, ≤ 10) | unite_ambigue (11–999 : milliers ou loyer)
       | ordre_de_loyer (1 000–29 999) | plausible_vente (≥ 30 000). Aucune conversion.
    Q2 le texte exprime un montant en milliers (mdt / md / mille).
    Q3 cohérence avec la transaction décidée par controle_vente() (lue, jamais modifiée).
    Statut : absent | a_verifier | exploitable. Ce statut ne change ni la décision vente ni la décision de périmètre.
    """
    v, prov = _valeur(rec, 'prix')
    p = _prix_numerique(rec)
    motifs = []
    if v is None or p is None or p <= 10:
        categorie = 'absente'
        motifs.append('aucun prix servi' if v is None else f'prix non numérique « {v} »' if p is None else f'valeur {p:g} ≤ 10 (factice probable)')
    elif p < 1000:
        categorie = 'unite_ambigue'
        motifs.append(f'valeur {p:g} < 1 000 : milliers de dinars ou loyer')
    elif p < 30000:
        categorie = 'ordre_de_loyer'
        motifs.append(f'valeur {p:g} entre 1 000 et 29 999 : ordre de grandeur d\'un loyer')
    else:
        categorie = 'plausible_vente'
    textes = ' '.join(str(_valeur(rec, c)[0] or '') for c in ('titre', 'description'))
    montants = [f'{m.group(1)} {m.group(2)}' for m in RE_MONTANT.finditer(re.sub(r'<[^>]+>', ' ', textes))]
    if any(re.search(r'\b(mdt|md|mille)\b', m, re.I) for m in montants):
        motifs.append('le texte exprime un montant en milliers (mdt / md / mille)')
    if statut_vente == 'oui' and categorie == 'ordre_de_loyer':
        motifs.append('incohérence : vente, mais prix de l\'ordre d\'un loyer')
    if statut_vente == 'non' and categorie == 'plausible_vente':
        motifs.append('incohérence : location, mais prix de l\'ordre d\'une vente')
    statut = 'absent' if categorie == 'absente' else 'exploitable' if categorie == 'plausible_vente' else 'a_verifier'
    return {'statut': statut, 'categorie_valeur': categorie, 'valeur_principale': v, 'provenance': prov,
            'devise_affichee': _valeur(rec, 'devise')[0], 'montants_cites_dans_le_texte': montants[:5], 'motifs': motifs}


# ----------------------------------------------------------------------------- cohérence entre informations
RE_SN = re.compile(r' s ?(?:\+|plus)? ?(\d) ')


def _nombre(rec, concept):
    v, _ = _valeur(rec, concept)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.search(r'\d+(?:[.,]\d+)?', str(v)) if v is not None else None
    return float(m.group(0).replace(',', '.')) if m else None


def coherence(rec):
    """Indices d'incohérence entre informations différentes (signalés, jamais corrigés)."""
    titre = _valeur(rec, 'titre')[0] or ''
    sn_champ = _valeur(rec, 's_plus_n_champ')[0]
    m = RE_SN.search(norm(sn_champ or '')) or RE_SN.search(norm(titre))
    n = int(m.group(1)) if m else None
    ch, pi = _nombre(rec, 'chambres'), _nombre(rec, 'pieces')
    p = _prix_numerique(rec)
    textes = ' '.join(str(_valeur(rec, c)[0] or '') for c in ('titre', 'description'))
    montants_dt = []
    for mt in re.finditer(r'(\d{1,3}(?:[ .]\d{3})+|\d{4,})\s*(?:dt|tnd|dinars?)\b', re.sub(r'<[^>]+>', ' ', textes), re.I):
        montants_dt.append(float(re.sub(r'[ .]', '', mt.group(1))))
    return {
        's_plus_n': n, 's_plus_n_provenance': 'champ' if sn_champ and RE_SN.search(norm(sn_champ)) else 'titre' if n is not None else None,
        'chambres_differe_de_n': (ch != n) if (n is not None and ch is not None) else None,
        'pieces_differe_de_n_plus_1': (pi != n + 1) if (n is not None and pi is not None) else None,
        'prix_texte_different': (p not in montants_dt) if (p and montants_dt and p >= 1000) else None,
        'montants_dt_cites': montants_dt[:5],
    }


# ----------------------------------------------------------------------------- assemblage
def controler(rec):
    v, a, g = controle_vente(rec), controle_appartement(rec), controle_grand_tunis(rec)
    statuts = (v['statut'], a['statut'], g['statut'])
    decision = 'exclure' if 'non' in statuts else 'retenir' if statuts == ('oui',) * 3 else 'a_verifier'
    q = qualite_prix(rec, v['statut'])
    rec['controles'] = {'version_regles': VERSION_REGLES, 'vente': v, 'appartement': a, 'grand_tunis': g,
                        'decision': decision,                 # décision de PÉRIMÈTRE (vente, appartement, Grand Tunis)
                        'qualite_prix': q,                    # évaluée à part : ne modifie pas la décision
                        'utilisable_modele': decision == 'retenir' and q['statut'] == 'exploitable',
                        'coherence': coherence(rec),
                        'conflits_emplacements': sorted(c for c, e in rec['variantes'].items() if e.get('conflit'))}
    return rec
