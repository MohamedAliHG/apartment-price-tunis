"""Logique commune des spiders : découverte des annonces, pagination, limites, fiches, erreurs.

Chaque spider de source ne définit que son nom et la construction de l'URL d'une page de liste.
L'extraction et l'assemblage viennent du paquet partagé immo/ (mêmes fonctions que l'exploration).
"""
import json
from collections import defaultdict
from pathlib import Path

import scrapy

from collecte.config import PROJET, charger_config
from immo.commun import selecteur
from immo.enregistrement import maintenant
from immo.enregistrement import assembler
from immo.extraction import AnnonceIndisponible, cartes_de_la_liste, compteur_annonces, extraire_fiche


def lire_identifiants(fichiers):
    """Identifiants (id_annonce) des exports JSONL donnés, relatifs à la racine du projet ou absolus."""
    ids = set()
    for f in fichiers:
        chemin = Path(f) if Path(f).is_absolute() else PROJET / f
        with chemin.open(encoding='utf-8') as fh:
            for ligne in fh:
                ids.add(str(json.loads(ligne)['id_annonce']))
    return ids


class SpiderAnnonces(scrapy.Spider):
    """Spider générique. Arguments (scrapy crawl … -a nom=valeur, ou collecte/lancer.py) :

    limite_annonces : nombre maximal de fiches demandées pour la source (0 = config)
    limite_pages    : nombre maximal de pages de liste par départ (0 = config)
    zones           : liste de zones à collecter, séparées par des virgules (par défaut : toutes)
    sans_fiches     : 1 = parcourir seulement les pages de liste (essai de pagination, aucune fiche demandée)
    deja_exportes   : exports JSONL d'une exécution précédente, séparés par des virgules (collecte de complément) :
                      les listes sont relues en entier, mais les fiches déjà exportées ne sont pas redemandées

    Deux mécanismes distincts :
      - dédoublonnage GLOBAL (self.vus) : une fiche n'est jamais demandée deux fois pour la source ;
      - arrêt de pagination PAR RECHERCHE (self.vus_par_recherche) : une recherche s'arrête quand une page
        n'apporte aucune annonce nouvelle POUR ELLE (page vide ou répétée). Une page composée d'annonces déjà
        découvertes dans une autre recherche n'arrête pas la pagination.
    """

    def __init__(self, limite_annonces=0, limite_pages=0, zones=None, sans_fiches=0, deja_exportes=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        config = charger_config()
        self.conf_globale = config['collecte']
        self.conf = config['sources'][self.name]
        self.limite_annonces = int(limite_annonces) or int(self.conf_globale['annonces_max_par_source']) or None
        self.limite_pages = int(limite_pages) or int(self.conf_globale['pages_max_par_depart'])
        zones_voulues = {z.strip().casefold() for z in zones.split(',')} if zones else None
        self.departs = [d for d in self.conf['departs'] if not zones_voulues or d['zone'].casefold() in zones_voulues]
        self.sans_fiches = bool(int(sans_fiches))
        self.fichiers_deja_exportes = [f.strip() for f in deja_exportes.split(',') if f.strip()] if deja_exportes else []
        self.deja_exportes = lire_identifiants(self.fichiers_deja_exportes)
        self.vus = set()                              # identifiants déjà découverts pour la source (toutes recherches)
        self.vus_par_recherche = defaultdict(set)     # identifiants déjà vus dans chaque recherche (zone)
        self.bilan = {'pages_liste': 0, 'cartes_vues': 0, 'doublons_ignores': 0, 'repetitions_meme_recherche': 0,
                      'fiches_demandees': 0, 'fiches_exportees': 0, 'annonces_indisponibles': [], 'erreurs': [],
                      'arret_pagination': [], 'pages': [], 'compteurs_site': {},
                      'deja_exportes_connus': len(self.deja_exportes), 'deja_exportes_ignores': 0}

    @classmethod
    def update_settings(cls, settings):
        """Délai propre à la source (delai_s dans [sources.<nom>]), prioritaire sur le délai commun."""
        super().update_settings(settings)
        delai = charger_config()['sources'].get(cls.name, {}).get('delai_s')
        if delai is not None:
            settings.set('DOWNLOAD_DELAY', float(delai), priority='spider')

    # ------------------------------------------------------------------ à définir par chaque source
    def url_page(self, url_depart, numero):
        """URL de la page « numero » (≥ 2) d'une recherche dont la page 1 est url_depart."""
        raise NotImplementedError

    def meta_page(self, numero):
        """Méta-données Scrapy d'une page de liste (exception robots.txt éventuelle)."""
        return {}

    def pagination_permise(self):
        return True

    def raison_pagination_refusee(self):
        return 'pagination non autorisée (page 1 seulement)'

    # ------------------------------------------------------------------ déroulement
    def limite_atteinte(self):
        return self.limite_annonces is not None and self.bilan['fiches_demandees'] >= self.limite_annonces

    def requetes_de_depart(self):
        for depart in self.departs:
            yield scrapy.Request(depart['url'], callback=self.parse_liste, errback=self.erreur,
                                 cb_kwargs={'depart': depart, 'numero': 1})

    async def start(self):
        """Point d'entrée de Scrapy ≥ 2.13 (start_requests n'est plus appelé quand start() existe)."""
        for requete in self.requetes_de_depart():
            yield requete

    def parse_liste(self, response, depart, numero):
        zone = depart['zone']
        sel = selecteur(response.text)
        self.bilan['pages_liste'] += 1
        if numero == 1:
            self.bilan['compteurs_site'][zone] = compteur_annonces(self.name, sel)
        cartes = cartes_de_la_liste(self.name, sel)
        self.bilan['cartes_vues'] += len(cartes)
        nouvelles_recherche = nouvelles_source = doublons = repetitions = 0
        for position, (ident, url_fiche, champs_carte, images) in enumerate(cartes, start=1):
            if not ident or not url_fiche:
                continue
            # 1) nouveauté pour CETTE recherche : seule elle décide de la suite de la pagination
            if ident in self.vus_par_recherche[zone]:
                repetitions += 1
                continue
            self.vus_par_recherche[zone].add(ident)
            nouvelles_recherche += 1
            # 2) nouveauté pour la SOURCE : décide si la fiche est demandée
            if ident in self.vus:
                doublons += 1
                continue
            if self.limite_atteinte():
                continue
            self.vus.add(ident)
            nouvelles_source += 1
            if self.sans_fiches:
                continue
            if str(ident) in self.deja_exportes:      # complément : fiche déjà exportée par l'exécution précédente
                self.bilan['deja_exportes_ignores'] += 1
                continue
            self.bilan['fiches_demandees'] += 1
            carte = {'id': ident, 'champs': champs_carte, 'images': images, 'url_liste': response.url,
                     'zone_recherche': zone, 'page_liste': numero, 'position_liste': position,
                     'date_collecte_liste': maintenant()}
            # dont_filter : le dédoublonnage est fait par identifiant (self.vus). Sans cela, une fiche retirée que le site
            # redirige vers une page déjà visitée était écartée en silence par le filtre de Scrapy (30 fiches Tayara
            # le 17/12/2026) ; elle est maintenant reçue et classée « annonce indisponible ».
            yield response.follow(url_fiche, callback=self.parse_fiche, errback=self.erreur, cb_kwargs={'carte': carte},
                                  dont_filter=True)
        self.bilan['doublons_ignores'] += doublons
        self.bilan['repetitions_meme_recherche'] += repetitions
        self.bilan['pages'].append({'zone': zone, 'page': numero, 'url': response.url, 'cartes': len(cartes),
                                    'nouvelles_pour_la_recherche': nouvelles_recherche,
                                    'nouvelles_pour_la_source': nouvelles_source,
                                    'doublons_autres_recherches': doublons, 'repetitions_meme_recherche': repetitions})
        # Pagination de CETTE recherche
        if self.limite_atteinte():
            self.bilan['arret_pagination'].append(f"{zone} : limite d'annonces atteinte (page {numero})")
        elif not cartes:
            self.bilan['arret_pagination'].append(f"{zone} : page {numero} vide (fin des résultats)")
        elif nouvelles_recherche == 0:
            self.bilan['arret_pagination'].append(f"{zone} : page {numero} sans annonce nouvelle pour cette recherche "
                                                  f"(page répétée par le site)")
        elif not self.pagination_permise():
            self.bilan['arret_pagination'].append(f"{zone} : {self.raison_pagination_refusee()}")
        elif numero >= self.limite_pages:
            self.bilan['arret_pagination'].append(f"{zone} : limite de {self.limite_pages} pages atteinte")
        else:
            yield scrapy.Request(self.url_page(depart['url'], numero + 1), callback=self.parse_liste, errback=self.erreur,
                                 meta=self.meta_page(numero + 1), cb_kwargs={'depart': depart, 'numero': numero + 1})

    def redirigee_vers_une_liste(self, response):
        """Fiche redirigée vers une page de liste (annonce retirée) : URL finale sur l'un des départs."""
        if not response.meta.get('redirect_urls'):
            return False
        racine = response.url.split('?')[0].rstrip('/')
        return any(racine.startswith(d['url'].split('?')[0].rstrip('/')) for d in self.conf['departs']) \
            or racine.count('/') <= 3

    def parse_fiche(self, response, carte):
        if response.status in (404, 410):
            self.bilan['annonces_indisponibles'].append({'url': response.url, 'motif': f'HTTP {response.status}'})
            return
        if self.redirigee_vers_une_liste(response):
            origine = response.meta['redirect_urls'][0]
            self.bilan['annonces_indisponibles'].append(
                {'url': origine, 'motif': 'redirection vers une page de liste (annonce retirée)'})
            return
        try:
            ident, champs_fiche, images_fiche = extraire_fiche(self.name, selecteur(response.text), response.url)
        except AnnonceIndisponible as e:
            self.bilan['annonces_indisponibles'].append({'url': response.url, 'motif': str(e)})
            return
        except Exception as e:                       # noqa: BLE001 — journalisé, la collecte continue
            self.logger.error('extraction %s : %r', response.url, e)
            self.bilan['erreurs'].append({'url': response.url, 'erreur': f'extraction : {e!r}'})
            return
        collecte = {
            'date_collecte_fiche': maintenant(), 'statut_http': response.status,
            'date_collecte_liste': carte['date_collecte_liste'], 'url_liste': carte['url_liste'],
            'zone_recherche': carte['zone_recherche'], 'page_liste': carte['page_liste'],
            'position_liste': carte['position_liste'], 'recherche': self.conf.get('recherche', {}),
            'mode': self.settings.get('COLLECTE_MODE'),
        }
        yield assembler(self.name, ident or carte['id'], response.url, carte['champs'], champs_fiche,
                        images_fiche or carte['images'], collecte)

    def erreur(self, failure):
        requete = failure.request
        self.logger.error('échec %s : %s', requete.url, failure.value)
        self.bilan['erreurs'].append({'url': requete.url, 'erreur': repr(failure.value)})
