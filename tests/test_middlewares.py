"""Tests hors ligne du respect de Retry-After (aucune requête réseau)."""
from datetime import datetime, timezone
from types import SimpleNamespace

from scrapy.http import Request, Response
from scrapy.settings import Settings
from scrapy.statscollectors import MemoryStatsCollector

from collecte import middlewares
from collecte.middlewares import RespecterRetryAfter, duree_retry_after


def test_duree_retry_after():
    assert duree_retry_after(b'593') == 593
    assert duree_retry_after(' 60 ') == 60
    t0 = datetime(2026, 12, 17, 11, 0, 0, tzinfo=timezone.utc)
    assert duree_retry_after('Thu, 17 Dec 2026 11:10:00 GMT', maintenant=t0) == 600
    assert duree_retry_after(None) is None and duree_retry_after('demain') is None


class Moteur:
    def __init__(self):
        self.pauses = self.reprises = 0

    def pause(self):
        self.pauses += 1

    def unpause(self):
        self.reprises += 1


def mw(monkeypatch):
    rappels = []
    monkeypatch.setattr(middlewares.reactor, 'callLater', lambda d, f: rappels.append((d, f)))
    journal = SimpleNamespace(warning=lambda *a: None, info=lambda *a: None)
    crawler = SimpleNamespace(engine=Moteur(), spider=SimpleNamespace(logger=journal))
    crawler.stats = MemoryStatsCollector(SimpleNamespace(settings=Settings({'STATS_DUMP': False})))
    return RespecterRetryAfter(crawler), crawler, rappels


def reponse(statut, retry_after=None, url='https://www.mubawab.tn/fr/a/1/x'):
    entetes = {'Retry-After': retry_after} if retry_after else {}
    return Response(url, status=statut, headers=entetes, request=Request(url))


def test_429_met_en_pause_puis_reessaie(monkeypatch):
    m, crawler, rappels = mw(monkeypatch)
    req = Request('https://www.mubawab.tn/fr/a/1/x')
    r = m.process_response(req, reponse(429, '593'))
    assert isinstance(r, Request) and r.url == req.url and r.dont_filter and r.meta['tentatives_retry_after'] == 1
    assert crawler.engine.pauses == 1 and rappels[0][0] == 593
    m.process_response(req, reponse(429, '593'))              # pendant la pause : pas de seconde pause
    assert crawler.engine.pauses == 1 and len(rappels) == 1
    rappels[0][1]()                                            # fin de la pause
    assert crawler.engine.reprises == 1 and not m.pause_en_cours
    assert crawler.stats.get_value('retry_after/secondes') == 593


def test_pause_par_defaut_et_plafond(monkeypatch):
    m, _, rappels = mw(monkeypatch)
    m.process_response(Request('https://a.tn/1'), reponse(429))
    assert rappels[-1][0] == middlewares.PAUSE_PAR_DEFAUT_S
    m.pause_en_cours = False
    m.process_response(Request('https://a.tn/1'), reponse(429, '99999'))
    assert rappels[-1][0] == middlewares.PAUSE_MAX_S


def test_abandon_apres_le_nombre_maximal_de_tentatives(monkeypatch):
    m, crawler, _ = mw(monkeypatch)
    req = Request('https://a.tn/1', meta={'tentatives_retry_after': middlewares.TENTATIVES_MAX})
    rep = reponse(429, '10')
    assert m.process_response(req, rep) is rep and crawler.stats.get_value('retry_after/abandons') == 1


def test_autres_reponses_inchangees(monkeypatch):
    m, crawler, _ = mw(monkeypatch)
    for statut in (200, 404, 503):                            # 503 sans Retry-After : RetryMiddleware
        rep = reponse(statut)
        assert m.process_response(Request('https://a.tn/1'), rep) is rep
    assert crawler.engine.pauses == 0
