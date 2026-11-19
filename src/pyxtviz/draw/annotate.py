"""Notes on a figure: the line that says how many units are drawn."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pyxtviz.style.labels import wrap_to_axes

if TYPE_CHECKING:
    from collections.abc import Sequence

    from matplotlib.axes import Axes
    from matplotlib.legend import Legend
    from matplotlib.patches import Patch
    from matplotlib.text import Text

__all__ = ["corner_note", "legend_below"]


def corner_note(ax: Axes, text: str, *, color: str) -> Text:
    """Write a small note in the top right corner of the axes (on two lines if it is wider).

    Parameters
    ----------
    ax
        The axes.
    text
        The note (see :func:`pyxtviz.style.labels.sample_note`).
    color
        Colour of the text, usually ``theme.muted``.

    Returns
    -------
    matplotlib.text.Text
        The text that was added.
    """
    note = ax.text(
        0.99,
        0.97,
        text,
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize="small",
        color=color,
    )
    return wrap_to_axes(note, ax)


def legend_below(ax: Axes, handles: Sequence[Patch]) -> Legend:
    """Put a key of coloured patches under the axes, below the label of the x axis.

    The key is set below the tick labels and the label, at a distance that follows the size of the
    font of the theme (a fixed share of the height of the axes would leave a gap on a tall figure
    and run into the label on a short one).

    Parameters
    ----------
    ax
        The axes.
    handles
        The patches of the key (a category of a map: a coloured square, with its label).

    Returns
    -------
    matplotlib.legend.Legend
        The key that was added.
    """
    import matplotlib
    from matplotlib.font_manager import FontProperties
    from matplotlib.transforms import ScaledTranslation

    size = FontProperties(size=matplotlib.rcParams["axes.labelsize"]).get_size_in_points()
    below = (3.1 * size + 8.0) / 72.0  # tick labels, label, their spaces and a margin, in inches
    return ax.legend(
        handles=list(handles),
        loc="upper center",
        bbox_to_anchor=(0.5, 0.0),
        bbox_transform=ax.transAxes + ScaledTranslation(0.0, -below, ax.figure.dpi_scale_trans),
        ncol=max(1, len(handles)),
        fontsize="small",
        frameon=False,
    )
