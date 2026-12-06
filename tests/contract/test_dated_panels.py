"""Every figure is drawn on a panel of dates, and its time axis is a real date axis.

Found with ``period_summary`` (19/11/2026): a ``datetime64`` cast to ``float`` gives nanoseconds,
which matplotlib reads as days, so the figure of a monthly panel had an axis running to the year
10^12.  Whatever the figure, a time axis that is labelled as dates must span the dates of the
panel.
"""

from __future__ import annotations

import io
import warnings

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.dates import DateFormatter, date2num

import pyxtviz as xv
from _panels import synthetic_panel

matplotlib.use("Agg")


def dated_panel() -> xt.PanelData:
    """The panel of the tests, with its years turned into 12 months of 2010."""
    frame = synthetic_panel(24, 12, drop=0.05, seed=2).frame.copy()
    months = pd.date_range("2000-01-01", periods=12, freq="MS")
    frame["month"] = months[(frame["year"] - 2000).to_numpy()]
    frame = frame.drop(columns="year")
    return xt.xtset(frame, "country", "month")


PANEL = dated_panel()
LOW, HIGH = date2num(np.datetime64("2000-01-01")), date2num(np.datetime64("2002-01-01"))


@pytest.mark.parametrize("figure", xv.list_kinds())
def test_the_time_axis_of_a_dated_panel_spans_its_dates(figure: str) -> None:
    first = xv.kind_info(figure).gallery[0]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = getattr(xv, figure)(PANEL, *first.args, **dict(first.kwargs))
        target = getattr(result, "figure", result)
        target.savefig(io.BytesIO(), format="png", dpi=50)
    for ax in target.axes:
        if isinstance(ax.xaxis.get_major_formatter(), DateFormatter):
            left, right = ax.get_xlim()
            assert LOW - 400 < left < right < HIGH + 400, (
                f"{figure}: the dates of the axis run from {left} to {right} (days)"
            )
