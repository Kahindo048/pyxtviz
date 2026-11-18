# pyxtviz

**Panel-data visualisation for Python: from a declared panel to a finished figure in one line, with full control of the result.**

> **Status: skeleton (0.0.1). No figure is available yet.** The design and the plan are written; the first
> release (0.1.0) will bring the registry, the common options and the eight figures that `pyxtpanel` has
> today. See [PLAN.md](PLAN.md) and [CATALOGUE.md](CATALOGUE.md).

`pyxtviz` is the visualisation companion of [`pyxtpanel`](https://github.com/Kahindo048/pyxtpanel), the
foundation for panel-data management and tests. It aims at **50 to 100 useful graphics** for panel data
(86 are planned), each one answering a question that a panel analyst really asks:

```python
# what the package is built for (not available yet)
import pyxtviz as xv

xv.pairplot(panel, ["gdp", "invest", "lex"])  # overall, between and within, in one line
ax = xv.spaghetti(panel, "gdp", highlight=["FR", "DE"])  # every unit, a few highlighted
xv.small_multiples(panel, "gdp", units=12, ax=my_axes)  # draw inside your own axes
```

* **One line for a finished figure**: sensible defaults (variables, sample of units, labels, language).
* **Full control**: every function returns matplotlib objects (`Axes` or `Figure`) and accepts `ax=`;
  change anything afterwards, or draw into your own figure.
* **What seaborn does not do for panels**: between and within decompositions, one line per unit,
  unit-by-period maps, event studies, balance and gaps, diagnostics of panel tests.
* **Light and checked**: figures are computed by tested functions (`pyxtviz.data`); English and French.

## Install

```text
pip install pyxtviz        # also installs pyxtpanel, numpy, pandas, scipy and matplotlib
```

Python 3.10 or later.

## Learn more

* [PLAN.md](PLAN.md): the work plan (blocks A to L) and its progress table.
* [CATALOGUE.md](CATALOGUE.md): the 86 planned figures, with the question each one answers.
* [ARCHITECTURE.md](ARCHITECTURE.md): how the package is built.
* [CONTEXTE.md](CONTEXTE.md): why the package exists and how the project is run.

## Licence

MIT, see [LICENSE](LICENSE); credits in [NOTICE.md](NOTICE.md).
