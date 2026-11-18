# État des lieux : la visualisation de données de panel dans les outils existants

Premier jet du 18/11/2026 (point A.3.2 du plan : à compléter et à vérifier). **Distinction essentielle** :

* **Vérifié** : relevé le 18/11/2026 sur PyPI (version, version minimale de Python, dépendances) ou dans le code de `pyxtpanel`.
* **De mémoire, à vérifier** : ce que fait un outil ; ces lignes viennent de la connaissance de l'assistant, sans relecture de la documentation. Ne rien citer publiquement avant vérification.

## 1. Bibliothèques généralistes de dessin (vérifié sur PyPI)

| Outil | Version | Python | Dépend de |
|---|---|---|---|
| `matplotlib` | 3.11.2 | ≥ 3.11 | contourpy, cycler, fonttools, kiwisolver, numpy, packaging, pillow, pyparsing, python-dateutil |
| `seaborn` | 0.13.2 | ≥ 3.8 | numpy, pandas, matplotlib |
| `plotnine` | 0.15.9 | ≥ 3.10 | matplotlib, pandas, mizani, numpy, scipy, statsmodels |
| `plotly` | 7.1.0 | ≥ 3.8 | narwhals, packaging |
| `altair` | 6.3.0 | ≥ 3.11 | jinja2, jsonschema, narwhals, packaging, typing-extensions |

Conséquences pour `pyxtviz` : matplotlib exige Python 3.11 dans sa dernière version, donc sur Python 3.10 le résolveur installe une version plus ancienne : la matrice de la CI doit tester `matplotlib>=3.7` (version minimale déclarée) et la dernière. seaborn n'est pas nécessaire (voir ARCHITECTURE.md, section 12).

## 2. Outils de panel qui dessinent un peu (vérifié sur PyPI)

| Outil | Version | Dépendances notables | Remarque |
|---|---|---|---|
| `expdpy` | 0.5.2 | great-tables, linearmodels, pyfixest, plotly, pyarrow, statsmodels | port de ExPanDaR (R) : exploration interactive de panels ; déjà jugé trop lourd pour être une fondation (voir le plan de `pyxtpanel`) |
| `linearmodels` | 7.1 | statsmodels, pyhdfe, formulaic | estimation ; son `PanelData` ne sert qu'à ses estimateurs |
| `pyfixest` | 0.70.0 | seaborn, joblib, formulaic… | estimation à effets fixes ; quelques graphiques de coefficients et d'études d'événement |

## 3. De mémoire, à vérifier

| Outil | Ce qu'il fait (à confirmer) | Utile à `pyxtviz` pour |
|---|---|---|
| Stata `xtline` | une ligne par unité, panneaux par groupe | `lines`, `small_multiples`, `spaghetti` |
| Stata `xtdescribe`, `xttrans`, `tsreport` | description textuelle de la participation, des transitions, des trous | déjà repris dans `pyxtpanel` ; graphiques `participation`, `transition`, `gap_types` |
| R `panelView` (aussi un paquet Stata) | cartes de traitement et de trajectoires unités × temps | `states`, `treatment_rollout` |
| R `ggridges` | crêtes de densité superposées | `ridgeline_time` |
| R `fixest::iplot` et paquets d'études d'événement | coefficients autour d'un événement | hors périmètre (estimation) ; `pyxtviz` trace des moyennes descriptives (`event_window_lines`, `pretrend_check`) |
| Python `missingno` | matrice des valeurs manquantes | `missing_pattern`, `missing_heatmap` |
| seaborn `pairplot`, `clustermap`, `violinplot`, `ecdfplot`, `relplot` | matrices de nuages, cartes groupées, violons, fonctions de répartition, nuages et lignes à facettes | modèle d'API (deux niveaux, `hue`, `col`) |
| Stata `binscatter` (SSC) | nuage binné après contrôle d'effets | `within_scatter_binned` |
| Stata `xtbalfront`, `xtbalance2` (SSC) | coût du cylindrage | `balance_cost` (déjà dans `pyxtpanel`) |

## 4. Ce qui manque (hypothèse centrale du projet, à confirmer)

Aucun de ces outils ne propose, **en une ligne et pour un panel déclaré** :

* des graphiques qui décomposent **global, entre unités, au sein des unités** (un `pairplot` à trois blocs) ;
* des graphiques qui connaissent la **structure du panel** (trous, entrées et sorties, déséquilibre) et la montrent ;
* des diagnostics **graphiques des tests de panel** (dépendance transversale, racine unitaire par unité) ;
* le tout avec un **échantillonnage reproductible** des unités et une langue française.

À confirmer en A.3.2 avec une recherche dans la documentation de `seaborn`, `panelView`, `pyfixest` et `expdpy`, et sur PyPI (mots-clés « panel data visualization »). Si un outil léger fait déjà l'essentiel, le dire dans le README plutôt que de le cacher.
