# Which question, which figure

Every figure of `pyxtviz` answers one question about a panel. Find the question, call the
figure with the declared panel: `xv.<figure>(panel, ...)`. Each name links to its picture and
its call in the [gallery](gallery/figures.md). A figure is either drawn on an `ax` you give
("axes") or makes its own figure ("figure"); see the documentation for the options.

There are 86 figures in 7 families.

## diagnostics

| Question | Figure | Draws on |
| --- | --- | --- |
| Which units are correlated with each other (cross-sectional dependence)? | [`cd_heatmap`](gallery/figures.md#cd_heatmap) | axes |
| How are the correlations between pairs of units distributed (CD statistic)? | [`cd_histogram`](gallery/figures.md#cd_histogram) | axes |
| Does a statistic of the panel hang on a single unit? | [`influence_units`](gallery/figures.md#influence_units) | axes |
| Are there too many instruments for the number of units (proliferation)? | [`instrument_count`](gallery/figures.md#instrument_count) | axes |
| What are the size and the power of a test on a panel like this one? | [`rejection_rates`](gallery/figures.md#rejection_rates) | axes |
| Are the residuals autocorrelated within the units? | [`residual_acf`](gallery/figures.md#residual_acf) | figure |
| Does the variance of the residuals differ between units (groupwise heteroskedasticity)? | [`residual_by_unit`](gallery/figures.md#residual_by_unit) | axes |
| Where are the large residuals in the grid of units and periods? | [`residual_heatmap`](gallery/figures.md#residual_heatmap) | axes |
| Are the residuals normal (quantile-quantile plot, overall and within)? | [`residual_qq`](gallery/figures.md#residual_qq) | figure |
| Do the residuals have a structure against the fitted values? | [`residual_vs_fitted`](gallery/figures.md#residual_vs_fitted) | axes |
| What do several tests say at once about one variable (p-value dashboard)? | [`test_pvalues`](gallery/figures.md#test_pvalues) | axes |
| Which units reject the unit root (Dickey-Fuller statistic of each unit)? | [`unitroot_by_unit`](gallery/figures.md#unitroot_by_unit) | axes |

## distribution

| Question | Figure | Draws on |
| --- | --- | --- |
| Which units stand apart from the others, and how spread out is each one? | [`boxplot_by_unit`](gallery/figures.md#boxplot_by_unit) | axes |
| Has a distribution changed between two periods or two groups (overlaid densities)? | [`density_compare`](gallery/figures.md#density_compare) | axes |
| How is a variable distributed between units and within units? | [`distribution`](gallery/figures.md#distribution) | figure |
| Do two groups or two periods have the same distribution (distribution functions)? | [`ecdf_by_group`](gallery/figures.md#ecdf_by_group) | axes |
| Where does the level of a unit jump, and which units dominate the variation across periods? | [`level_shifts`](gallery/figures.md#level_shifts) | figure |
| Which observations are unusual within their unit? | [`outliers_map`](gallery/figures.md#outliers_map) | axes |
| Are the unit means and the deviations within units normal? | [`qq_between_within`](gallery/figures.md#qq_between_within) | figure |
| How does the distribution change over time (overlapping ridges)? | [`ridgeline_time`](gallery/figures.md#ridgeline_time) | axes |
| What is the average effect of each period, with its uncertainty? | [`time_effects`](gallery/figures.md#time_effects) | axes |
| How much of the variance is between the units, and how much within? (Stata: xtsum) | [`variance_decomposition`](gallery/figures.md#variance_decomposition) | axes |
| Which variables vary enough within the units for a fixed effect to identify them? | [`variation_scatter`](gallery/figures.md#variation_scatter) | axes |
| How does the distribution of a variable change, period after period? | [`violin_by_period`](gallery/figures.md#violin_by_period) | axes |

## dynamics

| Question | Figure | Draws on |
| --- | --- | --- |
| What is the autocorrelation of a variable, overall and unit by unit? | [`acf_by_unit`](gallery/figures.md#acf_by_unit) | axes |
| How do the ranks of the units change over time (bump chart)? | [`bump_rank`](gallery/figures.md#bump_rank) | axes |
| Do the units that start low grow faster (beta convergence)? | [`convergence`](gallery/figures.md#convergence) | axes |
| Does the dispersion between units rise or fall (sigma convergence)? | [`dispersion_over_time`](gallery/figures.md#dispersion_over_time) | axes |
| How are the growth rates distributed, period after period? | [`growth_distribution`](gallery/figures.md#growth_distribution) | axes |
| What is the general shape of the variable over the whole grid of units and periods? | [`heatmap_unit_time`](gallery/figures.md#heatmap_unit_time) | axes |
| How do the units move relative to a base period (base 100)? | [`index_rebased`](gallery/figures.md#index_rebased) | axes |
| Which paths do the units follow, and what is the mean by period? (Stata: xtline) | [`lines`](gallery/figures.md#lines) | figure |
| Does inequality between the units change (Lorenz curves by period)? | [`lorenz_periods`](gallery/figures.md#lorenz_periods) | axes |
| What are the centre and the spread of the variable in each period? | [`period_summary`](gallery/figures.md#period_summary) | axes |
| Is there seasonality (sub-series by month or quarter)? | [`seasonality`](gallery/figures.md#seasonality) | figure |
| What does each unit do (one panel per unit, common axes)? (Stata: xtline, byopts) | [`small_multiples`](gallery/figures.md#small_multiples) | figure |
| What do all the units do, with a few in front and a median band? | [`spaghetti`](gallery/figures.md#spaghetti) | axes |
| How do units move from one state to the next between consecutive periods? (Stata: xttrans) | [`transition`](gallery/figures.md#transition) | axes |

## events

| Question | Figure | Draws on |
| --- | --- | --- |
| Are the covariates balanced between treated units and controls (balance plot)? | [`balance_pre_post`](gallery/figures.md#balance_pre_post) | axes |
| Do the cohorts of adoption follow different trajectories? | [`cohort_means`](gallery/figures.md#cohort_means) | axes |
| How long do the spells last, and how many survive? | [`duration_hist`](gallery/figures.md#duration_hist) | figure |
| Which window around the event is observed for all the units? | [`event_coverage`](gallery/figures.md#event_coverage) | axes |
| What does the variable do around the event, for every treated unit at once? | [`event_heatmap`](gallery/figures.md#event_heatmap) | axes |
| What does the variable do around the event, unit by unit and on average? | [`event_window_lines`](gallery/figures.md#event_window_lines) | axes |
| What share of the units enters or leaves at each period? | [`hazard_by_period`](gallery/figures.md#hazard_by_period) | axes |
| Did the treated and control units follow the same trends before the event? | [`pretrend_check`](gallery/figures.md#pretrend_check) | axes |
| When is each unit in a given state (spells)? | [`spells_gantt`](gallery/figures.md#spells_gantt) | axes |
| In which order are the units treated (a staggered rollout)? | [`treatment_rollout`](gallery/figures.md#treatment_rollout) | axes |

## heterogeneity

| Question | Figure | Draws on |
| --- | --- | --- |
| Which units are above or below the others, and how sure is that? | [`caterpillar_units`](gallery/figures.md#caterpillar_units) | axes |
| How does the composition by group change over time (stacked areas)? | [`composition_stacked`](gallery/figures.md#composition_stacked) | axes |
| How do groups (regions, treatment) compare, in distribution and in trajectory? | [`group_comparison`](gallery/figures.md#group_comparison) | figure |
| Are the ranks of the units stable from one period to the next (rank correlation)? | [`rank_stability`](gallery/figures.md#rank_stability) | axes |
| Do the slopes of the units differ from the common slope (descriptive)? | [`slope_estimates`](gallery/figures.md#slope_estimates) | axes |
| How did the units move between two periods (dumbbell chart)? | [`sorted_dot_plot`](gallery/figures.md#sorted_dot_plot) | axes |
| Which units are at the head and at the tail, period by period? | [`top_bottom`](gallery/figures.md#top_bottom) | axes |
| What kinds of trajectories are there (k-means clusters)? | [`trajectory_clusters`](gallery/figures.md#trajectory_clusters) | figure |
| How much do the units or groups weigh in the total in a period (treemap)? | [`treemap_share`](gallery/figures.md#treemap_share) | axes |
| What does one unit look like: trajectory, place among the others, gaps? | [`unit_card`](gallery/figures.md#unit_card) | figure |
| Which units have close trajectories (dendrogram)? | [`unit_dendrogram`](gallery/figures.md#unit_dendrogram) | axes |
| How can a few units be compared on several variables (radar chart)? | [`unit_radar`](gallery/figures.md#unit_radar) | figure |

## relations

| Question | Figure | Draws on |
| --- | --- | --- |
| How does the cloud of x and y, with a size and a colour, change over time (small multiples)? | [`bubble_periods`](gallery/figures.md#bubble_periods) | figure |
| What are the overall, between and within correlations, side by side? (Stata: correlate after xtdata) | [`corr_heatmap`](gallery/figures.md#corr_heatmap) | figure |
| Does the correlation of two variables change from one period to the next? | [`corr_over_time`](gallery/figures.md#corr_over_time) | axes |
| At which lag does x anticipate y (cross-correlation, overall and within)? | [`cross_corr`](gallery/figures.md#cross_corr) | axes |
| How can a cloud of millions of points be seen (hexagonal bins)? | [`hexbin_big`](gallery/figures.md#hexbin_big) | axes |
| Is a variable persistent: its value against its own lag, overall and within units? | [`lag_scatter`](gallery/figures.md#lag_scatter) | figure |
| How do all the variables relate two by two: overall, between units, within units? | [`pairplot`](gallery/figures.md#pairplot) | figure |
| What multivariate profile do the units have (parallel coordinates)? | [`parallel_coordinates`](gallery/figures.md#parallel_coordinates) | axes |
| What is the relation of x and y after controlling for other variables (added-variable plot)? | [`partial_regression`](gallery/figures.md#partial_regression) | axes |
| Does the relation between x and y come from differences between units or from changes within units? | [`scatter`](gallery/figures.md#scatter) | figure |
| Is the relation of y to x the same in each unit? | [`scatter_by_unit`](gallery/figures.md#scatter_by_unit) | axes |
| Do the pooled slope and the within slope have the same sign (Simpson's paradox)? | [`simpson_check`](gallery/figures.md#simpson_check) | figure |
| How are the slopes of y on x of the units distributed? | [`slope_by_unit`](gallery/figures.md#slope_by_unit) | axes |
| What is the relation of x and y net of the unit effects (binned scatter)? | [`within_scatter_binned`](gallery/figures.md#within_scatter_binned) | axes |

## structure

| Question | Figure | Draws on |
| --- | --- | --- |
| How many units enter, leave and survive (Kaplan-Meier)? | [`attrition`](gallery/figures.md#attrition) | figure |
| What does balancing cost: units and observations kept by threshold and by window? (Stata: xtbalfront (SSC)) | [`balance_cost`](gallery/figures.md#balance_cost) | figure |
| Does the number of units observed in a group change over time? | [`coverage_by_group`](gallery/figures.md#coverage_by_group) | axes |
| When do units enter and leave (cohorts of entry)? | [`entry_exit_cohorts`](gallery/figures.md#entry_exit_cohorts) | figure |
| How many equations are left to a dynamic estimator, by period, in first differences and in forward orthogonal deviations? | [`equations_usable`](gallery/figures.md#equations_usable) | axes |
| Which units have gaps, a late entry or an early exit? (Stata: tsreport) | [`gap_types`](gallery/figures.md#gap_types) | figure |
| Where are the values missing, by variable and by period or by unit? | [`missing_heatmap`](gallery/figures.md#missing_heatmap) | axes |
| Which combinations of variables are missing together, and how many times? | [`missing_pattern`](gallery/figures.md#missing_pattern) | figure |
| Who is observed, and when? The units sorted by pattern of presence. (Stata: xtdescribe) | [`participation`](gallery/figures.md#participation) | axes |
| In which state (a discrete variable) is each unit in each period? | [`states`](gallery/figures.md#states) | axes |
| How many periods is each unit observed, and how far is the panel from balanced? | [`t_distribution`](gallery/figures.md#t_distribution) | axes |
| What is the observed life of each unit (Gantt chart)? | [`units_timeline`](gallery/figures.md#units_timeline) | axes |
