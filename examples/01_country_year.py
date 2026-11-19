"""A simulated country-by-year panel: the eight figures, a theme, French, and your own axes.

Builds a panel of 30 "countries" over 1995-2014 (late entries, early exits, holes, a unit effect
and a staggered reform), declares it with ``pyxtpanel`` and draws the figures of ``pyxtviz``.

Run:  python examples/01_country_year.py [output_directory]     (default: ./pyxtviz_examples)
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pyxtpanel as xt

import pyxtviz as xv

matplotlib.use("Agg")  # write files, open no window


def simulated_panel(seed: int = 2024) -> xt.PanelData:
    """Return the declared panel: ``growth``, ``income``, ``regime`` and ``reform`` by country."""
    rng = np.random.default_rng(seed)
    rows = []
    for unit in range(1, 31):
        start, stop = int(rng.integers(0, 4)), 20 - int(rng.integers(0, 4))
        effect = rng.normal(scale=1.2)
        level = effect
        for step in range(start, stop):
            level = 0.7 * level + effect * 0.3 + rng.normal(scale=0.5)
            if 0 < step < stop - 1 and rng.random() < 0.08:
                continue  # a hole: the country is not observed that year
            income = effect + 0.4 * level + rng.normal(scale=0.4)
            rows.append((f"C{unit:02d}", 1995 + step, level, income))
    frame = pd.DataFrame(rows, columns=["country", "year", "growth", "income"])
    frame["regime"] = np.select(
        [frame["growth"] < -0.5, frame["growth"] < 0.5], [0.0, 1.0], default=2.0
    )
    adoption = {f"C{u:02d}": int(rng.integers(2000, 2009)) for u in range(1, 31)}
    frame["reform"] = (frame["year"] >= frame["country"].map(adoption)).astype(float)
    return xt.xtset(frame, "country", "year")


def main(out: Path) -> list[Path]:
    """Draw the figures into ``out`` and return the files written."""
    out.mkdir(parents=True, exist_ok=True)
    panel = simulated_panel()
    print(panel)
    written: list[Path] = []

    def save(figure: object, name: str) -> None:
        target = getattr(figure, "figure", figure)  # an Axes carries its figure
        written.extend(xv.save_figure(target, out / name))  # type: ignore[arg-type]

    # One line each: a finished figure, with sensible defaults.
    save(xv.lines(panel, "growth", highlight=["C03", "C17"]), "lines.png")
    save(xv.distribution(panel, "growth"), "distribution.png")
    save(xv.scatter(panel, "income", "growth"), "scatter.png")
    save(xv.attrition(panel), "attrition.png")
    save(xv.states(panel, "reform"), "states.png")  # one panel: returns an Axes

    # The look is a theme; the language is an option.
    with xv.theme("dark"):
        save(xv.lines(panel, "growth", sample=8), "lines_dark.png")
    save(xv.transition(panel, "regime", lang="fr"), "transition_fr.png")

    # Full control: draw into your own axes, then change anything afterwards.
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.4), layout="constrained")
    xv.states(panel, "reform", ax=left, legend=False, title="Who adopted the reform, and when")
    xv.participation(panel, ax=right, title="Who is observed")
    right.set_ylabel("")
    save(fig, "your_own_axes.png")
    plt.close(fig)

    # The numbers behind a figure are a function too.
    result = xv.data.attrition(panel)
    print(result.to_frame().head())
    return written


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("pyxtviz_examples")
    for path in main(folder):
        print("wrote", path)
