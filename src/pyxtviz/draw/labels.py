"""Direct labels: the name of a line written at its end, which replaces a heavy legend."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from matplotlib.axes import Axes

__all__ = ["end_label", "end_labels", "start_label"]


def end_label(
    ax: Axes, x: np.ndarray, y: np.ndarray, text: str, *, color: str, **options: object
) -> bool:
    """Write ``text`` just after the last observed point of a line.

    Parameters
    ----------
    ax
        The axes.
    x, y
        The line (``y`` may hold ``NaN``: the label goes at the last observed value).
    text
        What to write.
    color
        Colour of the text (that of the line).
    **options
        Passed to :meth:`matplotlib.axes.Axes.annotate`.

    Returns
    -------
    bool
        ``False`` when the line has no observed point (nothing is written).
    """
    seen = np.flatnonzero(~np.isnan(np.asarray(y, dtype=float)))
    if seen.size == 0:
        return False
    settings: dict[str, object] = {
        "xytext": (3, 0),
        "textcoords": "offset points",
        "fontsize": "small",
        "color": color,
        "va": "center",
    }
    settings.update(options)
    ax.annotate(text, (x[seen[-1]], y[seen[-1]]), **settings)  # type: ignore[arg-type]
    return True


def end_labels(
    ax: Axes,
    x: np.ndarray,
    lines: Sequence[np.ndarray],
    texts: Sequence[str],
    colors: Sequence[str],
    *,
    min_gap: float = 10.0,
) -> None:
    """Write the name of each line at its end, moved apart so that two names never overlap.

    The names are sorted by the height of the end of their line and pushed apart, at least
    ``min_gap`` points from each other, around the middle of the group they form; a line whose end
    is far from the others keeps its name where it is.  Call it once the limits of the axes are
    final (it reads the position of each end on the page).

    Parameters
    ----------
    ax
        The axes.
    x
        The horizontal positions shared by the lines.
    lines
        The lines (``NaN`` where unobserved: the name goes at the last observed value).
    texts, colors
        The name and the colour of each line.
    min_gap
        Least distance between two names, in points.
    """
    ends: list[tuple[int, float, float]] = []  # (line, x, y)
    for g, y in enumerate(lines):
        seen = np.flatnonzero(~np.isnan(np.asarray(y, dtype=float)))
        if seen.size:
            ends.append((g, float(x[seen[-1]]), float(y[seen[-1]])))
    if not ends:
        return
    ax.figure.canvas.draw_idle()  # limits are final: positions on the page can be read
    scale = 72.0 / ax.figure.dpi
    height = [ax.transData.transform((px, py))[1] * scale for _, px, py in ends]
    order = [int(i) for i in np.argsort(height, kind="stable")]
    blocks: list[list[int]] = []  # runs of names that touch, each moved apart around its middle

    def start(block: list[int]) -> float:
        return float(np.mean([height[i] for i in block])) - min_gap * (len(block) - 1) / 2

    for i in order:
        blocks.append([i])
        while len(blocks) > 1 and start(blocks[-2]) + min_gap * len(blocks[-2]) > start(blocks[-1]):
            last = blocks.pop()
            blocks[-1].extend(last)
    shift = np.zeros(len(ends))
    for block in blocks:
        for rank, i in enumerate(block):
            shift[i] = start(block) + min_gap * rank - height[i]
    for (g, px, py), delta in zip(ends, shift, strict=True):
        ax.annotate(
            texts[g],
            (px, py),
            xytext=(3, float(delta)),
            textcoords="offset points",
            fontsize="small",
            color=colors[g],
            va="center",
        )


def start_label(
    ax: Axes, x: np.ndarray, y: np.ndarray, text: str, *, color: str, **options: object
) -> bool:
    """Write ``text`` just above the first observed point of a line.

    Parameters
    ----------
    ax
        The axes.
    x, y
        The line (``y`` may hold ``NaN``).
    text
        What to write.
    color
        Colour of the text.
    **options
        Passed to :meth:`matplotlib.axes.Axes.annotate`.

    Returns
    -------
    bool
        ``False`` when the line has no observed point.
    """
    seen = np.flatnonzero(~np.isnan(np.asarray(y, dtype=float)))
    if seen.size == 0:
        return False
    settings: dict[str, object] = {
        "xytext": (3, 6),
        "textcoords": "offset points",
        "fontsize": "small",
        "color": color,
    }
    settings.update(options)
    ax.annotate(text, (x[seen[0]], y[seen[0]]), **settings)  # type: ignore[arg-type]
    return True
