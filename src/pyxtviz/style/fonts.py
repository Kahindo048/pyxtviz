"""Latin Modern Roman, when the machine has it (layer 2).

The ``paper`` theme sets its text in Latin Modern Roman so that a figure matches a LaTeX document.
The font is not shipped: TeX Live and MiKTeX provide it, and ``kpsewhich`` (which both ship) says
where.  Without it the default sans-serif font is used.  The search is the one of the figures of
``pyxtpanel``, so the migrated figures look the same.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
from functools import lru_cache

__all__ = ["latin_modern"]

logger = logging.getLogger(__name__)

_LATIN_MODERN = ("lmroman10-regular", "lmroman10-bold", "lmroman10-italic", "lmroman10-bolditalic")


@lru_cache(maxsize=1)
def latin_modern() -> bool:
    """Register Latin Modern Roman with matplotlib when TeX provides it, and say whether found.

    Returns
    -------
    bool
        ``True`` if at least one face was found and registered (the search runs once).
    """
    from matplotlib import font_manager

    finder = shutil.which("kpsewhich")
    found = False
    for name in _LATIN_MODERN if finder else ():
        try:
            run = subprocess.run(  # noqa: S603
                [str(finder), name + ".otf"], capture_output=True, text=True, check=True, timeout=10
            )
        except (OSError, subprocess.SubprocessError):
            continue
        path = run.stdout.strip()
        if path:
            font_manager.fontManager.addfont(path)
            found = True
    if not found:
        logger.debug("Latin Modern Roman not found (kpsewhich); using the default font")
    return found
