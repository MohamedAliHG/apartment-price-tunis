"""Lecture de config/collecte.toml."""
import tomllib
from pathlib import Path

PROJET = Path(__file__).resolve().parent.parent
FICHIER_CONFIG = PROJET / 'config' / 'collecte.toml'


def charger_config(chemin=FICHIER_CONFIG):
    with open(chemin, 'rb') as f:
        return tomllib.load(f)
