"""Colour vision deficiency: simulate it and measure how far apart colours stay (layer 2).

Used to check the palettes automatically (:func:`report`): a palette that claims to be readable by
colour-blind people must keep its colours apart under the three simulations.  No dependency
beyond numpy, and no matplotlib.

Sources, read on 18/11/2026:

* the matrices of the simulation (full severity, 1.0) are Table 1 of the project page of Machado,
  Oliveira and Fernandes, *A physiologically-based model for simulation of color vision
  deficiency*, IEEE TVCG 15(6), 2009 (https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/
  CVD_Simulation.html).  The page does not say in which colour space they act; they are applied
  here, as is usual, to **linear** sRGB (their rows sum to 1, so a grey stays grey).  The paper
  itself could not be read: this is not confirmed at the source;
* the sRGB transfer function and the matrix to CIE XYZ (D65) are those of the article "sRGB" of
  Wikipedia (which quotes the 4-digit coefficients of IEC 61966-2-1 as exact);
* the distance is the Euclidean distance in CIELAB (CIE 1976), the simplest of the colour
  differences; it is not CIEDE2000.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np
from pyxtpanel.extend import FloatArray

__all__ = [
    "DEFICIENCIES",
    "CvdReport",
    "delta_e",
    "lightness",
    "report",
    "simulate",
    "to_lab",
]

#: Full-severity simulation matrices of Machado, Oliveira and Fernandes (2009), Table 1.
_MACHADO: Final[dict[str, FloatArray]] = {
    "protan": np.array(
        [
            [0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998],
        ]
    ),
    "deutan": np.array(
        [
            [0.367322, 0.860646, -0.227968],
            [0.280085, 0.672501, 0.047413],
            [-0.011820, 0.042940, 0.968881],
        ]
    ),
    "tritan": np.array(
        [
            [1.255528, -0.076749, -0.178779],
            [-0.078411, 0.930809, 0.147602],
            [0.004733, 0.691367, 0.303900],
        ]
    ),
}
#: The deficiencies simulated, besides normal vision.
DEFICIENCIES: Final = ("protan", "deutan", "tritan")

#: Linear sRGB to CIE XYZ (D65) and the white point, from the article "sRGB" of Wikipedia.
_XYZ: Final = np.array(
    [[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]
)
_WHITE: Final = np.array([0.9505, 1.0, 1.0890])
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def _rgb(colors: Sequence[str]) -> FloatArray:
    """Return ``(n, 3)`` gamma-encoded sRGB in [0, 1] from ``#rrggbb`` strings."""
    for colour in colors:
        if not _HEX.fullmatch(colour):
            raise ValueError(f"{colour!r} is not a colour written #rrggbb")
    return np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in colors]) / 255.0


def _linear(rgb: FloatArray) -> FloatArray:
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def _encode(linear: FloatArray) -> FloatArray:
    clipped = np.clip(linear, 0.0, 1.0)
    return np.where(clipped <= 0.0031308, 12.92 * clipped, 1.055 * clipped ** (1 / 2.4) - 0.055)


def simulate(colors: Sequence[str], deficiency: str | None) -> FloatArray:
    """Return the colours as a person with the given deficiency sees them (sRGB in [0, 1]).

    Parameters
    ----------
    colors
        Colours written ``#rrggbb``.
    deficiency
        ``"protan"``, ``"deutan"`` or ``"tritan"`` (full severity), or ``None`` for normal vision.

    Returns
    -------
    numpy.ndarray
        ``(n, 3)`` gamma-encoded sRGB, clipped to the gamut.

    Raises
    ------
    ValueError
        If a colour is not written ``#rrggbb`` or the deficiency is unknown.
    """
    rgb = _rgb(colors)
    if deficiency is None:
        return rgb
    if deficiency not in _MACHADO:
        raise ValueError(f"unknown deficiency {deficiency!r}; use one of {DEFICIENCIES}")
    simulated = _linear(rgb) @ _MACHADO[deficiency].T
    out: FloatArray = _encode(simulated)
    return out


def to_lab(rgb: FloatArray) -> FloatArray:
    """Return CIELAB (D65) of ``(n, 3)`` gamma-encoded sRGB in [0, 1].

    Parameters
    ----------
    rgb
        ``(n, 3)`` sRGB.

    Returns
    -------
    numpy.ndarray
        ``(n, 3)`` array of ``L*``, ``a*``, ``b*``.
    """
    xyz = (_linear(rgb) @ _XYZ.T) / _WHITE
    epsilon, kappa = 216 / 24389, 24389 / 27
    f = np.where(xyz > epsilon, np.cbrt(xyz), (kappa * xyz + 16) / 116)
    lab: FloatArray = np.stack(
        [116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], axis=1
    )
    return lab


def lightness(rgb: FloatArray) -> FloatArray:
    """Return ``L*`` of ``(n, 3)`` sRGB.

    Parameters
    ----------
    rgb
        ``(n, 3)`` sRGB in [0, 1].

    Returns
    -------
    numpy.ndarray
        ``(n,)`` lightness, 0 (black) to 100 (white).
    """
    result: FloatArray = to_lab(rgb)[:, 0]
    return result


def delta_e(rgb: FloatArray) -> FloatArray:
    """Return the CIE 1976 colour difference between every pair of colours.

    Parameters
    ----------
    rgb
        ``(n, 3)`` sRGB in [0, 1].

    Returns
    -------
    numpy.ndarray
        ``(n, n)`` symmetric matrix of distances in CIELAB.
    """
    lab = to_lab(rgb)
    gap: FloatArray = np.linalg.norm(lab[:, None, :] - lab[None, :, :], axis=2)
    return gap


@dataclass(frozen=True)
class CvdReport:
    """How a list of colours holds up under the three deficiencies.

    Attributes
    ----------
    closest
        For normal vision and each deficiency, the smallest colour difference (CIE 1976) between
        two of the colours.
    lightness
        For normal vision and each deficiency, ``L*`` of each colour, in order.
    """

    closest: dict[str, float]
    lightness: dict[str, FloatArray]

    @property
    def worst(self) -> float:
        """The smallest of the closest differences, over normal vision and the deficiencies."""
        return min(self.closest.values())


def report(colors: Sequence[str]) -> CvdReport:
    """Measure a list of colours under normal vision and the three deficiencies.

    Parameters
    ----------
    colors
        Colours written ``#rrggbb`` (at least two).

    Returns
    -------
    CvdReport
        The closest pair and the lightness of each colour, for each way of seeing.

    Raises
    ------
    ValueError
        If there are fewer than two colours or one is not written ``#rrggbb``.
    """
    if len(colors) < 2:
        raise ValueError("a palette needs at least two colours")
    closest: dict[str, float] = {}
    lightnesses: dict[str, FloatArray] = {}
    for name in ("normal", *DEFICIENCIES):
        seen = simulate(colors, None if name == "normal" else name)
        gaps = delta_e(seen)
        closest[name] = float(np.min(gaps[np.triu_indices(len(colors), k=1)]))
        lightnesses[name] = lightness(seen)
    return CvdReport(closest=closest, lightness=lightnesses)
