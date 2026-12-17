"""Paths, thresholds and patterns of the cleaning rules.

Every threshold below was chosen in the exploration notebooks (notebooks/0*.ipynb, "Proposed rules")
and agreed before implementation. Changing one changes the cleaned dataset: re-run `python -m cleaning.run`.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "data" / "csv"
OUT_DIR = ROOT / "data" / "cleaned"
ZONES_CSV = Path(__file__).with_name("zones.csv")

SOURCES = ["mubawab", "tayara", "tecnocasa", "menzili", "affare"]
SNAPSHOT_DATE = "2026-12-17"  # day of the collection

# --- Price (notebook 01) -------------------------------------------------------------
PRICE_PLACEHOLDER_MAX = 10            # <= 10 DT: placeholder ("0", "1")
PRICE_THOUSANDS_MAX = 999             # 11..999: thousands of DT or a rent -> x1000 only with text evidence
PRICE_RENT_MAX = 29_999               # 1 000..29 999: rent-like, dropped
PRICE_SALE_MAX = 5_000_000            # above: unit error ...
PRICE_MILLIMES_MIN = 100_000_000      # ... >= 100 M: typed in millimes -> /1000 ; 5 M..100 M: dropped
PRICE_M2_MIN, PRICE_M2_MAX = 500, 15_000   # sanity range of price / m² (control only, never a feature)

# --- Surface and rooms (notebook 02) -------------------------------------------------
SURFACE_MIN, SURFACE_MAX = 20, 1_000
BEDROOMS_MAX = 8
BATHROOMS_MIN, BATHROOMS_MAX = 1, 6

# --- Location (notebook 03) ----------------------------------------------------------
GPS_BOX = {"lat": (36.55, 37.15), "lon": (9.75, 10.55)}   # generous Greater-Tunis box
GOVERNORATES = {"tunis": "Tunis", "ariana": "Ariana", "ben arous": "Ben Arous",
                "manouba": "Manouba", "la manouba": "Manouba"}
# Most precise reliable location field per source (fallback: delegation_ou_ville)
ZONE_FIELD = {"mubawab": "quartier", "tayara": "delegation_ou_ville", "tecnocasa": "quartier",
              "menzili": "quartier", "affare": "delegation_ou_ville"}

# --- Text patterns -------------------------------------------------------------------
# The advertiser counts in thousands of DT: "205 MD", "145mdt", "350 mille"
THOUSANDS_RE = re.compile(
    r"\b\d[\d\s.,]*\s*(?:m\.?\s?d\.?t?|mdt|mille?s?|k\s?dt|k)\b|\bmille\b|\bmdt\b", re.I)
RENT_RE = re.compile(r"\b(?:à|a)\s+louer\b|\blocation\b|\bloyer\b|par\s+mois|/\s*mois|\bmensuel", re.I)
SALE_RE = re.compile(r"\b(?:à|a)\s+vendre\b|\bvente\b|\bvend[su]?\b|\bprix\s+de\s+vente\b|\bavendre\b", re.I)
# Surface written in the text: "120 m²", "120m2", "98,5 mètres carrés". A bare "m" is not accepted
# (« à 200 m de la plage » is a distance, not a surface).
SURFACE_TEXT_RE = re.compile(
    r"(\d{2,4}(?:[.,]\d{1,2})?)\s*(?:m²|m2\b|mètres?\s*carr|metres?\s*carr)", re.I)

# --- Leakage: columns that depend on the target (dictionary `dependance_cible`) ------
# Never copied to data/cleaned. Text columns (titre, description) are kept: they may quote
# the price, so amounts must be masked before deriving features from them.
