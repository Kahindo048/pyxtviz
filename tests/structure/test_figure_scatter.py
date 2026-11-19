"""The figure ``scatter``: what is drawn, moved with its tests from pyxtpanel."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = unbalanced_panel()


def texts(fig: Figure) -> list[str]:
    return [t.get_text() for ax in fig.axes for t in ax.texts]


def test_the_figure_is_declared_in_its_family() -> None:
    spec = xv.kind_info("scatter")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 0)
    assert "scatter" in xv.list_kinds("relations")


def test_the_points_and_the_lines_are_the_computed_ones() -> None:
    fig = xv.scatter(PANEL, x="z", y="x")
    data = xv.data.scatter(PANEL, "z", "x")
    assert len(fig.axes) == 2
    for ax, part in zip(fig.axes, (data.between, data.within), strict=True):
        offsets = ax.collections[0].get_offsets()
        np.testing.assert_allclose(offsets[:, 0], part.x)
        np.testing.assert_allclose(offsets[:, 1], part.y)
        line = ax.lines[0]
        np.testing.assert_allclose(
            line.get_ydata(), part.intercept + part.slope * np.asarray(line.get_xdata())
        )
    frame = PANEL.to_frame()
    means = frame.groupby("id")[["z", "x"]].mean()
    np.testing.assert_allclose(data.between.slope, np.polyfit(means.z, means.x, 1)[0])
    assert f"n = {len(frame)}" in " ".join(texts(fig))


def test_one_panel_for_one_part_and_an_error_for_another_value() -> None:
    fig = xv.scatter(PANEL, "z", "x", part="within")
    assert len(fig.axes) == 1 and fig.axes[0].get_xlabel() == "z (dev.)"
    assert len(xv.scatter(PANEL, "z", "x", part="between").axes) == 1
    with pytest.raises(VizError, match="part must be"):
        xv.scatter(PANEL, "z", "x", part="total")  # type: ignore[arg-type]


def test_the_titles_and_labels_name_the_variables() -> None:
    fig = xv.scatter(PANEL, "z", "L.x")
    between, within = fig.axes
    assert between.get_title() == "Between: unit means of z"
    assert within.get_title() == "Within: deviations from the unit mean of z"
    assert between.get_ylabel() == "L.x" and between.get_xlabel() == "z"


def test_the_colours_come_from_the_theme_and_the_palette_and_the_line_is_the_ink() -> None:
    theme = get_theme("paper")
    fig = xv.scatter(PANEL, "z", "x")
    first = matplotlib.colors.to_hex(
        fig.axes[0].collections[0].get_facecolor()[0], keep_alpha=False
    )
    assert first == theme.colors[0]
    assert matplotlib.colors.to_hex(fig.axes[0].lines[0].get_color()) == theme.ink
    fig = xv.scatter(PANEL, "z", "x", palette="okabe_ito")
    second = matplotlib.colors.to_hex(
        fig.axes[1].collections[0].get_facecolor()[0], keep_alpha=False
    )
    assert second == "#56b4e9"


def test_a_large_panel_draws_smaller_points() -> None:
    fig = xv.scatter(PANEL, "z", "x", part="within")
    assert fig.axes[0].collections[0].get_sizes()[0] == 14  # 14 units x ~8 years: under 400 points
    import pandas as pd
    import pyxtpanel as xt

    rng = np.random.default_rng(0)
    big = pd.DataFrame(
        {
            "id": np.repeat(np.arange(50), 20),
            "t": np.tile(np.arange(20), 50),
            "x": rng.normal(size=1000),
            "y": rng.normal(size=1000),
        }
    )
    large = xv.scatter(xt.xtset(big, "id", "t"), "x", "y", part="within")
    assert large.axes[0].collections[0].get_sizes()[0] == 4


def test_the_french_version_has_french_texts_and_the_decimal_comma() -> None:
    fig = xv.scatter(PANEL, "z", "x", lang="fr")
    assert fig.axes[0].get_title().startswith("Entre")
    assert fig.axes[1].get_xlabel() == "z (écart)"
    fit = [t for t in texts(fig) if t.startswith("pente")]
    assert len(fit) == 2 and all("." not in t for t in fit)


def test_the_theme_the_title_and_the_isolation_from_matplotlib() -> None:
    before = dict(matplotlib.rcParams)
    fig = xv.scatter(PANEL, "z", "x", title="Relation", theme="dark")
    assert fig._suptitle is not None and fig._suptitle.get_text() == "Relation"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background
    assert dict(matplotlib.rcParams) == before


def test_x_and_y_are_required_and_a_bad_call_lists_the_arguments() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.scatter(PANEL, "z")  # type: ignore[call-arg]
