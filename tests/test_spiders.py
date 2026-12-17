"""Tests hors ligne des spiders (aucune requête réseau) : pagination, limites, dédoublonnage, robots.txt."""
import json

import pytest
from scrapy.http import HtmlResponse, Request

from collecte.spiders.affare import AffareSpider
from collecte.spiders.menzili import MenziliSpider
from collecte.spiders.mubawab import MubawabSpider
from collecte.spiders.tayara import TayaraSpider
from collecte.spiders.tecnocasa import TecnocasaSpider


@pytest.mark.parametrize('spider,depart,attendu', [
    (MubawabSpider, 'https://www.mubawab.tn/fr/st/la-manouba/appartements-a-vendre',
     'https://www.mubawab.tn/fr/st/la-manouba/appartements-a-vendre:p:2'),
    (TayaraSpider, 'https://www.tayara.tn/listing/c/immobilier/appartements/l/tunis/',
     'https://www.tayara.tn/listing/c/immobilier/appartements/l/tunis/?page=2'),
    (TecnocasaSpider, 'https://www.tecnocasa.tn/vendre/appartement/nord-est-ne/grand-tunis.html',
     'https://www.tecnocasa.tn/vendre/appartement/nord-est-ne/grand-tunis.html/pag-2'),
    (MenziliSpider, 'https://www.menzili.tn/vente/appartement/tunis', 'https://www.menzili.tn/vente/appartement/tunis?page=2'),
    (AffareSpider, 'https://www.affare.tn/petites-annonces/tunis/vente-appartement',
     'https://www.affare.tn/petites-annonces/tunis/vente-appartement?o=2'),
])
def test_url_de_pagination(spider, depart, attendu):
    assert spider().url_page(depart, 2) == attendu


def test_exception_robots_seulement_pour_la_pagination_mubawab():
    s = MubawabSpider()
    s.conf['pagination_autorisee'] = True
    assert s.meta_page(2) == {'dont_obey_robotstxt': True}
    s.conf['pagination_autorisee'] = False
    assert s.meta_page(2) == {} and s.pagination_permise() is False
    assert TayaraSpider().meta_page(2) == {}


def test_pagination_mubawab_ne_depend_que_de_pagination_autorisee():
    s = MubawabSpider()
    s.conf['pagination_autorisee'] = True
    assert s.pagination_permise() is True
    s.conf['pagination_autorisee'] = False
    assert s.pagination_permise() is False


def test_configuration_livree_avec_pagination_mubawab():
    """Configuration du dépôt : pagination Mubawab activée (autorisation obtenue par le groupe)."""
    assert MubawabSpider().pagination_permise() is True


def page_tayara(ids, url='https://www.tayara.tn/listing/c/immobilier/appartements/l/tunis/'):
    hits = [{'id': i, 'title': f'A vendre S+2 {i}', 'price': 300000, 'description': '',
             'metadata': {'publishedOn': '2026-12-17T00:00:00Z', 'publisher': {'isShop': False}},
             'location': {'governorate': 'Tunis', 'delegation': 'La Marsa'}} for i in ids]
    nd = {'props': {'pageProps': {'searchedListingsAction': {'newHits': hits, 'totalHitsCount': len(ids)}}}}
    corps = f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(nd)}</script></body></html>'
    return HtmlResponse(url=url, body=corps.encode(), encoding='utf-8', request=Request(url))


def appeler(spider, ids, numero=1):
    depart = spider.departs[0]
    sorties = list(spider.parse_liste(page_tayara(ids, depart['url']), depart=depart, numero=numero))
    fiches = [r for r in sorties if r.callback == spider.parse_fiche]
    pages = [r for r in sorties if r.callback == spider.parse_liste]
    return fiches, pages


def test_arret_sur_page_repetee_par_le_site():
    """Même recherche : une page qui ne répète que des annonces déjà vues dans CETTE recherche arrête la pagination."""
    s = TayaraSpider(zones='Tunis')
    fiches, pages = appeler(s, ['a', 'b', 'c'])
    assert len(fiches) == 3 and len(pages) == 1 and pages[0].url.endswith('?page=2')
    fiches, pages = appeler(s, ['b', 'c'], numero=2)          # page répétée -> arrêt
    assert fiches == [] and pages == []
    assert s.bilan['repetitions_meme_recherche'] == 2 and s.bilan['doublons_ignores'] == 0
    assert 'page répétée' in s.bilan['arret_pagination'][-1]


def test_arret_sur_page_vide():
    s = TayaraSpider(zones='Tunis')
    appeler(s, ['a'])
    fiches, pages = appeler(s, [], numero=2)
    assert fiches == [] and pages == [] and 'vide' in s.bilan['arret_pagination'][-1]


def test_mode_listes_seulement_ne_demande_aucune_fiche():
    s = TayaraSpider(zones='Tunis', sans_fiches=1)
    fiches, pages = appeler(s, ['a', 'b'])
    assert fiches == [] and len(pages) == 1 and s.bilan['pages'][0]['nouvelles_pour_la_source'] == 2


def test_limite_d_annonces():
    s = TayaraSpider(zones='Tunis', limite_annonces=2)
    fiches, pages = appeler(s, ['a', 'b', 'c'])
    assert len(fiches) == 2 and pages == []


def test_limite_de_pages():
    s = TayaraSpider(zones='Tunis', limite_pages=1)
    fiches, pages = appeler(s, ['a', 'b'])
    assert len(fiches) == 2 and pages == []


def test_fin_de_pagination_affare_sans_liste():
    """Au-delà de la dernière page, affare.tn ne fournit plus « listeAnnonces » : 0 carte, pas d'erreur."""
    s = AffareSpider(zones='Tunis')
    url = s.departs[0]['url'] + '?o=30'
    nd = {'props': {'pageProps': {'ox': {'annonces': {'tout': 124}}}}}
    corps = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(nd)}</script>'
    sorties = list(s.parse_liste(HtmlResponse(url=url, body=corps.encode(), encoding='utf-8', request=Request(url)),
                                 depart=s.departs[0], numero=30))
    assert sorties == []


def test_annonce_retiree_signalee():
    """Pilote : une annonce Tayara retirée redirige vers une page de liste (pas d'adDetails)."""
    s = TayaraSpider()
    reponse = page_tayara(['x'], 'https://www.tayara.tn/item/6b2253ad83ada23b4719894d/')
    assert list(s.parse_fiche(reponse, carte={'id': 'x'})) == []
    assert s.bilan['annonces_indisponibles'][0]['motif'].startswith('page sans adDetails')


def test_zones_filtrees():
    assert [d['zone'] for d in MenziliSpider(zones='Ariana, Manouba').departs] == ['Ariana', 'Manouba']


def test_start_produit_les_requetes_de_depart():
    """Scrapy ≥ 2.13 appelle start() (et non plus start_requests) : défaut constaté lors du premier essai."""
    import asyncio

    async def lister(spider):
        return [r async for r in spider.start()]

    requetes = asyncio.run(lister(MenziliSpider()))
    assert [r.url for r in requetes] == [d['url'] for d in MenziliSpider().departs]
    assert all(r.callback.__name__ == 'parse_liste' for r in requetes)


def test_recherches_qui_se_recoupent_ne_s_arretent_pas_sur_des_doublons():
    """Zone B : page 1 entièrement composée d'annonces déjà découvertes dans la zone A, page 2 avec une nouvelle.

    La page de doublons ne doit pas arrêter la recherche B ; l'annonce nouvelle de la page 2 doit être demandée,
    et aucune fiche ne doit être demandée deux fois.
    """
    s = TayaraSpider(zones='Tunis,Ariana')
    zone_a, zone_b = s.departs

    def liste(depart, ids, numero):
        sorties = list(s.parse_liste(page_tayara(ids, depart['url']), depart=depart, numero=numero))
        return ([r for r in sorties if r.callback == s.parse_fiche], [r for r in sorties if r.callback == s.parse_liste])

    fiches, pages = liste(zone_a, ['a', 'b'], 1)
    assert len(fiches) == 2 and len(pages) == 1
    fiches, pages = liste(zone_b, ['a', 'b'], 1)           # que des doublons d'une autre recherche
    assert fiches == [] and len(pages) == 1, 'la recherche B ne doit pas s\'arrêter sur une page de doublons'
    fiches, pages = liste(zone_b, ['c'], 2)                # page suivante : une annonce nouvelle
    assert [f.url for f in fiches] == ['https://www.tayara.tn/item/c/'] and len(pages) == 1
    assert s.bilan['doublons_ignores'] == 2


def test_raison_d_arret_mubawab_sans_pagination():
    """Pagination désactivée (pagination_autorisee = false) : la raison d'arrêt doit le dire."""
    s = MubawabSpider(zones='La Manouba')
    s.conf['pagination_autorisee'] = False
    depart = s.departs[0]
    corps = '<div class="listingBox" linkref="https://www.mubawab.tn/fr/a/1/x"><input class="adId" value="1"></div>'
    url = depart['url']
    list(s.parse_liste(HtmlResponse(url=url, body=corps.encode(), encoding='utf-8', request=Request(url)), depart=depart, numero=1))
    assert 'pagination désactivée' in s.bilan['arret_pagination'][-1]


def test_complement_ne_redemande_pas_les_fiches_deja_exportees(tmp_path):
    """Complément : les annonces déjà exportées sont comptées comme découvertes mais leur fiche n'est pas redemandée,
    et elles ne bloquent pas la pagination (une page entièrement déjà exportée continue vers la suivante)."""
    export = tmp_path / 'tayara_complete_X.jsonl'
    export.write_text('\n'.join(json.dumps({'id_annonce': i}) for i in ['a', 'b', 'c']) + '\n', encoding='utf-8')
    s = TayaraSpider(zones='Tunis', deja_exportes=str(export))
    assert s.bilan['deja_exportes_connus'] == 3
    fiches, pages = appeler(s, ['a', 'b', 'c'])               # page 1 : tout est déjà exporté
    assert fiches == [] and len(pages) == 1                    # ... mais la pagination continue
    fiches, pages = appeler(s, ['c', 'd'], numero=2)           # page 2 : une seule annonce manque
    assert [f.cb_kwargs['carte']['id'] for f in fiches] == ['d'] and len(pages) == 1
    assert s.bilan['deja_exportes_ignores'] == 3 and s.bilan['fiches_demandees'] == 1
    assert sum(p['nouvelles_pour_la_source'] for p in s.bilan['pages']) == 4   # annonces distinctes découvertes


def test_complement_identifiants_numeriques(tmp_path):
    """Les identifiants des cartes et ceux de l'export sont comparés comme chaînes (affare, Tecnocasa : entiers)."""
    export = tmp_path / 'x.jsonl'
    export.write_text(json.dumps({'id_annonce': '7'}) + '\n', encoding='utf-8')
    s = TayaraSpider(zones='Tunis', deja_exportes=str(export))
    fiches, _ = appeler(s, [7, 8])
    assert [f.cb_kwargs['carte']['id'] for f in fiches] == [8]


def test_delai_propre_a_mubawab():
    """config : délai de 5 s pour Mubawab (429 à 2 s), délai commun pour les autres sources."""
    from scrapy.settings import Settings
    reglages = Settings({'DOWNLOAD_DELAY': 2})
    MubawabSpider.update_settings(reglages)
    assert reglages.getfloat('DOWNLOAD_DELAY') == 5
    reglages = Settings({'DOWNLOAD_DELAY': 2})
    TayaraSpider.update_settings(reglages)
    assert reglages.getfloat('DOWNLOAD_DELAY') == 2


def test_fiches_non_filtrees_par_scrapy():
    """Une fiche redirigée vers une page déjà visitée ne doit pas être écartée en silence par le filtre de Scrapy."""
    s = TayaraSpider(zones='Tunis')
    fiches, _ = appeler(s, ['a', 'b'])
    assert fiches and all(f.dont_filter for f in fiches)


def test_fiche_redirigee_vers_une_liste_est_indisponible():
    s = MubawabSpider()
    fiche = 'https://www.mubawab.tn/fr/a/8449232/vend-appartement'
    liste = s.conf['departs'][2]['url']
    rep = HtmlResponse(url=liste, body=b'<html></html>', request=Request(liste, meta={'redirect_urls': [fiche]}))
    assert list(s.parse_fiche(rep, carte={'id': '8449232'})) == []
    assert s.bilan['annonces_indisponibles'][-1] == {'url': fiche, 'motif': 'redirection vers une page de liste (annonce retirée)'}
    accueil = HtmlResponse(url='https://www.mubawab.tn/fr', body=b'<html></html>',
                           request=Request('https://www.mubawab.tn/fr', meta={'redirect_urls': [fiche]}))
    assert list(s.parse_fiche(accueil, carte={'id': '8449232'})) == [] and len(s.bilan['annonces_indisponibles']) == 2
