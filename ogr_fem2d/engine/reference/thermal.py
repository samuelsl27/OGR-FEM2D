# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.linalg import splu

from . import freezing as fz
from . import loads
from .dynamics import SHAPES, TimeFunction, element_masses
from .quadrature import mass_rule

#: Picard's defaults (D15), shown with the result
TOLERANCE = 1.0e-4
MAX_ITERATIONS = 50


class ThermalError(ValueError):
    """The thermal problem cannot be solved as given (its reasons)."""


# ------------------------------------------------------------------ the input
@dataclass(frozen=True)
class Fixed:
    """A temperature imposed at a node: ``value`` times its function at t."""
    node: int
    value: float
    function: TimeFunction | None = None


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
    function), through ``h`` (W/m2/C)."""
    nodes: tuple[int, ...]
    h: float
    medium: float
    function: TimeFunction | None = None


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
        #: the waters whose conductivity is a law (D9)
        self.laws = [i for i, w in enumerate(system.waters) if w.law is not None
                     and np.any(self.water_of == i)]
        self.has_laws = bool(self.laws)
        self._sides = self._side_parts()
        #: the advection (spec 034): constant in a stage (the velocity is), or None
        self.advection_matrix = self._advection() if system.velocity is not None else None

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
            if (self.has_tables or self.has_laws) and temperature is not None:
                at = np.einsum("gn,en->eg", kind.big_n, temperature[kind.conn])
                for i, table in enumerate(self.system.tables):
                    rows = self.table_of[kind.index] == i
                    if np.any(rows):
                        k1[rows] = table_value(table, at[rows])
                for i in self.laws:
                    rows = self.water_of[kind.index] == i
                    if np.any(rows):
                        k1[rows] = self.system.waters[i].conductivity(at[rows],
                                                                      self.system.constants)
            d = k1[..., None, None] * self.tensor[kind.index][:, None]           # (e, g, 2, 2)
            blocks = np.einsum("eg,egca,egcd,egdb->eab", kind.factor, kind.grad, d, kind.grad)
            out = out + _scatter(kind.conn, blocks, self.n)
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
        for c in self.system.convections:
            vec, mat = self._side_integrals(c.nodes)
            conv.append((np.asarray(c.nodes), vec, c))
            nd = np.asarray(c.nodes)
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

    def loads(self, t: float) -> dict[str, np.ndarray]:
        """The parts of f at time t: the fluxes (sides and nodes), the
        convection (h T_m int N) and the sources."""
        flux_sides, conv = self._sides
        flux = np.zeros(self.n)
        for nodes, vec, c in flux_sides:
            np.add.at(flux, nodes, _at(c.value, c.function, t) * vec)
        for c in self.system.fluxes:
            flux[c.node] += _at(c.value, c.function, t)
        medium = np.zeros(self.n)
        for nodes, vec, c in conv:
            np.add.at(medium, nodes, c.h * _at(c.medium, c.function, t) * vec)
        return {"flux": flux, "convection": medium, "source": self.source()}

    def fixed_values(self, t: float) -> dict[int, float]:
        return {c.node: _at(c.value, c.function, t) for c in self.system.fixed}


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
            lu = splu(sub)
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
    if not system.fixed and not any(c.h > 0.0 for c in system.convections):
        raise ThermalError(["no temperature is imposed and no convection exchanges heat: "
                            "the steady state is not unique (spec 029, D18)"])
    fixed = asm.fixed_values(t)
    fixed_idx = np.array(sorted(fixed), dtype=np.int64)
    fixed_val = np.array([fixed[i] for i in fixed_idx])
    free = asm.domain.copy()
    free[fixed_idx] = False
    parts = asm.loads(t)
    f = parts["flux"] + parts["convection"] + parts["source"]
    result = ThermalResult(np.full(asm.n, np.nan), steady=True, times=[t])
    iterations, changes = 1, []
    if not (asm.has_tables or asm.has_laws):
        temperature = np.zeros(asm.n)
        big_k = asm.with_advection(asm.conduction(None) + asm.convection_matrix)
        _solve(big_k, f, free, fixed_idx, fixed_val, temperature)
    else:
        # Picard from a uniform field: the mean of the temperatures given
        given = list(fixed.values()) + [_at(c.medium, c.function, t)
                                        for c in system.convections if c.h > 0.0]
        temperature = np.full(asm.n, float(np.mean(given)))
        result.converged = False
        for iterations in range(1, max_iterations + 1):
            big_k = asm.with_advection(asm.conduction(temperature) + asm.convection_matrix)
            new = temperature.copy()
            _solve(big_k, f, free, fixed_idx, fixed_val, new)
            change = float(np.max(np.abs(new[asm.domain] - temperature[asm.domain])))
            changes.append(change)
            temperature = new
            if change < tolerance:
                result.converged = True
                break
    result.iterations, result.changes = [iterations], changes
    residual = big_k @ temperature - f
    reactions = {int(i): float(residual[i]) for i in fixed_idx}
    conv = float(np.sum(parts["convection"] - asm.convection_matrix @ temperature))
    result.balance = {"fixed": float(sum(reactions.values())), "convection": conv,
                      "flux": float(np.sum(parts["flux"])),
                      "source": float(np.sum(parts["source"])), "stored": 0.0}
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
        water = system.waters[system.water_of[e]]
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
        result.warnings.append(
            f"the advection: the cell Peclet number rho_w c_w |q| h / (2 k) passes 1 in {over} "
            f"element(s), the largest {p[e]:.4g} at ({centres[e][0]:.6g}, {centres[e][1]:.6g}): "
            "there Galerkin's temperatures may oscillate (spec 034, D9: deduced in one dimension "
            "with linear elements); smaller elements along the flow do not")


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
            result.warnings.append(
                f"the shortest step, {sizes.min():.6g} s, is below the bound of the consistent "
                f"capacity, {b:.6g} s, of the element at ({bx:.6g}, {by:.6g}) (rho c e^2 / 6 k "
                "theta, e its shortest side: an estimate of one dimension): where the "
                "temperature changes fast in such an element it may go beyond those of the "
                "data; the lumped capacity, smaller elements there, or longer steps, do not")
    balance = {"fixed": 0.0, "convection": 0.0, "flux": 0.0, "source": 0.0}
    if asm.advection_matrix is not None:
        balance["advection"] = 0.0                       # spec 034, D10
    history = [_probe(temperature, probes)] if probes else []
    reactions: dict[int, float] = {}
    cache: dict = {}
    t = start
    parts0 = asm.loads(t)
    constant_k = (None if asm.has_tables
                  else asm.with_advection(asm.conduction(None) + asm.convection_matrix))
    big_k = constant_k
    _say_peclet(system, result)
    for dt in sizes:
        t1 = t + float(dt)
        fixed = asm.fixed_values(t1)
        fixed_idx = np.array(sorted(fixed), dtype=np.int64)
        fixed_val = np.array([fixed[i] for i in fixed_idx])
        free = asm.domain.copy()
        free[fixed_idx] = False
        parts1 = asm.loads(t1)
        f_theta = {k: theta * parts1[k] + (1.0 - theta) * parts0[k] for k in parts1}
        f = f_theta["flux"] + f_theta["convection"] + f_theta["source"]
        new = temperature.copy()
        iterations, changes, converged = 1, [], True
        if asm.has_tables:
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
        residual = big_c @ (nw - old) / dt + (big_k @ at) - f
        step_reactions = {int(i): float(residual[i]) * dt for i in fixed_idx}
        for i, v in step_reactions.items():
            reactions[i] = reactions.get(i, 0.0) + v
        balance["fixed"] += sum(step_reactions.values())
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
            result.warnings.append(
                f"k(T): Picard did not converge at t = {t1:.6g} s in {max_iterations} passes "
                f"(last change {changes[-1]:.3g} C, tolerance {tolerance:g} C): the stage stops "
                "there and its temperatures are not valid")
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
    (2021), Eqs. (18)-(19)."""

    def __init__(self, system: ThermalSystem, asm: "Assembly") -> None:
        self.c = system.constants
        n = asm.n
        self.linear = np.zeros(n)
        weights: dict[tuple[int, float], np.ndarray] = {}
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
        #: (water, rho c, weights, the nodes where the weight is not 0)
        self.classes = [(system.waters[w], rc, wt, np.flatnonzero(wt > 0.0))
                        for (w, rc), wt in sorted(weights.items())]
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
                new[free] = splu(lhs).solve(rhs)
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
    constant_k = (None if varying
                  else asm.with_advection(asm.conduction(None) + asm.convection_matrix))
    if asm.advection_matrix is not None:
        balance["advection"] = 0.0                       # spec 034, D10
    _say_peclet(system, result)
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
        parts = asm.loads(t1)
        f = parts["flux"] + parts["convection"] + parts["source"]
        old = np.where(asm.domain, temperature, 0.0)
        b = ent.value(old) + dt * f
        guess = old.copy()
        guess[fixed_idx] = fixed_val
        passes, changes, converged = 0, [], False
        for _pass in range(max_iterations if varying else 1):
            big_k = (asm.with_advection(asm.conduction(guess) + asm.convection_matrix)
                     if varying else constant_k)
            new, used, ok = _ncz(asm, ent, (dt * big_k).tocsr(), b, guess, fixed_idx,
                                 fixed_val, free, tolerance, max_iterations)
            passes += used
            change = float(np.max(np.abs(new[asm.domain] - guess[asm.domain])))
            changes.append(change)
            guess = new
            converged = ok and (not varying or change < tolerance)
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
        residual = ent.value(new) - ent.value(old) + dt * (big_k @ new - f)
        step_reactions = {int(i): float(residual[i]) for i in fixed_idx}
        for i, v in step_reactions.items():
            reactions[i] = reactions.get(i, 0.0) + v
        balance["fixed"] += sum(step_reactions.values())
        balance["convection"] += dt * float(np.sum(parts["convection"]
                                                   - asm.convection_matrix @ new))
        balance["flux"] += dt * float(np.sum(parts["flux"]))
        balance["source"] += dt * float(np.sum(parts["source"]))
        if asm.advection_matrix is not None:
            balance["advection"] -= dt * float(np.sum(asm.advection_matrix @ new))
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
            result.warnings.append(
                f"the phase change: NCZ did not converge at t = {t1:.6g} s in {max_iterations} "
                f"passes (tolerance {tolerance:g} C; Tubini et al. 2021 prove its convergence "
                "for finite volumes, not for every element: spec 033, D4): the stage stops "
                "there and its temperatures are not valid")
            break
    end_t = np.where(asm.domain, temperature, 0.0)
    balance["stored"] = float(np.sum(ent.value(end_t))) - stored0
    balance["latent"] = float(np.sum(ent.latent(end_t))) - latent0
    if lagging:
        worst = max(c for _t, c in lagging)
        result.warnings.append(
            f"the conductivity: in {len(lagging)} step(s), the first at t = {lagging[0][0]:.6g} "
            f"s, Picard did not settle in {max_iterations} passes (largest last change "
            f"{worst:.3g} C, tolerance {tolerance:g} C); those steps keep the conductivity of "
            "their last pass, and the energy is conserved all the same (Tubini et al. 2021, "
            "ap. C; spec 033, D4)")
    if coldest < ent.lowest:
        result.warnings.append(
            f"the temperature fell to {coldest:.6g} C, below {ent.lowest:.6g} C, where the "
            "apparent capacity by components may be negative (spec 033, plan): the enthalpy "
            "is not monotonic there")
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
        water = system.waters[w]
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
            water = system.waters[system.water_of[e]]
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
