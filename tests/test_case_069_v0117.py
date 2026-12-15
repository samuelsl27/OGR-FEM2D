# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.117 (spec 027, T9; D22) — case 069, Kirsch with the field stress
uncertain: the probabilistic analysis of the whole program against the
closed form (validacion/casos/069-kirsch-tension-de-campo-incierta/caso.md).

* **(A) the point estimates**: the mean and the standard deviation of
  sigma_theta (from the mean tensor and its covariance) at every
  integration point on the wall, against Kirsch's with the moments of the
  input, 0.5 % (case 005's tolerance in the same mesh, written before
  measuring);
* **(B) the Latin hypercube**, 8 samples, seed 1: against Kirsch evaluated
  at the very samples the file says it used, 0.5 %;
* **(C) the identity**: the mean of A is the calculation with the means,
  1e-9;
* the case's model is case 005's with the field and the variables (its
  mesh, rule 9), and its samples are those of the plan of the core with the
  seed.

Measured on 2026-12-14 (v0.0.117): A 0.366 % and 0.388 %, B 0.372 % and
0.417 %, C 2.1e-14, 212 points on the wall; about 2 min (the base and the
samples of case 005, 20 s each, in the processes of the model's share).

Mutations (v0.0.117, by a script): sigma_theta with the cross term of the
covariance dropped; the standard deviation of the point estimates with
n - 1. Each one makes the test fail.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import numpy as np

import _case_069 as case
import _kirsch_069 as k
from ogr_fem2d.model import model as md
from ogr_fem2d.model import ogr_file
from ogr_fem2d.model import statistics as stx


def _variant(name):
    return next(v for v in case.EXPECTED["variantes"] if v["nombre"].startswith(name))


class TestTheModel:
    def test_it_is_005s_with_the_field_and_the_variables(self):
        m = ogr_file.read(case.CASE / "modelo.ogrfem2d")
        assert m == case.built_from_005()
        five = ogr_file.read(case.ROOT / "005-kirsch-malla-general" / "modelo.ogrfem2d")
        assert m.mesh == five.mesh and m.materials == five.materials        # rule 9
        assert m.field == md.ConstantField(k.MEAN_1, k.MEAN_3, k.SIGMA_Z, 0.0)
        assert [v.std_dev for v in m.statistics.variables] == [k.S_1, k.S_3]
        assert md.problems(m) == [] and stx.check_points(m) == []

    def test_the_reference_as_written(self):
        d = _variant("D")
        for theta, key in ((np.pi / 2, "clave_theta_90"), (0.0, "hastial_theta_0")):
            mean, std = k.moments_correlated(theta, d["correlacion"])
            assert abs(mean - d[key]["media"]) < 1e-9 and abs(std - d[key]["desviacion"]) < 1e-9
        a = _variant("A")
        mean, std = k.moments(np.pi / 2)
        assert abs(mean - a["clave_theta_90"]["media"]) < 1e-9
        assert abs(std - a["clave_theta_90"]["desviacion"]) < 1e-9
        mean, std = k.moments(0.0)
        assert abs(mean - a["hastial_theta_0"]["media"]) < 1e-9
        assert abs(std - a["hastial_theta_0"]["desviacion"]) < 1e-9


class TestTheCase:
    @registro.caso("069-kirsch-tension-de-campo-incierta")
    def test_within_its_tolerance(self):
        got = case.measure()
        registro.mide(got)
        a, b, c = _variant("A"), _variant("B"), _variant("C")
        assert got["A"]["samples"] == a["calculos"] and got["A"]["points"] >= 64
        assert got["A"]["worst_mean"] <= a["tolerancia_relativa"], got["A"]
        assert got["A"]["worst_std"] <= a["tolerancia_relativa"], got["A"]
        assert got["B"]["samples"] == b["muestras"]
        plan = stx.plan(case.model(md.LATIN_HYPERCUBE)).values
        assert np.array_equal(np.asarray(got["B"]["values"]), plan)       # the core's, seed 1
        assert got["B"]["worst_mean"] <= b["tolerancia_relativa"], got["B"]
        assert got["B"]["worst_std"] <= b["tolerancia_relativa"], got["B"]
        assert got["C"]["worst"] <= c["tolerancia_relativa"], got["C"]
        dd = _variant("D")                                    # v0.0.123 (spec 027, D36)
        assert got["D"]["samples"] == dd["calculos"]
        assert got["D"]["worst_mean"] <= dd["tolerancia_relativa"], got["D"]
        assert got["D"]["worst_std"] <= dd["tolerancia_relativa"], got["D"]
