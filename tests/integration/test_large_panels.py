"""Time guard (C.2.5): every figure is drawn on 100 000 units x 10 periods (a million rows).

The reference times measured on the author's laptop are in the comment of ``LIMIT``; the limit is
several times higher, because a shared CI runner can be much slower than a laptop.  The guard is
there to catch a figure that becomes quadratic or reads the whole panel several times, not to
measure small differences.
"""

from __future__ import annotations

import io
import time
import warnings
from collections.abc import Callable
from typing import Any

import matplotlib
import pytest
import pyxtpanel as xt

import pyxtviz as xv
from _panels import synthetic_panel

#: Seconds to build and render one figure.  Measured on a laptop on 19/11/2026: between 0.2 and
#: 7 s (``pairplot`` the slowest, 6.6 s).  ``scatter`` takes 5 s since its clouds above 200 000
#: points are drawn as one line of markers; as a collection it took 35 s.
LIMIT = 30.0

#: The call of each figure on the columns of ``synthetic_panel``.
CALLS: dict[str, Callable[[xt.PanelData], Any]] = {
    "lines": lambda p: xv.lines(p, "growth"),
    "distribution": lambda p: xv.distribution(p, "growth"),
    "scatter": lambda p: xv.scatter(p, "income", "growth"),
    "attrition": lambda p: xv.attrition(p),
    "balance_cost": lambda p: xv.balance_cost(p),
    "participation": lambda p: xv.participation(p),
    "states": lambda p: xv.states(p, "reform"),
    "transition": lambda p: xv.transition(p, "regime"),
    "gap_types": lambda p: xv.gap_types(p),
    "t_distribution": lambda p: xv.t_distribution(p),
    "missing_heatmap": lambda p: xv.missing_heatmap(p, ["growth", "income"], over="unit"),
    "variance_decomposition": lambda p: xv.variance_decomposition(p, ["growth", "income"]),
    "variation_scatter": lambda p: xv.variation_scatter(p),
    "violin_by_period": lambda p: xv.violin_by_period(p, "growth"),
    "boxplot_by_unit": lambda p: xv.boxplot_by_unit(p, "growth"),
    "corr_heatmap": lambda p: xv.corr_heatmap(p, ["growth", "income", "wage"]),
    "pairplot": lambda p: xv.pairplot(p, ["growth", "income", "wage"]),
    "scatter_by_unit": lambda p: xv.scatter_by_unit(p, "income", "growth"),
    "lag_scatter": lambda p: xv.lag_scatter(p, "growth"),
    "spaghetti": lambda p: xv.spaghetti(p, "growth"),
    "small_multiples": lambda p: xv.small_multiples(p, "growth"),
    "period_summary": lambda p: xv.period_summary(p, "growth"),
    "heatmap_unit_time": lambda p: xv.heatmap_unit_time(p, "growth"),
    "caterpillar_units": lambda p: xv.caterpillar_units(p, "growth"),
    "group_comparison": lambda p: xv.group_comparison(p, "growth", by="region"),
    "treatment_rollout": lambda p: xv.treatment_rollout(p, "reform"),
    "event_window_lines": lambda p: xv.event_window_lines(p, "growth", indicator="reform"),
    "cd_heatmap": lambda p: xv.cd_heatmap(p, "growth"),
    "unitroot_by_unit": lambda p: xv.unitroot_by_unit(p, "growth"),
    "residual_qq": lambda p: xv.residual_qq(p, "growth"),
    "ridgeline_time": lambda p: xv.ridgeline_time(p, "growth"),
    "treemap_share": lambda p: xv.treemap_share(p, "output", by="region"),
    "unit_card": lambda p: xv.unit_card(p, "growth", unit="C03"),
    "rank_stability": lambda p: xv.rank_stability(p, "growth"),
    "unit_radar": lambda p: xv.unit_radar(p, ["growth", "income", "wage"]),
    "trajectory_clusters": lambda p: xv.trajectory_clusters(p, "growth", k=3),
    "unit_dendrogram": lambda p: xv.unit_dendrogram(p, "growth"),
    "slope_estimates": lambda p: xv.slope_estimates(p, "income", "growth"),
    "top_bottom": lambda p: xv.top_bottom(p, "output"),
    "sorted_dot_plot": lambda p: xv.sorted_dot_plot(p, "output"),
    "composition_stacked": lambda p: xv.composition_stacked(p, "output", by="region", share=True),
    "lorenz_periods": lambda p: xv.lorenz_periods(p, "output"),
    "seasonality": lambda p: xv.seasonality(p, "growth", season=4),
    "convergence": lambda p: xv.convergence(p, "output"),
    "dispersion_over_time": lambda p: xv.dispersion_over_time(p, "output", measure="log_sd"),
    "bump_rank": lambda p: xv.bump_rank(p, "output"),
    "acf_by_unit": lambda p: xv.acf_by_unit(p, "growth"),
    "growth_distribution": lambda p: xv.growth_distribution(p, "output"),
    "index_rebased": lambda p: xv.index_rebased(p, "output"),
    "partial_regression": lambda p: xv.partial_regression(p, "income", "growth", controls=["wage"]),
    "parallel_coordinates": lambda p: xv.parallel_coordinates(p, ["growth", "income", "wage"]),
    "bubble_periods": lambda p: xv.bubble_periods(
        p, "income", "growth", size="wage", color="trade"
    ),
    "cross_corr": lambda p: xv.cross_corr(p, "income", "growth"),
    "corr_over_time": lambda p: xv.corr_over_time(p, "income", "growth"),
    "hexbin_big": lambda p: xv.hexbin_big(p, "income", "growth"),
    "simpson_check": lambda p: xv.simpson_check(p, "income", "growth"),
    "slope_by_unit": lambda p: xv.slope_by_unit(p, "income", "growth"),
    "within_scatter_binned": lambda p: xv.within_scatter_binned(p, "income", "growth"),
    "level_shifts": lambda p: xv.level_shifts(p, "growth"),
    "density_compare": lambda p: xv.density_compare(p, "growth", by="region"),
    "time_effects": lambda p: xv.time_effects(p, "growth"),
    "outliers_map": lambda p: xv.outliers_map(p, "growth"),
    "qq_between_within": lambda p: xv.qq_between_within(p, "growth"),
    "ecdf_by_group": lambda p: xv.ecdf_by_group(p, "growth", by="region"),
    "coverage_by_group": lambda p: xv.coverage_by_group(p, by="region"),
    "equations_usable": lambda p: xv.equations_usable(p, "growth"),
    "entry_exit_cohorts": lambda p: xv.entry_exit_cohorts(p),
    "units_timeline": lambda p: xv.units_timeline(p),
    "missing_pattern": lambda p: xv.missing_pattern(p, ["growth", "wage", "trade"]),
    "cohort_means": lambda p: xv.cohort_means(p, "growth", indicator="reform"),
    "event_heatmap": lambda p: xv.event_heatmap(p, "growth", indicator="reform"),
    "spells_gantt": lambda p: xv.spells_gantt(p, "reform"),
    "pretrend_check": lambda p: xv.pretrend_check(p, "growth", indicator="reform"),
    "event_coverage": lambda p: xv.event_coverage(p, indicator="reform"),
    "duration_hist": lambda p: xv.duration_hist(p, "regime"),
    "hazard_by_period": lambda p: xv.hazard_by_period(p),
    "cd_histogram": lambda p: xv.cd_histogram(p, "growth"),
    "residual_by_unit": lambda p: xv.residual_by_unit(p, "growth"),
    "test_pvalues": lambda p: xv.test_pvalues(p, "growth"),
    "residual_acf": lambda p: xv.residual_acf(p, "growth"),
    "residual_vs_fitted": lambda p: xv.residual_vs_fitted(p, "income", "growth"),
    "residual_heatmap": lambda p: xv.residual_heatmap(p, "growth"),
    "instrument_count": lambda p: xv.instrument_count(p, "growth"),
    "influence_units": lambda p: xv.influence_units(p, "growth"),
    "rejection_rates": lambda p: xv.rejection_rates(p),
    "balance_pre_post": lambda p: xv.balance_pre_post(
        p, ["growth", "income", "wage"], indicator="reform"
    ),
}


@pytest.fixture(scope="module")
def million_rows() -> xt.PanelData:
    return synthetic_panel(100_000, 10, drop=0.05, seed=5)


def test_the_guard_names_every_figure_that_exists() -> None:
    assert sorted(CALLS) == sorted(xv.list_kinds()), "a new figure needs its call in CALLS"


@pytest.mark.slow
@pytest.mark.parametrize("figure", sorted(CALLS))
def test_each_figure_is_drawn_on_a_million_rows_in_time(
    figure: str, million_rows: xt.PanelData
) -> None:
    assert million_rows.n_units == 100_000 and million_rows.n_obs > 900_000
    before = dict(matplotlib.rcParams)
    start = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # the automatic choice of variables warns
        result = CALLS[figure](million_rows)
        getattr(result, "figure", result).savefig(io.BytesIO(), format="png", dpi=100)
    elapsed = time.perf_counter() - start
    assert elapsed < LIMIT, f"{figure} took {elapsed:.1f} s on a million rows (limit {LIMIT} s)"
    assert dict(matplotlib.rcParams) == before
