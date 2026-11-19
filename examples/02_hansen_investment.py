"""A real balanced panel: the firm investment data of Hansen (1999), 565 firms, 1973 to 1987.

The data are not part of this repository.  They are the file ``hansen_1999_invest.dta`` that
``pyxtpanel`` keeps in its ``examples/data`` folder (Hansen, B. E. (1999), Threshold effects in
non-dynamic panels, Journal of Econometrics 93(2); see the ``NOTICE.md`` of ``pyxtpanel``).  This
example looks for it in, in this order: the path in the environment variable ``PYXTVIZ_HANSEN``;
the folder of ``pyxtpanel`` next to this one.  Without the file it says so and stops, which is not
an error.

Run:  python examples/02_hansen_investment.py [output_directory]     (default: ./pyxtviz_examples)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
import pyxtpanel as xt

import pyxtviz as xv

matplotlib.use("Agg")  # write files, open no window

NAME = "hansen_1999_invest.dta"


def find_data() -> Path | None:
    """Return the path of the data file, or ``None`` if it cannot be found."""
    candidates = []
    if os.environ.get("PYXTVIZ_HANSEN"):
        candidates.append(Path(os.environ["PYXTVIZ_HANSEN"]))
    here = Path(__file__).resolve().parent
    candidates.append(here.parents[1] / "pyxt" / "pyxtpanel" / "examples" / "data" / NAME)
    candidates.append(here.parent.parent / "pyxtpanel" / "examples" / "data" / NAME)
    return next((path for path in candidates if path.is_file()), None)


def main(out: Path, data: Path | None = None) -> list[Path]:
    """Draw the figures of the Hansen panel into ``out`` and return the files written."""
    data = data or find_data()
    if data is None:
        print(f"{NAME} not found: set PYXTVIZ_HANSEN to its path (see the top of this file).")
        return []
    out.mkdir(parents=True, exist_ok=True)
    panel = xt.xtset(xt.read_stata(data), "firm", "year")
    print(panel)
    written: list[Path] = []

    def save(figure: object, name: str) -> None:
        target = getattr(figure, "figure", figure)
        written.extend(xv.save_figure(target, out / name))  # type: ignore[arg-type]

    # 565 firms: the figure draws a reproducible sample of 12 and says so under the title.
    save(xv.lines(panel, "invest", highlight=[1, 2]), "hansen_lines.png")
    # Where does the variation live: between firms, or within a firm?
    save(xv.distribution(panel, "invest"), "hansen_distribution.png")
    save(xv.scatter(panel, "tobin_q", "invest"), "hansen_scatter.png")
    return written


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("pyxtviz_examples")
    for path in main(folder):
        print("wrote", path)
