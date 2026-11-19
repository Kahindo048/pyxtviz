"""Gallery of the figures: one or more pictures of each figure, and the page that shows them.

    python -m tools.galerie            # draw docs/gallery/figures/<example>.png and the page
    python -m tools.galerie --check    # exit 1 if a figure has no example, a picture is missing
                                       # or the page is stale

The examples are declared by each figure, in the ``gallery`` of its ``VizSpec`` (see
``pyxtviz.kinds._spec.GalleryExample``), so that adding a figure never means editing this file.
Every figure needs at least one (the contract test ``tests/contract/test_gallery_figures.py``
enforces it, whatever the figure).  The pictures are drawn from a reproducible simulated panel
(30 "countries" over 1995-2014 with entries, exits, holes, a unit effect and a staggered reform,
seed 2024), with the theme ``paper``.  The pictures of that theme depend on the machine (Latin
Modern when TeX provides it); the page does not, so ``--check`` compares the page and looks only
for the presence of the pictures.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs" / "gallery" / "figures"
PAGE = ROOT / "docs" / "gallery" / "figures.md"
DPI = 100


@dataclass(frozen=True)
class Example:
    """One picture: a call of a figure on the gallery panel.

    Attributes
    ----------
    figure
        Name of the figure.
    slug
        Name of the picture (``<slug>.png``); the first example of a figure is named like it.
    caption
        What the picture shows, one sentence.
    args, kwargs
        The arguments of the call after the panel.
    """

    figure: str
    slug: str
    caption: str
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)

    def call(self) -> str:
        """Return the call as it is written in the documentation (in the style of ruff)."""
        parts = ["panel", *(_literal(a) for a in self.args)]
        parts += [f"{key}={_literal(value)}" for key, value in self.kwargs.items()]
        return f"xv.{self.figure}({', '.join(parts)})"


def _literal(value: Any) -> str:
    """Write a value of an example as Python source with double quotes, as ``ruff format`` does."""
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(value, list):
        return "[" + ", ".join(_literal(v) for v in value) + "]"
    if isinstance(value, tuple):
        inner = ", ".join(_literal(v) for v in value)
        return "(" + inner + ("," if len(value) == 1 else "") + ")"
    return repr(value)


def examples() -> tuple[Example, ...]:
    """Return the examples of every figure, in the order of the figures (read from their specs)."""
    import pyxtviz as xv

    return tuple(
        Example(name, e.slug, e.caption, tuple(e.args), dict(e.kwargs))
        for name in xv.list_kinds()
        for e in xv.kind_info(name).gallery
    )


def gallery_panel(seed: int = 2024) -> pd.DataFrame:
    """A panel of 30 "countries" over 1995-2014 with a unit effect, holes and late entries."""
    rng = np.random.default_rng(seed)
    rows = []
    for unit in range(1, 31):
        start = int(rng.integers(0, 4))
        stop = 20 - int(rng.integers(0, 4))
        effect = rng.normal(scale=1.2)
        level = effect
        for step in range(start, stop):
            level = 0.7 * level + effect * 0.3 + rng.normal(scale=0.5)
            if 0 < step < stop - 1 and rng.random() < 0.08:
                continue
            gdp = effect + 0.4 * level + rng.normal(scale=0.4)
            rows.append((f"C{unit:02d}", 1995 + step, level, gdp))
    frame = pd.DataFrame(rows, columns=["country", "year", "growth", "income"])
    frame["regime"] = np.select(
        [frame["growth"] < -0.5, frame["growth"] < 0.5], [0.0, 1.0], default=2.0
    )
    # a staggered reform: 60 % of the countries adopt it in a year between 2000 and 2008
    # (a separate generator, so the other columns do not change)
    later = np.random.default_rng(seed + 1)
    adopts = {
        f"C{unit:02d}": int(later.integers(2000, 2009)) if later.random() < 0.6 else 9999
        for unit in range(1, 31)
    }
    frame["reform"] = (frame["year"] >= frame["country"].map(adopts)).astype(float)
    # two variables with missing values (a third generator, so the columns above do not change):
    # ``wage`` is reported from 2002 on for half of the countries and sometimes lost afterwards,
    # ``trade`` is lost at random now and then
    last = np.random.default_rng(seed + 2)
    late = {f"C{unit:02d}": bool(last.random() < 0.5) for unit in range(1, 31)}
    wage = frame["income"] * 0.6 + last.normal(scale=0.3, size=len(frame))
    unreported = frame["country"].map(late).to_numpy(dtype=bool) & (frame["year"] < 2002).to_numpy()
    frame["wage"] = wage.mask(unreported | (last.random(len(frame)) < 0.04))
    frame["trade"] = (frame["growth"] * 0.3 + last.normal(size=len(frame))).mask(
        last.random(len(frame)) < 0.05
    )
    # a group of the countries, constant within each: three regions (text, so it is not drawn as a
    # variable: the figures only pick numeric columns)
    regions = np.array(["North", "Centre", "South"])
    frame["region"] = regions[frame["country"].str[1:].astype(int).to_numpy() % 3]
    # a positive level that grows over time (a GDP-like variable), for the figures that need one
    # (indices, shares, ranks); a function of the columns above, so nothing else changes
    frame["output"] = np.exp(2.0 + 0.25 * frame["income"] + 0.04 * (frame["year"] - 1995))
    return frame


def draw(example: Example, panel: Any) -> Path:
    """Draw one example and return the file written."""
    import pyxtviz as xv

    result = getattr(xv, example.figure)(panel, *example.args, **example.kwargs)  # as typed
    figure = getattr(result, "figure", result)  # an Axes carries its figure
    FOLDER.mkdir(parents=True, exist_ok=True)
    (written,) = xv.save_figure(figure, FOLDER / f"{example.slug}.png", dpi=DPI)
    return written


def page() -> str:
    """Return the text of the gallery page (it depends on the figures and the examples only)."""
    import pyxtviz as xv

    lines = [
        "# Gallery of the figures",
        "",
        "Every figure of `pyxtviz`, drawn on one simulated panel (30 countries over 1995-2014, with",
        "late entries, early exits, holes, a unit effect and a staggered reform; seed 2024) with the",
        "theme `paper`. The calls are written as they are typed; `panel` is the declared panel.",
        "Regenerate the pictures with `python -m tools.galerie`; the themes are in",
        "[themes.md](themes.md).",
        "",
    ]
    table = xv.list_kinds(detail=True, lang="en")
    shown = examples()
    for name in xv.list_kinds():
        row = table.loc[name]
        lines += [f"## {name}", "", f"*{row['question']}* ({row['family']})", ""]
        for example in shown:
            if example.figure != name:
                continue
            lines += [
                example.caption,
                "",
                "```python",
                example.call(),
                "```",
                "",
                f"![{example.caption}](figures/{example.slug}.png)",
                "",
            ]
    return "\n".join(lines)


def check() -> list[str]:
    """Return what is wrong with the gallery.

    A figure without an example, a first example not named like its figure, a missing picture, a
    stale page.
    """
    import pyxtviz as xv

    shown = examples()
    problems = [
        f"the figure {name!r} has no example (add a GalleryExample to its VizSpec)"
        for name in sorted(xv.list_kinds())
        if not any(e.figure == name for e in shown)
    ]
    problems += [
        f"the first example of the figure {name!r} must be called {name!r}"
        for name in sorted(xv.list_kinds())
        if any(e.figure == name for e in shown)
        and next(e for e in shown if e.figure == name).slug != name
    ]
    slugs = [e.slug for e in shown]
    problems += [f"two examples are called {s!r}" for s in sorted(set(slugs)) if slugs.count(s) > 1]
    problems += [
        f"no picture of the example {e.slug!r} ({FOLDER / (e.slug + '.png')})"
        for e in shown
        if not (FOLDER / f"{e.slug}.png").is_file()
        or (FOLDER / f"{e.slug}.png").stat().st_size == 0
    ]
    if not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != page():
        problems.append("docs/gallery/figures.md is missing or stale")
    return problems


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = check()
        for problem in problems:
            print(problem)
        print(
            "the gallery of the figures is up to date"
            if not problems
            else "run: python -m tools.galerie"
        )
        return 1 if problems else 0
    import matplotlib

    matplotlib.use("Agg")
    import pyxtpanel as xt

    panel = xt.xtset(gallery_panel(), "country", "year")
    for example in examples():
        print("drew", draw(example, panel))
    PAGE.write_text(page(), encoding="utf-8", newline="\n")
    print("wrote", PAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
