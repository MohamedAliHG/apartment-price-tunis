"""Télécharge les fiches de l'échantillon dans le cache (une requête toutes les 2 s, une à la fois).

Usage (depuis la racine du projet) :
    .venv/bin/python exploration/telecharger.py              # télécharge seulement les fiches absentes du cache
    .venv/bin/python exploration/telecharger.py --rafraichir # retélécharge tout (les annonces changent : résultats différents)

Lit exploration/echantillon.json (produit par choisir_echantillon.py) et met à jour exploration/cache/fiches.json.
Le cache contient des pages complètes, donc des données personnelles : il reste local (voir .gitignore).
"""
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemins import RACINE    # noqa: E402

DELAI_S = 2
# En-tête de navigateur courant, identique à celui des observations du 17/12/2026 (reproductibilité).
USER_AGENT = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def main(rafraichir=False):
    urls = json.loads((RACINE / 'echantillon.json').read_text(encoding='utf-8'))['urls']
    manifeste_chemin = RACINE / 'cache/fiches.json'
    manifeste = {f['url']: f for f in json.loads(manifeste_chemin.read_text(encoding='utf-8'))} if manifeste_chemin.exists() else {}
    for source, liste in urls.items():
        (RACINE / 'cache/fiches' / source).mkdir(parents=True, exist_ok=True)
        for url in liste:
            fichier = f"cache/fiches/{source}/{hashlib.md5(url.encode()).hexdigest()[:10]}.html"
            if (RACINE / fichier).exists() and not rafraichir:
                continue
            entree = {'source': source, 'url': url, 'fichier': fichier}
            try:
                rep = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': USER_AGENT}), timeout=30)
                (RACINE / fichier).write_bytes(rep.read())
                entree.update(statut_http=rep.status, url_finale=rep.geturl())
            except Exception as e:                       # noqa: BLE001 — on journalise et on continue
                entree.update(statut_http=str(e))
                print('ERREUR', url, e)
            entree['date_telechargement'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            manifeste[url] = entree
            time.sleep(DELAI_S)
    manifeste_chemin.write_text(json.dumps(list(manifeste.values()), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(manifeste)} fiches dans le manifeste')


if __name__ == '__main__':
    main(rafraichir='--rafraichir' in sys.argv)
