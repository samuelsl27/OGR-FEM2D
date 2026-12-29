# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The integration rules of the elements, in one place (spec 002, T3 and D1;
the quadrilaterals, spec 021, D3).

Source: Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element
Method*, 5th ed., vol. 1, §9.10, Table 9.2, p. 222 ("numerical integration
formulae for triangles", after Hammer et al. and Felippa). Each rule is a
list of points in area coordinates (L1, L2, L3) with their weights; the
weights add up to one, so over a straight triangle of area A

    int f dA = A sum_g w_g f(L_g),

and over a mapped one sum_g w_g f(L_g) det J(L_g) / 2 (element_t6).

The three rules used (D1):

* LINEAR, the centroid, weight 1: exact for degree 1, error O(h^2). The
  triangle of three nodes, in plane strain and in axisymmetry;
* QUADRATIC, the three mid-side points (1/2, 1/2, 0), (0, 1/2, 1/2),
  (1/2, 0, 1/2), weight 1/3 each: exact for degree 2, error O(h^3). The
  six-node triangle in plane strain, as validated in spec 001 (same points,
  same order);
* QUINTIC, seven interior points: the centroid, weight 0.225; three points
  (alpha1, beta1, beta1) and permutations, weight 0.1323941527; three
  (alpha2, beta2, beta2), weight 0.1259391805; with alpha1 = 0.0597158717,
  beta1 = 0.4701420641, alpha2 = 0.7974269853, beta2 = 0.1012865073 (ten
  decimals, as printed). Exact for degree 5, error O(h^6). The six-node
  triangle in axisymmetry, because no point lies on a side, so none on the
  axis where N_i / r cannot be evaluated (D1).

The quintic coordinates and weights are written here in closed form,

    alpha1 = (9 - 2 sqrt 15) / 21,   beta1 = (6 + sqrt 15) / 21,
    alpha2 = (9 + 2 sqrt 15) / 21,   beta2 = (6 - sqrt 15) / 21,
    w1 = (155 + sqrt 15) / 1200,     w2 = (155 - sqrt 15) / 1200,

so that the rule is exact to rounding and not to the ten decimals of the
table (whose weights add up to 0.9999999996). The closed form is not
printed in the source: it is the rule the table truncates (the table cuts
at the tenth decimal, it does not round: alpha2 = 0.79742698535... is
printed 0.7974269853, w1 = 0.13239415278... is printed 0.1323941527), and
the tests check it both ways, against every printed digit and against the
exact integral of every monomial up to degree 5 (Eq. 8.38, p. 183).

The cubic rule of the table (four points, one weight negative, -27/48) is
not used, and is not here.

The quadrilaterals (spec 021, D3): Gauss-Legendre in each direction, §9.8.2
and §9.9, Table 9.1, p. 220, and the product rule over the square of Eq.
(9.40), p. 220,

    int_{-1}^{1} int_{-1}^{1} f d xi d eta = sum_i sum_j H_i H_j f(xi_j, eta_i).

GAUSS_2X2, n = 2: the abscissae +-1/sqrt(3) and the weights 1.000 (as
printed); exact for every monomial xi^p eta^q with p, q <= 3. The points are
local coordinates (xi, eta) and the weights add up to 4, the area of the
square: over a mapped element int f dA = sum_g w_g f det J (the divisor of
the triangles, 2, is 1 here; ``triangle.weight``). Their order is that of
the corners of the element (Zienkiewicz and Taylor 2000, Fig. 8.10): (-, -),
(+, -), (+, +), (-, +). It is the standard rule of the four-node
quadrilateral and the reduced one of the eight-node (de Souza Neto, Peric
and Owen 2008, §4.1.3, pp. 92-93), the one the sources of plasticity use for
both; with it the quadratic quadrilateral loses no order of convergence
(Zienkiewicz and Taylor 2000, §9.11.2, p. 224).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

Point = tuple[float, ...]


@dataclass(frozen=True)
class Rule:
    """A rule of Table 9.2 (or 9.1): its name, the polynomial degree it
    integrates exactly (in each direction, for the square), and its points
    (local coordinates, weight): (L1, L2, L3) on a triangle, (xi, eta) on
    the square."""
    name: str
    degree: int
    points: tuple[tuple[Point, float], ...]

    def __len__(self) -> int:
        return len(self.points)


THIRD = 1.0 / 3.0

LINEAR = Rule("linear", 1, (((THIRD, THIRD, THIRD), 1.0),))

QUADRATIC = Rule("quadratic", 2, (((0.5, 0.5, 0.0), THIRD),
                                  ((0.0, 0.5, 0.5), THIRD),
                                  ((0.5, 0.0, 0.5), THIRD)))

_R15 = math.sqrt(15.0)
ALPHA1, BETA1 = (9.0 - 2.0 * _R15) / 21.0, (6.0 + _R15) / 21.0
ALPHA2, BETA2 = (9.0 + 2.0 * _R15) / 21.0, (6.0 - _R15) / 21.0
W0, W1, W2 = 0.225, (155.0 + _R15) / 1200.0, (155.0 - _R15) / 1200.0

#: points a to g of the table, in its order
QUINTIC = Rule("quintic", 5, (
    ((THIRD, THIRD, THIRD), W0),
    ((ALPHA1, BETA1, BETA1), W1), ((BETA1, ALPHA1, BETA1), W1), ((BETA1, BETA1, ALPHA1), W1),
    ((ALPHA2, BETA2, BETA2), W2), ((BETA2, ALPHA2, BETA2), W2), ((BETA2, BETA2, ALPHA2), W2),
))

#: Table 9.1, n = 2 (spec 021, D3): +-1/sqrt(3), weight 1, in each direction
GAUSS_ABSCISSA = 1.0 / math.sqrt(3.0)
_G = GAUSS_ABSCISSA
GAUSS_2X2 = Rule("gauss_2x2", 3, (((-_G, -_G), 1.0), ((_G, -_G), 1.0),
                                  ((_G, _G), 1.0), ((-_G, _G), 1.0)))

#: Table 9.1, n = 3 (spec 028, D6): +-sqrt(0.6), weight 5/9, and 0, weight 8/9, in each
#: direction; exact for every monomial xi^p eta^q with p, q <= 5. For the mass of the
#: quadrilaterals and, on request, for all of Q8 (spec 038, D15): N^2 is of degree 4 in each direction (5 with the radius)
_S = math.sqrt(0.6)
GAUSS_3 = ((-_S, 5.0 / 9.0), (0.0, 8.0 / 9.0), (_S, 5.0 / 9.0))
GAUSS_3X3 = Rule("gauss_3x3", 5, tuple(((x, y), wx * wy) for y, wy in GAUSS_3
                                       for x, wx in GAUSS_3))

#: Table 9.1 as printed for n = 2, for the tests: (abscissa, weight)
PRINTED_GAUSS_2 = (0.577350269189626, 1.000000000000000)

#: Table 9.2 as printed, for the tests: (alpha1, beta1, alpha2, beta2, w0, w1, w2)
PRINTED_QUINTIC = (0.0597158717, 0.4701420641, 0.7974269853, 0.1012865073,
                   0.2250000000, 0.1323941527, 0.1259391805)

#: The two analyses (model.py re-exports them).
PLANE_STRAIN, AXISYMMETRIC = "plane_strain", "axisymmetric"


def rule_for(nodes_per_element: int, analysis: str, full: bool = False) -> Rule:
    """The rule of each element and analysis (spec 002, D1; the
    quadrilaterals, spec 021, D3: 2 x 2 in both analyses, every point inside
    the element, so none on the axis). ``full`` (spec 038, D15) is the 3 x 3
    rule of the eight-node quadrilateral, exact for its stiffness when it is
    a parallelogram: with it a lone element has no mode without energy but
    the three of the rigid body (Zienkiewicz and Taylor 2000, Fig. 10.5);
    the other elements have one rule each."""
    if full:
        if nodes_per_element == 8 and analysis in (PLANE_STRAIN, AXISYMMETRIC):
            return GAUSS_3X3
        raise ValueError("the complete integration (3 x 3) is of the eight-node quadrilateral, "
                         f"not of {nodes_per_element}-node elements in {analysis!r}")
    if nodes_per_element in (4, 8) and analysis in (PLANE_STRAIN, AXISYMMETRIC):
        return GAUSS_2X2
    if nodes_per_element == 3 and analysis in (PLANE_STRAIN, AXISYMMETRIC):
        return LINEAR
    if nodes_per_element == 6 and analysis == PLANE_STRAIN:
        return QUADRATIC
    if nodes_per_element == 6 and analysis == AXISYMMETRIC:
        return QUINTIC
    raise ValueError(f"no rule for {nodes_per_element}-node elements in {analysis!r}")


def mass_rule(nodes_per_element: int) -> Rule:
    """The rule of the consistent mass (spec 028, D6), exact for N^T N over an
    element with straight sides in both analyses: the quintic one on a triangle (N^2
    is of degree 4 with six nodes, 5 with the radius), 3 x 3 on a quadrilateral."""
    if nodes_per_element in (3, 6):
        return QUINTIC
    if nodes_per_element in (4, 8):
        return GAUSS_3X3
    raise ValueError(f"no rule of mass for {nodes_per_element}-node elements")
