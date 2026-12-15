# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The beam of the liners (spec 013, D1, D2, D5, D6, D8, D10): its section,
elastic or by layers, and its two elements, Euler-Bernoulli and Timoshenko,
in small displacements. The formulation, with its sources and the
convention, is in docs/motor/vigas.md; this module is the reference, plain
Python written to be read, and every variant of the engine uses it (D11).

Sources:

* Crisfield, M. A. (1991). *Non-linear Finite Element Analysis of Solids
  and Structures*, vol. 1, Wiley, chapter 7. The Euler-Bernoulli
  (Kirchhoff) element of two nodes, §7.2.1-7.2.2 and §7.2.6: the axial
  strain constant, u_l / l (Eq. 7.55); the rigid rotation alpha (Eq. 7.66)
  and the local slopes theta_l = theta - alpha (Eq. 7.57); the cubic
  deflection (Eq. 7.82) and the curvature (Eq. 7.84)
  chi = [(-1 + 3 xi) theta_l1 + (1 + 3 xi) theta_l2] / l, M = EI chi
  (Eq. 7.85), whose stiffness is (EI / l) [[4, 2], [2, 4]] (Eq. 7.87). The
  Timoshenko beam, §7.1.4: the rotation of the section a variable of its
  own, the shear strain gamma = dw/dx + theta with the book's theta (of the
  sign opposite to ours, Fig. 7.4), chi = dtheta/dx, and "'GA' ... a
  shape-function factor for shear (5/6 for a rectangular section)";
  quadratic functions with two-point integration, "very acceptable
  solutions" (§7.1.5); the isoparametric element of any order, which with
  linear functions and one point is the element of two nodes (§7.4.1). The
  material non-linearity, §7.1.2, Eqs. (7.26)-(7.30): integration through
  the depth with the tangent E of every point, "'EA'", "'EX'", "'EI'", the
  points keeping their stresses. Small displacements: the B of every point
  is that of the initial geometry, and the initial-stress terms of the book
  are dropped.
* de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008). *Computational
  Methods for Plasticity*, Wiley: the uniaxial elastoplastic law, §6.2, Box
  6.1 (perfect: H = 0), with two limits, tension and compression; its
  elastic predictor and return, §7.2.3, Box 7.1. The law of every layer.
* Schwartz, C. W. and Einstein, H. H. (1980), report UMTA-MA-06-0100-80-4,
  Eqs. (2.1)-(2.2): the support in plane strain, E / (1 - nu^2).
* Zienkiewicz, O. C. and Taylor, R. L. (2000), vol. 1, Eq. (2.15): the
  consistent forces of a load, int N^T q ds, with the beam's own functions.

The convention (D2): at a point, e is the tangent (from the first node to the
last), n = (-e_y, e_x), rotations anticlockwise, s the length from the first
node. Generalised strains: the axial eps0, the curvature chi = dtheta/ds and
the shear gamma; a fibre at y along n stretches eps0 - y chi. N = int sigma
dA (tension positive), M = -int sigma y dA (= EI chi elastic: positive when
it pulls the face on the right, -n), Q = kappa G A gamma; V = dM/ds.

The section (D5, D6): components centred on the axis of the beam, each with
E and nu (modulus E / (1 - nu^2) in plane strain), and a thickness (a
rectangle one metre wide: A = t, I = t^3 / 12) or its A and I. A component
with a strength in tension and in compression is divided into ``layers``
layers of equal thickness, at their mid points, each with the uniaxial law;
an elastic one keeps its own N and M. All share eps0, chi and gamma (rigid
connection), so their parts of N and M follow.

Element dofs: (u1, v1, theta1, u2, v2, theta2[, u3, v3, theta3]); a beam of
three nodes (Timoshenko on a side of a six-node triangle) has them FIRST,
MIDDLE, LAST, the order of the side (loads.side_nodes).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .loads import GAUSS_LEGENDRE_10

EULER_BERNOULLI, TIMOSHENKO = "euler_bernoulli", "timoshenko"
FORMULATIONS = (EULER_BERNOULLI, TIMOSHENKO)
#: Crisfield (1991), §7.1.4: the shear factor of a rectangular section
SHEAR_FACTOR = 5.0 / 6.0
#: the layers of a plastic component when none are given: the program of
#: reference's (D04 of the interface analysis); they change the result
#: (the elastic EI of n layers is 1 - 1/n^2 of t^3/12) and go with it
DEFAULT_LAYERS = 100

Point = tuple[float, float]
_ROOT3 = 1.0 / math.sqrt(3.0)
#: Gauss-Legendre with one and two points on [-1, 1]
GAUSS_1 = ((0.0, 2.0),)
GAUSS_2 = ((-_ROOT3, 1.0), (_ROOT3, 1.0))


# ------------------------------------------------------------- the section
@dataclass(frozen=True)
class Component:
    """One component of a section, per metre in plane strain: E and nu; a
    thickness, or an area and an inertia; strengths in tension and in
    compression (both positive, or neither: elastic); its unit weight."""
    young: float
    poisson: float
    thickness: float | None = None
    area: float | None = None
    inertia: float | None = None
    tension: float | None = None
    compression: float | None = None
    unit_weight: float = 0.0

    @property
    def plastic(self) -> bool:
        return self.tension is not None

    @property
    def modulus(self) -> float:
        """E / (1 - nu^2), the support in plane strain (D5)."""
        return self.young / (1.0 - self.poisson * self.poisson)

    @property
    def shear_modulus(self) -> float:
        return self.young / (2.0 * (1.0 + self.poisson))

    @property
    def a(self) -> float:
        return self.thickness if self.thickness is not None else self.area

    @property
    def i(self) -> float:
        if self.thickness is not None:
            return self.thickness ** 3 / 12.0
        return self.inertia


@dataclass(frozen=True)
class Section:
    """A section: its components, the formulation of its beams and the
    layers of its plastic components."""
    components: tuple[Component, ...]
    formulation: str = EULER_BERNOULLI
    layers: int = DEFAULT_LAYERS

    @property
    def weight(self) -> float:
        """Its weight per unit length, sum gamma_i A_i (D8)."""
        return sum(c.unit_weight * c.a for c in self.components)

    @property
    def shear_stiffness(self) -> float:
        """kappa G A, sum over the components (Timoshenko); 0 for
        Euler-Bernoulli, which has no shear strain."""
        if self.formulation != TIMOSHENKO:
            return 0.0
        return sum(SHEAR_FACTOR * c.shear_modulus * c.a for c in self.components)


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
               for v in values)


def section_problems(s: Section) -> list[str]:
    """Why a section is not valid (empty when it is)."""
    out = []
    if s.formulation not in FORMULATIONS:
        out.append(f"the formulation {s.formulation!r} is not one of {FORMULATIONS}")
    if not (isinstance(s.layers, int) and not isinstance(s.layers, bool) and s.layers >= 1):
        out.append("the layers are a whole number from 1")
    if not s.components:
        out.append("a section needs a component")
    for k, c in enumerate(s.components):
        where = f"component {k}: "
        if not (_finite(c.young, c.poisson) and c.young > 0.0 and -1.0 < c.poisson < 0.5):
            out.append(where + "needs E > 0 and -1 < nu < 0.5")
        by_thickness = c.thickness is not None
        by_area = c.area is not None or c.inertia is not None
        if by_thickness == by_area:
            out.append(where + "a thickness, or an area and an inertia (one of the two)")
        elif by_thickness and not (_finite(c.thickness) and c.thickness > 0.0):
            out.append(where + "the thickness is a number above 0")
        elif by_area and not (_finite(c.area, c.inertia) and c.area > 0.0 and c.inertia > 0.0):
            out.append(where + "the area and the inertia are numbers above 0")
        if (c.tension is None) != (c.compression is None):
            out.append(where + "the strengths in tension and in compression go together")
        elif c.tension is not None:
            if not (_finite(c.tension, c.compression) and c.tension > 0.0 and c.compression > 0.0):
                out.append(where + "the strengths are numbers above 0")
            if not by_thickness:
                out.append(where + "a plastic component needs a thickness: its layers are of "
                                   "its depth (spec 013, D6)")
        if not (_finite(c.unit_weight) and c.unit_weight >= 0.0):
            out.append(where + "the unit weight is a number from 0")
    return out


def layers_of(c: Component, n: int) -> list[tuple[float, float]]:
    """(y, dA) of the n layers of equal thickness of a component, at their
    mid points, from -t/2 to t/2 along n (D6)."""
    t = c.thickness
    return [(-0.5 * t + (k + 0.5) * t / n, t / n) for k in range(n)]


def state_size(s: Section) -> int:
    """The state of a point of a beam of this section: per component its
    layer stresses (plastic) or its (N_i, M_i) (elastic), then Q."""
    return sum(s.layers if c.plastic else 2 for c in s.components) + 1


@dataclass(frozen=True)
class SectionResult:
    """The response of a section to the strains of a step."""
    n: float
    m: float
    q: float
    tangent: tuple[tuple[float, ...], ...]     # 3 x 3 on (eps0, chi, gamma)
    state: tuple[float, ...]
    yielded: bool
    parts: tuple[tuple[float, float], ...]     # (N_i, M_i) of every component


def update(s: Section, state: tuple[float, ...], d_eps: float, d_chi: float,
           d_gamma: float, d_thermal: float = 0.0) -> SectionResult:
    """The section from the state at the start of the step with the strain
    increments of the whole step (path independent within it, as the points
    of the triangles; de Souza Neto et al. 2008, Box 4.2). Elastic
    components: N_i += E'A d_eps, M_i += E'I d_chi. Plastic ones, every
    layer by Box 7.1 with the law of Box 6.1 (H = 0): the trial
    sigma + E' (d_eps - y d_chi), held between -sigma_c and sigma_t, with
    the tangent E' inside and 0 on a limit; N_i = sum sigma dA,
    M_i = -sum sigma y dA and the tangent EA, EX, EI of Crisfield (1991),
    Eqs. (7.26)-(7.27). Q += kappa G A d_gamma (elastic).

    ``d_thermal``, the free thermal strain of the step at the point (spec
    030, D9), uniform through the depth: every component takes
    d_eps - (1 + nu) d_thermal, the strip of one metre in plane strain
    (Zienkiewicz and Taylor 2000, Eq. 4.28; thermal_strain.beam_factor). With
    nought, the numbers of before, bit for bit."""
    out_state: list[float] = []
    n_total = m_total = 0.0
    ea = ex = ei = 0.0
    yielded = False
    parts = []
    k = 0
    for c in s.components:
        e = c.modulus
        d_axial = d_eps - (1.0 + c.poisson) * d_thermal if d_thermal else d_eps
        if c.plastic:
            n_i = m_i = 0.0
            for y, da in layers_of(c, s.layers):
                sigma = state[k] + e * (d_axial - y * d_chi)
                k += 1
                if sigma > c.tension:
                    sigma, et, yielded = c.tension, 0.0, True
                elif sigma < -c.compression:
                    sigma, et, yielded = -c.compression, 0.0, True
                else:
                    et = e
                out_state.append(sigma)
                n_i += sigma * da
                m_i -= sigma * y * da
                ea += et * da
                ex -= et * y * da
                ei += et * y * y * da
        else:
            n_i = state[k] + e * c.a * d_axial
            m_i = state[k + 1] + e * c.i * d_chi
            k += 2
            out_state += [n_i, m_i]
            ea += e * c.a
            ei += e * c.i
        parts.append((n_i, m_i))
        n_total += n_i
        m_total += m_i
    kga = s.shear_stiffness
    q = state[k] + kga * d_gamma
    out_state.append(q)
    tangent = ((ea, ex, 0.0), (ex, ei, 0.0), (0.0, 0.0, kga))
    return SectionResult(n_total, m_total, q, tangent, tuple(out_state), yielded, tuple(parts))


def elastic_tangent(s: Section) -> tuple[tuple[float, ...], ...]:
    """The tangent of an update with no strain (every layer inside its
    limits or on one, which a zero increment does not pass): the stiffness
    of the first correction of every step."""
    return update(s, (0.0,) * state_size(s), 0.0, 0.0, 0.0).tangent


# ------------------------------------------------------------ the elements
@dataclass(frozen=True)
class BeamPoint:
    """An integration point of a beam: the rows of B on its dofs for eps0,
    chi and gamma, its weight (Gauss weight times ds/dxi) and where it is
    (s, the length from the first node)."""
    b: tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]
    weight: float
    s: float


def nodes_for(formulation: str, n: int) -> bool:
    """Whether a beam of ``formulation`` may have n nodes (D1)."""
    return n == 2 if formulation == EULER_BERNOULLI else n in (2, 3)


def _functions(n: int, xi: float) -> tuple[list[float], list[float]]:
    """h and dh/dxi of a beam of n = 2 or 3 nodes (first, middle, last)."""
    if n == 2:
        return [0.5 * (1.0 - xi), 0.5 * (1.0 + xi)], [-0.5, 0.5]
    return ([0.5 * xi * (xi - 1.0), 1.0 - xi * xi, 0.5 * xi * (xi + 1.0)],
            [xi - 0.5, -2.0 * xi, xi + 0.5])


def point_functions(n: int, formulation: str) -> list[list[float]]:
    """h of the n nodes at every integration point of a beam, in the order of
    ``points``: what interpolates a value of its nodes there (the temperature
    of spec 030, D9)."""
    if not nodes_for(formulation, n):
        raise ValueError(f"a {formulation} beam does not have {n} nodes")
    rule = GAUSS_2 if formulation == EULER_BERNOULLI or n == 3 else GAUSS_1
    return [_functions(n, xi)[0] for xi, _w in rule]


def _frame(xy, xi: float) -> tuple[Point, Point, float]:
    """(e, n, J) at xi: the tangent, the normal on its left and ds/dxi."""
    _h, dh = _functions(len(xy), xi)
    dx = sum(d * p[0] for d, p in zip(dh, xy))
    dy = sum(d * p[1] for d, p in zip(dh, xy))
    j = math.hypot(dx, dy)
    if j <= 0.0:
        raise ValueError("a beam with no length")
    e = (dx / j, dy / j)
    return e, (-e[1], e[0]), j


def _length_to(xy, xi: float) -> float:
    """The length along the beam from its first node to xi."""
    if len(xy) == 2:
        return 0.5 * (xi + 1.0) * math.dist(xy[0], xy[1])
    half = 0.5 * (xi + 1.0)
    return sum(half * w * _frame(xy, -1.0 + half * (t + 1.0))[2] for t, w in GAUSS_LEGENDRE_10)


def length(xy) -> float:
    return _length_to(xy, 1.0)


def points(xy, formulation: str) -> list[BeamPoint]:
    """The integration points of a beam with nodes at ``xy`` (D1):
    Euler-Bernoulli, two Gauss points; Timoshenko, reduced integration, one
    point with two nodes and two with three (Crisfield 1991, §7.1.5,
    §7.4.1)."""
    n = len(xy)
    if not nodes_for(formulation, n):
        raise ValueError(f"a {formulation} beam does not have {n} nodes")
    out = []
    if formulation == EULER_BERNOULLI:
        e, nn, _j = _frame(xy, 0.0)
        ln = math.dist(xy[0], xy[1])
        b_eps = (-e[0] / ln, -e[1] / ln, 0.0, e[0] / ln, e[1] / ln, 0.0)
        # alpha = n . (d2 - d1) / l (Eq. 7.66)
        b_alpha = (-nn[0] / ln, -nn[1] / ln, 0.0, nn[0] / ln, nn[1] / ln, 0.0)
        for xi, w in GAUSS_2:
            c1, c2 = (-1.0 + 3.0 * xi) / ln, (1.0 + 3.0 * xi) / ln
            # chi = [(-1 + 3 xi) theta1 + (1 + 3 xi) theta2 - 6 xi alpha] / l (Eq. 7.84)
            b_chi = tuple(-6.0 * xi / ln * ba for ba in b_alpha)
            b_chi = b_chi[:2] + (c1,) + b_chi[3:5] + (c2,)
            out.append(BeamPoint((b_eps, b_chi, (0.0,) * 6), w * 0.5 * ln,
                                 _length_to(xy, xi)))
        return out
    for xi, w in (GAUSS_1 if n == 2 else GAUSS_2):
        h, dh = _functions(n, xi)
        e, nn, j = _frame(xy, xi)
        b_eps, b_chi, b_gam = [], [], []
        for a in range(n):
            g = dh[a] / j
            b_eps += [e[0] * g, e[1] * g, 0.0]
            b_gam += [nn[0] * g, nn[1] * g, -h[a]]       # gamma = n . du/ds - theta
            b_chi += [0.0, 0.0, g]                        # chi = dtheta/ds
        out.append(BeamPoint((tuple(b_eps), tuple(b_chi), tuple(b_gam)), w * j,
                             _length_to(xy, xi)))
    return out


def strains(p: BeamPoint, du) -> tuple[float, float, float]:
    """(eps0, chi, gamma) of a displacement of the element's dofs."""
    return tuple(sum(b * d for b, d in zip(row, du)) for row in p.b)


def internal_forces(pts: list[BeamPoint], forces) -> list[float]:
    """int B^T (N, M, Q) ds of an element, its dofs, with ``forces`` the
    (N, M, Q) of every point."""
    out = [0.0] * len(pts[0].b[0])
    for p, (n, m, q) in zip(pts, forces):
        for k in range(len(out)):
            out[k] += p.weight * (p.b[0][k] * n + p.b[1][k] * m + p.b[2][k] * q)
    return out


def stiffness(pts: list[BeamPoint], tangents) -> list[list[float]]:
    """int B^T D B ds of an element, D the tangent of every point."""
    m = len(pts[0].b[0])
    k = [[0.0] * m for _ in range(m)]
    for p, d in zip(pts, tangents):
        db = [[sum(d[r][c] * p.b[c][j] for c in range(3)) for j in range(m)] for r in range(3)]
        for i in range(m):
            bi = (p.b[0][i], p.b[1][i], p.b[2][i])
            if not any(bi):
                continue
            for j in range(m):
                k[i][j] += p.weight * (bi[0] * db[0][j] + bi[1] * db[1][j] + bi[2] * db[2][j])
    return k


def _displacement_rows(xy, formulation: str, xi: float) -> tuple[list[float], list[float]]:
    """The rows (for u_x and u_y) of the displacement at xi on the element's
    dofs: Euler-Bernoulli, the rigid part plus the cubic deflection of
    Crisfield (1991), Eq. (7.82), along n; Timoshenko, the functions h."""
    n = len(xy)
    if formulation == EULER_BERNOULLI:
        _e, nn, _j = _frame(xy, 0.0)
        ln = math.dist(xy[0], xy[1])
        g1 = ln / 8.0 * (xi * xi - 1.0) * (xi - 1.0)
        g2 = ln / 8.0 * (xi * xi - 1.0) * (xi + 1.0)
        a1, a2 = 0.5 * (1.0 - xi), 0.5 * (1.0 + xi)
        c = (g1 + g2) / ln          # the deflection less g1 th1 + g2 th2 is -(g1 + g2) alpha
        rows = []
        for comp in (0, 1):
            row = [0.0] * 6
            for k in (0, 1):
                unit = 1.0 if k == comp else 0.0
                # d u / d d1_k = a1 delta + n_comp (g1 + g2)/l n_k; d2 with -
                row[k] = a1 * unit + nn[comp] * c * nn[k]
                row[3 + k] = a2 * unit - nn[comp] * c * nn[k]
            row[2] = g1 * nn[comp]
            row[5] = g2 * nn[comp]
            rows.append(row)
        return rows[0], rows[1]
    h, _dh = _functions(n, xi)
    rx, ry = [0.0] * (3 * n), [0.0] * (3 * n)
    for a in range(n):
        rx[3 * a], ry[3 * a + 1] = h[a], h[a]
    return rx, ry


def load_forces(xy, formulation: str, start: Point, end: Point) -> list[float]:
    """int N^T q ds of a load per unit length (q_x, q_y), linear in xi from
    ``start`` at the first node to ``end`` at the last (Zienkiewicz and
    Taylor 2000, Eq. 2.15), with ten Gauss points (exact on a straight beam:
    the cubic deflection times a linear load is of degree four)."""
    m = 3 * len(xy)
    out = [0.0] * m
    for xi, w in GAUSS_LEGENDRE_10:
        _e, _n, j = _frame(xy, xi)
        t = 0.5 * (xi + 1.0)
        qx = (1.0 - t) * start[0] + t * end[0]
        qy = (1.0 - t) * start[1] + t * end[1]
        rx, ry = _displacement_rows(xy, formulation, xi)
        for k in range(m):
            out[k] += w * j * (rx[k] * qx + ry[k] * qy)
    return out


def end_frames(xy) -> tuple[tuple[Point, Point], tuple[Point, Point]]:
    """((e, n) at the first node, (e, n) at the last)."""
    first, last = _frame(xy, -1.0), _frame(xy, 1.0)
    return (first[0], first[1]), (last[0], last[1])


def end_forces(xy, forces) -> tuple[float, float, float, float, float, float]:
    """(N, V, M) at the first node and at the last of an element from S, the
    forces of its nodes on it (its internal forces less its own loads, in
    its dofs): with S_s = S . e and S_n = S . n of each end,
    N = -S_s, V = S_n, M = -S_theta at the first node and N = S_s,
    V = -S_n, M = S_theta at the last (the equilibrium of the part of the
    beam before each section; docs/motor/vigas.md)."""
    (ea, na), (eb, nb) = end_frames(xy)
    last = 3 * (len(xy) - 1)
    sa, sb = forces[0:3], forces[last:last + 3]
    return (-(sa[0] * ea[0] + sa[1] * ea[1]), sa[0] * na[0] + sa[1] * na[1], -sa[2],
            sb[0] * eb[0] + sb[1] * eb[1], -(sb[0] * nb[0] + sb[1] * nb[1]), sb[2])


# ------------------------------------------------- the beams of a system
@dataclass(frozen=True)
class SystemBeam:
    """A beam in the system of a stage: its dofs there (in the element's
    order), where its nodes are, and its section."""
    dofs: tuple[int, ...]
    xy: tuple[Point, ...]
    section: Section


@dataclass
class BeamsUpdate:
    """What the beams give back for a displacement increment of a step:
    their internal forces in the system, the values of their tangent
    stiffness in the order of ``Beams.pattern``, the state of every point,
    its (N, M, Q), whether it yielded and the parts of the components."""
    forces: list[float]
    values: list[float]
    states: list[list[tuple[float, ...]]]
    results: list[list[SectionResult]]

    @property
    def plastic(self) -> bool:
        return any(r.yielded for rs in self.results for r in rs)


class Beams:
    """The beams of a stage's system (spec 013, D11): the reference's
    routines for every variant. ``update`` is their part of the call per
    global iteration: from the state of every point at the start of the
    step and the displacement increment of the step, their state, their
    internal forces and their tangent (de Souza Neto et al. 2008, Box 4.2,
    as the points of the triangles)."""

    def __init__(self, beams: tuple[SystemBeam, ...], n_dofs: int):
        self.beams = beams
        self.n_dofs = n_dofs
        self.points = [points(b.xy, b.section.formulation) for b in beams]

    def zero_states(self) -> list[list[tuple[float, ...]]]:
        return [[(0.0,) * state_size(b.section)] * len(p) for b, p in zip(self.beams, self.points)]

    def pattern(self) -> tuple[list[int], list[int]]:
        """(rows, cols) of the values of their stiffness: every beam's
        dofs by its dofs, row-major."""
        rows, cols = [], []
        for b in self.beams:
            for i in b.dofs:
                for j in b.dofs:
                    rows.append(i)
                    cols.append(j)
        return rows, cols

    def update(self, states, du, thermal=None) -> BeamsUpdate:
        """``thermal``, if given, the free thermal strain of the step at every
        point of every beam (spec 030, D9; one list per beam, its points in
        order): taken from the axial strain of each component, times its
        1 + nu."""
        f = [0.0] * self.n_dofs
        values: list[float] = []
        out_states, out_results = [], []
        for j, (b, pts, start) in enumerate(zip(self.beams, self.points, states)):
            de = [du[d] for d in b.dofs]
            heat = thermal[j] if thermal is not None else (0.0,) * len(pts)
            results = [update(b.section, s0, *strains(p, de), d_thermal=float(h))
                       for p, s0, h in zip(pts, start, heat)]
            fe = internal_forces(pts, [(r.n, r.m, r.q) for r in results])
            for d, v in zip(b.dofs, fe):
                f[d] += v
            for row in stiffness(pts, [r.tangent for r in results]):
                values.extend(row)
            out_states.append([r.state for r in results])
            out_results.append(results)
        return BeamsUpdate(f, values, out_states, out_results)

    def internal_forces(self, states) -> list[float]:
        """Their internal forces at ``states`` (an update with no strain)."""
        return self.update(states, [0.0] * self.n_dofs).forces

    def elastic_values(self) -> list[float]:
        """The values of their elastic stiffness, in the order of
        ``pattern``: the tangent of the first correction of every step."""
        values: list[float] = []
        for b, pts in zip(self.beams, self.points):
            d = elastic_tangent(b.section)
            for row in stiffness(pts, [d] * len(pts)):
                values.extend(row)
        return values
