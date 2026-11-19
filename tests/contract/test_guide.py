"""The guide "which question, which figure" lists every figure once and is up to date (L.1.2)."""

from __future__ import annotations

from tools import guide

import pyxtviz as xv


def test_the_page_of_the_guide_is_current() -> None:
    assert guide.check() == [], "run: python -m tools.guide"


def test_every_figure_is_in_the_guide_once_with_its_question_and_its_picture() -> None:
    text = guide.page()
    table = xv.list_kinds(detail=True, lang="en")
    for name in xv.list_kinds():
        assert text.count(f"[`{name}`](gallery/figures.md#{name})") == 1
        assert str(table.loc[name, "question"]) in text
    assert f"There are {len(xv.list_kinds())} figures" in text


def test_every_family_has_its_section() -> None:
    text = guide.page()
    for family in set(xv.list_kinds(detail=True)["family"]):
        assert f"\n## {family}\n" in text


def test_a_stale_page_is_reported(tmp_path: object, monkeypatch: object) -> None:
    monkeypatch.setattr(guide, "PAGE", tmp_path / "guide.md")  # type: ignore[attr-defined, operator]
    assert guide.check() == ["docs/guide.md is missing or stale"]
