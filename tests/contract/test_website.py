"""The website shows every figure and everything the documentation says (``tools/website.py``).

The pages are generated here without running any example and without Sphinx, so these tests run
everywhere; the documentation workflow builds the HTML and treats a warning as an error.
"""

from __future__ import annotations

import re
import stat
from pathlib import Path

import pytest
from tools import website

import pyxtviz as xv

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return website.write_sources(tmp_path_factory.mktemp("website") / "source", execute=False)


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_every_figure_has_a_page_with_its_pictures(source: Path) -> None:
    for name in xv.list_kinds():
        page = text_of(source / "gallery" / "figure" / f"{name}.md")
        assert page.startswith(f"# {name}\n")
        assert f"xv.interactive.{name}(panel" in page
        for example in xv.kind_info(name).gallery:
            assert (source / "gallery" / "img" / f"{example.slug}.png").is_file()


def test_the_gallery_lists_every_figure(source: Path) -> None:
    index = text_of(source / "gallery" / "index.md")
    for name in xv.list_kinds():
        assert f":link: figure/{name}\n" in index


def test_every_chapter_of_the_documentation_is_on_the_site(source: Path) -> None:
    document = text_of(ROOT / "docs" / "documentation.md")
    assert len(re.findall(r"^## \d\. ", document, re.M)) == len(website.CHAPTERS)
    for page in (*website.CHAPTERS.values(), "guide/interactive"):
        assert (source / f"{page}.md").is_file()


def test_a_chapter_without_a_page_is_refused() -> None:
    document = text_of(ROOT / "docs" / "documentation.md")
    with pytest.raises(SystemExit, match="no page for the heading"):
        website.chapters(document + "\n## A new chapter\n")


def test_the_links_between_pages_lead_somewhere(source: Path) -> None:
    broken = []
    for page in source.rglob("*.md"):
        prose = re.sub(r"^```.*?^```", "", text_of(page), flags=re.M | re.S)
        for target in re.findall(r"\]\(([^)#\s]+\.md)(?:#[\w-]+)?\)", prose):
            if not target.startswith("http") and not (page.parent / target).is_file():
                broken.append(f"{page.relative_to(source).as_posix()} -> {target}")
    assert not broken


def test_the_links_of_the_documentation_become_pages() -> None:
    line = "[a](gallery/figures.md#lines) [b](#1-options-shared-by-the-figures) [c](../LICENSE)"
    assert website.link_line(line, "guide/looks") == (
        "[a](../gallery/figure/lines.md) [b](options.md) "
        f"[c]({website.REPOSITORY}/blob/main/LICENSE)"
    )


def test_a_reference_to_a_chapter_leads_to_its_page() -> None:
    assert website.link_line("see chapter 6.", "gallery/diagnostics") == (
        "see [chapter 6](../guide/residuals.md)."
    )


def test_the_links_to_the_repository_name_files_that_exist(source: Path) -> None:
    pattern = rf"{re.escape(website.REPOSITORY)}/(?:blob|tree)/main/([^)#\s>]+)"
    missing = [
        f"{page.relative_to(source).as_posix()} -> {target}"
        for page in source.rglob("*.md")
        for target in re.findall(pattern, text_of(page))
        if not (ROOT / target).exists()
    ]
    assert not missing


def test_a_previous_build_with_read_only_folders_is_replaced(tmp_path: Path) -> None:
    target = website.write_sources(tmp_path / "source", execute=False)
    (target / "gallery" / "img").chmod(stat.S_IREAD | stat.S_IEXEC)
    website.write_sources(target, execute=False)
    assert (target / "gallery" / "img").stat().st_mode & stat.S_IWRITE


def test_the_home_page_is_filled(source: Path) -> None:
    home = text_of(source / "index.md")
    assert "{{" not in home
    assert f"version = {{{xv.__version__}}}" in home
