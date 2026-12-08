# Contributing

The figures and what each one answers are listed in [docs/guide.md](docs/guide.md); the options and the themes in [docs/documentation.md](docs/documentation.md).

## Set up

```bash
py -3.12 -m venv .venv && .venv\Scripts\activate
pip install -e ".[dev]"
pre-commit install
```

To work against the development version of the foundation, install it from its folder (`pip install -e ../pyxt/pyxtpanel`) after the project install.

## Workflow (decided 18/11/2026)

**All the code is written on a branch**, never on `main`:

1. `git switch -c dev/0.0.1` (one branch per planned version, or per item of the plan);
2. commit on the branch, push, open a **pull request**: the CI runs (12 jobs);
3. merge into `main` only when every check is green;
4. a release is a tag on `main`: see [docs/RELEASING.md](docs/RELEASING.md).

## Before every commit

```bash
ruff check . && ruff format .
mypy
lint-imports
pytest
```

## Adding a figure (one file, no existing file modified)

A figure is a function of the panel with its computation, its drawing, its tests and a gallery example; the generator writes all of them:

```bash
python -m tools.nouveau graphique NAME --famille F [--niveau axes|figure] [--sans-interactive]
python -m tools.galerie            # draw the picture of the new figure
```

The generator creates the module in `kinds/<family>/` (with its `VizSpec`, which also declares the gallery example), its computation function in `data/` and two tests (computation against an independent result, and what is drawn). It also writes the interactive (plotly) version in `interactive/<family>/` and its structure test (`--sans-interactive` leaves them out, but every figure must have an interactive version: `xv.interactive.list_kinds()` equals `xv.list_kinds()`, and a contract test fails otherwise). It never changes or overwrites an existing file. What it writes already works (it draws the mean of a variable by period): replace the computation and the drawing, write the question and the summary (the generator marks them `TODO`, and a contract test refuses a figure that keeps one, in either engine), and complete the tests. A figure is accepted when: its computation is tested against `pyxtpanel`, pandas or Stata where an equivalent exists; its drawing is checked by structure (elements drawn, labels, limits); it works with `ax=`, in French and in English, and on a large panel; its interactive version draws the same numbers as the computation (`tests/structure/test_interactive_<name>.py`).

## Website

```bash
pip install -e ".[docs]"
python -m tools.website --serve    # build, then read it on http://127.0.0.1:8000
```

The site (<https://kahindo048.github.io/pyxtviz/>) is generated: the gallery from the registry of the figures and `docs/gallery/`, the guide from `docs/documentation.md` and `docs/interactive.md`, the API reference from the package. Only the pages of `docs/website/` are written for it. `.github/workflows/docs.yml` builds it on every pull request and publishes it when `main` changes; a Sphinx warning fails the build.

## Rules in one screen

1. **One line for a finished figure, full control afterwards**: sensible defaults, the same option names everywhere, matplotlib objects returned.
2. **Layers import downward only**, and sibling figures do not import each other (`lint-imports`).
3. **Computation never imports matplotlib** (`data/` is pure numpy and pandas).
4. **Only the public API of `pyxtpanel`** is used; what is missing is added there (plan block B), not worked around here.
5. **Nothing leaks into matplotlib's global settings**: themes are applied in a context.
6. **Randomness** only through an explicit `numpy.random.Generator` or a `seed` option.
7. **Errors** derive from `PyxtpanelError`; no `print` outside the explicit rendering.
8. **Messages and labels** exist in French and English.
9. Commits follow the conventional format: `feat:`, `fix:`, `perf:`, `test:`, `docs:`, `refactor:`, `chore:`.
