# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.90 (spec 022, part C) — the laboratory bench: a homogeneous state at a
point and in a specimen of a few elements (engine/laboratory.py), the
user's test (model/laboratory.py) and its operation.

Invariants protected:

* **against the source** (rule 1): the drained triaxial of an elastic law
  has q = E eps_a and eps_r = -nu eps_a at a constant lateral stress (Hooke,
  Jaeger, Cook and Zimmerman 2007, §6.4); the biaxial in plane strain, E/(1 -
  nu^2) and -nu/(1 - nu); the oedometer, the constrained modulus E (1 - nu)/
  ((1 + nu)(1 - 2 nu)); the triaxial of Mohr-Coulomb reaches sigma_1 =
  2 c cos phi/(1 - sin phi) + sigma_3 (1 + sin phi)/(1 - sin phi) (JCZ, Eq.
  4.10) and stays there; its unloading is elastic;
* **the anisotropic law in the bench** (D3): the uniaxial along z of the
  transversely isotropic one with its axis 2 vertical gives eps_r/eps_z =
  -nu21; in plane strain the ratio of the reduced compliance, written apart
  here from Eqs. (5.185)-(5.188); a law whose axes couple the shear is
  refused (not homogeneous);
* **the identity** (RF-7, D15): the point and the specimen give the same
  steps to 1e-8 with the elastic, the anisotropic and the Mohr-Coulomb laws
  (with plasticity, loading, unloading and reloading), in both analyses,
  with every element the engine admits for the law; a difference sown in a
  step is seen;
* **the edges**: a stress beyond the strength is not reached and said with
  its leg and step; a test with no leg, an unknown control or steps < 1 is
  refused by name;
* **the user's test**: the named legs (constant volume gives eps_v = 0; the
  p-q path keeps p and reaches q); the quantities of a step (p, q, the
  deviator, eps_v, eps_q, sigma1/sigma3) by their definitions; the signs
  turned once (compression and shortening positive); the CSV in the units
  of the model; the operation, with its refusals by name.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

import _models
from ogr_fem2d import api
from ogr_fem2d.engine import laboratory as lab
from ogr_fem2d.engine import model as m
from ogr_fem2d.engine.reference.anisotropic import Anisotropic
from ogr_fem2d.engine.reference.elastic import Elastic
from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
from ogr_fem2d.model import laboratory as ulab
from ogr_fem2d.model import model as md

E, NU = 3.0e4, 0.3
AXI, PS = m.AXISYMMETRIC, m.PLANE_STRAIN
S, ST = lab.STRESS, lab.STRAIN
MC = MohrCoulomb(E, NU, 10.0, math.radians(30.0), math.radians(5.0))
TI = Anisotropic.transverse(2.0e4, 1.0e4, 0.2, 0.25, 4.0e3)    # axis 2 along y (z) at alpha = 0


def triaxial(analysis=AXI, eps=-0.01, steps=5, sigma0=-100.0):
    """Tension positive: the lateral stress kept, the axial strain to eps."""
    return lab.Test(analysis, sigma0, (lab.Leg((S, sigma0), (ST, eps), steps),))


class TestAgainstTheSource:
    def test_the_elastic_triaxial_and_biaxial(self):
        for analysis, slope, ratio in ((AXI, E, -NU), (PS, E / (1 - NU ** 2), -NU / (1 - NU))):
            steps = lab.point_test(Elastic(E, NU), triaxial(analysis))
            last = steps[-1]
            q = last.stress[1] - last.stress[0]
            assert abs(q / last.strain[1] - slope) < 1e-9 * slope, analysis
            assert abs(last.strain[0] / last.strain[1] - ratio) < 1e-12, analysis
            assert abs(last.stress[0] + 100.0) < 1e-9

    def test_the_oedometer(self):
        t = lab.Test(AXI, 0.0, (lab.Leg((ST, 0.0), (S, -200.0), 4),))
        last = lab.point_test(Elastic(E, NU), t)[-1]
        constrained = E * (1 - NU) / ((1 + NU) * (1 - 2 * NU))
        assert abs(last.stress[1] / last.strain[1] - constrained) < 1e-9 * constrained
        assert last.strain[0] == 0.0

    def test_mohr_coulomb_reaches_its_strength_and_unloads_elastically(self):
        s3 = 100.0
        phi, c = math.radians(30.0), 10.0
        s1 = 2 * c * math.cos(phi) / (1 - math.sin(phi)) + s3 * (1 + math.sin(phi)) / (1 - math.sin(phi))
        t = lab.Test(AXI, -s3, (lab.Leg((S, -s3), (ST, -0.05), 20), lab.Leg((S, -s3), (ST, -0.045), 5)))
        steps = lab.point_test(MC, t)
        peak = [-st.stress[1] for st in steps[15:21]]
        assert all(abs(p - s1) < 1e-9 * s1 for p in peak), peak
        unload = steps[-1]
        assert abs((-unload.stress[1]) - (s1 - E * 0.005)) < 1e-8 * s1


class TestTheAnisotropicLaw:
    def test_the_uniaxial_along_its_axis_2(self):
        t = lab.Test(AXI, 0.0, (lab.Leg((S, 0.0), (ST, -1e-3), 1),))
        last = lab.point_test(TI, t)[-1]
        assert abs(last.strain[0] / last.strain[1] + TI.nu21) < 1e-12      # -nu21 = -0.1
        assert abs(last.stress[1] / last.strain[1] - TI.e2) < 1e-8 * TI.e2

    def test_plane_strain_against_the_source(self):
        t = lab.Test(PS, 0.0, (lab.Leg((S, 0.0), (ST, -1e-3), 1),))
        last = lab.point_test(TI, t)[-1]
        e1, e2, e3, n12, n13, n23 = TI.e1, TI.e2, TI.e3, TI.nu12, TI.nu13, TI.nu23
        # Eqs. (5.185)-(5.188) with sigma_1 = 0 and eps_3 = 0: sigma_3 = -s32 sigma_2 / s33
        s12, s22, s13, s23, s33 = -n12 / e1, 1 / e2, -n13 / e1, -n23 / e2, 1 / e3
        sig2 = 1.0
        sig3 = -s23 * sig2 / s33
        eps1, eps2 = s12 * sig2 + s13 * sig3, s22 * sig2 + s23 * sig3
        assert abs(last.strain[0] / last.strain[1] - eps1 / eps2) < 1e-12
        assert abs(last.stress[2] / last.stress[1] - sig3 / sig2) < 1e-12

    def test_axes_that_couple_the_shear_are_refused(self):
        try:
            lab.point_test(TI.replace(angle=math.radians(30.0)), triaxial())
        except lab.LabError as err:
            assert "not homogeneous" in str(err) and "leg 1, step 1" in str(err)
        else:
            raise AssertionError("a coupled law gave a homogeneous test")


ELEMENTS = {Elastic: {AXI: ("T3", "T6", "Q4", "Q8"), PS: ("T3", "T6", "Q4", "Q8")},
            Anisotropic: {AXI: ("T3", "T6", "Q4", "Q8"), PS: ("T6", "Q8")},
            MohrCoulomb: {AXI: ("T6", "Q8"), PS: ("T6", "Q4", "Q8")}}


class TestTheIdentity:
    def test_the_point_and_the_specimen(self):
        for law in (Elastic(E, NU), TI, MC):
            for analysis in (AXI, PS):
                t = lab.Test(analysis, -100.0, (lab.Leg((S, -100.0), (ST, -0.03), 6),
                                                lab.Leg((S, -150.0), (ST, -0.025), 3),
                                                lab.Leg((S, -150.0), (ST, -0.04), 4)))
                point = lab.point_test(law, t)
                for element in ELEMENTS[type(law)][analysis]:
                    got = lab.element_test(law, t, element)
                    worst = lab.compare(point, got)
                    assert worst <= lab.IDENTITY, (type(law).__name__, analysis, element, worst)
                if isinstance(law, MohrCoulomb):
                    assert max(-s.stress[1] + s.stress[0] for s in point) > 200.0   # it yielded

    def test_a_sown_difference_is_seen(self):
        point = lab.point_test(Elastic(E, NU), triaxial())
        other = list(point)
        st = other[3]
        other[3] = replace(st, stress=(st.stress[0], st.stress[1] * (1 + 1e-6), st.stress[2],
                                       st.stress[3]))
        assert lab.compare(point, other) > lab.IDENTITY
        other = list(point)
        other[3] = replace(st, strain=(st.strain[0], st.strain[1] * (1 + 1e-6), st.strain[2],
                                       st.strain[3]))
        assert lab.compare(point, other) > lab.IDENTITY
        assert lab.compare(point, point[:-1]) == float("inf")


class NoTension(Elastic):
    """An elastic law that refuses any tension in a trial: the way a law
    with little strength refuses what it cannot return (spec 008)."""

    def integrate(self, stress, state, strain_increment):
        out = super().integrate(stress, state, strain_increment)
        if max(out.stress[:3]) > 0.0:
            raise ValueError("a trial in tension")
        return out


class TestThePredictor:
    def test_the_first_trial_is_the_elastic_one(self):
        """An axial lengthening of 0.003 at a lateral stress of 100: with the
        lateral strain at nought the trial would have sigma_a = -100 + (lambda
        + 2G) 0.003 > 0, which this law refuses; the elastic predictor goes
        straight to sigma_a = -100 + E 0.003 = -10 (the engine's first
        correction is the elastic one, solver.py)."""
        law = NoTension(E, NU)
        t = lab.Test(AXI, -100.0, (lab.Leg((S, -100.0), (ST, 0.003), 1),))
        last = lab.point_test(law, t)[-1]
        assert abs(last.stress[1] - (-100.0 + E * 0.003)) < 1e-9


class TestTheEdges:
    def test_beyond_the_strength(self):
        t = lab.Test(AXI, -100.0, (lab.Leg((S, -100.0), (S, -500.0), 5),))
        try:
            lab.point_test(MC, t)
        except lab.LabError as err:
            # since part F, the point's Newton halves a correction that does
            # not lower the residual: Mohr-Coulomb then reaches sigma_r and
            # sigma_z of the leg on an edge with sigma_theta != sigma_r, which
            # the specimen cannot hold
            assert ("does not reach" in str(err) or "cannot update" in str(err)
                    or "beyond the strength" in str(err)), str(err)
            assert "leg 1" in str(err)
        else:
            raise AssertionError("a stress beyond the strength was reached")

    def test_a_test_that_cannot_run(self):
        bad = lab.Test(AXI, -1.0, (lab.Leg(("force", 1.0), (ST, 0.0), 0),))
        found = lab.test_problems(bad)
        assert any("control" in w for w in found) and any("steps" in w for w in found)
        assert lab.test_problems(lab.Test(AXI, 0.0, ())) == ["a test needs at least one leg"]
        try:
            lab.specimen("Q9")
        except lab.LabError as err:
            assert "Q9" in str(err)
        else:
            raise AssertionError("an unknown element")


def _project(**law):
    model = _models.tunnel()
    return replace(model, materials=(replace(model.materials[0], E=E, nu=NU, **law),))


class TestTheUsersTest:
    def test_the_named_legs(self):
        cv = ulab.preset("constant_volume", md.AXISYMMETRIC, 100.0, 0.02)
        assert (cv.lateral_value, cv.axial_value) == (-0.01, 0.02)
        assert ulab.preset("constant_volume", md.PLANE_STRAIN, 100.0, 0.02).lateral_value == -0.02
        pq = ulab.preset("pq", md.AXISYMMETRIC, 100.0, 60.0)
        assert (pq.lateral_value, pq.axial_value) == (80.0, 140.0)
        t = ulab.LabTest("rock", md.AXISYMMETRIC, 100.0, (cv, pq), ulab.POINT)
        r = ulab.run(_project(), t)
        rows = r.point
        assert all(abs(x["eps_v"]) < 1e-15 for x in rows[1:11])
        last = rows[-1]
        assert abs(last["p"] - 100.0) < 1e-9 and abs(last["q"] - 60.0) < 1e-9
        assert abs(last["deviator"] - 60.0) < 1e-9
        try:
            ulab.preset("pq", md.PLANE_STRAIN, 100.0, 60.0)
        except lab.LabError as err:
            assert "axisymmetry" in str(err)
        else:
            raise AssertionError("p-q in plane strain")

    def test_the_quantities_of_a_step_and_the_signs(self):
        t = ulab.LabTest("rock", md.AXISYMMETRIC, 100.0,
                         (ulab.preset("triaxial_compression", md.AXISYMMETRIC, 100.0, 0.01, 2),),
                         ulab.BOTH, "Q8")
        r = ulab.run(_project(), t)
        assert r.good and r.identity <= lab.IDENTITY
        x = r.point[-1]
        # compression and shortening positive: q = E eps_a > 0, eps_r < 0
        assert abs(x["sigma_axial"] - (100.0 + E * 0.01)) < 1e-8 and x["eps_lateral"] < 0
        ev = x["eps_lateral"] + x["eps_axial"] + x["eps_out"]
        assert abs(x["eps_v"] - ev) < 1e-18
        assert abs(x["eps_q"] - 2.0 / 3.0 * abs(x["eps_axial"] - x["eps_lateral"])) < 1e-15
        assert abs(x["p"] - (x["sigma_axial"] + 2 * x["sigma_lateral"]) / 3) < 1e-12
        assert abs(x["q"] - x["deviator"]) < 1e-9
        assert abs(x["sigma1_over_sigma3"] - x["sigma_axial"] / x["sigma_lateral"]) < 1e-12
        unl = ulab.run(_project(), replace(t, legs=(ulab.LabLeg("stress", 0.0, "strain", 0.0, 1),),
                                           level=ulab.POINT, sigma0=0.0))
        assert unl.point[-1]["sigma1_over_sigma3"] is None                 # no compression

    def test_the_csv(self):
        t = ulab.LabTest("rock", md.AXISYMMETRIC, 100.0,
                         (ulab.preset("triaxial_compression", md.AXISYMMETRIC, 100.0, 0.01, 2),))
        r = ulab.run(_project(), t)
        text = ulab.to_csv(r, "metric_mpa")
        lines = [ln for ln in text.splitlines() if not ln.startswith("#")]
        assert lines[0].split(",")[:4] == ["level", "leg", "step", "sigma_lateral"]
        first = lines[1].split(",")
        assert first[0] == "point" and float(first[3]) == 0.1            # 100 kPa in MPa
        assert sum(ln.startswith("element") for ln in lines) == 3
        assert "MPa, compression positive" in text and "good" in text

    def test_the_operation(self):
        ws = api.workspace()
        pid = api.call(ws, "project_new", name="Banco")["project_id"]
        mid = api.call(ws, "material_set", project_id=pid, name="Arena", E=E, nu=NU,
                       law=md.MOHR_COULOMB, cohesion=0.0, phi=30.0)["material"]
        out = api.call(ws, "laboratory_run", project_id=pid, material=mid,
                       legs=[{"preset": "triaxial_compression", "target": 0.02, "steps": 10}])
        assert out["good"] and abs(out["point"][-1]["q"] - 200.0) < 1e-9
        assert out["columns"] == list(ulab.COLUMNS)
        for bad, word in (({"material": "nadie"}, "nadie"), ({"level": "cloud"}, "cloud"),
                          ({"legs": [{"preset": "shear", "target": 1.0}]}, "shear")):
            args = dict(project_id=pid, material=mid,
                        legs=[{"preset": "triaxial_compression", "target": 0.02}])
            args.update(bad)
            try:
                api.call(ws, "laboratory_run", **args)
            except Exception as err:
                assert word in str(err), (word, str(err))
            else:
                raise AssertionError(f"{word} was taken")
