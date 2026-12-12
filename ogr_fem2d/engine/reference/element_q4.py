# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The four-node (bilinear) quadrilateral, isoparametric (spec 021, D2).

Source: Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1:

* local coordinates (xi, eta) on the square -1 <= xi, eta <= 1, node a at
  (xi_a, eta_a), xi_0 = xi xi_a, eta_0 = eta eta_a: §8.6, Eq. (8.21), p. 173;
* the shape functions, Eq. (8.22), p. 173: N_a = (1 + xi_0)(1 + eta_0) / 4,
  the product of the linear Lagrange polynomials (§8.5): unity at node a,
  zero at the others, linear along every side;
* node order, Fig. 8.10, p. 175: the corners 1, 2, 3, 4 anticlockwise from
  (-1, -1); here 0, 1, 2, 3, side k from corner k to corner k + 1 (mod 4),
  as the triangles (``loads.side_nodes``);
* isoparametric mapping, Chapter 9; quadrature, the 2 x 2 rule of Table 9.1
  (``quadrature.GAUSS_2X2``), the standard one of this element (de Souza
  Neto, Peric and Owen 2008, §4.1.3, p. 92: "the four-point (2 x 2) Gauss
  quadrature is usually adopted for this element"). With one point it is
  singular (Zienkiewicz and Taylor 2000, Fig. 9.14).

The derivatives are ours, from differentiating Eq. (8.22):
dN_a/dxi = xi_a (1 + eta_0) / 4, dN_a/deta = eta_a (1 + xi_0) / 4.

Everything else is the isoparametric element of ``triangle.py`` (which, the
name notwithstanding, takes any shape): B, the stiffness, the forces. What a
shape tells it, besides its functions: ``NODES_L``, the local coordinates of
its nodes; ``CORNERS``; ``DIVISOR``, 1 here (the square has area 4 and the
weights of Table 9.1 add up to 4, so int f dA = sum_g w_g f det J);
``CENTRE``, where Newton starts when the map is inverted; ``local_of`` and
``outside`` (``loads.local_coordinates``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

#: The local coordinates of the four nodes, Fig. 8.10.
NODES_L = ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
CORNERS = 4
#: int f dA = sum_g w_g f det J / DIVISOR (``triangle.weight``)
DIVISOR = 1.0
#: the two coordinates of Newton's method where it starts (the centre)
CENTRE = (0.0, 0.0)


def local_of(xi: float, eta: float) -> tuple[float, float]:
    """The local coordinates of the point (xi, eta) of the map: themselves."""
    return (xi, eta)


def outside(local) -> float:
    """How far the point is out of the element, in local coordinates: >0
    outside, <=0 inside (max(|xi|, |eta|) - 1)."""
    return max(abs(local[0]), abs(local[1])) - 1.0


def shape_functions(xi: float, eta: float) -> list[float]:
    """N_1..N_4 at (xi, eta), Eq. (8.22)."""
    return [0.25 * (1.0 + xi * xa) * (1.0 + eta * ea) for xa, ea in NODES_L]


def shape_derivatives_local(xi: float, eta: float) -> list[tuple[float, float]]:
    """(dN/dxi, dN/deta) of the four functions."""
    return [(0.25 * xa * (1.0 + eta * ea), 0.25 * ea * (1.0 + xi * xa)) for xa, ea in NODES_L]
