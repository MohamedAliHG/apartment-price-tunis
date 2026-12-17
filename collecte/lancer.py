"""Lance un ou plusieurs spiders avec un horodatage et un journal communs.

Depuis la racine du projet :
    .venv/bin/python -m collecte.lancer --essai                       # essai : 3 annonces, 1 page, toutes les sources
    .venv/bin/python -m collecte.lancer tayara --essai --limite-annonces 10
    .venv/bin/python -m collecte.lancer menzili --essai --listes-seulement --limite-pages 8   # essai de pagination
    .venv/bin/python -m collecte.lancer --complete                    # collecte complète (≈ 2 h 30, voir docs/05)
    .venv/bin/python -m collecte.lancer menzili affare --complete
    .venv/bin/python -m collecte.lancer mubawab --complete \
        --complement-de data/raw/mubawab/mubawab_complete_<horodatage>.jsonl --arret-inactivite 1200
        # complément : relit toutes les listes, ne redemande pas les fiches déjà exportées ;
        # export séparé mubawab_complete-complement_<horodatage>.jsonl (l'export précédent n'est pas modifié)

Les sources tournent en parallèle (sites différents) ; chaque site reçoit une requête à la fois,
avec le délai de config/collecte.toml. Sorties : data/raw/ (complète) ou data/essais/ (essai),
journal dans <dossier>/journaux/collecte_<mode>_<horodatage>.log.
"""
import argparse
from pathlib import Path
from datetime import datetime, timezone

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from collecte.config import PROJET, charger_config

SOURCES = ['mubawab', 'tayara', 'tecnocasa', 'menzili', 'affare']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('sources', nargs='*', default=[], help=f'sources parmi {", ".join(SOURCES)} (par défaut : toutes)')
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--essai', action='store_true', help='petit volume, exports dans data/essais/')
    mode.add_argument('--complete', action='store_true', help='collecte complète, exports dans data/raw/')
    p.add_argument('--limite-annonces', type=int, default=None, help='fiches max par source')
    p.add_argument('--limite-pages', type=int, default=None, help='pages de liste max par départ')
    p.add_argument('--zones', default=None, help='zones à collecter, séparées par des virgules')
    p.add_argument('--listes-seulement', action='store_true',
                   help='essai de pagination : pages de liste seulement, aucune fiche (avec --essai)')
    p.add_argument('--complement-de', action='append', default=[], metavar='EXPORT_JSONL',
                   help='collecte de complément (une seule source) : fiches de cet export non redemandées')
    p.add_argument('--arret-inactivite', type=int, default=0, metavar='S',
                   help='ferme proprement un spider qui n\'exporte aucune fiche pendant S secondes (0 = désactivé)')
    a = p.parse_args()
    if a.listes_seulement and not a.essai:
        p.error('--listes-seulement s\'utilise avec --essai')
    if a.complement_de and (len(a.sources) != 1 or a.listes_seulement):
        p.error('--complement-de s\'utilise avec une seule source et sans --listes-seulement')
    for f in a.complement_de:
        if not (PROJET / f).exists() and not Path(f).exists():
            p.error(f'export introuvable : {f}')
    inconnues = set(a.sources) - set(SOURCES)
    if inconnues:
        p.error(f'sources inconnues : {", ".join(sorted(inconnues))}')

    conf = charger_config()['collecte']
    nom_mode = 'essai' if a.essai else 'complete'
    limite_annonces = a.limite_annonces if a.limite_annonces is not None else (3 if a.essai and not a.listes_seulement else 0)
    limite_pages = a.limite_pages if a.limite_pages is not None else (1 if a.essai else 0)
    horodatage = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    journaux = PROJET / conf['dossier_essai' if a.essai else 'dossier_complete'] / 'journaux'
    journaux.mkdir(parents=True, exist_ok=True)

    reglages = get_project_settings()
    reglages.set('COLLECTE_MODE', nom_mode)
    reglages.set('COLLECTE_HORODATAGE', horodatage)
    reglages.set('LOG_FILE', str(journaux / f'collecte_{nom_mode}_{horodatage}.log'))
    if a.arret_inactivite:
        reglages.set('CLOSESPIDER_TIMEOUT_NO_ITEM', a.arret_inactivite)
    processus = CrawlerProcess(reglages)
    for source in a.sources or SOURCES:
        processus.crawl(source, limite_annonces=limite_annonces, limite_pages=limite_pages, zones=a.zones,
                        sans_fiches=int(a.listes_seulement), deja_exportes=','.join(a.complement_de) or None)
    print(f'Collecte {nom_mode} {horodatage} : {", ".join(a.sources or SOURCES)} — journal : {journaux}')
    processus.start()


if __name__ == '__main__':
    main()
