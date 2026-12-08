---
html_theme.sidebar_secondary.remove: true
---

# pyxtviz

:::{div} hero

**Panel-data figures in Python: one line, then full control.**

{{n_figures}} figures for panel data, each in matplotlib and in plotly.

```{button-ref} gallery/index
:ref-type: doc
:color: primary

See the gallery
```

```{button-ref} getting-started
:ref-type: doc
:color: primary
:outline:

Get started
```

:::

{{teaser}}

## Features

::::{grid} 1 2 3 3
:gutter: 3

:::{grid-item-card} One line, a finished figure
Sensible defaults for variables, sample of units, labels and language.
:::

:::{grid-item-card} Plain matplotlib back
Every function returns an `Axes` or a `Figure`. Change anything, or draw into your own axes.
:::

:::{grid-item-card} Interactive too
The same {{n_figures}} figures with plotly: `xv.interactive`, for zoom, hover and web pages.
:::

:::{grid-item-card} Made for panels
Between and within, one line per unit, unit-by-period maps, balance and gaps, event windows.
:::

:::{grid-item-card} {{n_themes}} themes
With palettes checked for colour-blind readers, in English or French.
:::

:::{grid-item-card} The numbers too
`xv.data` returns what each figure draws, computed by tested functions.
:::

::::

## Install

```text
pip install pyxtviz                    # with pyxtpanel, numpy, pandas, scipy and matplotlib
pip install "pyxtviz[interactive]"     # adds plotly for xv.interactive
```

Python 3.10 or later. The package is in alpha (0.x): the API may change until 1.0.

## A first figure

<!-- run -->
```python
import numpy as np
import pandas as pd
import pyxtpanel as xt
import pyxtviz as xv

rng = np.random.default_rng(1)
countries = np.repeat([f"C{i:02d}" for i in range(20)], 15)
frame = pd.DataFrame({"country": countries, "year": np.tile(np.arange(2000, 2015), 20)})
frame["growth"] = rng.normal(size=300) * 0.4 + np.repeat(rng.normal(size=20), 15)

panel = xt.xtset(frame, "country", "year")  # a declared panel
fig = xv.lines(panel, "growth", highlight=["C03", "C17"])
```

{{first_figure}}

## The same, interactive

Move the mouse over the lines, zoom, click the legend:

<!-- run -->
```python
xv.interactive.lines(panel, "growth", highlight=["C03", "C17"])
```

{{interactive_figure}}

## The family

`pyxtviz` draws; [`pyxtpanel`](https://kahindo048.github.io/pyxtpanel/) declares, describes and
tests the panel. See the [ecosystem](ecosystem.md).

## Cite

```bibtex
{{bibtex}}
```

```{toctree}
:hidden:

Getting started <getting-started>
Gallery <gallery/index>
Which figure? <which-figure>
User guide <guide/index>
API reference <reference/index>
Examples <examples/index>
Changelog <changelog>
Ecosystem <ecosystem>
```
