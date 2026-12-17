"""affare.tn : pagination « …/vente-appartement?o=N » (« ?page=N » est ignoré par le site)."""
from collecte.spiders.base import SpiderAnnonces


class AffareSpider(SpiderAnnonces):
    name = 'affare'
    allowed_domains = ['affare.tn']

    def url_page(self, url_depart, numero):
        return f'{url_depart}?o={numero}'
