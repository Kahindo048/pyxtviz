"""The canvas of a figure: the options of the group ``style`` (C.2.1)."""

from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pyxtviz._errors import VizError
from pyxtviz.style.canvas import open_canvas


def test_an_axes_level_figure_gets_a_new_figure_and_one_axes() -> None:
    with open_canvas("demo", level="axes") as canvas:
        assert isinstance(canvas.fig, Figure) and isinstance(canvas.ax, Axes)
        assert tuple(canvas.fig.get_size_inches()) == (6.27, 3.2)  # the paper theme
        assert canvas.result is canvas.ax
    assert len(plt.get_fignums()) == 0  # not registered with pyplot: nothing to close


def test_a_figure_level_figure_gets_only_the_figure() -> None:
    with open_canvas("demo", level="figure", figsize=(8, 5)) as canvas:
        assert canvas.ax is None and canvas.result is canvas.fig
        assert tuple(canvas.fig.get_size_inches()) == (8.0, 5.0)


def test_the_axes_of_the_user_is_used_and_its_figure_left_alone() -> None:
    fig, mine = plt.subplots()
    size = tuple(fig.get_size_inches())
    with open_canvas("demo", level="axes", ax=mine) as canvas:
        assert canvas.ax is mine and canvas.fig is fig
    assert tuple(fig.get_size_inches()) == size
    plt.close(fig)


def test_ax_on_a_figure_that_composes_panels_is_refused_and_says_what_to_do() -> None:
    _, mine = plt.subplots()
    with pytest.raises(VizError) as error, open_canvas("pairplot", level="figure", ax=mine):
        pass
    assert error.value.key == "viz.canvas.ax_on_figure"
    assert "'pairplot'" in str(error.value) and "figsize" in str(error.value)
    plt.close("all")


def test_ax_and_figsize_together_are_refused() -> None:
    _, mine = plt.subplots()
    with pytest.raises(VizError, match="figsize") as error:
        with open_canvas("demo", level="axes", ax=mine, figsize=(3, 3)):
            pass
    assert error.value.key == "viz.canvas.ax_and_figsize"
    plt.close("all")


def test_something_that_is_not_an_axes_is_refused() -> None:
    with pytest.raises(VizError, match="Axes") as error:
        with open_canvas("demo", level="axes", ax="ax"):
            pass
    assert error.value.key == "viz.canvas.ax_type"


@pytest.mark.parametrize("bad", ["de", "EN", 1, ""])
def test_an_invalid_language_is_refused_not_ignored(bad: object) -> None:
    with pytest.raises(VizError) as error:
        with open_canvas("demo", level="axes", lang=bad):  # type: ignore[arg-type]
            pass
    assert error.value.key == "viz.option.lang"


def test_the_language_defaults_to_the_global_option() -> None:
    with open_canvas("demo", level="axes") as canvas:
        assert canvas.lang == "en"
    with xt.option_context(lang="fr"), open_canvas("demo", level="axes") as canvas:
        assert canvas.lang == "fr"
    with open_canvas("demo", level="axes", lang="fr") as canvas:
        assert canvas.lang == "fr"


def test_errors_are_worded_in_the_language_of_the_figure() -> None:
    _, mine = plt.subplots()
    with pytest.raises(VizError, match="plusieurs panneaux"):
        with open_canvas("demo", level="figure", ax=mine, lang="fr"):
            pass
    plt.close("all")


@pytest.mark.parametrize("bad", [(0, 3), (3,), "ab", (1, 2, 3), (-1, 2), ("a", 2), 5])
def test_an_invalid_figsize_is_refused(bad: object) -> None:
    with pytest.raises(VizError) as error:
        with open_canvas("demo", level="figure", figsize=bad):  # type: ignore[arg-type]
            pass
    assert error.value.key == "viz.option.figsize"


def test_the_title_is_automatic_none_or_given() -> None:
    with open_canvas("demo", level="axes") as canvas:
        canvas.default_title = "A proposal"
    assert canvas.ax is not None and canvas.ax.get_title() == "A proposal"
    with open_canvas("demo", level="axes", title="") as canvas:
        canvas.default_title = "A proposal"
    assert canvas.ax is not None and canvas.ax.get_title() == ""
    with open_canvas("demo", level="axes", title="Mine") as canvas:
        canvas.default_title = "A proposal"
    assert canvas.ax is not None and canvas.ax.get_title() == "Mine"
    with open_canvas("demo", level="figure", title="Whole figure") as canvas:
        pass
    assert canvas.fig._suptitle is not None and canvas.fig._suptitle.get_text() == "Whole figure"


def test_a_title_that_is_not_a_text_is_refused() -> None:
    with pytest.raises(VizError) as error:
        with open_canvas("demo", level="axes", title=3):  # type: ignore[arg-type]
            pass
    assert error.value.key == "viz.option.title"


def test_the_legend_is_added_removed_or_left() -> None:
    def draw(legend: bool | None, *, own: bool = False) -> Axes:
        with open_canvas("demo", level="axes", legend=legend) as canvas:
            assert canvas.ax is not None
            canvas.ax.plot([0, 1], [0, 1], label="a")
            if own:
                canvas.ax.legend()
        assert canvas.ax is not None
        return canvas.ax

    assert draw(None).get_legend() is None
    assert draw(True).get_legend() is not None
    assert draw(False, own=True).get_legend() is None
    assert draw(None, own=True).get_legend() is not None


def test_a_legend_without_labels_is_not_drawn_empty() -> None:
    with open_canvas("demo", level="axes", legend=True) as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1])
    assert canvas.ax.get_legend() is None


def test_an_invalid_legend_is_refused() -> None:
    with pytest.raises(VizError) as error:
        with open_canvas("demo", level="axes", legend="yes"):  # type: ignore[arg-type]
            pass
    assert error.value.key == "viz.option.legend"


def test_nothing_leaks_into_the_global_settings_of_matplotlib() -> None:
    before = dict(matplotlib.rcParams)
    with open_canvas("demo", level="axes", title="t", legend=True, lang="fr") as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1], label="a")
    assert dict(matplotlib.rcParams) == before


def test_an_exception_in_the_block_skips_the_finishing_touches() -> None:
    with pytest.raises(RuntimeError):
        with open_canvas("demo", level="axes", title="never") as canvas:
            raise RuntimeError("the drawing failed")
    assert canvas.ax is not None and canvas.ax.get_title() == ""
