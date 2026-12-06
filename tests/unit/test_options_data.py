"""The resolvers of the options ``variables``, ``units`` and ``time`` (C.2.1), on real panels."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from pyxtpanel import DataError, TimeAxisError
from pyxtpanel.contract import PanelArrays

from _compat import month_end, quarter_end
from pyxtviz._errors import VizError, VizWarning
from pyxtviz.data._common import (
    MAX_HIGHLIGHT,
    Grouping,
    TimeWindow,
    resolve_by,
    resolve_time,
    resolve_variables,
    select_units,
)


def build(
    n_units: int = 40, years: tuple[int, ...] = (2000, 2001, 2002, 2003, 2004)
) -> xt.PanelData:
    rng = np.random.default_rng(3)
    rows = [(f"u{i:02d}", t) for i in range(n_units) for t in years]
    frame = pd.DataFrame(rows, columns=["id", "t"])
    frame["gdp"] = rng.normal(size=len(frame)) + frame["id"].str[1:].astype(int) / 10
    frame["inv"] = rng.normal(size=len(frame))
    frame["flat"] = 1.0
    frame["empty"] = np.nan
    frame["name"] = "x"
    return xt.xtset(frame, "id", "t")


PANEL = build()


# ---------------------------------------------------------------- variables


def test_variables_are_read_in_the_order_of_the_roles() -> None:
    found = resolve_variables(PANEL, variable="gdp", x="inv", y="L.gdp")
    assert found.arrays.columns == ("gdp", "inv", "L.gdp")
    assert found.names("y") == ("L.gdp",)
    assert found.values("x").shape == (PANEL.n_obs, 1)
    np.testing.assert_array_equal(found.values("variable"), PANEL.arrays(["gdp"]).values)


def test_a_list_of_variables_and_a_single_name_are_both_accepted() -> None:
    many = resolve_variables(PANEL, variables=["gdp", "D.inv"])
    assert many.names("variables") == ("gdp", "D.inv") and many.values("variables").shape[1] == 2
    one = resolve_variables(PANEL, variables="gdp")
    assert one.names("variables") == ("gdp",)


def test_terms_are_read_in_their_canonical_name() -> None:
    assert resolve_variables(PANEL, variable="L1.gdp").names("variable") == ("L.gdp",)


@pytest.mark.parametrize("bad", [3, "", "  ", ["gdp"], None])
def test_a_variable_that_is_not_a_name_is_refused(bad: object) -> None:
    if bad is None:
        with pytest.raises(VizError) as error:
            resolve_variables(PANEL)
        assert error.value.key == "viz.option.no_variable"
        return
    with pytest.raises(VizError) as error:
        resolve_variables(PANEL, variable=bad)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.variable_arg" and "'variable'" in str(error.value)


@pytest.mark.parametrize("bad", [[], 5, [1, 2]])
def test_variables_must_be_a_non_empty_list_of_names(bad: object) -> None:
    with pytest.raises(VizError, match="variables"):
        resolve_variables(PANEL, variables=bad)  # type: ignore[arg-type]


def test_a_required_option_is_named_when_missing() -> None:
    with pytest.raises(VizError) as error:
        resolve_variables(PANEL, x="gdp", required=("x", "y"))
    assert error.value.key == "viz.option.required" and "'y'" in str(error.value)
    with pytest.raises(VizError, match="obligatoire"):
        resolve_variables(PANEL, x="gdp", required=("y",), lang="fr")


def test_an_unknown_variable_is_the_error_of_pyxtpanel_with_close_names() -> None:
    with pytest.raises(DataError) as error:
        resolve_variables(PANEL, variable="gpd")
    assert "gdp" in str(error.value)  # it proposes the close name


def test_a_variable_that_is_not_numeric_is_refused_by_pyxtpanel() -> None:
    with pytest.raises(DataError, match="numeric"):
        resolve_variables(PANEL, variable="name")


def test_a_constant_variable_is_refused_only_when_variation_is_required() -> None:
    assert resolve_variables(PANEL, variable="flat").arrays.columns == ("flat",)
    with pytest.raises(VizError) as error:
        resolve_variables(PANEL, variable="flat", require_variation=True)
    assert error.value.key == "viz.option.variable_constant" and "'flat'" in str(error.value)
    with pytest.raises(VizError) as empty:
        resolve_variables(PANEL, variable="empty", require_variation=True)
    assert empty.value.key == "viz.option.variable_empty"


# -------------------------------------------------------- variables chosen for the user (C.2.4)


def wide(n_varying: int = 10) -> xt.PanelData:
    """A panel whose columns, in order, are a constant, a between-only one, then varying ones."""
    rng = np.random.default_rng(5)
    frame = pd.DataFrame(
        [(f"u{i}", t) for i in range(6) for t in range(2000, 2005)], columns=["id", "t"]
    )
    frame["flat"] = 1.0
    frame["between"] = frame["id"].str[1:].astype(float)  # one value per unit, never changes
    frame["empty"] = np.nan
    frame["label"] = "x"
    for k in range(n_varying):
        frame[f"v{k}"] = rng.normal(size=len(frame))
    frame["flag"] = frame["v0"] > 0  # boolean, varying
    return xt.xtset(frame, "id", "t")


def test_without_a_variable_the_first_ones_that_change_over_time_are_chosen() -> None:
    found = resolve_variables(PANEL, auto="variables")  # flat is constant, empty has no value
    assert found.names("variables") == ("gdp", "inv") and found.automatic
    assert found.values("variables").shape == (PANEL.n_obs, 2)


def test_a_single_variable_is_chosen_for_a_figure_that_draws_one() -> None:
    with pytest.warns(VizWarning, match="drew gdp, chosen among .*pass variable="):
        found = resolve_variables(PANEL, auto="variable")
    assert found.names("variable") == ("gdp",) and found.automatic


def test_a_call_that_names_a_variable_is_never_completed() -> None:
    found = resolve_variables(PANEL, x="gdp", auto="variables")
    assert found.names("x") == ("gdp",) and not found.automatic
    assert "variables" not in found.roles
    assert not resolve_variables(PANEL, variables=["inv"], auto="variables").automatic


def test_without_auto_a_call_with_no_variable_is_still_refused() -> None:
    with pytest.raises(VizError) as error:
        resolve_variables(PANEL)
    assert error.value.key == "viz.option.no_variable"


def test_only_variables_that_change_within_a_unit_are_chosen() -> None:
    panel = wide(3)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        found = resolve_variables(panel, auto="variables", limit=10)
    assert found.names("variables") == ("v0", "v1", "v2", "flag")  # not flat, between, empty


def test_the_ceiling_is_six_and_a_warning_says_more_exist() -> None:
    panel = wide(10)
    with pytest.warns(VizWarning, match="drew v0, v1, v2, v3, v4, v5, chosen .*variables="):
        found = resolve_variables(panel, auto="variables")
    assert found.names("variables") == ("v0", "v1", "v2", "v3", "v4", "v5")
    with pytest.warns(VizWarning, match="drew v0, v1, v2, chosen"):
        assert resolve_variables(panel, auto="variables", limit=3).names("variables") == (
            "v0",
            "v1",
            "v2",
        )


def test_exactly_as_many_as_the_ceiling_does_not_warn() -> None:
    panel = wide(5)  # v0..v4 and flag: six varying variables
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        found = resolve_variables(panel, auto="variables")
    assert len(found.names("variables")) == 6


def test_the_columns_are_read_a_few_at_a_time_not_all() -> None:
    panel = wide(60)
    read: list[int] = []

    class Spy:
        def __init__(self, inner: xt.PanelData) -> None:
            self.inner = inner

        def __getattr__(self, name: str) -> object:
            return getattr(self.inner, name)

        def arrays(self, columns: list[str], **kwargs: object) -> PanelArrays:
            read.append(len(columns))
            return self.inner.arrays(columns, **kwargs)

    with pytest.warns(VizWarning):
        resolve_variables(Spy(panel), auto="variable")  # type: ignore[arg-type]
    assert sum(read) < 20 < len(panel.numeric_names)


def test_a_panel_where_nothing_changes_over_time_says_so() -> None:
    frame = PANEL.frame[["id", "t", "flat", "empty"]].copy()
    frame["between"] = frame["id"].str[1:].astype(float)
    with pytest.raises(VizError) as error:
        resolve_variables(xt.xtset(frame, "id", "t"), auto="variables")
    assert error.value.key == "viz.option.no_varying" and "3 numeric" in str(error.value)
    with pytest.raises(VizError, match="ne varie dans le temps|aucune des 3"):
        resolve_variables(xt.xtset(frame, "id", "t"), auto="variables", lang="fr")


def test_a_panel_with_no_numeric_variable_says_so() -> None:
    frame = PANEL.frame[["id", "t", "name"]].copy()
    with pytest.raises(VizError) as error:
        resolve_variables(xt.xtset(frame, "id", "t"), auto="variable")
    assert error.value.key == "viz.option.no_numeric"


def test_the_warning_is_worded_in_french_when_asked() -> None:
    with pytest.warns(VizWarning, match="aucune variable donnée : gdp dessinée"):
        resolve_variables(PANEL, auto="variable", lang="fr")


# ---------------------------------------------------------------- units


def arrays(n_units: int = 40) -> PanelArrays:
    return build(n_units).arrays(["gdp"])


def test_the_default_is_every_unit_when_no_sample_is_asked() -> None:
    chosen = select_units(arrays())
    assert chosen.strategy == "all" and chosen.n_shown == 40 and not chosen.is_partial
    assert list(chosen.labels[:2]) == ["u00", "u01"]


def test_the_default_sample_of_the_figure_is_used_and_capped_at_the_panel() -> None:
    assert select_units(arrays(), default_sample=12).n_shown == 12
    assert select_units(arrays(8), default_sample=12).n_shown == 8
    assert select_units(arrays(), sample=5, default_sample=12).n_shown == 5


def test_a_sample_or_a_strategy_picks_among_the_eligible_units_only() -> None:
    every_other = np.arange(40) % 2 == 0
    sample = select_units(arrays(), sample=6, seed=3, eligible=every_other)
    assert sample.n_shown == 6 and sample.strategy == "random"
    assert all(code % 2 == 0 for code in sample.codes.tolist())
    # the draw is the frozen one, applied to the list of the eligible units
    pool = np.flatnonzero(every_other)
    expected = sorted(pool[np.random.default_rng(3).choice(20, size=6, replace=False)].tolist())
    assert sample.codes.tolist() == expected
    everyone = select_units(arrays(), default_sample=100, eligible=every_other)
    assert everyone.codes.tolist() == pool.tolist() and everyone.strategy == "all"
    # without a restriction, nothing changes
    plain = select_units(arrays(), sample=6, seed=3)
    assert (
        plain.codes.tolist()
        == select_units(arrays(), sample=6, seed=3, eligible=np.ones(40, dtype=bool)).codes.tolist()
    )
    # a unit that is named is kept whether eligible or not
    named = select_units(arrays(), sample=2, highlight=["u01"], eligible=every_other)
    assert 1 in named.codes.tolist() and named.n_shown == 3
    top = select_units(
        arrays(), units="top", sample=3, values=arrays().values[:, 0], eligible=every_other
    )
    assert all(code % 2 == 0 for code in top.codes.tolist())


def test_the_draw_is_the_one_of_pyxtpanel_for_the_same_seed() -> None:
    pytest.importorskip("matplotlib")
    from pyxtpanel.plot._data import sample_units  # the only use of the old function: here

    panel = build()
    for seed, size in [(0, 12), (7, 5), (123, 39)]:
        mine = select_units(panel.arrays(["gdp"]), sample=size, seed=seed)
        assert mine.codes.tolist() == sample_units(panel, None, size, seed)
        assert mine.strategy == "random"


def test_the_draw_is_reproducible_and_changes_with_the_seed() -> None:
    a = select_units(arrays(), sample=8, seed=1).codes
    assert select_units(arrays(), sample=8, seed=1).codes.tolist() == a.tolist()
    assert select_units(arrays(), sample=8, seed=2).codes.tolist() != a.tolist()
    assert a.tolist() == sorted(a.tolist())


def test_the_frozen_draw_does_not_drift() -> None:
    """The draw of ``default_rng(0)`` on 40 units is part of what users see: it must not change."""
    assert select_units(arrays(), sample=5, seed=0).codes.tolist() == sorted(
        int(c) for c in np.random.default_rng(0).choice(40, size=5, replace=False)
    )


def test_explicit_units_are_drawn_exactly() -> None:
    chosen = select_units(arrays(), units=["u05", "u01", "u05"])
    assert chosen.codes.tolist() == [1, 5] and chosen.strategy == "explicit"
    assert list(chosen.labels) == ["u01", "u05"]


def test_an_unknown_unit_is_an_error_that_names_it() -> None:
    with pytest.raises(VizError) as error:
        select_units(arrays(), units=["u01", "typo", "other"])
    assert error.value.key == "viz.option.unit_unknown"
    text = str(error.value)
    assert "units" in text and "'typo'" in text and "2 unit(s)" in text and "'u00'" in text
    with pytest.raises(VizError, match="absente"):
        select_units(arrays(), highlight=["typo"], lang="fr")


def test_a_list_of_units_and_a_sample_size_together_are_refused() -> None:
    with pytest.raises(VizError) as error:
        select_units(arrays(), units=["u01"], sample=3)
    assert error.value.key == "viz.option.units_and_sample"


@pytest.mark.parametrize("sample", [0, -1, 2.5, "3", True])
def test_an_invalid_sample_is_refused(sample: object) -> None:
    with pytest.raises(VizError) as error:
        select_units(arrays(), sample=sample)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.sample"


@pytest.mark.parametrize("seed", [1.5, "0", None, True])
def test_an_invalid_seed_is_refused(seed: object) -> None:
    with pytest.raises(VizError) as error:
        select_units(arrays(), sample=3, seed=seed)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.seed"


def test_highlighted_units_are_always_drawn() -> None:
    plain = select_units(arrays(), sample=3, seed=0)
    missed = next(c for c in range(40) if c not in plain.codes.tolist())
    label = f"u{missed:02d}"
    chosen = select_units(arrays(), sample=3, seed=0, highlight=[label])
    assert missed in chosen.codes.tolist() and chosen.n_shown == 4
    assert chosen.highlight.tolist() == [missed]
    assert set(plain.codes.tolist()) <= set(chosen.codes.tolist())  # the draw itself is unchanged


def test_a_single_label_is_a_valid_highlight() -> None:
    assert select_units(arrays(), highlight="u03").highlight.tolist() == [3]


def test_more_highlights_than_colours_warn_and_the_rest_is_grey() -> None:
    names = [f"u{i:02d}" for i in range(5)]
    with pytest.warns(VizWarning, match=f"only {MAX_HIGHLIGHT} can be drawn in colour"):
        chosen = select_units(arrays(), sample=2, highlight=names)
    assert chosen.highlight.tolist() == [0, 1, 2] and chosen.n_grey_highlight == 2
    assert {0, 1, 2, 3, 4} <= set(chosen.codes.tolist())  # all named units are drawn
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        select_units(arrays(), sample=2, highlight=names[:MAX_HIGHLIGHT])


def test_units_can_be_chosen_by_the_level_of_the_main_variable() -> None:
    a = arrays()
    top = select_units(a, units="top", sample=3, values=a.values[:, 0])
    bottom = select_units(a, units="bottom", sample=3, values=a.values[:, 0])
    means = np.bincount(a.unit_of_row, a.values[:, 0]) / np.bincount(a.unit_of_row)
    assert top.codes.tolist() == sorted(np.argsort(-means)[:3].tolist())
    assert bottom.codes.tolist() == sorted(np.argsort(means)[:3].tolist())
    assert top.strategy == "top" and bottom.strategy == "bottom"


def test_units_can_be_chosen_by_the_variation_within_the_unit() -> None:
    a = arrays(10)
    values = a.values[:, 0].copy()
    values[a.unit_of_row == 4] *= 50.0  # one unit swings far more than the others
    chosen = select_units(a, units="most_varying", sample=1, values=values)
    assert chosen.codes.tolist() == [4] and chosen.strategy == "most_varying"


def test_a_ranking_without_the_variable_or_a_wrong_name_is_refused() -> None:
    with pytest.raises(VizError) as error:
        select_units(arrays(), units="top", sample=3)
    assert error.value.key == "viz.option.units_need_variable"
    with pytest.raises(VizError) as other:
        select_units(arrays(), units="loudest", sample=3)
    assert other.value.key == "viz.option.units_strategy" and "most_varying" in str(other.value)


def test_the_selection_marks_the_rows_of_the_units_drawn() -> None:
    a = arrays(10)
    chosen = select_units(a, units=["u02", "u07"])
    mask = chosen.row_mask(a.unit_of_row)
    assert mask.sum() == 2 * 5 and set(a.unit_of_row[mask].tolist()) == {2, 7}


# ---------------------------------------------------------------- time


def window(time: object, panel: xt.PanelData = PANEL, **kw: object) -> TimeWindow:
    return resolve_time(panel, panel.arrays(["gdp"]), time, **kw)  # type: ignore[arg-type]


def test_no_time_is_the_whole_span() -> None:
    found = window(None)
    assert (found.start, found.stop, found.is_restricted) == (0, 4, False) and found.mask.all()


def test_a_pair_is_a_window_with_both_ends_included_and_open_ends() -> None:
    found = window((2001, 2003))
    assert (found.start, found.stop, found.is_restricted) == (1, 3, True)
    assert found.mask.sum() == 40 * 3
    assert window((None, 2001)).stop == 1 and window((2003, None)).start == 3


def test_a_list_keeps_exactly_those_periods() -> None:
    found = window([2000, 2004])
    assert found.mask.sum() == 40 * 2 and (found.start, found.stop) == (0, 4)
    assert window(np.array([2002])).mask.sum() == 40


def test_a_window_wider_than_the_data_is_clamped() -> None:
    found = window((1990, 2100))
    assert (found.start, found.stop) == (0, 4) and found.mask.all()


def test_a_window_that_ends_before_it_starts_is_refused() -> None:
    with pytest.raises(VizError) as error:
        window((2003, 2001))
    assert error.value.key == "viz.option.time_order" and "2003 > 2001" in str(error.value)


def test_a_window_with_no_observation_says_where_the_data_run() -> None:
    with pytest.raises(VizError) as error:
        window((2010, 2012))
    assert error.value.key == "viz.option.time_window"
    assert "2000" in str(error.value) and "2004" in str(error.value)
    with pytest.raises(VizError, match="aucune observation"):
        window((2010, 2012), lang="fr")


@pytest.mark.parametrize("bad", ["2001", 2001, [], (2000, 2001, 2002), 2.5])
def test_a_time_of_another_form_is_refused(bad: object) -> None:
    with pytest.raises(VizError) as error:
        window(bad)
    assert error.value.key in {"viz.option.time_form", "viz.option.time_type"}


def test_dates_are_not_accepted_on_a_calendar_of_integers() -> None:
    with pytest.raises(VizError) as error:
        window(("2001", 2003))
    assert error.value.key == "viz.option.time_type" and "whole numbers" in str(error.value)


def dated(freq: str) -> xt.PanelData:
    stamps = {
        "M": pd.date_range("2020-01-31", periods=12, freq=month_end()),
        "Q": pd.date_range("2019-03-31", periods=8, freq=quarter_end()),
    }[freq]
    frame = pd.DataFrame({"id": np.repeat([1, 2], len(stamps)), "t": np.tile(stamps, 2)})
    frame["gdp"] = np.arange(len(frame), dtype=float)
    return xt.xtset(frame, "id", "t")


def test_a_dated_calendar_accepts_strings_and_dates() -> None:
    quarterly = dated("Q")
    a = window(("2019Q3", "2020Q4"), quarterly)
    assert (a.start, a.stop) == (2, 7)
    assert a.mask.sum() == 2 * 6
    b = window((pd.Timestamp("2019-09-30"), "2020-12-31"), quarterly)
    assert (b.start, b.stop) == (2, 7)
    assert window(("2020", None), quarterly).start == 4  # a year opens on its first quarter


def test_a_monthly_calendar_reads_months() -> None:
    found = window(("2020-03", "2020-05"), dated("M"))
    assert (found.start, found.stop) == (2, 4)


def test_a_date_that_does_not_parse_is_refused() -> None:
    with pytest.raises(VizError) as error:
        window(("not a date", None), dated("Q"))
    assert error.value.key == "viz.option.time_type"


def test_a_period_off_the_grid_is_the_error_of_pyxtpanel() -> None:
    frame = pd.DataFrame({"id": [1, 1, 1], "t": [2000, 2002, 2004], "gdp": [1.0, 2.0, 3.0]})
    panel = xt.xtset(frame, "id", "t", delta=2)
    with pytest.raises(TimeAxisError):
        window((2001, 2004), panel)
    assert window((2002, 2004), panel).mask.sum() == 2


def test_a_term_that_stands_for_several_variables_is_not_one_variable() -> None:
    with pytest.raises(VizError) as error:
        resolve_variables(PANEL, variable="L(1/3).gdp")
    assert error.value.key == "viz.option.term_expands" and "L(1/3).x" in str(error.value)


def test_a_calendar_of_periods_reads_strings_and_periods() -> None:
    periods = pd.period_range("2019Q1", periods=6, freq="Q")
    frame = pd.DataFrame({"id": np.repeat([1, 2], 6), "t": np.tile(periods, 2)})
    frame["gdp"] = np.arange(12, dtype=float)
    panel = xt.xtset(frame, "id", "t")
    assert window(("2019Q2", "2020Q1"), panel).mask.sum() == 2 * 4
    assert window((pd.Period("2019Q3"), None), panel).start == 2
    assert window([pd.Period("2019Q1"), "2020Q2"], panel).mask.sum() == 2 * 2


def test_a_calendar_of_stata_integers_takes_whole_numbers() -> None:
    frame = pd.DataFrame({"id": np.repeat([1, 2], 4), "t": np.tile([240, 241, 242, 243], 2)})
    frame["gdp"] = np.arange(8, dtype=float)
    panel = xt.xtset(frame, "id", "t", format="%tq")
    assert window((241, 242), panel).mask.sum() == 4
    with pytest.raises(VizError, match="whole numbers"):
        window(("2020q2", None), panel)


# ---------------------------------------------------------------- by


def with_region(per_row: dict[str, list[object]] | None = None) -> xt.PanelData:
    frame = pd.DataFrame(
        {
            "id": np.repeat(["a", "b", "c", "d"], 3),
            "t": np.tile([1, 2, 3], 4),
            "x": np.arange(12, dtype=float),
            "region": np.repeat(["south", "north", "south", "east"], 3),
            "size": np.repeat([30, 10, 20, 10], 3),
        }
    )
    for column, values in (per_row or {}).items():
        frame[column] = values
    return xt.xtset(frame, "id", "t")


VARYING = ["n", "n", "n", "s", "s", "s", "n", "e", "n", "w", "w", "w"]


def test_by_is_none_when_not_given() -> None:
    panel = with_region()
    assert resolve_by(panel, panel.arrays(["x"]), None) is None


def test_by_groups_the_units_by_a_text_column() -> None:
    panel = with_region()
    grouping = resolve_by(panel, panel.arrays(["x"]), "region")
    assert isinstance(grouping, Grouping)
    assert grouping.labels == ("east", "north", "south") and grouping.n_groups == 3
    assert grouping.unit_codes is not None and grouping.unit_codes.tolist() == [2, 1, 2, 0]
    assert grouping.row_codes.tolist() == [2] * 3 + [1] * 3 + [2] * 3 + [0] * 3


def test_by_accepts_a_numeric_column() -> None:
    panel = with_region()
    sizes = resolve_by(panel, panel.arrays(["x"]), "size")
    assert sizes is not None and sizes.labels == (10, 20, 30)
    assert sizes.unit_codes is not None and sizes.unit_codes.tolist() == [2, 0, 1, 0]


def test_by_can_be_a_key_of_the_panel() -> None:
    panel = with_region()
    grouping = resolve_by(panel, panel.arrays(["x"]), "t", constant_within_unit=False)
    assert grouping is not None and grouping.labels == (1, 2, 3)
    assert grouping.unit_codes is None  # the period varies within every unit


def test_by_that_varies_within_a_unit_is_refused_and_names_the_unit() -> None:
    panel = with_region({"region": VARYING})
    with pytest.raises(VizError) as error:
        resolve_by(panel, panel.arrays(["x"]), "region")
    assert error.value.key == "viz.option.by_varies"
    text = str(error.value)
    assert "'region'" in text and "'c'" in text and "'e'" in text and "'n'" in text
    with pytest.raises(VizError, match="constante au sein"):
        resolve_by(panel, panel.arrays(["x"]), "region", lang="fr")


def test_by_that_varies_is_accepted_when_the_figure_groups_rows() -> None:
    panel = with_region({"region": VARYING})
    grouping = resolve_by(panel, panel.arrays(["x"]), "region", constant_within_unit=False)
    assert grouping is not None and grouping.unit_codes is None
    assert grouping.labels == ("e", "n", "s", "w")
    assert grouping.row_codes.tolist() == [1, 1, 1, 2, 2, 2, 1, 0, 1, 3, 3, 3]


def test_missing_values_of_by_are_not_a_group() -> None:
    panel = with_region(
        {"region": ["n", None, "n", "s", "s", "s", None, None, None, "w", "w", "w"]}
    )
    grouping = resolve_by(panel, panel.arrays(["x"]), "region")
    assert grouping is not None and grouping.labels == ("n", "s", "w")
    assert grouping.row_codes.tolist() == [0, -1, 0, 1, 1, 1, -1, -1, -1, 2, 2, 2]
    assert grouping.unit_codes is not None and grouping.unit_codes.tolist() == [0, 1, -1, 2]


def test_values_that_cannot_be_ordered_together_keep_their_order_of_appearance() -> None:
    panel = with_region({"region": ["z", "z", "z", 3, 3, 3, "z", "z", "z", 3, 3, 3]})
    grouping = resolve_by(panel, panel.arrays(["x"]), "region")
    assert grouping is not None and set(grouping.labels) == {"z", 3}


@pytest.mark.parametrize("bad", [3, "", ["region"]])
def test_by_must_be_the_name_of_a_column(bad: object) -> None:
    panel = with_region()
    with pytest.raises(VizError) as error:
        resolve_by(panel, panel.arrays(["x"]), bad)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.variable_arg" and "'by'" in str(error.value)


def test_an_unknown_column_is_the_error_of_pyxtpanel_with_close_names() -> None:
    panel = with_region()
    with pytest.raises(DataError) as error:
        resolve_by(panel, panel.arrays(["x"]), "regon")
    assert "region" in str(error.value)


def test_arrays_read_with_a_restriction_do_not_match_the_column() -> None:
    panel = with_region()
    with pytest.raises(ValueError, match="without a restriction"):
        resolve_by(panel, panel.arrays(["x"], where="x > 5"), "region")
