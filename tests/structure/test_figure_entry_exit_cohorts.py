"""The figure ``entry_exit_cohorts``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.25, seed=6)


def panels(fig: Figure):  # type: ignore[no-untyped-def]
    top, bottom = fig.axes[0], fig.axes[1]
    return top, bottom


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("entry_exit_cohorts")
    assert (spec.family, spec.level, spec.wave) == ("structure", "figure", 2)
    assert spec.relies_on == ("attrition", "gap_types") and spec.gallery


def test_the_map_is_the_share_of_each_cohort_observed_in_each_period() -> None:
    fig = xv.entry_exit_cohorts(PANEL)
    result = data.entry_exit_cohorts(PANEL)
    top, _ = panels(fig)
    (image,) = top.images
    shown = np.ma.filled(image.get_array(), np.nan)
    np.testing.assert_allclose(shown, result.share)
    assert image.get_clim() == (0.0, 1.0)


def test_the_rows_are_named_by_the_entry_period_and_the_size_of_the_cohort() -> None:
    fig = xv.entry_exit_cohorts(PANEL)
    result = data.entry_exit_cohorts(PANEL)
    top, _ = panels(fig)
    names = [t.get_text() for t in top.get_yticklabels()]
    assert names[0] == f"{2000 + int(result.cohorts[0])} ({int(result.size[0])})"


def test_the_bars_count_the_entries_up_and_the_exits_down() -> None:
    fig = xv.entry_exit_cohorts(PANEL)
    result = data.entry_exit_cohorts(PANEL)
    _, bottom = panels(fig)
    up, down = [c for c in bottom.containers if isinstance(c, BarContainer)]
    assert [int(b.get_height()) for b in up] == result.entries.tolist()
    assert [int(b.get_height()) for b in down] == (-result.exits).tolist()


def test_the_note_gives_the_units_there_from_the_start() -> None:
    fig = xv.entry_exit_cohorts(PANEL)
    result = data.entry_exit_cohorts(PANEL)
    _, bottom = panels(fig)
    texts = [t.get_text() for t in bottom.texts]
    assert f"{result.n_initial} of {result.n_units} units are there from the first period" in texts
    assert {"enter", "leave"} <= set(texts)


def test_the_french_version_names_the_axes_in_french() -> None:
    fig = xv.entry_exit_cohorts(PANEL, lang="fr")
    top, bottom = panels(fig)
    assert top.get_ylabel() == "Cohorte d'entrée (unités)" and bottom.get_ylabel() == "Unités"
    assert fig._suptitle.get_text() == "Entrées et sorties des unités, par cohorte"
    assert xv.entry_exit_cohorts(PANEL, title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="no observation falls in the window"):
        xv.entry_exit_cohorts(PANEL, time=(1900, 1901))
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.entry_exit_cohorts(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.entry_exit_cohorts(PANEL, theme="slides")
    assert dict(matplotlib.rcParams) == before
