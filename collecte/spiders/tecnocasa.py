"""Tecnocasa : pagination « …/grand-tunis.html/pag-N »."""
from collecte.spiders.base import SpiderAnnonces


class TecnocasaSpider(SpiderAnnonces):
    name = 'tecnocasa'
    allowed_domains = ['tecnocasa.tn']

    def url_page(self, url_depart, numero):
        return f'{url_depart}/pag-{numero}'
