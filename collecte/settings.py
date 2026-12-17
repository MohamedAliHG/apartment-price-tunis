"""Réglages Scrapy, tirés de config/collecte.toml."""
from collecte.config import charger_config

_C = charger_config()['collecte']

BOT_NAME = 'collecte'
SPIDER_MODULES = ['collecte.spiders']
NEWSPIDER_MODULE = 'collecte.spiders'

# Politesse et respect des sites
ROBOTSTXT_OBEY = True                       # exception ciblée : pages « :p:N » de Mubawab (meta dont_obey_robotstxt)
DOWNLOAD_DELAY = _C['delai_s']
DOWNLOAD_DELAY_JITTER = 0.5                  # délai réel entre 0,5 et 1,5 fois DOWNLOAD_DELAY (Scrapy ≥ 2.20)
CONCURRENT_REQUESTS_PER_DOMAIN = _C['requetes_simultanees_par_site']
CONCURRENT_REQUESTS = 8                      # plusieurs sources en parallèle, une requête à la fois par site
USER_AGENT = _C['user_agent']
COOKIES_ENABLED = False
TELNETCONSOLE_ENABLED = False

# Erreurs réseau
DOWNLOAD_TIMEOUT = _C['delai_attente_s']
RETRY_ENABLED = True
RETRY_TIMES = _C['nouvelles_tentatives']
RETRY_HTTP_CODES = [408, 500, 502, 503, 504, 522, 524]   # 429 retiré : géré par RespecterRetryAfter
DOWNLOADER_MIDDLEWARES = {
    # 560 : voit la réponse avant le RetryMiddleware (550) ; pause pendant la durée Retry-After puis nouvelle tentative
    'collecte.middlewares.RespecterRetryAfter': 560,
}
HTTPERROR_ALLOWED_CODES = [404, 410]         # transmis au spider pour être journalisés comme « annonce indisponible »

# Contrôles puis export
ITEM_PIPELINES = {
    'collecte.pipelines.ControlesPipeline': 100,
    'collecte.pipelines.ExportPipeline': 200,
}

LOG_LEVEL = 'INFO'
FEED_EXPORT_ENCODING = 'utf-8'
REQUEST_FINGERPRINTER_IMPLEMENTATION = '2.7'

# Paramètres propres au projet (lus par les spiders et les pipelines)
COLLECTE_MODE = 'complete'                   # « complete » ou « essai » (remplacé par collecte/lancer.py)
COLLECTE_HORODATAGE = None                   # fixé par collecte/lancer.py pour tous les fichiers d'une exécution
