# État des lieux : la visualisation de données de panel dans les outils existants

Version du 18/11/2026 (point A.3.2 du plan : complétée et vérifiée). **Chaque ligne dit comment elle a été établie** :

* **Vérifié (PyPI)** : version, version minimale de Python et dépendances lues le 18/11/2026 dans les métadonnées PyPI.
* **Vérifié (doc)** : contenu lu le 18/11/2026 sur la documentation officielle, une page de paquet ou un dépôt (adresse donnée).
* **Non vérifié** : connaissance de l'assistant, sans relecture d'une source. À ne citer publiquement qu'après vérification.

Limite générale : les pages ont été lues par un outil de récupération qui en résume le contenu ; aucune de ces bibliothèques n'a été installée ni exécutée. Une fonction « existe » veut dire « elle figure dans la documentation », pas « j'ai vu son rendu ».

## 1. Bibliothèques généralistes de dessin (vérifié, PyPI)

| Outil | Version | Python | Dépend de |
|---|---|---|---|
| `matplotlib` | 3.11.2 | ≥ 3.11 | contourpy, cycler, fonttools, kiwisolver, numpy, packaging, pillow, pyparsing, python-dateutil |
| `seaborn` | 0.13.2 | ≥ 3.8 | numpy, pandas, matplotlib |
| `plotnine` | 0.15.9 | ≥ 3.10 | matplotlib, pandas, mizani, numpy, scipy, statsmodels |
| `plotly` | 7.1.0 | ≥ 3.8 | narwhals, packaging |
| `altair` | 6.3.0 | ≥ 3.11 | jinja2, jsonschema, narwhals, packaging, typing-extensions |

Conséquences pour `pyxtviz` : matplotlib exige Python 3.11 dans sa dernière version, donc sur Python 3.10 le résolveur installe une version plus ancienne : la matrice de la CI doit tester `matplotlib>=3.7` (version minimale déclarée) et la dernière. seaborn n'est pas nécessaire (voir ARCHITECTURE.md, section 12).

**seaborn (vérifié, doc : <https://seaborn.pydata.org/api.html>).** Les fonctions suivantes figurent dans l'API : `pairplot`, `clustermap`, `violinplot`, `ecdfplot`, `relplot`, `displot`, `catplot`, `heatmap`, `lineplot`, les grilles `FacetGrid`, `PairGrid`, `JointGrid`, et une interface « objects » déclarative. Le découpage en **fonctions de niveau axes** et **fonctions de niveau figure** (`relplot`, `displot`, `catplot`) est bien celui que ARCHITECTURE.md reprend. Aucune de ces fonctions ne connaît la notion de panel (unité, période).

## 2. Outils qui dessinent des données de panel

### 2.1 Python

| Outil | Version | Dépendances notables (vérifié, PyPI) | Ce qu'il dessine (vérifié, page PyPI) |
|---|---|---|---|
| **`expdpy`** | 0.5.2 | Python ≥ 3.10 ; plotly, great-tables, linearmodels, pyfixest, statsmodels, pyarrow, scipy, `numpy>=2.1`, `pandas<3` | Port de ExPanDaR (R), **interactif (plotly)**. Explorer : histogrammes, tendances et quantiles dans le temps, barres, violons et tendances par groupe, nuage avec lissage LOESS, **carte des valeurs manquantes**, nuage **within contre between**, **spaghetti par unité**, **grille de présence unités × périodes**, **carte des valeurs unités × temps**, **distribution dans le temps (crêtes ou animation)**, **matrice de transition**, persistance au sein des unités. Analyser : coefficients, régressions partielles (Frisch-Waugh-Lovell), **étude d'événement**, **vue du traitement**, convergence bêta et sigma. |
| `pyfixest` | 0.70.0 | Python ≥ 3.11 ; **seaborn**, formulaic, numpy, pandas ≥ 2.3.3, scipy, joblib… ; extra `plots` (lets-plot) | Estimation à effets fixes ; la page cite l'étude d'événement de Sun-Abraham comme estimateur et dit que matplotlib « est inclus » (il n'est pourtant pas dans la liste des dépendances lue). Ses fonctions de dessin n'ont pas été lues. |
| `linearmodels` | 7.1 | statsmodels, pyhdfe, formulaic | Estimation ; son `PanelData` ne sert qu'à ses estimateurs (relevé du 18/11/2026, dessin non étudié) |
| `missingno` | 0.5.2 | numpy, matplotlib, scipy, **seaborn** ; description vide sur PyPI | « Missing data visualization module for Python » (résumé PyPI). Les types de graphiques (matrice, barres, carte de chaleur, dendrogramme) viennent de la **connaissance de l'assistant : non vérifié**. Il ne connaît pas la structure de panel. |

### 2.2 R et Stata

| Outil | Ce qui est vérifié (doc) | Source |
|---|---|---|
| **`panelView`** (R) et **`panelview`** (Stata) | Article du *Journal of Statistical Software* (Mou, Liu et Xu) pour la version R **et** la version Stata. Quatre types : statut de traitement et valeurs manquantes (`type = "treat"` ou `"missing"`), trajectoires du résultat (`"outcome"`, avec `by.group`, `by.cohort`, moyenne de groupe et bande 10–90 %), relation traitement-résultat (`"bivariate"`, agrégée ou par unité), structure du réseau d'effets fixes (`"network"`). Tri par date de traitement, filtrage d'unités, thèmes. Version CRAN 1.2.0 (mars 2026) selon un résultat de recherche ; la page du paquet affiche 1.3.1 et 1.3.3 à deux endroits : **version à ne pas citer**. Aucune version Python trouvée (absence non prouvée). | <https://yiqingxu.org/packages/panelview/index.html> ; <https://www.jstatsoft.org/v107/i07> |
| Stata **`xtline`** | Dessine une ligne par unité ; **sans** `overlay`, une grille de petits graphiques, **avec** `overlay`, toutes les unités dans un même graphique ; `i()` et `t()` surchargent `xtset` ; options `plot#opts()` pour styler chaque ligne. | Manuel Stata (`xtxtline.pdf`), FAQ de l'UCLA |
| R **`fixest`** : `coefplot`, `iplot` | `iplot` restreint le graphique aux variables créées par l'opérateur `i()` (facteurs, interactions) ; `coefplot` trace estimations et intervalles ; `ggfixest` en donne des versions ggplot2. Ce sont des graphiques **d'estimation** : hors périmètre de `pyxtviz`. | <https://rdrr.io/cran/fixest/man/coefplot.html> |
| Stata **`binscatter`** (SSC, Stepner) | Regroupe x en classes de taille égale, moyenne x et y par classe, nuage de ces moyennes ; option de **contrôle de covariables par résiduation avant** le regroupement. Existent aussi `binscatter2` (plus rapide) et `binsreg`, dont les auteurs jugent la résiduation de binscatter moins fondée (**point méthodologique à regarder avant `within_scatter_binned`**). | <https://econpapers.repec.org/RePEc:boc:bocode:s457709> et résultats de recherche |
| Stata **`xtbalance2`** (Ditzen, 2021) et **`xtbalfront`** (2026) | `xtbalance2` crée un indicateur de sous-échantillon cylindré qui maximise les observations selon la dimension temps ou unités. `xtbalfront` décrit le compromis entre longueur et largeur du sous-panel cylindré, donne le plus grand échantillon cylindré (L×N) et compare par un test de Welch le sous-échantillon retenu aux unités écartées. | <https://econpapers.repec.org/RePEc:boc:bocode:s458901> et s459699 |
| R **`ggridges`** | Ajoute les graphiques en crêtes (« lignes partiellement superposées qui évoquent une chaîne de montagnes ») à ggplot2 ; géom `geom_density_ridges`, thème `theme_ridges()`. Le géom `geom_ridgeline` n'est pas confirmé par la page lue. | <https://wilkelab.org/ggridges/> |

### 2.3 Non vérifié (à ne pas citer)

* Stata `xtdescribe`, `xttrans`, `tsreport` : description textuelle de la participation, des transitions, des trous. Connaissance de l'assistant ; ces commandes sont déjà reprises et validées dans `pyxtpanel` (3 500 tests, comparaison à Stata 17), qui est la vraie référence ici.
* Les types exacts de graphiques de `missingno` (voir 2.1).
* `plotnine`, `altair`, `plotly` : seules les métadonnées PyPI ont été lues.

## 3. Ce que cela change pour `pyxtviz` : l'hypothèse centrale, corrigée

Le premier jet de ce document affirmait qu'aucun outil ne propose, en une ligne et pour un panel déclaré, une visualisation de panel. **La vérification montre que c'est faux en partie : `expdpy` couvre déjà une bonne partie des types de base**, et `panelView` couvre très bien le traitement et les manquants (en R et en Stata). Reformulation honnête :

| Ce qui existe déjà (vérifié) | Où | Conséquence pour `pyxtviz` |
|---|---|---|
| spaghetti, carte des manquants, grille de présence, carte unités × temps, within contre between, matrice de transition, crêtes, étude d'événement, convergence | `expdpy` | Ces graphiques ne sont **pas** une nouveauté : ils sont la base du catalogue (nécessaires), pas l'argument de vente. |
| traitement, trajectoires par cohorte, relation traitement-résultat | `panelView` (R, Stata) | Même remarque pour la famille « événements » ; pas de version Python trouvée. |
| petits multiples d'unités | `xtline` (Stata) | idem |

**Ce que la lecture n'a pas montré** (à ne pas confondre avec « n'existe pas ») dans les descriptions lues :

* une matrice de graphiques à **trois blocs** (global, entre, au sein) du type `pairplot` ;
* des **diagnostics graphiques des tests de panel** (dépendance transversale, racine unitaire par unité, résidus par unité) ;
* un **échantillonnage reproductible** des unités avec note sur le graphique ;
* une interface **française** ;
* des **figures statiques matplotlib** prêtes pour un article (`expdpy` est interactif, plotly) ;
* une installation **légère** (`expdpy` tire pyfixest, statsmodels, linearmodels, pyarrow, avec `numpy>=2.1` et `pandas<3`, ce qui peut entrer en conflit avec d'autres environnements : à tester, non fait) ;
* la compatibilité avec la **fondation `pyxtpanel`** (validée contre Stata).

Ce sont les arguments défendables de `pyxtviz`, à condition de les confirmer en essayant réellement `expdpy` (point à ajouter si l'utilisateur le souhaite : installer `expdpy` dans un environnement jetable et comparer sur le même panel ; annoncer avant d'installer).

**Recommandation** : (1) dire clairement dans le README que `expdpy` et `panelView` existent et ce que `pyxtviz` apporte de plus ; (2) donner la priorité aux familles où rien n'a été trouvé : `diagnostics`, décomposition global-entre-au-sein, grands panels, français ; (3) ne pas annoncer « 86 graphiques que personne n'a » : le catalogue reste utile comme couverture complète, mais le message public doit être la qualité, la reproductibilité et l'intégration, pas l'exclusivité.
