# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The coupling of the pore water to the skeleton (spec 019): the consolidation
of Biot and its limit with no time, the undrained response, on the
six-node triangle with a linear, continuous pressure (docs/motor/
consolidacion.md).

Sources:

* the equations. Zienkiewicz, O. C. and Taylor, R. L. (2000). *The Finite
  Element Method*, 5th ed., vol. 1, §19.3, pp. 558-562: the effective
  stress sigma' = sigma + m p with sigma tension positive and p compression
  positive (Eq. 19.68; alpha = 1, the grains incompressible), the
  equilibrium int B^T sigma' dV - Q p = f (Eqs. 19.72-19.73), the
  continuity -div(k grad p) + (1/Q*) dp/dt + d eps_v/dt = 0 (Eq. 19.77)
  and its Galerkin form Q^T du/dt + S dp/dt + H p = q (Eq. 19.79), with
      Q = int B^T m N_p dV,   H = int grad(N_p)^T k grad(N_p) dV,
      S = int N_p^T (1/Q*) N_p dV                            (Eqs. 19.76, 19.80);
  the stability of the scheme with theta >= 1/2 (Eq. 19.89), and the limit
  with S = 0 and H = 0, "undrained", which is the constrained form of the
  incompressible problems (Eq. 19.90);
* the element. Zienkiewicz and Taylor (2000), §12.3, pp. 308-315 and Fig.
  12.2: with a continuous pressure, the six-node triangle with the pressure
  linear on its three corners (T6/C3) passes the assembly patch test and the
  Babuška-Brezzi condition; the T3/C3 fails. §19.3.4 (pp. 561-562): the
  coupled problem near its undrained limit needs the same element;
* alpha and the modulus of Biot, and the symmetric form. de Borst, R.
  (2017). A classification of poromechanical interface elements, Eqs. (30)
  and (33)-(36): sigma = sigma_s - alpha p I and alpha div(v_s) - div(k_f
  grad p) + (1/M) dp/dt = 0, "multiplied by -1 as well in order to preserve
  symmetry after linearisation". Here alpha = 1 and 1/M = n/Kw (spec 019,
  D7): the fluid alone compresses.

**What is solved** (spec 019, D2, D4). The unknown is the EXCESS p over the
pressure of the stage (spec 010; its own steady flow, which satisfies Darcy
alone): so there is no weight term. k is the hydraulic conductivity tensor
of each element over the unit weight of the water (the "mobility"). A step
from t_n to t_n + dt, from the converged state of its start, with the
increments du and dp:

    forces, rows of u:   -Q (p_n + dp)
    forces, rows of p:   -[Q^T du + S dp + dt H (p_n + theta dp)]

with the rows of p aiming at nought (no flux of the excess, D18), and the
tangent [[K_T, -Q], [-Q^T, -(S + theta dt H)]], symmetric when K_T is. The
step's dt is set before it (``dt``); with dt = 0 it is the undrained instant
(D6). The stage starts from the internal forces of its start with dt = 0:
the rows of p are then nought, and the load of the stage does not touch
them; in iteration 0 of a step they hold dt H p_n, what dissipates.

**The pressure of the stage changes too** (spec 041, D8): the continuity of
Eq. 19.77 is of the whole pressure p_s + p, so with a compressible water a
change of p_s stores S dp_s as well; its flow is none of it (p_s is a steady
field, D2). With p_s linear in time along the stage, as the loads, the rows
of p of a step take - share int N_p S (p_s,now - p_s,before) dV, ``share``
the part of the stage that the step is. It acts in an instant too (share of
its loads, dt = 0): the same balance with no flow.

**The joints** (spec 042, D26). A joint between coupled elements holds the
excess of its two sides, their mean (de Borst 2017, p. 13): its traction is
t = t_d - p n, t_d the one of its law (Eq. 31), and its forces int B_d^T
(t_d - p n) dGamma (Eqs. 47-48). The term of p is one of Q, with the row of
the normal jump in the place of m^T B: it pushes the faces apart in the rows
of u, and in those of p the water that goes into a joint that opens counts as
that of a ground that dilates. Along the joint there is no flow and across it
neither (spec 019, D13: impermeable). An elastic joint holds it as one with a
strength does (v0.0.218, pending 042-01): a load on undrained ground, which
its water takes whole, does not close it in the instant (case 094).

**How it joins the solver** (D1): as the joints and the links do, one
group of the structures of a stage (solver._Structures): its pattern, its
values in that order, its forces and its state (the pressure of every
pressure dof at the start of the step). The element matrices are made once
per stage with NumPy, the same for every variant of the engine.

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix

from . import element_t6 as t6
from . import triangle
from .quadrature import AXISYMMETRIC, rule_for

#: dN_p/dxi and dN_p/deta of the corner functions L1, L2, L3 (L1 = 1 - xi -
#: eta, L2 = xi, L3 = eta)
_DL = np.array([[-1.0, 1.0, 0.0], [-1.0, 0.0, 1.0]])


@dataclass(frozen=True)
class SystemCoupling:
    """The coupling of a stage, on the elements of the stage's system:

    * ``elements``: the coupled elements (indices into the system's
      elements, six-node triangles);
    * ``pressure_dofs``: for each, the system dofs of the excess at its three
      corners, in the order of its corners;
    * ``mobility``: for each, k / gamma_w as (k_xx, k_yy, k_xy) (length^2 /
      (force time)); (0, 0, 0) is no flow (the undrained instant);
    * ``storage``: for each, 1/M (1/stress): n/Kw, 0 with incompressible water;
    * ``theta``: the parameter of the scheme, 1/2 to 1."""
    elements: tuple[int, ...]
    pressure_dofs: tuple[tuple[int, int, int], ...]
    mobility: tuple[tuple[float, float, float], ...]
    storage: tuple[float, ...]
    theta: float = 1.0
    #: the elements an XFEM joint cuts (spec 036, D4): per coupled element,
    #: None or its parts, each (its six nodes in the system, the system dofs
    #: of the excess at its three corners, its points ((L1, L2, L3),
    #: weight)); the excess is then on the copies of each part: the joint
    #: is impermeable, as a joint of spec 015 between coupled elements
    parts: tuple | None = None
    #: what the change of the pressure of the stage stores (spec 041, D8):
    #: (system dof of the excess, int N_p S (p_s,now - p_s,before) dV), totals
    #: of the stage, taken step by step with its loads; none when S is nought
    #: or the pressure of the stage does not change
    stored: tuple[tuple[int, float], ...] = ()
    #: the excess inside the joints (spec 042, D26): (dof of u, dof of the
    #: excess, int of the row of the normal jump times N_p), added to Q
    joints: tuple[tuple[int, int, float], ...] = ()


def element_matrices(xy, mobility, storage: float, axisymmetric: bool):
    """(Q, H, S) of one six-node triangle at ``xy`` (its six nodes, corners
    first): Q 12 x 3 on the dofs (u1, v1, ..., u6, v6) and the three corner
    pressures, H and S 3 x 3 (the module's notes). The element's rule of
    integration (spec 002, D1): exact for them with straight sides."""
    rule = rule_for(6, AXISYMMETRIC if axisymmetric else "plane_strain")
    kxx, kyy, kxy = mobility
    k = np.array([[kxx, kxy], [kxy, kyy]])
    q = np.zeros((12, 3))
    h = np.zeros((3, 3))
    s = np.zeros((3, 3))
    for (l1, l2, l3), w in rule.points:
        b, det = triangle.b_matrix(t6, xy, l1, l2, l3, axisymmetric=axisymmetric)
        weight = triangle.weight(t6, xy, l1, l2, l3, w=w, det=det, axisymmetric=axisymmetric)
        # m^T B: the volumetric strain of each dof
        b = np.asarray(b)
        m_b = b[0] + b[1] + (b[2] if axisymmetric else 0.0)
        n_p = np.array([l1, l2, l3])
        jac = np.asarray(t6.jacobian(xy, l1, l2, l3)[0])
        grad = np.linalg.solve(jac, _DL)           # [dN/dx; dN/dy], 2 x 3
        q += weight * np.outer(m_b, n_p)
        h += weight * grad.T @ k @ grad
        s += weight * storage * np.outer(n_p, n_p)
    return q, h, s


def part_matrices(xy, points, mobility, storage: float, axisymmetric: bool):
    """(Q, H, S) of one part of a six-node triangle an XFEM joint cuts (spec
    036, D4): the element's shape functions at the part's ``points``
    ((L1, L2, L3), w), w the weight of the point in the element's rule
    (the weights of a whole element add up to 1). Three points per
    subtriangle (spec 031, D5) integrate them exactly with straight sides:
    Q and S are of degree 2, H constant."""
    kxx, kyy, kxy = mobility
    k = np.array([[kxx, kxy], [kxy, kyy]])
    q = np.zeros((12, 3))
    h = np.zeros((3, 3))
    s = np.zeros((3, 3))
    for (l1, l2, l3), w in points:
        b, det = triangle.b_matrix(t6, xy, l1, l2, l3, axisymmetric=axisymmetric)
        weight = triangle.weight(t6, xy, l1, l2, l3, w=w, det=det, axisymmetric=axisymmetric)
        b = np.asarray(b)
        m_b = b[0] + b[1] + (b[2] if axisymmetric else 0.0)
        n_p = np.array([l1, l2, l3])
        jac = np.asarray(t6.jacobian(xy, l1, l2, l3)[0])
        grad = np.linalg.solve(jac, _DL)
        q += weight * np.outer(m_b, n_p)
        h += weight * grad.T @ k @ grad
        s += weight * storage * np.outer(n_p, n_p)
    return q, h, s


class _Update:
    """What the coupling gives back for an increment."""
    plastic = False
    reached: list = []

    def __init__(self, forces, values, states):
        self.forces, self.values, self.states = forces, values, states


class Coupling:
    """The coupling of a stage as a group of the solver's structures (the
    module's notes): ``nodes`` and ``elements`` those of the system,
    ``n_dofs`` its size."""

    def __init__(self, system: SystemCoupling, nodes, elements, n_dofs: int,
                 axisymmetric: bool):
        self.system = system
        self.n_dofs = n_dofs
        self.theta = float(system.theta)
        #: the time of the step being solved (spec 019, D4); 0 the instant
        self.dt = 0.0
        #: the share of the stage of the step being solved (spec 041, D8)
        self.share = 0.0
        self.stored = np.zeros(n_dofs)
        for d, v in system.stored:
            self.stored[d] += v
        # every pressure dof, those of the parts of the cut elements too (spec 036, D4)
        self.dofs = np.array(sorted({d for ds in system.pressure_dofs for d in ds}
                                    | {d for cut in (system.parts or ()) if cut
                                       for _nodes, ds, _points in cut for d in ds}),
                             dtype=np.int64)
        self._index = {int(d): k for k, d in enumerate(self.dofs)}
        self._u: list[np.ndarray] = []
        self._p: list[np.ndarray] = []
        self._q: list[np.ndarray] = []
        self._h: list[np.ndarray] = []
        self._s: list[np.ndarray] = []
        rows_q, cols_q, vals_q = [], [], []
        rows_p, cols_p, vals_h, vals_s = [], [], [], []
        parts = system.parts or (None,) * len(system.elements)
        blocks = []
        for e, pdofs, mob, sto, cut in zip(system.elements, system.pressure_dofs,
                                           system.mobility, system.storage, parts):
            element = elements[e]
            if len(element) != 6:
                raise ValueError(f"element {e}: the coupling needs six-node triangles "
                                 "(spec 019, D3)")
            if cut is None:
                xy = [tuple(nodes[n]) for n in element]
                blocks.append((element, pdofs, element_matrices(xy, mob, sto, axisymmetric)))
                continue
            # a cut element (spec 036, D4): part by part, on its copies
            for part_nodes, part_pdofs, points in cut:
                xy = [tuple(nodes[n]) for n in part_nodes]
                blocks.append((part_nodes, part_pdofs,
                               part_matrices(xy, points, mob, sto, axisymmetric)))
        for element, pdofs, (q, h, s) in blocks:
            u = np.array([2 * n + c for n in element for c in (0, 1)], dtype=np.int64)
            p = np.asarray(pdofs, dtype=np.int64)
            self._u.append(u)
            self._p.append(p)
            self._q.append(q)
            self._h.append(h)
            self._s.append(s)
            rows_q.append(np.repeat(u, 3))
            cols_q.append(np.tile(p, 12))
            vals_q.append(q.ravel())
            rows_p.append(np.repeat(p, 3))
            cols_p.append(np.tile(p, 3))
            vals_h.append(h.ravel())
            vals_s.append(s.ravel())
        if system.joints:
            rows_q.append(np.array([t[0] for t in system.joints], dtype=np.int64))
            cols_q.append(np.array([t[1] for t in system.joints], dtype=np.int64))
            vals_q.append(np.array([t[2] for t in system.joints], dtype=np.float64))
        cat = (lambda xs, dtype=np.float64: np.concatenate(xs).astype(dtype) if xs
               else np.zeros(0, dtype=dtype))
        self._rows_q, self._cols_q = cat(rows_q, np.int64), cat(cols_q, np.int64)
        self._rows_p, self._cols_p = cat(rows_p, np.int64), cat(cols_p, np.int64)
        self._vals_q, self._vals_h, self._vals_s = cat(vals_q), cat(vals_h), cat(vals_s)
        shape = (n_dofs, n_dofs)
        self.Q = coo_matrix((self._vals_q, (self._rows_q, self._cols_q)), shape=shape).tocsr()
        self.H = coo_matrix((self._vals_h, (self._rows_p, self._cols_p)), shape=shape).tocsr()
        self.S = coo_matrix((self._vals_s, (self._rows_p, self._cols_p)), shape=shape).tocsr()
        self._QT = self.Q.T.tocsr()

    # ------------------------------------------------------------ structure
    def pattern(self) -> tuple[list[int], list[int]]:
        """(rows, cols) of its values: the block (u, p) of -Q, the block (p,
        u) of -Q^T and the block (p, p) of -(S + theta dt H), element by
        element in each."""
        rows = np.concatenate([self._rows_q, self._cols_q, self._rows_p])
        cols = np.concatenate([self._cols_q, self._rows_q, self._cols_p])
        return rows.tolist(), cols.tolist()

    def values(self, dt: float | None = None) -> list[float]:
        dt = self.dt if dt is None else dt
        pp = -(self._vals_s + self.theta * dt * self._vals_h)
        return np.concatenate([-self._vals_q, -self._vals_q, pp]).tolist()

    def elastic_values(self) -> list[float]:
        """The values with dt = 0: those of the instant (the elastic
        stiffness of the solver, spec 019, D4)."""
        return self.values(0.0)

    def zero_states(self) -> np.ndarray:
        return np.zeros(len(self.dofs))

    def full(self, states) -> np.ndarray:
        """The pressures ``states`` (one per pressure dof) on every dof."""
        out = np.zeros(self.n_dofs)
        out[self.dofs] = np.asarray(states, dtype=np.float64)
        return out

    def update(self, states, du) -> _Update:
        """The forces and the tangent values of the increment ``du`` (every
        dof of the system) from the pressures ``states`` at the start of the
        step, with the step's ``dt``; and the pressures at its end."""
        du = np.asarray(du, dtype=np.float64)
        p_n = self.full(states)
        dp = np.zeros(self.n_dofs)
        dp[self.dofs] = du[self.dofs]
        forces = -(self.Q @ (p_n + dp))
        forces -= self._QT @ du + self.S @ dp + self.dt * (self.H @ (p_n + self.theta * dp))
        if self.share:
            forces -= self.share * self.stored
        return _Update(forces, self.values(), np.asarray(states, dtype=np.float64)
                       + du[self.dofs])

    def internal_forces(self, states) -> np.ndarray:
        return self.update(states, np.zeros(self.n_dofs)).forces

    def pressure_force(self, states) -> np.ndarray:
        """Q p: the force of the excess ``states`` on the rows of u."""
        return self.Q @ self.full(states)
