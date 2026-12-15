# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.1 (spec 001, T9) — every validation case under validacion/casos/ is
run with the mesh its esperado.json fixes and compared with the value and the
tolerance written there (validacion/README.md: the tolerance lives in the
case, not in the test; a failing case is never edited to pass).

Invariants protected:

* **the cases pass**: each comparison within its tolerance, measured where
  the engine computes and at its worst point: u_r at EVERY node on the hole,
  sigma_theta at EVERY integration point on it (the quadratic rule puts one
  at the middle of each hole edge, on the circle). Expected values and their
  sources are in each case (Kirsch 1898 and Salençon 1969, checked in task
  T1);
* **no case is left out quietly**: a case whose mesh is not fixed yet
  (``"malla": null``, in the model or in a variant) cannot be run, and must be
  one of PENDING, so the state of the validation is written here and not
  hidden behind a skip;
* **the plastic radius** of case 002: the farthest plastic integration point
  within one element (the radial size of the element that contains R0) of R0,
  as D3 says;
* **the regions of the return** in case 002 (spec 001, D8): the plastic
  points with r < r_e on the edge sigma_z = sigma_theta, those beyond on the
  main plane with sigma_z strictly between the in-plane principal stresses,
  outside one element on each side of r_e. This replaces the check the spec
  asked for (sigma_z intermediate at every plastic point), which the model,
  rightly, does not satisfy;
* **the cases are the shape the runner expects**: the conventions are the
  geotechnical ones of the sources (compression positive, u_r inward) and are
  converted in tests/_hole.py, in one place;
* **case 005** (v0.0.8, spec 003, T15): the general mesh of spec 003 with
  the parameters its esperado.json fixes, the case and its two identities,
  sigma_theta at every integration point and u_r at every node on the hole,
  each within the tolerance of the case (tests/_kirsch_mesh.py); and **the
  identity is made by its boundary**: on a square of half-side 2.5 a (h =
  0.2, not the case's mesh) the fixed boundary is 20 to 30 % from Kirsch and
  the exact displacement imposed on it brings both fields within 1 % (at 100
  m the two differ by less than the tolerance, so the case alone could not
  tell).
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import json
from pathlib import Path

import math

import _hole
from ogr_fem2d.engine.reference import mohr_coulomb as mc
from ogr_fem2d.engine.reference import solver
from ogr_fem2d.engine.reference.elastic import Elastic

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"

#: Cases written but not runnable yet, with the reason (tasks.md, T9). Case
#: 012 has had its mesh since v0.0.22, and the footings from the model (cases
#: 013 to 015) since their study of v0.0.25 (tests/test_cases_013_015_v0025.py).
#: The six of the strength reduction (spec 009, T0b) were written before
#: measuring: their meshes are fixed by their studies, in part D (T20 to T22);
#: all of them since v0.0.30 (tests/test_cases_016_017_v0030.py and
#: tests/test_cases_018_021_v0030.py). The two of the pore pressures (spec
#: 010, T0b) were written before measuring too, and have their meshes since
#: their studies of v0.0.34 (tests/test_cases_022_023_v0034.py). The two of
#: the liners (spec 013, T0b) have theirs since v0.0.48, with the owner's
#: decisions of 2026-12-07 (tests/test_case_025_v0048.py and _026_); the three of the
#: bolts (spec 014, T0b) since v0.0.52 (tests/test_cases_027_029_v0052.py).
#: The four of the joints (spec 015, T0b) were written before measuring:
#: their meshes are fixed in part E (T18, T19), all of them since v0.0.57
#: (tests/test_cases_030_033_v0057.py). The four of spec 016 (T0b) were
#: written before measuring: their meshes are fixed in part E (T17, T18).
#: The four of spec 017 (T0b) were written before measuring: their meshes are
#: fixed in part D (T13, T14); 039 waits for the core (D2). The six of spec
#: 018 (T0b) were written before measuring: their meshes and steps are fixed
#: in part D (T12 to T14), since v0.0.72. The four of spec 019 (T0b) were
#: written before measuring: their meshes and steps are fixed in part D (T11
#: to T13), since v0.0.77. The five of spec 020 (T0b) were written before
#: measuring: their meshes are fixed in part D (T11 to T13), since v0.0.81.
PENDING: dict[str, str] = {
    "037-terraplen-geosintetico-ssr": "spec 016: compared on circles A and B (the owner, 2026-12-08); its strength reduction, a finding, not measured",
    # spec 021: 057 and 058 in tests/test_cases_057_058_v0087.py, 059 and 060
    # in the bench (validacion/banco.py), since v0.0.87
    # spec 022: 061 in tests/test_case_061_v0092.py, since v0.0.92
    "063-zapata-circular-arcilla-duncan-chang": "spec 022, part F: a finding (T18, v0.0.96): no mesh of the family meets its criterion, and the converged settlement at 1.5 t/ft2 is 49 % above the source's",
    "064-zapata-modelo-arena-duncan-chang": "spec 022, part F: a finding (T19, v0.0.97): the footing fails between 5 and 10 psi with every mesh of the family; no mesh meets its criterion",
    # spec 023: 065 in tests/test_case_065_v0101.py, since v0.0.101
    # spec 024: 066 in tests/test_case_066_v0105.py, since v0.0.105
}


def _cases():
    out = {}
    for path in sorted(CASES.glob("*/esperado.json")):
        if path.parent.name.startswith("000-"):
            continue                                    # the template
        out[path.parent.name] = json.loads(path.read_text(encoding="utf-8"))
    return out


def _material(model, variant=None):
    m = model["material"]
    if m["ley"] == "elastica":
        return Elastic(m["E"], m["nu"])
    if m["ley"] == "mohr_coulomb":
        return mc.MohrCoulomb(m["E"], m["nu"], m["c"], math.radians(m["phi"]),
                              math.radians(variant["psi"]))
    raise AssertionError(f"material law {m['ley']!r} not runnable yet")


def _meshes(case):
    """The mesh of each variant, or of the model when the variants have none
    of their own (case 008)."""
    if "variantes" in case and any("malla" in v for v in case["variantes"]):
        return [v.get("malla") for v in case["variantes"]]
    return [case["modelo"]["malla"]]


def _unfixed(mesh) -> bool:
    """A mesh not fixed yet: null, or a parameter of it still null (case 008
    was written with h0 and the growth at null, its T5)."""
    return mesh is None or any(v is None for v in mesh.values())


def _check_geometry_and_field(model):
    # The hole model of tests/_hole.py is the one of spec 001: a = 1 m and a
    # hydrostatic field of 30 MPa. A case that says otherwise is not that.
    assert model["geometria"]["a"] == _hole.A
    assert model["tension_inicial"]["p0"] == _hole.P0


def _run(case, variant=None, engine=solver.REFERENCE):
    model = case["modelo"]
    _check_geometry_and_field(model)
    mesh_spec = variant["malla"] if variant else model["malla"]
    stage = model["fase"]
    return _hole.excavate(model["geometria"]["b"], mesh_spec["n_radial"],
                          mesh_spec["n_theta"], mesh_spec["crecimiento"],
                          _material(model, variant), stage["escalones"],
                          stage["tolerancia"], stage["iteraciones_max"],
                          stage.get("particiones_max", 0), engine)


def _element_size_at(mesh, r):
    return next(r2 - r1 for r1, r2 in zip(mesh.radii, mesh.radii[1:])
                if r1 <= r <= r2)


def _worst(mesh, result, comparison):
    where, value = comparison["donde"], comparison["valor"]
    errors = []
    if comparison["magnitud"] == "u_r" and where["tipo"] == "nudos":
        for n in mesh.hole:
            errors.append(_hole.radial_inward(mesh, result, n) / value - 1.0)
    elif (comparison["magnitud"] == "sigma_theta"
          and where["tipo"] == "puntos_de_integracion"):
        for point, stress in zip(result.points, result.stresses):
            r, _s_r, s_t, _s_z = _hole.polar_compressive(point, stress)
            if abs(r - where["r"]) < 1e-12:
                errors.append(s_t / value - 1.0)
    else:
        raise AssertionError(f"comparison not understood: {comparison}")
    assert where["r"] == _hole.A and errors, comparison
    return max(errors, key=abs)


class TestValidationCases:
    def test_pending_cases_are_exactly_those_without_a_mesh(self):
        cases = _cases()
        assert set(PENDING) <= set(cases)
        for name, case in cases.items():
            pending = any(_unfixed(m) for m in _meshes(case))
            assert pending == (name in PENDING), name

    @registro.caso("001-kirsch-hueco-elastico")
    def test_001_kirsch(self):
        check_001(solver.REFERENCE)

    @registro.caso("002-salencon-hueco-mohr-coulomb")
    def test_002_salencon_with_the_edge_zone(self):
        check_002(solver.REFERENCE)

    @registro.caso("005-kirsch-malla-general")
    def test_005_kirsch_with_the_general_mesh(self):
        check_005()

    def test_005_the_identity_is_made_by_its_boundary(self):
        import _kirsch_mesh as km
        from ogr_fem2d.mesh import mesher

        mesh = mesher.mesh(km.geometry(0.2, None, 2.5))
        model, out = km.run_case(mesh)
        fixed = km.worst_errors(mesh, model, out, km.P0, km.P0)
        assert abs(fixed["sigma_theta"]) > 0.1 and abs(fixed["u_r"]) > 0.1, fixed
        for s2 in (30.0, 15.0):
            model, out = km.run_identity(mesh, 30.0, s2)
            worst = km.worst_errors(mesh, model, out, 30.0, s2)
            assert abs(worst["sigma_theta"]) < 0.01 and abs(worst["u_r"]) < 0.01, (s2, worst)


def check_005():
    """Case 005 and its identities on the mesh its esperado.json fixes."""
    import _kirsch_mesh as km
    from ogr_fem2d.mesh import mesher

    case = _cases()["005-kirsch-malla-general"]
    model, spec = case["modelo"], case["modelo"]["malla"]
    assert model["geometria"]["a"] == km.A and model["geometria"]["semilado_exterior"] == km.HALF
    assert model["tension_inicial"]["p0"] == km.P0
    assert (model["material"]["E"], model["material"]["nu"]) == (km.E, km.NU)
    assert spec["ventana"]["semilado"] == km.WINDOW
    geo = km.geometry(spec["ventana"]["h"], spec["cota_maxima"])
    st = geo.settings
    assert (st.nodes_per_element, st.boundary_nodes, st.quality_bound) == (
        6, spec["nudos_hueco"], spec["B"])
    mesh = mesher.mesh(geo)
    tolerance = case["tolerancia_relativa"]
    engine_model, outcome = km.run_case(mesh)
    worst = km.worst_errors(mesh, engine_model, outcome, km.P0, km.P0)
    registro.mide(worst)
    for comparison in case["comparaciones"]:
        # the values of the case are Kirsch's, which worst_errors computes
        assert comparison["magnitud"] in ("sigma_theta", "u_r")
        assert abs(worst[comparison["magnitud"]]) <= tolerance, (comparison["magnitud"], worst)
    tolerance = case["identidad"]["tolerancia_relativa"]
    for field in case["identidad"]["campos"]:
        s1, s2 = field["sigma_1"], field["sigma_2"]
        engine_model, outcome = km.run_identity(mesh, s1, s2)
        worst = km.worst_errors(mesh, engine_model, outcome, s1, s2)
        registro.mide(worst)
        for key in ("sigma_theta", "u_r"):
            assert abs(worst[key]) <= tolerance, (field, key, worst)


def check_001(engine):
    """Case 001 with the engine variant ``engine`` (interface.py)."""
    case = _cases()["001-kirsch-hueco-elastico"]
    mesh, result = _run(case, engine=engine)
    tolerance = case["tolerancia_relativa"]
    for comparison in case["comparaciones"]:
        worst = _worst(mesh, result, comparison)
        registro.mide(worst)
        assert abs(worst) <= tolerance, (comparison["magnitud"], worst)


def check_002(engine):
    """Case 002, both dilatancies, with the engine variant ``engine``."""
    case = _cases()["002-salencon-hueco-mohr-coulomb"]
    tolerance = case["tolerancia_relativa"]
    r_e = case["comprobaciones"][0]["r_e"]
    for variant in case["variantes"]:
        mesh, result = _run(case, variant, engine)
        for comparison in variant["comparaciones"]:
            if comparison["magnitud"] == "R0":
                farthest = max(math.hypot(*p.xy) for p, plastic in
                               zip(result.points, result.plastic) if plastic)
                size = _element_size_at(mesh, comparison["valor"])
                assert abs(farthest - comparison["valor"]) <= size, (
                    variant["psi"], farthest, size)
                continue
            worst = _worst(mesh, result, comparison)
            registro.mide(worst)
            assert abs(worst) <= tolerance, (variant["psi"], worst)
        size = _element_size_at(mesh, r_e)
        on_edge = on_plane = 0
        for point, stress, plastic in zip(result.points, result.stresses,
                                          result.plastic):
            if not plastic:
                continue
            r = math.hypot(*point.xy)
            hi, lo, _ = mc.principal_in_plane(stress[0], stress[1], stress[3])
            if r < r_e - size:
                assert min(abs(stress[2] - hi), abs(stress[2] - lo)) < 1e-8 * _hole.P0
                on_edge += 1
            elif r > r_e + size:
                assert lo + 1e-6 < stress[2] < hi - 1e-6, (variant["psi"], r)
                on_plane += 1
        assert on_edge > 0 and on_plane > 0, (variant["psi"], on_edge, on_plane)
