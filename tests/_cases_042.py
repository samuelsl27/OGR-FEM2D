# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The models of the cases of spec 042 (not a test file: the runner only
collects test_*.py).

* ``ring_100``: a lined tunnel with a structural interface and a uniform pore
  pressure p in the ground, the ground in equilibrium with its water (no
  effective stress): a quarter annulus with rollers on the axes, its outer
  arc held, the hole out and the liner in from the start. ``ring_solution``
  its closed form.
* ``nailed_101``: the nailed wall of a project of OGR Slip2D.
* ``block_102``: a block that slips on a joint between coupled elements.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import _interface
import _lined
from ogr_fem2d.engine import model as em
from ogr_fem2d.engine.reference import joint as jt
from ogr_fem2d.mesh import geometry as g
from ogr_fem2d.model import edit as ed
from ogr_fem2d.model import import_slip2d
from ogr_fem2d.model import model as md

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"100": "100-anillo-con-presion-de-agua-exterior",
       "101": "101-muro-claveteado-ssr",
       "102": "102-bloque-que-desliza-sobre-una-junta-con-agua",
       "103": "103-triaxial-cam-clay-g-proporcional"}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def ring_law(v: dict) -> jt.JointLaw:
    """The joint of a variant: elastic (it holds tension) or Mohr-Coulomb
    with no tensile strength."""
    if v["ley"] == "elastica":
        return jt.JointLaw(v["kn"], v["ks"])
    return jt.JointLaw(v["kn"], v["ks"], jt.MOHR_COULOMB, 0.0, math.radians(v["phi"]), 0.0, 0.0)


def ring_100(v: dict, n_theta: int, a=2.5, b=12.5, p=1.0):
    """The engine's model of a variant, MPa and m."""
    _mesh, eng = _interface.interface(0.0, 0.0, n_theta, b, (0.0, 0.0, 0.0), a, ring_law(v))
    ring = [e for e, on in enumerate(eng.stages[1].active) if on]
    per = len(eng.initial_stresses) // len(eng.elements)
    wet = tuple(p if e < len(ring) else 0.0 for e in range(len(eng.elements)) for _ in range(per))
    stage = replace(eng.stages[1], pore_pressures=wet, max_iterations=60)
    return replace(eng, stages=(stage,))


def ring_solution(v: dict, a=2.5, b=12.5, p=1.0, ground=(6000.0, 0.2), section=None) -> float:
    """N of the ring (MN/m, tension positive). A joint that holds no tension
    opens and the ring takes the whole p: N = -p a. One that holds it pulls
    the ground in: p - q on the ring, q on the ground, with u_ring = (p - q)
    a^2/(E_l A) = q (C + 1/kn), C the compliance of the ground's wall with
    the outer arc held (Lame: u = A (r - b^2/r), sigma_r = 2G A (1/(1 - 2 nu)
    + b^2/r^2))."""
    if v["ley"] != "elastica":
        return -p * a
    E, nu = ground
    G = E / (2.0 * (1.0 + nu))
    C = (b * b / a - a) / (2.0 * G * (1.0 / (1.0 - 2.0 * nu) + b * b / (a * a)))
    s = section or _lined.liner_section()
    ring = a * a / sum(c.modulus * c.a for c in s.components)
    return -p * a * (1.0 - ring / (ring + C + 1.0 / v["kn"]))


# ------------------------------------------------------------------------ 101
def slip2d_101() -> dict:
    return json.loads((CASES / IDS["101"] / "slip2d_vp60.ogr").read_text(encoding="utf-8"))


def nailed_101(h: float = 0.5, nails: bool = True, bond: float | None = None,
               bond_stiffness: float = 1.0e5, tolerance: float = 0.01,
               plate: bool = True) -> md.Model:
    """The wall with its five nails: the project of OGR Slip2D (its ground,
    its crack, its loads and its nails) with the moduli and the section of
    the nails of the published finite element model."""
    path = CASES / IDS["101"] / "slip2d_vp60.ogr"
    m, _report = import_slip2d.open_slip2d(path)
    for x in m.materials:
        m = ed.set_material(m, x.id, E=47880.26, nu=0.4, initial_loading=md.BODY_FORCE)
    m = replace(m, mesh_settings=g.MeshSettings(kind="uniform", size=h, nodes_per_element=6),
                ssr=md.SsrSettings(active=True, tolerance=tolerance))
    if not nails:
        return m
    d = slip2d_101()
    (kind,) = d["support_types"]
    m = ed.add_bolt_property(
        m, "nail", kind=md.INTERFACE, E=2.0e8, diameter=0.01905,
        capacity=kind["tensile_capacity"], residual=kind["tensile_capacity"],
        spacing=kind["out_of_plane_spacing"], bond_stiffness=bond_stiffness,
        bond_strength=kind["bond_strength"] if bond is None else bond, plate=plate)
    for x in d["supports"]:
        m = ed.add_bolt(m, "nail", x["head"], x["tail"])
    return m


# ------------------------------------------------------------- case 102
#: kPa, kPa, rad, kPa/m: the joint, the block's stress and the load added
WET = dict(cohesion=5.0, phi=math.radians(30.0), stress=100.0, added=200.0, kn=1.0e6, ks=1.0e5,
           slip=0.01)


def block_102(conforming: bool, water: float = 0.0, psi: float = 0.0, criterion=None,
              duration: float = 1.0e3) -> em.EngineModel:
    """The square of 1 m of saturated ground with a horizontal joint at 0.4 m,
    that the mesh follows or that cuts nothing but is XFEM, no displacement
    in x but that of the test. Four stages: the added load at once (the water
    takes it), the block above slipped with no time, the water let out at the
    top and at the base, and slipped as much again."""
    import _xfem
    from ogr_fem2d.engine.mesh_structured import rectangle
    from ogr_fem2d.engine.reference import joint as jt
    from ogr_fem2d.engine.reference.elastic import Elastic
    from ogr_fem2d.mesh.joints import JointChain, split
    w = WET
    law = jt.JointLaw(w["kn"], w["ks"], criterion or jt.MOHR_COULOMB, w["cohesion"], w["phi"], psi)
    soil = em.Material(Elastic(1.0e4, 0.25), 0.0, permeability=(1e-3, 1e-3, 0.0), undrained=True)
    xs = [i / 5 for i in range(6)]
    raw = rectangle(xs, xs, 6, "alternate")
    extra = {}
    if conforming:
        chain = sorted((n for n, (x, y) in enumerate(raw.nodes)
                        if abs(y - 0.4) < 1e-12 and any(abs(x - v) < 1e-12 for v in xs)),
                       key=lambda n: raw.nodes[n][0])
        sp = split(raw.nodes, raw.elements, [JointChain(tuple(chain), True, True)])
        nodes, elements = tuple(sp.nodes), tuple(sp.elements)
        extra["joints"] = tuple(em.Joint(j.minus, j.plus, j.elements, 0, 0) for j in sp.joints)
    else:
        s = _xfem.square([[(-0.1, 0.4), (1.1, 0.4)]], 6)
        nodes, elements = s.ex.nodes, s.ex.elements
        extra = dict(cut_elements=s.ex.cut_elements, xfem_segments=s.ex.segments,
                     xfem_separated=s.ex.separated, n_xfem_joints=s.ex.n_joints)
    above = {n for el in elements if sum(nodes[n][1] for n in el) / 6 > 0.4 for n in el}
    held = tuple(em.Restraint(n, n not in above, nodes[n][1] == 0.0) for n in range(len(nodes))
                 if n not in above or nodes[n][1] == 0.0)
    ends = tuple(n for n, p in enumerate(nodes) if p[1] in (0.0, 1.0))

    def stage(q, slip, **more):
        top = tuple(em.EdgeLoad(e, k, (-q, 0.0), (-q, 0.0), True)
                    for e, el in enumerate(elements) for k in range(3)
                    if nodes[el[k]][1] == nodes[el[(k + 1) % 3]][1] == 1.0)
        return em.Stage((True,) * len(elements), held,
                        imposed=tuple(em.ImposedDisplacement(n, 0, slip) for n in sorted(above)),
                        edge_loads=top, tolerance=1e-10, max_iterations=40,
                        pore_pressures=(water,) * n_points if water else None, **more)
    plain = em.EngineModel(em.PLANE_STRAIN, nodes, elements, (soil,), (0,) * len(elements), (),
                           joint_laws=(law,), **extra)
    n_points = plain.n_points
    total = w["stress"] + water
    stages = (stage(total + w["added"], 0.0, steps=2),
              stage(total + w["added"], w["slip"], steps=10),
              stage(total + w["added"], w["slip"], steps=10, duration=duration, drained=ends),
              stage(total + w["added"], 2.0 * w["slip"], steps=10, duration=duration,
                    drained=ends))
    initial = tuple((-w["stress"], -w["stress"], -w["stress"], 0.0) for _ in range(n_points))
    return replace(plain, stages=stages, initial_stresses=initial)
