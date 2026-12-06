"""Guide "which question, which figure" and the annexes of the documentation, written from the registry.

    python -m tools.guide            # write docs/guide.md, docs/guide.fr.md and the annexes
    python -m tools.guide --check    # exit 1 if one of them is missing or stale

Each figure declares the question it answers (``VizSpec.question``, in English and in French), a
one-line summary and the groups of options it takes, so that none of this is written by hand:
adding a figure adds its rows.  Three pieces come out:

* ``docs/guide.md`` and its French version ``docs/guide.fr.md``: the question, then the figure,
  by family;
* the annexes of ``docs/documentation.md`` (chapter 9), between two markers: the same table, what
  each figure draws and takes, the themes and the palettes.  The rest of the document is by hand.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "guide.md"
PAGE_FR = ROOT / "docs" / "guide.fr.md"
DOCUMENTATION = ROOT / "docs" / "documentation.md"

#: The annexes of the documentation lie between these two lines.
BEGIN = "<!-- annexes: begin (written by python -m tools.guide, do not edit by hand) -->"
END = "<!-- annexes: end -->"

_FAMILIES_FR = {
    "structure": "structure",
    "distribution": "distribution",
    "relations": "relations",
    "dynamics": "dynamique",
    "heterogeneity": "hétérogénéité",
    "events": "événements",
    "diagnostics": "diagnostics",
}

_TEXT = {
    "en": {
        "title": "Which question, which figure",
        "intro": [
            "Every figure of `pyxtviz` answers one question about a panel. Find the question, call the",
            "figure with the declared panel: `xv.<figure>(panel, ...)`. Each name links to its picture and",
            "its call in the [gallery](gallery/figures.md). A figure is either drawn on an `ax` you give",
            '("axes") or makes its own figure ("figure"); see the documentation for the options.',
        ],
        "count": "There are {n} figures in {k} families.",
        "head": ["Question", "Figure", "Draws on"],
        "stata": "Stata",
    },
    "fr": {
        "title": "Quelle question, quelle figure",
        "intro": [
            "Chaque figure de `pyxtviz` répond à une question sur un panel. Trouvez la question, appelez",
            "la figure avec le panel déclaré : `xv.<figure>(panel, ...)`. Chaque nom renvoie à son image",
            "et à son appel dans la [galerie](gallery/figures.md). Une figure se dessine sur un `ax` que",
            "vous donnez (« axes ») ou crée sa propre figure (« figure ») ; les options sont dans la",
            "documentation (en anglais).",
        ],
        "count": "Il y a {n} figures dans {k} familles.",
        "head": ["Question", "Figure", "Dessine sur"],
        "stata": "Stata",
    },
}


def page(lang: str = "en") -> str:
    """Return the text of the guide in ``lang`` (it depends on the registered figures only)."""
    import pandas as pd

    import pyxtviz as xv

    text = _TEXT[lang]
    table = xv.list_kinds(detail=True, lang=lang)  # type: ignore[arg-type]
    lines = [f"# {text['title']}", "", *text["intro"], ""]
    lines += [text["count"].format(n=len(table), k=table["family"].nunique()), ""]
    for family in sorted(table["family"].unique()):
        rows = table[table["family"] == family]
        french = _FAMILIES_FR[family] if lang == "fr" else family
        heading = family if french == family else f"{family} ({french})"
        lines += [f"## {heading}", "", *_head(text["head"])]
        for name, row in rows.iterrows():
            question = str(row["question"]).replace("|", "\\|")
            note = "" if pd.isna(row["stata"]) else f" ({text['stata']}: {row['stata']})"
            lines.append(
                f"| {question}{note} | [`{name}`](gallery/figures.md#{name}) | {row['level']} |"
            )
        lines.append("")
    return "\n".join(lines)


def _head(names: list[str]) -> list[str]:
    return ["| " + " | ".join(names) + " |", "| " + " | ".join("---" for _ in names) + " |"]


def annexes() -> str:
    """Return the annexes of the documentation: what depends on the registry, written from it."""
    import pyxtviz as xv

    table = xv.list_kinds(detail=True, lang="en")
    themes, palettes = xv.list_themes(), xv.list_palettes()
    lines = [
        "## 9. Annexes",
        "",
        "Written from the registry of the figures by `python -m tools.guide`: a figure that is added",
        "appears here by itself, and a test fails if this chapter is out of date. The same table by",
        "family, in English and in French, is in [guide.md](guide.md) and [guide.fr.md](guide.fr.md).",
        "",
        "### 9.1 Which question, which figure",
        "",
        f"{len(table)} figures in {table['family'].nunique()} families. A figure draws on an `ax`",
        'you give ("axes") or makes its own figure ("figure"); each name links to its picture and its',
        "call in the [gallery](gallery/figures.md).",
        "",
        *_head(["Family", "Question", "Figure", "Draws on"]),
    ]
    for name, row in table.sort_values("family", kind="stable").iterrows():
        lines.append(
            f"| {row['family']} | {_cell(row['question'])} | "
            f"[`{name}`](gallery/figures.md#{name}) | {row['level']} |"
        )
    lines += [
        "",
        "### 9.2 What each figure takes",
        "",
        "The groups of options each figure accepts, as described in [section 1](#1-options-shared-by-the-figures):",
        "`variables` (the variables to draw), `units` (which units, `sample`, `seed`, `highlight`),",
        "`time` (the periods kept) and `style` (`lang`, `theme`, `palette`, `title`, `legend`; every",
        "figure takes them).",
        "",
        *_head(["Figure", "What it draws", "Takes"]),
    ]
    for name, row in table.iterrows():
        options = ", ".join(f"`{option}`" for option in xv.kind_info(str(name)).options)
        lines.append(f"| `{name}` | {_cell(row['summary'])} | {options} |")
    lines += [
        "",
        "### 9.3 Themes and palettes",
        "",
        f"Themes ({len(themes)}, `theme=`; each is drawn in the [gallery of the themes]"
        "(gallery/themes.md)): " + ", ".join(f"`{name}`" for name in themes) + ".",
        "",
        f"Palettes ({len(palettes)}, `palette=`): "
        + ", ".join(f"`{name}`" for name in palettes)
        + ".",
        "",
    ]
    return "\n".join(lines)


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|")


def documentation() -> str:
    """Return ``docs/documentation.md`` with its annexes as the registry gives them now.

    Raises
    ------
    ValueError
        If the two markers of the annexes are not in the document.
    """
    text = DOCUMENTATION.read_text(encoding="utf-8")
    start, end = text.find(BEGIN), text.find(END)
    if start == -1 or end < start:
        raise ValueError("docs/documentation.md has no annexes markers")
    return f"{text[:start]}{BEGIN}\n\n{annexes()}\n{text[end:]}"


def check() -> list[str]:
    """Return what is wrong: a page or the annexes of the documentation missing or stale."""
    problems = []
    for path, lang in ((PAGE, "en"), (PAGE_FR, "fr")):
        if not path.is_file() or path.read_text(encoding="utf-8") != page(lang):
            problems.append(f"docs/{path.name} is missing or stale")
    try:
        stale = DOCUMENTATION.read_text(encoding="utf-8") != documentation()
    except (ValueError, OSError):
        stale = True
    if stale:
        problems.append("the annexes of docs/documentation.md are missing or stale")
    return problems


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = check()
        for problem in problems:
            print(problem)
        print("the guide is up to date" if not problems else "run: python -m tools.guide")
        return 1 if problems else 0
    PAGE.write_text(page("en"), encoding="utf-8", newline="\n")
    PAGE_FR.write_text(page("fr"), encoding="utf-8", newline="\n")
    DOCUMENTATION.write_text(documentation(), encoding="utf-8", newline="\n")
    print("wrote", PAGE, PAGE_FR, "and the annexes of", DOCUMENTATION)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
