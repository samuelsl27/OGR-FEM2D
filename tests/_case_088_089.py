# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 088 and 089 (spec 034, T12) through the program: built
as an engineer would (``tests/_advection_models.py``: boundaries, the
material with its hydraulic and thermal property, the heads of the flow, the
temperatures, the constants and the advection), meshed by the mapped mesh
with the divisions of each case (rule 9), calculated into their results file
with Rust, and read back. Not a test file: the runner only collects
test_*.py. The closed forms are in ``tests/_advection_034.py``.

Run ``python tests/_case_088_089.py`` to write the model files of the cases.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1]))

import _advection_034 as ref  # noqa: E402
import _advection_models as am  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"088": "088-columna-advectiva-bredehoeft", "089": "089-deshielo-con-adveccion-lunardini"}
DAY = 86400.0
DIRECTIONS = {"abajo": "down", "arriba": "up", "horizontal": "across"}

FILES = {("088", "modelo_abajo.ogrfem2d"): lambda: am.thm07("down"),
         ("088", "modelo_arriba.ogrfem2d"): lambda: am.thm07("up"),
         ("088", "modelo_horizontal.ogrfem2d"): lambda: am.thm07("across"),
         ("088", "modelo_abajo_transitorio.ogrfem2d"): lambda: am.thm07("down", transient=True),
         ("088", "modelo_arriba_transitorio.ogrfem2d"): lambda: am.thm07("up", transient=True),
         ("089", "modelo.ogrfem2d"): lambda: am.thm08()}


def case(k: str) -> dict:
    return json.loads((CASES / IDS[k] / "esperado.json").read_text(encoding="utf-8"))


def file_path(k: str, name: str) -> Path:
    return CASES / IDS[k] / name


def write_files() -> None:
    for (k, name), build in FILES.items():
        ogr_file.write(build(), file_path(k, name))


def results(m: md.Model):
    path = Path(tempfile.mkdtemp()) / "modelo.ogrfem2d"
    ogr_file.write(m, path)
    done = calc.calculate(m, path, RUST)
    if done.status != "complete":
        raise RuntimeError(f"{done.status} {done.reason}")
    return calc.open_results(path, m).results, m


def _total(b: dict) -> float:
    return b["fixed"] + b["convection"] + b["flux"] + b["source"] + b["advection"]


def measure_088(direction: str, transient: bool = False) -> dict:
    c = case("088")["modelo"]
    r, m = results(am.thm07(DIRECTIONS[direction], transient=transient))
    q = c["ks"] * 0.01 / c["alto"]
    number = c["densidad_agua"] * c["calor_agua"] * q * c["alto"] / c["k"]
    y = np.asarray(m.mesh.nodes)[:, 1]
    data = r.thermal(0)
    t = np.asarray(data["temperature"])[:len(y)]
    if direction == "abajo":
        want = ref.column_steady(c["alto"] - y, c["alto"], c["arriba"], c["abajo"], number)
    elif direction == "arriba":
        want = ref.column_steady(y, c["alto"], c["abajo"], c["arriba"], number)
    else:
        want = c["abajo"] + (c["arriba"] - c["abajo"]) * y / c["alto"]
    b = data["notes"]["balance"]
    left = np.asarray(m.mesh.nodes)[:, 0] == 0.0
    mid = float(np.interp(0.5 * c["alto"], y[left][np.argsort(y[left])],
                          t[left][np.argsort(y[left])]))
    return {"numero": number, "error": float(np.max(np.abs(t - want))), "t_mitad": mid,
            # relative to the heat stored (transient), or to that conducted across the
            # column, k (T_top - T_base) W / L (steady: nothing is stored)
            "balance": abs(b["stored"] - _total(b)) / (
                abs(b["stored"]) if transient else
                c["k"] * (c["arriba"] - c["abajo"]) * c["ancho"] / c["alto"]),
            "advection": float(b["advection"]),
            "peclet": data["notes"]["advection"]["peclet"]["largest"],
            "convergio": bool(data["notes"]["converged"])}


def _front(depth, temperature) -> float:
    order = np.argsort(depth)
    z, t = depth[order], temperature[order]
    j = int(np.argmax(t < 0.0))
    return float(z[j - 1] + (z[j] - z[j - 1]) * t[j - 1] / (t[j - 1] - t[j]))


def measure_089() -> dict:
    c = case("089")["modelo"]
    r, m = results(am.thm08())
    nodes = np.asarray(m.mesh.nodes)
    depth = c["alto"] - nodes[:, 1]
    left = nodes[:, 0] == 0.0
    out = {"fases": {}}
    stored = 0.0
    for k, d in enumerate(c["dias"]):
        data = r.thermal(k)
        n = data["notes"]
        b = n["balance"]
        stored += b["latent"]
        t = np.asarray(data["temperature"])[:len(nodes)]
        x = ref.lunardini_front(d * DAY, c["k"], c["capacidad"], c["densidad_agua"],
                                c["calor_agua"], c["ks"], c["contenido"], c["calor_latente"],
                                c["cabeza"])
        latent = stored / (c["densidad_agua"] * c["calor_latente"] * c["contenido"] * c["ancho"])
        out["fases"][str(d)] = {
            "lunardini": x, "latente": latent, "t0": _front(depth[left], t[left]),
            "balance": abs(b["stored"] - _total(b)) / abs(b["stored"]),
            "convergio": bool(n["converged"]), "pasadas": int(n["iterations"]),
            "peclet": n["advection"]["peclet"]["largest"]}
    return out


if __name__ == "__main__":
    write_files()
