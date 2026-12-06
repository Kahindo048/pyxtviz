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


def test_the_french_page_lists_every_figure_once_with_its_french_question() -> None:
    text = guide.page("fr")
    table = xv.list_kinds(detail=True, lang="fr")
    for name in xv.list_kinds():
        assert text.count(f"[`{name}`](gallery/figures.md#{name})") == 1
        assert str(table.loc[name, "question"]) in text
    assert f"Il y a {len(xv.list_kinds())} figures" in text
    assert guide.page("fr") != guide.page("en")


def test_the_annexes_of_the_documentation_list_every_figure_in_both_tables() -> None:
    whole = guide.DOCUMENTATION.read_text(encoding="utf-8")
    assert whole.count(guide.BEGIN) == 1 and whole.count(guide.END) == 1
    annexes = whole[whole.index(guide.BEGIN) : whole.index(guide.END)]
    for name in xv.list_kinds():
        assert annexes.count(f"[`{name}`](gallery/figures.md#{name})") == 1  # 9.1: question
        assert annexes.count(f"| `{name}` |") == 1  # 9.2: what it draws and takes
    for theme in xv.list_themes():
        assert f"`{theme}`" in annexes
    for palette in xv.list_palettes():
        assert f"`{palette}`" in annexes


def test_a_stale_page_is_reported(tmp_path: object, monkeypatch: object) -> None:
    monkeypatch.setattr(guide, "PAGE", tmp_path / "guide.md")  # type: ignore[attr-defined, operator]
    assert guide.check() == ["docs/guide.md is missing or stale"]


def test_a_missing_french_page_is_reported(tmp_path: object, monkeypatch: object) -> None:
    monkeypatch.setattr(guide, "PAGE_FR", tmp_path / "guide.fr.md")  # type: ignore[attr-defined, operator]
    assert guide.check() == ["docs/guide.fr.md is missing or stale"]


def test_a_documentation_without_markers_or_with_old_annexes_is_reported(
    tmp_path: object, monkeypatch: object
) -> None:
    path = tmp_path / "documentation.md"  # type: ignore[operator]
    monkeypatch.setattr(guide, "DOCUMENTATION", path)  # type: ignore[attr-defined]
    problem = ["the annexes of docs/documentation.md are missing or stale"]
    path.write_text("# no markers here\n", encoding="utf-8")
    assert guide.check() == problem
    path.write_text(f"{guide.BEGIN}\nold annexes\n{guide.END}\n", encoding="utf-8")
    assert guide.check() == problem
