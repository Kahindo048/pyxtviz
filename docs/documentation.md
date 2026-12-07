# pyxtviz documentation

`pyxtviz` draws panel data: from a declared panel (`pyxtpanel.xtset`) to a finished matplotlib
figure in one line, then anything you want afterwards, because what comes back is plain matplotlib.

Every block of Python in this document is run by the test suite
(`tests/integration/test_documentation.py`), in order, in one namespace that starts with `xt`
(`pyxtpanel`), `xv` (`pyxtviz`), `frame` (a simulated table), `panel` (that table declared: 30
countries over 1995-2014 with late entries, early exits and holes) and `my_axes` (an empty
matplotlib `Axes`). A block that does not run fails the build.

Contents: [0. Getting started](#0-getting-started) ·
[1. Options shared by the figures](#1-options-shared-by-the-figures) ·
[2. Looks and languages](#2-looks-and-languages) · [3. Saving](#3-saving) ·
[4. The numbers behind a figure](#4-the-numbers-behind-a-figure) ·
[5. The figures, by family](#5-the-figures-by-family) · [6. Residuals](#6-residuals) ·
[7. Big panels](#7-big-panels) · [8. Method and validation](#8-method-and-validation) ·
[9. Annexes](#9-annexes)

## 0. Getting started

```python
import pyxtpanel as xt
import pyxtviz as xv

panel = xt.xtset(frame, "country", "year")  # frame: a DataFrame with one row per country and year
fig = xv.lines(panel, "growth")  # trajectories of a sample of units, and the mean by year
```

A figure is a function of the panel: `xv.<figure>(panel, ...)`. The first argument is always the
panel; the variables follow, and the other options are keyword-only; all are described in the
docstring of the figure (`help(xv.lines)`).

What comes back depends on the **level** of the figure:

* a figure of **one panel** (a map, a bar chart...) has the level `axes`: it takes an optional `ax=`
  to draw inside your own axes, and returns the `Axes`;
* a figure of **several panels** has the level `figure`: it takes `figsize=` and returns a `Figure`.

```python
ax = xv.states(panel, "reform")  # level "axes": returns an Axes
same = xv.states(panel, "reform", ax=my_axes)  # drawn into your own axes
assert same is my_axes
fig = xv.distribution(panel, "growth")  # level "figure": returns a Figure
assert len(fig.axes) == 2
xv.kind_info("lines").level, xv.kind_info("states").level
```

Which figures exist, and what each one answers:

```python
xv.list_kinds()  # every figure
xv.list_kinds("dynamics")  # the figures of one family
xv.list_kinds(detail=True, lang="en")  # a table: family, level, question, summary
xv.kind_info("attrition").question["en"]
```

The same list is in [guide.md](guide.md) ("which question, which figure"), and every figure with
its picture and its call is in the [gallery](gallery/figures.md). `xv.plot(panel, "heatmap_unit_time",
variable="growth")` draws a figure by its name, and `panel.plot("heatmap_unit_time",
variable="growth")` does the same from a `pyxtpanel` panel (the figures are found through the entry
point `pyxtpanel.plot_kinds`). All three ways (`xv.<figure>(...)` too) give the same figure and the
same error for a malformed call.

```python
by_name = xv.plot(panel, "heatmap_unit_time", variable="growth")
from_panel = panel.plot("heatmap_unit_time", variable="growth")
assert len(by_name.figure.axes) == len(from_panel.figure.axes)
```

The eight figures that `pyxtpanel` used to draw itself (`lines`, `distribution`, `scatter`,
`attrition`, `balance_cost`, `participation`, `states` and `transition`) still answer to
`panel.plot(...)` there, from `pyxtpanel` 0.0.5, as deprecated aliases: they warn, then call this
package. Call `xv.<figure>(panel, ...)` instead.

Leave the variable out and a numeric one that changes over time is chosen, **with a warning** that
names it: ask for the variable you mean.

## 1. Options shared by the figures

The same words mean the same thing in every figure that has the option.

**Variables.** `variable` (one), `x` and `y` (two), `variables` (a list). A name of the panel or a
Stata-style term (`"L.growth"`, `"D.income"`) is accepted wherever `pyxtpanel` accepts one.

**Units.** A panel of 565 firms cannot be drawn line by line, so a figure that draws units takes a
**sample** (`lines`: 12; the default is set by each figure and written in its docstring). The draw
is reproducible: `seed` (default 0) gives the same units every time. The note under the figure says
how many units are drawn and with which seed.

```python
xv.lines(panel, "growth", sample=5, seed=3)  # 5 units drawn at random, always the same
xv.lines(panel, "growth", units=["C01", "C02", "C03"])  # exactly these units
xv.lines(panel, "growth", units="top", sample=4)  # the 4 units with the highest mean
xv.lines(panel, "growth", highlight=["C03", "C17"])  # two units in colour (at most 3)
```

`units` is a list of labels or one of `"random"`, `"top"`, `"bottom"` (highest and lowest mean of
the variable) and `"most_varying"` (largest variance within the unit). A unit named in `highlight`
is always drawn, even if the sample missed it; beyond three, the others are grey, with a warning.

**Time.** `time=(2000, 2010)` keeps the periods between those years (either end may be `None`);
`time=[2000, 2005, 2010]` keeps exactly those periods.

```python
xv.lines(panel, "growth", time=(2000, 2010))
xv.heatmap_unit_time(panel, "growth", time=[1995, 2000, 2005, 2010])
```

**Style.** `lang`, `theme`, `palette`, `title`, `legend`: see the next section.

A call that does not make sense is refused **before** anything is drawn, with a message that says
what to change, in your language:

```python
try:
    xv.lines(panel, "growth", sample=0)
except xt.PyxtpanelError as error:  # the errors of pyxtviz are errors of pyxtpanel
    print(error)
```

## 2. Looks and languages

**Themes.** Ten themes, set for every figure from now on, for one figure, or for a block:

```python
xv.list_themes()  # accessible, dark, ggplot, minimal, mono, paper, poster, press, screen, slides
xv.lines(panel, "growth", theme="dark")  # one figure
with xv.theme("slides"):  # every figure of the block
    xv.lines(panel, "growth")
    xv.states(panel, "reform")
xv.set_theme("press")  # every figure from now on
xv.set_theme("paper")  # the default
```

The themes are shown side by side in the [gallery of themes](gallery/themes.md). A theme sets the
size of the figure, the fonts, the colours and whether the colours are doubled by line styles and
hatches (`mono`, `accessible`) so that a figure survives a black-and-white print. Drawing a figure
**never leaves anything behind** in matplotlib's global settings (`matplotlib.rcParams` is the
same before and after).

**Palettes.** The first colour carries the main series, the second the contrast, the following
ones the groups. Four palettes are checked for colour-blind readers:

```python
xv.list_palettes()  # blue_vermilion, cividis, okabe_ito, viridis
xv.lines(panel, "growth", palette="okabe_ito")
xv.lines(panel, "growth", palette=["#1b9e77", "#d95f02", "#7570b3"])  # your own colours
```

**Languages.** `lang="fr"` writes titles, labels and notes in French, with the decimal comma. The
language of one call beats the language of the session (`pyxtpanel`'s option `lang`).

```python
xv.lines(panel, "growth", lang="fr")
```

**Title and legend.** `title="..."` replaces the title of the figure, `title=""` removes it.
`legend=False` removes the legend of a figure that has one.

```python
xv.lines(panel, "growth", title="Growth of the sample", legend=False)
```

**Text stays inside the picture.** A title or a note that is longer than its panel goes on a second
line instead of running out of the picture (`tests/contract/test_text_inside_figure.py` checks it
for every figure, in three themes).

## 3. Saving

`xv.save_figure` writes PNG, PDF or SVG according to the extension, with the settings of the theme
the figure was drawn with (a PDF and an SVG keep their text as text), and leaves the figure as it
was:

```python
import tempfile
from pathlib import Path

fig = xv.lines(panel, "growth")
folder = Path(tempfile.mkdtemp())
written = xv.save_figure(fig, folder / "growth.png", dpi=200)  # a list of the files written
both = xv.save_figure(fig, folder / "growth.png", formats=(".png", ".pdf"))  # one file each
column = xv.save_figure(fig, folder / "column.pdf", page="column")  # 3.1 inches wide
[p.name for p in both]
```

`page` is `"column"` (3.1 inches), `"full"` (6.27 inches, a text width) or `"slide"` (10 × 5.625
inches); the proportions of the figure are kept, except for a slide, whose height is fixed.

Because a figure is a matplotlib object, everything else works as usual: `fig.savefig(...)`,
`fig.axes[0].set_xlim(...)`, `ax.annotate(...)`, `fig.set_size_inches(...)`.

For a figure to zoom into and to save as a web page, every figure also has an interactive version
drawn with plotly (`xv.interactive.<figure>(...)`, extra `pyxtviz[interactive]`): see
[interactive.md](interactive.md).

## 4. The numbers behind a figure

Every figure is drawn from a **computation** that has no matplotlib in it, found by the name of the
figure in `pyxtviz.data`. It returns what the figure draws, as a frozen dataclass with a
`to_frame()`:

```python
from pyxtviz import data

result = data.attrition(panel)  # the numbers of xv.attrition(panel)
table = result.to_frame()  # a pandas DataFrame
table.head()
```

The computations take the same options as the figures (variables, units, time) and are tested
against `pyxtpanel`, `pandas` and panels small enough to be computed by hand. Use them to put the
numbers of a figure in a table, to draw them your own way, or to check them.

## 5. The figures, by family

There are 86 figures in seven families, listed with their question in [guide.md](guide.md) and in the
[annexes](#9-annexes). The
examples below run on the simulated panel; the [gallery](gallery/figures.md) shows the pictures.

### 5.1 Structure: who is observed, when

`attrition`, `balance_cost`, `gap_types`, `missing_heatmap`, `participation`, `states`,
`t_distribution`. Before any estimation: how balanced is the panel, how many units are lost,
where are the holes, what would balancing cost.

```python
xv.participation(panel)  # the periods in which each unit is observed, sorted by pattern
xv.attrition(panel)  # entries, exits and Kaplan-Meier survival
xv.balance_cost(panel)  # what each minimum length and window would keep
xv.gap_types(panel)  # units by type of absence, and the length of the internal gaps
xv.t_distribution(panel)  # units by number of periods observed
xv.missing_heatmap(panel, ["growth", "wage", "trade"], over="unit")
xv.states(panel, "regime")  # who is in which state, when
```

Also in this family: `coverage_by_group`, `entry_exit_cohorts`, `equations_usable`, `missing_pattern`, `units_timeline`.

```python
xv.coverage_by_group(
    panel, by="region"
)  # Units observed in each period, one line per group of a column
xv.entry_exit_cohorts(
    panel
)  # Share of each cohort of entry still observed, and the entries and exits by period
xv.equations_usable(
    panel, "growth"
)  # Observations and usable equations by period, in differences and in deviations
xv.missing_pattern(
    panel, ["growth", "income", "wage", "trade"]
)  # Rows counted by pattern of missing variables, with the missing values of each
xv.units_timeline(
    panel, highlight=["C03", "C17"]
)  # One bar per run of consecutive periods observed, one row per unit, by entry
```

### 5.2 Distribution: between and within

`distribution`, `boxplot_by_unit`, `variance_decomposition`, `variation_scatter`,
`violin_by_period`. In a panel a variable varies between units and within them, and a fixed effect
only identifies what varies within.

```python
xv.distribution(panel, "growth")  # spread between units and within units
xv.variance_decomposition(panel, ["growth", "income"])  # share of the variance between / within
xv.variation_scatter(panel)  # which variables vary enough within units
xv.boxplot_by_unit(panel, "growth")  # the units that stand apart
xv.violin_by_period(panel, "growth")  # the distribution, period after period
```

Also in this family: `density_compare`, `ecdf_by_group`, `level_shifts`, `outliers_map`, `qq_between_within`, `ridgeline_time`, `time_effects`.

```python
xv.density_compare(
    panel, "growth", by="region"
)  # The density of the variable in each of a few groups, with their medians
xv.ecdf_by_group(
    panel, "growth", by="region"
)  # The distribution function of the variable in each group of a column
xv.level_shifts(
    panel, "growth", threshold=1.2
)  # The units that weigh most in the within variation, and the units whose level jumps
xv.outliers_map(
    panel, "growth", threshold=2.5
)  # Map of the observations far from the median of their unit, units by periods
xv.qq_between_within(
    panel, "growth"
)  # Quantile-quantile plots of the unit means and of the deviations from them
xv.ridgeline_time(
    panel, "growth"
)  # One density per period, as overlapping ridges from the earliest to the latest
xv.time_effects(
    panel, "growth"
)  # The mean deviation from the unit mean in each period, with an interval
```

### 5.3 Relations

`scatter`, `scatter_by_unit`, `lag_scatter`, `pairplot`, `corr_heatmap`. The between relation (unit
means) and the within relation (deviations from the unit mean) are often different, and sometimes
of opposite signs.

```python
xv.scatter(panel, "income", "growth")  # between and within, with the slopes
xv.scatter_by_unit(panel, "income", "growth", sample=6)  # the slope of each unit
xv.lag_scatter(panel, "growth")  # a variable against its own lag
xv.pairplot(panel, ["growth", "income", "wage"])  # scatter matrix, three correlations
xv.corr_heatmap(panel, ["growth", "income", "wage"])  # overall, between and within
```

Also in this family: `bubble_periods`, `corr_over_time`, `cross_corr`, `hexbin_big`, `parallel_coordinates`, `partial_regression`, `simpson_check`, `slope_by_unit`, `within_scatter_binned`.

```python
xv.bubble_periods(
    panel, "income", "growth", size="wage", color="trade"
)  # The cloud of x and y in a few periods, bubbles sized and coloured by two variables
xv.corr_over_time(
    panel, "income", "growth"
)  # The correlation of x and y across the units in each period, with its interval
xv.cross_corr(
    panel, "income", "growth"
)  # The correlation of x with y at each lag, overall and within units
xv.hexbin_big(
    panel, "income", "growth"
)  # The plane of x and y cut in hexagons, coloured by the number of points in each
xv.parallel_coordinates(
    panel, ["growth", "income", "wage", "trade"], highlight=["C03", "C17"]
)  # One line per unit joining its standardised mean on each of several variables
xv.partial_regression(
    panel, "income", "growth", controls=["wage"]
)  # The residuals of y against the residuals of x, given controls and unit effects
xv.simpson_check(
    panel, "income", "growth"
)  # Points and lines of some units, and the pooled, between and within slopes
xv.slope_by_unit(
    panel, "income", "growth"
)  # Histogram of the slope of each unit, with the median, within and pooled slopes
xv.within_scatter_binned(
    panel, "income", "growth"
)  # Groups of the within deviations of x, with the mean of y in each, and the line
```

### 5.4 Dynamics

`lines`, `spaghetti`, `small_multiples`, `period_summary`, `heatmap_unit_time`, `transition`.

```python
xv.lines(panel, "growth", panels=True)  # one panel per highlighted unit
xv.spaghetti(panel, "growth")  # every trajectory in grey, the median band, some in colour
xv.small_multiples(panel, "growth")  # one small panel per unit, common axes
xv.period_summary(panel, "growth")  # median, mean and percentile bands by period
xv.heatmap_unit_time(panel, "growth")  # units by periods
xv.transition(panel, "regime")  # transition matrix between consecutive observations
```

Also in this family: `acf_by_unit`, `bump_rank`, `convergence`, `dispersion_over_time`, `growth_distribution`, `index_rebased`, `lorenz_periods`, `seasonality`.

```python
xv.acf_by_unit(
    panel, "output", max_lag=6
)  # Autocorrelation of the deviations from the unit mean, overall and for each unit
xv.bump_rank(panel, "output")  # The rank of each of a few units in each period, as lines that cross
xv.convergence(
    panel, "output"
)  # Average growth of each unit against its initial level, with the line
xv.dispersion_over_time(
    panel, "output", measure="log_sd"
)  # The spread of the variable across the units in each period, with its trend
xv.growth_distribution(panel, "output")  # Box plot of the growth rates of the units in each period
xv.index_rebased(
    panel, "output", highlight=["C03", "C17"]
)  # Each unit's variable divided by its value in a base period, times 100
xv.lorenz_periods(
    panel, "output"
)  # The Lorenz curve of the variable across the units in a few periods, with the Gini
xv.seasonality(
    panel, "growth", season=4
)  # One panel per month, quarter or phase: the mean of the units, cycle after cycle
```

### 5.5 Heterogeneity

`caterpillar_units`, `group_comparison`. `by=` names a column of the panel that defines groups of
units (a region, a size class); it may be text.

```python
xv.caterpillar_units(panel, "growth")  # the mean of each unit with its interval, ranked
xv.group_comparison(
    panel, "growth", by="region"
)  # the median path and the distribution of each group
```

Also in this family (`by=` groups the units): `composition_stacked`, `rank_stability`, `slope_estimates`, `sorted_dot_plot`, `top_bottom`, `trajectory_clusters`, `treemap_share`, `unit_card`, `unit_dendrogram`, `unit_radar`.

```python
xv.composition_stacked(
    panel, "output", by="region", share=True
)  # Stacked areas: the sum of the variable in each group of a column, period by period
xv.rank_stability(
    panel, "output"
)  # The Spearman correlation of the order of the units between every two periods
xv.slope_estimates(
    panel, "income", "growth"
)  # The slope of each unit with its interval, and the common slope of the panel
xv.sorted_dot_plot(
    panel, "output", highlight=["C03", "C17"]
)  # Each unit's value in a first and a last period, joined by a bar, sorted
xv.top_bottom(
    panel, "output"
)  # A table of the n highest and n lowest units in each of a few periods
xv.trajectory_clusters(
    panel, "growth", k=3
)  # The units grouped by the shape of their trajectory, one panel per group
xv.treemap_share(
    panel, "output", by="region"
)  # A treemap of the share of each unit, grouped by a column, in one period
xv.unit_card(
    panel, "growth", unit="C03"
)  # The card of one unit: its trajectory, its place among the units and its gaps
xv.unit_dendrogram(
    panel, "growth"
)  # A clustering tree of the units by the closeness of their trajectories
xv.unit_radar(
    panel, ["growth", "income", "wage", "trade"], units=["C03", "C17"]
)  # One polygon per unit over one spoke per variable, scaled across all the units
```

### 5.6 Events

`treatment_rollout`, `event_window_lines`. An event is the first period in which a 0/1 indicator is
1 (`indicator=`), or a column that holds the period of the event (`event_period=`); units that never
have it are the controls and are kept apart.

```python
xv.treatment_rollout(panel, "reform")  # the treatment of each unit in each period, earliest first
xv.event_window_lines(
    panel, "growth", indicator="reform"
)  # the variable against the time from the event
xv.event_window_lines(panel, "growth", indicator="reform", window=(-3, 3))
```

Also in this family (`indicator=` is the 0/1 column of the event): `balance_pre_post`, `cohort_means`, `duration_hist`, `event_coverage`, `event_heatmap`, `hazard_by_period`, `pretrend_check`, `spells_gantt`.

```python
xv.balance_pre_post(
    panel, ["growth", "income", "wage", "trade"], indicator="reform"
)  # The standardised difference of each covariate between treated units and controls
xv.cohort_means(
    panel, "growth", indicator="reform"
)  # The mean of the variable in each cohort of adoption and in the units never treated
xv.duration_hist(
    panel, "regime"
)  # The spells of a state by length, and the share of them still going after t periods
xv.event_coverage(
    panel, indicator="reform"
)  # The share of treated units observed at each period from the event, and the window
xv.event_heatmap(
    panel, "income", indicator="reform", rebase=True
)  # A map of the variable for every treated unit (rows) and every period from its event
xv.hazard_by_period(
    panel
)  # The entry rate and the exit rate (hazard of leaving) of the units observed
xv.pretrend_check(
    panel, "growth", indicator="reform"
)  # Treated units and not-yet-treated controls around the event, and their gap
xv.spells_gantt(
    panel, "reform"
)  # One bar per spell in a state, one row per unit, ordered by first period in the state
```

### 5.7 Diagnostics

`cd_heatmap`, `unitroot_by_unit`, `residual_qq`. Looking at what the tests of `pyxtpanel` summarise
in one number: which units are correlated with which, which unit has a unit root, whether the
residuals are normal.

```python
xv.cd_heatmap(panel, "growth")  # correlation of every two units, and the CD statistic of Pesaran
xv.unitroot_by_unit(panel, "growth")  # the Dickey-Fuller statistic of each unit
```

`cd_heatmap` ranks the units by the average correlation with the others, and says in the figure how
many pairs it used: a pair seen together in fewer than three periods has no correlation. Its CD
statistic is the one of `pyxtpanel` (`pesaran_cd`) when every pair can be used (the two are equal to
1e-9 in the tests), but `pyxtpanel` refuses a panel with a pair below three common periods and the
figure does not. `unitroot_by_unit` draws no critical values: `pyxtpanel` does not expose them for
each unit; units whose test has no statistic are left out and counted in a note.

Also in this family (a residual figure takes the residuals as a column, see chapter 6): `cd_histogram`, `influence_units`, `instrument_count`, `residual_acf`, `residual_by_unit`, `rejection_rates`, `residual_heatmap`, `residual_vs_fitted`, `test_pvalues`.

```python
xv.cd_histogram(
    panel, "income", highlight=["C03", "C17"]
)  # The pairs of units by correlation, with the CD statistic of Pesaran in the title
xv.influence_units(
    panel, "growth"
)  # A statistic recomputed without each unit in turn: the units that move it the most
xv.instrument_count(
    panel, "growth"
)  # The instruments of a dynamic-panel GMM by lag limit, collapsed or not, against N
xv.residual_acf(
    panel, "growth"
)  # The autocorrelation of the residuals and of their differences, and a slope test
xv.residual_by_unit(
    panel, "growth", highlight=["C03"]
)  # The standard deviation of the residuals of each unit, and the groupwise Wald test
xv.rejection_rates(
    panel, replications=50
)  # Rejection rate of a panel test over simulated panels with the shape of this one
xv.residual_heatmap(
    panel, "growth", within=True
)  # A map of the residual of every unit (rows) and every period (columns)
xv.residual_vs_fitted(
    panel, "income", "growth"
)  # The residuals against the fitted values, with their mean and spread by group
xv.test_pvalues(
    panel, "growth"
)  # The p-value of several panel tests on one variable, each with its null hypothesis
```

`rejection_rates` does not look at the values of the panel, only at its shape: it simulates panels
with the same calendar, the same holes and up to `max_units` of its units, runs the test of
`pyxtpanel` on each and counts the rejections. The left end of each curve is the size (it should
lie inside the grey band that the Monte Carlo error allows around the level), the rest is the
power. Two kinds of tests can be simulated (unit roots, with a root from 1 down; cross-sectional
dependence, with a common factor of growing weight); a test that cannot run on the shape of the
panel (several need a strongly balanced panel) is named and left out. It is a guide to what a test
can do on a panel like yours, not a replacement for the size and power tables of `pyxtpanel`.

## 6. Residuals

The figures that look at residuals (`residual_qq`, `residual_by_unit`, `residual_acf`,
`residual_heatmap` and `residual_vs_fitted`, which also takes the fitted values) take the
residuals as **a column of the panel**: add the residuals of your estimator to the panel and name
the column. `pyxtviz` does not depend on any estimation package, and any estimator that gives
residuals by row will do.

```python
import numpy as np

fitted = panel.frame["growth"].mean() + 0.5 * (panel.frame["income"] - panel.frame["income"].mean())
residuals = panel.frame["growth"] - fitted  # replace by the residuals of your model
with_resid = panel.with_frame(panel.frame.assign(resid=residuals))
fig = xv.residual_qq(with_resid, "resid")  # overall and within units, against the normal
```

## 7. Big panels

A panel of 100 000 units over 10 periods (a million rows) is drawn by every figure in a few
seconds: `tests/integration/test_large_panels.py` draws and renders each figure on such a panel and
fails over 30 s (the slowest measured on the development machine, on 19/11/2026: `pairplot`, 6.6 s).
Three things make it possible: a figure that draws units draws a sample of them; a cloud of points
becomes smaller and more transparent as it grows, is rasterised in vector files (the axes and the
labels stay vector), and above 200 000 points is drawn as one line of markers; a map of a large grid
is summarised cell by cell while its axis stays in units.

## 8. Method and validation

* **One figure, one tested computation.** Each figure has a function in `pyxtviz.data` that is
  compared with `pyxtpanel` where it computes the same thing, with `pandas` where it is a standard
  statistic, and with a panel small enough for the numbers to be written by hand.
* **What is drawn is checked, never compared pixel by pixel.** A test per figure counts the artists
  (lines, bars, cells), reads the labels, titles and limits of the axes, and compares the drawn
  numbers with the computation.
* **Every figure is drawn on three panels** (balanced, with holes, large), in English and in
  French, under the ten themes, saved as PNG, PDF and SVG, with warnings treated as errors.
* **Accessibility is measured**: contrast of the first colours of each theme against its page,
  distance between colours under three simulated colour-vision deficiencies, size of the text. The
  few themes that fall short (`paper`, `ggplot`, `poster`, `minimal`, which keep the colours of
  their model) are declared with the reason, and `palette="okabe_ito"` is the answer.
* **Nothing leaks.** A figure leaves matplotlib's global settings as it found them.

Limits worth knowing: the colours of more than three series are not safe for every colour-blind
reader (use `okabe_ito`); the simulation of colour-blindness has the reserves of the method it
comes from; the titles wrap at the width of their panel by a private matplotlib method, and fall
back to the width of the figure if it disappears.

<!-- annexes: begin (written by python -m tools.guide, do not edit by hand) -->

## 9. Annexes

Written from the registry of the figures by `python -m tools.guide`: a figure that is added
appears here by itself, and a test fails if this chapter is out of date. The same table by
family, in English and in French, is in [guide.md](guide.md) and [guide.fr.md](guide.fr.md).

### 9.1 Which question, which figure

86 figures in 7 families. A figure draws on an `ax`
you give ("axes") or makes its own figure ("figure"); each name links to its picture and its
call in the [gallery](gallery/figures.md).

| Family | Question | Figure | Draws on |
| --- | --- | --- | --- |
| diagnostics | Which units are correlated with each other (cross-sectional dependence)? | [`cd_heatmap`](gallery/figures.md#cd_heatmap) | axes |
| diagnostics | How are the correlations between pairs of units distributed (CD statistic)? | [`cd_histogram`](gallery/figures.md#cd_histogram) | axes |
| diagnostics | Does a statistic of the panel hang on a single unit? | [`influence_units`](gallery/figures.md#influence_units) | axes |
| diagnostics | Are there too many instruments for the number of units (proliferation)? | [`instrument_count`](gallery/figures.md#instrument_count) | axes |
| diagnostics | What are the size and the power of a test on a panel like this one? | [`rejection_rates`](gallery/figures.md#rejection_rates) | axes |
| diagnostics | Are the residuals autocorrelated within the units? | [`residual_acf`](gallery/figures.md#residual_acf) | figure |
| diagnostics | Does the variance of the residuals differ between units (groupwise heteroskedasticity)? | [`residual_by_unit`](gallery/figures.md#residual_by_unit) | axes |
| diagnostics | Where are the large residuals in the grid of units and periods? | [`residual_heatmap`](gallery/figures.md#residual_heatmap) | axes |
| diagnostics | Are the residuals normal (quantile-quantile plot, overall and within)? | [`residual_qq`](gallery/figures.md#residual_qq) | figure |
| diagnostics | Do the residuals have a structure against the fitted values? | [`residual_vs_fitted`](gallery/figures.md#residual_vs_fitted) | axes |
| diagnostics | What do several tests say at once about one variable (p-value dashboard)? | [`test_pvalues`](gallery/figures.md#test_pvalues) | axes |
| diagnostics | Which units reject the unit root (Dickey-Fuller statistic of each unit)? | [`unitroot_by_unit`](gallery/figures.md#unitroot_by_unit) | axes |
| distribution | Which units stand apart from the others, and how spread out is each one? | [`boxplot_by_unit`](gallery/figures.md#boxplot_by_unit) | axes |
| distribution | Has a distribution changed between two periods or two groups (overlaid densities)? | [`density_compare`](gallery/figures.md#density_compare) | axes |
| distribution | How is a variable distributed between units and within units? | [`distribution`](gallery/figures.md#distribution) | figure |
| distribution | Do two groups or two periods have the same distribution (distribution functions)? | [`ecdf_by_group`](gallery/figures.md#ecdf_by_group) | axes |
| distribution | Where does the level of a unit jump, and which units dominate the variation across periods? | [`level_shifts`](gallery/figures.md#level_shifts) | figure |
| distribution | Which observations are unusual within their unit? | [`outliers_map`](gallery/figures.md#outliers_map) | axes |
| distribution | Are the unit means and the deviations within units normal? | [`qq_between_within`](gallery/figures.md#qq_between_within) | figure |
| distribution | How does the distribution change over time (overlapping ridges)? | [`ridgeline_time`](gallery/figures.md#ridgeline_time) | axes |
| distribution | What is the average effect of each period, with its uncertainty? | [`time_effects`](gallery/figures.md#time_effects) | axes |
| distribution | How much of the variance is between the units, and how much within? | [`variance_decomposition`](gallery/figures.md#variance_decomposition) | axes |
| distribution | Which variables vary enough within the units for a fixed effect to identify them? | [`variation_scatter`](gallery/figures.md#variation_scatter) | axes |
| distribution | How does the distribution of a variable change, period after period? | [`violin_by_period`](gallery/figures.md#violin_by_period) | axes |
| dynamics | What is the autocorrelation of a variable, overall and unit by unit? | [`acf_by_unit`](gallery/figures.md#acf_by_unit) | axes |
| dynamics | How do the ranks of the units change over time (bump chart)? | [`bump_rank`](gallery/figures.md#bump_rank) | axes |
| dynamics | Do the units that start low grow faster (beta convergence)? | [`convergence`](gallery/figures.md#convergence) | axes |
| dynamics | Does the dispersion between units rise or fall (sigma convergence)? | [`dispersion_over_time`](gallery/figures.md#dispersion_over_time) | axes |
| dynamics | How are the growth rates distributed, period after period? | [`growth_distribution`](gallery/figures.md#growth_distribution) | axes |
| dynamics | What is the general shape of the variable over the whole grid of units and periods? | [`heatmap_unit_time`](gallery/figures.md#heatmap_unit_time) | axes |
| dynamics | How do the units move relative to a base period (base 100)? | [`index_rebased`](gallery/figures.md#index_rebased) | axes |
| dynamics | Which paths do the units follow, and what is the mean by period? | [`lines`](gallery/figures.md#lines) | figure |
| dynamics | Does inequality between the units change (Lorenz curves by period)? | [`lorenz_periods`](gallery/figures.md#lorenz_periods) | axes |
| dynamics | What are the centre and the spread of the variable in each period? | [`period_summary`](gallery/figures.md#period_summary) | axes |
| dynamics | Is there seasonality (sub-series by month or quarter)? | [`seasonality`](gallery/figures.md#seasonality) | figure |
| dynamics | What does each unit do (one panel per unit, common axes)? | [`small_multiples`](gallery/figures.md#small_multiples) | figure |
| dynamics | What do all the units do, with a few in front and a median band? | [`spaghetti`](gallery/figures.md#spaghetti) | axes |
| dynamics | How do units move from one state to the next between consecutive periods? | [`transition`](gallery/figures.md#transition) | axes |
| events | Are the covariates balanced between treated units and controls (balance plot)? | [`balance_pre_post`](gallery/figures.md#balance_pre_post) | axes |
| events | Do the cohorts of adoption follow different trajectories? | [`cohort_means`](gallery/figures.md#cohort_means) | axes |
| events | How long do the spells last, and how many survive? | [`duration_hist`](gallery/figures.md#duration_hist) | figure |
| events | Which window around the event is observed for all the units? | [`event_coverage`](gallery/figures.md#event_coverage) | axes |
| events | What does the variable do around the event, for every treated unit at once? | [`event_heatmap`](gallery/figures.md#event_heatmap) | axes |
| events | What does the variable do around the event, unit by unit and on average? | [`event_window_lines`](gallery/figures.md#event_window_lines) | axes |
| events | What share of the units enters or leaves at each period? | [`hazard_by_period`](gallery/figures.md#hazard_by_period) | axes |
| events | Did the treated and control units follow the same trends before the event? | [`pretrend_check`](gallery/figures.md#pretrend_check) | axes |
| events | When is each unit in a given state (spells)? | [`spells_gantt`](gallery/figures.md#spells_gantt) | axes |
| events | In which order are the units treated (a staggered rollout)? | [`treatment_rollout`](gallery/figures.md#treatment_rollout) | axes |
| heterogeneity | Which units are above or below the others, and how sure is that? | [`caterpillar_units`](gallery/figures.md#caterpillar_units) | axes |
| heterogeneity | How does the composition by group change over time (stacked areas)? | [`composition_stacked`](gallery/figures.md#composition_stacked) | axes |
| heterogeneity | How do groups (regions, treatment) compare, in distribution and in trajectory? | [`group_comparison`](gallery/figures.md#group_comparison) | figure |
| heterogeneity | Are the ranks of the units stable from one period to the next (rank correlation)? | [`rank_stability`](gallery/figures.md#rank_stability) | axes |
| heterogeneity | Do the slopes of the units differ from the common slope (descriptive)? | [`slope_estimates`](gallery/figures.md#slope_estimates) | axes |
| heterogeneity | How did the units move between two periods (dumbbell chart)? | [`sorted_dot_plot`](gallery/figures.md#sorted_dot_plot) | axes |
| heterogeneity | Which units are at the head and at the tail, period by period? | [`top_bottom`](gallery/figures.md#top_bottom) | axes |
| heterogeneity | What kinds of trajectories are there (k-means clusters)? | [`trajectory_clusters`](gallery/figures.md#trajectory_clusters) | figure |
| heterogeneity | How much do the units or groups weigh in the total in a period (treemap)? | [`treemap_share`](gallery/figures.md#treemap_share) | axes |
| heterogeneity | What does one unit look like: trajectory, place among the others, gaps? | [`unit_card`](gallery/figures.md#unit_card) | figure |
| heterogeneity | Which units have close trajectories (dendrogram)? | [`unit_dendrogram`](gallery/figures.md#unit_dendrogram) | axes |
| heterogeneity | How can a few units be compared on several variables (radar chart)? | [`unit_radar`](gallery/figures.md#unit_radar) | figure |
| relations | How does the cloud of x and y, with a size and a colour, change over time (small multiples)? | [`bubble_periods`](gallery/figures.md#bubble_periods) | figure |
| relations | What are the overall, between and within correlations, side by side? | [`corr_heatmap`](gallery/figures.md#corr_heatmap) | figure |
| relations | Does the correlation of two variables change from one period to the next? | [`corr_over_time`](gallery/figures.md#corr_over_time) | axes |
| relations | At which lag does x anticipate y (cross-correlation, overall and within)? | [`cross_corr`](gallery/figures.md#cross_corr) | axes |
| relations | How can a cloud of millions of points be seen (hexagonal bins)? | [`hexbin_big`](gallery/figures.md#hexbin_big) | axes |
| relations | Is a variable persistent: its value against its own lag, overall and within units? | [`lag_scatter`](gallery/figures.md#lag_scatter) | figure |
| relations | How do all the variables relate two by two: overall, between units, within units? | [`pairplot`](gallery/figures.md#pairplot) | figure |
| relations | What multivariate profile do the units have (parallel coordinates)? | [`parallel_coordinates`](gallery/figures.md#parallel_coordinates) | axes |
| relations | What is the relation of x and y after controlling for other variables (added-variable plot)? | [`partial_regression`](gallery/figures.md#partial_regression) | axes |
| relations | Does the relation between x and y come from differences between units or from changes within units? | [`scatter`](gallery/figures.md#scatter) | figure |
| relations | Is the relation of y to x the same in each unit? | [`scatter_by_unit`](gallery/figures.md#scatter_by_unit) | axes |
| relations | Do the pooled slope and the within slope have the same sign (Simpson's paradox)? | [`simpson_check`](gallery/figures.md#simpson_check) | figure |
| relations | How are the slopes of y on x of the units distributed? | [`slope_by_unit`](gallery/figures.md#slope_by_unit) | axes |
| relations | What is the relation of x and y net of the unit effects (binned scatter)? | [`within_scatter_binned`](gallery/figures.md#within_scatter_binned) | axes |
| structure | How many units enter, leave and survive (Kaplan-Meier)? | [`attrition`](gallery/figures.md#attrition) | figure |
| structure | What does balancing cost: units and observations kept by threshold and by window? | [`balance_cost`](gallery/figures.md#balance_cost) | figure |
| structure | Does the number of units observed in a group change over time? | [`coverage_by_group`](gallery/figures.md#coverage_by_group) | axes |
| structure | When do units enter and leave (cohorts of entry)? | [`entry_exit_cohorts`](gallery/figures.md#entry_exit_cohorts) | figure |
| structure | How many equations are left to a dynamic estimator, by period, in first differences and in forward orthogonal deviations? | [`equations_usable`](gallery/figures.md#equations_usable) | axes |
| structure | Which units have gaps, a late entry or an early exit? | [`gap_types`](gallery/figures.md#gap_types) | figure |
| structure | Where are the values missing, by variable and by period or by unit? | [`missing_heatmap`](gallery/figures.md#missing_heatmap) | axes |
| structure | Which combinations of variables are missing together, and how many times? | [`missing_pattern`](gallery/figures.md#missing_pattern) | figure |
| structure | Who is observed, and when? The units sorted by pattern of presence. | [`participation`](gallery/figures.md#participation) | axes |
| structure | In which state (a discrete variable) is each unit in each period? | [`states`](gallery/figures.md#states) | axes |
| structure | How many periods is each unit observed, and how far is the panel from balanced? | [`t_distribution`](gallery/figures.md#t_distribution) | axes |
| structure | What is the observed life of each unit (Gantt chart)? | [`units_timeline`](gallery/figures.md#units_timeline) | axes |

### 9.2 What each figure takes

The groups of options each figure accepts, as described in [section 1](#1-options-shared-by-the-figures):
`variables` (the variables to draw), `units` (which units, `sample`, `seed`, `highlight`),
`time` (the periods kept) and `style` (`lang`, `theme`, `palette`, `title`, `legend`; every
figure takes them).

| Figure | What it draws | Takes |
| --- | --- | --- |
| `acf_by_unit` | Autocorrelation of the deviations from the unit mean, overall and for each unit. | `variables`, `units`, `time`, `style` |
| `attrition` | Units observed by period with entries and exits, and Kaplan-Meier survival. | `style` |
| `balance_cost` | Share of units and observations kept by each minimum length and window. | `style` |
| `balance_pre_post` | The standardised difference of each covariate between treated units and controls. | `variables`, `style` |
| `boxplot_by_unit` | A box plot of the values of each unit, in order of median. | `variables`, `units`, `time`, `style` |
| `bubble_periods` | The cloud of x and y in a few periods, bubbles sized and coloured by two variables. | `variables`, `time`, `style` |
| `bump_rank` | The rank of each of a few units in each period, as lines that cross. | `variables`, `time`, `style` |
| `caterpillar_units` | The mean of each unit with its interval, the units ranked by mean. | `variables`, `units`, `time`, `style` |
| `cd_heatmap` | A map of the correlation between every two units, with the CD statistic of Pesaran. | `variables`, `units`, `time`, `style` |
| `cd_histogram` | The pairs of units by correlation, with the CD statistic of Pesaran in the title. | `variables`, `units`, `time`, `style` |
| `cohort_means` | The mean of the variable in each cohort of adoption and in the units never treated. | `variables`, `time`, `style` |
| `composition_stacked` | Stacked areas: the sum of the variable in each group of a column, period by period. | `variables`, `time`, `style` |
| `convergence` | Average growth of each unit against its initial level, with the line. | `variables`, `time`, `style` |
| `corr_heatmap` | Three correlation matrices: overall, between units and within units. | `variables`, `style` |
| `corr_over_time` | The correlation of x and y across the units in each period, with its interval. | `variables`, `time`, `style` |
| `coverage_by_group` | Units observed in each period, one line per group of a column. | `variables`, `time`, `style` |
| `cross_corr` | The correlation of x with y at each lag, overall and within units. | `variables`, `time`, `style` |
| `density_compare` | The density of the variable in each of a few groups, with their medians. | `variables`, `time`, `style` |
| `dispersion_over_time` | The spread of the variable across the units in each period, with its trend. | `variables`, `time`, `style` |
| `distribution` | Distribution of a variable between units and within units. | `variables`, `style` |
| `duration_hist` | The spells of a state by length, and the share of them still going after t periods. | `variables`, `style` |
| `ecdf_by_group` | The distribution function of the variable in each group of a column. | `variables`, `time`, `style` |
| `entry_exit_cohorts` | Share of each cohort of entry still observed, and the entries and exits by period. | `time`, `style` |
| `equations_usable` | Observations and usable equations by period, in differences and in deviations. | `variables`, `time`, `style` |
| `event_coverage` | The share of treated units observed at each period from the event, and the window. | `style` |
| `event_heatmap` | A map of the variable for every treated unit (rows) and every period from its event. | `variables`, `style` |
| `event_window_lines` | The variable against the time from the event: each treated unit, and their mean. | `variables`, `units`, `style` |
| `gap_types` | Share of the units by type of absence, and the length of the internal gaps. | `style` |
| `group_comparison` | The median path and the distribution of the variable in each group of a column. | `variables`, `time`, `style` |
| `growth_distribution` | Box plot of the growth rates of the units in each period. | `variables`, `time`, `style` |
| `hazard_by_period` | The entry rate and the exit rate (hazard of leaving) of the units observed. | `style` |
| `heatmap_unit_time` | A map of the variable for every unit (rows) and every period (columns). | `variables`, `time`, `style` |
| `hexbin_big` | The plane of x and y cut in hexagons, coloured by the number of points in each. | `variables`, `time`, `style` |
| `index_rebased` | Each unit's variable divided by its value in a base period, times 100. | `variables`, `units`, `time`, `style` |
| `influence_units` | A statistic recomputed without each unit in turn: the units that move it the most. | `variables`, `style` |
| `instrument_count` | The instruments of a dynamic-panel GMM by lag limit, collapsed or not, against N. | `variables`, `style` |
| `lag_scatter` | A variable against its own lag, overall and within units, with the slopes. | `variables`, `style` |
| `level_shifts` | The units that weigh most in the within variation, and the units whose level jumps. | `variables`, `style` |
| `lines` | Trajectories of a sample of units, with the mean by period. | `variables`, `units`, `time`, `style` |
| `lorenz_periods` | The Lorenz curve of the variable across the units in a few periods, with the Gini. | `variables`, `time`, `style` |
| `missing_heatmap` | Map of the share of missing values: variables by periods, or by units. | `variables`, `time`, `style` |
| `missing_pattern` | Rows counted by pattern of missing variables, with the missing values of each. | `variables`, `time`, `style` |
| `outliers_map` | Map of the observations far from the median of their unit, units by periods. | `variables`, `time`, `style` |
| `pairplot` | A matrix of scatter plots, with overall, between and within correlations. | `variables`, `style` |
| `parallel_coordinates` | One line per unit joining its standardised mean on each of several variables. | `variables`, `units`, `time`, `style` |
| `partial_regression` | The residuals of y against the residuals of x, given controls and unit effects. | `variables`, `time`, `style` |
| `participation` | Map of the periods in which each unit is observed, sorted by pattern. | `style` |
| `period_summary` | The median, the mean and two percentile bands of the variable in each period. | `variables`, `time`, `style` |
| `pretrend_check` | Treated units and not-yet-treated controls around the event, and their gap. | `variables`, `style` |
| `qq_between_within` | Quantile-quantile plots of the unit means and of the deviations from them. | `variables`, `time`, `style` |
| `rank_stability` | The Spearman correlation of the order of the units between every two periods. | `variables`, `time`, `style` |
| `rejection_rates` | Rejection rate of a panel test over simulated panels with the shape of this one. | `style` |
| `residual_acf` | The autocorrelation of the residuals and of their differences, and a slope test. | `variables`, `style` |
| `residual_by_unit` | The standard deviation of the residuals of each unit, and the groupwise Wald test. | `variables`, `units`, `style` |
| `residual_heatmap` | A map of the residual of every unit (rows) and every period (columns). | `variables`, `time`, `style` |
| `residual_qq` | Quantile-quantile plots of the residuals, as they are and within units. | `variables`, `time`, `style` |
| `residual_vs_fitted` | The residuals against the fitted values, with their mean and spread by group. | `variables`, `time`, `style` |
| `ridgeline_time` | One density per period, as overlapping ridges from the earliest to the latest. | `variables`, `time`, `style` |
| `scatter` | Between (unit means) and within (deviations) scatter plots of x and y. | `variables`, `style` |
| `scatter_by_unit` | The points and the regression line of each unit of a sample, with pooled and within slopes. | `variables`, `units`, `style` |
| `seasonality` | One panel per month, quarter or phase: the mean of the units, cycle after cycle. | `variables`, `time`, `style` |
| `simpson_check` | Points and lines of some units, and the pooled, between and within slopes. | `variables`, `units`, `time`, `style` |
| `slope_by_unit` | Histogram of the slope of each unit, with the median, within and pooled slopes. | `variables`, `time`, `style` |
| `slope_estimates` | The slope of each unit with its interval, and the common slope of the panel. | `variables`, `units`, `time`, `style` |
| `small_multiples` | One small panel per unit on common axes, over the mean of all the units. | `variables`, `units`, `time`, `style` |
| `sorted_dot_plot` | Each unit's value in a first and a last period, joined by a bar, sorted. | `variables`, `units`, `time`, `style` |
| `spaghetti` | Every unit's trajectory in grey, the median band over them, some units in colour. | `variables`, `units`, `time`, `style` |
| `spells_gantt` | One bar per spell in a state, one row per unit, ordered by first period in the state. | `variables`, `units`, `style` |
| `states` | Map of units by periods coloured by the state of a discrete variable (treatment status), missing cells distinct. | `variables`, `style` |
| `t_distribution` | Number of units by number of periods observed, with the measures of imbalance. | `style` |
| `test_pvalues` | The p-value of several panel tests on one variable, each with its null hypothesis. | `variables`, `style` |
| `time_effects` | The mean deviation from the unit mean in each period, with an interval. | `variables`, `time`, `style` |
| `top_bottom` | A table of the n highest and n lowest units in each of a few periods. | `variables`, `time`, `style` |
| `trajectory_clusters` | The units grouped by the shape of their trajectory, one panel per group. | `variables`, `time`, `style` |
| `transition` | Heat map of the transition matrix between consecutive observations. | `variables`, `style` |
| `treatment_rollout` | A map of the treatment of each unit in each period, the earliest event first. | `time`, `style` |
| `treemap_share` | A treemap of the share of each unit, grouped by a column, in one period. | `variables`, `time`, `style` |
| `unit_card` | The card of one unit: its trajectory, its place among the units and its gaps. | `variables`, `time`, `style` |
| `unit_dendrogram` | A clustering tree of the units by the closeness of their trajectories. | `variables`, `units`, `time`, `style` |
| `unit_radar` | One polygon per unit over one spoke per variable, scaled across all the units. | `variables`, `units`, `time`, `style` |
| `unitroot_by_unit` | The Dickey-Fuller statistic of each unit, filled where the unit root is rejected. | `variables`, `units`, `style` |
| `units_timeline` | One bar per run of consecutive periods observed, one row per unit, by entry. | `units`, `time`, `style` |
| `variance_decomposition` | For each variable, the share of the variation between units and within units. | `variables`, `style` |
| `variation_scatter` | Each variable by the share of its variance within units and the share of units that change. | `variables`, `style` |
| `violin_by_period` | A violin of the values of the variable in each period, with its quartiles. | `variables`, `time`, `style` |
| `within_scatter_binned` | Groups of the within deviations of x, with the mean of y in each, and the line. | `variables`, `time`, `style` |

### 9.3 Themes and palettes

Themes (10, `theme=`; each is drawn in the [gallery of the themes](gallery/themes.md)): `accessible`, `dark`, `ggplot`, `minimal`, `mono`, `paper`, `poster`, `press`, `screen`, `slides`.

Palettes (4, `palette=`): `blue_vermilion`, `cividis`, `okabe_ito`, `viridis`.

<!-- annexes: end -->
