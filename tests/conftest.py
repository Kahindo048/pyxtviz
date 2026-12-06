"""Settings shared by the whole test suite."""

from __future__ import annotations

import matplotlib
import pytest

from _fake_kinds import Kinds, kinds_fixture

# Never open a window while the tests run, whatever the machine.
matplotlib.use("Agg")

# hypothesis is a test dependency; if it is missing, the property tests are not collected anyway.
try:
    from hypothesis import settings
except ImportError:
    pass
else:
    # No time limit per example: a shared CI runner can be several times slower than a laptop
    # (lesson of pyxtpanel).  What a property checks is the result, not the speed.
    settings.register_profile("pyxtviz", deadline=None)
    settings.load_profile("pyxtviz")


@pytest.fixture
def kinds(tmp_path, monkeypatch):  # type: ignore[no-untyped-def]
    """Fake figures as real modules in a temporary package (see ``tests/_fake_kinds.py``)."""
    yield from kinds_fixture(tmp_path, monkeypatch)


__all__ = ["Kinds"]
