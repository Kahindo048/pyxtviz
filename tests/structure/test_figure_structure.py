"""The figures ``attrition`` and ``balance_cost``: drawn data equal computed data."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import hand_panel, unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

HAND = hand_panel()
PANEL = unbalanced_panel()


def texts(fig: Figure) -> list[str]:
    return [t.get_text() for ax in fig.axes for t in ax.texts] + [
        ax.get_title(loc) for ax in fig.axes for loc in ("center", "left")
    ]


def test_both_figures_are_declared_in_the_structure_family() -> None:
    for name, stata in (("attrition", None), ("balance_cost", "xtbalfront (SSC)")):
        spec = xv.kind_info(name)
        assert (spec.family, spec.level, spec.wave, spec.stata) == ("structure", "figure", 0, stata)
        assert name in xv.list_kinds("structure")
        assert spec.options == ("style",)


# ---------------------------------------------------------------- attrition


def test_attrition_draws_the_computed_tables() -> None:
    result = HAND.attrition()
    fig = xv.attrition(HAND)
    top, bottom, side = fig.axes
    np.testing.assert_array_equal(top.lines[0].get_ydata(), result.by_period["active"].to_numpy())
    heights = [np.asarray(p.get_paths()[0].vertices)[:, 1] for p in bottom.collections]
    assert max(heights[0]) == result.by_period["entries"].max()
    assert min(heights[1]) == -result.by_period["exits"].max()
    survival = result.survival
    x, y = side.lines[0].get_data()
    np.testing.assert_array_equal(np.asarray(x), np.concatenate([[0], survival.index.to_numpy()]))
    np.testing.assert_allclose(
        np.asarray(y), np.concatenate([[1.0], survival["survival"].to_numpy()])
    )
    assert (
        f"{int(survival['censored'].sum())} units still observed in the last period (censored)"
        in texts(fig)
    )


def test_attrition_labels_its_axes_and_shares_the_time_axis() -> None:
    fig = xv.attrition(PANEL)
    top, bottom, side = fig.axes
    assert top.get_ylabel() == "Units observed" and bottom.get_xlabel() == "t"
    assert side.get_xlabel() == "Periods since the first observation"
    assert top.get_shared_x_axes().joined(top, bottom)
    assert side.get_ylim()[0] == 0


def test_attrition_in_french_and_with_a_title_and_theme() -> None:
    assert "entrées" in " ".join(texts(xv.attrition(HAND, lang="fr")))
    fig = xv.attrition(HAND, title="Who stays", theme="dark")
    assert fig._suptitle is not None and fig._suptitle.get_text() == "Who stays"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background


def test_attrition_flows_are_hatched_only_in_the_themes_that_list_hatches() -> None:
    def hatches(theme: str) -> list[str | None]:
        bottom = xv.attrition(PANEL, theme=theme).axes[1]
        return [p.get_hatch() for p in bottom.collections]

    assert hatches("paper") == [None, None]  # colour tells the flows apart
    assert hatches("mono") == ["..", "//"]  # entries, then exits: two patterns that differ
    assert hatches("accessible") == ["..", "//"]


def test_attrition_height_follows_the_theme() -> None:
    theme = get_theme("paper")
    fig = xv.attrition(HAND)
    assert tuple(np.round(fig.get_size_inches(), 3)) == (
        theme.width,
        round(1.375 * theme.panel_height, 3),
    )
    assert tuple(xv.attrition(HAND, figsize=(6, 5)).get_size_inches()) == (6.0, 5.0)


# ---------------------------------------------------------------- balance_cost


def test_balance_cost_draws_the_computed_curves_and_marks_the_largest_block() -> None:
    cost = HAND.balance_cost()
    fig = xv.balance_cost(HAND)
    left, right = fig.axes
    np.testing.assert_allclose(left.lines[0].get_ydata(), cost.thresholds["units_share"])
    np.testing.assert_allclose(left.lines[1].get_ydata(), cost.thresholds["obs_share"])
    np.testing.assert_allclose(right.lines[0].get_ydata(), cost.windows["units_share"])
    np.testing.assert_allclose(right.lines[1].get_ydata(), cost.windows["obs_share"])
    point = right.collections[0].get_offsets().data[0]
    assert point[0] == cost.largest.n_periods
    assert point[1] == pytest.approx(cost.largest.n_obs / cost.n_obs)
    big = cost.largest
    assert f"largest block: {big.n_units} units x {big.n_periods} periods" in texts(fig)


def test_balance_cost_in_french_and_the_panels_share_the_vertical_scale() -> None:
    big = HAND.balance_cost().largest
    french = texts(xv.balance_cost(HAND, lang="fr"))
    assert f"plus grand bloc : {big.n_units} unités x {big.n_periods} périodes" in french
    left, right = xv.balance_cost(HAND).axes
    assert left.get_shared_y_axes().joined(left, right)
    assert left.get_ylabel() == "Share of the panel kept"


def test_balance_cost_names_its_two_curves_directly() -> None:
    labels = [t.get_text() for t in xv.balance_cost(PANEL).axes[0].texts]
    assert labels == ["units", "observations"]


# ---------------------------------------------------------------- both


def test_a_stand_in_panel_is_refused_and_the_figures_leave_matplotlib_alone(
    tmp_path: object,
) -> None:
    class Stand:
        pass

    with pytest.raises(VizError):
        xv.attrition(Stand())
    before = dict(matplotlib.rcParams)
    for figure in (xv.attrition(HAND, theme="slides"), xv.balance_cost(HAND, theme="slides")):
        written = xv.save_figure(figure, tmp_path / "x", formats=(".png", ".pdf", ".svg"))  # type: ignore[operator]
        assert all(p.stat().st_size > 500 for p in written)
    assert dict(matplotlib.rcParams) == before
