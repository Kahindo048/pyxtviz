"""The gallery shows every theme: one picture each and a page that is up to date (C.3.6)."""

from __future__ import annotations

from tools import galerie_themes

import pyxtviz as xv


def test_every_theme_has_its_picture_in_the_gallery_and_the_page_is_current() -> None:
    assert galerie_themes.check() == [], "run: python -m tools.galerie_themes"


def test_the_page_lists_every_theme_once_with_its_picture() -> None:
    text = galerie_themes.page()
    for name in xv.list_themes():
        assert text.count(f"## {name}\n") == 1
        assert f"![The theme {name}](themes/{name}.png)" in text


def test_a_missing_picture_is_reported(tmp_path: object, monkeypatch: object) -> None:
    monkeypatch.setattr(galerie_themes, "FOLDER", tmp_path)  # type: ignore[attr-defined]
    problems = galerie_themes.check()
    assert len([p for p in problems if p.startswith("no picture of the theme")]) == len(
        xv.list_themes()
    )
