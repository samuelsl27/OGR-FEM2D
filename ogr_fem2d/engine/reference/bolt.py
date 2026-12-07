# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The bolts (spec 014, D2-D5): a straight bolt is a chain of bars of two
nodes between its points (its head, its crossings with the sides of the
mesh, its tail and, in a tieback, where its free length ends), each point
either a degree of freedom of its own (its displacement along the bolt) or
TIED to the rock; a bar may have an interface with the rock along it. The
formulation, with its sources and the convention, is in
docs/motor/bulones.md; this module is the reference, plain Python written
to be read, and every variant of the engine uses it (D11).

Sources:

* Crisfield, M. A. (1991). *Non-linear Finite Element Analysis of Solids
  and Structures*, vol. 1, Wiley, §2.1, pp. 23-26: the bar of two nodes with
  linear functions, its strain, N = EA eps (Eq. 2.8), its internal forces
  q_i = N l b (Eq. 2.17) and its stiffness EA l b b^T (Eq. 2.23), by virtual
  work; in small displacements, without the initial-stress term.
* Zienkiewicz, O. C. and Taylor, R. L. (2000), vol. 1: the virtual work of
  §2.2.4, Eq. (2.10), with which a point force goes to the nodes as N_a(x_p)
  (loads.point_forces): a tied point moves e . sum N_a(x_p) u_a, the same
  numbers; the consistent forces int N^T q ds of a distributed force (Eq.
  2.15), here the interface's.
* de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008). *Computational
  Methods for Plasticity*, Wiley: the uniaxial elastoplastic law, §6.2, Box
  6.1 (perfect: H = 0), with its limits, and its return, §7.2.3, Box 7.1:
  the interface at +-q_max and the steel at its capacity.

The rows (D2). The displacement along the bolt's direction e (from its head
to its tail) of each of its points is a row on the dofs of the system:
``((dof, coefficient), ...)``. A point of its own: its dof, 1. A point tied
in element h: e . N_a(L_p) on the two dofs of every node a of h. Bar k from
point k to k + 1, of length L: eps = (a_k+1 - a_k) . u / L. Its interface,
at three Gauss points t = (xi + 1) / 2 of [-1, 1] (weights w L / 2): the
slip delta = ((1 - t) a_k + t a_k+1 - e . N_h(x(t))) . u, with the rows of
the rock in the bar's element h; the energy 1/2 int k delta^2 ds gives a
symmetric stiffness, with the terms that couple the bar and the rock (the
manual of the program of reference writes it without them, T02 §1.8).

The laws (D3, D4, D5), from the state at the start of the step with the
increments of the whole step (de Souza Neto et al. 2008, Box 4.2, as the
points of the triangles):

* the steel: N = N0 + EA d_eps; with a capacity, held at the limit (the
  capacity while the bar is not marked, the residual once it is) with
  tangent 0; in compression, elastic. An unmarked bar that passes its
  capacity REACHES it: when the residual is lower, the solver marks it and
  solves the step again (the brittle drop of spec 008, D5 bis); when it is
  not, it is marked at once (perfectly plastic);
* a constant force (the stage a bolt with that mode of pretension is
  installed in, D5): N = N0, tangent 0;
* the interface: tau = tau0 + k d_delta, held at +-q_max (tangent 0, it
  slips); elastic without q_max.

The state of a bar: (N, mark, tau_1, tau_2, tau_3, delta_1, delta_2,
delta_3) (tau and delta nought without an interface).

Everything per metre out of the plane (D6): the model divides by the
spacing.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: the size of the state of a bar
STATE = 8
_R35 = math.sqrt(0.6)
#: Gauss-Legendre with three points on [-1, 1]: exact for degree five (an
#: elastic interface with a six-node triangle is of degree four along a line)
GAUSS_3 = ((-_R35, 5.0 / 9.0), (0.0, 8.0 / 9.0), (_R35, 5.0 / 9.0))

Row = tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class BoltSection:
    """The numbers of a bolt, per metre out of the plane (D6): its axial
    stiffness EA; its capacity in tension and its residual (None: elastic;
    a residual None is the capacity itself, perfectly plastic); the
    stiffness of its interface k (force per unit length and per unit of
    slip) and its strength q_max (force per unit length; None: elastic);
    its pretension T0 and whether, in the stage it is installed in, its
    tensioned bars are that constant force (D5)."""
    stiffness: float
    capacity: float | None = None
    residual: float | None = None
    bond_stiffness: float = 0.0
    bond_strength: float | None = None
    pretension: float = 0.0
    constant_force: bool = True

    @property
    def limit_after_mark(self) -> float | None:
        if self.capacity is None:
            return None
        return self.capacity if self.residual is None else self.residual

    @property
    def brittle(self) -> bool:
        """Whether reaching the capacity drops the force (a residual
        below it): the step is then solved again with the bar marked."""
        return self.capacity is not None and self.residual is not None \
            and self.residual < self.capacity


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
               for v in values)


def section_problems(s: BoltSection) -> list[str]:
    """Why a bolt section is not valid (empty when it is)."""
    out = []
    if not (_finite(s.stiffness) and s.stiffness > 0.0):
        out.append("the axial stiffness EA is a number above 0")
    if s.capacity is not None and not (_finite(s.capacity) and s.capacity > 0.0):
        out.append("the capacity is a number above 0")
    if s.residual is not None:
        if s.capacity is None:
            out.append("a residual needs a capacity")
        elif not (_finite(s.residual) and 0.0 <= s.residual <= s.capacity):
            out.append("the residual is from 0 to the capacity")
    if not (_finite(s.bond_stiffness) and s.bond_stiffness >= 0.0):
        out.append("the stiffness of the interface is a number from 0")
    if s.bond_strength is not None and not (_finite(s.bond_strength) and s.bond_strength > 0.0):
        out.append("the strength of the interface is a number above 0")
    if not (_finite(s.pretension) and s.pretension >= 0.0):
        out.append("the pretension is a number from 0")
    elif s.capacity is not None and s.pretension > s.capacity:
        out.append("the pretension is above the capacity")
    if not isinstance(s.constant_force, bool):
        out.append("the mode of the pretension is true or false")
    return out


# --------------------------------------------------------------- a bar
@dataclass(frozen=True)
class SystemBar:
    """A bar of a bolt in the system of a stage: the rows of its two ends,
    its length, its section, the rows of the rock at its three Gauss points
    (empty: no interface), and whether it is a constant force in the stage
    (D5)."""
    start: Row
    end: Row
    length: float
    section: BoltSection
    bond: tuple[Row, ...] = ()
    frozen: bool = False


@dataclass(frozen=True)
class BarResult:
    """The response of a bar to the increment of a step: its force N, its
    interface (tau, delta and whether it slips, at each Gauss point), its
    state; whether it is on its limit (``yielded``), whether it passed its
    capacity unmarked (``reached``) and whether it is marked."""
    n: float
    tau: tuple[float, ...]
    delta: tuple[float, ...]
    slipping: tuple[bool, ...]
    state: tuple[float, ...]
    yielded: bool
    reached: bool
    marked: bool

    @property
    def plastic(self) -> bool:
        return self.yielded or any(self.slipping)


def _dense(rows_and_weights, dofs) -> list[float]:
    """sum w row on the local list ``dofs``."""
    where = {d: k for k, d in enumerate(dofs)}
    v = [0.0] * len(dofs)
    for row, w in rows_and_weights:
        for d, c in row:
            v[where[d]] += w * c
    return v


class _Bar:
    """What the iterations need of a bar, computed once: its dofs, the
    vector of its strain b = (a_end - a_start) / L and those of the slip at
    its Gauss points, with their weights w L / 2."""

    def __init__(self, bar: SystemBar):
        self.bar = bar
        dofs = {d for row in (bar.start, bar.end, *bar.bond) for d, _c in row}
        self.dofs = sorted(dofs)
        self.b = _dense(((bar.end, 1.0 / bar.length), (bar.start, -1.0 / bar.length)), self.dofs)
        self.slip = []
        self.weights = []
        if bar.bond:
            for (xi, w), rock in zip(GAUSS_3, bar.bond):
                t = 0.5 * (xi + 1.0)
                self.slip.append(_dense(((bar.start, 1.0 - t), (bar.end, t), (rock, -1.0)),
                                        self.dofs))
                self.weights.append(0.5 * w * bar.length)

    def update(self, state, du) -> tuple[BarResult, list[float], list[float]]:
        """(result, internal forces on its dofs, tangent row-major)."""
        bar, sec = self.bar, self.bar.section
        de = [du[d] for d in self.dofs]
        d_eps = sum(b * x for b, x in zip(self.b, de))
        n0, mark = state[0], state[1]
        marked = mark != 0.0
        reached = yielded = False
        if bar.frozen:
            n, et = n0, 0.0
        else:
            n, et = n0 + sec.stiffness * d_eps, sec.stiffness
            if sec.capacity is not None:
                limit = sec.limit_after_mark if marked else sec.capacity
                if n > limit:
                    n, et, yielded = limit, 0.0, True
                    if not marked:
                        if sec.brittle:
                            reached = True
                        else:
                            marked = True           # perfectly plastic: no drop to wait for
        taus, deltas, slips, kts = [], [], [], []
        for g, row in enumerate(self.slip):
            dd = sum(c * x for c, x in zip(row, de))
            tau = state[2 + g] + sec.bond_stiffness * dd
            kt = sec.bond_stiffness
            slipping = False
            if sec.bond_strength is not None and abs(tau) > sec.bond_strength:
                tau, kt, slipping = math.copysign(sec.bond_strength, tau), 0.0, True
            taus.append(tau)
            deltas.append(state[5 + g] + dd)
            slips.append(slipping)
            kts.append(kt)
        m = len(self.dofs)
        force = [self.b[i] * n * bar.length for i in range(m)]
        k = [et * bar.length * self.b[i] * self.b[j] for i in range(m) for j in range(m)]
        for row, w, tau, kt in zip(self.slip, self.weights, taus, kts):
            for i in range(m):
                force[i] += w * row[i] * tau
                if kt and row[i]:
                    for j in range(m):
                        k[i * m + j] += w * kt * row[i] * row[j]
        new = [n, 1.0 if marked else 0.0] + taus + [0.0] * (3 - len(taus)) \
            + deltas + [0.0] * (3 - len(deltas))
        result = BarResult(n, tuple(taus), tuple(deltas), tuple(slips), tuple(new),
                           yielded, reached, marked)
        return result, force, k


def elastic_section(s: BoltSection) -> BoltSection:
    """The section with no limits: its elastic stiffness."""
    return BoltSection(s.stiffness, None, None, s.bond_stiffness, None, s.pretension,
                       s.constant_force)


# --------------------------------------------------- the bolts of a system
@dataclass
class BoltsUpdate:
    """What the bars give back for a displacement increment of a step:
    their internal forces in the system, the values of their tangent in the
    order of ``Bolts.pattern``, and the result of every bar."""
    forces: list[float]
    values: list[float]
    states: list[tuple[float, ...]]
    results: list[BarResult]

    @property
    def plastic(self) -> bool:
        return any(r.plastic for r in self.results)

    @property
    def reached(self) -> list[int]:
        """The bars that passed their capacity unmarked (the brittle drop)."""
        return [k for k, r in enumerate(self.results) if r.reached]


class Bolts:
    """The bars of the bolts of a stage's system (spec 014, D11): the
    reference's routines for every variant, the shape of beam.Beams."""

    def __init__(self, bars: tuple[SystemBar, ...], n_dofs: int):
        self.bars = [_Bar(b) for b in bars]
        self.n_dofs = n_dofs

    def zero_states(self) -> list[tuple[float, ...]]:
        return [(0.0,) * STATE for _b in self.bars]

    def pattern(self) -> tuple[list[int], list[int]]:
        rows, cols = [], []
        for b in self.bars:
            for i in b.dofs:
                for j in b.dofs:
                    rows.append(i)
                    cols.append(j)
        return rows, cols

    def update(self, states, du) -> BoltsUpdate:
        f = [0.0] * self.n_dofs
        values: list[float] = []
        out_states, results = [], []
        for b, s0 in zip(self.bars, states):
            r, fe, ke = b.update(s0, du)
            for d, v in zip(b.dofs, fe):
                f[d] += v
            values.extend(ke)
            out_states.append(r.state)
            results.append(r)
        return BoltsUpdate(f, values, out_states, results)

    def internal_forces(self, states) -> list[float]:
        return self.update(states, [0.0] * self.n_dofs).forces

    def elastic_values(self) -> list[float]:
        """The values of their elastic stiffness, in the order of
        ``pattern`` (a constant force has none)."""
        values: list[float] = []
        for b in self.bars:
            elastic = _Bar(SystemBar(b.bar.start, b.bar.end, b.bar.length,
                                     elastic_section(b.bar.section), b.bar.bond, b.bar.frozen))
            values.extend(elastic.update((0.0,) * STATE, [0.0] * self.n_dofs)[2])
        return values

    @staticmethod
    def marked(states, bars: list[int]) -> list[tuple[float, ...]]:
        """``states`` with the bars ``bars`` marked (the brittle drop)."""
        out = [tuple(s) for s in states]
        for k in bars:
            s = list(out[k])
            s[1] = 1.0
            out[k] = tuple(s)
        return out
