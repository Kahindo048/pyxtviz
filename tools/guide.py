"""Guide "which question, which figure": a page generated from the registry of the figures.

    python -m tools.guide            # write docs/guide.md
    python -m tools.guide --check    # exit 1 if the page is missing or stale

Each figure declares the question it answers (``VizSpec.question``) and a one-line summary, so that
the guide is never written by hand: adding a figure adds its row.  Figures are grouped by family;
each row links to the figure in the gallery.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "guide.md"


def page() -> str:
    """Return the text of the guide (it depends on the registered figures only)."""
    import pandas as pd

    import pyxtviz as xv

    table = xv.list_kinds(detail=True, lang="en")
    lines = [
        "# Which question, which figure",
        "",
        "Every figure of `pyxtviz` answers one question about a panel. Find the question, call the",
        "figure with the declared panel: `xv.<figure>(panel, ...)`. Each name links to its picture and",
        "its call in the [gallery](gallery/figures.md). A figure is either drawn on an `ax` you give",
        '("axes") or makes its own figure ("figure"); see the documentation for the options.',
        "",
        f"There are {len(table)} figures in {table['family'].nunique()} families.",
        "",
    ]
    for family in sorted(table["family"].unique()):
        rows = table[table["family"] == family]
        lines += [f"## {family}", "", "| Question | Figure | Draws on |", "| --- | --- | --- |"]
        for name, row in rows.iterrows():
            question = str(row["question"]).replace("|", "\\|")
            note = "" if pd.isna(row["stata"]) else f" (Stata: {row['stata']})"
            lines.append(
                f"| {question}{note} | [`{name}`](gallery/figures.md#{name}) | {row['level']} |"
            )
        lines.append("")
    return "\n".join(lines)


def check() -> list[str]:
    """Return what is wrong with the guide: a missing or stale page."""
    if not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != page():
        return ["docs/guide.md is missing or stale"]
    return []


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = check()
        for problem in problems:
            print(problem)
        print("the guide is up to date" if not problems else "run: python -m tools.guide")
        return 1 if problems else 0
    PAGE.write_text(page(), encoding="utf-8", newline="\n")
    print("wrote", PAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
