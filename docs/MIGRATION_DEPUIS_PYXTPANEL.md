# Migration des figures de `pyxtpanel` vers `pyxtviz`

Inventaire fait le 18/11/2026 sur `pyxtpanel` 0.0.1 (point D.1.1 du plan). Les chemins sont relatifs à `C:\Users\Fred-derick\Desktop\pyxt\pyxtpanel\` (dépôt voisin ; sur GitHub : `Kahindo048/pyxtpanel`). Source des chiffres : lecture des fichiers et `wc -l`.

## 1. Ce qui existe dans `pyxtpanel`

Module `src/pyxtpanel/plot/` (environ 1 570 lignes, couche « extras » de `pyxtpanel`, matplotlib importé seulement ici, contrat import-linter « Matplotlib only in plot ») :

| Fichier | Lignes | Rôle |
|---|---:|---|
| `_spec.py` | 74 | `PlotSpec` (résumé, commande Stata équivalente), registre `KINDS`, décorateur `@plot_kind`, dispatcher `plot(panel, kind, **options)` |
| `_data.py` | 69 | Données préparées pour les figures : `time_values`, `UnitLine`, `unit_lines`, `sample_units`, `period_mean` |
| `style.py` | 229 | Charte commune : couleurs, polices Latin Modern, `chart_style`, `new_figure`, `finish`, `direct_label`, `integer_ticks`, `concise_dates`, `decimal_comma`, `save_figure`, `require_matplotlib`, libellés fr/en |
| `kinds/*.py` | 1 281 | Les 8 types de figures |

### Les 8 types

| Nom | Fichier (lignes) | Signature actuelle | Équivalent Stata | S'appuie sur (dans `pyxtpanel`) |
|---|---|---|---|---|
| `lines` | `kinds/lines.py` (181) | `(panel, variable, *, n_units=12, units=None, seed=0, highlight=(), mean=True, panels=False, lang=None)` | `xtline` | `_data.unit_lines`, `sample_units`, `period_mean` |
| `scatter` | `kinds/scatter.py` (151) | `(panel, x, y, *, part="both"\|"between"\|"within", lang=None)` | | `describe.corr.unit_means`, within |
| `distribution` | `kinds/distribution.py` (134) | `(panel, variable, *, style="hist"\|"box", bins=30, lang=None)` | | between et within |
| `participation` | `kinds/participation.py` (122) | `(panel, *, lang=None)` | | motifs de présence |
| `transition` | `kinds/transition.py` (104) | `(panel, variable, *, gaps="bridge"\|"strict", bins=None, lang=None)` | `xttrans` | `describe.trans.xttrans` |
| `states` | `kinds/states.py` (245) | `(panel, variable, *, sort="first_change"\|"unit", max_states=8, lang=None)` | | `panelview` (R) comme inspiration |
| `attrition` | `kinds/attrition.py` (132) | `(panel, *, lang=None)` | | `describe.attrition.attrition` |
| `balance_cost` | `kinds/balance_cost.py` (112) | `(panel, *, lang=None)` | | `explore.balance.balance_cost` |

Tous renvoient une `matplotlib.figure.Figure`. La galerie de `pyxtpanel` contient 10 images (certains types ont des variantes : `scatter` between et within, `distribution` histogramme et boîte, `lines` avec panneaux).

### Tests, galerie, documentation

* `tests/plot/test_figures.py` (263 lignes) et `tests/plot/test_figures_states.py` (146 lignes) : vérifient la structure des figures et comparent les courbes tracées aux tables de `pyxtpanel` (`attrition()`, `balance_cost()`…). Ils sont ignorés (`importorskip`) si matplotlib est absent.
* `tools/galerie.py` (75 lignes) : `python -m tools.galerie [dossier]` génère la galerie à partir d'un panel simulé de 30 pays sur 1995-2014 (graine 2024, entrées tardives, trous, effet d'unité).
* `docs/documentation.md` partie 6 « Figures » (à partir de la ligne 346) : texte et blocs Python exécutés par `tests/contract/test_documentation.py` (ignorés sans matplotlib).
* `tests/contract/api_snapshot.json` : la photographie de l'API publique mentionne `plot`.
* `pyproject.toml` : extra `plot = ["matplotlib>=3.7"]` ; contrats import-linter 1 (couche `plot | report | datasets`) et 3 (« Matplotlib only in plot ») ; dérogation mypy `pyxtpanel.plot.*`.

## 2. Ce que `plot/` lit de la fondation

Relevé des imports de `src/pyxtpanel/plot/` (base du point B.1.1) :

| Import | Fréquence | Nature |
|---|---:|---|
| `pyxtpanel.panel.base.PanelBase` | 10 | type du panel |
| `pyxtpanel._i18n` (`register`, `message`) | 9 | **privé** : enregistrement des messages fr/en |
| `pyxtpanel._types` (`Lang`, `FloatArray`, `IntArray`) | 9 | **privé** : alias de types |
| `pyxtpanel._errors.SpecificationError` | 4 | erreur (public ailleurs) |
| `pyxtpanel.ops.frame.term_columns` | 3 | lire une colonne ou un terme (`"L.x"`) du panel |
| `pyxtpanel._registry.Registry`, `_config.get_options` | 1 + 1 | **privé** : registre, langue courante |
| `pyxtpanel.panel.arrays.sorted_columns` | 1 | colonnes triées par unité et période |
| `pyxtpanel.describe.trans.xttrans`, `.attrition.attrition`, `.corr.unit_means`, `explore.balance.balance_cost` | 4 | fonctions de calcul (déjà des méthodes publiques de `PanelData`, sauf `unit_means`) |
| attributs du panel : `n_units`, `time_name`, `axis` (`freq`, `labels`, `values`, `datetimes`), `index` (`unit_labels`, `unit`, `rank`) | environ 25 | **internes** : calendrier et index trié |

Le contrat d'extension (bloc B) doit rendre publics au moins : le calendrier (valeurs, dates, libellés des périodes), l'index des unités (libellés, code de l'unité de chaque ligne, rang de la période), le lecteur de colonnes (`term_columns`), les alias de types, l'enregistrement des messages et le registre. Voir [CONTRAT_PYXTPANEL.md](CONTRAT_PYXTPANEL.md).

## 2 bis. État de la reprise (18/11/2026)

Les 8 figures sont reprises dans `pyxtviz` (points D.1.2 à D.1.4 du plan). Ce qui a changé par rapport à l'inventaire ci-dessus, pour le jour où `pyxtpanel` renverra vers `pyxtviz` (B.1.5) :

| Figure | Niveau dans `pyxtviz` | Retour | Argument renommé |
|---|---|---|---|
| `lines` | figure (à cause de `panels=True`) | `Figure` | `n_units` devient `sample` (l'ancien nom reste accepté) |
| `distribution`, `scatter`, `attrition`, `balance_cost` | figure | `Figure` | |
| `participation`, `states`, `transition` | axes | **`Axes`** (acceptent `ax=`) | |

* `panel.plot(...)` de `pyxtpanel` renvoyait toujours une `Figure` : l'alias de compatibilité (B.1.5) devra renvoyer `ax.figure` pour les trois figures à un seul panneau.
* Les erreurs sont des `VizError`, filles de `SpecificationError` : un `except SpecificationError` existant les attrape, et les codes Stata (134, 198) sont conservés.
* Les accès privés du tableau de la section 2 sont remplacés : `index` et `axis` par `panel.arrays(...)` et `panel.calendar`, `sorted_columns` et `term_columns` par `panel.arrays` et `panel.term_arrays`, `unit_means` recalculé dans `data/relations/scatter.py` (comparé à pandas dans les tests).
* Le texte de chaque figure est dans le domaine `viz.label.` du catalogue de messages (et non plus `plot.`), en français et en anglais.

## 3. Plan de migration (blocs B et D)

1. **Contrat d'extension dans `pyxtpanel`** (B.1.1 à B.1.3) : API publique, points d'entrée.
2. **Reprise du code** (D.1.2) : copier `_spec.py` (devient `kinds/_spec.py` avec `VizSpec`), `_data.py` (sépare le calcul : `data/…`), `style.py` (devient `style/` : thèmes, palettes, labels, context ; `draw/` pour les primitives `direct_label`, `integer_ticks`, `concise_dates`), puis les 8 `kinds/*.py` (une fonction de calcul dans `data/<famille>/` et une de dessin dans `kinds/<famille>/` pour chacun). **Noms, arguments et rendus inchangés.**
3. **Reprise des tests** (D.1.3) : `tests/plot/*` deviennent `tests/structure/*` et `tests/unit/*` ; les comparaisons aux tables de `pyxtpanel` restent.
4. **Galerie** (D.1.4) : `tools/galerie.py` repris tel quel, puis étendu à chaque famille.
5. **Publication de `pyxtviz` 0.0.1** (D.2.1).
6. **Côté `pyxtpanel`** (B.1.4, B.1.5) : l'extra `plot` installe `pyxtviz` ; `pyxtpanel/plot/kinds/*` deviennent des alias dépréciés qui renvoient vers `pyxtviz` ; le contrat import-linter « Matplotlib only in plot » est conservé tant que `plot/` existe, puis retiré avec lui ; la partie 6 de la documentation de `pyxtpanel` renvoie à la documentation de `pyxtviz`.

## 4. Ce qu'il ne faut pas casser

* `panel.plot("lines", variable="x")`, `xt.plot(...)` et `pyxtpanel.plot.plot(panel, kind, **options)` : mêmes noms, mêmes arguments, mêmes figures (au pixel près n'est pas exigé ; la structure et les données tracées le sont).
* Le message d'erreur sans matplotlib : « Plotting needs matplotlib: install it with pip install pyxtpanel[plot] » reste vrai (l'extra installe `pyxtviz`, qui apporte matplotlib).
* Pas de dépendance circulaire à l'importation : `pyxtpanel` n'importe `pyxtviz` que dans la fonction `plot`, au moment de l'appel.
* La CI de `pyxtpanel` (12 jobs, verte) ne doit pas exiger `pyxtviz` pour ses tests ordinaires ; un job dédié (B.1.6) teste l'intégration.
