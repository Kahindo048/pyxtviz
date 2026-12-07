"""The scripts of ``examples/`` run as they are and write their pictures (L.1.3)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def load(name: str) -> ModuleType:
    """Import an example by its file name (they are scripts, not a package)."""
    spec = importlib.util.spec_from_file_location(name, EXAMPLES / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_simulated_panel_example_writes_every_picture(tmp_path: Path) -> None:
    written = load("01_country_year").main(tmp_path)
    names = sorted(p.name for p in written)
    assert names == [
        "attrition.png",
        "distribution.png",
        "lines.png",
        "lines_dark.png",
        "scatter.png",
        "states.png",
        "transition_fr.png",
        "your_own_axes.png",
    ]
    assert all(p.stat().st_size > 2000 for p in written)


def test_the_simulated_panel_is_reproducible_and_has_the_documented_shape() -> None:
    first, second = (
        load("01_country_year").simulated_panel(),
        load("01_country_year").simulated_panel(),
    )
    assert first.n_units == 30 and first.balanced == "unbalanced" and first.has_gaps
    assert first.frame.equals(second.frame)


def test_the_script_runs_from_the_command_line(tmp_path: Path) -> None:
    run = subprocess.run(
        [sys.executable, str(EXAMPLES / "01_country_year.py"), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert (tmp_path / "lines.png").is_file() and "wrote" in run.stdout


def test_the_interactive_example_writes_one_web_page_per_figure(tmp_path: Path) -> None:
    pytest.importorskip("plotly")
    written = load("03_interactive").main(tmp_path)
    assert sorted(p.name for p in written) == [
        "distribution_fr_dark.html",
        "heatmap.html",
        "lines.html",
        "scatter.html",
        "states.html",
    ]
    assert all("plotly" in p.read_text(encoding="utf-8")[:200_000].lower() for p in written)


def test_the_interactive_example_says_so_when_plotly_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = load("03_interactive")
    monkeypatch.setitem(sys.modules, "plotly", None)  # an import of plotly now fails
    assert module.main(tmp_path) == []
    assert "pyxtviz[interactive]" in capsys.readouterr().out
    assert not any(tmp_path.iterdir())


def test_the_hansen_example_draws_three_figures_when_the_data_are_found(tmp_path: Path) -> None:
    module = load("02_hansen_investment")
    if module.find_data() is None:
        pytest.skip("hansen_1999_invest.dta is not on this machine (see the example)")
    written = module.main(tmp_path)
    assert sorted(p.name for p in written) == [
        "hansen_distribution.png",
        "hansen_lines.png",
        "hansen_scatter.png",
    ]


def test_the_hansen_example_says_so_and_stops_when_the_data_are_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = load("02_hansen_investment")
    monkeypatch.setattr(module, "find_data", lambda: None)
    assert module.main(tmp_path) == []
    assert "PYXTVIZ_HANSEN" in capsys.readouterr().out
    assert not any(tmp_path.iterdir())


def test_the_data_path_can_be_given_by_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load("02_hansen_investment")
    fake = tmp_path / "hansen_1999_invest.dta"
    fake.write_bytes(b"")
    monkeypatch.setenv("PYXTVIZ_HANSEN", str(fake))
    assert module.find_data() == fake
    monkeypatch.setenv("PYXTVIZ_HANSEN", str(tmp_path / "missing.dta"))
    assert module.find_data() != tmp_path / "missing.dta"
