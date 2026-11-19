"""The figures ``participation``, ``states`` and ``transition``: what is drawn.

They have one panel: level ``"axes"``, they return the ``Axes`` and draw on the user's ``ax``.
"""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import hand_panel, unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

HAND = hand_panel()
PANEL = unbalanced_panel()


def texts(ax: Axes) -> list[str]:
    return [t.get_text() for t in ax.texts] + [ax.get_title(loc) for loc in ("center", "left")]


@pytest.mark.parametrize(
    ("name", "family", "stata"),
    [
        ("participation", "structure", "xtdescribe"),
        ("states", "structure", None),
        ("transition", "dynamics", "xttrans"),
    ],
)
def test_each_figure_is_declared_with_level_axes(name: str, family: str, stata: str | None) -> None:
    spec = xv.kind_info(name)
    assert (spec.family, spec.level, spec.wave, spec.stata) == (family, "axes", 0, stata)
    assert name in xv.list_kinds(family)


# ---------------------------------------------------------------- participation


def test_participation_image_is_the_presence_matrix_sorted_by_pattern() -> None:
    ax = xv.participation(PANEL)
    assert isinstance(ax, Axes)
    data = xv.data.participation(PANEL)
    np.testing.assert_array_equal(np.asarray(ax.images[0].get_array()), data.present.astype(int))
    assert f"{data.n_patterns} patterns" in " ".join(texts(ax))
    assert ax.get_ylabel() == "Units" and ax.get_xlabel() == "t"
    assert len(ax.get_xticks()) <= 8


def test_participation_summary_in_french_with_the_share_of_observed_cells() -> None:
    data = xv.data.participation(PANEL)
    share = f"{100 * data.share_observed:.0f}".replace(".", ",")
    assert f"{data.n_patterns} motifs, {share} % des cellules observées" in texts(
        xv.participation(PANEL, lang="fr")
    )


# ---------------------------------------------------------------- states


def test_the_state_figure_draws_the_grid_and_names_missing_and_absent_cells() -> None:
    ax = xv.states(HAND, "d")
    np.testing.assert_array_equal(
        np.asarray(ax.images[0].get_array()), xv.data.states(HAND, "d").grid + 2
    )
    assert [t.get_text() for t in ax.get_yticklabels()] == ["A", "C", "B", "D"]
    assert [t.get_text() for t in (ax.get_legend() or ax).get_texts()] == [  # type: ignore[union-attr]
        "0",
        "1",
        "value missing",
        "not observed",
    ]
    assert "d: 2 of 4 units change state" in texts(ax)


def test_the_states_in_french() -> None:
    ax = xv.states(HAND, "d", lang="fr")
    assert "d: 2 unités sur 4 changent d'état" in texts(ax)
    assert [t.get_text() for t in ax.get_legend().get_texts()][2:] == [
        "valeur manquante",
        "non observée",
    ]


def test_the_legend_only_lists_what_is_drawn() -> None:
    import pandas as pd
    import pyxtpanel as xt

    balanced = xt.xtset(
        pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "d": [0.0, 1, 0, 0]}), "id", "t"
    )
    assert [t.get_text() for t in xv.states(balanced, "d").get_legend().get_texts()] == ["0", "1"]


def test_states_errors_keep_the_stata_codes() -> None:
    with pytest.raises(VizError) as bad:
        xv.states(HAND, "x", max_states=3)
    assert bad.value.stata_code == 134
    with pytest.raises(VizError) as wrong:
        xv.states(HAND, "d", sort="random")  # type: ignore[arg-type]
    assert wrong.value.stata_code == 198


def test_states_title_can_be_replaced_or_removed_and_the_legend_removed() -> None:
    assert xv.states(HAND, "d", title="Treatment").get_title() == "Treatment"
    assert xv.states(HAND, "d", title="").get_title() == ""
    assert xv.states(HAND, "d", legend=False).get_legend() is None


def test_many_units_leave_their_rows_unlabelled() -> None:
    import pandas as pd
    import pyxtpanel as xt

    frame = pd.DataFrame(
        {
            "id": np.repeat(np.arange(50), 4),
            "t": np.tile(np.arange(4), 50),
            "d": np.tile([0.0, 0, 1, 1], 50),
        }
    )
    ax = xv.states(xt.xtset(frame, "id", "t"), "d")
    assert len(ax.get_yticks()) == 0


# ---------------------------------------------------------------- transition


def test_transition_heat_map_shows_the_xttrans_percentages() -> None:
    ax = xv.transition(PANEL, "d")
    expected = PANEL.xttrans("d").percent.to_numpy()
    np.testing.assert_allclose(np.asarray(ax.images[0].get_array()), expected)
    cells = [t.get_text() for t in ax.texts]
    assert cells == [f"{v:.1f}" for v in expected.ravel()]
    assert "bridge a calendar gap" in " ".join(texts(ax))
    strict = " ".join(texts(xv.transition(PANEL, "d", gaps="strict")))
    assert "left out" in strict and "bridge" not in strict


def test_transition_in_french_has_the_decimal_comma_and_french_labels() -> None:
    ax = xv.transition(PANEL, "d", lang="fr")
    cells = [t.get_text() for t in ax.texts]
    assert all("," in c and "." not in c for c in cells)
    assert "Valeur suivante" in ax.get_xlabel()


def test_transition_draws_a_colour_bar_and_labels_the_values() -> None:
    ax = xv.transition(PANEL, "d")
    assert len(ax.figure.axes) == 2  # the heat map and its colour bar
    assert [t.get_text() for t in ax.get_xticklabels()] == ["0", "1", "2"]


# ---------------------------------------------------------------- the three


@pytest.mark.parametrize(
    "call",
    [
        lambda ax: xv.participation(PANEL, ax=ax),
        lambda ax: xv.states(HAND, "d", ax=ax),
        lambda ax: xv.transition(PANEL, "d", ax=ax),
    ],
)
def test_they_draw_on_the_axes_of_the_user_and_return_them(call) -> None:  # type: ignore[no-untyped-def]
    fig = Figure(figsize=(4, 3))
    ax = fig.subplots()
    assert call(ax) is ax
    with pytest.raises(VizError, match="ax= and figsize="):
        xv.participation(PANEL, ax=ax, figsize=(3, 3))


def test_the_theme_the_palette_and_the_isolation_from_matplotlib(tmp_path: object) -> None:
    before = dict(matplotlib.rcParams)
    dark = xv.participation(PANEL, theme="dark", title="Presence")
    assert dark.figure._suptitle is None and dark.get_title() == "Presence"
    assert matplotlib.colors.to_hex(dark.figure.get_facecolor()) == get_theme("dark").background
    assert xv.states(HAND, "d", palette="okabe_ito") is not None
    for ax in (xv.participation(PANEL), xv.states(HAND, "d"), xv.transition(PANEL, "d")):
        written = xv.save_figure(ax.figure, tmp_path / "x", formats=(".png", ".pdf", ".svg"))  # type: ignore[operator]
        assert all(p.stat().st_size > 500 for p in written)
    assert dict(matplotlib.rcParams) == before


def test_the_default_size_follows_the_theme_unless_a_size_is_given() -> None:
    theme = get_theme("paper")
    assert tuple(np.round(xv.participation(PANEL).figure.get_size_inches(), 3)) == (
        theme.width,
        round(1.0625 * theme.panel_height, 3),
    )
    assert tuple(xv.states(HAND, "d", figsize=(5, 3)).figure.get_size_inches()) == (5.0, 3.0)


def test_a_stand_in_panel_is_refused_by_the_figures_that_need_an_analysis() -> None:
    class Stand:
        pass

    with pytest.raises(VizError):
        xv.transition(Stand(), "d")
