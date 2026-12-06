"""The figure ``outliers_map``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("outliers_map")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 2)
    assert spec.relies_on == ("within_outliers",) and spec.gallery[0].kwargs == {"threshold": 2.5}


def test_the_cells_are_low_usual_or_high_and_empty_where_nothing_is_scored() -> None:
    ax = xv.outliers_map(PANEL, "growth", threshold=2.5)
    result = data.outliers_map(PANEL, "growth", threshold=2.5)
    (image,) = ax.images
    shown = np.ma.filled(image.get_array(), np.nan)
    expected = np.where(
        np.isnan(result.score), np.nan, np.where(result.flagged, np.sign(result.score), 0)
    )
    np.testing.assert_allclose(shown, expected)
    assert image.get_clim() == (-1.0, 1.0)


def test_the_rows_are_the_units_with_their_number_of_flags_the_most_flagged_first() -> None:
    ax = xv.outliers_map(PANEL, "growth", threshold=2.5)
    result = data.outliers_map(PANEL, "growth", threshold=2.5)
    names = [t.get_text() for t in ax.get_yticklabels()]
    assert names == [f"{u} ({n})" for u, n in zip(result.labels, result.n_flagged, strict=True)]
    assert names[0].endswith(f"({result.n_flagged.max()})")


def test_the_key_names_the_three_colours_and_the_title_the_flags() -> None:
    ax = xv.outliers_map(PANEL, "growth", threshold=2.5)
    assert [t.get_text() for t in ax.get_legend().get_texts()] == [
        "unusually high",
        "unusually low",
        "usual",
    ]
    result = data.outliers_map(PANEL, "growth", threshold=2.5)
    assert f"{result.n_flagged_total} of {result.n_scored} observations flagged" in ax.get_title()


def test_a_threshold_nobody_exceeds_says_so_instead_of_drawing_an_empty_map() -> None:
    ax = xv.outliers_map(PANEL, "growth", threshold=50.0)
    assert not ax.images
    assert ax.texts[0].get_text().startswith("No observation of growth is more than 50 robust")


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.outliers_map(PANEL, "growth", threshold=2.5, lang="fr")
    assert ax.get_ylabel() == "Unités, les plus signalées d'abord"
    assert "observations inhabituelles" in ax.get_title()
    assert [t.get_text() for t in ax.get_legend().get_texts()][-1] == "habituelle"


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.outliers_map(PANEL, "growth", threshold=2.5, ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a positive number"):
        xv.outliers_map(PANEL, "growth", threshold=-2)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.outliers_map(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.outliers_map(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
