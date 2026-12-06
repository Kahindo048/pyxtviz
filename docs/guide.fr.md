# Quelle question, quelle figure

Chaque figure de `pyxtviz` répond à une question sur un panel. Trouvez la question, appelez
la figure avec le panel déclaré : `xv.<figure>(panel, ...)`. Chaque nom renvoie à son image
et à son appel dans la [galerie](gallery/figures.md). Une figure se dessine sur un `ax` que
vous donnez (« axes ») ou crée sa propre figure (« figure ») ; les options sont dans la
documentation (en anglais).

Il y a 86 figures dans 7 familles.

## diagnostics

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Quelles unités sont corrélées entre elles (dépendance transversale) ? | [`cd_heatmap`](gallery/figures.md#cd_heatmap) | axes |
| Comment se distribuent les corrélations par paire d'unités (statistique CD) ? | [`cd_histogram`](gallery/figures.md#cd_histogram) | axes |
| Une statistique dépend-elle d'une seule unité (retrait d'une unité à la fois) ? | [`influence_units`](gallery/figures.md#influence_units) | axes |
| Y a-t-il trop d'instruments par rapport aux unités (prolifération) ? | [`instrument_count`](gallery/figures.md#instrument_count) | axes |
| Quelles sont la taille et la puissance d'un test sur un panel comme celui-ci ? | [`rejection_rates`](gallery/figures.md#rejection_rates) | axes |
| Les résidus sont-ils autocorrélés au sein des unités ? | [`residual_acf`](gallery/figures.md#residual_acf) | figure |
| La variance des résidus diffère-t-elle selon les unités (hétéroscédasticité groupée) ? | [`residual_by_unit`](gallery/figures.md#residual_by_unit) | axes |
| Où sont les grands résidus dans la grille unités × périodes ? | [`residual_heatmap`](gallery/figures.md#residual_heatmap) | axes |
| Les résidus sont-ils normaux (graphique quantile-quantile, global et within) ? | [`residual_qq`](gallery/figures.md#residual_qq) | figure |
| Les résidus ont-ils une structure (résidus contre valeurs ajustées, lissage binné) ? | [`residual_vs_fitted`](gallery/figures.md#residual_vs_fitted) | axes |
| Que disent plusieurs tests à la fois (tableau de bord des p-valeurs) ? | [`test_pvalues`](gallery/figures.md#test_pvalues) | axes |
| Quelles unités rejettent la racine unitaire (statistique de Dickey-Fuller par unité) ? | [`unitroot_by_unit`](gallery/figures.md#unitroot_by_unit) | axes |

## distribution

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Quelles unités s'écartent des autres, et quelle est la dispersion dans chacune ? | [`boxplot_by_unit`](gallery/figures.md#boxplot_by_unit) | axes |
| Une distribution a-t-elle changé entre deux périodes ou deux groupes (densités superposées) ? | [`density_compare`](gallery/figures.md#density_compare) | axes |
| Comment une variable se distribue-t-elle entre les unités et au sein des unités ? | [`distribution`](gallery/figures.md#distribution) | figure |
| Deux groupes ou deux périodes ont-ils la même distribution (fonctions de répartition) ? | [`ecdf_by_group`](gallery/figures.md#ecdf_by_group) | axes |
| Où la médiane d'une unité saute-t-elle, et quelles unités dominent la variation au sein ? | [`level_shifts`](gallery/figures.md#level_shifts) | figure |
| Quelles observations sont atypiques au sein de leur unité ? | [`outliers_map`](gallery/figures.md#outliers_map) | axes |
| Les moyennes par unité et les écarts au sein sont-ils normaux ? | [`qq_between_within`](gallery/figures.md#qq_between_within) | figure |
| Comment la distribution se déforme-t-elle au fil du temps (crêtes superposées) ? | [`ridgeline_time`](gallery/figures.md#ridgeline_time) | axes |
| Quel est l'effet moyen de chaque période, avec son incertitude ? | [`time_effects`](gallery/figures.md#time_effects) | axes |
| Quelle part de la variance est entre les unités, quelle part au sein ? (Stata: xtsum) | [`variance_decomposition`](gallery/figures.md#variance_decomposition) | axes |
| Quelles variables varient assez au sein des unités pour qu'un effet fixe les identifie ? | [`variation_scatter`](gallery/figures.md#variation_scatter) | axes |
| Comment la distribution d'une variable évolue-t-elle, période après période ? | [`violin_by_period`](gallery/figures.md#violin_by_period) | axes |

## dynamics (dynamique)

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Quelle est l'autocorrélation d'une variable, globale et unité par unité ? | [`acf_by_unit`](gallery/figures.md#acf_by_unit) | axes |
| Comment les rangs des unités évoluent-ils dans le temps ? | [`bump_rank`](gallery/figures.md#bump_rank) | axes |
| Les unités initialement basses croissent-elles plus vite (convergence bêta) ? | [`convergence`](gallery/figures.md#convergence) | axes |
| La dispersion entre les unités augmente-t-elle ou diminue-t-elle (convergence sigma) ? | [`dispersion_over_time`](gallery/figures.md#dispersion_over_time) | axes |
| Comment se distribuent les taux de croissance, période après période ? | [`growth_distribution`](gallery/figures.md#growth_distribution) | axes |
| Quelle forme générale a la variable sur toute la grille unités × périodes ? | [`heatmap_unit_time`](gallery/figures.md#heatmap_unit_time) | axes |
| Comment les unités évoluent-elles par rapport à une période de base (base 100) ? | [`index_rebased`](gallery/figures.md#index_rebased) | axes |
| Quelles trajectoires suivent les unités, avec la moyenne par période ? (Stata: xtline) | [`lines`](gallery/figures.md#lines) | figure |
| L'inégalité entre les unités change-t-elle (courbes de Lorenz par période) ? | [`lorenz_periods`](gallery/figures.md#lorenz_periods) | axes |
| Quelle est la tendance centrale et la dispersion (moyenne, médiane, quantiles) par période ? | [`period_summary`](gallery/figures.md#period_summary) | axes |
| Y a-t-il une saisonnalité (sous-séries par mois ou trimestre) ? | [`seasonality`](gallery/figures.md#seasonality) | figure |
| Que fait chaque unité (un panneau par unité, axes communs) ? (Stata: xtline, byopts) | [`small_multiples`](gallery/figures.md#small_multiples) | figure |
| Que font toutes les unités, avec quelques unités mises en avant et une bande médiane ? | [`spaghetti`](gallery/figures.md#spaghetti) | axes |
| Comment les unités passent-elles d'un état à l'autre d'une période à la suivante ? (Stata: xttrans) | [`transition`](gallery/figures.md#transition) | axes |

## events (événements)

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Les covariables sont-elles équilibrées entre traités et témoins (graphique d'équilibre) ? | [`balance_pre_post`](gallery/figures.md#balance_pre_post) | axes |
| Les cohortes d'adoption suivent-elles des trajectoires différentes ? | [`cohort_means`](gallery/figures.md#cohort_means) | axes |
| Quelle est la durée des épisodes, et leur survie ? | [`duration_hist`](gallery/figures.md#duration_hist) | figure |
| Quelle fenêtre autour de l'événement est observée pour toutes les unités ? | [`event_coverage`](gallery/figures.md#event_coverage) | axes |
| Que fait la variable autour de l'événement, pour chaque unité traitée à la fois ? | [`event_heatmap`](gallery/figures.md#event_heatmap) | axes |
| Que fait la variable autour de l'événement, unité par unité et en moyenne ? | [`event_window_lines`](gallery/figures.md#event_window_lines) | axes |
| Quelle proportion d'unités entre ou sort à chaque période ? | [`hazard_by_period`](gallery/figures.md#hazard_by_period) | axes |
| Les unités traitées et témoins suivaient-elles les mêmes tendances avant l'événement ? | [`pretrend_check`](gallery/figures.md#pretrend_check) | axes |
| Quand chaque unité est-elle dans un état donné (épisodes) ? | [`spells_gantt`](gallery/figures.md#spells_gantt) | axes |
| Dans quel ordre les unités sont-elles traitées (déploiement échelonné) ? | [`treatment_rollout`](gallery/figures.md#treatment_rollout) | axes |

## heterogeneity (hétérogénéité)

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Quelles unités sont au-dessus ou en dessous des autres, avec leur incertitude (classement des moyennes) ? | [`caterpillar_units`](gallery/figures.md#caterpillar_units) | axes |
| Comment la composition par groupe évolue-t-elle (aires empilées) ? | [`composition_stacked`](gallery/figures.md#composition_stacked) | axes |
| Comment des groupes (régions, traitement) se comparent-ils, en distribution et en trajectoire ? | [`group_comparison`](gallery/figures.md#group_comparison) | figure |
| Les rangs des unités sont-ils stables d'une période à l'autre (corrélation de rangs) ? | [`rank_stability`](gallery/figures.md#rank_stability) | axes |
| Les pentes unitaires diffèrent-elles de la pente commune (descriptif, ce n'est pas un test) ? | [`slope_estimates`](gallery/figures.md#slope_estimates) | axes |
| Comment les unités ont-elles bougé entre deux périodes (haltères) ? | [`sorted_dot_plot`](gallery/figures.md#sorted_dot_plot) | axes |
| Quelles sont les unités de tête et de queue, période par période ? | [`top_bottom`](gallery/figures.md#top_bottom) | axes |
| Quels grands types de trajectoires existent ? | [`trajectory_clusters`](gallery/figures.md#trajectory_clusters) | figure |
| Quel poids pèsent les unités ou les groupes dans le total à une période (treemap) ? | [`treemap_share`](gallery/figures.md#treemap_share) | axes |
| À quoi ressemble une unité : trajectoire, position dans la distribution, valeurs manquantes ? | [`unit_card`](gallery/figures.md#unit_card) | figure |
| Quelles unités ont des trajectoires voisines (dendrogramme) ? | [`unit_dendrogram`](gallery/figures.md#unit_dendrogram) | axes |
| Comment comparer quelques unités sur plusieurs variables (radar) ? | [`unit_radar`](gallery/figures.md#unit_radar) | figure |

## relations

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Comment le nuage x-y, avec une taille et une couleur, évolue-t-il (petits multiples par période) ? | [`bubble_periods`](gallery/figures.md#bubble_periods) | figure |
| Quelles sont les corrélations globale, between et within, côte à côte ? (Stata: correlate after xtdata) | [`corr_heatmap`](gallery/figures.md#corr_heatmap) | figure |
| La corrélation entre deux variables change-t-elle d'une période à l'autre ? | [`corr_over_time`](gallery/figures.md#corr_over_time) | axes |
| À quel retard x anticipe-t-il y (corrélation croisée, globale et within) ? | [`cross_corr`](gallery/figures.md#cross_corr) | axes |
| Comment voir un nuage de millions de points ? | [`hexbin_big`](gallery/figures.md#hexbin_big) | axes |
| Une variable est-elle persistante (x contre son retard), globalement et au sein des unités ? | [`lag_scatter`](gallery/figures.md#lag_scatter) | figure |
| Comment toutes les variables se relient-elles deux à deux : globalement, entre les unités, au sein des unités ? | [`pairplot`](gallery/figures.md#pairplot) | figure |
| Quel profil multivarié ont les unités ? | [`parallel_coordinates`](gallery/figures.md#parallel_coordinates) | axes |
| Quelle relation x-y après contrôle d'autres variables (graphique de régression partielle) ? | [`partial_regression`](gallery/figures.md#partial_regression) | axes |
| La relation entre x et y vient-elle d'écarts entre unités ou au sein des unités ? | [`scatter`](gallery/figures.md#scatter) | figure |
| La relation x-y est-elle la même pour chaque unité (nuage coloré, droite par unité) ? | [`scatter_by_unit`](gallery/figures.md#scatter_by_unit) | axes |
| La pente poolée et la pente within ont-elles le même signe (paradoxe de Simpson) ? | [`simpson_check`](gallery/figures.md#simpson_check) | figure |
| Comment les pentes unitaires de y sur x se distribuent-elles ? | [`slope_by_unit`](gallery/figures.md#slope_by_unit) | axes |
| Quelle est la relation x-y nette des effets d'unité (nuage binné) ? | [`within_scatter_binned`](gallery/figures.md#within_scatter_binned) | axes |

## structure

| Question | Figure | Dessine sur |
| --- | --- | --- |
| Combien d'unités entrent, sortent, survivent (Kaplan-Meier) ? | [`attrition`](gallery/figures.md#attrition) | figure |
| Que coûte le cylindrage : unités et observations gardées par seuil et par fenêtre ? (Stata: xtbalfront (SSC)) | [`balance_cost`](gallery/figures.md#balance_cost) | figure |
| Le nombre d'unités observées par groupe change-t-il dans le temps ? | [`coverage_by_group`](gallery/figures.md#coverage_by_group) | axes |
| Quand les unités entrent-elles et sortent-elles (cohortes d'entrée) ? | [`entry_exit_cohorts`](gallery/figures.md#entry_exit_cohorts) | figure |
| Combien d'équations reste-t-il à un estimateur dynamique, par période, en différences premières et en FOD ? | [`equations_usable`](gallery/figures.md#equations_usable) | axes |
| Quelles unités ont des trous, une entrée tardive, une sortie précoce ? (Stata: tsreport) | [`gap_types`](gallery/figures.md#gap_types) | figure |
| Où manquent les valeurs, par variable et par période ou par unité ? | [`missing_heatmap`](gallery/figures.md#missing_heatmap) | axes |
| Quelles combinaisons de variables manquent ensemble, et combien de fois ? | [`missing_pattern`](gallery/figures.md#missing_pattern) | figure |
| Qui est observé, et quand ? Les unités triées par motif de présence. (Stata: xtdescribe) | [`participation`](gallery/figures.md#participation) | axes |
| Dans quel état (variable discrète) est chaque unité à chaque période ? | [`states`](gallery/figures.md#states) | axes |
| Combien de périodes observe-t-on par unité, et à quelle distance du cylindré ? | [`t_distribution`](gallery/figures.md#t_distribution) | axes |
| Quelle est la durée de vie observée de chaque unité (diagramme de Gantt) ? | [`units_timeline`](gallery/figures.md#units_timeline) | axes |
