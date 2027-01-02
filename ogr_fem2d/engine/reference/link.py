# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The axial links (spec 016, D6): a bar between two nodes along a direction,
that may not resist on one side (SLACK) and may have a limit on the other,
with its residual. The geosynthetic is a chain of them, slack in
compression (D5); the tip of a pile is one of length nought, slack in
tension (D7). The formulation is in docs/motor/interfaz.md; this module is
the reference, plain Python written to be read, and every variant of the
engine uses it (D17).

Sources:

* Crisfield, M. A. (1991). *Non-linear Finite Element Analysis of Solids
  and Structures*, vol. 1, §2.1, pp. 23-26: the bar of two nodes, its strain
  e . (u_b - u_a) / L, its internal forces and its stiffness, as the bars of
  the bolts (bolt.py).
* de Souza Neto, E. A., Perić, D. and Owen, D. R. J. (2008). *Computational
  Methods for Plasticity*, §6.2, Box 6.1, and §7.2.3, Box 7.1: the uniaxial
  elastoplastic law (perfect) and its return, on the resisting side.

The slack side is not plasticity: there N = 0 with no plastic strain, and
the link resists again when it is back to its length (a geosynthetic that
was pushed is taut again where it was; a pile tip that lifted bears again
when it is back down). So N = k (eps - eps_p), cut to nought on the slack
side and to the limit on the other (eps_p grows only there: the return of
Box 7.1).

A link to the GROUND (spec 042, D14: a static spring) has one node, a = b:
what does not move is its other end, eps = e . u / L, its force N e on the
node and its stiffness (k_t / L) e e^T. It starts with no force where the
node is when it is installed, as every link, for the state is that of the
increments.

Convention. eps = e . (u_b - u_a) / L, positive when b moves away from a
along e (tension positive, rule 10); L = 1 for a link of length nought, whose
eps is then the opening, a length. k is the force per unit eps (EA of a
bar; the force per unit opening of a link of length nought). The forces:
-N e on a, +N e on b; the stiffness (k_t / L) [e e^T, -e e^T; -e e^T,
e e^T], k_t the tangent (k, or nought when slack or at the limit).

The state: (N, eps, eps_p, mark, mode), mode 0 elastic, 1 slack, 2 at the
limit. An unmarked link that passes its limit REACHES it: when its residual
is lower, the solver marks it and solves the step again (the brittle drop
of spec 008, D5 bis, as the bars of the bolts, spec 014, D4); when it is not,
it is perfectly plastic.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: the size of the state of a link
STATE = 5
#: the modes
ELASTIC_MODE, SLACK, AT_LIMIT = 0, 1, 2
#: the side that does not resist
TENSION, COMPRESSION = "tension", "compression"


def _finite(*values) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
               for v in values)


@dataclass(frozen=True)
class LinkLaw:
    """k, the force per unit eps; ``slack``, the side that does not resist
    ("": both resist, elastic); ``limit``, the force the other side holds
    (None: elastic), and its ``residual`` (None: the limit itself, perfectly
    plastic; lower: brittle). Forces positive (magnitudes)."""
    stiffness: float
    slack: str = ""
    limit: float | None = None
    residual: float | None = None

    @property
    def brittle(self) -> bool:
        return self.limit is not None and self.residual is not None and self.residual < self.limit

    def holds(self, marked: bool) -> float | None:
        if self.limit is None:
            return None
        return self.residual if (marked and self.residual is not None) else self.limit


def law_problems(law: LinkLaw) -> list[str]:
    out = []
    if not (_finite(law.stiffness) and law.stiffness > 0.0):
        out.append("its stiffness is a number above 0")
    if law.slack not in ("", TENSION, COMPRESSION):
        out.append(f"the slack side is {TENSION!r}, {COMPRESSION!r} or none")
    if law.limit is not None:
        if not law.slack:
            out.append("a limit needs a slack side (the limit is of the other)")
        if not (_finite(law.limit) and law.limit > 0.0):
            out.append("its limit is a number above 0")
    if law.residual is not None:
        if law.limit is None:
            out.append("a residual needs a limit")
        elif not (_finite(law.residual) and 0.0 <= law.residual <= law.limit):
            out.append("its residual is a number from 0 to its limit")
    return out


def update_point(law: LinkLaw, state, d_eps: float) -> tuple:
    """(N, tangent, new state, reached) from ``state`` with the increment
    ``d_eps`` of the whole step."""
    _n0, eps0, eps_p, mark = state[0], state[1], state[2], state[3] != 0.0
    eps = eps0 + d_eps
    trial = law.stiffness * (eps - eps_p)
    if not law.slack:
        return trial, law.stiffness, (trial, eps, eps_p, state[3], float(ELASTIC_MODE)), False
    side = 1.0 if law.slack == COMPRESSION else -1.0      # +1: it resists in tension
    x = side * trial
    if x <= 0.0:
        return 0.0, 0.0, (0.0, eps, eps_p, state[3], float(SLACK)), False
    limit = law.holds(mark)
    if limit is None or x <= limit:
        return trial, law.stiffness, (trial, eps, eps_p, state[3], float(ELASTIC_MODE)), False
    n = side * limit
    new_p = eps - n / law.stiffness
    reached = not mark and law.brittle
    return n, 0.0, (n, eps, new_p, state[3], float(AT_LIMIT)), reached


@dataclass(frozen=True)
class SystemLink:
    """A link in the system of a stage: the dofs (x, y) of its two nodes a
    and b, its direction e (unit, from a to b, or given when they
    coincide), its length L (1 for a link of length nought) and its law."""
    a: tuple[int, int]
    b: tuple[int, int]
    direction: tuple[float, float]
    length: float
    law: LinkLaw
    #: to the ground (spec 042, D14): a = b, and a does not move
    ground: bool = False


@dataclass(frozen=True)
class LinkResult:
    """The response of a link to the increment of a step."""
    force: float
    strain: float
    plastic_strain: float
    mode: int
    marked: bool
    state: tuple[float, ...]
    reached: bool

    @property
    def plastic(self) -> bool:
        return self.mode == AT_LIMIT


@dataclass(frozen=True)
class LinksUpdate:
    forces: list[float]
    values: list[float]
    states: list[tuple[float, ...]]
    results: list[LinkResult]

    @property
    def plastic(self) -> bool:
        return any(r.mode != ELASTIC_MODE for r in self.results)

    @property
    def reached(self) -> list[int]:
        return [k for k, r in enumerate(self.results) if r.reached]


class Links:
    """The links of a stage's system (spec 016, D17): the reference's
    routines for every variant, the shape of bolt.Bolts."""

    def __init__(self, links: tuple[SystemLink, ...], n_dofs: int):
        self.links = links
        self.n_dofs = n_dofs
        self.dofs = [(*k.a, *k.b) for k in links]

    def zero_states(self) -> list[tuple[float, ...]]:
        return [(0.0,) * STATE for _k in self.links]

    def pattern(self) -> tuple[list[int], list[int]]:
        rows, cols = [], []
        for dofs in self.dofs:
            for i in dofs:
                for j in dofs:
                    rows.append(i)
                    cols.append(j)
        return rows, cols

    @staticmethod
    def _g(k: SystemLink) -> tuple[float, float, float, float]:
        ex, ey = k.direction
        return (0.0, 0.0, ex, ey) if k.ground else (-ex, -ey, ex, ey)

    def update(self, states, du) -> LinksUpdate:
        f = [0.0] * self.n_dofs
        values: list[float] = []
        out_states, results = [], []
        for k, dofs, s0 in zip(self.links, self.dofs, states):
            g = self._g(k)
            d_eps = sum(gi * du[d] for gi, d in zip(g, dofs)) / k.length
            n, kt, new, reached = update_point(k.law, s0, d_eps)
            for gi, d in zip(g, dofs):
                f[d] += gi * n
            values.extend(kt / k.length * gi * gj for gi in g for gj in g)
            out_states.append(new)
            results.append(LinkResult(n, new[1], new[2], int(new[4]), new[3] != 0.0, new, reached))
        return LinksUpdate(f, values, out_states, results)

    def internal_forces(self, states) -> list[float]:
        return self.update(states, [0.0] * self.n_dofs).forces

    def elastic_values(self) -> list[float]:
        return [k.law.stiffness / k.length * gi * gj
                for k in self.links for g in (self._g(k),) for gi in g for gj in g]

    @staticmethod
    def marked(states, links: list[int]) -> list[tuple[float, ...]]:
        out = [tuple(s) for s in states]
        for k in links:
            s = list(out[k])
            s[3] = 1.0
            out[k] = tuple(s)
        return out
