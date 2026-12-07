# Examples

Scripts that run as they are (each writes its pictures into a folder given on the command line,
`./pyxtviz_examples` by default, and opens no window). They are run by the test suite
(`tests/integration/test_examples.py`), so they cannot drift from the package.

| Script | What it shows |
|---|---|
| [`01_country_year.py`](01_country_year.py) | A simulated country-by-year panel: the figures, a theme, French, your own axes, and the numbers behind a figure. |
| [`02_hansen_investment.py`](02_hansen_investment.py) | A real balanced panel, the firm investment data of Hansen (1999). The data file is not in this repository: the script looks for the one that `pyxtpanel` keeps in its `examples/data` folder, or for the path in `PYXTVIZ_HANSEN`, and says so when it finds none. |
| [`03_interactive.py`](03_interactive.py) | The interactive figures (plotly, extra `pyxtviz[interactive]`): the same panel, written as web pages to zoom into, with a theme and French. |

```text
python examples/01_country_year.py
```
