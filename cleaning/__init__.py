"""Cleaning of the collected ads (data/csv -> data/cleaned). Entry point: `python -m cleaning.run`.

Steps, in order (rules decided in notebooks/0*.ipynb):
    scope -> price -> surface -> price/m² check -> rooms -> location -> features -> duplicates
"""
