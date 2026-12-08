"""Every interactive figure is drawn on a panel of dates, and its time axis spans those dates.

A ``datetime64[ns]`` turned into a list gives nanoseconds, which a plotly axis would read as
milliseconds: the figure of a monthly panel would run to the year 1970.  Whatever the figure, an
abscissa that is a date must lie within the dates of the panel.
"""

from __future__ import annotations

import datetime
import inspect
import re
import warnings

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("plotly")

import pyxtpanel as xt  # noqa: E402

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.interactive._spec import load_interactive  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::pyxtviz._errors.VizWarning")

LOW, HIGH = np.datetime64("1999-12-01"), np.datetime64("2002-03-01")


def dated_panel() -> xt.PanelData:
    """The panel of the tests, with its years turned into 12 months of 2000."""
    frame = synthetic_panel(24, 12, drop=0.05, seed=2).frame.copy()
    months = pd.date_range("2000-01-01", periods=12, freq="MS")
    frame["month"] = months[(frame["year"] - 2000).to_numpy()]
    frame = frame.drop(columns="year")
    return xt.xtset(frame, "country", "month")


PANEL = dated_panel()


def _dates(values: object) -> np.ndarray | None:
    """Return the values as ``datetime64`` if they are dates, ``None`` if they are anything else."""
    array = np.asarray(values)
    if array.dtype.kind == "M":
        return array.astype("datetime64[ms]")
    if array.dtype == object:
        found = [v for v in array.tolist() if isinstance(v, datetime.datetime | np.datetime64)]
        return np.array(found, dtype="datetime64[ms]") if found else None
    return None


@pytest.mark.parametrize("figure", xv.interactive.list_kinds())
def test_the_dates_of_an_interactive_figure_are_those_of_the_panel(figure: str) -> None:
    first = xv.kind_info(figure).gallery[0]
    accepted = set(inspect.signature(load_interactive(figure)).parameters)
    kwargs = {k: v for k, v in first.kwargs.items() if k in accepted}
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        fig = getattr(xv.interactive, figure)(PANEL, *first.args, **kwargs)
    # anywhere in what is sent to the browser (a label, a line, the range of an axis): a date
    # written in nanoseconds is a number of 16 digits or more
    nanoseconds = re.findall(r"[:\[,]\s*(\d{16,})(?=[,\]}])", fig.to_json())
    assert not nanoseconds, f"{figure}: a date is written as the number {nanoseconds[0]}"
    for trace in fig.data:
        for axis in ("x", "base"):
            values = getattr(trace, axis, None)
            if values is None:
                continue
            dates = _dates(values)
            if dates is not None and dates.size:
                assert dates.min() > LOW and dates.max() < HIGH, (
                    f"{figure}: the dates of a trace run from {dates.min()} to {dates.max()}"
                )
            else:
                numbers = np.asarray(values)
                if numbers.dtype.kind in "iuf" and numbers.size:
                    # numbers that are not dates: positions, lags, counts, never nanoseconds
                    assert np.nanmax(np.abs(numbers.astype(float))) < 1e11, (
                        f"{figure}: an abscissa of {np.nanmax(numbers)} looks like nanoseconds"
                    )
