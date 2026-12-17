"""Tayara : pagination « …/l/<gouvernorat>/?page=N » ; une page au-delà de la fin ne contient aucune annonce."""
from collecte.spiders.base import SpiderAnnonces


class TayaraSpider(SpiderAnnonces):
    name = 'tayara'
    allowed_domains = ['tayara.tn']

    def url_page(self, url_depart, numero):
        return f'{url_depart}?page={numero}'
