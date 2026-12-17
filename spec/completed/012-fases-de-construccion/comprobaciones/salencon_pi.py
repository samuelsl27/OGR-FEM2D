# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The expected values of case 024 (spec 012, D11): Salençon's hole with an
internal pressure p_i, the closed forms of spec 001 with their ``PI``.

Run it with the project's environment:

    .venv/Scripts/python spec/completed/012-fases-de-construccion/comprobaciones/salencon_pi.py

Salençon (1969, §5) solves the cylindrical cavity for any internal pressure:
(2'') and (3'') carry it as P (here ``PI``), and the plastic radius depends on
(p0 + H)/(p_i + H). The functions of spec 001
(``001-prueba-de-concepto/comprobaciones/soluciones_cerradas.py``) read the
module's ``PI``; this script sets it, calls them, and puts it back. With
p_i = 0 it gives the numbers of case 002, which is the check that nothing was
changed on the way.

The relaxation of D1 keeps a fraction ``held`` of the excavation force: the
wall pressure at the end of the stage is held x p0 (Alcoverro 2009, §1;
Clausen 2007, §6.7.1). With 80 % released, p_i = 0.2 p0 = 6 MPa.

Conventions: those of the spec 001 file, compression positive and u_r
inward.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

_001 = (Path(__file__).resolve().parents[2] / "001-prueba-de-concepto" / "comprobaciones")
sys.path.insert(0, str(_001))
import soluciones_cerradas as closed  # noqa: E402

#: the fraction released in the first stage of case 024
RELEASED = 0.8


def at_pressure(p_i: float, psi: float) -> dict:
    """R0, r_e and u_r(a) (with the edge zone, spec 001, D8) for an internal
    pressure ``p_i`` in an infinite medium, and Salençon's own u_r(a)."""
    before = closed.PI
    closed.PI = p_i
    try:
        if p_i >= critical_pressure():
            # no plastic zone: the elastic hole, JCZ 2007 (8.90)-(8.92)
            return {"R0": None, "r_e": None,
                    "u_a": (closed.P0 - p_i) * closed.A / (2.0 * closed.G)}
        return closed.salencon_edge_infinite(psi)
    finally:
        closed.PI = before


def critical_pressure() -> float:
    """The wall pressure below which a plastic zone forms: sigma_re of (2'')
    at the elastic-plastic boundary, (2 p0 - H (Kp - 1)) / (Kp + 1)."""
    return (2.0 * closed.P0 - closed.H * (closed.KP - 1.0)) / (closed.KP + 1.0)


def field_split_radius(fraction: float) -> float:
    """R0 if the FIELD were split instead (the option D1 did not take): a
    field fraction x p0 with the hole free, p_i = 0."""
    return closed.A * (2.0 * (fraction * closed.P0 + closed.H)
                       / ((1.0 + closed.KP) * closed.H)) ** (1.0 / (closed.KP - 1.0))


def main() -> dict:
    psi = 0.0
    p_i = (1.0 - RELEASED) * closed.P0
    full = at_pressure(0.0, psi)
    case_002 = json.loads((Path(__file__).resolve().parents[4] / "validacion" / "casos"
                           / "002-salencon-hueco-mohr-coulomb" / "esperado.json")
                          .read_text(encoding="utf-8"))
    v0 = case_002["variantes"][0]["comparaciones"]
    assert math.isclose(full["u_a"], v0[0]["valor"], rel_tol=1e-12), (full["u_a"], v0[0]["valor"])
    assert math.isclose(full["R0"], v0[1]["valor"], rel_tol=1e-12)
    partial = at_pressure(p_i, psi)
    out = {"p_i": p_i, "critical_pressure": critical_pressure(),
           "stage_1": partial, "stage_2": full,
           "field_split_R0": field_split_radius(RELEASED)}
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
