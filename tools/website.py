"""Build the documentation website from the files of the repository.

    python -m tools.website              # build/website/html; a Sphinx warning is an error
    python -m tools.website --serve      # build, then serve it on http://127.0.0.1:8000
    python -m tools.website --sources    # only write the pages, in build/website/source

Needs the extra ``docs``.  Nothing on the site is written twice:

* the gallery has one page for each figure, written from the registry (question, summary,
  examples) with the pictures of ``docs/gallery`` and the docstring of the figure;
* the user guide is ``docs/documentation.md``, one page for each chapter; the chapter of the
  families introduces the seven families of the gallery;
* "which figure" is ``docs/guide.md``; the themes page is ``docs/gallery/themes.md``; the page of
  the interactive engine is ``docs/interactive.md``;
* the examples, the figure of the home page and the interactive (plotly) version of every figure
  are run while the site is built.

Only the pages of ``docs/website`` (home, ecosystem, introductions) are written for the site.
Everything is generated under ``build/``, which git ignores.
"""

from __future__ import annotations

import argparse
import ast
import functools
import http.server
import os
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
STATIC = DOCS / "website"
BUILD = ROOT / "build" / "website"
REPOSITORY = "https://github.com/Kahindo048/pyxtviz"

#: Page of each chapter of docs/documentation.md; chapter 5 is split between the families.
CHAPTERS = {
    "0": "getting-started",
    "1": "guide/options",
    "2": "guide/looks",
    "3": "guide/saving",
    "4": "guide/numbers",
    "5": "gallery/index",
    "6": "guide/residuals",
    "7": "guide/big-panels",
    "8": "guide/method",
    "9": "reference/annexes",
}

#: The families, in the order of the documentation (chapters 5.1 to 5.7).
FAMILIES = (
    "structure",
    "distribution",
    "relations",
    "dynamics",
    "heterogeneity",
    "events",
    "diagnostics",
)

#: The figures shown on the home page.
TEASER = (
    "lines",
    "distribution",
    "scatter",
    "heatmap_unit_time",
    "states",
    "attrition",
    "event_window_lines",
    "ridgeline_time",
)


# ------------------------------------------------------------------ Markdown


def outside_code(text: str, change: Callable[[str], str]) -> str:
    """Apply ``change`` to every line that is not inside a fenced code block."""
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
        else:
            out.append(line if fenced else change(line))
    return "\n".join(out)


def relative(target: str, page: str) -> str:
    """Return the link from ``page`` to the page ``target`` (both without ``.md``)."""
    return posixpath.relpath(f"{target}.md", posixpath.dirname(page) or ".")


def page_of_link(target: str) -> str | None:
    """Return the page (and no suffix) a link of ``docs/`` leads to, or ``None``."""
    if target.startswith("gallery/figures.md#"):
        return f"gallery/figure/{target.split('#', 1)[1]}"
    pages = {
        "gallery/figures.md": "gallery/index",
        "figures.md": "gallery/index",
        "gallery/themes.md": "gallery/themes",
        "themes.md": "gallery/themes",
        "guide.md": "which-figure",
        "documentation.md": "getting-started",
        "interactive.md": "guide/interactive",
        "docs/interactive.md": "guide/interactive",
    }
    anchor = re.fullmatch(r"(?:documentation\.md)?#(\d)-[\w-]+", target)
    if anchor:
        return CHAPTERS[anchor.group(1)]
    return pages.get(target)


def link_line(line: str, page: str, folder: str = "docs") -> str:
    """Point the links of one line to the pages of the site, or to the repository."""

    def link(match: re.Match[str]) -> str:
        target = match.group(1)
        if target.startswith(("http://", "https://", "mailto:")):
            return match.group(0)
        found = page_of_link(target)
        if found is not None:
            return f"]({relative(found, page)})"
        if target.startswith("#"):
            return match.group(0)
        path = posixpath.normpath(posixpath.join(folder, target))
        return f"]({REPOSITORY}/blob/main/{path})"

    def chapter(match: re.Match[str]) -> str:
        target = CHAPTERS[match.group(2)]
        if target == page:
            return match.group(0)
        return f"[{match.group(0)}]({relative(target, page)})"

    # the links already there first: those made for "chapter 6" must not be rewritten again
    line = re.sub(r"\]\(([^)\s]+)\)", link, line)
    if not line.startswith("#"):
        pieces = re.split(r"(`[^`]*`|\[[^\]]*\]\([^)]*\))", line)
        pieces[::2] = [re.sub(r"\b([Cc]hapter) (\d)\b", chapter, p) for p in pieces[::2]]
        line = "".join(pieces)
    return line


def without_numbers(line: str) -> str:
    """``## 5.1 Structure`` becomes ``## Structure``."""
    return re.sub(r"^(#+) \d+(?:\.\d+)*\.? +", r"\1 ", line)


def site_text(body: str, page: str) -> str:
    """Prepare the text of a chapter: unnumbered headings one level up, links to the pages."""
    body = body.replace("```python skip", "```python")
    body = re.sub(r"^<!--.*?-->\n", "", body, flags=re.M)

    def change(line: str) -> str:
        if re.match(r"#{3,} ", line):
            line = line[1:]
        return link_line(without_numbers(line), page)

    return outside_code(body, change)


# ------------------------------------------------------------------ the documentation


def split_headings(text: str, level: int) -> list[tuple[str, str]]:
    """``[(heading, body)]`` for the headings of ``level`` outside code; the preamble is ``""``."""
    mark = "#" * level + " "
    found: list[tuple[str, list[str]]] = [("", [])]
    fenced = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith(mark):
            found.append((line[len(mark) :].strip(), []))
        else:
            found[-1][1].append(line)
    return [(heading, "\n".join(body).strip()) for heading, body in found]


def chapters(text: str) -> dict[str, tuple[str, str]]:
    """``{number: (title, body)}`` of the documentation; a chapter with no page is an error."""
    found = {}
    for heading, body in split_headings(text, 2)[1:]:
        match = re.match(r"(\d)\. (.+)", heading)
        if match is None or match.group(1) not in CHAPTERS:
            raise SystemExit(f"documentation.md: no page for the heading {heading!r}")
        found[match.group(1)] = (match.group(2), body)
    missing = sorted(set(CHAPTERS) - set(found))
    if missing:
        raise SystemExit(f"documentation.md: chapters {missing} are gone; update tools/website.py")
    return found


def family_texts(body: str) -> dict[str, tuple[str, str]]:
    """``{family: (title, text)}`` from the chapter of the families."""
    found = {}
    for heading, text in split_headings(body, 3)[1:]:
        title = re.sub(r"^\d+\.\d+ ", "", heading)
        family = title.split(":")[0].split()[0].lower()
        if family not in FAMILIES:
            raise SystemExit(f"documentation.md: unknown family in the heading {heading!r}")
        found[family] = (title, text)
    missing = sorted(set(FAMILIES) - set(found))
    if missing:
        raise SystemExit(f"documentation.md: no text for the families {missing}")
    return found


# ------------------------------------------------------------------ the gallery


def cards(names: list[str], prefix: str, *, questions: bool, columns: int = 3) -> str:
    """Return a grid of thumbnails; ``prefix`` leads from the page to ``gallery/``.

    Three columns leave room for the longest names; the home page, wider, takes four.
    """
    import pyxtviz as xv

    small = 1 if questions else 2
    out = [f"::::{{grid}} {small} 2 3 {columns}", ":gutter: 2", ""]
    for name in names:
        spec = xv.kind_info(name)
        picture = spec.gallery[0].slug
        out += [
            f":::{{grid-item-card}} {name}",
            f":link: {prefix}figure/{name}",
            ":link-type: doc",
            ":class-card: thumb",
            "",
            f"```{{image}} {prefix}img/{picture}.png",
            f":alt: {name}",
            ":loading: lazy",
            "```",
        ]
        if questions:
            out += ["", spec.question["en"]]
        out += [":::", ""]
    out.append("::::")
    return "\n".join(out)


def family_of() -> dict[str, list[str]]:
    """``{family: [figures]}`` from the registry."""
    import pyxtviz as xv

    found: dict[str, list[str]] = {family: [] for family in FAMILIES}
    for name in sorted(xv.list_kinds()):
        found.setdefault(xv.kind_info(name).family, []).append(name)
    unknown = sorted(set(found) - set(FAMILIES))
    if unknown:
        raise SystemExit(f"families with no place on the site: {unknown}")
    return found


def interactive_figures(folder: Path) -> dict[str, int]:
    """Draw the plotly version of the first example of every figure; return their heights.

    One web page for each figure, which shares one copy of plotly.js (written beside them).
    """
    import pyxtpanel as xt

    import pyxtviz as xv
    from tools.galerie import gallery_panel

    folder.mkdir(parents=True, exist_ok=True)
    panel = xt.xtset(gallery_panel(), "country", "year")
    heights = {}
    for name in xv.list_kinds():
        example = xv.kind_info(name).gallery[0]
        options = {k: v for k, v in example.kwargs.items() if k not in ("ax", "figsize")}
        figure = getattr(xv.interactive, name)(panel, *example.args, **options)
        heights[name] = int(figure.layout.height or 450)
        figure.update_layout(width=None, autosize=True)  # as wide as the page
        figure.write_html(
            folder / f"{name}.html", include_plotlyjs="directory", config={"responsive": True}
        )
    return heights


def frame(source: str, height: int, title: str) -> str:
    """Return the block that shows an interactive page inside a page of the site."""
    return (
        "```{raw} html\n"
        f'<iframe class="interactive" src="{source}" height="{height + 24}" loading="lazy" '
        f'title="{title}"></iframe>\n'
        "```"
    )


def call_of(name: str, *, interactive: bool = False) -> str:
    """Return the call of the first example of a figure, as it is typed."""
    import pyxtviz as xv
    from tools.galerie import Example

    first = xv.kind_info(name).gallery[0]
    options = dict(first.kwargs)
    if interactive:
        options = {k: v for k, v in options.items() if k not in ("ax", "figsize")}
    call = Example(name, first.slug, first.caption, tuple(first.args), options).call()
    return call.replace("xv.", "xv.interactive.", 1) if interactive else call


def figure_page(name: str, height: int | None) -> str:
    """Return the page of one figure; ``height`` is that of its interactive version."""
    import pyxtviz as xv
    from tools.galerie import Example

    spec = xv.kind_info(name)
    takes = ", ".join(f"`{option}`" for option in spec.options)
    returns = "an `Axes` (accepts `ax=`)" if spec.level == "axes" else "a `Figure`"
    lines = [
        f"# {name}",
        "",
        f"**{spec.question['en']}**",
        "",
        spec.summary if spec.summary.endswith(".") else f"{spec.summary}.",
        "",
        f"Family: [{spec.family}](../{spec.family}.md) · returns {returns} · "
        f"[options](../../guide/options.md): {takes}"
        + (f" · Stata: `{spec.stata}`" if spec.stata else ""),
        "",
    ]
    for example in spec.gallery:
        call = Example(
            name, example.slug, example.caption, tuple(example.args), dict(example.kwargs)
        ).call()
        lines += [
            example.caption,
            "",
            f"```python\n{call}\n```",
            "",
            f"![{example.caption}](../img/{example.slug}.png)",
            "",
        ]
    lines += [
        "## Interactive",
        "",
        "The same figure with plotly: move the mouse over it, zoom, switch series on and off. "
        "It needs the [extra `interactive`](../../guide/interactive.md).",
        "",
        f"```python\n{call_of(name, interactive=True)}\n```",
        "",
    ]
    if height is not None:
        lines += [frame(f"../../_static/interactive/{name}.html", height, name), ""]
    lines += [
        "## Reference",
        "",
        f"The numbers the figure draws are returned by [`xv.data.{name}`]"
        f"(../../reference/generated/pyxtviz.data.{name}.rst).",
        "",
        f"```{{eval-rst}}\n.. autofunction:: pyxtviz.{name}\n```",
        "",
    ]
    return "\n".join(lines)


def gallery_pages(texts: dict[str, tuple[str, str]], heights: dict[str, int]) -> dict[str, str]:
    """``{page: Markdown}`` of the gallery: the index, the families and the figures."""
    families = family_of()
    total = sum(len(names) for names in families.values())
    index = [
        "# Gallery",
        "",
        f"{total} figures in {len(families)} families. Click a picture for its code, its options "
        "and its [interactive version](../guide/interactive.md), or start from your "
        "[question](../which-figure.md). Every figure can take one of the [themes](themes.md).",
        "",
    ]
    pages = {}
    for family in FAMILIES:
        title, text = texts[family]
        names = families[family]
        index += [f"## {title}", "", f"[About this family]({family}.md)", ""]
        index += [cards(names, "", questions=False), ""]
        entries = "\n".join(f"figure/{name}" for name in names)
        pages[f"gallery/{family}"] = "\n\n".join(
            [
                f"# {title}",
                site_text(text, f"gallery/{family}"),
                "## The figures",
                cards(names, "", questions=True),
                f"```{{toctree}}\n:hidden:\n\n{entries}\n```\n",
            ]
        )
        for name in names:
            pages[f"gallery/figure/{name}"] = figure_page(name, heights.get(name))
    family_entries = "\n".join(FAMILIES)
    index += [f"```{{toctree}}\n:hidden:\n\n{family_entries}\nthemes\n```", ""]
    pages["gallery/index"] = "\n".join(index)
    themes = (DOCS / "gallery" / "themes.md").read_text(encoding="utf-8")
    themes = themes.replace("](themes/", "](themes-img/")
    pages["gallery/themes"] = outside_code(
        themes,
        lambda line: line if "](themes-img/" in line else link_line(line, "gallery/themes"),
    )
    return pages


# ------------------------------------------------------------------ API reference


def _heading(title: str, underline: str = "=") -> str:
    return f"{title}\n{underline * len(title)}\n"


def _summary(module: str, names: list[str]) -> str:
    lines = "".join(f"   {name}\n" for name in names)
    return (
        f".. currentmodule:: {module}\n\n"
        f".. autosummary::\n   :toctree: generated\n   :nosignatures:\n\n{lines}"
    )


def reference_pages() -> dict[str, str]:
    """``{path: rst}`` of the API reference, listed from the package itself."""
    import pyxtviz as xv
    import pyxtviz.data

    core = sorted(name for name in xv.__all__ if not name.startswith("_"))
    computations = sorted(pyxtviz.data.computation_names())
    index = (
        _heading("API reference")
        + "\nThe functions around the figures and the computations behind them. Each figure is "
        "documented on its own page of the :doc:`gallery <../gallery/index>`.\n\n"
        ".. toctree::\n   :maxdepth: 1\n\n   core\n   interactive\n   data\n   annexes\n"
    )
    return {
        "reference/index.rst": index,
        "reference/interactive.rst": "\n".join(
            [
                _heading("Interactive engine (pyxtviz.interactive)"),
                "Every figure is also ``xv.interactive.<figure>(...)``: the arguments of the "
                "matplotlib figure, with ``width`` and ``height`` (pixels) instead of ``ax`` and "
                "``figsize``. It returns a plotly ``Figure``.\n",
                # on the page itself: ``interactive`` is loaded on first use, and autosummary
                # does not write its pages on the first build
                ".. autofunction:: pyxtviz.interactive.plot\n",
                ".. autofunction:: pyxtviz.interactive.list_kinds\n",
            ]
        ),
        "reference/core.rst": "\n".join(
            [
                _heading("Core functions"),
                "Called as ``xv.name(...)`` after ``import pyxtviz as xv``.\n",
                _summary("pyxtviz", core),
            ]
        ),
        "reference/data.rst": "\n".join(
            [
                _heading("Computations (pyxtviz.data)"),
                "``xv.data.<figure>(panel, ...)`` returns the numbers a figure draws, with a "
                "``to_frame()``.\n",
                _summary("pyxtviz.data", computations),
            ]
        ),
    }


# ------------------------------------------------------------------ code that is run for the site


def run(arguments: list[str]) -> str:
    """Run Python with ``arguments`` from the root of the repository and return what it prints."""
    done = subprocess.run(
        [sys.executable, *arguments],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "MPLBACKEND": "Agg"},
    )
    if done.returncode:
        raise SystemExit(f"{arguments[0]} failed:\n{done.stderr}")
    return done.stdout.rstrip()


def examples() -> list[Path]:
    """Return the scripts of ``examples/``, in order."""
    return sorted((ROOT / "examples").glob("[0-9]*.py"))


def title_of(path: Path) -> str:
    """Return the first line of the docstring of a script."""
    doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or path.stem
    return doc.splitlines()[0].rstrip(".")


def example_page(path: Path, source: Path, *, execute: bool) -> str:
    """One example: what it shows, its code, what it prints and the pictures it writes."""
    code_text = path.read_text(encoding="utf-8")
    tree = ast.parse(code_text)
    doc = ast.get_docstring(tree) or ""
    description = doc.partition("\n")[2].split("\nRun:")[0].strip()
    code = "\n".join(code_text.split("\n")[tree.body[0].end_lineno :]).strip()
    name = path.relative_to(ROOT).as_posix()
    lines = [
        f"# {title_of(path)}",
        "",
        description.replace("``", "`"),
        "",
        f"Script: [{name}]({REPOSITORY}/blob/main/{name})",
        "",
        "## Code",
        "",
        f"```python\n{code}\n```",
        "",
    ]
    if execute:
        with tempfile.TemporaryDirectory() as folder:
            output = run([str(path), folder])
            pictures = sorted(Path(folder).glob("*.png"))
            target = source / "examples" / "img" / path.stem
            target.mkdir(parents=True, exist_ok=True)
            for picture in pictures:
                shutil.copy(picture, target / picture.name)
        # the paths of the files written are those of a temporary folder: not shown
        printed = "\n".join(x for x in output.split("\n") if not x.startswith("wrote "))
        lines += ["## Output", "", f"```text\n{printed}\n```", ""]
        if not pictures:
            lines += [
                "This script writes web pages. The interactive figures are shown on the page of "
                "each figure of the [gallery](../gallery/index.md).",
                "",
            ]
        for picture in pictures:
            lines += [f"![{picture.stem}](img/{path.stem}/{picture.name})", ""]
    return "\n".join(lines)


def examples_index() -> str:
    """Return the introduction of the examples section."""
    entries = "\n".join(
        f"{re.split(r'[:,]', title_of(path))[0]} <{path.stem}>" for path in examples()
    )
    return (
        "# Examples\n\n"
        "Complete scripts with the figures they draw, produced when this site is built. They are "
        f"in the [examples folder]({REPOSITORY}/tree/main/examples) of the repository.\n\n"
        f"```{{toctree}}\n:maxdepth: 1\n\n{entries}\n```\n"
    )


def bibtex() -> str:
    """Return the BibTeX entry that matches ``CITATION.cff``."""
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")

    def field(name: str) -> str:
        match = re.search(rf"^\s*(?:- )?{name}:\s*\"?(.*?)\"?\s*$", text, re.M)
        if match is None:
            raise SystemExit(f"CITATION.cff: no {name}")
        return match.group(1)

    return (
        "@software{pyxtviz,\n"
        f"  author  = {{{field('family-names')}, {field('given-names')}}},\n"
        f"  title   = {{{field('title')}}},\n"
        f"  version = {{{field('version')}}},\n"
        f"  url     = {{{field('repository-code')}}}\n"
        "}"
    )


def home_page(text: str, source: Path, *, execute: bool) -> str:
    """Fill the home page: the counts, the thumbnails, the two figures and the citation."""
    import pyxtviz as xv

    blocks = re.findall(r"<!-- run -->\n```python\n(.*?)^```", text, re.M | re.S)
    if len(blocks) != 2:
        raise SystemExit("docs/website/index.md: it needs two examples marked <!-- run -->")
    still, interactive = blocks
    picture = live = ""
    if execute:
        target = source / "_images_home" / "first.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        run(["-c", f"{still}\nxv.save_figure(fig, {str(target)!r}, dpi=120)\n"])
        picture = "![The figure drawn by the code above](_images_home/first.png)"
        page = source / "_static" / "interactive" / "home.html"
        printed = run(
            [
                "-c",
                f"{still}\nfigure = {interactive.strip()}\n"
                "print(int(figure.layout.height or 450))\n"
                "figure.update_layout(width=None, autosize=True)\n"
                f"figure.write_html({str(page)!r}, include_plotlyjs='directory', "
                "config={'responsive': True})\n",
            ]
        )
        height = int(printed.split()[-1])
        live = frame("_static/interactive/home.html", height, "lines, interactive")
    missing = sorted(set(TEASER) - set(xv.list_kinds()))
    if missing:
        raise SystemExit(f"tools/website.py: TEASER names figures that do not exist: {missing}")
    teaser = cards(list(TEASER), "gallery/", questions=False, columns=4)
    return (
        text.replace("{{teaser}}", teaser)
        .replace("{{first_figure}}", picture)
        .replace("{{interactive_figure}}", live)
        .replace("{{n_figures}}", str(len(xv.list_kinds())))
        .replace("{{n_families}}", str(len(FAMILIES)))
        .replace("{{n_themes}}", str(len(xv.list_themes())))
        .replace("{{bibtex}}", bibtex())
    )


# ------------------------------------------------------------------ the site


def copy_folder(origin: Path, target: Path) -> None:
    """Copy the files of a folder, not its attributes.

    On Windows a folder marked read-only (frequent on the Desktop) would give a copy that the
    next build cannot delete.
    """
    target.mkdir(parents=True, exist_ok=True)
    for item in origin.iterdir():
        if item.name == "__pycache__":
            continue
        if item.is_dir():
            copy_folder(item, target / item.name)
        else:
            shutil.copyfile(item, target / item.name)


def remove_folder(path: Path) -> None:
    """Delete a folder of a previous build, read-only parts included."""
    if not path.exists():
        return
    for item in [path, *path.rglob("*")]:
        item.chmod(item.stat().st_mode | stat.S_IWRITE)
    shutil.rmtree(path)


def write(path: Path, text: str) -> None:
    """Write a page, creating its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def annexes_page(body: str) -> str:
    """Chapter 9, with the names of the figures linked to their pages."""
    text = site_text(body, "reference/annexes")
    text = re.sub(r"^\| `(\w+)` \|", r"| [`\1`](../gallery/figure/\1.md) |", text, flags=re.M)
    return f"# Annexes\n\n{text}\n"


def write_sources(source: Path, *, execute: bool = True) -> Path:
    """Write every page of the site in ``source``; ``execute=False`` runs no example."""
    remove_folder(source)
    copy_folder(STATIC, source)
    heights = interactive_figures(source / "_static" / "interactive") if execute else {}
    home = (STATIC / "index.md").read_text("utf-8")
    write(source / "index.md", home_page(home, source, execute=execute))
    engine = (DOCS / "interactive.md").read_text(encoding="utf-8")
    write(
        source / "guide" / "interactive.md",
        outside_code(engine, lambda line: link_line(line, "guide/interactive")),
    )

    found = chapters((DOCS / "documentation.md").read_text(encoding="utf-8"))
    for number, (title, body) in found.items():
        page = CHAPTERS[number]
        if number in ("5", "9"):
            continue
        write(source / f"{page}.md", f"# {title}\n\n{site_text(body, page)}\n")
    write(source / "reference" / "annexes.md", annexes_page(found["9"][1]))

    # the few lines before the first family only point to the gallery itself: not repeated
    for page, text in gallery_pages(family_texts(found["5"][1]), heights).items():
        write(source / f"{page}.md", text)
    copy_folder(DOCS / "gallery" / "figures", source / "gallery" / "img")
    copy_folder(DOCS / "gallery" / "themes", source / "gallery" / "themes-img")

    guide = (DOCS / "guide.md").read_text(encoding="utf-8")
    write(
        source / "which-figure.md",
        outside_code(guide, lambda line: link_line(line, "which-figure")),
    )
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    write(source / "changelog.md", changelog)
    for name, text in reference_pages().items():
        write(source / name, text)
    for path in examples():
        write(source / "examples" / f"{path.stem}.md", example_page(path, source, execute=execute))
    write(source / "examples" / "index.md", examples_index())
    return source


def build() -> Path:
    """Write the pages and run Sphinx on them; a warning is an error."""
    source = write_sources(BUILD / "source")
    html = BUILD / "html"
    remove_folder(html)
    done = subprocess.run(
        [
            sys.executable, "-m", "sphinx", "-b", "html", "-W", "--keep-going", "-q", "-j", "auto",
            "-d", str(BUILD / "doctrees"), str(source), str(html),
        ],
        cwd=ROOT,
    )  # fmt: skip
    if done.returncode:
        raise SystemExit("sphinx reported errors or warnings")
    return html


def main(argv: list[str] | None = None) -> int:
    """Build the site; see the options at the top of this file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])  # type: ignore[union-attr]
    parser.add_argument("--sources", action="store_true", help="only write the pages")
    parser.add_argument("--serve", action="store_true", help="build, then serve on port 8000")
    options = parser.parse_args(argv)
    if options.sources:
        print(f"wrote {write_sources(BUILD / 'source')}")
        return 0
    html = build()
    print(f"site: {html / 'index.html'}")
    if options.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(html))
        with http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
            print("serving on http://127.0.0.1:8000 (Ctrl+C to stop)")
            server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
