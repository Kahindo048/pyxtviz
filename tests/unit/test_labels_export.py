"""The French texts and decimal comma (C.3.3) and the export of a figure (C.3.4)."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.image
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from pyxtviz._errors import VizError
from pyxtviz.api.export import FORMATS, PAGES, save_figure
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.labels import comma_in, decimal_comma, label, p_text, sample_note, wrap_to_axes

# ---------------------------------------------------------------- labels and decimal comma


def test_a_text_comes_from_the_catalogue_in_the_language_asked_for() -> None:
    assert label("viz.label.sample_note", "en", shown=12, total=565, seed=0) == (
        "12 of 565 units (seed 0)"
    )
    assert label("viz.label.sample_note", "fr", shown=12, total=565, seed=0) == (
        "12 unités sur 565 (graine 0)"
    )


def test_the_sample_note_is_empty_when_every_unit_is_drawn() -> None:
    assert sample_note(565, 565, 0, "en") == "" and sample_note(600, 565, 0) == ""
    assert sample_note(12, 565, 3, "fr") == "12 unités sur 565 (graine 3)"


def comma_figure(lang: str | None) -> Figure:
    with open_canvas("demo", level="axes", lang=lang) as canvas:  # type: ignore[arg-type]
        assert canvas.ax is not None
        canvas.ax.plot([0.0, 0.5, 1.0], [0.0, 0.25, 1.5])
        canvas.ax.text(0.1, 0.1, "mean 2.5, 12 units, v1.2 of 3.14")
        canvas.ax.set_xlabel("share 0.5")
    canvas.fig.canvas.draw()
    return canvas.fig  # type: ignore[return-value]


def ticks(fig: Figure, axis: str) -> list[str]:
    ax = fig.axes[0]
    return [t.get_text() for t in getattr(ax, f"{axis}axis").get_ticklabels() if t.get_text()]


def test_the_french_figure_writes_numbers_with_a_comma() -> None:
    fig = comma_figure("fr")
    assert "0,2" in ticks(fig, "x") and "1,00" in ticks(fig, "y")
    assert not any("." in tick for tick in ticks(fig, "x") + ticks(fig, "y"))
    assert fig.axes[0].texts[0].get_text() == "mean 2,5, 12 units, v1,2 of 3,14"


def test_the_english_figure_keeps_the_point() -> None:
    fig = comma_figure("en")
    assert "0.2" in ticks(fig, "x") and "1.00" in ticks(fig, "y")
    assert not any("," in tick for tick in ticks(fig, "x") + ticks(fig, "y"))
    assert fig.axes[0].texts[0].get_text() == "mean 2.5, 12 units, v1.2 of 3.14"


def test_a_label_of_an_axis_is_a_word_and_is_left_alone() -> None:
    assert comma_figure("fr").axes[0].get_xlabel() == "share 0.5"


def title_of(lang: str, title: str | None) -> str:
    with open_canvas("demo", level="axes", lang=lang, title=title) as canvas:  # type: ignore[arg-type]
        canvas.default_title = "Share 4.6 % of 2 variables (v1.2)"
    assert canvas.ax is not None
    return canvas.ax.get_title()


def test_the_default_title_of_a_french_figure_has_the_comma_but_a_given_title_is_untouched() -> (
    None
):
    assert title_of("fr", None) == "Share 4,6 % of 2 variables (v1,2)"
    assert title_of("en", None) == "Share 4.6 % of 2 variables (v1.2)"
    assert title_of("fr", "Model 2.0") == "Model 2.0"  # written by the user: left as it is


def test_comma_in_changes_only_a_point_between_two_digits() -> None:
    assert comma_in("4.6 and 3.14, v1.2.3, end.") == "4,6 and 3,14, v1,2,3, end."


def test_the_language_of_the_option_beats_the_global_one() -> None:
    import pyxtpanel as xt

    with xt.option_context(lang="fr"):
        assert "0,2" in ticks(comma_figure(None), "x")
        assert "0.2" in ticks(comma_figure("en"), "x")


def test_decimal_comma_works_on_any_figure() -> None:
    fig = Figure()
    ax = fig.subplots()
    ax.plot([0, 2.5], [0, 1])
    decimal_comma(fig)
    fig.canvas.draw()
    assert "2,5" in [t.get_text() for t in ax.xaxis.get_ticklabels()]


# ---------------------------------------------------------------- save_figure


def drawn(theme: str | None = None) -> Figure:
    with open_canvas("demo", level="axes", theme=theme) as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1])
    return canvas.fig  # type: ignore[return-value]


def test_a_figure_is_written_in_the_format_of_its_extension(tmp_path: Path) -> None:
    fig = drawn()
    for suffix in FORMATS:
        (written,) = save_figure(fig, tmp_path / f"fig{suffix}")
        assert written.exists() and written.stat().st_size > 0 and written.suffix == suffix


def test_several_formats_are_written_at_once(tmp_path: Path) -> None:
    written = save_figure(drawn(), tmp_path / "fig.png", formats=(".png", ".PDF"))
    assert [p.name for p in written] == ["fig.png", "fig.pdf"] and all(p.exists() for p in written)


@pytest.mark.parametrize("name", ["fig.jpg", "fig", "fig.PNGX"])
def test_an_unknown_format_is_refused(tmp_path: Path, name: str) -> None:
    with pytest.raises(VizError) as error:
        save_figure(drawn(), tmp_path / name)
    assert error.value.key == "viz.export.format" and ".png, .pdf, .svg" in str(error.value)
    with pytest.raises(VizError, match="format de figure inconnu"):
        save_figure(drawn(), tmp_path / name, lang="fr")
    assert not list(tmp_path.iterdir())


def test_an_unknown_page_is_refused_and_lists_the_pages(tmp_path: Path) -> None:
    with pytest.raises(VizError) as error:
        save_figure(drawn(), tmp_path / "fig.png", page="poster")
    assert error.value.key == "viz.export.page" and "column, full, slide" in str(error.value)


@pytest.mark.parametrize(("page", "width"), [("column", 3.1), ("full", 6.27), ("slide", 10.0)])
def test_a_page_format_sets_the_width_and_the_figure_is_left_as_it_was(
    tmp_path: Path, page: str, width: float
) -> None:
    fig = drawn()
    size = tuple(fig.get_size_inches())
    (path,) = save_figure(fig, tmp_path / "fig.png", dpi=100, page=page)
    shape = matplotlib.image.imread(path).shape
    assert shape[1] == round(width * 100)
    height = PAGES[page][1] or width * size[1] / size[0]
    assert shape[0] == pytest.approx(height * 100, abs=1)
    assert tuple(fig.get_size_inches()) == size  # restored


def test_the_figure_is_restored_even_if_writing_fails(tmp_path: Path) -> None:
    fig = drawn()
    size = tuple(fig.get_size_inches())
    with pytest.raises(OSError):
        save_figure(fig, tmp_path / "missing" / "fig.png", page="slide")
    assert tuple(fig.get_size_inches()) == size


def test_a_pdf_embeds_its_fonts_as_the_theme_asks_while_matplotlib_alone_does_not(
    tmp_path: Path,
) -> None:
    fig = drawn("slides")
    (path,) = save_figure(fig, tmp_path / "fig.pdf")
    assert b"CIDFontType2" in path.read_bytes() and b"Type3" not in path.read_bytes()
    fig.savefig(tmp_path / "plain.pdf")  # matplotlib's own default: Type 3 fonts
    assert b"Type3" in (tmp_path / "plain.pdf").read_bytes()
    assert matplotlib.rcParams["pdf.fonttype"] == 3  # the global setting is untouched


def test_an_svg_keeps_its_text_as_text_while_matplotlib_alone_draws_paths(tmp_path: Path) -> None:
    with open_canvas("demo", level="axes", title="A distinctive title") as canvas:
        assert canvas.ax is not None
        canvas.ax.plot([0, 1], [0, 1])
    (path,) = save_figure(canvas.fig, tmp_path / "fig.svg")
    assert "<text" in path.read_text(encoding="utf-8")
    canvas.fig.savefig(tmp_path / "plain.svg")
    assert "<text" not in (tmp_path / "plain.svg").read_text(encoding="utf-8")


def test_a_figure_from_a_dark_theme_is_written_on_its_dark_background(tmp_path: Path) -> None:
    (path,) = save_figure(drawn("dark"), tmp_path / "dark.png")
    assert matplotlib.colors.to_hex(matplotlib.image.imread(path)[0, 0, :3]) == "#15161a"


def test_the_theme_of_the_call_beats_the_one_the_figure_was_drawn_with(tmp_path: Path) -> None:
    fig = Figure()
    fig.subplots().set_title("A title")
    (path,) = save_figure(fig, tmp_path / "fig.svg", theme="paper")
    assert "A title" in path.read_text(encoding="utf-8")  # svg.fonttype none: text stays text


def test_save_figure_is_a_function_of_the_package() -> None:
    assert xv.save_figure is save_figure


def test_a_p_value_is_written_to_follow_the_word_p() -> None:
    assert p_text(0.0004) == "< 0.001"
    assert p_text(0.0263) == "= 0.026"
    assert p_text(0.001) == "= 0.001"
    assert p_text(1.0) == "= 1.000"


def test_a_wrapped_text_keeps_its_content_but_not_wider_than_its_axes() -> None:
    fig = Figure(figsize=(8, 3), dpi=100)
    ax = fig.subplots(1, 2)[0]
    long = "a title that is far too long for one panel of the figure " * 3
    text = wrap_to_axes(ax.set_title(long), ax)
    fig.canvas.draw()
    assert text.get_text() == long
    assert text.get_window_extent().width <= ax.get_window_extent().width + 1.0
    assert text._get_wrapped_text().count("\n") >= 1
