"""The palettes, the simulation of colour blindness and the check built on it (C.3.2)."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from pyxtviz._errors import VizError, VizWarning
from pyxtviz.style import cvd
from pyxtviz.style.canvas import open_canvas
from pyxtviz.style.palettes import (
    MIN_DIFFERENCE,
    Palette,
    check_palette,
    get_palette,
    list_palettes,
    resolve_palette,
)

OKABE_ITO = ["#e69f00", "#56b4e9", "#009e73", "#f0e442", "#0072b2", "#d55e00", "#cc79a7", "#000000"]

# ---------------------------------------------------------------- the simulation


def test_the_simulation_leaves_greys_alone() -> None:
    greys = ["#000000", "#808080", "#ffffff", "#333333"]
    rgb = cvd.simulate(greys, None)
    for deficiency in cvd.DEFICIENCIES:
        np.testing.assert_allclose(cvd.simulate(greys, deficiency), rgb, atol=2e-3)


def test_the_simulation_collapses_red_and_green_for_a_red_green_deficiency_only() -> None:
    red, green = "#ff0000", "#008000"
    normal = cvd.report([red, green]).closest["normal"]
    report = cvd.report([red, green]).closest
    assert report["protan"] < normal / 2 and report["deutan"] < normal / 2
    assert report["tritan"] > normal / 2  # a tritan deficiency confuses blue and yellow instead


def test_the_matrices_are_those_of_the_source() -> None:
    from pyxtviz.style.cvd import _MACHADO

    assert _MACHADO["protan"][0].tolist() == [0.152286, 1.052583, -0.204868]
    assert _MACHADO["deutan"][1].tolist() == [0.280085, 0.672501, 0.047413]
    assert _MACHADO["tritan"][2].tolist() == [0.004733, 0.691367, 0.303900]
    for matrix in _MACHADO.values():
        np.testing.assert_allclose(matrix.sum(axis=1), 1.0, atol=1e-5)  # a grey stays grey


def test_the_lab_conversion_matches_known_values() -> None:
    white, black = cvd.to_lab(np.array([[1.0, 1.0, 1.0], [0.0, 0.0, 0.0]]))
    assert white[0] == pytest.approx(100.0, abs=0.05) and abs(white[1]) < 0.05 < 1
    assert black[0] == pytest.approx(0.0, abs=1e-9)
    assert cvd.delta_e(np.array([[1.0, 1.0, 1.0], [0.0, 0.0, 0.0]]))[0, 1] == pytest.approx(
        100, abs=0.1
    )


@pytest.mark.parametrize("bad", ["red", "#fff", "#gggggg", ""])
def test_a_colour_must_be_written_rrggbb(bad: str) -> None:
    with pytest.raises(ValueError, match="not a colour written"):
        cvd.simulate([bad], None)


def test_an_unknown_deficiency_and_a_single_colour_are_refused() -> None:
    with pytest.raises(ValueError, match="unknown deficiency"):
        cvd.simulate(["#000000"], "blue")
    with pytest.raises(ValueError, match="at least two"):
        cvd.report(["#000000"])


# ---------------------------------------------------------------- the registry


def test_the_palettes_are_registered_by_kind() -> None:
    assert list_palettes() == ["blue_vermilion", "cividis", "okabe_ito", "viridis"]
    assert list_palettes("categorical") == ["okabe_ito"]
    assert list_palettes("sequential") == ["cividis", "viridis"]
    assert list_palettes("diverging") == ["blue_vermilion"]
    assert xv.list_palettes() == list_palettes()


def test_okabe_ito_has_the_eight_colours_in_the_usual_order() -> None:
    assert list(get_palette("okabe_ito").colors) == OKABE_ITO


def test_a_palette_is_frozen_and_must_have_colours() -> None:
    palette = get_palette("okabe_ito")
    with pytest.raises(AttributeError):
        palette.name = "other"  # type: ignore[misc]
    with pytest.raises(ValueError, match="invalid Palette"):
        Palette(name="empty", kind="categorical", summary="none")


def test_an_unknown_palette_lists_the_palettes_in_the_language_asked_for() -> None:
    with pytest.raises(VizError) as error:
        get_palette("rainbow")
    assert error.value.key == "viz.option.palette_unknown" and "okabe_ito" in str(error.value)
    with pytest.raises(VizError, match="palette inconnue"):
        get_palette("rainbow", "fr")


def test_a_palette_can_be_a_colour_map_or_a_list_of_anchors() -> None:
    assert get_palette("viridis").cmap().name == "viridis"
    blue_vermilion = get_palette("blue_vermilion")
    middle = matplotlib.colors.to_rgb(blue_vermilion.cmap()(0.5))
    np.testing.assert_allclose(middle, matplotlib.colors.to_rgb("#f7f7f7"), atol=0.01)
    assert len(blue_vermilion.sample(5)) == 5
    assert get_palette("okabe_ito").sample(3) == ("#e69f00", "#56b4e9", "#009e73")


# ---------------------------------------------------------------- resolving the option


def test_resolve_palette_accepts_a_name_a_list_a_palette_or_none() -> None:
    assert resolve_palette(None) is None
    assert resolve_palette("viridis") is get_palette("viridis")
    mine = resolve_palette(["red", (0.0, 0.5, 0.0), "#0072B2"])
    assert mine is not None and mine.kind == "categorical" and mine.name == "custom"
    assert mine.colors == ("#ff0000", "#008000", "#0072b2")
    assert resolve_palette(mine) is mine


@pytest.mark.parametrize("bad", [3, [], {"a": 1}.keys(), object()])
def test_resolve_palette_refuses_other_types(bad: object) -> None:
    with pytest.raises(VizError) as error:
        resolve_palette(bad)  # type: ignore[arg-type]
    assert error.value.key == "viz.option.palette_type"


def test_a_colour_matplotlib_does_not_know_is_named() -> None:
    with pytest.raises(VizError) as error:
        resolve_palette(["red", "not-a-colour"])
    assert error.value.key == "viz.option.palette_color" and "'not-a-colour'" in str(error.value)
    with pytest.raises(VizError, match="couleur"):
        resolve_palette([1], "fr")  # type: ignore[list-item]


def test_more_groups_than_colours_reuse_the_colours_and_warn() -> None:
    palette = get_palette("okabe_ito")
    assert palette.colors_for(3) == list(palette.colors[:3])
    with pytest.warns(VizWarning, match="9 groups but the palette has 8 colours"):
        colours = palette.colors_for(9)
    assert colours[8] == colours[0]
    with pytest.warns(VizWarning, match="réutilisées"):
        palette.colors_for(10, "fr")
    assert len(get_palette("viridis").colors_for(20)) == 20  # a colour map has no limit


# ---------------------------------------------------------------- the check


@pytest.mark.parametrize("name", list_palettes())
def test_every_palette_that_claims_to_be_readable_passes_the_check(name: str) -> None:
    palette = get_palette(name)
    assert palette.colorblind_safe, f"{name} is registered but does not claim to be safe"
    assert check_palette(palette) == []


def test_the_check_fails_a_red_green_categorical_palette() -> None:
    palette = Palette(
        name="traffic", kind="categorical", summary="x", colors=("#ff0000", "#008000", "#0000ff")
    )
    problems = check_palette(palette)
    assert any("protan" in p or "deutan" in p for p in problems)
    assert all("apart" in p for p in problems)


def test_the_check_fails_a_rainbow_sequential_palette() -> None:
    rainbow = Palette(name="jet", kind="sequential", summary="x", colormap="jet")
    assert any("lightness does not change in one direction" in p for p in check_palette(rainbow))


def test_the_check_fails_a_red_green_diverging_palette() -> None:
    palette = Palette(
        name="rg", kind="diverging", summary="x", colors=("#ff0000", "#f7f7f7", "#008000")
    )
    problems = check_palette(palette)
    assert any("ends are only" in p for p in problems)


def test_the_check_fails_a_diverging_palette_whose_middle_is_dark() -> None:
    palette = Palette(
        name="dark_mid", kind="diverging", summary="x", colors=("#0072b2", "#222222", "#d55e00")
    )
    assert "the middle is not the lightest colour" in check_palette(palette)


def test_the_threshold_is_what_okabe_ito_keeps_in_its_worst_case() -> None:
    worst = cvd.report(OKABE_ITO).worst
    assert MIN_DIFFERENCE <= worst < MIN_DIFFERENCE + 3  # empirical: close to what it achieves


# ---------------------------------------------------------------- applied by the canvas


def test_a_categorical_palette_replaces_the_colours_of_the_theme() -> None:
    with open_canvas("demo", level="axes", palette="okabe_ito") as canvas:
        assert canvas.ax is not None
        lines = [canvas.ax.plot([0, 1], [i, i])[0] for i in range(3)]
        assert canvas.palette is get_palette("okabe_ito") and canvas.colors == tuple(OKABE_ITO)
    assert [matplotlib.colors.to_hex(line.get_color()) for line in lines] == OKABE_ITO[:3]


def test_a_list_of_colours_is_a_palette_too() -> None:
    with open_canvas("demo", level="axes", palette=["#112233", "#445566"]) as canvas:
        assert canvas.ax is not None
        (line,) = canvas.ax.plot([0, 1], [0, 1])
        assert matplotlib.colors.to_hex(line.get_color()) == "#112233"
        assert canvas.colors == ("#112233", "#445566")


def test_without_a_palette_the_colours_are_those_of_the_theme() -> None:
    with open_canvas("demo", level="axes", theme="dark") as canvas:
        assert canvas.palette is None and canvas.colors == canvas.theme.colors


def test_a_sequential_palette_is_a_colour_map_and_leaves_the_cycle_alone() -> None:
    with open_canvas("demo", level="axes", palette="cividis") as canvas:
        assert canvas.cmap.name == "cividis" and canvas.colors == canvas.theme.colors
    with open_canvas("demo", level="axes") as canvas:
        assert canvas.cmap.name == "viridis"  # the default scale


def test_a_scale_with_a_middle_uses_the_diverging_palette_asked_for_or_blue_vermilion() -> None:
    with open_canvas("demo", level="axes") as canvas:
        assert canvas.diverging_cmap.name == "blue_vermilion"  # the default, checked palette
    with open_canvas("demo", level="axes", palette="cividis") as canvas:
        assert canvas.diverging_cmap.name == "blue_vermilion"  # a sequential palette is no middle
    with open_canvas("demo", level="axes", palette="blue_vermilion") as canvas:
        assert canvas.diverging_cmap.name == "blue_vermilion"


def test_an_unknown_palette_is_refused_by_the_canvas() -> None:
    with pytest.raises(VizError) as error:
        with open_canvas("demo", level="axes", palette="rainbow"):
            pass
    assert error.value.key == "viz.option.palette_unknown"


def test_the_palette_does_not_leak_into_the_global_settings() -> None:
    before = dict(matplotlib.rcParams)
    with open_canvas("demo", level="axes", palette="okabe_ito"):
        pass
    assert dict(matplotlib.rcParams) == before


def test_the_check_and_the_listing_import_no_matplotlib_for_a_categorical_palette() -> None:
    import subprocess
    import sys

    code = (
        "import sys; from pyxtviz.style.palettes import get_palette, check_palette; "
        "print(check_palette(get_palette('okabe_ito'))); "
        "print(','.join(m for m in ('matplotlib', 'pandas') if m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.split("\n")[:2] == ["[]", ""]
