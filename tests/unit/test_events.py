"""The event of each unit and the relative time of each row: by hand, and against ``event_time``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from pyxtviz._errors import VizError
from pyxtviz.data._events import NEVER, find_events

NAN = np.nan


def staggered() -> xt.PanelData:
    """A treated in period 3, B in period 2 (and not after), C never; D has the event at 4.

    ``d`` is the 0/1 indicator; ``when`` holds the period of the event (missing for C).
    """
    rows = [
        ("A", 1, 0.0, 3.0),
        ("A", 2, 0.0, 3.0),
        ("A", 3, 1.0, 3.0),
        ("A", 4, 1.0, 3.0),
        ("B", 1, 0.0, 2.0),
        ("B", 2, 1.0, 2.0),
        ("B", 3, 0.0, 2.0),
        ("C", 1, 0.0, NAN),
        ("C", 2, 0.0, NAN),
        ("D", 2, 0.0, 4.0),
        ("D", 4, 1.0, 4.0),
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "when"]), "id", "t")


def events_of(panel: xt.PanelData, **how: str):  # type: ignore[no-untyped-def]
    arrays = panel.arrays([])
    return arrays, find_events(panel, arrays, **how)


def test_the_event_is_the_first_period_in_which_the_indicator_is_non_zero() -> None:
    _, found = events_of(staggered(), indicator="d")
    # calendar positions start at 0 for period 1: A 2, B 1, C never, D 3
    assert found.event.tolist() == [2, 1, NEVER, 3] and found.name == "d"
    assert found.treated.tolist() == [True, True, False, True] and found.n_treated == 3


def test_the_event_period_column_gives_the_same_events() -> None:
    _, by_period = events_of(staggered(), event_period="when")
    assert by_period.event.tolist() == [2, 1, NEVER, 3]


def test_the_relative_time_is_the_distance_to_the_event_in_calendar_steps() -> None:
    arrays, found = events_of(staggered(), indicator="d")
    relative = found.relative(arrays)
    # rows sorted by unit then time: A 1-4, B 1-3, C 1-2, D 2, 4
    assert relative[:4].tolist() == [-2, -1, 0, 1] and relative[4:7].tolist() == [-1, 0, 1]
    assert np.isnan(relative[7:9]).all() and relative[9:].tolist() == [-2, 0]  # D: 2 and 4 vs 4


@pytest.mark.parametrize("how", ["indicator", "event_period"])
def test_the_numbers_are_those_of_event_time_of_pyxtpanel(how: str) -> None:
    panel = staggered()
    name = "d" if how == "indicator" else "when"
    arrays, found = events_of(panel, **{how: name})
    theirs = panel.event_time(**{how: name})  # type: ignore[arg-type]
    relative = found.relative(arrays)
    treated = found.treated
    table = theirs.by_unit
    assert treated.tolist() == table["treated"].tolist()
    expected_event = table["event"].to_numpy()
    assert (found.event[treated] + 1).tolist() == (expected_event[treated]).astype(int).tolist()
    # the coverage by relative time: how many treated units are observed at each distance
    steps, counts = np.unique(relative[~np.isnan(relative)], return_counts=True)
    assert steps.astype(int).tolist() == theirs.coverage.index.tolist()
    assert counts.tolist() == theirs.coverage["units"].tolist()
    assert (theirs.n_treated, theirs.n_never) == (found.n_treated, len(treated) - found.n_treated)


def test_the_gallery_panel_has_the_events_of_pyxtpanel() -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    arrays, found = events_of(panel, indicator="reform")
    theirs = panel.event_time(indicator="reform")
    assert found.n_treated == theirs.n_treated
    steps, counts = np.unique(
        found.relative(arrays)[~np.isnan(found.relative(arrays))], return_counts=True
    )
    assert counts.tolist() == theirs.coverage["units"].tolist()
    assert steps[0] == theirs.coverage.index[0]


def test_exactly_one_way_of_defining_the_event_and_the_period_must_be_constant() -> None:
    panel = staggered()
    arrays = panel.arrays([])
    for both in ({}, {"indicator": "d", "event_period": "when"}):
        with pytest.raises(VizError, match="exactly one of indicator= and event_period="):
            find_events(panel, arrays, **both)
    rows = [("A", 1, 2.0), ("A", 2, 3.0), ("B", 1, NAN)]
    varying = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "when"]), "id", "t")
    with pytest.raises(VizError, match="takes several values within the unit 'A'"):
        find_events(varying, varying.arrays([]), event_period="when")


def test_no_event_at_all_is_an_error_that_names_the_column() -> None:
    rows = [("A", 1, 0.0), ("A", 2, 0.0), ("B", 1, NAN)]
    never = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d"]), "id", "t")
    with pytest.raises(VizError, match="no unit has an event: 'd' is never non-zero"):
        find_events(never, never.arrays([]), indicator="d")
