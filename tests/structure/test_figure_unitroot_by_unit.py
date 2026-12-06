"""The figure ``unitroot_by_unit``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.patches import Patch

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(14, 30, seed=3)


def dots(ax: Axes) -> tuple[np.ndarray, np.ndarray]:
    """The rows (y) and statistics (x) of the filled dots and of the hollow ones."""
    filled, hollow = [line for line in ax.lines if line.get_marker() == "o"]
    return (
        np.column_stack([filled.get_xdata(), filled.get_ydata()]),
        np.column_stack([hollow.get_xdata(), hollow.get_ydata()]),
    )


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("unitroot_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 1)
    assert "unitroot_by_unit" in xv.list_kinds("diagnostics") and spec.gallery
    assert spec.default_sample == 100


def test_each_unit_is_a_dot_at_its_statistic_on_its_own_row() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth")
    result = data.unitroot_by_unit(PANEL, "growth")
    filled, hollow = dots(ax)
    everyone = np.vstack([filled, hollow])
    order = np.argsort(everyone[:, 1])
    np.testing.assert_allclose(everyone[order, 0], result.statistic)
    np.testing.assert_array_equal(everyone[order, 1], np.arange(result.n_units))
    assert filled.shape[0] == result.n_reject  # filled where the unit root is rejected
    assert ax.get_ylim() == (13.5, -0.5)  # the strongest rejection at the top


def test_the_rejecting_units_are_filled_with_the_first_colour_and_the_others_hollow() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth", palette="okabe_ito", level=0.2)
    theme = get_theme("paper")
    filled_line, hollow_line = [line for line in ax.lines if line.get_marker() == "o"]
    assert to_hex(filled_line.get_color()).upper() == "#E69F00"
    assert to_hex(hollow_line.get_markerfacecolor()) == theme.background
    result = data.unitroot_by_unit(PANEL, "growth", level=0.2)
    assert len(filled_line.get_xdata()) == result.n_reject > 0


def test_the_rows_are_named_and_the_units_to_mark_are_in_colour_and_bold() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth", highlight=["C03"])
    result = data.unitroot_by_unit(PANEL, "growth")
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()
    bold = [t.get_text() for t in ax.get_yticklabels() if t.get_fontweight() == "bold"]
    assert bold == ["C03"]
    many = xv.unitroot_by_unit(synthetic_panel(70, 12, seed=3), "growth", lags=1)
    assert list(many.get_yticks()) == []  # too many to name


def test_the_order_of_the_panel_can_be_kept() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth", sort="unit")
    assert [t.get_text() for t in ax.get_yticklabels()] == sorted(
        t.get_text() for t in ax.get_yticklabels()
    )


def test_the_axis_names_the_statistic_and_the_regression() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth")
    assert ax.get_xlabel() == "Dickey-Fuller t statistic (lags: 1, constant)"
    assert ax.get_ylabel() == "Units"
    other = xv.unitroot_by_unit(PANEL, "growth", lags=2, deterministics="trend")
    assert other.get_xlabel() == "Dickey-Fuller t statistic (lags: 2, constant and trend)"


def test_the_title_counts_the_units_that_reject_and_gives_the_combined_test() -> None:
    result = data.unitroot_by_unit(PANEL, "growth")
    title = xv.unitroot_by_unit(PANEL, "growth").get_title()
    assert title.startswith(f"growth: unit root rejected at 5 % for {result.n_reject} / 14 units")
    assert title.endswith("(combined test: p < 0.001)")  # 14 stationary series: a tiny p-value
    weak = xv.unitroot_by_unit(synthetic_panel(10, 12, seed=7), "income").get_title()
    assert weak == "income: unit root rejected at 5 % for 1 / 10 units (combined test: p = 0.002)"


def test_the_key_names_the_two_kinds_of_dot_and_follows_the_level_and_the_language() -> None:
    ax = xv.unitroot_by_unit(PANEL, "growth", level=0.01)
    legend = ax.get_legend()
    assert all(isinstance(h, Patch) for h in legend.legend_handles)
    assert [t.get_text() for t in legend.get_texts()] == [
        "Rejects the unit root (p < 0.01)",
        "Does not reject",
    ]
    fr = xv.unitroot_by_unit(PANEL, "growth", level=0.01, lang="fr")
    assert fr.get_legend().get_texts()[0].get_text() == "Rejette la racine unitaire (p < 0,01)"
    assert xv.unitroot_by_unit(PANEL, "growth", legend=False).get_legend() is None


def test_the_french_version_names_the_axes_and_writes_the_numbers_with_a_comma() -> None:
    fr = xv.unitroot_by_unit(synthetic_panel(10, 12, seed=7), "income", lang="fr")
    assert fr.get_title().startswith("income : racine unitaire rejetée à 5 % pour ")
    assert "." not in fr.get_title()
    assert fr.get_xlabel() == "Statistique t de Dickey-Fuller (retards : 1, constante)"
    assert fr.get_ylabel() == "Unités"


def test_a_sample_of_the_units_is_tested_and_the_note_says_so() -> None:
    panel = synthetic_panel(40, 20, seed=2)
    ax = xv.unitroot_by_unit(panel, "growth", sample=9, seed=4)
    assert "9 of 40 units (seed 4)" in [t.get_text() for t in ax.texts]
    assert len(ax.get_yticklabels()) == 9
    assert not xv.unitroot_by_unit(PANEL, "growth").texts


def test_a_unit_that_cannot_be_tested_is_said_in_the_note() -> None:
    import pandas as pd
    import pyxtpanel as xt

    rng = np.random.default_rng(1)
    rows = [(f"U{i}", t, float(rng.normal())) for i in range(8) for t in range(1, 16)]
    rows += [("Z", t, float(rng.normal())) for t in (1, 2, 3)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    ax = xv.unitroot_by_unit(panel, "x")
    assert "1 units left out: series too short" in [t.get_text() for t in ax.texts]
    assert len(ax.get_yticklabels()) == 8


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 4)).subplots()
    assert xv.unitroot_by_unit(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 4.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be 'statistic' or 'unit'"):
        xv.unitroot_by_unit(PANEL, "growth", sort="name")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        xv.unitroot_by_unit(PANEL, "growth", level=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.unitroot_by_unit(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.unitroot_by_unit(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
