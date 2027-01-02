# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The solution of case 094 since v0.0.218 (pending 042-01; not a test file: the
runner only collects test_*.py): the column of Terzaghi drained at the top and
the base and cut by an impermeable elastic joint **that holds the excess of its
two sides** (de Borst 2017, Eq. 31, with p the mean of the two, p. 13).

The total stress is q at every height and time. In layer i, of length L_i and
with z from the joint outwards,

    c_v p_i'' = p_i,t;   p_i(L_i, t) = 0;   p_i(z, 0) = q.

The joint takes t_d = q - pm, pm = (p_1(0) + p_2(0)) / 2, and closes
delta = (q - pm) / k_n. No water crosses it, but what it loses as it closes goes
into the ground, half to each side (the virtual work of the mean):

    -(k / gamma_w) p_i'(0) = delta,t / 2 = -pm,t / (2 k_n).

In Laplace, with lam = sqrt(s / c_v), the same B in the two layers:

    p_i = q/s - (q/s) cosh(lam z) / cosh(lam L_i) - B sinh(lam (L_i - z)) / cosh(lam L_i),
    B = -g (q/s) (sech_1 + sech_2) / (1 + g (tanh_1 + tanh_2)),
    g = s gamma_w / (4 k k_n lam),

the functions at lam L_i. The inverse, by Talbot's contour (Abate and Valko
2004): the poles are on the negative real axis. With k_n infinite, the two
independent layers of Terzaghi (spec 036, ``terzaghi_dos_capas.py``).
``finite_volumes`` solves the same problem with no transform, to check it.

The settlement of the head: delta + sum of int (q - p_i) dz / E_oed.

Author: Samuel Sáez López
"""
from __future__ import annotations

import cmath
import math

import numpy as np


class Column:
    """Two layers and their joint; kPa, m, s."""

    def __init__(self, lower, upper, kn, q, k, gamma_w, eoed):
        self.lengths, self.kn, self.q = (lower, upper), kn, q
        self.k, self.gamma_w, self.eoed = k, gamma_w, eoed
        self.cv = k * eoed / gamma_w

    # ---------------------------------------------------------- the transform
    def _constants(self, s):
        lam = cmath.sqrt(s / self.cv)
        g = s * self.gamma_w / (4.0 * self.k * self.kn * lam)
        sech, tanh = [], []
        for L in self.lengths:
            e = cmath.exp(-lam * L)                 # Re(lam) > 0: nothing grows
            sech.append(2.0 * e / (1.0 + e * e))
            tanh.append((1.0 - e * e) / (1.0 + e * e))
        b = -g * (self.q / s) * sum(sech) / (1.0 + g * sum(tanh))
        return lam, b, sech, tanh

    @staticmethod
    def _invert(f, t, n=32):
        """Talbot's inverse with n points (Abate and Valko 2004)."""
        r = 2.0 * n / (5.0 * t)
        out = 0.5 * cmath.exp(r * t) * f(complex(r))
        for j in range(1, n):
            th = j * math.pi / n
            cot = 1.0 / math.tan(th)
            s = r * th * (cot + 1j)
            out += cmath.exp(t * s) * f(s) * (1.0 + 1j * (th + (th * cot - 1.0) * cot))
        return (r / n) * out.real

    def excess(self, i: int, z: float, t: float) -> float:
        """p in layer i (0 the lower) at z from the joint (kPa), t > 0."""
        L = self.lengths[i]

        def f(s):
            lam, b, _sech, _tanh = self._constants(s)
            near, far = cmath.exp(-lam * (L - z)), cmath.exp(-lam * (L + z))
            c = (near + far) / (1.0 + cmath.exp(-2.0 * lam * L))
            d = (cmath.exp(-lam * z) - cmath.exp(-lam * (2.0 * L - z))) / (
                1.0 + cmath.exp(-2.0 * lam * L))
            return self.q / s * (1.0 - c) - b * d
        return self._invert(f, t)

    def at(self, y: float, t: float) -> float:
        """p at the height y above the base."""
        z = y - self.lengths[0]
        return self.excess(1, z, t) if z > 0.0 else self.excess(0, -z, t)

    def closure(self, t: float) -> float:
        """delta, what the joint has closed (m)."""
        return (self.q - 0.5 * (self.excess(0, 0.0, t) + self.excess(1, 0.0, t))) / self.kn

    def settlement(self, t: float) -> float:
        """That of the head (m), t > 0; in the instant of the load, nought."""
        def f(s):
            lam, b, sech, tanh = self._constants(s)
            return sum(self.q / s * t + b * (1.0 - h) for h, t in zip(sech, tanh)
                       ) / lam / self.eoed
        return self.closure(t) + self._invert(f, t)

    def final(self) -> float:
        return self.q / self.kn + self.q * sum(self.lengths) / self.eoed

    # ------------------------------------------------------ with no transform
    def finite_volumes(self, t: float, cells: int = 400, steps: int = 4000):
        """(p at the joint of each layer, the settlement) at t, by volumes of
        the same size and Crank-Nicolson after four implicit steps."""
        from scipy.sparse import coo_matrix, identity
        from scipy.sparse.linalg import splu
        n = cells + 1                               # the nodes of a layer, 0 at the joint
        mv, kw = 1.0 / self.eoed, self.k / self.gamma_w
        rows, cols, vals = [], [], []
        store = np.zeros(2 * n)
        for i, L in enumerate(self.lengths):
            h = L / cells
            store[i * n:(i + 1) * n] = mv * h
            store[i * n] = store[i * n + n - 1] = 0.5 * mv * h
            for c in range(cells):
                a, b = i * n + c, i * n + c + 1
                for r, d, v in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
                    rows.append(r)
                    cols.append(d)
                    vals.append(v * kw / h)
        flow = coo_matrix((vals, (rows, cols)), shape=(2 * n, 2 * n)).tocsc()
        capacity = coo_matrix((store, (range(2 * n),) * 2), shape=(2 * n, 2 * n)).tolil()
        for a in (0, n):                            # half the water of the joint to each side
            for b in (0, n):
                capacity[a, b] += 0.25 / self.kn
        free = [x for x in range(2 * n) if x % n != n - 1]
        C, K = capacity.tocsc()[free][:, free], flow[free][:, free]
        p = np.full(len(free), self.q)
        dt = t / steps
        quarter = splu((C + 0.25 * dt * K).tocsc())
        for _ in range(4):
            p = quarter.solve(C @ p)
        centred = splu((C + 0.5 * dt * K).tocsc())
        for _ in range(steps - 1):
            p = centred.solve((C - 0.5 * dt * K) @ p)
        whole = np.zeros(2 * n)
        whole[free] = p
        joint = (whole[0], whole[n])
        s = (self.q - 0.5 * sum(joint)) / self.kn + float(
            store @ (self.q - whole))
        return joint, s
