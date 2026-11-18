"""Smoke test of an INSTALLED package: run it from outside the repository, with ``-I``.

    python -I tools/smoke_install.py            # in an environment where only the wheel is installed

It checks that the package comes from ``site-packages`` (not from ``src/``), that its dependencies
(``pyxtpanel`` included) are there, and, as the figures arrive (plan blocks C and D), that one figure
of each family is drawn without a window.  Extend it with every new family.
"""

from __future__ import annotations

import sys

import pyxtviz


def main() -> None:
    location = str(pyxtviz.__file__)
    assert "site-packages" in location or "dist-packages" in location, f"not installed: {location}"
    print("pyxtviz", pyxtviz.__version__, "from", location)

    import matplotlib

    matplotlib.use("Agg")
    import pyxtpanel

    print("pyxtpanel", pyxtpanel.__version__, "matplotlib", matplotlib.__version__)
    print("python", sys.version.split()[0], "- smoke test OK")


if __name__ == "__main__":
    main()
