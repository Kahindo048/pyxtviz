"""Accessibility of every theme (L.3.5): contrast of the marks, colour-blind readers, text size.

The first three colours of a theme are the ones that most figures use (the mean and two highlighted
units, a pair of flows), so they carry the checks; the whole cycle is checked for ``accessible``,
the theme made for it.  A theme that fails a rule on purpose is listed in ``EXCEPTIONS`` with its
reason, and a test fails when an exception stops being needed, so the list cannot go stale.
"""

from __future__ import annotations

import matplotlib
import pytest
from matplotlib.font_manager import FontProperties

import pyxtviz as xv
from pyxtviz.style import cvd
from pyxtviz.style._theme import get_theme
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.palettes import MIN_DIFFERENCE, check_palette, get_palette

ALL = xv.list_themes()

#: Contrast of a mark against the page: 3:1 is the WCAG minimum for graphical objects.
MIN_CONTRAST = 3.0

#: Smallest text: the labels of the axes (9 pt) and what ``x-small`` gives (6 pt, the row labels).
MIN_TICK_SIZE, MIN_SMALL_SIZE = 9.0, 6.0

#: ``(theme, rule)`` -> why the theme does not meet the rule.
EXCEPTIONS: dict[tuple[str, str], str] = {
    ("paper", "contrast"): "its colours are those of pyxtpanel, kept as they are (aqua is 2.8:1)",
    ("ggplot", "contrast"): "imitates the pale hue colours of ggplot2",
    ("ggplot", "cvd"): "the hue wheel of ggplot2 puts red and green side by side",
    ("poster", "contrast"): "the gold is kept bright: darker, it merges with the vermilion for "
    "colour-blind readers (6 to 9 apart instead of 27); the marks of a poster are heavy",
    ("minimal", "cvd"): "one accent then greys: the dark greys are 14.9 apart under protanopia, "
    "for a threshold of 15; series are named directly",
}


def luminance(colour: str) -> float:
    def channel(value: int) -> float:
        v = value / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def worst_contrast(name: str) -> float:
    theme = get_theme(name)
    return min(contrast(c, theme.background) for c in theme.colors[:3])


def worst_cvd(colours: tuple[str, ...]) -> float:
    return min(cvd.report(list(colours)).closest.values())


def test_every_exception_names_a_real_theme_and_rule_and_gives_a_reason() -> None:
    for (name, rule), reason in EXCEPTIONS.items():
        assert name in ALL and rule in {"contrast", "cvd"} and len(reason) > 20


@pytest.mark.parametrize("name", ALL)
def test_the_first_three_colours_stand_out_from_the_page(name: str) -> None:
    low = worst_contrast(name)
    if (name, "contrast") in EXCEPTIONS:
        assert low < MIN_CONTRAST, f"{name} now passes: remove its exception"
    else:
        assert low >= MIN_CONTRAST, f"{name}: a colour is only {low:.1f}:1 on the page"


@pytest.mark.parametrize("name", ALL)
def test_the_first_three_colours_stay_apart_for_colour_blind_readers(name: str) -> None:
    closest = worst_cvd(get_theme(name).colors[:3])
    if (name, "cvd") in EXCEPTIONS:
        assert closest < MIN_DIFFERENCE, f"{name} now passes: remove its exception"
    else:
        assert closest >= MIN_DIFFERENCE, f"{name}: two colours are {closest:.1f} apart"


def test_the_accessible_theme_keeps_all_its_colours_apart() -> None:
    colours = get_theme("accessible").colors
    assert len(colours) >= 8 and worst_cvd(colours) >= MIN_DIFFERENCE


def test_the_safe_palette_that_replaces_any_cycle_passes_its_own_check() -> None:
    """Beyond three series most cycles are not colour-blind safe: ``palette="okabe_ito"`` is."""
    assert check_palette(get_palette("okabe_ito")) == []


@pytest.mark.parametrize("name", ALL)
def test_the_text_of_every_theme_is_not_too_small(name: str) -> None:
    with open_canvas("demo", level="axes", theme=name):
        rc = matplotlib.rcParams
        tick = FontProperties(size=rc["xtick.labelsize"]).get_size_in_points()
        small = FontProperties(size="x-small").get_size_in_points()
    assert tick >= MIN_TICK_SIZE and small >= MIN_SMALL_SIZE
