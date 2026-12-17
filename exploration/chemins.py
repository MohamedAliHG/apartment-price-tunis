"""Chemins de l'exploration et accès au paquet partagé immo/ (à la racine du projet)."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent          # exploration/
PROJET = RACINE.parent                            # racine du projet
if str(PROJET) not in sys.path:
    sys.path.insert(0, str(PROJET))
