# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The eight-node (quadratic, serendipity) quadrilateral, isoparametric (spec
021, D2).

Source: Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1, §8.6, Eq. (8.23) and Fig. 8.10, pp. 174-175, with
xi_0 = xi xi_a, eta_0 = eta eta_a (Eq. 8.21):

* corner nodes, N_a = (1 + xi_0)(1 + eta_0)(xi_0 + eta_0 - 1) / 4;
* mid-side nodes with xi_a = 0, N_a = (1 - xi^2)(1 + eta_0) / 2;
* mid-side nodes with eta_a = 0, N_a = (1 + xi_0)(1 - eta^2) / 2;
* node order of Fig. 8.10: the corners 1, 2, 3, 4 anticlockwise from (-1, -1),
  then 5 (between 1 and 2), 6 (2-3), 7 (3-4), 8 (4-1). Here 0 to 7: the
  mid-side node of side k (from corner k to k + 1, mod 4) is node 4 + k, as
  the six-node triangle has it at 3 + k.

The derivatives are ours, from differentiating Eq. (8.23):

* corners: dN/dxi = xi_a (1 + eta_0)(2 xi_0 + eta_0) / 4,
  dN/deta = eta_a (1 + xi_0)(xi_0 + 2 eta_0) / 4;
* xi_a = 0: dN/dxi = -xi (1 + eta_0), dN/deta = eta_a (1 - xi^2) / 2;
* eta_a = 0: dN/dxi = xi_a (1 - eta^2) / 2, dN/deta = -eta (1 + xi_0).

Quadrature: the 2 x 2 rule (``quadrature.GAUSS_2X2``), the REDUCED one of
this element, "almost always used" in elastoplastic analysis in plane
strain and axisymmetry, against volumetric locking (de Souza Neto, Peric and
Owen 2008, §4.1.3, pp. 92-93; Griffiths and Lane 1999, p. 388), and enough
not to lose the order of convergence (Zienkiewicz and Taylor 2000, §9.11.2).
One element alone with it has a mode of zero energy (Fig. 10.5, p. 256;
Fig. 9.14, p. 225: 2 x 8 - 3 = 13 unknowns against 4 x 3 = 12 relations),
which disappears when two or more are assembled.

What a shape tells ``triangle.py`` besides its functions, as the
four-node quadrilateral (``element_q4``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

#: The local coordinates of the eight nodes, Fig. 8.10.
NODES_L = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0),
           (0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0))
CORNERS = 4
DIVISOR = 1.0
CENTRE = (0.0, 0.0)


def local_of(xi: float, eta: float) -> tuple[float, float]:
    """The local coordinates of the point (xi, eta) of the map: themselves."""
    return (xi, eta)


def outside(local) -> float:
    """How far the point is out of the element: max(|xi|, |eta|) - 1."""
    return max(abs(local[0]), abs(local[1])) - 1.0


def shape_functions(xi: float, eta: float) -> list[float]:
    """N_1..N_8 at (xi, eta), Eq. (8.23)."""
    out = []
    for xa, ea in NODES_L:
        x0, e0 = xi * xa, eta * ea
        if xa != 0.0 and ea != 0.0:
            out.append(0.25 * (1.0 + x0) * (1.0 + e0) * (x0 + e0 - 1.0))
        elif xa == 0.0:
            out.append(0.5 * (1.0 - xi * xi) * (1.0 + e0))
        else:
            out.append(0.5 * (1.0 + x0) * (1.0 - eta * eta))
    return out


def shape_derivatives_local(xi: float, eta: float) -> list[tuple[float, float]]:
    """(dN/dxi, dN/deta) of the eight functions."""
    out = []
    for xa, ea in NODES_L:
        x0, e0 = xi * xa, eta * ea
        if xa != 0.0 and ea != 0.0:
            out.append((0.25 * xa * (1.0 + e0) * (2.0 * x0 + e0),
                        0.25 * ea * (1.0 + x0) * (x0 + 2.0 * e0)))
        elif xa == 0.0:
            out.append((-xi * (1.0 + e0), 0.5 * ea * (1.0 - xi * xi)))
        else:
            out.append((0.5 * xa * (1.0 - eta * eta), -eta * (1.0 + x0)))
    return out
