# Exploration des sources (17/12/2026)

Ce dossier rend reproductibles l'inventaire des sources ([docs/02_inventaire_donnees.md](../docs/02_inventaire_donnees.md)) et la vérification du schéma de collecte et des contrôles ([docs/03_schema_collecte.md](../docs/03_schema_collecte.md)).

## Contenu

| Fichier | Rôle |
|---|---|
| `chemins.py` | Chemins de l'exploration ; donne accès au paquet partagé `immo/` |
| `../immo/` | **Paquet partagé** (déplacé depuis `exploration/` en v0.3) : `commun.py` (transformations T1–T6), `extraction.py`, `variantes.py`, `controles.py`, `enregistrement.py`, `referentiel_localites.csv` (**hypothèse à valider**). Réutilisé par les spiders |
| `enregistrement.py` | Reconstruction des enregistrements de l'échantillon à partir du cache (appelle `immo.enregistrement.assembler`) |
| `choisir_echantillon.py` | Tirage de l'échantillon (graine 7, paramètres en tête du fichier) |
| `telecharger.py` | Téléchargement des fiches dans le cache (2 s entre requêtes) |
| `verifier.py` | Extraction + contrôles sur l'échantillon, comparaison à l'étiquetage manuel, rapport |
| `attendu_echantillon.json` | Étiquetage manuel des 67 fiches (établi avant l'écriture des règles) |
| `echantillon.json` | URL tirées |
| `cache/listes.json`, `cache/fiches.json` | Manifestes : URL, fichier, date de téléchargement, statut HTTP |
| `cache/listes/`, `cache/fiches/` | Pages HTML complètes — **non versionnées** (données personnelles) |
| `pilote.py` | Collecte pilote (règles testées sur un nouvel échantillon) : listes, fiches, faits sans décisions, analyse et export daté dans `data/raw/` |
| `etiquetage_pilote.py`, `attendu_pilote.json` | Étiquetage manuel du pilote (établi avant l'exécution des règles) |
| `cache_pilote/` | Manifestes versionnés ; pages HTML **non versionnées** |
| `resultats/` | Sorties de `verifier.py` et de `pilote.py`, **suffixées par la version des règles** (`verification_controles_v0.3.md`, `pilote_bilan_v0.2.md`, `pilote_bilan_v0.3.md`…) et `pilote_journal.log` |

## Reproduire

Depuis la racine du projet :

```bash
uv venv -p python3.11 .venv && VIRTUAL_ENV=.venv uv pip install -r exploration/requirements.txt
# ou : python3.11 -m venv .venv && .venv/bin/pip install -r exploration/requirements.txt

.venv/bin/python exploration/choisir_echantillon.py --verifier   # le tirage redonne les 67 URL du cache ?
.venv/bin/python exploration/verifier.py                         # régénère exploration/resultats/
```

**Le cache n'est pas versionné.** Un coéquipier qui n'a pas le cache doit :
1. retélécharger les 24 pages de liste (URL dans `cache/listes.json`) ;
2. lancer `choisir_echantillon.py` puis `telecharger.py`.

Les annonces changent chaque jour : le tirage et les résultats différeront de ceux du 17/12/2026. Pour comparer à l'identique, il faut le cache d'origine.

## Résultats de référence (17/12/2026)

**Règles v0.3** (corrections du pilote) : pilote réévalué sans erreur de décision, résultat non indépendant ([04 §8](../docs/04_collecte_pilote.md)) ; tests de non-régression dans `tests/` (58 au total, dont 45 sur les contrôles et l'extraction : `.venv/bin/python -m pytest`).

**Collecte pilote, règles v0.2, nouvel échantillon de 193 annonces** ([docs/04_collecte_pilote.md](../docs/04_collecte_pilote.md)) : strate périmètre, 0 erreur et 7 renvois sur 160 ; témoins hors périmètre, 1 erreur sur 33 (Tecnocasa Hergla retenue à tort).

**Échantillon de mise au point, règles v0.1** (en v0.2 : vente 65 correctes et 2 renvoyées, car le prix ne tranche plus ; test de séparation 9/9) :

Détail : [resultats/verification_controles_v0.3.md](resultats/verification_controles_v0.3.md) (et `_v0.2`).

- **Vente** : 66/67 correctes, 1 renvoyée à vérifier (Tayara : titre « A VENDRE », 375 000 DT, transaction « À Louer »). Aucune erreur.
- **Appartement** : 67/67. **Grand Tunis** : 67/67. **Conflit de gouvernorat** : 5 détectés sur 5 attendus, aucun faux positif.
- **Test de détection des conflits entre emplacements** (valeurs altérées volontairement) : 7/7.
- **Tirage reproductible** : `choisir_echantillon.py --verifier` → 67 URL identiques.

## Observations confirmées et hypothèses

| Confirmé sur les pages du 17/12/2026 | Hypothèse ou limite |
|---|---|
| Emplacements, libellés et valeurs listés dans l'inventaire | Disponibilités mesurées sur 12 à 16 fiches par source : ordres de grandeur |
| Concordance carte / fiche / données structurées sur l'échantillon (0 conflit réel) | Cartes et fiches téléchargées le même jour ; des écarts sont possibles quand le délai augmente |
| Prix au m² Menzili = prix ÷ surface (12/12) | Montant de baisse Mubawab : calculé par le site (probable, non démontré) |
| Les 7 cas de test de détection | Règles ajustées après le premier passage sur **ce même échantillon** (noms d'agence, homonymes) : score optimiste, à confirmer sur un nouvel échantillon (étape 4) |
| Correspondances localité → gouvernorat utilisées dans les exemples | Référentiel entier : hypothèse à valider sur une source officielle |
