# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Heat conduction (spec 029): steady and transient, on the elements of the
engine (three- and six-node triangles, four- and eight-node
quadrilaterals), in plane strain and in axisymmetry (docs/motor/termico.md).

Sources (read on the page, spec 029, D2; the derivations are in its
``plan.md``):

* Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element Method*,
  5th ed., vol. 1. The flux q = -k grad T (Fourier) and the tensor k with
  its principal axes, Eqs. (7.1)-(7.10), pp. 141-142; the boundary
  conditions, the weak form and Galerkin's equations H a = f, Eqs. (7.7a)-
  (7.17), pp. 142-144; the flux of an element, Eq. (7.18), p. 144; the
  semi-discrete transient C da/dt + K a = f with C_ij = int c N_i N_j,
  Eqs. (17.1)-(17.10), pp. 469-470; the theta method, Eqs. (18.13),
  (18.15) and (18.16), pp. 496-497, unconditionally stable with theta >=
  1/2, p. 501.
* Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007). *Fundamentals of
  Rock Mechanics*, 4th ed.: the equation of heat, Eqs. (7.134)-(7.138),
  pp. 200-201.

**The convention** (spec 029, D13; rule 10): a flux given on a side or at a
node is positive when it ENTERS the body (as an infiltration of spec 017);
so is the heat of the balance. Zienkiewicz and Taylor write the outgoing
normal flux, q_n = q_bar + alpha phi (Eq. 7.7b): with q_bar = -q_in - h T_m
and alpha = h it is the same thing. **This is the one place that converts**:

    K = int grad N^T k grad N dV + int h N^T N dS
    f = int N^T Q dV + int N^T q_in dS + int N^T h T_m dS + (fluxes at nodes)

**The tensor** (Eq. 7.8, Fig. 7.1): k1 along the direction at ``angle``
degrees from x (anticlockwise) and k2 = ratio k1 across it. With a
``table`` (T, k1), k1 at every integration point is read at the
temperature of the point (straight between the points of the table and
constant beyond them) and the solution is iterated by Picard (D15): K with
the temperatures of the pass before, until the largest change is below the
tolerance.

**The capacity** C = int rho c N^T N dV is the mass of spec 028 with rho c
for rho (``dynamics.element_masses``: exact; lumped, the diagonal scaled).

**The theta method** (Eq. 18.13 with f linear in the step, Eq. 18.15):

    (C / dt + theta K) a1 = (C / dt - (1 - theta) K) a + theta f1 + (1 - theta) f

the temperatures imposed at the end of the step. With a table, both K are
those of a_theta = theta a1 + (1 - theta) a. The steps of a stage: n of
them, each ``growth`` times the one before (D11).

**The balance** (D19): every row of the whole system summed. The
conduction part of K adds up to nought by columns (the gradients of the
shape functions add up to nought), so the heat stored in a step,
1^T C (a1 - a), is dt times the heat that enters by the imposed
temperatures (their reactions, the residual of their rows), by the
convection (int h (T_m - T)), by the fluxes and by the sources. An identity
to the rounding, whatever the scheme.

**The bound of the consistent capacity** (deduced in the plan; T12, Eq.
1.17): with linear elements in one dimension a term off the diagonal of
C / dt + theta K is rho c e / (6 dt) - theta k / e, not positive (no new
extremes) if dt >= rho c e^2 / (6 k theta). It is said when the first step
of a stage is below it in some element (e its shortest side, k its least
conductivity: an estimate of one dimension); the lumped capacity has none.

**The water that freezes** (spec 033; ``freezing.py``): an element may have
a ``Water`` (its curve of the unfrozen fraction, its latent heat, its
capacity and its law of conductivity). A transient with water is solved **in
enthalpy** (Tubini, Gruber and Rigon 2021, The Cryosphere 15, Eqs. 8 and 12):
H(T1) - H(T0) + dt [K(T1) T1 - f1] = 0, the enthalpy of every node H_i =
sum_e m_ie h_e with m_ie the lumped capacity of spec 028 of density 1, by
**NCZ** (their Eqs. 17-26, with the sign of their Eq. 21: A - Q) and Picard
on k around it (their ap. C). It conserves the energy whatever the step.
Without water, nothing of the above changes.

**The heat the water carries** (spec 034): with a ``velocity`` (the Darcy
velocity q, m/s, at the integration points of every element) the equation is
C dT/dt + rho_w c_w q . grad T = div(k grad T) + Q (McKenzie, Voss and Siegel
2007, Eq. 14 without dispersion; Kurylyk et al. 2014, Eq. 16), and Galerkin's
weak form (Zienkiewicz and Taylor 2000, Eqs. 3.36-3.38a, whose u is -rho_w c_w
q: **this is the one place that converts**) adds

    K_adv,ij = int N_i rho_w c_w q . grad N_j dV       (not symmetric)

to the conduction, in the three solvers. rho_w c_w are the constants of
spec 033. The balance has one more item, the heat the water brings, -dt 1^T
K_adv T (D10). The cell Peclet number P = rho_w c_w |q| h / (2 k) (deduced:
Galerkin's nodes of linear elements oscillate when P > 1, spec 034, plan) is
said per element when it passes 1 (D9). Without a velocity, nothing of this
changes.

Units: SI and fixed (D12): m, s, degrees C, W, J. The engine converts
nothing.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags

from . import climate as cl
from . import freezing as fz
from . import loads
from .dynamics import SHAPES, TimeFunction, element_masses
from .lu import factorised
from .quadrature import mass_rule
from .thermal_warnings import warning

#: Picard's defaults (D15), shown with the result
TOLERANCE = 1.0e-4
MAX_ITERATIONS = 50


class ThermalError(ValueError):
    """The thermal problem cannot be solved as given (its reasons)."""


# ------------------------------------------------------------------ the input
@dataclass(frozen=True)
class Fixed:
    """A temperature imposed at a node: ``value`` times its function at t.
    With n-factors (spec 035, D9; TM 5-852-6, Section 2-4) that is the
    temperature of the air, T_a, and the node takes n_thawing T_a above 0 C
    and n_freezing T_a below: the surface index of every season is n times
    the air index."""
    node: int
    value: float
    function: TimeFunction | None = None
    n_freezing: float = 1.0
    n_thawing: float = 1.0


@dataclass(frozen=True)
class NodalFlux:
    """Heat entering at a node (W per metre out of the plane; the whole ring
    in axisymmetry, W)."""
    node: int
    value: float
    function: TimeFunction | None = None


@dataclass(frozen=True)
class SideFlux:
    """A flux entering along a side (W/m2), its nodes in the order of
    ``loads.side_nodes`` (2 or 3)."""
    nodes: tuple[int, ...]
    value: float
    function: TimeFunction | None = None


@dataclass(frozen=True)
class Convection:
    """Convection along a side to a medium at ``medium`` (times its
    function), through ``h`` (W/m2/C), times ``h_function`` at t when it has
    one (spec 035, D12). ``device``: the index of the thermosyphon (in
    ``ThermalSystem.thermosyphons``) whose side this is, -1 none (spec 035,
    D13): it exchanges heat only while its device works."""
    nodes: tuple[int, ...]
    h: float
    medium: float
    function: TimeFunction | None = None
    h_function: TimeFunction | None = None
    device: int = -1


@dataclass(frozen=True)
class Thermosyphon:
    """The rule of a thermosyphon (spec 035, D13): it works, in a step, while
    the air (the medium of its sides) is at ``maximum`` C or colder and the
    ground (the mean temperature of its sides at the start of the step) is
    warmer than the air by ``difference`` C or more; a thermosyphon carries
    heat one way only, from the ground to the air."""
    maximum: float
    difference: float = 0.0


@dataclass(frozen=True)
class SurfaceSide:
    """A side whose heat is the surface energy balance of the climate
    ``climate`` (an index into ``ThermalSystem.climates``; spec 035, D15)."""
    nodes: tuple[int, ...]
    climate: int


@dataclass(frozen=True)
class Contact:
    """A joint that lets the heat cross with the conductance ``conductance``
    (W/m2/C; spec 035, D4): q = h_j (T_minus - T_plus) across it, the law of
    Newton's convection with the other face as the medium (Zienkiewicz and
    Taylor 2000, Eq. 7.7b). Its two faces, their nodes in the order of
    ``loads.side_nodes`` (2 or 3), the copies of the same points."""
    minus: tuple[int, ...]
    plus: tuple[int, ...]
    conductance: float


def _at(value: float, function: TimeFunction | None, t: float) -> float:
    return value if function is None else value * function.value(t)


@dataclass(frozen=True)
class ThermalSystem:
    """What a stage gives the thermal solver (rule 11): the nodes of the
    mesh, the elements of the domain (node numbers; every element of one
    kind or of several), per element k1 (W/m/C), k2/k1, the angle of k1
    (degrees), the index of its table in ``tables`` (-1: none), rho c
    (J/m3/C) and the source Q (W/m3); and the conditions."""
    nodes: np.ndarray
    elements: tuple[tuple[int, ...], ...]
    k1: np.ndarray
    ratio: np.ndarray
    angle: np.ndarray
    capacity: np.ndarray
    source: np.ndarray
    table_of: np.ndarray | None = None
    tables: tuple[tuple[tuple[float, float], ...], ...] = ()
    #: the water of every element (spec 033): the index of its ``Water`` in
    #: ``waters`` (-1: none), and the constants of the water and of the ice
    water_of: np.ndarray | None = None
    waters: tuple[fz.Water, ...] = ()
    #: the water content of each element, in place of that of its water (spec 041,
    #: D10: that of the flow); NaN, or None for all: that of its water
    content: np.ndarray | None = None
    constants: fz.Constants = fz.Constants()
    axisymmetric: bool = False
    fixed: tuple[Fixed, ...] = ()
    fluxes: tuple[NodalFlux, ...] = ()
    side_fluxes: tuple[SideFlux, ...] = ()
    convections: tuple[Convection, ...] = ()
    #: the Darcy velocity of the water (m/s) at the integration points of every
    #: element (spec 034, D5): one (g, 2) array per element, its points those of
    #: ``integration_points``; None: no advection
    velocity: tuple[np.ndarray, ...] | None = None
    #: the joints that let the heat cross with a conductance, and the rules of the
    #: thermosyphons (spec 035, D4, D13)
    contacts: tuple[Contact, ...] = ()
    thermosyphons: tuple[Thermosyphon, ...] = ()
    #: the sides of the surface energy balance and their climates (spec 035, D15)
    surfaces: tuple[SurfaceSide, ...] = ()
    climates: tuple[cl.Climate, ...] = ()

    def contents(self) -> np.ndarray | None:
        """The water content of every element (NaN without water), or None when
        every one has that of its water (spec 041, D10)."""
        if self.content is None or self.water_of is None:
            return None
        given = np.array([self.waters[w].content if w >= 0 else np.nan
                          for w in np.asarray(self.water_of, dtype=int)], dtype=float)
        own = np.asarray(self.content, dtype=float)
        return np.where(np.isnan(own), given, own)

    def water(self, e: int) -> fz.Water:
        """The water of element ``e``, with its own content if it has one."""
        water = self.waters[self.water_of[e]]
        if self.content is not None and not math.isnan(self.content[e]):
            water = water.at(float(self.content[e]))
        return water

    def _content_problems(self, n: int) -> list[str]:
        own = np.asarray(self.content, dtype=float)
        if own.shape != (n,) or self.water_of is None or np.shape(self.water_of) != (n,):
            return ["content: one water content (or NaN) per element, of elements with water"]
        out, said = [], set()
        for e in np.flatnonzero(~np.isnan(own)):
            w = int(self.water_of[e])
            if w < 0:
                return ["content: an element without water has no content of its own"]
            for why in self.water(int(e)).problems():
                if w not in said:
                    said.add(w)
                    out.append(f"element {int(e)}: {why}")
        return out

    def problems(self) -> list[str]:
        out = []
        n = len(self.elements)
        if self.velocity is not None:
            if len(self.velocity) != n or any(
                    np.shape(v) != (len(mass_rule(len(e)).points), 2)
                    or not np.all(np.isfinite(v)) for v, e in zip(self.velocity, self.elements)):
                out.append("velocity: one finite (q_x, q_y) per integration point of every "
                           "element")
        for name in ("k1", "ratio", "angle", "capacity", "source"):
            v = np.asarray(getattr(self, name), dtype=float)
            if v.shape != (n,) or not np.all(np.isfinite(v)):
                out.append(f"{name}: one finite number per element")
        if not out:
            if np.any(np.asarray(self.k1) <= 0.0) or np.any(np.asarray(self.ratio) <= 0.0):
                out.append("the conductivity k1 and the ratio k2/k1 are positive")
            if np.any(np.asarray(self.capacity) < 0.0):
                out.append("the heat capacity is not negative")
        for i, table in enumerate(self.tables):
            if len(table) < 1 or any(len(p) != 2 or p[1] <= 0.0 or not all(map(math.isfinite, p))
                                     for p in table):
                out.append(f"table {i}: points (T, k1) with k1 positive")
            elif any(b[0] <= a[0] for a, b in zip(table, table[1:])):
                out.append(f"table {i}: its temperatures increase")
        if self.water_of is not None:
            w = np.asarray(self.water_of)
            if w.shape != (n,) or np.any(w >= len(self.waters)) or np.any(w < -1):
                out.append("water_of: one index of ``waters`` (or -1) per element")
        if self.content is not None:
            out += self._content_problems(n)
        for i, water in enumerate(self.waters):
            out += [f"water {i}: {why}" for why in water.problems()]
        if self.waters or self.velocity is not None:
            out += self.constants.problems()
        domain = {a for e in self.elements for a in e}
        seen: dict[int, float] = {}
        for c in self.fixed:
            if c.node not in domain:
                out.append(f"a temperature at node {c.node}, which no element of the domain has")
            if c.node in seen and seen[c.node] != c.value:
                out.append(f"two temperatures at node {c.node}: {seen[c.node]} and {c.value}")
            seen[c.node] = c.value
        for c in self.fluxes:
            if c.node not in domain:
                out.append(f"a flux at node {c.node}, which no element of the domain has")
        for c in tuple(self.side_fluxes) + tuple(self.convections):
            if not set(c.nodes) <= domain:
                out.append(f"a side {c.nodes} out of the domain")
        for c in self.convections:
            if c.h < 0.0 or not math.isfinite(c.h):
                out.append("a coefficient of convection is not negative")
            if c.device >= len(self.thermosyphons) or c.device < -1:
                out.append(f"a side of the thermosyphon {c.device}, which is not given")
        for c in self.fixed:
            if not (math.isfinite(c.n_freezing) and math.isfinite(c.n_thawing)
                    and c.n_freezing > 0.0 and c.n_thawing > 0.0):
                out.append(f"the n-factors of the temperature at node {c.node} are positive")
        for i, d in enumerate(self.thermosyphons):
            if not (math.isfinite(d.maximum) and math.isfinite(d.difference)
                    and d.difference >= 0.0):
                out.append(f"thermosyphon {i}: its maximum is a number and its difference is "
                           "not negative")
            media = {(c.medium, c.function) for c in self.convections if c.device == i}
            if len(media) > 1:
                out.append(f"thermosyphon {i}: its sides have one air temperature")
        for i, c in enumerate(self.climates):
            out += [f"climate {i}: {why}" for why in c.problems()]
        for c in self.surfaces:
            if not set(c.nodes) <= domain:
                out.append(f"a side {c.nodes} of the surface balance out of the domain")
            if not 0 <= c.climate < len(self.climates):
                out.append(f"a side of the surface balance with the climate {c.climate}, which "
                           "is not given")
        for c in self.contacts:
            if len(c.minus) != len(c.plus) or len(c.minus) not in (2, 3):
                out.append(f"a joint {c.minus} | {c.plus}: two faces of 2 or 3 nodes each")
            elif not (set(c.minus) | set(c.plus)) <= domain:
                out.append(f"a joint {c.minus} | {c.plus} out of the domain")
            if not (math.isfinite(c.conductance) and c.conductance >= 0.0):
                out.append(f"the conductance of a joint {c.conductance!r} is not >= 0")
        return out


# ------------------------------------------------------------------ the result
@dataclass
class ThermalResult:
    """The temperature of every node of the mesh (NaN out of the domain) at
    the end of the stage, and how it was found: steady or transient, theta,
    the capacity, the steps, Picard's passes of each solve (and the last
    changes when it did not converge), the balance (J per metre, or W in a
    steady state; the whole ring in axisymmetry) and the warnings; with
    probes, their temperature after each step (or at the end)."""
    temperature: np.ndarray
    steady: bool
    converged: bool = True
    theta: float = 1.0
    lumped: bool = False
    times: list[float] = field(default_factory=list)
    steps: list[float] = field(default_factory=list)
    iterations: list[int] = field(default_factory=list)
    changes: list[float] = field(default_factory=list)
    balance: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    history: np.ndarray | None = None
    reactions: dict = field(default_factory=dict)
    #: solved in enthalpy by NCZ (spec 033, D3, D4): some element has water
    enthalpy: bool = False
    #: with advection (spec 034, D9): (the largest cell Peclet number, the centre of
    #: its element, how many elements pass 1); None without
    peclet: tuple | None = None
    #: with thermosyphons (spec 035, D13): of each, the steps it worked in, the
    #: steps, and the heat that entered by its sides (J per metre; negative: taken
    #: out of the ground); None without
    devices: list | None = None


# ------------------------------------------------------------------ assembly
@dataclass
class _Kind:
    """The elements of one kind: their numbers, their nodes, and at the
    points of the exact rule N (g, n), grad N (e, g, 2, n) and the factor w
    det J / divisor (x 2 pi r) (e, g)."""
    index: np.ndarray
    conn: np.ndarray
    big_n: np.ndarray
    grad: np.ndarray
    factor: np.ndarray


def _kinds(system: ThermalSystem) -> list[_Kind]:
    nodes = np.asarray(system.nodes, dtype=float)
    out = []
    by_n: dict[int, list[int]] = {}
    for e, el in enumerate(system.elements):
        by_n.setdefault(len(el), []).append(e)
    for n, index in sorted(by_n.items()):
        shape, rule = SHAPES[n], mass_rule(n)
        conn = np.array([system.elements[e] for e in index], dtype=np.int64)
        xy = nodes[conn]                                                    # (e, n, 2)
        big_n = np.array([shape.shape_functions(*p) for p, _w in rule.points])        # (g, n)
        dn = np.array([shape.shape_derivatives_local(*p) for p, _w in rule.points])   # (g, n, 2)
        w = np.array([w for _p, w in rule.points])
        jac = np.einsum("gna,enc->egac", dn, xy)                           # d(x, y)/d(xi, eta)
        det = jac[..., 0, 0] * jac[..., 1, 1] - jac[..., 0, 1] * jac[..., 1, 0]
        inv = np.empty_like(jac)
        inv[..., 0, 0], inv[..., 1, 1] = jac[..., 1, 1] / det, jac[..., 0, 0] / det
        inv[..., 0, 1], inv[..., 1, 0] = -jac[..., 0, 1] / det, -jac[..., 1, 0] / det
        grad = np.einsum("egca,gna->egcn", inv, dn)                         # (e, g, 2, n)
        factor = w[None, :] * det / shape.DIVISOR
        if system.axisymmetric:
            factor = factor * 2.0 * math.pi * np.einsum("gn,en->eg", big_n, xy[..., 0])
        out.append(_Kind(np.asarray(index), conn, big_n, grad, factor))
    return out


def _unit_tensor(ratio, angle) -> np.ndarray:
    """(e, 2, 2): the tensor with k1 = 1 (Eq. 7.8 turned by the angle)."""
    b = np.radians(np.asarray(angle, dtype=float))
    c, s = np.cos(b), np.sin(b)
    r = np.asarray(ratio, dtype=float)
    out = np.empty((len(b), 2, 2))
    out[:, 0, 0] = c * c + r * s * s
    out[:, 1, 1] = s * s + r * c * c
    out[:, 0, 1] = out[:, 1, 0] = (1.0 - r) * s * c
    return out


def table_value(table, temperature):
    """k1 of a table at the temperatures given: straight between its points,
    constant beyond them."""
    ts = [p[0] for p in table]
    ks = [p[1] for p in table]
    return np.interp(temperature, ts, ks)


def _scatter(conn, blocks, n: int) -> csr_matrix:
    m = conn.shape[1]
    rows = np.repeat(conn, m, axis=1).ravel()
    cols = np.tile(conn, (1, m)).ravel()
    out = coo_matrix((blocks.ravel(), (rows, cols)), shape=(n, n)).tocsr()
    out.sum_duplicates()
    return out


class Assembly:
    """The matrices of a system on the numbering of its nodes (all of them:
    a node out of the domain has an empty row)."""

    def __init__(self, system: ThermalSystem) -> None:
        bad = system.problems()
        if bad:
            raise ThermalError(bad)
        self.system = system
        self.n = len(system.nodes)
        self.kinds = _kinds(system)
        self.domain = np.zeros(self.n, dtype=bool)
        for e in system.elements:
            self.domain[list(e)] = True
        self.tensor = _unit_tensor(system.ratio, system.angle)
        self.k1 = np.asarray(system.k1, dtype=float)
        self.table_of = (np.asarray(system.table_of, dtype=int) if system.table_of is not None
                         else np.full(len(system.elements), -1))
        self.has_tables = bool(np.any(self.table_of >= 0))
        self.water_of = (np.asarray(system.water_of, dtype=int) if system.water_of is not None
                         else np.full(len(system.elements), -1))
        self.has_water = bool(np.any(self.water_of >= 0))
        #: the content of every element (spec 041, D10), or None: that of its water
        self.content = system.contents()
        #: the waters whose conductivity is a law (D9)
        self.laws = [i for i, w in enumerate(system.waters) if w.law is not None
                     and np.any(self.water_of == i)]
        self.has_laws = bool(self.laws)
        self._sides = self._side_parts()
        #: the advection (spec 034): constant in a stage (the velocity is), or None
        self.advection_matrix = self._advection() if system.velocity is not None else None
        #: the joints that let the heat cross (spec 035, D4): part of the conduction
        self.contact_matrix = self._contacts() if system.contacts else None
        #: the surface energy balance (spec 035, D15-D22): not linear, by Picard
        self.surface = bool(system.surfaces)
        self._surf_sides = [(np.asarray(c.nodes), *self._side_integrals(c.nodes), c.climate)
                            for c in system.surfaces]
        #: a convection whose h changes with the time or that a thermosyphon switches
        #: (spec 035, D12, D13), or a surface balance: built at every time asked
        self.varying = self.surface or any(c.h_function is not None or c.device >= 0
                                           for c in system.convections)
        self.devices = len(system.thermosyphons)

    def surface_at(self, t: float, temperature: np.ndarray) -> tuple[csr_matrix, np.ndarray]:
        """The surface balance at t linear about ``temperature`` (D20): the
        matrix int h N^T N dS and the vector int q0 N dS of every side, h and
        q0 of ``climate.linear`` at the mean of the side (weighted by int N
        dS); nothing without a surface balance."""
        vector = np.zeros(self.n)
        if not self.surface:
            return csr_matrix((self.n, self.n)), vector
        rows, cols, vals = [], [], []
        for nd, vec, mat, k in self._surf_sides:
            mean = float(vec @ temperature[nd]) / float(vec.sum())
            h, q0 = cl.linear(self.system.climates[k], t, mean)
            rows.append(np.repeat(nd, len(nd)))
            cols.append(np.tile(nd, len(nd)))
            vals.append((h * mat).ravel())
            np.add.at(vector, nd, q0 * vec)
        matrix = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                            shape=(self.n, self.n)).tocsr()
        return matrix, vector

    def surface_guess(self, t: float) -> list[float]:
        """The temperatures of the air of the climates at t (a start for
        Picard)."""
        return [cl._at(c.air, c.air_function, t) for c in self.system.climates]

    def _contacts(self) -> csr_matrix:
        """h_j [[M, -M], [-M, M]] on the nodes (minus, plus) of every joint,
        M = int N^T N dS over its face (spec 035, D4): its columns add up to
        nought, as the conduction's (the balance keeps its identity)."""
        rows, cols, vals = [], [], []
        for c in self.system.contacts:
            _vec, mat = self._side_integrals(c.minus)
            nd = np.concatenate([np.asarray(c.minus), np.asarray(c.plus)])
            block = c.conductance * np.block([[mat, -mat], [-mat, mat]])
            rows.append(np.repeat(nd, len(nd)))
            cols.append(np.tile(nd, len(nd)))
            vals.append(block.ravel())
        return coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(self.n, self.n)).tocsr()

    def _advection(self) -> csr_matrix:
        """int N_i rho_w c_w q . grad N_j dV (spec 034, D3; Zienkiewicz and Taylor
        2000, Eq. 3.38a with u = -rho_w c_w q): rows by N_i, columns by grad N_j."""
        rcw = float(self.system.constants.water_density) * float(self.system.constants.water_heat)
        out = csr_matrix((self.n, self.n))
        for kind in self.kinds:
            q = np.array([self.system.velocity[e] for e in kind.index], dtype=float)  # (e, g, 2)
            blocks = rcw * np.einsum("eg,ga,egc,egcb->eab", kind.factor, kind.big_n, q,
                                     kind.grad)
            out = out + _scatter(kind.conn, blocks, self.n)
        return out

    def with_advection(self, matrix: csr_matrix) -> csr_matrix:
        """``matrix`` plus the advection, when there is one (the same object
        without it: the same bits)."""
        return matrix if self.advection_matrix is None else matrix + self.advection_matrix

    # -- conduction
    def conduction(self, temperature: np.ndarray | None = None) -> csr_matrix:
        """int grad N^T k grad N dV, k1 from the tables at ``temperature``."""
        out = csr_matrix((self.n, self.n))
        for kind in self.kinds:
            k1 = np.repeat(self.k1[kind.index][:, None], kind.factor.shape[1], axis=1)
            own = None if self.content is None else self.content[kind.index][:, None]
            if (self.has_tables or self.has_laws) and temperature is not None:
                at = np.einsum("gn,en->eg", kind.big_n, temperature[kind.conn])
                for i, table in enumerate(self.system.tables):
                    rows = self.table_of[kind.index] == i
                    if np.any(rows):
                        k1[rows] = table_value(table, at[rows])
                for i in self.laws:
                    rows = self.water_of[kind.index] == i
                    if np.any(rows):
                        water = self.system.waters[i]
                        if own is not None:
                            water = water.at(own[rows])
                        k1[rows] = water.conductivity(at[rows], self.system.constants)
            d = k1[..., None, None] * self.tensor[kind.index][:, None]           # (e, g, 2, 2)
            blocks = np.einsum("eg,egca,egcd,egdb->eab", kind.factor, kind.grad, d, kind.grad)
            out = out + _scatter(kind.conn, blocks, self.n)
        if self.contact_matrix is not None:
            out = out + self.contact_matrix                      # spec 035, D4
        return out

    def capacity(self, lumped: bool = False) -> csr_matrix:
        out = csr_matrix((self.n, self.n))
        for kind in self.kinds:
            blocks = element_masses(self.system.nodes, kind.conn,
                                    np.asarray(self.system.capacity)[kind.index],
                                    self.system.axisymmetric, lumped)
            out = out + _scatter(kind.conn, blocks, self.n)
        return out

    def source(self) -> np.ndarray:
        out = np.zeros(self.n)
        q = np.asarray(self.system.source, dtype=float)
        for kind in self.kinds:
            v = np.einsum("e,eg,gn->en", q[kind.index], kind.factor, kind.big_n)
            np.add.at(out, kind.conn, v)
        return out

    # -- sides
    def _side_integrals(self, nodes) -> tuple[np.ndarray, np.ndarray]:
        """(int N dS, int N^T N dS) over a side (x 2 pi r in axisymmetry)."""
        xy = np.asarray(self.system.nodes, dtype=float)[list(nodes)]
        n = len(nodes)
        vec, mat = np.zeros(n), np.zeros((n, n))
        for xi, w in loads.GAUSS_LEGENDRE_10:
            s, ws = 0.5 * (1.0 + xi), 0.5 * w
            big_n, dn = loads.side_functions(n, s)
            big_n = np.asarray(big_n)
            x = float(big_n @ xy[:, 0])
            length = math.hypot(float(np.asarray(dn) @ xy[:, 0]), float(np.asarray(dn) @ xy[:, 1]))
            factor = ws * length * (2.0 * math.pi * x if self.system.axisymmetric else 1.0)
            vec += factor * big_n
            mat += factor * np.outer(big_n, big_n)
        return vec, mat

    def _side_parts(self):
        flux = [(np.asarray(c.nodes), self._side_integrals(c.nodes)[0], c) for c in
                self.system.side_fluxes]
        conv = []
        rows, cols, vals = [], [], []
        #: every side of a convection with its integrals (spec 035: those whose h
        #: changes, built at every time)
        self._conv_sides = []
        for c in self.system.convections:
            vec, mat = self._side_integrals(c.nodes)
            conv.append((np.asarray(c.nodes), vec, c))
            nd = np.asarray(c.nodes)
            self._conv_sides.append((nd, vec, mat, c))
            rows.append(np.repeat(nd, len(nd)))
            cols.append(np.tile(nd, len(nd)))
            vals.append((c.h * mat).ravel())
        if rows:
            self.convection_matrix = coo_matrix(
                (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                shape=(self.n, self.n)).tocsr()
        else:
            self.convection_matrix = csr_matrix((self.n, self.n))
        return flux, conv

    def loads(self, t: float, working=None) -> dict[str, np.ndarray]:
        """The parts of f at time t: the fluxes (sides and nodes), the
        convection (h T_m int N) and the sources. ``working``: whether each
        thermosyphon works (spec 035, D13; None: all of them)."""
        flux_sides, conv = self._sides
        flux = np.zeros(self.n)
        for nodes, vec, c in flux_sides:
            np.add.at(flux, nodes, _at(c.value, c.function, t) * vec)
        for c in self.system.fluxes:
            flux[c.node] += _at(c.value, c.function, t)
        medium = np.zeros(self.n)
        for nodes, vec, c in conv:
            if c.h_function is None and c.device < 0:
                np.add.at(medium, nodes, c.h * _at(c.medium, c.function, t) * vec)
            else:
                np.add.at(medium, nodes,
                          self._h(c, t, working) * _at(c.medium, c.function, t) * vec)
        return {"flux": flux, "convection": medium, "source": self.source()}

    def _h(self, c: Convection, t: float, working) -> float:
        """h of a side at t (spec 035, D12, D13): times its function, and 0
        while its thermosyphon does not work."""
        if c.device >= 0 and working is not None and not working[c.device]:
            return 0.0
        return _at(c.h, c.h_function, t)

    def convection_at(self, t: float, working=None) -> csr_matrix:
        """int h N^T N dS of every convection at t (spec 035): the matrix of
        ``_side_parts`` when nothing changes it."""
        if not self.varying or not self._conv_sides:
            return self.convection_matrix
        rows, cols, vals = [], [], []
        for nd, _vec, mat, c in self._conv_sides:
            rows.append(np.repeat(nd, len(nd)))
            cols.append(np.tile(nd, len(nd)))
            vals.append((self._h(c, t, working) * mat).ravel())
        return coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(self.n, self.n)).tocsr()

    def working(self, t: float, temperature: np.ndarray) -> np.ndarray:
        """Whether each thermosyphon works in the step that starts at t from
        ``temperature`` (spec 035, D13): the air at its maximum or colder, and
        the ground (the mean of its sides, weighted by int N dS) warmer than
        the air by its difference or more."""
        out = np.zeros(self.devices, dtype=bool)
        for i, d in enumerate(self.system.thermosyphons):
            sides = [(nd, vec, c) for nd, vec, _m, c in self._conv_sides if c.device == i]
            if not sides:
                continue
            air = _at(sides[0][2].medium, sides[0][2].function, t)
            weight = sum(float(vec.sum()) for _nd, vec, _c in sides)
            ground = sum(float(vec @ temperature[nd]) for nd, vec, _c in sides) / weight
            out[i] = air <= d.maximum and ground - air >= d.difference
        return out

    def device_heat(self, t: float, working, temperature: np.ndarray) -> np.ndarray:
        """The heat that enters by the sides of every thermosyphon at t (W per
        metre; negative: it takes heat out of the ground)."""
        out = np.zeros(self.devices)
        for nd, vec, mat, c in self._conv_sides:
            if c.device >= 0:
                h = self._h(c, t, working)
                out[c.device] += h * (_at(c.medium, c.function, t) * float(vec.sum())
                                      - float(np.sum(mat @ temperature[nd])))
        return out

    def fixed_values(self, t: float) -> dict[int, float]:
        return {c.node: _imposed(c, t) for c in self.system.fixed}


def _imposed(c: Fixed, t: float) -> float:
    """The temperature of a node at t: its value times its function; with
    n-factors (spec 035, D9), n_thawing or n_freezing times that, the
    temperature of the air, as it is above or below 0 C."""
    air = _at(c.value, c.function, t)
    if c.n_freezing == 1.0 and c.n_thawing == 1.0:
        return air
    return (c.n_thawing if air > 0.0 else c.n_freezing) * air


# ------------------------------------------------------------------ solving
def _solve(matrix: csr_matrix, rhs: np.ndarray, free: np.ndarray, fixed_idx: np.ndarray,
           fixed_val: np.ndarray, out: np.ndarray, cache: dict | None = None,
           key=None) -> None:
    """Solve the rows of ``free`` with the values at ``fixed_idx`` given,
    into ``out``; the factorization is kept in ``cache`` under ``key``."""
    out[fixed_idx] = fixed_val
    sub = matrix[free][:, free].tocsc()
    b = rhs[free] - matrix[free][:, fixed_idx] @ fixed_val
    if not len(b):
        return
    lu = cache.get(key) if (cache is not None and key is not None) else None
    if lu is None:
        try:
            lu = factorised(sub)
        except RuntimeError as exc:                     # singular
            raise ThermalError([f"the system is singular: {exc}"]) from None
        if cache is not None and key is not None:
            cache.clear()
            cache[key] = lu
    out[free] = lu.solve(b)


def _probe(temperature: np.ndarray, probes) -> np.ndarray:
    return np.array([float(np.dot(w, temperature[list(nd)])) for nd, w in probes])


def steady(system: ThermalSystem, t: float = 0.0, tolerance: float = TOLERANCE,
           max_iterations: int = MAX_ITERATIONS, probes=()) -> ThermalResult:
    """The steady state at time ``t`` (the functions are read there): K a =
    f, Picard with tables (D15). A domain whose temperature no condition
    fixes (no temperature, no convection with h > 0) is refused (D18)."""
    asm = Assembly(system)
    if not system.fixed and not any(c.h > 0.0 for c in system.convections) and not asm.surface:
        raise ThermalError(["no temperature is imposed and no convection exchanges heat: "
                            "the steady state is not unique (spec 029, D18)"])
    if asm.devices:
        raise ThermalError(["a thermosyphon works by its rule, which looks at the temperature "
                            "at the start of every step: it is solved in a transient only "
                            "(spec 035, D13)"])
    big_h = asm.convection_at(t)                       # spec 035: h at t
    fixed = asm.fixed_values(t)
    fixed_idx = np.array(sorted(fixed), dtype=np.int64)
    fixed_val = np.array([fixed[i] for i in fixed_idx])
    free = asm.domain.copy()
    free[fixed_idx] = False
    parts = asm.loads(t)
    f = parts["flux"] + parts["convection"] + parts["source"]
    result = ThermalResult(np.full(asm.n, np.nan), steady=True, times=[t])
    iterations, changes = 1, []
    big_s, f_s = None, None
    if not (asm.has_tables or asm.has_laws or asm.surface):
        temperature = np.zeros(asm.n)
        big_k = asm.with_advection(asm.conduction(None) + big_h)
        _solve(big_k, f, free, fixed_idx, fixed_val, temperature)
    else:
        # Picard from a uniform field: the mean of the temperatures given (with the
        # air of the climates, spec 035)
        given = list(fixed.values()) + [_at(c.medium, c.function, t)
                                        for c in system.convections if c.h > 0.0]
        given += asm.surface_guess(t) if asm.surface else []
        temperature = np.full(asm.n, float(np.mean(given)))
        result.converged = False
        for iterations in range(1, max_iterations + 1):
            k_t = temperature if (asm.has_tables or asm.has_laws) else None
            big_k = asm.with_advection(asm.conduction(k_t) + big_h)
            rhs = f
            if asm.surface:                              # spec 035, D20
                big_s, f_s = asm.surface_at(t, temperature)
                big_k, rhs = big_k + big_s, f + f_s
            new = temperature.copy()
            _solve(big_k, rhs, free, fixed_idx, fixed_val, new)
            change = float(np.max(np.abs(new[asm.domain] - temperature[asm.domain])))
            changes.append(change)
            temperature = new
            if change < tolerance:
                result.converged = True
                break
        if not result.converged and asm.surface:
            result.warnings.append(warning(
                "surface_steady", passes=max_iterations, change=changes[-1], tolerance=tolerance))
    result.iterations, result.changes = [iterations], changes
    residual = big_k @ temperature - f - (f_s if f_s is not None else 0.0)
    reactions = {int(i): float(residual[i]) for i in fixed_idx}
    conv = float(np.sum(parts["convection"] - big_h @ temperature))
    result.balance = {"fixed": float(sum(reactions.values())), "convection": conv,
                      "flux": float(np.sum(parts["flux"])),
                      "source": float(np.sum(parts["source"])), "stored": 0.0}
    if big_s is not None:
        # the heat the surface energy balance puts in (spec 035, D21)
        result.balance["surface"] = float(np.sum(f_s - big_s @ temperature))
    if asm.advection_matrix is not None:
        # the heat the water brings (spec 034, D10): -1^T K_adv T
        result.balance["advection"] = -float(np.sum(asm.advection_matrix @ temperature))
    _say_peclet(system, result)
    result.reactions = reactions
    temperature[~asm.domain] = np.nan
    result.temperature = temperature
    if probes:
        result.history = _probe(temperature, probes)[None, :]
    return result


def step_sizes(duration: float, steps: int, growth: float = 1.0) -> np.ndarray:
    """``steps`` steps adding up to ``duration``, each ``growth`` times the
    one before (D11)."""
    if steps < 1 or growth < 1.0 or not duration > 0.0:
        raise ThermalError(["a stage of a transient lasts some time, in one step or more, "
                            "each not shorter than the one before"])
    if growth == 1.0:
        return np.full(steps, duration / steps)
    first = duration * (growth - 1.0) / (growth ** steps - 1.0)
    return first * growth ** np.arange(steps)


def bound(system: ThermalSystem, theta: float) -> float:
    """The largest rho c e^2 / (6 k theta) of the elements (the plan): e the
    shortest side between corners, k the least conductivity of the element
    (of its table, the least of the table)."""
    return bound_at(system, theta)[0]


def bound_at(system: ThermalSystem, theta: float) -> tuple[float, tuple[float, float]]:
    """(the bound, the centre of the element that gives it)."""
    nodes = np.asarray(system.nodes, dtype=float)
    out, where = 0.0, (math.nan, math.nan)
    for e, el in enumerate(system.elements):
        corners = el[:loads.CORNERS[len(el)]]
        xy = nodes[list(corners)]
        sides = np.hypot(*(xy - np.roll(xy, -1, axis=0)).T)
        k = float(system.k1[e]) * min(1.0, float(system.ratio[e]))
        if system.table_of is not None and system.table_of[e] >= 0:
            table = system.tables[system.table_of[e]]
            k = min(p[1] for p in table) * min(1.0, float(system.ratio[e]))
        value = float(system.capacity[e]) * float(sides.min()) ** 2 / (6.0 * k * theta)
        if value > out:
            out, where = value, tuple(float(v) for v in xy.mean(axis=0))
    return out, where


def integration_points(nodes, elements) -> list[np.ndarray]:
    """(g, 2): the points of the exact rule of every element (those of the
    capacity and the conduction) in global coordinates, where the velocity of
    the water is given (spec 034, D5)."""
    xy = np.asarray(nodes, dtype=float)
    out = []
    for el in elements:
        shape, rule = SHAPES[len(el)], mass_rule(len(el))
        big_n = np.array([shape.shape_functions(*p) for p, _w in rule.points])
        out.append(big_n @ xy[list(el)])
    return out


def _least_conductivity(system: ThermalSystem, e: int) -> float:
    """The least conductivity of element ``e`` (D9): k1 min(1, k2/k1); of its
    table, the least of the table; of a law, the least over its interval of
    freezing (the candidates of its curve, and above and below it)."""
    k = float(system.k1[e])
    if system.table_of is not None and system.table_of[e] >= 0:
        k = min(p[1] for p in system.tables[system.table_of[e]])
    if system.water_of is not None and system.water_of[e] >= 0:
        water = system.water(e)
        if water.law is not None:
            cands = np.asarray(water.candidates(), dtype=float)
            temps = np.concatenate([cands, [cands.max() + 1.0, cands.min() - 10.0]])
            k = float(np.min(water.conductivity(temps, system.constants)))
    return k * min(1.0, float(system.ratio[e]))


def peclet(system: ThermalSystem) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """The cell Peclet number of every element (D9; deduced in the plan):
    P = rho_w c_w |q| h / (2 k), q the mean of its points, h the extent of its
    corners along q, k its least conductivity; and the centre of each.
    Galerkin's nodes of linear elements oscillate when P > 1 (an estimate of
    one dimension elsewhere)."""
    nodes = np.asarray(system.nodes, dtype=float)
    rcw = float(system.constants.water_density) * float(system.constants.water_heat)
    out, centres = np.zeros(len(system.elements)), []
    for e, el in enumerate(system.elements):
        corners = nodes[list(el[:loads.CORNERS[len(el)]])]
        centres.append(tuple(float(v) for v in corners.mean(axis=0)))
        q = np.asarray(system.velocity[e], dtype=float).mean(axis=0)
        speed = float(np.hypot(*q))
        if speed == 0.0:
            continue
        along = corners @ (q / speed)
        h = float(along.max() - along.min())
        out[e] = rcw * speed * h / (2.0 * _least_conductivity(system, e))
    return out, centres


def _say_peclet(system: ThermalSystem, result: ThermalResult) -> None:
    """The largest cell Peclet number with the result, and the warning when
    some element passes 1 (D9)."""
    if system.velocity is None:
        return
    p, centres = peclet(system)
    if not len(p):
        return
    e = int(np.argmax(p))
    over = int(np.sum(p > 1.0))
    result.peclet = (float(p[e]), centres[e], over)
    if over:
        result.warnings.append(warning(
            "peclet", elements=int(over), largest=p[e], x=centres[e][0], y=centres[e][1]))


def _devices_start(asm: "Assembly", result: ThermalResult) -> None:
    if asm.devices:
        result.devices = [{"working_steps": 0, "steps": 0, "heat": 0.0}
                          for _i in range(asm.devices)]


def _devices_step(asm: "Assembly", result: ThermalResult, t0: float, t1: float, dt: float,
                  theta: float, working, old: np.ndarray, new: np.ndarray) -> None:
    """What every thermosyphon did in a step (spec 035, D13): whether it
    worked, and the heat by its sides with the theta of the step."""
    if not asm.devices:
        return
    heat = dt * (theta * asm.device_heat(t1, working, new)
                 + (1.0 - theta) * asm.device_heat(t0, working, old))
    for i, d in enumerate(result.devices):
        d["steps"] += 1
        d["working_steps"] += int(bool(working[i]))
        d["heat"] += float(heat[i])


def transient(system: ThermalSystem, initial: np.ndarray, start: float, end: float,
              steps: int = 10, growth: float = 1.0, theta: float = 1.0, lumped: bool = False,
              tolerance: float = TOLERANCE, max_iterations: int = MAX_ITERATIONS,
              probes=()) -> ThermalResult:
    """From the temperatures ``initial`` (one per node of the mesh) at
    ``start`` to ``end``, by the theta method (D11). ``probes``: (nodes,
    weights) whose temperature is kept after every step."""
    if not 0.5 <= theta <= 1.0:
        raise ThermalError([f"theta {theta} is not in [1/2, 1]: the method would be stable "
                            "only for some steps (Zienkiewicz and Taylor 2000, p. 501)"])
    asm = Assembly(system)
    own = np.array([asm.water_of[e] >= 0 and system.waters[asm.water_of[e]].components
                    for e in range(len(system.elements))], dtype=bool)
    if np.any((np.asarray(system.capacity) <= 0.0) & ~own):
        raise ThermalError(["every element of a transient has a positive heat capacity"])
    if asm.has_water:
        if theta != 1.0 or not lumped:
            raise ThermalError([
                "the water that freezes is solved in enthalpy by implicit Euler with the "
                "capacity lumped (spec 033, D3; Tubini et al. 2021, Eq. 12): a transient with "
                f"water needs theta = 1 and the lumped capacity, not theta = {theta:g}"
                + ("" if lumped else " and the consistent capacity")])
        return _enthalpy_transient(system, asm, initial, start, end, steps, growth, tolerance,
                                   max_iterations, probes)
    sizes = step_sizes(end - start, steps, growth)
    temperature = np.asarray(initial, dtype=float).copy()
    if np.any(~np.isfinite(temperature[asm.domain])):
        raise ThermalError(["the initial temperature is not given at every node of the domain"])
    big_c = asm.capacity(lumped)
    ones = np.ones(asm.n)
    stored0 = float(ones @ (big_c @ np.where(asm.domain, temperature, 0.0)))
    result = ThermalResult(np.full(asm.n, np.nan), steady=False, theta=theta, lumped=lumped,
                           times=[float(start)])
    if not lumped:
        b, (bx, by) = bound_at(system, theta)
        if sizes.min() < b:
            result.warnings.append(warning(
                "short_step", step=sizes.min(), bound=b, x=bx, y=by))
    balance = {"fixed": 0.0, "convection": 0.0, "flux": 0.0, "source": 0.0}
    if asm.advection_matrix is not None:
        balance["advection"] = 0.0                       # spec 034, D10
    if asm.surface:
        balance["surface"] = 0.0                         # spec 035, D21
    history = [_probe(temperature, probes)] if probes else []
    reactions: dict[int, float] = {}
    cache: dict = {}
    t = start
    parts0 = asm.loads(t)
    constant_k = (None if asm.has_tables or asm.varying
                  else asm.with_advection(asm.conduction(None) + asm.convection_matrix))
    big_k = constant_k
    _say_peclet(system, result)
    varying = asm.varying                       # spec 035, D12, D13
    _devices_start(asm, result)
    for dt in sizes:
        t1 = t + float(dt)
        fixed = asm.fixed_values(t1)
        fixed_idx = np.array(sorted(fixed), dtype=np.int64)
        fixed_val = np.array([fixed[i] for i in fixed_idx])
        free = asm.domain.copy()
        free[fixed_idx] = False
        working = None
        if varying:
            # h at the two ends of the step; a thermosyphon works in the whole step
            # by its rule at its start (spec 035, D13)
            working = asm.working(t, np.where(asm.domain, temperature, 0.0))
            parts0 = asm.loads(t, working)
            big_h0, big_h1 = asm.convection_at(t, working), asm.convection_at(t1, working)
        parts1 = asm.loads(t1, working)
        f_theta = {k: theta * parts1[k] + (1.0 - theta) * parts0[k] for k in parts1}
        f = f_theta["flux"] + f_theta["convection"] + f_theta["source"]
        new = temperature.copy()
        iterations, changes, converged = 1, [], True
        if varying:
            old = np.where(asm.domain, temperature, 0.0)
            guess = temperature.copy()
            iterate = asm.has_tables or asm.surface
            passes = max_iterations if iterate else 1
            converged = not iterate
            f_base = f
            if asm.surface:
                # the surface balance (spec 035, D20): the start of the step with its own
                # temperature, the end iterated
                big_s0, f_s0 = asm.surface_at(t, old)
            for iterations in range(1, passes + 1):
                at = theta * guess + (1.0 - theta) * temperature
                cond = asm.with_advection(asm.conduction(np.where(asm.domain, at, 0.0)
                                                         if asm.has_tables else None))
                big_k0, big_k1 = cond + big_h0, cond + big_h1
                f = f_base
                if asm.surface:
                    big_s1, f_s1 = asm.surface_at(t1, np.where(asm.domain, guess, 0.0))
                    big_k0, big_k1 = big_k0 + big_s0, big_k1 + big_s1
                    f = f_base + theta * f_s1 + (1.0 - theta) * f_s0
                lhs = big_c / dt + theta * big_k1
                rhs = (big_c / dt - (1.0 - theta) * big_k0) @ old + f
                new = guess.copy()
                _solve(lhs, rhs, free, fixed_idx, fixed_val, new)
                if not iterate:
                    break
                change = float(np.max(np.abs(new[asm.domain] - guess[asm.domain])))
                changes.append(change)
                guess = new
                if change < tolerance:
                    converged = True
                    break
        elif asm.has_tables:
            converged = False
            guess = temperature.copy()
            for iterations in range(1, max_iterations + 1):
                at = theta * guess + (1.0 - theta) * temperature
                big_k = asm.with_advection(asm.conduction(np.where(asm.domain, at, 0.0))
                                           + asm.convection_matrix)
                lhs = big_c / dt + theta * big_k
                rhs = (big_c / dt - (1.0 - theta) * big_k) @ np.where(asm.domain, temperature,
                                                                       0.0) + f
                new = guess.copy()
                _solve(lhs, rhs, free, fixed_idx, fixed_val, new)
                change = float(np.max(np.abs(new[asm.domain] - guess[asm.domain])))
                changes.append(change)
                guess = new
                if change < tolerance:
                    converged = True
                    break
        else:
            big_k = constant_k
            lhs = big_c / dt + theta * big_k
            rhs = (big_c / dt - (1.0 - theta) * big_k) @ np.where(asm.domain, temperature, 0.0) + f
            _solve(lhs, rhs, free, fixed_idx, fixed_val, new, cache, round(float(dt), 15))
        # the balance of the step: the residual of every row
        old = np.where(asm.domain, temperature, 0.0)
        nw = np.where(asm.domain, new, 0.0)
        at = theta * nw + (1.0 - theta) * old
        if varying:
            residual = (big_c @ (nw - old) / dt + theta * (big_k1 @ nw)
                        + (1.0 - theta) * (big_k0 @ old) - f)
        else:
            residual = big_c @ (nw - old) / dt + (big_k @ at) - f
        step_reactions = {int(i): float(residual[i]) * dt for i in fixed_idx}
        for i, v in step_reactions.items():
            reactions[i] = reactions.get(i, 0.0) + v
        balance["fixed"] += sum(step_reactions.values())
        if varying:
            balance["convection"] += dt * float(np.sum(
                theta * (parts1["convection"] - big_h1 @ nw)
                + (1.0 - theta) * (parts0["convection"] - big_h0 @ old)))
            if asm.surface:
                balance["surface"] += dt * float(np.sum(
                    theta * (f_s1 - big_s1 @ nw) + (1.0 - theta) * (f_s0 - big_s0 @ old)))
            _devices_step(asm, result, t, t1, dt, theta, working, old, nw)
        else:
            balance["convection"] += dt * float(np.sum(f_theta["convection"]
                                                       - asm.convection_matrix @ at))
        balance["flux"] += dt * float(np.sum(f_theta["flux"]))
        balance["source"] += dt * float(np.sum(f_theta["source"]))
        if asm.advection_matrix is not None:
            balance["advection"] -= dt * float(np.sum(asm.advection_matrix @ at))
        result.steps.append(float(dt))
        result.times.append(t1)
        result.iterations.append(iterations)
        result.changes.extend(changes)
        temperature = new
        if probes:
            history.append(_probe(temperature, probes))
        t, parts0 = t1, parts1
        if not converged:
            result.converged = False
            result.warnings.append(warning(
                "picard_surface" if asm.surface else "picard_k", time=t1, passes=max_iterations,
                change=changes[-1], tolerance=tolerance))
            break
    stored1 = float(ones @ (big_c @ np.where(asm.domain, temperature, 0.0)))
    balance["stored"] = stored1 - stored0
    result.balance = balance
    result.reactions = reactions
    temperature[~asm.domain] = np.nan
    result.temperature = temperature
    if probes:
        result.history = np.array(history)
    return result


# ------------------------------------------------------------------ the enthalpy (spec 033)
class _Enthalpy:
    """The enthalpy of every node (D3): H_i(T) = sum_e m_ie h_e(T), m_ie the
    lumped capacity of spec 028 with density 1 (the diagonal scaled, Z&T
    17.20: positive, adding up to the volume of the element). The elements
    are grouped in classes of one (water, rho c); those without water add up
    to a linear part, sum m_ie rho_c (T - T_ref). With them, T*_i (the
    maximum of the apparent capacity of the node, among the candidates of the
    curves of its materials) and the Jordan decomposition of Tubini et al.
    (2021), Eqs. (18)-(19). With a water content per element (spec 041,
    D10) each node has the content of the water that the weights m_ie give it,
    sum_e m_ie theta_e / sum_e m_ie: the water of the mesh, sum_i m_i theta_i,
    is that of its elements, and the classes are still one per material."""

    def __init__(self, system: ThermalSystem, asm: "Assembly") -> None:
        self.c = system.constants
        n = asm.n
        self.linear = np.zeros(n)
        weights: dict[tuple[int, float], np.ndarray] = {}
        masses: dict[tuple[int, float], np.ndarray] = {}         # the water of each node
        seen: dict[tuple[int, float], set[float]] = {}
        capacity = np.asarray(system.capacity, dtype=float)
        for kind in asm.kinds:
            m = element_masses(system.nodes, kind.conn, np.ones(len(kind.index)),
                               system.axisymmetric, lumped=True)
            diag = np.einsum("eaa->ea", m)                                  # (e, n)
            w_of = asm.water_of[kind.index]
            dry = w_of < 0
            if np.any(dry):
                np.add.at(self.linear, kind.conn[dry],
                          diag[dry] * capacity[kind.index][dry][:, None])
            for row in np.flatnonzero(~dry):
                w = int(w_of[row])
                rc = 0.0 if system.waters[w].components else float(capacity[kind.index[row]])
                weights.setdefault((w, rc), np.zeros(n))
                np.add.at(weights[(w, rc)], kind.conn[row], diag[row])
                if asm.content is not None:
                    masses.setdefault((w, rc), np.zeros(n))
                    np.add.at(masses[(w, rc)], kind.conn[row], diag[row]
                              * asm.content[kind.index[row]])
                    seen.setdefault((w, rc), set()).add(float(asm.content[kind.index[row]]))
        #: (water, rho c, weights, the nodes where the weight is not 0)
        self.classes = []
        #: whether the content of the water of each class is one per node (spec 041)
        self.varied = []
        for key, wt in sorted(weights.items()):
            w, rc = key
            nodes, water = np.flatnonzero(wt > 0.0), system.waters[w]
            varied = asm.content is not None and len(seen[key]) > 1
            if varied:
                water = water.at(masses[key][nodes] / wt[nodes])
            elif asm.content is not None:
                water = water.at(next(iter(seen[key])))
            self.classes.append((water, rc, wt, nodes))
            self.varied.append(varied)
        self.lowest = max((water.lowest(self.c) for water, *_ in self.classes),
                          default=-math.inf)
        self._star(n)

    def _star(self, n: int) -> None:
        """T*_i and C_a,i(T*_i) (D4): +inf at a node without water."""
        self.tstar = np.full(n, np.inf)
        self.castar = np.zeros(n)
        signature: dict[tuple[int, ...], list[int]] = {}
        member = [set(nodes.tolist()) for *_x, nodes in self.classes]
        for i in sorted(set().union(*member)) if member else ():
            signature.setdefault(tuple(c for c, s in enumerate(member) if i in s), []).append(i)
        for sig, nodes in signature.items():
            nodes = np.asarray(nodes)
            if any(self.varied[c] for c in sig):
                self._star_varied(sig, nodes)
                continue
            cands = np.unique(np.concatenate([self.classes[c][0].candidates()
                                              for c in sig]))
            ca = np.repeat(self.linear[nodes][:, None], len(cands), axis=1)
            for c in sig:
                water, rc, wt, _nd = self.classes[c]
                ca = ca + wt[nodes][:, None] * water.apparent(cands, rc, self.c)[None, :]
            j = np.argmax(ca, axis=1)
            self.tstar[nodes] = cands[j]
            self.castar[nodes] = ca[np.arange(len(nodes)), j]
        finite = np.isfinite(self.tstar)
        self.hstar = np.zeros(n)
        self.hstar[finite] = self.value(np.where(finite, self.tstar, 0.0))[finite]

    def _star_varied(self, sig, nodes) -> None:
        """``_star`` of the nodes whose water has a content of its own each
        (spec 041, D10): the candidates are of each node."""
        parts, waters = [], []
        for c in sig:
            water, _rc, _wt, own = self.classes[c]
            if self.varied[c]:
                water = water.at(water.content[np.searchsorted(own, nodes)])
            cands = water.candidates()
            parts.append(np.broadcast_to(cands, (len(nodes), cands.shape[-1])))
            waters.append(water if not self.varied[c] else water.at(water.content[:, None]))
        cands = np.sort(np.concatenate(parts, axis=1), axis=1)
        ca = np.repeat(self.linear[nodes][:, None], cands.shape[1], axis=1)
        for c, water in zip(sig, waters):
            _w, rc, wt, _nd = self.classes[c]
            ca = ca + wt[nodes][:, None] * water.apparent(cands, rc, self.c)
        j = np.argmax(ca, axis=1)
        at = np.arange(len(nodes))
        self.tstar[nodes] = cands[at, j]
        self.castar[nodes] = ca[at, j]

    def value(self, t: np.ndarray) -> np.ndarray:
        """H(T), one per node."""
        out = self.linear * (t - fz.T_REF)
        for water, rc, wt, nodes in self.classes:
            out[nodes] += wt[nodes] * water.enthalpy(t[nodes], rc, self.c)
        return out

    def apparent(self, t: np.ndarray) -> np.ndarray:
        out = self.linear.copy()
        for water, rc, wt, nodes in self.classes:
            out[nodes] += wt[nodes] * water.apparent(t[nodes], rc, self.c)
        return out

    def latent(self, t: np.ndarray) -> np.ndarray:
        """The latent heat held in the liquid water of every node."""
        out = np.zeros(len(t))
        for water, _rc, wt, nodes in self.classes:
            out[nodes] += wt[nodes] * water.latent_part(t[nodes], self.c)
        return out

    def p(self, t):
        return np.where(t <= self.tstar, self.apparent(t), self.castar)

    def q(self, t):
        return np.where(t <= self.tstar, 0.0, self.castar - self.apparent(t))

    def h1(self, t):
        return np.where(t <= self.tstar, self.value(t),
                        self.hstar + self.castar * (t - np.where(np.isfinite(self.tstar),
                                                                 self.tstar, 0.0)))

    def h2(self, t):
        return self.h1(t) - self.value(t)


def _ncz(asm: "Assembly", ent: _Enthalpy, big_k, b, t, fixed_idx, fixed_val, free,
         tolerance, max_iterations):
    """One implicit Euler step H(T) + A T = b, A = dt K, by NCZ (Tubini et al.
    2021, Eqs. 20-26) **with the sign of their Eq. (21)**: the outer iterates
    solve h1(T) + (A - Q) T = b + h2(T_prev) - Q T_prev (their Eqs. 22, 24-26
    write A + Q, whose fixed point is not the solution: spec 033, plan). The
    convergence: |r_i| / (P_i - Q_i + A_ii) < tolerance at every free node.
    Returns (T, outer passes, converged)."""
    a = big_k
    a_ff = a[free][:, free].tocsr()
    a_fx = a[free][:, fixed_idx]
    adiag = a.diagonal()
    rhs_fixed = a_fx @ fixed_val if len(fixed_idx) else 0.0
    tk = np.where(free, np.minimum(t, ent.tstar), t)
    tk[fixed_idx] = fixed_val
    passes = 0
    for _outer in range(max_iterations):
        passes += 1
        qd = ent.q(tk)
        d = b + ent.h2(tk) - qd * tk
        tl = tk
        for _inner in range(max_iterations):
            pd = ent.p(tl)
            lhs = (a_ff + diags((pd - qd)[free])).tocsc()
            rhs = (d - ent.h1(tl) + pd * tl)[free] - rhs_fixed
            new = tl.copy()
            try:
                new[free] = factorised(lhs).solve(rhs)
            except RuntimeError as exc:                          # singular
                raise ThermalError([f"the system is singular: {exc}"]) from None
            r_in = (ent.h1(new) - qd * new + a @ new - d)[free]
            scale = np.abs(pd - qd + adiag)[free]
            tl = new
            if np.all(np.abs(r_in) <= tolerance * scale):
                break
        r_out = (ent.value(tl) + a @ tl - b)[free]
        scale = np.abs(ent.p(tl) - ent.q(tl) + adiag)[free]
        tk = tl
        if np.all(np.abs(r_out) <= tolerance * scale):
            return tk, passes, True
    return tk, passes, False


def _enthalpy_transient(system: ThermalSystem, asm: "Assembly", initial, start, end, steps,
                        growth, tolerance, max_iterations, probes) -> ThermalResult:
    """The transient with water (spec 033, D3, D4): every step H(T1) - H(T0) +
    dt [K(T1) T1 - f1] = 0, by NCZ, with Picard on K when a table or a law
    makes it depend on the temperature (Tubini et al. 2021, ap. C: every
    pass conserves the energy). The balance (D16): the heat stored is
    sum_i [H_i(T_end) - H_i(T_start)], its latent part apart."""
    sizes = step_sizes(end - start, steps, growth)
    temperature = np.asarray(initial, dtype=float).copy()
    if np.any(~np.isfinite(temperature[asm.domain])):
        raise ThermalError(["the initial temperature is not given at every node of the domain"])
    ent = _Enthalpy(system, asm)
    result = ThermalResult(np.full(asm.n, np.nan), steady=False, theta=1.0, lumped=True,
                           times=[float(start)], enthalpy=True)
    zero = np.where(asm.domain, temperature, 0.0)
    stored0, latent0 = float(np.sum(ent.value(zero))), float(np.sum(ent.latent(zero)))
    balance = {"fixed": 0.0, "convection": 0.0, "flux": 0.0, "source": 0.0}
    history = [_probe(temperature, probes)] if probes else []
    reactions: dict[int, float] = {}
    t = start
    varying = asm.has_tables or asm.has_laws
    constant_k = (None if varying or asm.varying
                  else asm.with_advection(asm.conduction(None) + asm.convection_matrix))
    if asm.advection_matrix is not None:
        balance["advection"] = 0.0                       # spec 034, D10
    if asm.surface:
        balance["surface"] = 0.0                         # spec 035, D21
    _say_peclet(system, result)
    _devices_start(asm, result)
    coldest = np.inf
    lagging = []                     # (t, the last change) where Picard did not settle
    for dt in sizes:
        dt = float(dt)
        t1 = t + dt
        fixed = asm.fixed_values(t1)
        fixed_idx = np.array(sorted(fixed), dtype=np.int64)
        fixed_val = np.array([fixed[i] for i in fixed_idx])
        free = asm.domain.copy()
        free[fixed_idx] = False
        old = np.where(asm.domain, temperature, 0.0)
        working = asm.working(t, old) if asm.varying else None          # spec 035, D13
        big_h = asm.convection_at(t1, working)
        parts = asm.loads(t1, working)
        f = parts["flux"] + parts["convection"] + parts["source"]
        b = ent.value(old) + dt * f
        guess = old.copy()
        guess[fixed_idx] = fixed_val
        passes, changes, converged = 0, [], False
        iterate = varying or asm.surface                 # spec 035, D20
        f_s = None
        for _pass in range(max_iterations if iterate else 1):
            big_k = (asm.with_advection(asm.conduction(guess if varying else None) + big_h)
                     if varying or asm.varying else constant_k)
            if asm.surface:
                big_s, f_s = asm.surface_at(t1, guess)
                big_k = big_k + big_s
                b = ent.value(old) + dt * (f + f_s)
            new, used, ok = _ncz(asm, ent, (dt * big_k).tocsr(), b, guess, fixed_idx,
                                 fixed_val, free, tolerance, max_iterations)
            passes += used
            change = float(np.max(np.abs(new[asm.domain] - guess[asm.domain])))
            changes.append(change)
            guess = new
            converged = ok and (not iterate or change < tolerance)
            if not ok or converged:
                break
        if ok and not converged:
            # Picard on k did not settle (a law whose k jumps where the water freezes
            # may cycle): every pass conserves the energy, and its convergence is not
            # needed for a conservative step (Tubini et al. 2021, ap. C): the step
            # stands, with k of its last pass, and it is said
            lagging.append((t1, changes[-1]))
            converged = True
        new = guess
        coldest = min(coldest, float(np.min(new[asm.domain])))
        residual = ent.value(new) - ent.value(old) + dt * (
            big_k @ new - f - (f_s if f_s is not None else 0.0))
        step_reactions = {int(i): float(residual[i]) for i in fixed_idx}
        for i, v in step_reactions.items():
            reactions[i] = reactions.get(i, 0.0) + v
        balance["fixed"] += sum(step_reactions.values())
        balance["convection"] += dt * float(np.sum(parts["convection"] - big_h @ new))
        if f_s is not None:
            balance["surface"] += dt * float(np.sum(f_s - big_s @ new))
        balance["flux"] += dt * float(np.sum(parts["flux"]))
        balance["source"] += dt * float(np.sum(parts["source"]))
        if asm.advection_matrix is not None:
            balance["advection"] -= dt * float(np.sum(asm.advection_matrix @ new))
        if asm.varying:
            _devices_step(asm, result, t, t1, dt, 1.0, working, old, new)
        result.steps.append(dt)
        result.times.append(t1)
        result.iterations.append(passes)
        result.changes.extend(changes)
        temperature = np.where(asm.domain, new, np.nan)
        if probes:
            history.append(_probe(temperature, probes))
        t = t1
        if not converged:
            result.converged = False
            result.warnings.append(warning(
                "ncz", time=t1, passes=max_iterations, tolerance=tolerance))
            break
    end_t = np.where(asm.domain, temperature, 0.0)
    balance["stored"] = float(np.sum(ent.value(end_t))) - stored0
    balance["latent"] = float(np.sum(ent.latent(end_t))) - latent0
    if lagging:
        worst = max(c for _t, c in lagging)
        result.warnings.append(warning(
            "lagging_surface" if asm.surface else "lagging_k", steps=len(lagging),
            time=lagging[0][0], passes=max_iterations, change=worst, tolerance=tolerance))
    if coldest < ent.lowest:
        result.warnings.append(warning("too_cold", coldest=coldest, lowest=ent.lowest))
    result.balance = balance
    result.reactions = reactions
    result.temperature = temperature
    if probes:
        result.history = np.array(history)
    return result


def water_fields(system: ThermalSystem, temperature: np.ndarray):
    """(f, theta_u, theta_i) of every element at its centre, with the
    temperature there (spec 033, D15): the unfrozen fraction, the unfrozen water
    and the ice (as water); NaN in an element without water."""
    n = len(system.elements)
    out = np.full((3, n), np.nan)
    if system.water_of is None:
        return out
    nodes = np.asarray(system.nodes, dtype=float)
    for e, el in enumerate(system.elements):
        w = int(system.water_of[e])
        if w < 0:
            continue
        water = system.water(e)
        shape = SHAPES[len(el)]
        at = float(np.dot(shape.shape_functions(*shape.local_of(*shape.CENTRE)),
                          temperature[list(el)]))
        f = float(water.fraction(at))
        out[:, e] = (f, water.content * f, water.content * (1.0 - f))
    return out


# ------------------------------------------------------------------ fields
def element_fields(system: ThermalSystem, temperature: np.ndarray, tensors: bool = False):
    """(gradient, flux) of every element at its centre, (e, 2) each: grad T =
    grad N a and q = -k grad T (Eq. 7.18), k1 of its table at the
    temperature of the centre; with ``tensors``, also (kxx, kyy, kxy) of
    each there, (e, 3)."""
    nodes = np.asarray(system.nodes, dtype=float)
    tensor = _unit_tensor(system.ratio, system.angle)
    grads, fluxes, ks = [], [], []
    for e, el in enumerate(system.elements):
        shape = SHAPES[len(el)]
        local = shape.local_of(*shape.CENTRE)
        xy = nodes[list(el)]
        dn = np.asarray(shape.shape_derivatives_local(*local))           # (n, 2)
        jac = dn.T @ xy                                                    # (2, 2)
        grad_n = np.linalg.solve(jac, dn.T)                               # (2, n)
        a = temperature[list(el)]
        grad = grad_n @ a
        k1 = float(system.k1[e])
        if system.table_of is not None and system.table_of[e] >= 0:
            at = float(np.dot(shape.shape_functions(*local), a))
            k1 = float(table_value(system.tables[system.table_of[e]], at))
        if system.water_of is not None and system.water_of[e] >= 0:
            water = system.water(e)
            if water.law is not None:
                at = float(np.dot(shape.shape_functions(*local), a))
                k1 = float(water.conductivity(at, system.constants))
        grads.append(grad)
        fluxes.append(-k1 * tensor[e] @ grad)
        ks.append((k1 * tensor[e][0, 0], k1 * tensor[e][1, 1], k1 * tensor[e][0, 1]))
    out = np.array(grads).reshape(-1, 2), np.array(fluxes).reshape(-1, 2)
    return out + (np.array(ks).reshape(-1, 3),) if tensors else out


def probe_of(system: ThermalSystem, element: int, x: float, y: float
             ) -> tuple[tuple[int, ...], np.ndarray]:
    """(nodes, weights) of the point (x, y) of an element: T = sum w a."""
    el = system.elements[element]
    shape = SHAPES[len(el)]
    xy = [tuple(p) for p in np.asarray(system.nodes, dtype=float)[list(el)]]
    local = loads.local_coordinates(shape, xy, x, y)
    return tuple(el), np.asarray(shape.shape_functions(*local))
