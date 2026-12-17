"""Outils communs à l'exploration : chargement des pages, décodage, transformations techniques.

Transformations techniques appliquées pendant l'extraction (documentées dans
docs/03_schema_collecte.md, section « Transformations ») :

T1  Décodage UTF-8 de la réponse HTTP.
T2  Analyse HTML (lxml via parsel) ; les entités HTML (&quot; &amp;…) sont décodées par l'analyseur.
T3  Décodage JSON des blocs embarqués (JSON-LD, __NEXT_DATA__, attribut Vue :estate).
    Les nombres JSON restent des nombres, les chaînes restent des chaînes.
T4  Normalisation des espaces des textes lus dans le HTML : suites d'espaces, tabulations
    et retours à la ligne remplacées par une espace, puis suppression aux extrémités.
    Ne s'applique PAS aux chaînes issues du JSON (descriptions conservées avec leurs sauts de ligne).
T5  Masquage des numéros de téléphone et e-mails dans les textes libres (irréversible,
    protection des données personnelles).
T6  Suppression des clés JSON contenant des données personnelles (téléphones, noms, e-mails, IP).

Aucune conversion d'unité, aucune conversion texte -> nombre, aucune déduction métier n'est faite ici.
"""
import json
import re
from pathlib import Path

from parsel import Selector

PAQUET = Path(__file__).resolve().parent   # dossier du paquet immo/ (référentiel de localités)

# Clés JSON supprimées (T6). Les indicateurs non nominatifs (isShop, type d'annonceur) sont gardés à part.
CLES_PERSONNELLES = {
    'phone', 'phonenumber', 'numero', 'numeroWhatsApp', 'prefix', 'ip', 'email', 'login',
    'fullname', 'avatar', 'user', 'adUserData', 'boutique', 'publisher', 'agency', 'seller',
    'user_id', 'kcid',
}
# Téléphones tunisiens (8 chiffres, éventuellement groupés, préfixe +216/00216) et e-mails (T5).
# Formats couverts : 22222222, 22 222 222, 22.222.222, 22 22 22 22, +216 55 555 555, +21655555555, 0021655555555.
# Un montant suivi d'une devise (« 13 000 000 DT ») n'est pas masqué.
# Correctif 17/12/2026 : la condition « pas de caractère de mot avant » est placée AVANT le préfixe international ;
# placée après, elle échouait sur « +21655555555 » (le 5 suit le 6 de 216) et le numéro n'était pas masqué.
_RE_TEL = re.compile(
    r'(?<![\w+])(?:(?:\+|00)\s?216[\s.-]?)?(?:\d{2}[\s.-]?\d{3}[\s.-]?\d{3}|\d{2}(?:[\s.-]?\d{2}){3})(?![\w])'
    r'(?!\s*(?:DT|TND|MD|mdt|md|dinars?|mille)\b)', re.I)
_RE_MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')


def selecteur(texte):
    """T2 : Selector parsel à partir du texte HTML d'une page (fichier en cache ou réponse Scrapy).

    La déclaration XML en tête des pages Mubawab (XHTML) empêche lxml de lire le document : on la retire.
    """
    texte = re.sub(r'^\s*<\?xml[^>]*\?>', '', texte)
    return Selector(text=texte, type='html')


def charger_html(chemin):
    """T1 + T2 : lit un fichier HTML (UTF-8) et renvoie un Selector parsel."""
    return selecteur(Path(chemin).read_text(encoding='utf-8', errors='replace'))


def texte_normalise(sel):
    """T4 : texte d'un nœud HTML, espaces normalisés. Renvoie None si vide."""
    if sel is None:
        return None
    t = re.sub(r'\s+', ' ', ' '.join(sel.css('::text').getall())).strip()
    return t or None


# Le masquage T5 ne s'applique qu'aux champs de texte libre (jamais aux identifiants, URL, dates, nombres).
MARQUEURS_TEXTE_LIBRE = ('description', 'title', 'titre', 'name', 'h1', 'h2', 'h3', 'listingTit', 'listingP',
                         'blockProp', 'Description', 'adresse', 'disponible', 'localisation', 'subtitle',
                         'orangeTit', 'greyTit', 'listingH3', 'slogan')


def est_texte_libre(provenance):
    return any(m in provenance for m in MARQUEURS_TEXTE_LIBRE)


# T5 appliqué aux URL : un numéro mis dans le titre se retrouve dans le segment « slug » de l'URL
# (« …-tel-55-555-555 », « …-s3-55555555 »). Seuls les segments contenant des lettres sont examinés (jamais un
# segment purement numérique, qui est un identifiant) ; 8 chiffres, séparés ou non par - _ . , commençant par un
# préfixe tunisien (2, 3, 4, 5, 7, 9), éventuellement précédés de 216. L'identifiant de l'annonce n'est jamais masqué.
# Le numéro doit former des mots entiers du slug (jamais collé à des lettres : identifiants hexadécimaux Tayara).
# Ni des chiffres d'un caractère encodé (« %E2%9C%85-350-000-dt »), ni un montant suivi d'une devise.
_RE_TEL_URL = re.compile(r'(?<![0-9A-Za-z%])(?:216[-_.]?)?[2-57-9][0-9](?:[-_.]?[0-9]){6}(?![0-9A-Za-z])'
                         r'(?![-_.]?(?:dt|tnd|md|mdt|dinars?|mille)(?![a-z]))', re.I)


def masquer_url(url, ident=None):
    """Remplace par <TEL> un numéro de téléphone présent dans le texte d'une URL (T5)."""
    if not isinstance(url, str):
        return url
    debut, sep, reste = url.partition('://')
    if not sep:
        debut, reste = '', url
    hote, _, chemin = reste.partition('/')

    def segment(seg):
        if not re.search(r'[A-Za-z]', seg) or seg == str(ident):
            return seg
        return _RE_TEL_URL.sub(lambda m: m.group(0) if re.sub(r'\D', '', m.group(0)) == str(ident) else '<TEL>', seg)

    chemin = '/'.join(segment(x) for x in chemin.split('/'))
    return f"{debut}{sep}{hote}/{chemin}" if (chemin or reste.endswith('/')) else url


def est_url(provenance):
    return any(m in provenance for m in ('href', 'detail_url', 'url', 'slug'))


def masquer(texte):
    """T5 : remplace téléphones et e-mails par <TEL> / <EMAIL>."""
    if not isinstance(texte, str):
        return texte
    return _RE_TEL.sub('<TEL>', _RE_MAIL.sub('<EMAIL>', texte))


def sans_donnees_personnelles(obj):
    """T6 : copie d'un objet JSON sans les clés personnelles (récursif)."""
    if isinstance(obj, dict):
        return {k: sans_donnees_personnelles(v) for k, v in obj.items() if k not in CLES_PERSONNELLES}
    if isinstance(obj, list):
        return [sans_donnees_personnelles(x) for x in obj]
    return obj


def next_data(sel):
    """T3 : contenu JSON de <script id="__NEXT_DATA__"> (Next.js), ou None."""
    brut = sel.css('script#__NEXT_DATA__::text').get()
    return json.loads(brut) if brut else None


def blocs_jsonld(sel):
    """T3 : liste des blocs JSON-LD décodés (strict=False : certains contiennent des retours à la ligne bruts)."""
    blocs = []
    for brut in sel.css('script[type="application/ld+json"]::text').getall():
        try:
            blocs.append(json.loads(brut, strict=False))
        except json.JSONDecodeError:
            pass
    return blocs


def json_attribut(noeud, nom):
    """T3 : décode un attribut contenant du JSON (ex. :estate de Tecnocasa ; entités déjà décodées par T2)."""
    brut = noeud.attrib.get(nom)
    return json.loads(brut) if brut else None


def aplatir(obj, prefixe, sortie, ignorer=()):
    """Aplatit un JSON en chemins pointés « prefixe.cle.souscle ».

    Les listes de scalaires sont gardées telles quelles ; les listes d'objets sont ignorées ici
    (elles sont traitées explicitement par les extracteurs quand elles sont utiles).
    """
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ignorer or k in CLES_PERSONNELLES:
                continue
            aplatir(v, f'{prefixe}.{k}', sortie, ignorer)
    elif isinstance(obj, list):
        if obj and all(not isinstance(x, (dict, list)) for x in obj):
            sortie[prefixe] = obj
    elif obj is not None and obj != '':
        sortie[prefixe] = obj
    return sortie
