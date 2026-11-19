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
[7. Big panels](#7-big-panels) · [8. Method and validation](#8-method-and-validation)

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
its picture and its call is in the [gallery](gallery/figures.md). `xv.plot(panel, "lines",
variable="growth")` draws a figure by its name, and `panel.plot("lines", variable="growth")` does
the same from a `pyxtpanel` panel (the figures are found through the entry point
`pyxtpanel.plot_kinds`). All three give the same figure and the same error for a malformed call.

```python
by_name = xv.plot(panel, "lines", variable="growth")
from_panel = panel.plot("lines", variable="growth")
assert len(by_name.axes) == len(from_panel.axes)
```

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

There are 86 figures in seven families, listed with their question in [guide.md](guide.md). The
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
