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

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402

#: Seconds to build one figure and turn it into JSON.  Measured on a laptop on 08/12/2026: 83 of
#: the 86 under 6 s; the slowest, ``equations_usable`` (19 s) and ``instrument_count`` (12 s), spend
#: it computing.  ``hexbin_big`` took 354 s while it added its hexagons one at a time (now 1 s).
LIMIT = 90.0

#: Megabytes of JSON of one figure.  Measured the same day: 79 of the 86 under 1 MB, the heaviest
#: 16.4 MB (``states``, plotly 7.2) and 14.2 MB (``pairplot``, plotly 5.15).  The clouds weigh 3 to
#: 8 MB since they are sampled above 100 000 points; they weighed 26 to 44 MB with every point.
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
