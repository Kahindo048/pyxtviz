# Gallery of the figures

Every figure of `pyxtviz`, drawn on one simulated panel (30 countries over 1995-2014, with
late entries, early exits, holes, a unit effect and a staggered reform; seed 2024) with the
theme `paper`. The calls are written as they are typed; `panel` is the declared panel.
Regenerate the pictures with `python -m tools.galerie`; the themes are in
[themes.md](themes.md).

## acf_by_unit

*What is the autocorrelation of a variable, overall and unit by unit?* (dynamics)

The autocorrelation of output, overall and in each of 30 countries.

```python
xv.acf_by_unit(panel, "output", max_lag=6)
```

![The autocorrelation of output, overall and in each of 30 countries.](figures/acf_by_unit.png)

## attrition

*How many units enter, leave and survive (Kaplan-Meier)?* (structure)

Units observed by year, entries and exits, and the Kaplan-Meier survival of the units.

```python
xv.attrition(panel)
```

![Units observed by year, entries and exits, and the Kaplan-Meier survival of the units.](figures/attrition.png)

## balance_cost

*What does balancing cost: units and observations kept by threshold and by window?* (structure)

What balancing the panel keeps: by minimum length k (left) and by window (right).

```python
xv.balance_cost(panel)
```

![What balancing the panel keeps: by minimum length k (left) and by window (right).](figures/balance_cost.png)

## balance_pre_post

*Are the covariates balanced between treated units and controls (balance plot)?* (events)

How far growth, income, wage and trade of the reforming countries are from those of the countries not yet reformed, before and after the reform.

```python
xv.balance_pre_post(panel, ["growth", "income", "wage", "trade"], indicator="reform")
```

![How far growth, income, wage and trade of the reforming countries are from those of the countries not yet reformed, before and after the reform.](figures/balance_pre_post.png)

## boxplot_by_unit

*Which units stand apart from the others, and how spread out is each one?* (distribution)

The spread of growth inside each of 20 units, the highest median at the top; two units named in colour.

```python
xv.boxplot_by_unit(panel, "growth", sample=20, highlight=["C03", "C17"])
```

![The spread of growth inside each of 20 units, the highest median at the top; two units named in colour.](figures/boxplot_by_unit.png)

## bubble_periods

*How does the cloud of x and y, with a size and a colour, change over time (small multiples)?* (relations)

Growth against income in six years, the area of a bubble following wages and its colour the trade.

```python
xv.bubble_periods(panel, "income", "growth", size="wage", color="trade")
```

![Growth against income in six years, the area of a bubble following wages and its colour the trade.](figures/bubble_periods.png)

## bump_rank

*How do the ranks of the units change over time (bump chart)?* (dynamics)

The rank of the eight countries with the best average rank for output, year by year.

```python
xv.bump_rank(panel, "output")
```

![The rank of the eight countries with the best average rank for output, year by year.](figures/bump_rank.png)

## caterpillar_units

*Which units are above or below the others, and how sure is that?* (heterogeneity)

The mean growth of 25 countries with its 95 % interval, ranked; two named in colour.

```python
xv.caterpillar_units(panel, "growth", sample=25, highlight=["C03", "C17"])
```

![The mean growth of 25 countries with its 95 % interval, ranked; two named in colour.](figures/caterpillar_units.png)

## cd_heatmap

*Which units are correlated with each other (cross-sectional dependence)?* (diagnostics)

Correlation of income between every two countries, and the CD statistic of Pesaran in the title: the cells scatter around 0, as with independent countries.

```python
xv.cd_heatmap(panel, "income", highlight=["C03", "C17"])
```

![Correlation of income between every two countries, and the CD statistic of Pesaran in the title: the cells scatter around 0, as with independent countries.](figures/cd_heatmap.png)

## cd_histogram

*How are the correlations between pairs of units distributed (CD statistic)?* (diagnostics)

The correlation of income between every two countries, centred near 0 as with independent countries, with the correlations of two countries marked below.

```python
xv.cd_histogram(panel, "income", highlight=["C03", "C17"])
```

![The correlation of income between every two countries, centred near 0 as with independent countries, with the correlations of two countries marked below.](figures/cd_histogram.png)

## cohort_means

*Do the cohorts of adoption follow different trajectories?* (events)

The mean growth of the countries that adopted the reform in the same year.

```python
xv.cohort_means(panel, "growth", indicator="reform")
```

![The mean growth of the countries that adopted the reform in the same year.](figures/cohort_means.png)

## composition_stacked

*How does the composition by group change over time (stacked areas)?* (heterogeneity)

The output of the countries of each region, stacked, as a share of the total.

```python
xv.composition_stacked(panel, "output", by="region", share=True)
```

![The output of the countries of each region, stacked, as a share of the total.](figures/composition_stacked.png)

## convergence

*Do the units that start low grow faster (beta convergence)?* (dynamics)

Average yearly growth of output against its initial level, one point per country.

```python
xv.convergence(panel, "output")
```

![Average yearly growth of output against its initial level, one point per country.](figures/convergence.png)

## corr_heatmap

*What are the overall, between and within correlations, side by side?* (relations)

Overall, between and within correlations of five variables.

```python
xv.corr_heatmap(panel, ["growth", "income", "regime", "wage", "trade"])
```

![Overall, between and within correlations of five variables.](figures/corr_heatmap.png)

## corr_over_time

*Does the correlation of two variables change from one period to the next?* (relations)

The correlation of income and growth across the countries, year by year.

```python
xv.corr_over_time(panel, "income", "growth")
```

![The correlation of income and growth across the countries, year by year.](figures/corr_over_time.png)

## coverage_by_group

*Does the number of units observed in a group change over time?* (structure)

Countries observed each year in each region.

```python
xv.coverage_by_group(panel, by="region")
```

![Countries observed each year in each region.](figures/coverage_by_group.png)

## cross_corr

*At which lag does x anticipate y (cross-correlation, overall and within)?* (relations)

Income and growth: the correlation at each lag from -4 to 4 years.

```python
xv.cross_corr(panel, "income", "growth")
```

![Income and growth: the correlation at each lag from -4 to 4 years.](figures/cross_corr.png)

## density_compare

*Has a distribution changed between two periods or two groups (overlaid densities)?* (distribution)

The density of growth in each region, with the median of each.

```python
xv.density_compare(panel, "growth", by="region")
```

![The density of growth in each region, with the median of each.](figures/density_compare.png)

## dispersion_over_time

*Does the dispersion between units rise or fall (sigma convergence)?* (dynamics)

The standard deviation of the log of output across countries, year by year.

```python
xv.dispersion_over_time(panel, "output", measure="log_sd")
```

![The standard deviation of the log of output across countries, year by year.](figures/dispersion_over_time.png)

## distribution

*How is a variable distributed between units and within units?* (distribution)

Histograms of the unit means (one point per unit) and of the within values.

```python
xv.distribution(panel, "growth")
```

![Histograms of the unit means (one point per unit) and of the within values.](figures/distribution.png)

The same two samples as box plots.

```python
xv.distribution(panel, "growth", style="box")
```

![The same two samples as box plots.](figures/distribution_box.png)

## duration_hist

*How long do the spells last, and how many survive?* (events)

How long the countries stay in the highest regime, and the share of those stays that last at least a number of years.

```python
xv.duration_hist(panel, "regime")
```

![How long the countries stay in the highest regime, and the share of those stays that last at least a number of years.](figures/duration_hist.png)

## ecdf_by_group

*Do two groups or two periods have the same distribution (distribution functions)?* (distribution)

The distribution function of growth in each region.

```python
xv.ecdf_by_group(panel, "growth", by="region")
```

![The distribution function of growth in each region.](figures/ecdf_by_group.png)

## entry_exit_cohorts

*When do units enter and leave (cohorts of entry)?* (structure)

Countries by year of entry: how long each cohort stays, and who enters and leaves.

```python
xv.entry_exit_cohorts(panel)
```

![Countries by year of entry: how long each cohort stays, and who enters and leaves.](figures/entry_exit_cohorts.png)

## equations_usable

*How many equations are left to a dynamic estimator, by period, in first differences and in forward orthogonal deviations?* (structure)

Equations left to a model of growth with one lag, in each year.

```python
xv.equations_usable(panel, "growth")
```

![Equations left to a model of growth with one lag, in each year.](figures/equations_usable.png)

## event_coverage

*Which window around the event is observed for all the units?* (events)

The share of countries observed at each year from their reform; the shaded years are observed for every country.

```python
xv.event_coverage(panel, indicator="reform")
```

![The share of countries observed at each year from their reform; the shaded years are observed for every country.](figures/event_coverage.png)

## event_heatmap

*What does the variable do around the event, for every treated unit at once?* (events)

Income of every country around its reform, as the change from its own mean before the reform; the earliest reforms at the top.

```python
xv.event_heatmap(panel, "income", indicator="reform", rebase=True)
```

![Income of every country around its reform, as the change from its own mean before the reform; the earliest reforms at the top.](figures/event_heatmap.png)

## event_window_lines

*What does the variable do around the event, unit by unit and on average?* (events)

Income around the reform of each country, each country in grey shifted by its own mean before the reform, and the mean of all of them in colour.

```python
xv.event_window_lines(panel, "income", indicator="reform", rebase=True)
```

![Income around the reform of each country, each country in grey shifted by its own mean before the reform, and the mean of all of them in colour.](figures/event_window_lines.png)

## gap_types

*Which units have gaps, a late entry or an early exit?* (structure)

Which units are not observed in every period: the types of absence, and how long the gaps last.

```python
xv.gap_types(panel)
```

![Which units are not observed in every period: the types of absence, and how long the gaps last.](figures/gap_types.png)

## group_comparison

*How do groups (regions, treatment) compare, in distribution and in trajectory?* (heterogeneity)

Growth by region: the median and quartiles by year, and the distribution of all the values.

```python
xv.group_comparison(panel, "growth", by="region")
```

![Growth by region: the median and quartiles by year, and the distribution of all the values.](figures/group_comparison.png)

## growth_distribution

*How are the growth rates distributed, period after period?* (dynamics)

The yearly growth of output across countries, year after year.

```python
xv.growth_distribution(panel, "output")
```

![The yearly growth of output across countries, year after year.](figures/growth_distribution.png)

## hazard_by_period

*What share of the units enters or leaves at each period?* (events)

The share of the countries observed that enter and that leave at each year.

```python
xv.hazard_by_period(panel)
```

![The share of the countries observed that enter and that leave at each year.](figures/hazard_by_period.png)

## heatmap_unit_time

*What is the general shape of the variable over the whole grid of units and periods?* (dynamics)

Growth for every country and year, the countries with the highest mean at the top; grey cells are not observed.

```python
xv.heatmap_unit_time(panel, "growth")
```

![Growth for every country and year, the countries with the highest mean at the top; grey cells are not observed.](figures/heatmap_unit_time.png)

## hexbin_big

*How can a cloud of millions of points be seen (hexagonal bins)?* (relations)

Growth against income, every observation counted in hexagons.

```python
xv.hexbin_big(panel, "income", "growth")
```

![Growth against income, every observation counted in hexagons.](figures/hexbin_big.png)

## index_rebased

*How do the units move relative to a base period (base 100)?* (dynamics)

Output of 30 countries as an index, with the median of all of them.

```python
xv.index_rebased(panel, "output", highlight=["C03", "C17"])
```

![Output of 30 countries as an index, with the median of all of them.](figures/index_rebased.png)

## influence_units

*Does a statistic of the panel hang on a single unit?* (diagnostics)

The mean of growth recomputed without each country in turn: the 15 countries whose removal moves it the most.

```python
xv.influence_units(panel, "growth")
```

![The mean of growth recomputed without each country in turn: the 15 countries whose removal moves it the most.](figures/influence_units.png)

## instrument_count

*Are there too many instruments for the number of units (proliferation)?* (diagnostics)

The instruments of a dynamic model of growth with one lag, for each oldest lag used: one column per period and lag (climbing) or collapsed, against the number of countries.

```python
xv.instrument_count(panel, "growth")
```

![The instruments of a dynamic model of growth with one lag, for each oldest lag used: one column per period and lag (climbing) or collapsed, against the number of countries.](figures/instrument_count.png)

## lag_scatter

*Is a variable persistent: its value against its own lag, overall and within units?* (relations)

Growth against its value one year earlier: overall, and within countries.

```python
xv.lag_scatter(panel, "growth")
```

![Growth against its value one year earlier: overall, and within countries.](figures/lag_scatter.png)

## level_shifts

*Where does the level of a unit jump, and which units dominate the variation across periods?* (distribution)

The countries that weigh most in the variation of growth and those whose level jumps.

```python
xv.level_shifts(panel, "growth", threshold=1.2)
```

![The countries that weigh most in the variation of growth and those whose level jumps.](figures/level_shifts.png)

## lines

*Which paths do the units follow, and what is the mean by period?* (dynamics)

A sample of 14 units plus two highlighted and named ones (a highlighted unit is always drawn), and the mean of all 30 units (dashed).

```python
xv.lines(panel, "growth", sample=14, highlight=["C03", "C17"])
```

![A sample of 14 units plus two highlighted and named ones (a highlighted unit is always drawn), and the mean of all 30 units (dashed).](figures/lines.png)

One small panel per unit, on shared axes.

```python
xv.lines(panel, "growth", sample=8, panels=True)
```

![One small panel per unit, on shared axes.](figures/lines_panels.png)

The six most varying units over 2000-2010, in French.

```python
xv.lines(panel, "growth", units="most_varying", sample=6, time=(2000, 2010), lang="fr")
```

![The six most varying units over 2000-2010, in French.](figures/lines_window.png)

## lorenz_periods

*Does inequality between the units change (Lorenz curves by period)?* (dynamics)

The Lorenz curve of output across countries in five years, with the Gini of each.

```python
xv.lorenz_periods(panel, "output")
```

![The Lorenz curve of output across countries in five years, with the Gini of each.](figures/lorenz_periods.png)

## missing_heatmap

*Where are the values missing, by variable and by period or by unit?* (structure)

Where the values are missing: one row per variable, one column per year.

```python
xv.missing_heatmap(panel)
```

![Where the values are missing: one row per variable, one column per year.](figures/missing_heatmap.png)

The same share, one column per unit, the most incomplete units first.

```python
xv.missing_heatmap(panel, over="unit")
```

![The same share, one column per unit, the most incomplete units first.](figures/missing_heatmap_units.png)

## missing_pattern

*Which combinations of variables are missing together, and how many times?* (structure)

The combinations of wage, trade and the other variables that are missing together.

```python
xv.missing_pattern(panel, ["growth", "income", "wage", "trade"])
```

![The combinations of wage, trade and the other variables that are missing together.](figures/missing_pattern.png)

## outliers_map

*Which observations are unusual within their unit?* (distribution)

The observations of growth that are far from the median of their country.

```python
xv.outliers_map(panel, "growth", threshold=2.5)
```

![The observations of growth that are far from the median of their country.](figures/outliers_map.png)

## pairplot

*How do all the variables relate two by two: overall, between units, within units?* (relations)

Four variables two by two: observations, unit means, and the three correlations.

```python
xv.pairplot(panel, ["growth", "income", "wage", "trade"])
```

![Four variables two by two: observations, unit means, and the three correlations.](figures/pairplot.png)

## parallel_coordinates

*What multivariate profile do the units have (parallel coordinates)?* (relations)

The profile of the countries on growth, income, wage and trade, with two in colour.

```python
xv.parallel_coordinates(panel, ["growth", "income", "wage", "trade"], highlight=["C03", "C17"])
```

![The profile of the countries on growth, income, wage and trade, with two in colour.](figures/parallel_coordinates.png)

## partial_regression

*What is the relation of x and y after controlling for other variables (added-variable plot)?* (relations)

Growth against income given wages and the country effects.

```python
xv.partial_regression(panel, "income", "growth", controls=["wage"])
```

![Growth against income given wages and the country effects.](figures/partial_regression.png)

## participation

*Who is observed, and when? The units sorted by pattern of presence.* (structure)

Who is observed, and when: one row per unit, sorted by pattern of presence.

```python
xv.participation(panel)
```

![Who is observed, and when: one row per unit, sorted by pattern of presence.](figures/participation.png)

## period_summary

*What are the centre and the spread of the variable in each period?* (dynamics)

The median, the mean and the 25-75 and 5-95 percentile bands of growth by year.

```python
xv.period_summary(panel, "growth")
```

![The median, the mean and the 25-75 and 5-95 percentile bands of growth by year.](figures/period_summary.png)

## pretrend_check

*Did the treated and control units follow the same trends before the event?* (events)

Growth of the countries that adopt the reform and of those not yet reformed on the same dates, each shifted by its mean before the event, and the gap between them.

```python
xv.pretrend_check(panel, "growth", indicator="reform")
```

![Growth of the countries that adopt the reform and of those not yet reformed on the same dates, each shifted by its mean before the event, and the gap between them.](figures/pretrend_check.png)

## qq_between_within

*Are the unit means and the deviations within units normal?* (distribution)

Growth: the mean of each country, and the deviations of the years from it.

```python
xv.qq_between_within(panel, "growth")
```

![Growth: the mean of each country, and the deviations of the years from it.](figures/qq_between_within.png)

## rank_stability

*Are the ranks of the units stable from one period to the next (rank correlation)?* (heterogeneity)

The rank correlation of the countries' output between every two years.

```python
xv.rank_stability(panel, "output")
```

![The rank correlation of the countries' output between every two years.](figures/rank_stability.png)

## rejection_rates

*What are the size and the power of a test on a panel like this one?* (diagnostics)

The Pesaran CD test of cross-sectional dependence on panels simulated with the countries, the periods and the holes of the example: its size at no effect and its power as a common factor grows.

```python
xv.rejection_rates(panel, replications=50)
```

![The Pesaran CD test of cross-sectional dependence on panels simulated with the countries, the periods and the holes of the example: its size at no effect and its power as a common factor grows.](figures/rejection_rates.png)

## residual_acf

*Are the residuals autocorrelated within the units?* (diagnostics)

The autocorrelation of growth within the countries by lag, and that of its first differences, which independent errors put near -0.5 at lag 1.

```python
xv.residual_acf(panel, "growth")
```

![The autocorrelation of growth within the countries by lag, and that of its first differences, which independent errors put near -0.5 at lag 1.](figures/residual_acf.png)

## residual_by_unit

*Does the variance of the residuals differ between units (groupwise heteroskedasticity)?* (diagnostics)

The spread of each country's growth around its own mean, the widest first, against the overall spread (dashed), with the groupwise Wald test in the title.

```python
xv.residual_by_unit(panel, "growth", highlight=["C03"])
```

![The spread of each country's growth around its own mean, the widest first, against the overall spread (dashed), with the groupwise Wald test in the title.](figures/residual_by_unit.png)

## residual_heatmap

*Where are the large residuals in the grid of units and periods?* (diagnostics)

Growth of every country and year in standard deviations, standing in for residuals, the country with the largest value at the top; the note counts those beyond 3.

```python
xv.residual_heatmap(panel, "growth", within=True)
```

![Growth of every country and year in standard deviations, standing in for residuals, the country with the largest value at the top; the note counts those beyond 3.](figures/residual_heatmap.png)

## residual_qq

*Are the residuals normal (quantile-quantile plot, overall and within)?* (diagnostics)

Growth of the gallery panel standing in for the residuals of a model: overall and within countries, against the normal distribution.

```python
xv.residual_qq(panel, "growth")
```

![Growth of the gallery panel standing in for the residuals of a model: overall and within countries, against the normal distribution.](figures/residual_qq.png)

## residual_vs_fitted

*Do the residuals have a structure against the fitted values?* (diagnostics)

The residuals against the fitted values, with the mean (dots, 95 % bars) and the spread (band) of each group of fitted values; here growth stands in for the residuals and income for the fitted values.

```python
xv.residual_vs_fitted(panel, "income", "growth")
```

![The residuals against the fitted values, with the mean (dots, 95 % bars) and the spread (band) of each group of fitted values; here growth stands in for the residuals and income for the fitted values.](figures/residual_vs_fitted.png)

## ridgeline_time

*How does the distribution change over time (overlapping ridges)?* (distribution)

The distribution of growth in each year, the earliest at the top.

```python
xv.ridgeline_time(panel, "growth")
```

![The distribution of growth in each year, the earliest at the top.](figures/ridgeline_time.png)

## scatter

*Does the relation between x and y come from differences between units or from changes within units?* (relations)

Income against growth: one point per unit between units, one per observation within.

```python
xv.scatter(panel, "income", "growth")
```

![Income against growth: one point per unit between units, one per observation within.](figures/scatter.png)

Only the within panel: deviations from each unit's own means.

```python
xv.scatter(panel, "income", "growth", part="within")
```

![Only the within panel: deviations from each unit's own means.](figures/scatter_within.png)

## scatter_by_unit

*Is the relation of y to x the same in each unit?* (relations)

The line of growth on income inside each of 12 units; two units named in colour.

```python
xv.scatter_by_unit(panel, "income", "growth", highlight=["C03", "C17"])
```

![The line of growth on income inside each of 12 units; two units named in colour.](figures/scatter_by_unit.png)

## seasonality

*Is there seasonality (sub-series by month or quarter)?* (dynamics)

Growth cut in cycles of four years (the gallery years are not months): one panel per year of the cycle.

```python
xv.seasonality(panel, "growth", season=4)
```

![Growth cut in cycles of four years (the gallery years are not months): one panel per year of the cycle.](figures/seasonality.png)

## simpson_check

*Do the pooled slope and the within slope have the same sign (Simpson's paradox)?* (relations)

Growth on income: the lines of some countries and the three slopes.

```python
xv.simpson_check(panel, "income", "growth")
```

![Growth on income: the lines of some countries and the three slopes.](figures/simpson_check.png)

## slope_by_unit

*How are the slopes of y on x of the units distributed?* (relations)

The slope of growth on income in each country, with the within and pooled slopes.

```python
xv.slope_by_unit(panel, "income", "growth")
```

![The slope of growth on income in each country, with the within and pooled slopes.](figures/slope_by_unit.png)

## slope_estimates

*Do the slopes of the units differ from the common slope (descriptive)?* (heterogeneity)

The slope of growth on income in 40 countries, with the common slope as a line.

```python
xv.slope_estimates(panel, "income", "growth")
```

![The slope of growth on income in 40 countries, with the common slope as a line.](figures/slope_estimates.png)

## small_multiples

*What does each unit do (one panel per unit, common axes)?* (dynamics)

Sixteen countries, one panel each, on common axes over the dashed mean; two in colour, ordered by mean.

```python
xv.small_multiples(panel, "growth", highlight=["C03", "C17"], sort="mean")
```

![Sixteen countries, one panel each, on common axes over the dashed mean; two in colour, ordered by mean.](figures/small_multiples.png)

## sorted_dot_plot

*How did the units move between two periods (dumbbell chart)?* (heterogeneity)

Output of 30 countries in the first and the last year, sorted by the last one.

```python
xv.sorted_dot_plot(panel, "output", highlight=["C03", "C17"])
```

![Output of 30 countries in the first and the last year, sorted by the last one.](figures/sorted_dot_plot.png)

## spaghetti

*What do all the units do, with a few in front and a median band?* (dynamics)

Every country's growth in grey, the median and quartiles by year, and two countries named in colour.

```python
xv.spaghetti(panel, "growth", highlight=["C03", "C17"])
```

![Every country's growth in grey, the median and quartiles by year, and two countries named in colour.](figures/spaghetti.png)

## spells_gantt

*When is each unit in a given state (spells)?* (events)

The years in which each of 40 countries has a reform in force.

```python
xv.spells_gantt(panel, "reform")
```

![The years in which each of 40 countries has a reform in force.](figures/spells_gantt.png)

## states

*In which state (a discrete variable) is each unit in each period?* (structure)

The state of the reform for each country and year, the earliest adopters first.

```python
xv.states(panel, "reform")
```

![The state of the reform for each country and year, the earliest adopters first.](figures/states.png)

## t_distribution

*How many periods is each unit observed, and how far is the panel from balanced?* (structure)

How many periods each unit is observed, against the full calendar.

```python
xv.t_distribution(panel)
```

![How many periods each unit is observed, against the full calendar.](figures/t_distribution.png)

## test_pvalues

*What do several tests say at once about one variable (p-value dashboard)?* (diagnostics)

The p-value of unit-root and cross-sectional dependence tests on growth, each with its null hypothesis; the tests that need a strongly balanced panel say why they did not run.

```python
xv.test_pvalues(panel, "growth")
```

![The p-value of unit-root and cross-sectional dependence tests on growth, each with its null hypothesis; the tests that need a strongly balanced panel say why they did not run.](figures/test_pvalues.png)

## time_effects

*What is the average effect of each period, with its uncertainty?* (distribution)

The average deviation of growth from the mean of its country, year by year.

```python
xv.time_effects(panel, "growth")
```

![The average deviation of growth from the mean of its country, year by year.](figures/time_effects.png)

## top_bottom

*Which units are at the head and at the tail, period by period?* (heterogeneity)

The five countries with the highest and the lowest output in eight years.

```python
xv.top_bottom(panel, "output")
```

![The five countries with the highest and the lowest output in eight years.](figures/top_bottom.png)

## trajectory_clusters

*What kinds of trajectories are there (k-means clusters)?* (heterogeneity)

Three kinds of growth trajectories among the countries, the mean of each in bold.

```python
xv.trajectory_clusters(panel, "growth", k=3)
```

![Three kinds of growth trajectories among the countries, the mean of each in bold.](figures/trajectory_clusters.png)

## transition

*How do units move from one state to the next between consecutive periods?* (dynamics)

How countries move between three growth regimes from one observation to the next.

```python
xv.transition(panel, "regime")
```

![How countries move between three growth regimes from one observation to the next.](figures/transition.png)

The same matrix in French (decimal comma), leaving out the pairs across a gap.

```python
xv.transition(panel, "regime", gaps="strict", lang="fr")
```

![The same matrix in French (decimal comma), leaving out the pairs across a gap.](figures/transition_fr.png)

## treatment_rollout

*In which order are the units treated (a staggered rollout)?* (events)

The staggered reform: each country switches it on in its own year, the earliest at the top, the countries never treated at the bottom.

```python
xv.treatment_rollout(panel, "reform")
```

![The staggered reform: each country switches it on in its own year, the earliest at the top, the countries never treated at the bottom.](figures/treatment_rollout.png)

## treemap_share

*How much do the units or groups weigh in the total in a period (treemap)?* (heterogeneity)

The share of each country in the output of the last year, by region.

```python
xv.treemap_share(panel, "output", by="region")
```

![The share of each country in the output of the last year, by region.](figures/treemap_share.png)

## unit_card

*What does one unit look like: trajectory, place among the others, gaps?* (heterogeneity)

The card of country C03: growth over the quartiles of all, its place and its gaps.

```python
xv.unit_card(panel, "growth", unit="C03")
```

![The card of country C03: growth over the quartiles of all, its place and its gaps.](figures/unit_card.png)

## unit_dendrogram

*Which units have close trajectories (dendrogram)?* (heterogeneity)

The 40 countries whose growth moves together, cut into four clusters.

```python
xv.unit_dendrogram(panel, "growth")
```

![The 40 countries whose growth moves together, cut into four clusters.](figures/unit_dendrogram.png)

## unit_radar

*How can a few units be compared on several variables (radar chart)?* (heterogeneity)

Two countries compared on growth, income, wage and trade, scaled across the panel.

```python
xv.unit_radar(panel, ["growth", "income", "wage", "trade"], units=["C03", "C17"])
```

![Two countries compared on growth, income, wage and trade, scaled across the panel.](figures/unit_radar.png)

## unitroot_by_unit

*Which units reject the unit root (Dickey-Fuller statistic of each unit)?* (diagnostics)

The Dickey-Fuller statistic of each country's growth, the strongest rejection at the top; filled dots reject a unit root at 5 %.

```python
xv.unitroot_by_unit(panel, "growth", highlight=["C03"])
```

![The Dickey-Fuller statistic of each country's growth, the strongest rejection at the top; filled dots reject a unit root at 5 %.](figures/unitroot_by_unit.png)

## units_timeline

*What is the observed life of each unit (Gantt chart)?* (structure)

The periods in which each of 30 countries is observed, with two of them in colour.

```python
xv.units_timeline(panel, highlight=["C03", "C17"])
```

![The periods in which each of 30 countries is observed, with two of them in colour.](figures/units_timeline.png)

## variance_decomposition

*How much of the variance is between the units, and how much within?* (distribution)

Between and within shares of the variation of four variables.

```python
xv.variance_decomposition(panel, ["growth", "income", "trade", "wage"])
```

![Between and within shares of the variation of four variables.](figures/variance_decomposition.png)

## variation_scatter

*Which variables vary enough within the units for a fixed effect to identify them?* (distribution)

Which variables a fixed effect can use: the within share and the units that change.

```python
xv.variation_scatter(panel)
```

![Which variables a fixed effect can use: the within share and the units that change.](figures/variation_scatter.png)

## violin_by_period

*How does the distribution of a variable change, period after period?* (distribution)

The distribution of the growth rate in each year: width, quartiles and median.

```python
xv.violin_by_period(panel, "growth")
```

![The distribution of the growth rate in each year: width, quartiles and median.](figures/violin_by_period.png)

## within_scatter_binned

*What is the relation of x and y net of the unit effects (binned scatter)?* (relations)

Growth against income, both net of the mean of their country, in groups of rows.

```python
xv.within_scatter_binned(panel, "income", "growth")
```

![Growth against income, both net of the mean of their country, in groups of rows.](figures/within_scatter_binned.png)
