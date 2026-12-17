"""Mubawab : pagination « …/appartements-a-vendre:p:N ».

robots.txt interdit « /*: » : les pages ≥ 2 ne sont demandées que si [sources.mubawab] pagination_autorisee = true
(autorisation obtenue par le groupe). L'exception robots.txt est posée sur ces seules requêtes.
Sinon : première page de chaque recherche seulement.
"""
from collecte.spiders.base import SpiderAnnonces


class MubawabSpider(SpiderAnnonces):
    name = 'mubawab'
    allowed_domains = ['mubawab.tn']

    def url_page(self, url_depart, numero):
        return f'{url_depart}:p:{numero}'

    def pagination_permise(self):
        return bool(self.conf.get('pagination_autorisee'))

    def raison_pagination_refusee(self):
        return 'pagination désactivée (robots.txt « Disallow: /*: », pagination_autorisee = false) — page 1 seulement'

    def meta_page(self, numero):
        return {'dont_obey_robotstxt': True} if self.pagination_permise() else {}
