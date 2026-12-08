# Interactive figures

Every figure of `pyxtviz` also exists as an **interactive figure** drawn with
[plotly](https://plotly.com/python/): the same question, the same name, the same arguments, and what a
screen adds: zoom, the value of a point under the mouse, a legend whose entries switch on and off. What
comes back is a plain `plotly.graph_objects.Figure`, to show in a notebook, to save as a web page, or to
change afterwards.

Every block of Python in this document is run by the test suite
(`tests/integration/test_interactive_documentation.py`), in order, in one namespace that starts with `xt`
(`pyxtpanel`), `xv` (`pyxtviz`), `frame` (a simulated table) and `panel` (that table declared: 30
countries over 1995-2014 with late entries, early exits and holes), the same as in
[documentation.md](documentation.md).

Contents: [Install](#install) · [A first figure](#a-first-figure) ·
[What differs from the matplotlib figure](#what-differs-from-the-matplotlib-figure) ·
[Look and language](#look-and-language) · [Saving and showing](#saving-and-showing) ·
[Finding a figure](#finding-a-figure) · [The numbers behind a figure](#the-numbers-behind-a-figure) ·
[Big panels](#big-panels) · [What is checked, and what is not](#what-is-checked-and-what-is-not)

## Install

plotly is an optional extra, so that the package stays light for those who only want matplotlib:

```text
pip install "pyxtviz[interactive]"
```

It needs plotly 5.15 or later. `import pyxtviz` never imports plotly; neither does
`import pyxtviz.interactive`: plotly is imported when the first interactive figure is drawn, and
without it you get an `ImportError` at that moment, not at import.

## A first figure

An interactive figure is called through the namespace `xv.interactive`, with the arguments of the
matplotlib figure of the same name:

```python
fig = xv.interactive.lines(panel, "growth", highlight=["C03", "C17"])
type(fig).__name__, len(fig.data) > 1
```

```python
fig.update_layout(xaxis_title="Year")  # a plotly Figure: change anything afterwards
fig.layout.xaxis.title.text
```

In a notebook the last expression of a cell shows the figure; in a script, `fig.show()` opens it in the
browser. There are 86 interactive figures, one for each figure of the catalogue:

```python
assert xv.interactive.list_kinds() == xv.list_kinds()
len(xv.interactive.list_kinds())
```

## What differs from the matplotlib figure

The arguments are those of the matplotlib figure (`help(xv.interactive.lines)` lists them), with these
differences, which all come from the screen:

* **No `ax`, no `figsize`.** A plotly figure has no axes to draw into and is sized in pixels:
  `width=` and `height=` replace `figsize=`. Left out, the size comes from the theme, and for a
  figure with one row per unit the height grows with the number of rows.
* **A `go.Figure` always comes back**, whether the matplotlib figure returns an `Axes` or a `Figure`:
  the *level* of the figure (`xv.kind_info(...).level`) does not apply here.
* **A call that is wrong says so in the same words**: an argument the figure does not take, for
  instance `ax=` or `figsize=`, raises the error of the figure (a `pyxtpanel.SpecificationError`)
  that lists the arguments it does take.

```python
fig = xv.interactive.states(panel, "reform", width=900, height=500)
fig.layout.width, fig.layout.height
```

```python
try:
    xv.interactive.lines(panel, "growth", figsize=(6, 4))
except xt.SpecificationError as error:
    refused = "figsize" in str(error)
refused
```

What the screen adds is figure by figure; on `lines`, for instance, the name of a unit and its value
appear when the mouse is over its line. A figure that draws many lines joins them in as few traces as
it can, so that it stays fluid (see [Big panels](#big-panels)).

## Look and language

The options of the group `style` are the same as the matplotlib figure's, and mean the same:

```python
fig = xv.interactive.distribution(panel, "growth", lang="fr", theme="dark", palette="okabe_ito")
fig = xv.interactive.lines(panel, "growth", title="Growth by country", legend=False)
fig.layout.showlegend
```

`xv.set_theme(...)` and `with xv.theme(...):` apply to the interactive figures too, so one choice of
look serves both engines:

```python
with xv.theme("slides"):
    fig = xv.interactive.lines(panel, "growth")
```

The ten themes and the four palettes are those of
[documentation.md](documentation.md#2-looks-and-languages). French puts the decimal comma in the
numbers of the axes and of the hover. A theme that draws its areas with hatches (`mono` and
`accessible`) keeps them: a filled area takes a plotly fill pattern.

## Saving and showing

A plotly figure saves as a web page that keeps the zoom and the hover, and needs nothing but a
browser:

```python
import tempfile
from pathlib import Path

folder = Path(tempfile.mkdtemp())
fig = xv.interactive.lines(panel, "growth")
fig.write_html(folder / "growth.html")  # one file, plotly.js included
fig.write_html(folder / "growth_cdn.html", include_plotlyjs="cdn")  # smaller, needs the network
sorted(path.name for path in folder.iterdir())
```

`xv.save_figure` is the matplotlib saver: given a plotly figure it fails (it asks the figure for its
size in inches). A still image of a plotly
figure (`fig.write_image("growth.png")`) is plotly's own feature and needs its `kaleido` package, which
`pyxtviz[interactive]` does not install; the figures here have not been written as images by the test
suite. If a still picture is what you want, the matplotlib figure of the same name is the one that
`xv.save_figure` writes as PNG, PDF or SVG.

## Finding a figure

```python
xv.interactive.list_kinds()  # the figures that have an interactive version
xv.interactive.list_kinds("events")  # those of one family
fig = xv.interactive.plot(panel, "heatmap_unit_time", variable="growth")  # by name
```

`xv.interactive.plot(panel, name, **options)` is the call by name, as `xv.plot` is for matplotlib. The
entry point that `pyxtpanel` uses, `panel.plot("lines")`, keeps drawing the matplotlib figure.

## The numbers behind a figure

An interactive figure is drawn from the **same computation** as the matplotlib one, `pyxtviz.data.<name>`;
only the drawing is written again for plotly. So the numbers are those of
[section 4 of the documentation](documentation.md#4-the-numbers-behind-a-figure):

```python
from pyxtviz import data

result = data.attrition(panel)
result.to_frame().head()
```

and the same call with the same options gives the same numbers whichever engine draws them: the choice
of the engine never changes what is computed, the sample of units, or the order of the rows.

## Big panels

Four things keep a figure light: a figure that draws units draws the same sample of them as the
matplotlib figure (`sample=`, `seed=`); the many grey lines of such a figure are joined in one trace;
a cloud of 20 000 points or more is drawn by the graphics card (WebGL) instead of as vectors; and a
cloud of more than 100 000 points is drawn from a sample of 100 000 of them (the same at every call,
with the smallest and largest values), which the panel says. This last one is a difference with the
matplotlib figure, which draws every point; the lines, means and counts use every point in both. A map
of a large grid is summarised in blocks of neighbouring rows and columns.

The test suite builds each of the 86 interactive figures on a panel of a million rows, and bounds the
time it takes and the size of what is sent to the browser (under 20 MB;
`tests/integration/test_interactive_large_panels.py` gives the measures). How fluid the page is in the
browser on such a panel is not measured.

## What is checked, and what is not

* **Checked**: for each of the 86 figures a test counts the traces, reads the axes, the titles and the
  hover, and compares the numbers drawn with those of the computation; a contract test draws every figure
  on a simulated panel, in English and in French, and under each of the ten themes, and checks that the
  figure is valid JSON. Pixels are never compared.
* **Imports**: a contract keeps plotly out of everything but the interactive engine, and matplotlib out
  of the engine's drawing.
* **Not checked**: how a figure looks. The tests read the structure of the plotly figure; no image of it
  is made. Open the figures you rely on, and report what looks wrong.
