# Catalogue des graphiques de `pyxtviz`

Source unique de la liste des graphiques (le plan [PLAN.md](PLAN.md) en reprend un point par graphique, blocs E à K). **86 types** : 8 existent déjà dans `pyxtpanel` (à migrer, bloc D) et 78 sont nouveaux, livrés en trois vagues (22, 30 et 26). Avec les variantes (options `by=`, `part=`, `style=`…), cela fait bien les « 50 à 100 graphiques » visés.

**Règle d'entrée dans le catalogue** : un graphique n'existe que s'il répond à une question qu'un analyste de panel se pose réellement (colonne « Question »), et s'il a une fonction de calcul testée (`pyxtviz.data.<nom>`). Sinon, c'est du bruit. Ajouter un graphique = ajouter une ligne ici, un point dans le plan, puis `python -m tools.nouveau graphique NOM` (point C.4.3).

**Colonnes.** *Nom* : nom du type (`pyxtviz.plot(panel, "nom", ...)` et `pyxtviz.nom(panel, ...)`). *Entrées* : ce que l'utilisateur donne (le panel est toujours le premier argument). *S'appuie sur* : ce que `pyxtpanel` calcule déjà (sinon « calcul propre » : le calcul est écrit dans `pyxtviz.data`). *Inspiration* : outil existant qui fait quelque chose de proche ; **à vérifier** avant de citer (voir [ETAT_DES_LIEUX.md](ETAT_DES_LIEUX.md)).

## Résumé

| Famille | Bloc du plan | Existants | Vague 1 | Vague 2 | Vague 3 | Total |
|---|---|---:|---:|---:|---:|---:|
| Structure et qualité des données | E | 4 | 3 | 5 | 0 | 12 |
| Distributions et variation | F | 1 | 4 | 5 | 2 | 12 |
| Relations entre variables | G | 1 | 4 | 5 | 4 | 14 |
| Dynamique dans le temps | H | 2 | 4 | 5 | 3 | 14 |
| Hétérogénéité entre unités | I | 0 | 2 | 3 | 7 | 12 |
| Événements et traitement | J | 0 | 2 | 4 | 4 | 10 |
| Diagnostics et tests | K | 0 | 3 | 3 | 6 | 12 |
| **Ensemble** | | **8** | **22** | **30** | **26** | **86** |

Version visée : **une seule publication**, la 0.0.1, avec les 86 types (décision de l'utilisateur, 19/11/2026) ; les vagues 1, 2 et 3 ne sont plus qu'un ordre de travail. La 1.0 attend la décision de l'utilisateur. La 0.1.0 est réservée à une version stable, après plusieurs publications sur PyPI et des retours d'utilisateurs (décision de l'utilisateur, 18/11/2026).

## Structure et qualité des données (bloc E)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `participation` | existant (migré) | Qui est observé, et quand ? Les unités triées par motif de présence. | panel | `xtdescribe`, motifs de présence | Stata `xtdescribe` |
| `states` | existant (migré) | Dans quel état (variable discrète) est chaque unité à chaque période ? | panel, variable | `variation`, `spells` | R `panelView` |
| `attrition` | existant (migré) | Combien d'unités entrent, sortent, survivent (Kaplan-Meier) ? | panel | `attrition` | — |
| `balance_cost` | existant (migré) | Que coûte le cylindrage : unités et observations gardées par seuil et par fenêtre ? | panel | `balance_cost` | Stata `xtbalfront` (SSC) |
| `gap_types` | vague 1 | Quelles unités ont des trous, une entrée tardive, une sortie précoce ? | panel | `gap_types` | Stata `tsreport` |
| `t_distribution` | vague 1 | Combien de périodes observe-t-on par unité, et à quelle distance du cylindré ? | panel | `xtdescribe`, `unbalancedness` | — |
| `missing_heatmap` | vague 1 | Où manquent les valeurs, par variable et par période ou par unité ? | panel, variables | `missing_report` | — |
| `missing_pattern` | vague 2 | Quelles combinaisons de variables manquent ensemble, et combien de fois ? | panel, variables | `missing_report` | Python `missingno` (matrice) |
| `coverage_by_group` | vague 2 | Le nombre d'unités observées par groupe change-t-il dans le temps ? | panel, by | calcul propre | — |
| `equations_usable` | vague 2 | Combien d'équations reste-t-il à un estimateur dynamique, par période, en différences premières et en FOD ? | panel, variable, lags | `usable_equations` | — |
| `entry_exit_cohorts` | vague 2 | Quand les unités entrent-elles et sortent-elles (cohortes d'entrée) ? | panel | `attrition`, `gap_types` | — |
| `units_timeline` | vague 2 | Quelle est la durée de vie observée de chaque unité (diagramme de Gantt) ? | panel | index trié | — |

## Distributions et variation (bloc F)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `distribution` | existant (migré) | Comment une variable se distribue-t-elle entre les unités et au sein des unités ? | panel, variable | `xtsum`, `between`, `within` | — |
| `variance_decomposition` | vague 1 | Quelle part de la variance est entre les unités, quelle part au sein ? | panel, variables | `xtsum`, `variation` | Stata `xtsum` |
| `variation_scatter` | vague 1 | Quelles variables varient assez au sein des unités pour qu'un effet fixe les identifie ? | panel, variables | `xtsum`, `residual_variation` | — |
| `violin_by_period` | vague 1 | Comment la distribution d'une variable évolue-t-elle, période après période ? | panel, variable | calcul propre | seaborn `violinplot` |
| `boxplot_by_unit` | vague 1 | Quelles unités s'écartent des autres, et quelle est la dispersion dans chacune ? | panel, variable | calcul propre | — |
| `ridgeline_time` | vague 2 | Comment la distribution se déforme-t-elle au fil du temps (crêtes superposées) ? | panel, variable | calcul propre | R `ggridges` |
| `ecdf_by_group` | vague 2 | Deux groupes ou deux périodes ont-ils la même distribution (fonctions de répartition) ? | panel, variable, by | calcul propre | seaborn `ecdfplot` |
| `qq_between_within` | vague 2 | Les moyennes par unité et les écarts au sein sont-ils normaux ? | panel, variable | `between`, `within` | — |
| `outliers_map` | vague 2 | Quelles observations sont atypiques au sein de leur unité ? | panel, variable | `within_outliers` | — |
| `time_effects` | vague 2 | Quel est l'effet moyen de chaque période, avec son incertitude ? | panel, variable | `group_mean(by="time")` | — |
| `density_compare` | vague 3 | Une distribution a-t-elle changé entre deux périodes ou deux groupes (densités superposées) ? | panel, variable, by ou periods | calcul propre | — |
| `level_shifts` | vague 3 | Où la médiane d'une unité saute-t-elle, et quelles unités dominent la variation au sein ? | panel, variable | `level_shifts` | — |

## Relations entre variables (bloc G)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `scatter` | existant (migré) | La relation entre x et y vient-elle d'écarts entre unités ou au sein des unités ? | panel, x, y | `between`, `within` | — |
| `pairplot` | vague 1 | Comment toutes les variables se relient-elles deux à deux : globalement, entre les unités, au sein des unités ? | panel, variables | `between`, `within`, `xtcorr` | seaborn `pairplot` |
| `corr_heatmap` | vague 1 | Quelles sont les corrélations globale, between et within, côte à côte ? | panel, variables | `xtcorr` | Stata `correlate` après `xtdata` |
| `scatter_by_unit` | vague 1 | La relation x-y est-elle la même pour chaque unité (nuage coloré, droite par unité) ? | panel, x, y | calcul propre | — |
| `lag_scatter` | vague 1 | Une variable est-elle persistante (x contre son retard), globalement et au sein des unités ? | panel, variable, lag | `lag`, `within` | — |
| `within_scatter_binned` | vague 2 | Quelle est la relation x-y nette des effets d'unité (nuage binné) ? | panel, x, y | `within` | Stata `binscatter` (SSC) |
| `slope_by_unit` | vague 2 | Comment les pentes unitaires de y sur x se distribuent-elles ? | panel, x, y | calcul propre (MCO par unité, descriptif) | — |
| `simpson_check` | vague 2 | La pente poolée et la pente within ont-elles le même signe (paradoxe de Simpson) ? | panel, x, y | `between`, `within` | — |
| `hexbin_big` | vague 2 | Comment voir un nuage de millions de points ? | panel, x, y | calcul propre | — |
| `corr_over_time` | vague 2 | La corrélation entre deux variables change-t-elle d'une période à l'autre ? | panel, x, y | calcul propre | — |
| `cross_corr` | vague 3 | À quel retard x anticipe-t-il y (corrélation croisée, globale et within) ? | panel, x, y, max_lag | `lag` | — |
| `bubble_periods` | vague 3 | Comment le nuage x-y, avec une taille et une couleur, évolue-t-il (petits multiples par période) ? | panel, x, y, size, color | calcul propre | Gapminder |
| `parallel_coordinates` | vague 3 | Quel profil multivarié ont les unités ? | panel, variables | calcul propre | — |
| `partial_regression` | vague 3 | Quelle relation x-y après contrôle d'autres variables (graphique de régression partielle) ? | panel, y, x, controls | `within` | — |

## Dynamique dans le temps (bloc H)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `lines` | existant (migré) | Quelles trajectoires suivent les unités, avec la moyenne par période ? | panel, variable | `group_mean` | Stata `xtline` |
| `transition` | existant (migré) | Comment les unités passent-elles d'un état à l'autre d'une période à la suivante ? | panel, variable | `xttrans` | Stata `xttrans` |
| `spaghetti` | vague 1 | Que font toutes les unités, avec quelques unités mises en avant et une bande médiane ? | panel, variable, highlight | `group_mean` | — |
| `small_multiples` | vague 1 | Que fait chaque unité (un panneau par unité, axes communs) ? | panel, variable, units | calcul propre | Stata `xtline, byopts` |
| `period_summary` | vague 1 | Quelle est la tendance centrale et la dispersion (moyenne, médiane, quantiles) par période ? | panel, variable | `group_mean` | — |
| `heatmap_unit_time` | vague 1 | Quelle forme générale a la variable sur toute la grille unités × périodes ? | panel, variable | calcul propre | — |
| `index_rebased` | vague 2 | Comment les unités évoluent-elles par rapport à une période de base (base 100) ? | panel, variable, base | calcul propre | — |
| `growth_distribution` | vague 2 | Comment se distribuent les taux de croissance, période après période ? | panel, variable | `growth` | — |
| `acf_by_unit` | vague 2 | Quelle est l'autocorrélation d'une variable, globale et unité par unité ? | panel, variable, max_lag | `autocorr` | — |
| `bump_rank` | vague 2 | Comment les rangs des unités évoluent-ils dans le temps ? | panel, variable | calcul propre | — |
| `dispersion_over_time` | vague 2 | La dispersion entre les unités augmente-t-elle ou diminue-t-elle (convergence sigma) ? | panel, variable | calcul propre | — |
| `convergence` | vague 3 | Les unités initialement basses croissent-elles plus vite (convergence bêta) ? | panel, variable | calcul propre | — |
| `seasonality` | vague 3 | Y a-t-il une saisonnalité (sous-séries par mois ou trimestre) ? | panel, variable | `seasonal` | — |
| `lorenz_periods` | vague 3 | L'inégalité entre les unités change-t-elle (courbes de Lorenz par période) ? | panel, variable | calcul propre | — |

## Hétérogénéité entre unités (bloc I)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `caterpillar_units` | vague 1 | Quelles unités sont au-dessus ou en dessous des autres, avec leur incertitude (classement des moyennes) ? | panel, variable | `between` | — |
| `group_comparison` | vague 1 | Comment des groupes (régions, traitement) se comparent-ils, en distribution et en trajectoire ? | panel, variable, by | `group_mean` | — |
| `composition_stacked` | vague 2 | Comment la composition par groupe évolue-t-elle (aires empilées) ? | panel, variable, by | calcul propre | — |
| `sorted_dot_plot` | vague 2 | Comment les unités ont-elles bougé entre deux périodes (haltères) ? | panel, variable, periods | calcul propre | — |
| `top_bottom` | vague 2 | Quelles sont les unités de tête et de queue, période par période ? | panel, variable, n | calcul propre | — |
| `slope_estimates` | vague 3 | Les pentes unitaires diffèrent-elles de la pente commune (descriptif, ce n'est pas un test) ? | panel, y, x | calcul propre | — |
| `unit_dendrogram` | vague 3 | Quelles unités ont des trajectoires voisines (dendrogramme) ? | panel, variable | calcul propre (`scipy.cluster`) | seaborn `clustermap` |
| `trajectory_clusters` | vague 3 | Quels grands types de trajectoires existent ? | panel, variable, k | calcul propre (`scipy.cluster`) | — |
| `unit_radar` | vague 3 | Comment comparer quelques unités sur plusieurs variables (radar) ? | panel, variables, units | calcul propre | — |
| `rank_stability` | vague 3 | Les rangs des unités sont-ils stables d'une période à l'autre (corrélation de rang) ? | panel, variable | calcul propre | — |
| `unit_card` | vague 3 | Fiche d'une unité : trajectoire, position dans la distribution, valeurs manquantes. | panel, unit, variables | `audit`, `xtsum` | — |
| `treemap_share` | vague 3 | Quel poids pèsent les unités ou les groupes dans le total à une période (treemap) ? | panel, variable, period | calcul propre | — |

## Événements et traitement (bloc J)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `treatment_rollout` | vague 1 | Dans quel ordre les unités sont-elles traitées (déploiement échelonné) ? | panel, indicator | `spells`, `event_time` | R `panelView` |
| `event_window_lines` | vague 1 | Que fait la variable autour de l'événement, unité par unité et en moyenne ? | panel, variable, indicator ou event_period | `event_time` | — |
| `cohort_means` | vague 2 | Les cohortes d'adoption suivent-elles des trajectoires différentes ? | panel, variable, indicator | `event_time` | — |
| `event_heatmap` | vague 2 | Carte unités × temps relatif à l'événement. | panel, variable, indicator | `event_time` | — |
| `spells_gantt` | vague 2 | Quand chaque unité est-elle dans un état donné (épisodes) ? | panel, indicator | `spells` | — |
| `pretrend_check` | vague 2 | Les groupes traités et témoins suivaient-ils les mêmes tendances avant l'événement (descriptif) ? | panel, variable, indicator | `event_time` | — |
| `event_coverage` | vague 3 | Quelle fenêtre de temps relatif est observée pour toutes les unités ? | panel, indicator | `event_time` | — |
| `duration_hist` | vague 3 | Quelle est la durée des épisodes, et leur survie ? | panel, indicator | `spells` | — |
| `hazard_by_period` | vague 3 | Quelle proportion d'unités entre ou sort à chaque période ? | panel | `attrition` | — |
| `balance_pre_post` | vague 3 | Les covariables sont-elles équilibrées entre traités et témoins (graphique d'équilibre) ? | panel, variables, indicator | calcul propre | — |

## Diagnostics et tests (bloc K)

| Nom | Vague | Question | Entrées | S'appuie sur | Inspiration |
|---|---|---|---|---|---|
| `cd_heatmap` | vague 1 | Quelles unités sont corrélées entre elles (dépendance transversale) ? | panel, variable | `xtcorr`, test `pesaran_cd` | — |
| `unitroot_by_unit` | vague 1 | Quelles unités rejettent la racine unitaire (statistique ADF par unité, valeurs critiques) ? | panel, variable | test `fisher` ou `im_pesaran_shin`, `details` | — |
| `residual_qq` | vague 1 | Les résidus sont-ils normaux (graphique quantile-quantile, global et within) ? | residuals, offsets | tests de normalité (catégorie B) | — |
| `cd_histogram` | vague 2 | Comment se distribuent les corrélations par paire d'unités (statistique CD de Pesaran) ? | panel, variable | test `pesaran_cd` | — |
| `residual_by_unit` | vague 2 | La variance des résidus diffère-t-elle selon les unités (hétéroscédasticité groupée) ? | residuals, offsets | test `wald_groupwise` | Stata `xttest3` |
| `test_pvalues` | vague 2 | Que disent plusieurs tests à la fois (tableau de bord des p-valeurs) ? | panel, variable, tests | `run_test`, `list_tests` | — |
| `residual_acf` | vague 3 | Les résidus sont-ils autocorrélés au sein des unités ? | residuals, offsets | test `wooldridge`, `autocorr` | — |
| `residual_vs_fitted` | vague 3 | Les résidus ont-ils une structure (résidus contre valeurs ajustées, lissage binné) ? | residuals, fitted | calcul propre | — |
| `influence_units` | vague 3 | Une statistique dépend-elle d'une seule unité (retrait d'une unité à la fois) ? | panel, statistique | calcul propre | — |
| `rejection_rates` | vague 3 | Quelle est la taille et la puissance d'un test (taux de rejet par simulation) ? | résultats de simulation | journal `docs/size_power` de pyxtpanel | — |
| `instrument_count` | vague 3 | Y a-t-il trop d'instruments par rapport aux unités (prolifération) ? | panel, variable, lags | `usable_equations`, test `hansen` | — |
| `residual_heatmap` | vague 3 | Où sont les grands résidus dans la grille unités × périodes ? | residuals, panel | `within` | — |

