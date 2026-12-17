"""Pipelines : contrôles (immo.controles) puis export JSONL daté + résumé _meta.json par source."""
import json
from collections import Counter

from scrapy import signals
from datetime import datetime, timezone

from collecte.config import PROJET
from immo.controles import VERSION_REGLES, controler
from immo.enregistrement import VERSION_SCHEMA, maintenant
from immo.extraction import VERSION_EXTRACTEUR


class ControlesPipeline:
    """Ajoute le bloc « controles » (interprétations versionnées). Aucune annonce n'est supprimée."""

    def process_item(self, item):
        return controler(item)


class ExportPipeline:
    """Écrit une annonce par ligne dans <dossier>/<source>/<source>_<mode>_<horodatage>.jsonl."""

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.crawler = crawler      # Scrapy ≥ 2.20 : le spider est lu sur le crawler, plus passé en argument
        # Le résumé est écrit à la fermeture du spider, quand Scrapy connaît la raison de fin.
        crawler.signals.connect(pipeline.ecrire_resume, signal=signals.spider_closed)
        return pipeline

    def open_spider(self):
        spider = self.crawler.spider
        self.mode = spider.settings.get('COLLECTE_MODE') or 'complete'
        self.horodatage = spider.settings.get('COLLECTE_HORODATAGE') or datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
        dossier = spider.conf_globale['dossier_essai' if self.mode == 'essai' else 'dossier_complete']
        self.dossier = PROJET / dossier / spider.name
        self.dossier.mkdir(parents=True, exist_ok=True)
        suffixe = '-listes' if spider.sans_fiches else ('-complement' if spider.fichiers_deja_exportes else '')
        self.base = f'{spider.name}_{self.mode}{suffixe}_{self.horodatage}'
        # Mode « listes seulement » (essai de pagination) : aucune annonce, seulement le résumé.
        self.fichier = None if spider.sans_fiches else open(self.dossier / f'{self.base}.jsonl', 'w', encoding='utf-8')
        self.debut = maintenant()
        self.decisions, self.qualite_prix = Counter(), Counter()
        spider.logger.info('export : %s', self.dossier / self.base)

    def process_item(self, item):
        spider = self.crawler.spider
        self.fichier.write(json.dumps(item, ensure_ascii=False) + '\n')
        spider.bilan['fiches_exportees'] += 1
        self.decisions[item['controles']['decision']] += 1
        self.qualite_prix[item['controles']['qualite_prix']['statut']] += 1
        return item

    def close_spider(self):
        if self.fichier:
            self.fichier.close()

    def ecrire_resume(self, spider, reason):
        stats = spider.crawler.stats.get_stats()
        meta = {
            'source': spider.name, 'mode': self.mode, 'horodatage': self.horodatage,
            'debut': self.debut, 'fin': maintenant(), 'raison_fin': reason,
            'versions': {'schema': VERSION_SCHEMA, 'extracteur': VERSION_EXTRACTEUR, 'regles': VERSION_REGLES},
            'parametres': {
                'delai_s': spider.settings.getfloat('DOWNLOAD_DELAY'),
                'requetes_simultanees_par_site': spider.settings.getint('CONCURRENT_REQUESTS_PER_DOMAIN'),
                'limite_annonces': spider.limite_annonces, 'limite_pages_par_depart': spider.limite_pages,
                'robots_txt': 'respecté' + (' sauf pages :p:N (autorisation du groupe)'
                                            if spider.name == 'mubawab' and spider.pagination_permise() else ''),
            },
            'departs': spider.departs,
            'sans_fiches': spider.sans_fiches,
            'complement_de': spider.fichiers_deja_exportes,
            # Couverture par recherche : compteur annoncé par le site (ESTIMATION) / annonces distinctes vues
            'couverture_par_recherche': {
                d['zone']: {'compteur_site': spider.bilan['compteurs_site'].get(d['zone']),
                            'annonces_distinctes_vues': len(spider.vus_par_recherche[d['zone']]),
                            'pages_lues': sum(1 for x in spider.bilan['pages'] if x['zone'] == d['zone'])}
                for d in spider.departs},
            'pages': spider.bilan['pages'],
            'bilan': {k: v for k, v in spider.bilan.items() if not isinstance(v, (list, dict))},
            'decisions_perimetre': dict(self.decisions),
            'qualite_prix': dict(self.qualite_prix),
            'arret_pagination': spider.bilan['arret_pagination'],
            'annonces_indisponibles': spider.bilan['annonces_indisponibles'],
            'erreurs': spider.bilan['erreurs'],
            'stats_scrapy': {k: stats[k] for k in ('downloader/request_count', 'downloader/response_count',
                                                     'retry/count', 'robotstxt/forbidden', 'elapsed_time_seconds')
                             if k in stats}
                            | {k: v for k, v in stats.items() if k.startswith(('downloader/response_status_count/',
                                                                                  'retry/reason_count/', 'retry_after/',
                                                                                  'dupefilter/'))},
        }
        (self.dossier / f'{self.base}_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1, default=str),
                                                             encoding='utf-8')
        spider.logger.info('bilan %s : %s', spider.name, meta['bilan'] | {'decisions': meta['decisions_perimetre']})
