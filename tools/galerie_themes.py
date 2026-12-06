"""Gallery of the themes: one picture of each theme and the page that shows them.

    python -m tools.galerie_themes            # draw docs/gallery/themes/<theme>.png and the page
    python -m tools.galerie_themes --check    # exit 1 if a picture is missing or the page is stale

Every theme draws the same chart (six synthetic trajectories, a legend, a title, labelled axes),
so the themes can be compared.  The data are random numbers with a fixed seed, not a real panel.
The pictures of ``paper`` and ``mono`` depend on the machine: they use Latin Modern Roman when TeX
provides it (see ``pyxtviz.style.fonts``), the default font otherwise.  The page does not change
with the machine, so ``--check`` compares the page and looks only for the presence of the pictures.
"""

import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")

import pyxtviz as xv  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402
from pyxtviz.style.canvas import open_canvas  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs" / "gallery" / "themes"
PAGE = ROOT / "docs" / "gallery" / "themes.md"
DPI = 100


def draw(name: str) -> Path:
    """Draw the sample chart with the theme ``name`` and return the file written."""
    rng = np.random.default_rng(2026)
    years = np.arange(2000, 2012)
    with open_canvas(
        "gallery", level="axes", theme=name, title=f"Six trajectories ({name})"
    ) as canvas:
        assert canvas.ax is not None
        for unit in range(6):
            canvas.ax.plot(
                years, np.cumsum(rng.normal(size=years.size)) + unit, label=f"unit {unit}"
            )
        canvas.ax.set_xlabel("year")
        canvas.ax.set_ylabel("index")
        canvas.ax.legend(loc="upper left", ncol=2)
    FOLDER.mkdir(parents=True, exist_ok=True)
    (written,) = xv.save_figure(canvas.fig, FOLDER / f"{name}.png", dpi=DPI)
    return written


def page() -> str:
    """Return the text of the gallery page (it depends on the themes only)."""
    lines = [
        "# Gallery of the themes",
        "",
        "Each theme draws the same chart: six synthetic trajectories (random numbers with a fixed seed),",
        "a legend, a title and labelled axes. Choose one for all the figures with",
        '`xv.set_theme("slides")`, for a block with `with xv.theme("dark"):`, or for one figure with',
        '`theme="mono"`. `xv.list_themes()` lists the names.',
        "",
        "The pictures of `paper` and `mono` use Latin Modern Roman when TeX provides it on the machine",
        "that drew them, and the default font otherwise. Regenerate them with",
        "`python -m tools.galerie_themes`.",
        "",
    ]
    for name in xv.list_themes():
        theme = get_theme(name)
        facts = [
            f"{theme.width:g} x {theme.panel_height:g} in",
            f"text {theme.rc.get('font.size', 10):g} pt",
            "line styles and markers as well as colours" if theme.redundant else "colours only",
            f"background {theme.background}",
        ]
        lines += [
            f"## {name}",
            "",
            f"{theme.summary} ({'; '.join(facts)}.)",
            "",
            f"![The theme {name}](themes/{name}.png)",
            "",
        ]
    return "\n".join(lines)


def check() -> list[str]:
    """Return what is wrong with the gallery: missing pictures, a stale page."""
    problems = [
        f"no picture of the theme {name!r} ({FOLDER / (name + '.png')})"
        for name in xv.list_themes()
        if not (FOLDER / f"{name}.png").is_file() or (FOLDER / f"{name}.png").stat().st_size == 0
    ]
    if not PAGE.is_file() or PAGE.read_text(encoding="utf-8") != page():
        problems.append("docs/gallery/themes.md is missing or stale")
    return problems


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = check()
        for problem in problems:
            print(problem)
        print(
            "the gallery of the themes is up to date"
            if not problems
            else "run: python -m tools.galerie_themes"
        )
        return 1 if problems else 0
    for name in xv.list_themes():
        print("drew", draw(name))
    PAGE.write_text(page(), encoding="utf-8", newline="\n")
    print("wrote", PAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
