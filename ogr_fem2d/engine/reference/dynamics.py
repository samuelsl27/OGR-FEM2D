# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The dynamics of a stage (spec 028): its functions of time, the mass, the
damping, the boundaries that absorb, the column of the free field, the
natural frequencies, and the step of Newmark as one more group of the stage
solver (docs/motor/dinamico.md).

Sources (read on the page, spec 028, D2; the derivations are in its
``plan.md``):

* Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite Element Method*,
  5th ed., vol. 1. The semi-discrete equation M a + C v + K u = f and the
  mass int N^T rho N dV, Eqs. (17.13)-(17.15), p. 471; the lumped mass by
  scaling the diagonal, Eq. (17.20) and Fig. 17.1, pp. 474-475; the damping
  of Rayleigh C = alpha M + beta K, Eq. (17.16), and its ratio in a mode,
  zeta = (alpha / w + beta w) / 2, Eqs. (17.67)-(17.68), p. 490; the natural
  frequencies, Eqs. (17.22)-(17.27), pp. 477-478; Newmark's scheme (GN22),
  Eqs. (18.62)-(18.69), pp. 515-516, with gamma = beta_1 and beta = beta_2 / 2,
  unconditionally stable with 2 beta >= gamma >= 1/2, Eq. (18.52), p. 512; the
  weak form of a boundary that radiates, Eqs. (19.14)-(19.20) and (19.29).
* Jaeger, J. C., Cook, N. G. W. and Zimmerman, R. W. (2007). *Fundamentals of
  Rock Mechanics*, 4th ed. The plane wave and its impedance, sigma = rho c v,
  Eqs. (11.9), (11.22) and (11.25), pp. 324-327; the reflection at a change of
  impedance, (Z1 - Z2) / (Z1 + Z2), Eq. (11.19), p. 326; the velocities
  c_T = sqrt(G / rho) and c_L = sqrt((lambda + 2 G) / rho), Eqs. (11.55) and
  (11.57), pp. 333-334.

**The step** (D3). With the increment du of a step of length dt from a state
(v, a), Eqs. (18.67)-(18.68) give

    a1 = du / (beta dt^2) - v / (beta dt) - (1 / (2 beta) - 1) a
    v1 = gamma du / (beta dt) + (1 - gamma / beta) v
         + dt (1 - gamma / (2 beta)) a

and the group adds to the internal forces M a1 + C v1 + K_s (w + du), K_s the
springs and w the displacement since the dynamic stages began, with the
tangent M / (beta dt^2) + gamma C / (beta dt) + K_s. With du = 0 they are the
forces of the prediction: the residual of the solver's iteration 0 is the
out-of-balance of the step. The solver sets the step before its first
iteration (``begin``), and the state only changes when it converges
(``accept``): a step cut in two, or solved again for a brittle drop, starts
from the same one.

**Imposed motion** (D10). An acceleration moves its dof by the same scheme
(so that it is the inertia force -M a of the relative motion); a velocity,
by the trapezium rule, its acceleration being its slope; a displacement,
with the velocity and the acceleration of its differences. Differentiating
a displacement with the recurrence above never dies out with gamma = 1/2
after a jump: v1 = 2 U / dt, then -2 U / dt, and so on.

**The error of the step** (D7): against an acceleration linear in the step,
(beta - 1/6) dt^2 (a1 - a); its largest, over the largest displacement, goes
with the result.

Units: those of the engine, m, kN, kPa, s: the mass, kN s^2 / m = t.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.linalg import eigh
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import eigsh

from . import element_q4, element_q8, element_t3, element_t6, loads
from .lu import factorised
from .quadrature import GAUSS_3, mass_rule

SHAPES = {3: element_t3, 4: element_q4, 6: element_t6, 8: element_q8}

TABLE, HARMONIC = "table", "harmonic"
FUNCTION_KINDS = (TABLE, HARMONIC)
#: what a function of time drives; after its end a force and a displacement keep their
#: last value, a velocity and an acceleration are nought (D9)
FORCE, DISPLACEMENT, VELOCITY, ACCELERATION = "force", "displacement", "velocity", "acceleration"
MOTIONS = (DISPLACEMENT, VELOCITY, ACCELERATION)


# ------------------------------------------------------------ functions of time
@dataclass(frozen=True)
class TimeFunction:
    """A function of time (D9): a ``table`` of (t, value), straight between
    its points and starting at t = 0; or a ``harmonic`` one, amplitude
    sin(2 pi frequency (t - delay) + phase), nought before its delay and
    lasting ``cycles`` cycles (0: without end; a half is a pulse)."""
    kind: str = TABLE
    points: tuple[tuple[float, float], ...] = ((0.0, 1.0),)
    amplitude: float = 1.0
    frequency: float = 1.0
    phase: float = 0.0                     # degrees
    delay: float = 0.0
    cycles: float = 0.0

    def problems(self) -> list[str]:
        if self.kind not in FUNCTION_KINDS:
            return [f"kind {self.kind!r} is not one of {FUNCTION_KINDS}"]
        out = []
        if self.kind == TABLE:
            if not self.points or any(len(p) != 2 or not all(math.isfinite(x) for x in p)
                                      for p in self.points):
                return ["a table needs its points, each two finite numbers (t, value)"]
            if self.points[0][0] != 0.0:
                out.append("a table starts at t = 0")
            if any(b[0] <= a[0] for a, b in zip(self.points, self.points[1:])):
                out.append("the times of a table increase")
            return out
        if not all(math.isfinite(x) for x in (self.amplitude, self.frequency, self.phase,
                                              self.delay, self.cycles)):
            return ["every number of a harmonic function is finite"]
        if self.frequency <= 0.0:
            out.append("the frequency is positive")
        if self.delay < 0.0 or self.cycles < 0.0:
            out.append("the delay and the cycles are not negative")
        return out

    @property
    def end(self) -> float:
        """When it ends: the last time of its table, or of its last cycle."""
        if self.kind == TABLE:
            return self.points[-1][0]
        return self.delay + self.cycles / self.frequency if self.cycles else math.inf

    def _angle(self, t: float) -> float:
        return (2.0 * math.pi * self.frequency * (t - self.delay)
                + math.radians(self.phase))

    def value(self, t: float, drives: str = FORCE) -> float:
        """Its value at ``t`` when it drives a force, a displacement, a
        velocity or an acceleration (what it does after its end)."""
        # a rounding past the end is the end
        past = t > self.end * (1.0 + 1e-12)
        if self.kind == TABLE:
            if past:
                return self.points[-1][1] if drives in (FORCE, DISPLACEMENT) else 0.0
            return float(np.interp(t, [p[0] for p in self.points], [p[1] for p in self.points]))
        if t < self.delay:
            return 0.0
        if past:
            return (self.amplitude * math.sin(self._angle(self.end))
                    if drives == DISPLACEMENT else 0.0)
        return self.amplitude * math.sin(self._angle(t))

    def integral(self, t: float) -> float:
        """The integral from 0 to ``t`` of the function driving a velocity
        or an acceleration (nought after its end), exact."""
        t = min(t, self.end)
        if self.kind == HARMONIC:
            if t <= self.delay:
                return 0.0
            return (self.amplitude / (2.0 * math.pi * self.frequency)
                    * (math.cos(math.radians(self.phase)) - math.cos(self._angle(t))))
        out = 0.0
        for (t0, v0), (t1, v1) in zip(self.points, self.points[1:]):
            if t <= t0:
                break
            stop = min(t, t1)
            v = v0 + (v1 - v0) * (stop - t0) / (t1 - t0)
            out += 0.5 * (v0 + v) * (stop - t0)
        return out

    def velocity(self, t: float, drives: str) -> float:
        """The velocity at ``t`` of a motion given by its velocity or by its
        acceleration (from rest)."""
        return self.integral(t) if drives == ACCELERATION else self.value(t, VELOCITY)


# ------------------------------------------------------------------- the mass
def _element_geometry(nodes, elements, axisymmetric: bool):
    """(N at the points (g, n), int factors (e, g)) of the rule of the mass
    on elements of one kind: the factor w det J / divisor (x 2 pi r)."""
    n = len(elements[0])
    shape, rule = SHAPES[n], mass_rule(n)
    xy = np.asarray(nodes, dtype=float)[np.asarray(elements, dtype=np.int64)]   # (e, n, 2)
    big_n = np.array([shape.shape_functions(*p) for p, _w in rule.points])
    dn = np.array([shape.shape_derivatives_local(*p) for p, _w in rule.points])   # (g, n, 2)
    w = np.array([w for _p, w in rule.points])
    jac = np.einsum("gna,enc->egac", dn, xy)
    det = jac[..., 0, 0] * jac[..., 1, 1] - jac[..., 0, 1] * jac[..., 1, 0]
    factor = w[None, :] * det / shape.DIVISOR
    if axisymmetric:
        factor = factor * 2.0 * math.pi * np.einsum("gn,en->eg", big_n, xy[..., 0])
    return big_n, factor


def element_masses(nodes, elements, densities, axisymmetric: bool = False,
                   lumped: bool = False) -> np.ndarray:
    """(e, n, n): the scalar mass of every element, the same for its two
    components: int rho N_a N_b dV (Eq. 17.15); with ``lumped``, its
    diagonal scaled to the mass of the element (Eq. 17.20, procedure 2)."""
    big_n, factor = _element_geometry(nodes, elements, axisymmetric)
    rho = np.asarray(densities, dtype=float)
    out = np.einsum("e,eg,ga,gb->eab", rho, factor, big_n, big_n)
    if not lumped:
        return out
    total = rho * factor.sum(axis=1)
    diagonal = np.einsum("eaa->ea", out)
    trace = diagonal.sum(axis=1)
    scale = np.divide(total, trace, out=np.zeros_like(total), where=trace != 0.0)
    lump = np.zeros_like(out)
    idx = np.arange(out.shape[1])
    lump[:, idx, idx] = diagonal * scale[:, None]
    return lump


def mass_matrix(nodes, elements, densities, n_dofs: int, axisymmetric: bool = False,
                lumped: bool = False) -> csr_matrix:
    """The mass of the elements on the dofs (2 n, 2 n + 1) of their nodes."""
    if not len(elements):
        return csr_matrix((n_dofs, n_dofs))
    m = element_masses(nodes, elements, densities, axisymmetric, lumped)
    conn = np.asarray(elements, dtype=np.int64)
    n = conn.shape[1]
    rows, cols = np.repeat(conn, n, axis=1).ravel(), np.tile(conn, (1, n)).ravel()
    v = m.ravel()
    out = coo_matrix((np.concatenate([v, v]),
                      (np.concatenate([2 * rows, 2 * rows + 1]),
                       np.concatenate([2 * cols, 2 * cols + 1]))), shape=(n_dofs, n_dofs))
    out = out.tocsr()
    out.eliminate_zeros()
    return out


def part_mass(xy, triangles, density: float, lumped: bool = False) -> np.ndarray:
    """(n, n): the scalar mass of one part of an element an XFEM joint cuts
    (spec 036, D6), the same for its two components: int rho N_a N_b dV over
    the part, with the element's shape functions on the nodes of the part
    (Wells 2001, Eq. 5.23, in the basis of the copies of spec 031, D2).
    ``xy``, the element's nodes; ``triangles``, the part in (xi, eta). Each
    triangle takes the rule of the mass (Eq. 17.15; spec 028, D6), the point
    of area coordinates l at sum l_i P_i, its weight w A_s det J (A_s the
    triangle's area in (xi, eta)): exact with straight sides. With
    ``lumped``, its diagonal scaled to the mass of the part (Eq. 17.20)."""
    xy = np.asarray(xy, dtype=float)
    n = len(xy)
    shape, rule = SHAPES[n], mass_rule(n)
    out = np.zeros((n, n))
    volume = 0.0
    for (x1, y1), (x2, y2), (x3, y3) in triangles:
        area = 0.5 * abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        for (l1, l2, l3), w in rule.points:
            xi = l1 * x1 + l2 * x2 + l3 * x3
            eta = l1 * y1 + l2 * y2 + l3 * y3
            local = (1.0 - xi - eta, xi, eta)
            big_n = np.asarray(shape.shape_functions(*local))
            jac = np.asarray(shape.shape_derivatives_local(*local)).T @ xy
            det = jac[0, 0] * jac[1, 1] - jac[0, 1] * jac[1, 0]
            factor = w * det * area
            out += density * factor * np.outer(big_n, big_n)
            volume += factor
    if lumped:
        diagonal = np.diag(out).copy()
        trace = diagonal.sum()
        out = np.diag(diagonal * (density * volume / trace if trace else 0.0))
    return out


def add_masses(mass, blocks, n_dofs: int) -> csr_matrix:
    """``mass`` plus the scalar masses ``blocks`` ((nodes, matrix)) on the
    dofs (2 n, 2 n + 1) of their nodes."""
    rows, cols, vals = [], [], []
    for nodes, mm in blocks:
        nodes = np.asarray(nodes, dtype=np.int64)
        k = len(nodes)
        r, c = np.repeat(nodes, k), np.tile(nodes, k)
        v = np.asarray(mm, dtype=float).ravel()
        rows += [2 * r, 2 * r + 1]
        cols += [2 * c, 2 * c + 1]
        vals += [v, v]
    if not rows:
        return mass
    extra = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                       shape=(n_dofs, n_dofs))
    out = (mass + extra).tocsr()
    out.eliminate_zeros()
    return out


#: the share of a beam's mass each of its nodes takes (first, [middle,] last): halves, or
#: the weights of Simpson's rule, positive
BEAM_SHARES = {2: (0.5, 0.5), 3: (1.0 / 6.0, 4.0 / 6.0, 1.0 / 6.0)}


def beam_mass_diagonal(beams, gravity: float, n_dofs: int) -> np.ndarray:
    """The mass of the beams (beam.SystemBeam) lumped in their nodes: rho A
    on the displacements and rho I on the rotations, per unit of length
    (Zienkiewicz and Taylor 2000, p. 472), by ``BEAM_SHARES`` of the length."""
    from . import beam as bm
    out = np.zeros(n_dofs)
    for b in beams:
        length = bm.length(b.xy)
        mass = sum(c.unit_weight * c.a for c in b.section.components) / gravity * length
        turning = sum(c.unit_weight * c.i for c in b.section.components) / gravity * length
        for k, share in enumerate(BEAM_SHARES[len(b.xy)]):
            u, v, r = b.dofs[3 * k:3 * k + 3]
            out[u] += share * mass
            out[v] += share * mass
            out[r] += share * turning
    return out


# ---------------------------------------------------------------- the damping
def rayleigh(f1: float, f2: float, ratio: float) -> tuple[float, float]:
    """(alpha, beta) of C = alpha M + beta K with the damping ratio
    ``ratio`` at the frequencies ``f1`` and ``f2`` (Hz): of Eq. (17.68),
    alpha = 2 ratio w1 w2 / (w1 + w2), beta = 2 ratio / (w1 + w2)."""
    w1, w2 = 2.0 * math.pi * f1, 2.0 * math.pi * f2
    return 2.0 * ratio * w1 * w2 / (w1 + w2), 2.0 * ratio / (w1 + w2)


def damping_ratio(alpha: float, beta: float, f: float) -> float:
    """Eq. (17.68): the ratio of a mode of frequency ``f`` (Hz)."""
    w = 2.0 * math.pi * f
    return 0.5 * (alpha / w + beta * w)


# ----------------------------------------------------------- the waves' boundary
def velocities(young: float, poisson: float, density: float) -> tuple[float, float]:
    """(c_L, c_T) of an isotropic medium, Eqs. (11.58) and (11.55)."""
    g = young / (2.0 * (1.0 + poisson))
    m = young * (1.0 - poisson) / ((1.0 + poisson) * (1.0 - 2.0 * poisson))
    return math.sqrt(m / density), math.sqrt(g / density)


def side_matrix(xy, normal_impedance: float, tangent_impedance: float,
                axisymmetric: bool = False, s0: float = 0.0, s1: float = 1.0) -> np.ndarray:
    """int N^T Z N dS over a side, or over its stretch (s0, s1) (its nodes
    ``xy`` in the order of loads.side_nodes, the body on its left), Z = Z_t I + (Z_n - Z_t) n n^T
    (D12): the damping matrix of the boundary, on (u1, v1, u2, v2, ...)."""
    n = len(xy)
    out = np.zeros((2 * n, 2 * n))
    for xi, w in loads.GAUSS_LEGENDRE_10:
        s, ws = s0 + 0.5 * (1.0 + xi) * (s1 - s0), 0.5 * w * (s1 - s0)
        big_n, dn = loads.side_functions(n, s)
        x = sum(big_n[a] * xy[a][0] for a in range(n))
        dx = sum(dn[a] * xy[a][0] for a in range(n))
        dy = sum(dn[a] * xy[a][1] for a in range(n))
        length = math.hypot(dx, dy)
        normal = (dy / length, -dx / length)
        z = tangent_impedance * np.eye(2) + (normal_impedance - tangent_impedance) * np.outer(
            normal, normal)
        factor = ws * length * (2.0 * math.pi * x if axisymmetric else 1.0)
        out += factor * np.kron(np.outer(big_n, big_n), z)
    return out


def assemble(blocks, n_dofs: int) -> csr_matrix:
    """The sum of dense ``blocks``, pairs (dofs, matrix)."""
    rows, cols, values = [], [], []
    for dofs, matrix in blocks:
        d = np.asarray(dofs, dtype=np.int64)
        rows.append(np.repeat(d, len(d)))
        cols.append(np.tile(d, len(d)))
        values.append(np.asarray(matrix, dtype=float).ravel())
    if not rows:
        return csr_matrix((n_dofs, n_dofs))
    return coo_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(n_dofs, n_dofs)).tocsr()


# ---------------------------------------------------------- the scheme of a step
@dataclass(frozen=True)
class Scheme:
    """Newmark's parameters (D3)."""
    beta: float = 0.25
    gamma: float = 0.5

    def problems(self) -> list[str]:
        if not (math.isfinite(self.beta) and math.isfinite(self.gamma)):
            return ["the parameters of Newmark are finite"]
        if self.gamma < 0.5 or 2.0 * self.beta < self.gamma:
            return [f"Newmark with gamma = {self.gamma:g} and beta = {self.beta:g} is not "
                    "unconditionally stable: it needs 2 beta >= gamma >= 1/2 (Zienkiewicz and "
                    "Taylor 2000, Eq. 18.52)"]
        return []

    def predicted(self, v, a, dt: float):
        """(a1, v1) with no increment (Eq. 18.68)."""
        b, g = self.beta, self.gamma
        return (-v / (b * dt) - (1.0 / (2.0 * b) - 1.0) * a,
                (1.0 - g / b) * v + dt * (1.0 - g / (2.0 * b)) * a)

    def factors(self, dt: float) -> tuple[float, float]:
        """What multiplies M and C in the tangent (Eq. 18.69)."""
        return 1.0 / (self.beta * dt * dt), self.gamma / (self.beta * dt)

    def moved(self, v: float, a: float, a1: float, dt: float) -> float:
        """The increment of displacement whose acceleration is ``a1``."""
        return dt * v + dt * dt * ((0.5 - self.beta) * a + self.beta * a1)


@dataclass(frozen=True)
class Motion:
    """A motion imposed on a dof: what it drives, its function and its
    factor; a displacement, that since the dynamic stages began."""
    dof: int
    drives: str
    function: TimeFunction
    factor: float = 1.0

    def step(self, scheme: Scheme, t1: float, dt: float, w: float, v: float, a: float
             ) -> tuple[float, float, float]:
        """(du, v1, a1) of the step that ends at ``t1`` (D10)."""
        x = self.factor * self.function.value(t1, self.drives)
        if self.drives == ACCELERATION:
            return (scheme.moved(v, a, x, dt),
                    v + dt * ((1.0 - scheme.gamma) * a + scheme.gamma * x), x)
        if self.drives == VELOCITY:
            return 0.5 * dt * (v + x), x, (x - v) / dt
        v1 = (x - w) / dt
        return x - w, v1, (v1 - v) / dt


# ------------------------------------------------- the column of the free field
#: the base of a column, per component: held, moved, or on a medium with an impedance
HELD, MOVED, ABSORBING = "held", "moved", "absorbing"


@dataclass(frozen=True)
class ColumnBase:
    """The base of a column in one component: ``held``; ``moved`` by a
    motion; or ``absorbing``, an impedance, with the ``inputs`` (the traction
    at a unit velocity, the function and what it drives) that come in
    through it."""
    kind: str = HELD
    motion: Motion | None = None
    impedance: float = 0.0
    inputs: tuple[tuple[float, TimeFunction, str], ...] = ()


@dataclass(frozen=True)
class SystemColumn:
    """The free field beside a lateral (D15): its sides from the bottom up,
    each the system dofs (x, y) of its nodes and their heights, and lambda,
    G and the density of its ground; ``outward`` (+1 to the right, -1 to
    the left); and its base in x and in y."""
    sides: tuple[tuple[tuple[tuple[int, int], ...], tuple[float, ...]], ...]
    properties: tuple[tuple[float, float, float], ...]
    outward: float
    base: tuple[ColumnBase, ColumnBase]


class Column:
    """A column solved beside the stage, elastic, with the stage's scheme,
    damping and kind of mass: u (shear, G) and v (lambda + 2 G) on the nodes
    of the lateral; and the force it makes on the dofs of the stage."""

    def __init__(self, system: SystemColumn, scheme: Scheme, alpha: float, beta: float,
                 lumped: bool, n_dofs: int):
        self.system, self.scheme, self.n_dofs = system, scheme, n_dofs
        index: dict[tuple[int, int], int] = {}
        for nodes, _y in system.sides:
            for d in nodes:
                index.setdefault(d, len(index))
        self.nodes = list(index)
        n = len(index)
        mass, shear, dilation = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
        # the forces on the stage: of the gradients (lambda v', G u') and of the velocities
        grad_x, grad_y = np.zeros((n, n)), np.zeros((n, n))
        vel_x, vel_y = np.zeros((n, n)), np.zeros((n, n))
        for (nodes, y), (lam, g, rho) in zip(system.sides, system.properties):
            ix = np.ix_([index[d] for d in nodes], [index[d] for d in nodes])
            y = np.asarray(y, dtype=float)
            cl, ct = math.sqrt((lam + 2.0 * g) / rho), math.sqrt(g / rho)
            me = np.zeros((len(y), len(y)))
            for xi, w in GAUSS_3:
                big_n, dn = loads.side_functions(len(y), 0.5 * (1.0 + xi))
                big_n, dn = np.asarray(big_n), np.asarray(dn)
                jac = dn @ y
                b, dy = dn / jac, 0.5 * w * jac
                nn, nb = np.outer(big_n, big_n), np.outer(big_n, b)
                me += rho * dy * nn
                shear[ix] += g * dy * np.outer(b, b)
                dilation[ix] += (lam + 2.0 * g) * dy * np.outer(b, b)
                grad_x[ix] += system.outward * lam * dy * nb
                grad_y[ix] += system.outward * g * dy * nb
                vel_x[ix] += rho * cl * dy * nn
                vel_y[ix] += rho * ct * dy * nn
            if lumped:
                me = np.diag(np.diag(me) * me.sum() / np.trace(me))
            mass[ix] += me
        self.mass = mass
        self.stiffness = (shear, dilation)
        self.beta_k = beta
        self.damping = [alpha * mass + beta * k for k in self.stiffness]
        for c, base in enumerate(system.base):
            self.damping[c][0, 0] += base.impedance
        self.gradients, self.velocity_forces = (grad_x, grad_y), (vel_x, vel_y)
        self._kept: dict = {}

    def zero_state(self):
        return np.zeros((2, 3, len(self.nodes)))       # component; (w, v, a); node

    @staticmethod
    def _free(base: ColumnBase) -> slice:
        return slice(0, None) if base.kind == ABSORBING else slice(1, None)

    @staticmethod
    def _input(base: ColumnBase, t: float) -> float:
        return sum(value * f.velocity(t, drives) for value, f, drives in base.inputs)

    def started(self, state, t: float):
        """``state`` with the accelerations of the equilibrium at ``t``."""
        out = np.array(state, dtype=float)
        for c, base in enumerate(self.system.base):
            w, v, _a = out[c]
            f = -self.stiffness[c] @ w - self.damping[c] @ v
            f[0] += self._input(base, t)
            a = np.zeros(len(w))
            if base.kind == MOVED:
                a[0] = (base.motion.factor * base.motion.function.value(t, ACCELERATION)
                        if base.motion.drives == ACCELERATION else _a[0])
                f = f - self.mass[:, 0] * a[0]
            free = self._free(base)
            a[free] = np.linalg.solve(self.mass[free, free], f[free])
            out[c, 2] = a
        return out

    def step(self, state, t1: float, dt: float):
        """(the state at ``t1``, the force on the stage's dofs there)."""
        out = np.zeros_like(state)
        n = len(self.nodes)
        c1, c2 = self.scheme.factors(dt)
        for c, base in enumerate(self.system.base):
            w, v, a = state[c]
            a1, v1 = self.scheme.predicted(v, a, dt)
            du = np.zeros(n)
            free = self._free(base)
            if base.kind == MOVED:
                du[0], v1[0], a1[0] = base.motion.step(self.scheme, t1, dt, w[0], v[0], a[0])
            elif base.kind == HELD:
                v1[0] = a1[0] = 0.0
            f = -(self.stiffness[c] @ (w + du) + self.mass @ a1 + self.damping[c] @ v1)
            f[0] += self._input(base, t1)
            if (c, dt) not in self._kept:
                if len(self._kept) > 8:
                    self._kept.clear()
                tangent = self.stiffness[c] + c1 * self.mass + c2 * self.damping[c]
                self._kept[(c, dt)] = np.linalg.inv(tangent[free, free])
            x = np.zeros(n)
            x[free] = self._kept[(c, dt)] @ f[free]
            out[c, 0], out[c, 1], out[c, 2] = w + du + x, v1 + c2 * x, a1 + c1 * x
        return out, self.force(out)

    def force(self, state) -> np.ndarray:
        """The force on the stage's dofs in ``state``: of the stress of the
        free field, with the part of it that is in beta K, as in the stage's
        own elements, and of its velocity through the impedances."""
        u, v = state[0], state[1]
        fx = self.gradients[0] @ (v[0] + self.beta_k * v[1]) + self.velocity_forces[0] @ u[1]
        fy = self.gradients[1] @ (u[0] + self.beta_k * u[1]) + self.velocity_forces[1] @ v[1]
        out = np.zeros(self.n_dofs)
        for k, (dx, dy) in enumerate(self.nodes):
            out[dx] += fx[k]
            out[dy] += fy[k]
        return out


# ------------------------------------------------------- the dynamics of a stage
@dataclass(frozen=True)
class SystemDynamics:
    """What a dynamic stage gives the solver, on the dofs of its system:

    * ``duration`` (s) and ``start``, the time of the functions at its start;
    * ``scheme``; ``alpha`` and ``beta`` of Rayleigh, whose K is the elastic
      stiffness at the start of the stage of its elements and its beams;
    * ``mass``, ``dampers`` (the absorbing sides and the discrete ones) and
      ``springs``, sparse matrices;
    * ``forces``: (function, the nodal forces at its value 1, what it
      drives): a FORCE; or, of a wave that comes in, a VELOCITY or an
      ACCELERATION, the forces then those of a unit velocity;
    * ``motions``, the dofs with a motion imposed;
    * ``columns``, the free fields; ``lumped``, whether their mass is;
    * the state it starts from: ``displacement`` (since the dynamic stages
      began, for the springs and the motions), ``velocity``,
      ``acceleration`` (only that of what moves as imposed is read: the rest
      is in equilibrium) and the states of the columns (None: at rest);
    * ``ties``, pairs (dof, the dof it moves with, D16)."""
    duration: float
    mass: csr_matrix
    scheme: Scheme = Scheme()
    start: float = 0.0
    alpha: float = 0.0
    beta: float = 0.0
    dampers: csr_matrix | None = None
    springs: csr_matrix | None = None
    forces: tuple[tuple[TimeFunction, np.ndarray, str], ...] = ()
    motions: tuple[Motion, ...] = ()
    columns: tuple[SystemColumn, ...] = ()
    lumped: bool = False
    displacement: np.ndarray | None = None
    velocity: np.ndarray | None = None
    acceleration: np.ndarray | None = None
    column_states: tuple | None = None
    ties: tuple[tuple[int, int], ...] = ()

    def tie(self, n_dofs: int) -> np.ndarray:
        """The dof each dof moves with: itself, but the tied ones."""
        out = np.arange(n_dofs, dtype=np.int64)
        for k, master in self.ties:
            out[k] = master
        return out


def folded(matrix, tie) -> csr_matrix:
    """``matrix`` with the rows and the columns of every tied dof added to
    those of the dof it moves with."""
    c = matrix.tocoo()
    return coo_matrix((c.data, (tie[c.row], tie[c.col])), shape=c.shape).tocsr()


def folded_vector(v, tie) -> np.ndarray:
    return np.bincount(tie, weights=v, minlength=len(v))


@dataclass
class DynamicResult:
    """How a dynamic stage ended, on the dofs of its system: the
    displacement since the dynamic stages began, the velocity, the
    acceleration and the states of the columns; the largest error of a
    step over the largest displacement (D7); the smallest and the largest
    step taken."""
    displacement: np.ndarray
    velocity: np.ndarray
    acceleration: np.ndarray
    column_states: tuple = ()
    error: float = 0.0
    smallest_step: float = 0.0
    largest_step: float = 0.0


class _WithDynamics:
    """The update of an iteration with the forces and the tangent of the
    dynamics added after those of the points and of the structures."""

    def __init__(self, result, forces, values):
        self.stresses, self.plastic = result.stresses, result.plastic
        self.tangents, self.states, self.modes = result.tangents, result.states, result.modes
        self.internal_forces = result.internal_forces + forces
        self.stiffness = np.concatenate([np.asarray(result.stiffness, dtype=np.float64).ravel(),
                                         values])
        self.beams = getattr(result, "beams", None)


class Dynamics:
    """The dynamics of a stage as the solver drives it (the module's
    notes): ``stiffness`` is the K of the damping of Rayleigh (None when its
    beta is nought), ``balance`` the internal forces of the start less the
    constant external ones, and ``free`` the dofs neither held nor moved nor
    tied to another."""

    def __init__(self, system: SystemDynamics, n_dofs: int, stiffness, balance, free):
        self.system, self.scheme, self.n_dofs = system, system.scheme, n_dofs
        self.tie = system.tie(n_dofs)
        self.M = system.mass.tocsr()
        c = system.alpha * self.M
        if system.beta:
            c = c + system.beta * stiffness
        self.C = (c if system.dampers is None else c + system.dampers).tocsr()
        self.S = (csr_matrix((n_dofs, n_dofs)) if system.springs is None
                  else system.springs.tocsr())
        # one pattern for the three: that of the sum of their absolute values
        pattern = (abs(self.M) + abs(self.C) + abs(self.S)).tocoo()
        self.rows, self.cols = pattern.row.astype(np.int64), pattern.col.astype(np.int64)
        self._m, self._c, self._s = (np.asarray(x[self.rows, self.cols]).ravel()
                                     if len(self.rows) else np.zeros(0)
                                     for x in (self.M, self.C, self.S))
        self.motions = system.motions
        self.moved = np.array([m.dof for m in system.motions], dtype=np.int64)
        self.columns = [Column(s, self.scheme, system.alpha, system.beta, system.lumped, n_dofs)
                        for s in system.columns]
        self.free = free
        self.w = (np.zeros(n_dofs) if system.displacement is None
                  else np.array(system.displacement, dtype=float))
        self.v = (np.zeros(n_dofs) if system.velocity is None
                  else np.array(system.velocity, dtype=float))
        states = system.column_states or (None,) * len(self.columns)
        self.column_states = [col.started(col.zero_state() if st is None else st, system.start)
                              for col, st in zip(self.columns, states)]
        self._balance = balance
        self.a = self._initial_acceleration(balance)
        self.dt = 0.0
        self.t = system.start
        self._kept: dict = {}
        self.size = 0.0
        self.error, self.largest = 0.0, 0.0
        self.smallest_step, self.largest_step = math.inf, 0.0

    # ------------------------------------------------------------- its loads
    def external(self, t: float) -> np.ndarray:
        """The forces that change in time, but those of the columns."""
        out = np.zeros(self.n_dofs)
        for function, vector, drives in self.system.forces:
            out += vector * (function.value(t) if drives == FORCE
                             else function.velocity(t, drives))
        return out

    def _initial_acceleration(self, balance) -> np.ndarray:
        """M a = f(0+) - f_int - C v - K_s w on the dofs with mass (D11)."""
        a = np.zeros(self.n_dofs)
        t = self.system.start
        for m in self.motions:
            if m.drives == ACCELERATION:
                a[m.dof] = m.factor * m.function.value(t, ACCELERATION)
            elif self.system.acceleration is not None:
                a[m.dof] = self.system.acceleration[m.dof]
        r = self.external(t) - balance - self.C @ self.v - self.S @ self.w - self.M @ a
        for col, st in zip(self.columns, self.column_states):
            r += col.force(st)
        mass, r = folded(self.M, self.tie), folded_vector(r, self.tie)
        heavy = self.free[mass.diagonal()[self.free] > 0.0]
        if len(heavy):
            a[heavy] = factorised(mass[heavy][:, heavy].tocsc()).solve(r[heavy])
        return a[self.tie] if len(self.system.ties) else a

    def restart(self, change) -> None:
        """The internal forces of the start changed by ``change``."""
        self._balance = self._balance + change
        self.a = self._initial_acceleration(self._balance)

    # ---------------------------------------------------------------- a step
    def begin(self, before: float, factor: float) -> tuple[np.ndarray, np.ndarray]:
        """Set the step from the share ``before`` of the stage to ``factor``:
        (the external forces at its end, the increment of the dofs moved)."""
        s = self.system
        self.dt = (factor - before) * s.duration
        t1 = self.t1 = s.start + factor * s.duration
        self._a1, self._v1 = self.scheme.predicted(self.v, self.a, self.dt)
        du = np.zeros(self.n_dofs)
        for m in self.motions:
            d = m.dof
            du[d], self._v1[d], self._a1[d] = m.step(self.scheme, t1, self.dt, self.w[d],
                                                     self.v[d], self.a[d])
        # what moves as imposed keeps its velocity and its acceleration, whatever its du
        c1, c2 = self.scheme.factors(self.dt)
        self._c1, self._c2 = np.full(self.n_dofs, c1), np.full(self.n_dofs, c2)
        self._c1[self.moved] = self._c2[self.moved] = 0.0
        if self.dt not in self._kept:
            if len(self._kept) > 8:
                self._kept.clear()
            self._kept[self.dt] = c1 * self._m + c2 * self._c + self._s
        self._values = self._kept[self.dt]
        out = self.external(t1)
        self._columns1 = []
        for col, st in zip(self.columns, self.column_states):
            new, force = col.step(st, t1, self.dt)
            self._columns1.append(new)
            out += force
        return out, du

    def kinematics(self, du) -> tuple[np.ndarray, np.ndarray]:
        """(v1, a1) at the end of the step with the increment ``du``."""
        return self._v1 + self._c2 * du, self._a1 + self._c1 * du

    def add(self, result, du) -> _WithDynamics:
        """``result``, an update of the points and the structures, with the
        forces and the tangent of the dynamics; outside a step, nought."""
        if self.dt == 0.0:
            return _WithDynamics(result, np.zeros(self.n_dofs), np.zeros(len(self.rows)))
        v1, a1 = self.kinematics(du)
        return _WithDynamics(result, self.M @ a1 + self.C @ v1 + self.S @ (self.w + du),
                             self._values)

    def scale(self, external, internal, unbalanced) -> tuple[float, float]:
        """(what the residual of the step is divided by, the size of the
        forces whose rounding it carries), of the ``external`` and the
        ``internal`` forces less those of the start of the stage and of what
        the prediction of the step leaves ``unbalanced``: the largest so far
        of the first two, of the inertia and of the damping; with none of
        them yet (a body that starts with a velocity, a support that starts
        to move), the third, which also bounds the rounding: it holds the
        force that would stop the mass within the step."""
        f = self.free

        def norm(x) -> float:
            return float(np.sqrt(np.sum(x[f] ** 2)))
        self.size = max(self.size, norm(external), norm(internal), norm(self.M @ self.a),
                        norm(self.C @ self.v))
        first = norm(unbalanced)
        size = self.size if self.size > 0.0 else first
        return size, max(size, first)

    def accept(self, du) -> None:
        """The step converged: its end is the start of the next."""
        v1, a1 = self.kinematics(du)
        e = abs(self.scheme.beta - 1.0 / 6.0) * self.dt ** 2 * np.abs(a1 - self.a)[self.free]
        self.w = self.w + du
        self.error = max(self.error, float(e.max()) if len(e) else 0.0)
        self.largest = max(self.largest, float(np.abs(self.w).max()))
        self.v, self.a = v1, a1
        self.column_states = self._columns1
        self.t = self.t1
        self.smallest_step = min(self.smallest_step, self.dt)
        self.largest_step = max(self.largest_step, self.dt)

    # ----------------------------------------------------------------- its end
    def closing(self) -> tuple[np.ndarray, np.ndarray]:
        """(M a + C v + K_s w, the external forces that change in time) at
        the end: what the reactions add to the internal forces."""
        out = self.external(self.t)
        for col, st in zip(self.columns, self.column_states):
            out += col.force(st)
        return self.M @ self.a + self.C @ self.v + self.S @ self.w, out

    def result(self) -> DynamicResult:
        return DynamicResult(self.w, self.v, self.a, tuple(self.column_states),
                             self.error / self.largest if self.largest > 0.0 else 0.0,
                             self.smallest_step, self.largest_step)


# ------------------------------------------------------- the natural frequencies
@dataclass(frozen=True)
class Modes:
    """The natural frequencies (D21), in Hz, in increasing order; the shape
    of each on every dof (phi^T M phi = 1); and the share of the mass free to
    move in x and in y that each mode takes, (phi^T M r)^2 over r^T M r."""
    frequencies: np.ndarray
    shapes: np.ndarray                  # (mode, dof)
    mass_x: np.ndarray
    mass_y: np.ndarray


def natural_modes(stiffness, mass, free, n: int, n_translations: int) -> Modes:
    """The ``n`` lowest solutions of K phi = w^2 M phi (Eq. 17.23) on the
    ``free`` dofs, ``n_translations`` the first of them, in pairs (x, y)."""
    n_dofs = mass.shape[0]
    k, m = stiffness.tocsr()[free][:, free].tocsc(), mass.tocsr()[free][:, free].tocsc()
    heavy = int(np.count_nonzero(m.diagonal() > 0.0))
    if heavy == 0:
        raise ValueError("no degree of freedom has mass")
    n = min(n, heavy)
    # a shift, so that a body free to move (K singular) has its factors
    shift = 1e-9 * k.diagonal().sum() / m.diagonal().sum()
    if len(free) <= 60 or n >= len(free) - 1:
        # K and M change places: with massless dofs M is singular and K is not
        kd, md = k.toarray(), m.toarray()
        mu, vectors = eigh(md, kd + shift * md)
        order = np.argsort(-mu)[:n]
        values, vectors = 1.0 / mu[order] - shift, vectors[:, order] / np.sqrt(mu[order])
    else:
        values, vectors = eigsh(k, k=n, M=m, sigma=-shift, which="LM")
        order = np.argsort(values)
        values, vectors = values[order], vectors[:, order]
    shapes = np.zeros((n, n_dofs))
    shapes[:, free] = vectors.T
    share = []
    for c in (0, 1):
        r = np.zeros(n_dofs)
        r[free[(free < n_translations) & (free % 2 == c)]] = 1.0
        pushed = mass @ r
        total = float(r @ pushed)
        share.append((shapes @ pushed) ** 2 / total if total > 0.0 else np.zeros(n))
    return Modes(np.sqrt(np.maximum(values, 0.0)) / (2.0 * math.pi), shapes, *share)
