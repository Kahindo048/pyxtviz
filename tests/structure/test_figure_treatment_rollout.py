"""The figure ``treatment_rollout``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.patches import Patch

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(25, 8, drop=0.15, seed=3)


def with_never_treated() -> xt.PanelData:
    """Six units over four periods: A, B treated at 2, C at 3, D at 4; E and F never."""
    rows = []
    for unit, start in zip("ABCDEF", (2, 2, 3, 4, 99, 99), strict=True):
        rows += [(unit, t, float(t >= start)) for t in range(1, 5)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d"]), "id", "t")


def image_of(ax: Axes) -> np.ndarray:
    (image,) = ax.images
    return np.ma.filled(image.get_array(), np.nan)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("treatment_rollout")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 1)
    assert "treatment_rollout" in xv.list_kinds("events") and spec.gallery


def test_the_cells_are_the_grid_computed_with_unobserved_cells_masked() -> None:
    ax = xv.treatment_rollout(PANEL, "reform")
    result = data.treatment_rollout(PANEL, "reform")
    np.testing.assert_allclose(image_of(ax), result.grid, equal_nan=True)
    (image,) = ax.images
    assert np.ma.getmaskarray(image.get_array()).sum() == int(np.isnan(result.grid).sum())
    assert to_hex(image.cmap(np.ma.masked)) == get_theme("paper").grid


def test_a_treated_cell_has_the_first_colour_and_a_cell_not_treated_a_tint_of_it() -> None:
    ax = xv.treatment_rollout(PANEL, "reform", palette="okabe_ito")
    cmap = ax.images[0].cmap
    assert to_hex(cmap(1.0)).upper() == "#E69F00"
    assert to_hex(cmap(0.0)) != to_hex(cmap(1.0))
    strong, light = np.array(matplotlib.colors.to_rgb(cmap(1.0))), np.array(cmap(0.0)[:3])
    assert light.mean() > strong.mean()  # lighter, so the staircase reads as dark on light


def test_the_rows_are_the_units_in_the_order_of_the_event_and_named_when_few() -> None:
    ax = xv.treatment_rollout(PANEL, "reform")
    result = data.treatment_rollout(PANEL, "reform")
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()
    assert ax.get_ylabel() == "Units, the earliest event first"
    assert xv.treatment_rollout(PANEL, "reform", sort="unit").get_ylabel() == "Units"
    many = xv.treatment_rollout(synthetic_panel(60, 4, seed=3), "reform")
    assert list(many.get_yticks()) == []  # too many to name


def test_a_dotted_line_sets_the_units_never_treated_apart() -> None:
    panel = with_never_treated()
    ax = xv.treatment_rollout(panel, "d")
    lines = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert len(lines) == 1 and list(lines[0].get_ydata()) == [3.5, 3.5]  # 4 treated: 0 to 3
    assert [t.get_text() for t in ax.get_yticklabels()][-2:] == ["E", "F"]
    assert not xv.treatment_rollout(synthetic_panel(10, 8), "reform").lines  # all are treated
    assert not xv.treatment_rollout(panel, "d", sort="unit").lines


def test_the_key_names_the_three_colours_and_only_the_unobserved_when_there_are_some() -> None:
    ax = xv.treatment_rollout(with_never_treated(), "d")
    legend = ax.get_legend()
    assert all(isinstance(h, Patch) for h in legend.legend_handles)
    assert [t.get_text() for t in legend.get_texts()] == ["Treated", "Not treated"]  # complete
    holes = xv.treatment_rollout(PANEL, "reform")
    assert [t.get_text() for t in holes.get_legend().get_texts()][-1] == "Not observed"
    assert xv.treatment_rollout(PANEL, "reform", legend=False).get_legend() is None


def test_the_columns_are_the_periods_on_the_calendar_labels() -> None:
    ax = xv.treatment_rollout(PANEL, "reform")
    assert [t.get_text() for t in ax.get_xticklabels()][0] == "2000"
    assert ax.get_xlabel() == "year"


def test_the_title_counts_the_treated_units_and_the_periods_of_the_events() -> None:
    ax = xv.treatment_rollout(with_never_treated(), "d")
    assert ax.get_title() == "d: 4 of 6 units treated, in 3 different periods"
    fr = xv.treatment_rollout(with_never_treated(), "d", lang="fr")
    assert fr.get_title() == "d : 4 unités traitées sur 6, en 3 périodes différentes"
    assert fr.get_ylabel() == "Unités, l'événement le plus précoce d'abord"
    assert fr.get_legend().get_texts()[0].get_text() == "Traité"
    assert xv.treatment_rollout(PANEL, "reform", title="").get_title() == ""


def test_the_time_window_restricts_the_columns_not_the_events() -> None:
    ax = xv.treatment_rollout(PANEL, "reform", time=(2002, 2004))
    assert image_of(ax).shape[1] == 3


def test_a_very_tall_map_is_summarised_and_says_so() -> None:
    ax = xv.treatment_rollout(synthetic_panel(2_500, 4, seed=3), "reform")
    assert image_of(ax).shape[0] == 834  # blocks of 3 units: 2 500 / 3, rounded up
    assert any("each row is the summary of 3 neighbouring units" in t.get_text() for t in ax.texts)
    assert ax.get_ylim() == pytest.approx((2_499.5, -0.5))
    assert not xv.treatment_rollout(PANEL, "reform").texts


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.treatment_rollout(PANEL, "reform", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give indicator="):
        xv.treatment_rollout(PANEL)
    with pytest.raises(VizError, match="sort must be 'event' or 'unit'"):
        xv.treatment_rollout(PANEL, "reform", sort="name")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.treatment_rollout(PANEL, "reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.treatment_rollout(PANEL, "reform", theme="slides")
    assert dict(matplotlib.rcParams) == before
