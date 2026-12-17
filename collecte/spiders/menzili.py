"""Menzili : pagination « …/vente/appartement/<gouvernorat>?page=N ».

Les pages contiennent aussi des annonces mises en avant, répétées d'une page à l'autre : elles sont
dédoublonnées, et la pagination s'arrête sur une page sans annonce nouvelle.
"""
from collecte.spiders.base import SpiderAnnonces


class MenziliSpider(SpiderAnnonces):
    name = 'menzili'
    allowed_domains = ['menzili.tn']

    def url_page(self, url_depart, numero):
        return f'{url_depart}?page={numero}'
