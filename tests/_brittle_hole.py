# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The circular hole in an elastic-brittle-plastic medium with the axial
symmetry IMPOSED (cases 011 and 012; spec 008, T9 and T15, D5 bis), for
their tests and their studies.

The model. The closed forms of the brittle hole (Park and Kim 2006; Hoek
and Brown 1980) are axisymmetric by hypothesis, and with an instantaneous
drop a two-dimensional mesh does not have to follow that solution: the
points of a ring share the circumferential force in series, the first that
break shield the rest, and the result depends on the mesh (changelog
v0.0.18, T9). The model that has the closed form as its solution is the
one whose kinematics is the hypothesis: the hole's axis as the axis of
revolution, AXISYMMETRY with x the radius. A strip a <= r <= b, one row of
six-node triangles of height h (the first radial division), with

* v = 0 at every node: eps_z = 0, the plane strain of the hole, and no
  variation along the axis;
* u = 0 at r = b, the fixed outer boundary of the closed form on the finite
  ring (comprobaciones/hueco_fragil.py, ``finite``);
* the hydrostatic field -q at every point and no load: the hole is
  excavated by the initial-stress term (spec 001), with p_i = 0.

In axisymmetry the stress is (sigma_r, sigma_z, sigma_theta, tau_rz): the
hoop stress is the third component, and the out-of-plane stress of the
plane-strain hole, sigma_z, is the second.

Signs: the engine is tension positive with u outward; the closed forms are
compression positive with u inward. The conversion is here, in one place.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from ogr_fem2d.engine.mesh_radial import graded_radii
from ogr_fem2d.engine.mesh_structured import rectangle
from ogr_fem2d.engine.reference import hoek_brown as hb
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.quadrature import AXISYMMETRIC

_ROOT = Path(__file__).resolve().parents[1]
_CHECKS = _ROOT / "spec" / "completed" / "008-leyes-plasticas" / "comprobaciones"
if str(_CHECKS) not in sys.path:
    sys.path.insert(0, str(_CHECKS))
import hueco_fragil as closed  # noqa: E402

CASES = _ROOT / "validacion" / "casos"
FOLDERS = {"011": "011-hueco-mohr-coulomb-fragil", "012": "012-hueco-hoek-brown-fragil"}


class Case:
    """A case's esperado.json, its law and its reference solution (the
    finite ring with u(b) = 0)."""

    def __init__(self, number: str):
        self.number = number
        self.case = json.loads((CASES / FOLDERS[number] / "esperado.json").read_text("utf-8"))
        d = self.data = self.case["datos"]
        pk, rs = d["pico"], d["residual"]
        if "c" in pk:
            psi = math.radians(d["psi"])
            self.law = mc.MohrCoulomb(d["E"], d["nu"], pk["c"], math.radians(pk["phi"]), psi,
                                      residual_cohesion=rs["c"], residual_phi=math.radians(rs["phi"]))
            self.hole = closed.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=psi,
                                    c=pk["c"], phi=math.radians(pk["phi"]),
                                    c_r=rs["c"], phi_r=math.radians(rs["phi"]))
        else:
            self.law = hb.HoekBrown(d["E"], d["nu"], d["sigma_ci"], pk["mb"], pk["s"], pk["a"],
                                    d["mg"], residual_mb=rs["mb"], residual_s=rs["s"],
                                    residual_a=rs["a"])
            self.hole = closed.Hole(E=d["E"], nu=d["nu"], p0=d["q"], a=d["a"], psi=0.0,
                                    sigma_c=d["sigma_ci"], m=pk["mb"], s=pk["s"],
                                    m_r=rs["mb"], s_r=rs["s"])
        self.reference = closed.finite(self.hole, d["b"])

    def settings(self) -> dict:
        """The stage settings of the case (``modelo.fase``)."""
        f = self.case["modelo"]["fase"]
        ls = f["busqueda_lineal"]
        return dict(steps=f["escalones"], tolerance=f["tolerancia"],
                    max_iterations=f["iteraciones_max"], max_cuts=f["particiones_max"],
                    line_search=solver.LineSearch(ls["beta_ls"], ls["amp"], ls["eta_max"],
                                                  ls["eta_min"], ls["busquedas"]))

    def mesh(self) -> tuple[int, float]:
        """(n_radial, growth) of the case: what its study fixed."""
        m = self.case["modelo"]["malla"]
        if m["n_radial"] is None or m["crecimiento"] is None:
            raise ValueError(f"case {self.number}: its mesh is not fixed yet")
        return m["n_radial"], m["crecimiento"]


def strip(a: float, b: float, n_radial: int, growth: float):
    """(radii, mesh): the corner radii and the strip of one row of six-node
    triangles on them, of the height of the first division."""
    radii = graded_radii(a, b, n_radial, growth)
    return radii, rectangle(radii, [0.0, radii[1] - radii[0]], 6, "up")


def model(law, a: float, b: float, n_radial: int, growth: float):
    """(radii, mesh, model): the strip in axisymmetry, v = 0 everywhere and
    u = 0 at r = b."""
    radii, mesh = strip(a, b, n_radial, growth)
    restrained = {2 * n + 1 for n in range(len(mesh.nodes))}
    restrained |= {2 * n for n in mesh.boundary["right"]}
    return radii, mesh, solver.Model(mesh.nodes, mesh.elements, [law] * len(mesh.elements),
                                     frozenset(restrained), analysis=AXISYMMETRIC)


def excavate(m: solver.Model, q: float, settings: dict, variant):
    """The hole excavated from the hydrostatic field -q, with no load."""
    points = solver.integration_points(m)
    s = dict(settings)
    return solver.solve_stage(m, [(-q, -q, -q, 0.0)] * len(points), [0.0] * (2 * len(m.nodes)),
                              s.pop("steps"), s.pop("tolerance"), s.pop("max_iterations"),
                              s.pop("max_cuts"), variant, **s)


def solve(case: Case, n_radial: int, growth: float, variant, steps: int | None = None):
    """The case on a strip of ``n_radial`` elements: (radii, mesh, result)."""
    d = case.data
    radii, mesh, m = model(case.law, d["a"], d["b"], n_radial, growth)
    settings = case.settings()
    if steps is not None:
        settings["steps"] = steps
    return radii, mesh, excavate(m, d["q"], settings, variant)


def polar(point, stress) -> tuple[float, float, float, float]:
    """(r, sigma_r, sigma_theta, sigma_z) of a point, compression positive."""
    return point.xy[0], -stress[0], -stress[2], -stress[1]


def cell(radii, r: float) -> float:
    """The radial length of the element that contains radius r."""
    for r0, r1 in zip(radii, radii[1:]):
        if r0 <= r <= r1:
            return r1 - r0
    raise ValueError(f"r = {r} is outside the strip")


def compare(case: Case, radii, mesh, result) -> dict:
    """The comparisons of the case (esperado.json): the largest error of
    sigma_r and sigma_theta, relative to q, at the points farther from c
    than the radial length of their element; the marks around c; u at the
    wall; and how many marked points have sigma_z strictly between the
    in-plane pair (what the closed-form displacement supposes)."""
    q, ref = case.data["q"], case.reference
    c = ref["c"]
    worst = 0.0
    marked, unmarked, strictly = [], [], 0
    for p, s, state in zip(result.points, result.stresses, result.states):
        r, s_r, s_t, s_z = polar(p, s)
        if state[0]:
            marked.append(r)
            strictly += s_r + 1e-6 * q < s_z < s_t - 1e-6 * q
        else:
            unmarked.append(r)
        if abs(r - c) > cell(radii, r):
            e_r, e_t = ref["stress"](r)
            worst = max(worst, abs(s_r - e_r) / q, abs(s_t - e_t) / q)
    far, near, h = max(marked), min(unmarked), cell(radii, c)
    u_wall = [-result.displacement[2 * n] for n in mesh.boundary["left"]]
    return {"stress_error": worst, "marked_far": far, "unmarked_near": near, "c": c, "h": h,
            "c_ok": far - h <= c <= near + h, "u_a": u_wall,
            "u_a_error": max(abs(u - ref["u_a"]) for u in u_wall) / ref["u_a"],
            "marked": len(marked), "sigma_z_intermediate": strictly}
