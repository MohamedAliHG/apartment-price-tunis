"""Assemblage d'un enregistrement brut au format du schéma de collecte (docs/03_schema_collecte.md).

    source, id_annonce, url, collecte{...}, champs{provenance: valeur}, variantes{concept: ...}, images[]
Les contrôles sont ajoutés ensuite par immo.controles.controler().
"""
from datetime import datetime, timezone

from .commun import masquer_url
from .extraction import VERSION_EXTRACTEUR
from .variantes import regrouper

VERSION_SCHEMA = '0.2'


def maintenant():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def assembler(source, id_annonce, url, champs_carte, champs_fiche, images, collecte):
    """Réunit carte et fiche. Les champs de la fiche s'ajoutent à ceux de la carte (provenances distinctes)."""
    champs = dict(champs_carte or {})
    champs.update(champs_fiche or {})
    return {
        'version_schema': VERSION_SCHEMA,
        'source': source,
        'id_annonce': id_annonce,
        'url': masquer_url(url, id_annonce),          # T5 : numéro éventuellement présent dans le slug
        'collecte': {**collecte, 'version_extracteur': VERSION_EXTRACTEUR, 'date_extraction': maintenant()},
        'champs': champs,
        'variantes': regrouper(source, champs),
        'images': images or [],
    }
