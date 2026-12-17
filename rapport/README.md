# Rapport — partie 1

| Fichier | Contenu |
|---|---|
| `rapport.tex` | rapport complet de la partie 1 (CRISP-DM : métier, données, préparation, analyse descriptive), en français |
| `figures/fig01…fig21_*.png` | figures produites par `notebooks/07_analyse_descriptive.ipynb` (ne pas les modifier à la main : relancer le notebook) |
| `pipeline.excalidraw` | schéma de la chaîne de traitement (collecte → nettoyage → imputation → analyse) |
| `figures/pipeline.png` | **à exporter** depuis `pipeline.excalidraw` (voir ci-dessous) |

## Exporter le schéma

1. Ouvrir <https://excalidraw.com>, menu ☰ → *Open* → choisir `rapport/pipeline.excalidraw`.
2. Menu ☰ → *Export image* → PNG, fond blanc, échelle 2× → enregistrer sous `rapport/figures/pipeline.png`.

Tant que ce fichier n'existe pas, le rapport compile quand même : la figure 1 affiche un cadre qui rappelle ces
instructions.

## Compiler

- **Overleaf** : *New Project* → *Upload Project*, avec le dossier `rapport/` zippé. Compilateur pdfLaTeX (par défaut).
  Compiler deux fois pour la table des matières et les références.
- **En local** (TeX Live ou MiKTeX) : `latexmk -pdf rapport.tex` dans ce dossier.

## Régénérer les figures

```bash
.venv/Scripts/python -m cleaning.imputation        # si data-cleaned.csv a changé
cd notebooks
../.venv/Scripts/jupyter-nbconvert --to notebook --execute --inplace 07_analyse_descriptive.ipynb
```

Les nombres cités dans `rapport.tex` viennent des sorties de ce notebook et de `data/cleaned/*_log.json`. Si les
données changent, il faut les mettre à jour à la main.
