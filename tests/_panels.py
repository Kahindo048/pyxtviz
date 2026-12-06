"""Panels shared by the tests of the figures."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pyxtpanel as xt


def synthetic_panel(
    n_units: int, n_years: int, *, drop: float = 0.0, seed: int = 1
) -> xt.PanelData:
    """A simulated panel with the columns of the gallery panel (``growth``, ``income``...).

    The units are called ``C01``, ``C02``... so that the examples of the gallery (which name
    ``C03`` and ``C17``) run on it; ``regime`` takes three values and ``reform`` switches on once
    in each unit.  ``drop`` is the share of rows removed at random (holes, entries, exits).
    """
    rng = np.random.default_rng(seed)
    unit = np.repeat(np.arange(n_units), n_years)
    year = np.tile(np.arange(2000, 2000 + n_years), n_units)
    effect = rng.normal(scale=1.2, size=n_units)[unit]
    growth = 0.3 * effect + rng.normal(scale=0.7, size=unit.size)
    income = effect + 0.4 * growth + rng.normal(scale=0.4, size=unit.size)
    adopts = rng.integers(2000 + n_years // 3, 2000 + n_years, size=n_units)
    frame = pd.DataFrame(
        {
            "country": np.array([f"C{i + 1:02d}" for i in range(n_units)], dtype=object)[unit],
            "year": year,
            "growth": growth,
            "income": income,
            "regime": np.select([growth < -0.4, growth < 0.4], [0.0, 1.0], default=2.0),
            "reform": (year >= adopts[unit]).astype(float),
        }
    )
    # two variables with missing values, as in the gallery panel (a separate generator, so that
    # the columns above and the rows removed by ``drop`` do not change)
    later = np.random.default_rng(seed + 1000)
    frame["wage"] = (0.6 * frame["income"] + later.normal(scale=0.3, size=len(frame))).mask(
        later.random(len(frame)) < 0.04
    )
    frame["trade"] = (0.3 * frame["growth"] + later.normal(size=len(frame))).mask(
        later.random(len(frame)) < 0.05
    )
    frame["region"] = np.array(["North", "Centre", "South"])[unit % 3]  # constant within a unit
    # a positive level that grows over time (a GDP-like variable), for the figures that need one:
    # indices, shares, ranks; a function of the columns above, so nothing else changes
    frame["output"] = np.exp(2.0 + 0.25 * frame["income"] + 0.04 * (frame["year"] - 2000))
    if drop:
        frame = frame[rng.random(len(frame)) >= drop].reset_index(drop=True)
    return xt.xtset(frame, "country", "year")


def hand_panel() -> xt.PanelData:
    """Four units written by hand: ``d`` is a state (0 or 1, one value missing), ``x`` the period.

    A and C change state, B enters in period 2, D leaves after period 2, C has a missing value.
    """
    nan = np.nan
    rows = []
    for unit, periods, values in (
        ("A", [1, 2, 3, 4], [0, 0, 1, 1]),
        ("B", [2, 3, 4], [0, 0, 0]),
        ("C", [1, 2, 3, 4], [0, 0, nan, 1]),
        ("D", [1, 2], [0, 0]),
    ):
        rows += [(unit, t, v, float(t)) for t, v in zip(periods, values, strict=True)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "d", "x"]), "id", "t")


def gap_panel() -> xt.PanelData:
    """Six units over periods 1 to 6, one of each type of absence, written by hand.

    A is complete; B enters late (3-6); C exits early (1-4); D has a gap of two periods (1, 2, 5,
    6); E enters late and has a gap of one period (2, 3, 4, 6); F exits early and has a gap of one
    period (1, 2, 4, 5).  The variable ``x`` is the period.
    """
    present = {
        "A": [1, 2, 3, 4, 5, 6],
        "B": [3, 4, 5, 6],
        "C": [1, 2, 3, 4],
        "D": [1, 2, 5, 6],
        "E": [2, 3, 4, 6],
        "F": [1, 2, 4, 5],
    }
    rows = [(unit, t, float(t)) for unit, periods in present.items() for t in periods]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def unbalanced_panel() -> xt.PanelData:
    """14 units over 2000-2009 with random holes: ``x`` (unit effect + noise), ``z`` and ``d``.

    The same panel as the tests of the figures of ``pyxtpanel`` (their seed, their draws), so that
    the figures moved from there are tested on the data they were tested on.
    """
    rng = np.random.default_rng(5)
    rows = []
    for unit in range(1, 15):
        effect = rng.normal()
        for year in range(2000, 2010):
            if rng.random() < 0.15:
                continue
            z = rng.normal()
            rows.append((unit, year, effect + 0.5 * z + rng.normal(scale=0.5), z))
    frame = pd.DataFrame(rows, columns=["id", "t", "x", "z"])
    frame["d"] = np.select([frame.z < -0.4, frame.z < 0.4], [0.0, 1.0], default=2.0)
    return xt.xtset(frame, "id", "t")
