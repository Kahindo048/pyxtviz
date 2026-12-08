"""Time and weight guard of the interactive figures: each one on 100 000 units x 10 periods.

The figures are the calls of ``test_large_panels`` (the same panel of a million rows), drawn through
``xv.interactive`` instead.  Two things are bounded: the time to build the plotly figure and turn it
into JSON (what is sent to the browser), and the weight of that JSON.  The reference measures are in
the comments of ``LIMIT`` and ``MAX_MEGABYTES``; the limits are several times higher, because a
shared CI runner can be much slower than a laptop.  The guard is there to catch a figure that
becomes quadratic or sends a point per row, not to measure small differences.

What this cannot say is how fluid a page is in a browser: no browser is driven here.
"""

from __future__ import annotations

import time
import warnings

import pytest

pytest.importorskip("plotly")

import pyxtpanel as xt  # noqa: E402
import test_large_panels as large  # noqa: E402
from _panels import synthetic_panel  # noqa: E402

import pyxtviz as xv  # noqa: E402

#: Seconds to build one figure and turn it into JSON.  @LIMIT_NOTE@
LIMIT = 30.0

#: Megabytes of JSON of one figure.  @WEIGHT_NOTE@
MAX_MEGABYTES = 20.0


@pytest.fixture(scope="module")
def million_rows() -> xt.PanelData:
    return synthetic_panel(100_000, 10, drop=0.05, seed=5)


def test_the_guard_names_every_interactive_figure() -> None:
    assert sorted(large.CALLS) == sorted(xv.interactive.list_kinds())


@pytest.mark.slow
@pytest.mark.parametrize("figure", sorted(large.CALLS))
def test_each_interactive_figure_is_drawn_on_a_million_rows_in_time_and_weight(
    figure: str, million_rows: xt.PanelData, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(large, "xv", xv.interactive)  # the same calls, through the other engine
    assert million_rows.n_units == 100_000 and million_rows.n_obs > 900_000
    start = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # the automatic choice of variables warns
        fig = large.CALLS[figure](million_rows)
        text = fig.to_json()
    elapsed = time.perf_counter() - start
    assert elapsed < LIMIT, f"{figure} took {elapsed:.1f} s on a million rows (limit {LIMIT} s)"
    megabytes = len(text) / 1e6
    assert megabytes < MAX_MEGABYTES, f"{figure} weighs {megabytes:.1f} MB (limit {MAX_MEGABYTES})"
