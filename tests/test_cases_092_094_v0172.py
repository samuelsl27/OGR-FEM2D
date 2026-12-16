# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.172 (spec 036, T11 to T13; D15) — the cases of the joints with water,
of the XFEM joints in a dynamic stage and in a consolidation
(validacion/casos/092-…, 093-…, 094-…), with the meshes of their studies.

Invariants protected:

* **case 092, VER-STR-27 with water** (a validation, Jaeger, Cook and
  Zimmerman 2007, Eq. 3.28, with the effective stress): the column of case
  031 with a constant pore pressure p = sigma_3 / 2: the plateau of the total
  sigma_1 is that of (3.28) with sigma_3 - p, within 0.5 %, with the joint
  conforming and XFEM; without the water inside the joint it would be the
  dry one (the rule 7 of the water, measured in test_joint_water_v0170);
* **case 093, the shear wave through a joint** (a validation, the plane wave
  of JCZ 11.9-11.25 and the joint, deduced): the velocity of the head
  behind an elastic joint follows the closed form, behind one that slips it
  is held at c / Z, behind one that does not it is v0: within 1 % of v0,
  conforming and XFEM;
* **case 094, Terzaghi with an impermeable XFEM joint** (a validation, the
  series of case 048 in each layer): p/q within 1 % of q on the axis and U
  within 0.01 at each stage; the instant, p = q and the closure q / kn.
"""
from __future__ import annotations

from validacion import registro  # spec 032, D9: what each case measures

import _cases_036 as c


class TestCase092:
    @registro.caso("092-columna-con-junta-y-presion-de-poro")
    def test_the_plateau_with_the_effective_stress(self):
        case = c.case("092")
        for v in case["variantes"]:
            for xfem in (False, True):
                got = c.plateau_092(c.column_092(v, xfem))
                registro.mide(variante=v["nombre"], xfem=xfem, sigma_1=got)
                for s1 in got:
                    assert abs(s1 / v["sigma_1"] - 1.0) <= v["tolerancia"], (v["nombre"], xfem, s1)
                    # far from the dry one: the water inside the joint counts
                    assert abs(s1 / v["sigma_1_sin_agua"] - 1.0) > 0.1


class TestCase093:
    @registro.caso("093-onda-de-corte-a-traves-de-una-junta")
    def test_the_velocity_of_the_head(self):
        case = c.case("093")
        tol = case["tolerancias"]["v_cabeza_sobre_v0"]
        for v in case["variantes"]:
            for conforming in (True, False):
                err = c.error_093(v, conforming)
                registro.mide(variante=v["nombre"], conforme=conforming, error=err)
                assert err <= tol, (v["nombre"], conforming, err)


class TestCase094:
    @registro.caso("094-terzaghi-con-junta-xfem-impermeable")
    def test_two_layers_of_terzaghi(self):
        case = c.case("094")
        tol = case["tolerancias"]
        r = c.measure_094(c.column_094())
        registro.mide(r)
        assert r["instante_p"] <= tol["p_sobre_q"]
        assert r["instante_asiento"] <= tol["cierre_instantaneo_m"]
        assert max(r["p"]) <= tol["p_sobre_q"], r
        assert max(r["U"]) <= tol["U"], r
