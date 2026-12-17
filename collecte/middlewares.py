"""Respect de l'en-tête Retry-After (réponses 429 « Too Many Requests » et 503).

Scrapy réessaie les 429 sans attendre : pendant la collecte complète du 17/12/2026, Mubawab a répondu
1 152 fois 429 (avec « retry-after: 593 ») et les nouvelles tentatives partaient au délai normal.
Ce middleware met le spider en pause pendant la durée demandée par le site, puis réessaie la même requête.
Chaque spider a son propre moteur : la pause ne touche que la source concernée.
"""
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

from twisted.internet import reactor

PAUSE_PAR_DEFAUT_S = 600        # 429 sans Retry-After
PAUSE_MAX_S = 3600              # garde-fou si le site demande plus
TENTATIVES_MAX = 6              # au-delà, la réponse est transmise (erreur journalisée par le spider)


def duree_retry_after(valeur, maintenant=None):
    """Retry-After en secondes (nombre de secondes ou date HTTP), None si absent ou illisible."""
    if not valeur:
        return None
    valeur = valeur.decode('latin-1') if isinstance(valeur, bytes) else str(valeur)
    valeur = valeur.strip()
    if valeur.isdigit():
        return int(valeur)
    try:
        date = parsedate_to_datetime(valeur)
    except (TypeError, ValueError):
        return None
    maintenant = maintenant or datetime.now(timezone.utc)
    return max(0, int((date - maintenant).total_seconds()))


class RespecterRetryAfter:
    CODES = (429, 503)

    def __init__(self, crawler):
        self.crawler = crawler
        self.pause_en_cours = False

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    def process_response(self, request, response):
        if response.status not in self.CODES:
            return response
        stats = self.crawler.stats
        if response.status == 503 and not response.headers.get('Retry-After'):
            return response                         # 503 ordinaire : laissé au RetryMiddleware
        tentatives = request.meta.get('tentatives_retry_after', 0)
        if tentatives >= TENTATIVES_MAX:
            stats.inc_value('retry_after/abandons')
            return response
        demande = duree_retry_after(response.headers.get('Retry-After'))
        pause = min(PAUSE_MAX_S, demande if demande is not None else PAUSE_PAR_DEFAUT_S)
        stats.inc_value('retry_after/reponses')
        if not self.pause_en_cours:
            self.pause_en_cours = True
            stats.inc_value('retry_after/pauses')
            stats.inc_value('retry_after/secondes', pause)
            self.crawler.spider.logger.warning(
                'HTTP %s (Retry-After : %s) : pause de %s s avant de reprendre', response.status,
                demande if demande is not None else 'absent', pause)
            self.crawler.engine.pause()
            reactor.callLater(pause, self.reprendre)
        nouvelle = request.replace(dont_filter=True)
        nouvelle.meta['tentatives_retry_after'] = tentatives + 1
        return nouvelle

    def reprendre(self):
        self.pause_en_cours = False
        self.crawler.engine.unpause()
        self.crawler.spider.logger.info('reprise après la pause demandée par le site')
