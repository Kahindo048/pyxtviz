"""The package imports, is light, and declares what the rest of the project relies on."""

from __future__ import annotations

import subprocess
import sys

import pyxtviz


def test_the_package_has_a_version() -> None:
    assert pyxtviz.__version__ == "0.0.1"
    assert pyxtviz.__all__ == [
        "__version__",
        "kind_info",
        "list_kinds",
        "list_palettes",
        "list_themes",
        "plot",
        "save_figure",
        "set_theme",
        "theme",
    ]


def test_import_is_light() -> None:
    code = (
        "import sys, pyxtviz;"
        "bad = [m for m in ('matplotlib', 'pandas', 'scipy') if m in sys.modules];"
        "print(','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""


def test_the_foundation_is_installed() -> None:
    import pyxtpanel

    assert pyxtpanel.__version__
