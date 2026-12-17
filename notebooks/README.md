# Exploration notebooks

Read-only exploration of `data/csv/` as transmitted by the collection step (`docs/06_donnees_transmises.md`).
Each notebook ends with **Findings** and **Proposed rules**. The rules we agree on are implemented in
`cleaning/`, which writes `data/cleaned/`.

| Notebook | Question |
|---|---|
| `00_overview` | sizes, scope decisions, price usability, fill rates, leakage columns |
| `01_price` | the target: missing, placeholder, thousands / millimes units, rents, outliers |
| `02_surface_rooms` | surface placeholders and typos, bedrooms / bathrooms / S+n consistency |
| `03_location` | governorate, delegation / district spellings, GPS precision, governorate conflicts |
| `04_categoricals` | floor, condition, standing, age, dates, amenities, constant columns |
| `05_review_a_verifier` | the 206 rows the collection rules could not settle |
| `06_duplicates` | duplicate ads within each source |
| `07_analyse_descriptive` | **after cleaning and imputation** (`data/cleaned/data-imputed.csv`, see `docs/08_imputation.md`): imputation checks, univariate / bivariate / multivariate descriptive analysis (PCA, exploratory k-means); writes the report figures to `rapport/figures/`. In French. |

## Setup (Python 3.13)

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt        # Windows (Linux/macOS: .venv/bin/python)
.venv/Scripts/python -m ipykernel install --sys-prefix --name apartment-price-tunis \
    --display-name "Python 3.13 (apartment-price-tunis)"
```

In VS Code, select the `.venv` interpreter or the "Python 3.13 (apartment-price-tunis)" kernel.
To re-run everything from the command line:

```bash
cd notebooks
for f in 0*.ipynb; do   # 07 needs data/cleaned/data-imputed.csv: python -m cleaning.imputation
    ../.venv/Scripts/jupyter-nbconvert --to notebook --execute --inplace "$f"; done
```

`helpers.py` holds the shared loaders (`load_all`, `load_source`) and parsers (`to_num`, `parse_json`).
