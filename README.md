# pyxtviz

**Panel-data visualisation for Python: from a declared panel to a finished figure in one line, with full control of the result.**

![Trajectories of a sample of countries, two highlighted, and the mean by year](https://raw.githubusercontent.com/Kahindo048/pyxtviz/main/docs/gallery/figures/lines.png)

```python
xv.lines(panel, "growth", highlight=["C03", "C17"])
```

A sample of the units, two of them named, and the mean by year: one line.

> **Status: 0.0.2, on PyPI.** It has the 86 figures of the catalogue, in matplotlib and in plotly, tested;
> the API may change before 1.0. Which question, which figure: [docs/guide.md](docs/guide.md).

**Website:** <https://kahindo048.github.io/pyxtviz/> (gallery, user guide, API reference).

`pyxtviz` is the visualisation companion of [`pyxtpanel`](https://github.com/Kahindo048/pyxtpanel), the
foundation for panel-data management and tests. It aims at **50 to 100 useful graphics** for panel data
(86 are planned), each one answering a question that a panel analyst really asks.

## A first figure

```python
import pyxtpanel as xt
import pyxtviz as xv

panel = xt.xtset(frame, "country", "year")  # a declared panel, as in pyxtpanel

xv.lines(panel, "growth")  # trajectories of a sample of units, and the mean
xv.distribution(panel, "growth")  # spread between units and within units
xv.scatter(panel, "income", "growth")  # between and within relations
xv.states(panel, "reform")  # who is in which state, when (returns an Axes)
xv.attrition(panel)  # entries, exits and survival of the units

xv.list_kinds()  # the figures that exist
xv.set_theme("slides")  # the look of every figure from now on
xv.lines(panel, "growth", lang="fr", theme="dark")  # one figure in French, on a dark page
xv.states(panel, "reform", ax=my_axes)  # draw inside your own axes
xv.data.attrition(panel).to_frame()  # the numbers behind a figure
```

* **One line for a finished figure**: sensible defaults (variables, sample of units, labels, language).
  Leave the variable out and a numeric one that changes over time is chosen, with a warning.
* **Full control**: every function returns matplotlib objects (an `Axes` for a figure of one panel, a
  `Figure` otherwise); change anything afterwards, or draw into your own axes with `ax=`.
* **Ten themes** (`xv.list_themes()`), four palettes checked for colour-blind readers, English and French
  (decimal comma included). See [the gallery of themes](docs/gallery/themes.md).
* **What seaborn does not do for panels**: between and within decompositions, one line per unit,
  unit-by-period maps, balance and gaps, treatment roll-out and event windows, panel diagnostics
  (cross-sectional dependence, unit roots by unit, residual normality).
* **Light and checked**: figures are computed by tested functions (`pyxtviz.data`), compared with
  `pyxtpanel`, pandas and hand-computed panels; nothing is left in matplotlib's global settings.

* **Interactive versions** (plotly, extra `pyxtviz[interactive]`): every figure also exists as
  `xv.interactive.<figure>(...)`, with the same arguments, for zoom, hover and a web page you can save:
  [docs/interactive.md](docs/interactive.md).

All the figures, with the code that draws them: [docs/gallery/figures.md](docs/gallery/figures.md).
Which question, which figure: [docs/guide.md](docs/guide.md). The documentation, with examples that
are run by the tests: [docs/documentation.md](docs/documentation.md).
Runnable scripts: [examples/](examples/).

## Install

Python 3.10 or later:

```text
pip install pyxtviz                  # also installs pyxtpanel, numpy, pandas, scipy and matplotlib
pip install "pyxtviz[interactive]"   # the same, plus plotly for xv.interactive
```

## Learn more

* [docs/documentation.md](docs/documentation.md): options, themes, saving, one chapter per family.
* [docs/guide.md](docs/guide.md): which question, which figure.
* [docs/interactive.md](docs/interactive.md): the interactive (plotly) figures.
* [CONTRIBUTING.md](CONTRIBUTING.md): how to add a figure (`python -m tools.nouveau`).

## Licence

MIT, see [LICENSE](LICENSE); credits in [NOTICE.md](NOTICE.md).
