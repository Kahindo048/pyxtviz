"""Drawing primitives shared by the figures (layer 4): time axes, direct labels, notes, facets.

A figure of ``kinds/`` computes with ``data/`` and draws with these pieces, so that two figures
that show the same thing (a time axis, a note under the figure) show it the same way.  Every
primitive takes the ``Axes`` to draw on and reads its sizes from the settings of matplotlib in
force (the theme), never from a number of its own.
"""
