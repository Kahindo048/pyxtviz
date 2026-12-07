"""The interactive figures (plotly): the same figures, as web pages to zoom into.

Uses the simulated country-by-year panel of ``01_country_year.py`` and writes one web page per
figure (each one a single file, plotly.js included, that opens in any browser and needs nothing
else).

Needs the extra ``interactive``:  pip install "pyxtviz[interactive]"

Run:  python examples/03_interactive.py [output_directory]     (default: ./pyxtviz_examples)
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pyxtviz as xv


def simulated_panel() -> object:
    """Return the panel of ``01_country_year.py`` (a script, not a package: loaded by its path)."""
    path = Path(__file__).with_name("01_country_year.py")
    spec = importlib.util.spec_from_file_location("country_year_example", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.simulated_panel()


def main(out: Path) -> list[Path]:
    """Write the pages into ``out`` and return the files written (none if plotly is missing)."""
    try:
        import plotly  # noqa: F401
    except ImportError:
        print('plotly is not installed: pip install "pyxtviz[interactive]"')
        return []
    out.mkdir(parents=True, exist_ok=True)
    panel = simulated_panel()
    written: list[Path] = []

    def save(figure: object, name: str) -> None:
        target = out / name
        figure.write_html(target)  # type: ignore[attr-defined]
        written.append(target)

    # The same call as the matplotlib figure, under xv.interactive; a plotly Figure comes back.
    save(xv.interactive.lines(panel, "growth", highlight=["C03", "C17"]), "lines.html")
    save(xv.interactive.states(panel, "reform", width=900, height=700), "states.html")
    save(xv.interactive.scatter(panel, "income", "growth"), "scatter.html")

    # The look is a theme, the language an option: the same as for the matplotlib figures.
    save(
        xv.interactive.distribution(panel, "growth", lang="fr", theme="dark"),
        "distribution_fr_dark.html",
    )

    # A figure by its name, and the numbers behind it, which are the same for both engines.
    save(xv.interactive.plot(panel, "heatmap_unit_time", variable="growth"), "heatmap.html")
    print(xv.data.attrition(panel).to_frame().head())
    return written


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("pyxtviz_examples")
    for path in main(folder):
        print("wrote", path)
