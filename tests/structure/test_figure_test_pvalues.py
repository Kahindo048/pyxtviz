"""The figure ``test_pvalues``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

HOLES = synthetic_panel(60, 12, drop=0.1, seed=2)
BALANCED = synthetic_panel(60, 12, drop=0.0, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("test_pvalues")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 2)
    assert spec.gallery[0].args == ("growth",)


def test_there_is_a_dot_at_the_p_value_of_each_test_that_ran() -> None:
    ax = xv.test_pvalues(BALANCED, "growth")
    result = data.test_pvalues(BALANCED, "growth")
    dots = [line for line in ax.lines if line.get_marker() == "o"]
    assert len(dots) == result.n_run == 10
    drawn = np.array([line.get_xdata()[0] for line in dots])
    np.testing.assert_allclose(drawn, np.maximum(result.pvalue[result.ran], 1e-4))
    assert ax.get_xscale() == "log" and ax.get_xlim() == (1e-4, 1.6)
    assert [t.get_text() for t in ax.get_yticklabels()] == list(result.names)
    assert [t.get_text() for t in ax.get_xticklabels()] == ["0.0001", "0.001", "0.01", "0.1", "1"]


def test_a_dot_is_filled_where_the_test_rejects_and_hollow_where_it_does_not() -> None:
    ax = xv.test_pvalues(BALANCED, "growth")
    result = data.test_pvalues(BALANCED, "growth")
    dots = [line for line in ax.lines if line.get_marker() == "o"]
    rejects = result.rejects[result.ran]
    for line, rejected in zip(dots, rejects, strict=True):
        filled = line.get_markerfacecolor() == line.get_markeredgecolor()
        assert filled == bool(rejected)
    assert [t.get_text() for t in ax.get_legend().get_texts()] == [
        "rejects the null at 5 %",
        "does not reject",
    ]
    dashed = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(dashed) == 1 and dashed[0].get_xdata()[0] == 0.05


def test_each_test_has_its_null_written_and_the_tests_that_did_not_run_say_why() -> None:
    ax = xv.test_pvalues(HOLES, "growth")
    texts = [t.get_text() for t in ax.texts]
    assert "H0: all panels contain unit roots" in texts
    assert "H0: the units are cross-sectionally independent" in texts
    assert any(t.startswith("not run: hadri needs a strongly balanced panel") for t in texts)
    assert "p < 0.001" in " ".join(texts) and "p = 0.159" in " ".join(texts)


def test_the_title_counts_the_rejections_and_the_tests_that_could_not_run() -> None:
    ax = xv.test_pvalues(HOLES, "growth")
    assert (
        ax.get_title() == "growth: 2 of 3 tests reject their null at 5 %\n8 tests could not be run"
    )
    full = xv.test_pvalues(BALANCED, "growth", tests=["pesaran_cd", "lm_cross_section"])
    assert full.get_title() == "growth: 1 of 2 tests reject their null at 5 %"


def test_a_sample_of_units_is_announced() -> None:
    big = synthetic_panel(500, 8, drop=0.0, seed=1)
    ax = xv.test_pvalues(big, "growth", tests=["pesaran_cd"])
    assert ax.get_title().endswith("run on 200 of 500 units (seed 0)")


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.test_pvalues(BALANCED, "growth", tests=["pesaran_cd"], lang="fr")
    assert ax.get_title().startswith("growth : 0 tests sur 1 rejettent")
    assert ax.get_xlabel() == "p-valeur (échelle log)"
    assert any(t.get_text().startswith("H0 : les corrélations entre unités") for t in ax.texts)
    assert xv.test_pvalues(BALANCED, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.test_pvalues(HOLES, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="level must be"):
        xv.test_pvalues(HOLES, "growth", level=2)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.test_pvalues(HOLES, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.test_pvalues(HOLES, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
