"""The generator of figures: what it writes, what it refuses, and that the result works (C.4.3)."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from tools import nouveau

SRC = Path(__file__).resolve().parents[2] / "src"


def test_the_plan_lists_the_files_and_the_new_family_folders_and_writes_nothing(
    tmp_path: Path,
) -> None:
    made = nouveau.plan("probe_mean", "events", "axes", tmp_path)
    names = sorted(p.relative_to(tmp_path).as_posix() for p in made.files)
    assert names == [
        "src/pyxtviz/data/events/__init__.py",
        "src/pyxtviz/data/events/probe_mean.py",
        "src/pyxtviz/interactive/events/__init__.py",
        "src/pyxtviz/interactive/events/probe_mean.py",
        "src/pyxtviz/kinds/events/__init__.py",
        "src/pyxtviz/kinds/events/probe_mean.py",
        "tests/structure/test_figure_probe_mean.py",
        "tests/structure/test_interactive_probe_mean.py",
        "tests/unit/test_data_probe_mean.py",
    ]
    assert len(made.created_folders) == 3
    assert not any(tmp_path.iterdir())  # a plan is not a write


def test_without_the_interactive_version_four_files_and_two_folders_are_planned(
    tmp_path: Path,
) -> None:
    made = nouveau.plan("probe_mean", "events", "axes", tmp_path, interactive=False)
    names = sorted(p.relative_to(tmp_path).as_posix() for p in made.files)
    assert names == [
        "src/pyxtviz/data/events/__init__.py",
        "src/pyxtviz/data/events/probe_mean.py",
        "src/pyxtviz/kinds/events/__init__.py",
        "src/pyxtviz/kinds/events/probe_mean.py",
        "tests/structure/test_figure_probe_mean.py",
        "tests/unit/test_data_probe_mean.py",
    ]
    assert len(made.created_folders) == 2
    assert any("interactive" in line for line in nouveau.reminders("probe_mean", "events", False))


def test_the_data_folder_of_the_family_distribution_is_distributions(tmp_path: Path) -> None:
    made = nouveau.plan("probe_spread", "distribution", "figure", tmp_path)
    assert (tmp_path / "src/pyxtviz/data/distributions/probe_spread.py") in made.files
    assert (tmp_path / "src/pyxtviz/kinds/distribution/probe_spread.py") in made.files


def test_an_existing_family_folder_gets_no_new_init_file(tmp_path: Path) -> None:
    (tmp_path / "src/pyxtviz/kinds/events").mkdir(parents=True)
    (tmp_path / "src/pyxtviz/kinds/events/__init__.py").write_text("keep", encoding="utf-8")
    made = nouveau.plan("probe_mean", "events", "axes", tmp_path)
    assert tmp_path / "src/pyxtviz/kinds/events/__init__.py" not in made.files
    nouveau.write(made)
    assert (tmp_path / "src/pyxtviz/kinds/events/__init__.py").read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize("level", ["axes", "figure"])
def test_every_placeholder_is_filled_and_the_files_are_valid_python(
    tmp_path: Path, level: str
) -> None:
    made = nouveau.plan("probe_mean", "events", level, tmp_path)
    for path, text in made.files.items():
        assert not re.search(r"@[A-Z_]+@", text), f"{path.name} keeps a placeholder"
        compile(text, str(path), "exec")
    kind = made.files[tmp_path / "src/pyxtviz/kinds/events/probe_mean.py"]
    assert f'level="{level}"' in kind and "TODO" in kind  # the parts to write are marked
    assert ("ax: Axes | None = None" in kind) == (level == "axes")
    twin = made.files[tmp_path / "src/pyxtviz/interactive/events/probe_mean.py"]
    assert "TODO" in twin and "width: int | None = None" in twin
    assert "    ax: " not in twin and "    figsize: " not in twin  # no argument of that name


@pytest.mark.parametrize(
    ("name", "family", "level", "message"),
    [
        ("Probe", "events", "axes", "snake_case"),
        ("probe-1", "events", "axes", "snake_case"),
        ("lines", "events", "axes", "existe déjà"),
        ("plot", "events", "axes", "réservé"),
        ("distribution", "events", "axes", "existe déjà"),
        ("events", "events", "axes", "famille"),
        ("probe_mean", "nowhere", "axes", "famille inconnue"),
        ("probe_mean", "events", "page", "niveau inconnu"),
    ],
)
def test_a_name_that_is_taken_reserved_or_badly_written_is_refused(
    tmp_path: Path, name: str, family: str, level: str, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        nouveau.plan(name, family, level, tmp_path)


def test_an_existing_file_is_never_overwritten_and_nothing_is_written(tmp_path: Path) -> None:
    taken = tmp_path / "tests/unit/test_data_probe_mean.py"
    taken.parent.mkdir(parents=True)
    taken.write_text("mine", encoding="utf-8")
    with pytest.raises(ValueError, match="déjà présent"):
        nouveau.plan("probe_mean", "events", "axes", tmp_path)
    assert taken.read_text(encoding="utf-8") == "mine"
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == ["test_data_probe_mean.py"]


def test_the_command_line_writes_the_files_prints_the_reminders_and_refuses_a_bad_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = nouveau.main(
        ["graphique", "probe_mean", "--famille", "events", "--racine", str(tmp_path)]
    )
    out = capsys.readouterr().out
    assert code == 0 and "Reste à faire" in out and "python -m tools.galerie" in out
    assert (tmp_path / "src/pyxtviz/kinds/events/probe_mean.py").is_file()
    assert (tmp_path / "src/pyxtviz/interactive/events/probe_mean.py").is_file()
    without = ["graphique", "probe_two", "--famille", "events", "--sans-interactive"]
    assert nouveau.main([*without, "--racine", str(tmp_path)]) == 0
    assert (tmp_path / "src/pyxtviz/kinds/events/probe_two.py").is_file()
    assert not (tmp_path / "src/pyxtviz/interactive/events/probe_two.py").exists()
    capsys.readouterr()
    assert nouveau.main(["graphique", "Bad", "--famille", "events", "--racine", str(tmp_path)]) == 1
    assert "snake_case" in capsys.readouterr().err


def test_a_generated_figure_is_registered_and_runs_on_a_panel(tmp_path: Path) -> None:
    """Copy the package, generate one figure of each level in the copy, import them and draw."""
    shutil.copytree(
        SRC / "pyxtviz", tmp_path / "src" / "pyxtviz", ignore=shutil.ignore_patterns("__pycache__")
    )
    for name, family, level in (
        ("probe_axes", "events", "axes"),
        ("probe_fig", "relations", "figure"),
    ):
        nouveau.write(nouveau.plan(name, family, level, tmp_path))
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "import matplotlib; matplotlib.use('Agg');"
        "import numpy as np, pandas as pd, pyxtpanel as xt, pyxtviz as xv;"
        "assert xv.__file__.startswith(sys.argv[1]), xv.__file__;"
        "frame = pd.DataFrame({'id': np.repeat(range(5), 6), 't': np.tile(range(6), 5),"
        " 'x': np.random.default_rng(0).normal(size=30)});"
        "panel = xt.xtset(frame, 'id', 't');"
        "assert 'probe_axes' in xv.list_kinds('events');"
        "assert 'probe_fig' in xv.list_kinds('relations');"
        "ax = xv.probe_axes(panel, 'x'); assert type(ax).__name__ == 'Axes';"
        "fig = xv.probe_fig(panel, 'x'); assert type(fig).__name__ == 'Figure';"
        "assert list(xv.data.probe_axes(panel, 'x').to_frame().columns) == ['position', 'x'];"
        "print('ok')"
    )
    run = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path / "src")],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == "ok"


def test_a_generated_figure_has_its_interactive_twin_and_runs(tmp_path: Path) -> None:
    """In a copy of the package: the figure and its plotly version are registered and draw."""
    pytest.importorskip("plotly")
    shutil.copytree(
        SRC / "pyxtviz", tmp_path / "src" / "pyxtviz", ignore=shutil.ignore_patterns("__pycache__")
    )
    for name, family, level in (
        ("probe_axes", "events", "axes"),
        ("probe_fig", "relations", "figure"),
    ):
        nouveau.write(nouveau.plan(name, family, level, tmp_path))
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "import numpy as np, pandas as pd, pyxtpanel as xt, pyxtviz as xv;"
        "assert xv.__file__.startswith(sys.argv[1]), xv.__file__;"
        "frame = pd.DataFrame({'id': np.repeat(range(5), 6), 't': np.tile(range(6), 5),"
        " 'x': np.random.default_rng(0).normal(size=30)});"
        "panel = xt.xtset(frame, 'id', 't');"
        "assert xv.interactive.list_kinds() == xv.list_kinds();"
        "figs = [getattr(xv.interactive, n)(panel, 'x', width=600)"
        " for n in ('probe_axes', 'probe_fig')];"
        "assert all(type(f).__name__ == 'Figure' and len(f.data) == 1 for f in figs);"
        "assert all(f.layout.width == 600 for f in figs);"
        "print('ok')"
    )
    run = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path / "src")],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == "ok"
