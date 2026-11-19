"""The gallery shows every figure: at least one example each, a picture each, a current page.

The loops run over the figures found in the folders, and the examples are declared by each
figure in its ``VizSpec``, so a figure added later is held to the same rule without being named
here (plan: one figure, one gallery entry).
"""

from __future__ import annotations

import pytest
from tools import galerie

import pyxtviz as xv
from pyxtviz.kinds._spec import GalleryExample, VizSpec


def test_every_figure_has_an_example_a_picture_and_the_page_is_current() -> None:
    assert galerie.check() == [], "run: python -m tools.galerie"


@pytest.mark.parametrize("name", xv.list_kinds())
def test_a_figure_is_shown_by_an_example_named_like_it(name: str) -> None:
    mine = xv.kind_info(name).gallery
    assert mine, f"{name} declares no GalleryExample in its VizSpec"
    assert mine[0].slug == name, f"the first example of {name} must be called {name!r}"


def test_the_page_lists_every_figure_once_with_each_of_its_pictures() -> None:
    text = galerie.page()
    for name in xv.list_kinds():
        assert text.count(f"## {name}\n") == 1
    for example in galerie.examples():
        assert f"](figures/{example.slug}.png)" in text
        assert example.call() in text


def test_a_missing_picture_and_a_missing_example_are_reported(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(galerie, "FOLDER", tmp_path)
    problems = galerie.check()
    assert len([p for p in problems if p.startswith("no picture of the example")]) == len(
        galerie.examples()
    )
    monkeypatch.setattr(galerie, "examples", lambda: ())
    assert any("has no example" in p for p in galerie.check())


def test_the_examples_run_on_the_gallery_panel_and_return_a_figure() -> None:
    import pyxtpanel as xt

    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    for example in galerie.examples():
        result = getattr(xv, example.figure)(panel, *example.args, **example.kwargs)
        assert hasattr(getattr(result, "figure", result), "savefig"), example.slug


def test_the_slugs_are_all_different() -> None:
    slugs = [e.slug for e in galerie.examples()]
    assert len(slugs) == len(set(slugs))


def test_a_gallery_example_is_checked_when_it_is_built() -> None:
    with pytest.raises(ValueError, match="snake_case slug and a caption"):
        GalleryExample("Not Valid", "caption")
    with pytest.raises(ValueError, match="snake_case slug and a caption"):
        GalleryExample("fine", "  ")
    example = GalleryExample("fine", "A caption.", ("growth",), {"sample": 3})
    with pytest.raises(TypeError):
        example.kwargs["sample"] = 4  # type: ignore[index]  # read only


def test_two_examples_with_the_same_slug_are_refused_in_a_spec() -> None:
    twice = (GalleryExample("a", "One."), GalleryExample("a", "Two."))
    with pytest.raises(ValueError, match="same slug"):
        VizSpec(
            family="structure",
            level="axes",
            question={"en": "Q?", "fr": "Q ?"},
            summary="S.",
            wave=1,
            options=("style",),
            gallery=twice,
        )
