"""The themes, the current theme and their application by the canvas (C.3.1)."""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import replace

import matplotlib
import pytest

import pyxtviz as xv
from pyxtviz._errors import VizError
from pyxtviz.style import context
from pyxtviz.style._theme import THEMES, Theme, get_theme, rc_params, register_theme
from pyxtviz.style.canvas import open_canvas

BASE = ["dark", "paper", "screen", "slides"]
SIX = ["accessible", "ggplot", "minimal", "mono", "poster", "press"]
ALL = sorted([*BASE, *SIX])
#: Themes whose first colour is under the 3:1 of WCAG for graphics on the background, and why.
PALE = {"ggplot": "imitates the hue colours of ggplot2, which are pale on a grey panel"}
HEX = re.compile(r"#[0-9a-f]{6}")


@pytest.fixture(autouse=True)
def default_theme() -> Iterator[None]:
    """Every test starts and ends on the default theme."""
    token = context._CURRENT.set("paper")
    yield
    context._CURRENT.reset(token)


def luminance(colour: str) -> float:
    def channel(value: int) -> float:
        v = value / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


# ---------------------------------------------------------------- the registry


def test_the_ten_themes_are_registered() -> None:
    assert xv.list_themes() == ALL and THEMES.names() == ALL
    assert len(ALL) == 10


@pytest.mark.parametrize("name", ALL)
def test_a_theme_is_a_frozen_record_of_plain_values(name: str) -> None:
    theme = get_theme(name)
    assert theme.name == name and theme.summary.strip()
    with pytest.raises(AttributeError):
        theme.width = 1.0  # type: ignore[misc]
    with pytest.raises(TypeError):
        theme.rc["font.size"] = 1  # type: ignore[index]
    for colour in (*theme.colors, theme.ink, theme.muted, theme.grey, theme.grid, theme.background):
        assert HEX.fullmatch(colour), colour


@pytest.mark.parametrize("name", ALL)
def test_every_setting_of_a_theme_is_a_real_setting_of_matplotlib(name: str) -> None:
    for key in get_theme(name).rc:
        assert key in matplotlib.rcParams, f"{name}: {key} is not a matplotlib setting"


@pytest.mark.parametrize("name", ALL)
def test_the_text_is_readable_on_the_background(name: str) -> None:
    theme = get_theme(name)
    assert contrast(theme.ink, theme.background) >= 7  # WCAG AAA for normal text
    assert contrast(theme.muted, theme.background) >= 4.5  # WCAG AA
    floor = 2.5 if name in PALE else 3  # a mark: 3:1, WCAG for graphics
    assert contrast(theme.colors[0], theme.background) >= floor


def test_a_theme_that_makes_no_sense_is_refused_when_built() -> None:
    paper = get_theme("paper")
    for change in ({"name": ""}, {"colors": ()}, {"width": 0.0}, {"panel_height": -1.0}):
        with pytest.raises(ValueError, match="invalid Theme"):
            replace(paper, **change)


def test_two_different_themes_cannot_share_a_name() -> None:
    paper = get_theme("paper")
    with pytest.raises(ValueError, match="already registered"):
        register_theme(replace(paper, summary="another one"))
    assert register_theme(paper) is paper  # the same theme again is harmless
    assert get_theme("paper") is paper and xv.list_themes() == ALL


# ---------------------------------------------------------------- the look of pyxtpanel is kept


def test_paper_is_the_look_of_the_figures_of_pyxtpanel() -> None:
    from pyxtpanel.plot import style as old

    paper = get_theme("paper")
    assert paper.colors[:3] == (old.BLUE, old.ORANGE, old.AQUA)
    assert (paper.ink, paper.muted, paper.grey, paper.grid) == (
        old.INK,
        old.MUTED,
        old.GREY,
        old.GRID,
    )
    assert paper.width == old.TEXT_WIDTH and paper.font == "latin_modern"
    ours, theirs = rc_params(paper), old.rc_params()
    for key, value in theirs.items():
        assert ours[key] == value, f"{key}: {ours[key]!r} instead of {value!r}"


def test_without_latin_modern_the_default_font_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    import pyxtviz.style.fonts as fonts

    monkeypatch.setattr(fonts, "latin_modern", lambda: False)
    params = rc_params(get_theme("paper"))
    assert params["font.family"] == "DejaVu Sans" and params["mathtext.fontset"] == "dejavusans"
    monkeypatch.setattr(fonts, "latin_modern", lambda: True)
    assert rc_params(get_theme("paper"))["font.family"] == "Latin Modern Roman"


def test_only_the_print_themes_ask_for_latin_modern(monkeypatch: pytest.MonkeyPatch) -> None:
    import pyxtviz.style.fonts as fonts

    monkeypatch.setattr(fonts, "latin_modern", lambda: True)
    for name in ALL:
        theme = get_theme(name)
        wanted = (
            "Latin Modern Roman"
            if name in ("paper", "mono")
            else theme.rc.get("font.family", "DejaVu Sans")
        )
        assert rc_params(theme)["font.family"] == wanted


# ---------------------------------------------------------------- the current theme


def test_the_default_theme_is_paper() -> None:
    assert context.current_theme().name == "paper"


def test_set_theme_changes_the_theme_from_now_on() -> None:
    xv.set_theme("slides")
    assert context.current_theme().name == "slides"
    xv.set_theme(replace(get_theme("dark"), name="mine"))
    assert context.current_theme().name == "mine"


def test_a_theme_block_applies_inside_and_nests_and_restores() -> None:
    xv.set_theme("screen")
    with xv.theme("dark") as inside:
        assert inside.name == "dark" and context.current_theme().name == "dark"
        with xv.theme("slides"):
            assert context.current_theme().name == "slides"
        assert context.current_theme().name == "dark"
    assert context.current_theme().name == "screen"


def test_a_theme_block_restores_even_when_it_fails() -> None:
    with pytest.raises(RuntimeError):
        with xv.theme("dark"):
            raise RuntimeError("boom")
    assert context.current_theme().name == "paper"


def test_the_argument_beats_the_block_which_beats_set_theme() -> None:
    xv.set_theme("screen")
    assert context.resolve_theme(None).name == "screen"
    with xv.theme("dark"):
        assert context.resolve_theme(None).name == "dark"
        assert context.resolve_theme("slides").name == "slides"
        assert context.resolve_theme(get_theme("paper")).name == "paper"


def enter_block(name: str) -> None:
    with xv.theme(name):
        pass


@pytest.mark.parametrize("call", [xv.set_theme, enter_block, get_theme])
def test_an_unknown_theme_is_refused_at_once_and_lists_the_themes(call: object) -> None:
    with pytest.raises(VizError) as error:
        call("neon")  # type: ignore[operator]
    assert error.value.key == "viz.option.theme_unknown"
    assert all(name in str(error.value) for name in ALL) and "'neon'" in str(error.value)
    assert context.current_theme().name == "paper"  # nothing changed


def test_an_unknown_theme_is_worded_in_the_language_asked_for() -> None:
    with pytest.raises(VizError, match="thème inconnu"):
        get_theme("neon", "fr")


@pytest.mark.parametrize("bad", [3, ["paper"], object()])
def test_a_theme_must_be_a_name_a_theme_or_none(bad: object) -> None:
    with pytest.raises(VizError) as error:
        context.resolve_theme(bad)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.theme_type"


# ---------------------------------------------------------------- applied by the canvas


@pytest.mark.parametrize("name", ALL)
def test_the_canvas_uses_the_size_and_the_colours_of_its_theme(name: str) -> None:
    theme = get_theme(name)
    with open_canvas("demo", level="axes", theme=name) as canvas:
        assert canvas.theme is theme
        assert tuple(canvas.fig.get_size_inches()) == (theme.width, theme.panel_height)
        assert matplotlib.colors.to_hex(canvas.fig.get_facecolor()) == theme.background
        assert canvas.ax is not None
        (line,) = canvas.ax.plot([0, 1], [0, 1])
        assert matplotlib.colors.to_hex(line.get_color()) == theme.colors[0]
        assert matplotlib.rcParams["figure.facecolor"] == theme.background  # in force inside


def test_the_canvas_uses_the_current_theme_when_it_is_not_given_one() -> None:
    with xv.theme("slides"):
        with open_canvas("demo", level="axes") as canvas:
            assert canvas.theme.name == "slides"
    with open_canvas("demo", level="axes", theme="dark") as canvas:
        assert canvas.theme.name == "dark"


def test_an_explicit_figsize_beats_the_theme() -> None:
    with open_canvas("demo", level="figure", theme="slides", figsize=(3, 2)) as canvas:
        assert tuple(canvas.fig.get_size_inches()) == (3.0, 2.0)


def test_the_dark_figure_keeps_its_background_when_saved(tmp_path: pytest.TempPathFactory) -> None:
    with open_canvas("demo", level="axes", theme="dark") as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1])
    path = tmp_path / "dark.png"  # type: ignore[operator]
    canvas.fig.savefig(path)
    corner = matplotlib.image.imread(path)[0, 0, :3]
    assert matplotlib.colors.to_hex(corner) == "#15161a"


@pytest.mark.parametrize("name", ALL)
def test_nothing_leaks_into_the_global_settings_of_matplotlib(name: str) -> None:
    before = dict(matplotlib.rcParams)
    with open_canvas("demo", level="axes", theme=name, title="t", lang="fr") as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1], label="a")
    with xv.theme(name):
        with open_canvas("demo", level="figure"):
            pass
    xv.set_theme(name)
    assert dict(matplotlib.rcParams) == before


def test_an_exception_in_the_block_still_restores_the_settings() -> None:
    before = dict(matplotlib.rcParams)
    with pytest.raises(RuntimeError):
        with open_canvas("demo", level="axes", theme="dark"):
            raise RuntimeError("the drawing failed")
    assert dict(matplotlib.rcParams) == before


def test_listing_and_asking_for_a_theme_import_no_matplotlib() -> None:
    code = (
        "import sys, pyxtviz as xv; xv.list_themes(); xv.set_theme('dark'); "
        "from pyxtviz.style._theme import get_theme; get_theme('slides'); "
        "print(','.join(m for m in ('matplotlib', 'cycler') if m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""


def test_a_theme_of_the_users_own_can_be_given_to_a_call() -> None:
    mine = Theme(
        name="mine",
        summary="A theme of my own.",
        colors=("#112233", "#445566"),
        ink="#000000",
        muted="#333333",
        grey="#999999",
        grid="#dddddd",
        width=4.0,
        panel_height=2.0,
    )
    with open_canvas("demo", level="axes", theme=mine) as canvas:
        assert tuple(canvas.fig.get_size_inches()) == (4.0, 2.0)
        assert canvas.ax is not None
        (line,) = canvas.ax.plot([0, 1], [0, 1])
        assert matplotlib.colors.to_hex(line.get_color()) == "#112233"
    assert "mine" not in THEMES  # a theme given to a call is not registered


# ---------------------------------------------------------------- the six themes of C.3.6


def test_only_mono_and_accessible_repeat_the_colours_in_line_styles_and_markers() -> None:
    assert [n for n in ALL if get_theme(n).redundant] == ["accessible", "mono"]
    for name in ("mono", "accessible"):
        with open_canvas("demo", level="axes", theme=name) as canvas:
            assert canvas.ax is not None
            lines = [canvas.ax.plot([0, 1], [i, i])[0] for i in range(4)]
        assert len({line.get_linestyle() for line in lines}) == 4
        assert len({line.get_marker() for line in lines}) == 4
        assert len({matplotlib.colors.to_hex(line.get_color()) for line in lines}) == 4


@pytest.mark.parametrize("name", ["mono", "accessible"])
def test_eight_series_of_a_redundant_theme_are_all_told_apart(name: str) -> None:
    with open_canvas("demo", level="axes", theme=name) as canvas:
        assert canvas.ax is not None
        lines = [canvas.ax.plot([0, 1], [i, i])[0] for i in range(8)]
    looks = {
        (matplotlib.colors.to_hex(x.get_color()), x.get_linestyle(), x.get_marker()) for x in lines
    }
    assert len(looks) == 8


@pytest.mark.parametrize("name", ALL)
def test_hatches_exist_only_in_the_redundant_themes_and_differ_from_each_other(name: str) -> None:
    theme = get_theme(name)
    with open_canvas("demo", level="axes", theme=name) as canvas:
        patterns = [canvas.hatch(i) for i in range(len(theme.colors))]
    if not theme.redundant:
        assert theme.hatches == () and patterns == [None] * len(theme.colors)
        return
    assert len(theme.hatches) >= len(theme.colors)  # one pattern for each colour of the cycle
    assert patterns[0] is None  # the first series stays plain
    assert len({p for p in patterns if p}) == len(patterns) - 1  # no two series share a pattern


def test_a_hatch_repeats_after_the_last_pattern() -> None:
    with open_canvas("demo", level="axes", theme="mono") as canvas:
        assert canvas.hatch(5) == canvas.hatch(1) == "//"


def test_the_other_themes_draw_plain_lines() -> None:
    with open_canvas("demo", level="axes", theme="press") as canvas:
        assert canvas.ax is not None
        lines = [canvas.ax.plot([0, 1], [i, i])[0] for i in range(3)]
    assert {line.get_linestyle() for line in lines} == {"-"}
    assert {line.get_marker() for line in lines} == {"None"}


def test_a_palette_replaces_the_colours_of_a_redundant_theme_but_keeps_its_styles() -> None:
    with open_canvas("demo", level="axes", theme="mono", palette="okabe_ito") as canvas:
        assert canvas.ax is not None
        lines = [canvas.ax.plot([0, 1], [i, i])[0] for i in range(3)]
    assert matplotlib.colors.to_hex(lines[1].get_color()) == "#56b4e9"
    assert len({line.get_linestyle() for line in lines}) == 3


def test_accessible_uses_the_okabe_ito_colours_and_holds_up_under_the_check() -> None:
    from pyxtviz.style import cvd
    from pyxtviz.style.palettes import MIN_DIFFERENCE, get_palette

    colours = get_theme("accessible").colors
    assert sorted(colours) == sorted(get_palette("okabe_ito").colors)
    assert cvd.report(list(colours)).worst >= MIN_DIFFERENCE


def test_mono_is_made_of_greys_only() -> None:
    for colour in get_theme("mono").colors:
        r, g, b = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
        assert r == g == b


def test_the_themes_differ_in_what_they_were_made_for() -> None:
    assert get_theme("poster").rc["font.size"] > get_theme("slides").rc["font.size"]
    assert get_theme("accessible").rc["font.size"] > get_theme("screen").rc["font.size"]
    assert (
        get_theme("minimal").rc["axes.grid"] is False
        and get_theme("press").rc["axes.grid.axis"] == "y"
    )
    assert get_theme("press").rc["axes.titlelocation"] == "left"
    assert (
        get_theme("ggplot").rc["axes.facecolor"] == "#ebebeb"
        and get_theme("ggplot").grid == "#ffffff"
    )


def test_minimal_has_one_accent_colour_and_greys() -> None:
    first, *others = get_theme("minimal").colors
    assert not is_grey(first)  # the accent
    assert others and all(is_grey(colour) for colour in others)


# ------------------------------------------------------------ the themes are not variants of one


def is_grey(colour: str) -> bool:
    r, g, b = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return r == g == b


def look(name: str, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """What a viewer sees of a theme, as settings that can be compared."""
    import pyxtviz.style.fonts as fonts

    monkeypatch.setattr(fonts, "latin_modern", lambda: True)  # the same on every machine
    theme = get_theme(name)
    params = rc_params(theme)
    return {
        "colours": theme.colors[:3],
        "background": theme.background,
        "font": params["font.family"],
        "size": params["font.size"],
        "frame": tuple(
            params.get(f"axes.spines.{s}", True) for s in ("left", "top", "right", "bottom")
        ),
        "grid": (
            params["axes.grid"],
            params.get("grid.linestyle", "-"),
            params.get("axes.grid.axis"),
        ),
        "lines": params.get("lines.linewidth", 1.5),
        "ticks": (params.get("xtick.direction", "out"), params.get("xtick.major.size", 3.5)),
        "title": (
            params.get("axes.titlelocation", "center"),
            params.get("axes.titleweight", "normal"),
        ),
        "styles": theme.redundant,
    }


def test_no_two_themes_look_alike(monkeypatch: pytest.MonkeyPatch) -> None:
    looks = {name: look(name, monkeypatch) for name in ALL}
    for i, first in enumerate(ALL):
        for second in ALL[i + 1 :]:
            differ = [key for key in looks[first] if looks[first][key] != looks[second][key]]
            assert len(differ) >= 4, f"{first} and {second} differ only in {differ}"


def test_no_two_themes_share_their_first_three_colours() -> None:
    firsts = [get_theme(name).colors[:3] for name in ALL]
    assert len(set(firsts)) == len(ALL)


@pytest.mark.parametrize("name", ALL)
def test_six_series_never_repeat_a_look(name: str) -> None:
    theme = get_theme(name)
    if theme.redundant:  # colour, line style and marker: eight combinations
        return
    assert len(set(theme.colors)) >= 6, f"{name} repeats a colour from the seventh series"
    assert len(set(theme.colors)) == len(theme.colors)
