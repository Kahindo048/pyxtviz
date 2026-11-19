"""Every folder of the package is a package (a folder without ``__init__.py`` hides from the tools).

A folder of Python files without an ``__init__.py`` still imports (as a namespace package) but the
import-linter reads it as part of its parent, and a contract can then fail, or pass, for the wrong
reason: found when a family of the computations had no ``__init__.py`` (18/11/2026).
"""

from __future__ import annotations

from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "src" / "pyxtviz"


def folders() -> list[Path]:
    return sorted(
        path
        for path in SOURCE.rglob("*")
        if path.is_dir() and path.name != "__pycache__" and "__pycache__" not in path.parts
    )


def test_every_folder_of_the_package_has_an_init_file() -> None:
    missing = [str(p.relative_to(SOURCE)) for p in folders() if not (p / "__init__.py").is_file()]
    assert missing == [], f"add an __init__.py to: {missing}"


def test_every_family_has_a_folder_of_figures_and_one_of_computations() -> None:
    from pyxtviz.kinds._spec import FAMILIES

    for family in FAMILIES:
        drawn = SOURCE / "kinds" / family
        computed = SOURCE / "data" / ("distributions" if family == "distribution" else family)
        assert drawn.is_dir(), f"no kinds/{family}"
        if any(p.suffix == ".py" and p.stem != "__init__" for p in drawn.iterdir()):
            assert computed.is_dir(), f"the figures of {family} have no folder of computations"
