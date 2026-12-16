# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of cases 090 and 091 (spec 035, T13) through the program: built
as an engineer would (``tests/_boundaries_models.py``: the boundaries, the
materials with their thermal property, the joint with its insulation, the
climate and the conditions), meshed by the mapped mesh with the divisions of
each case (rule 9), calculated into their results file with Rust, and read
back. Not a test file: the runner only collects test_*.py. The closed forms
are in ``tests/_boundaries_035.py``.

Run ``python tests/_case_090_091.py`` to write the model files of the cases.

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

import _boundaries_035 as ref  # noqa: E402
import _boundaries_models as bm  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402

CASES = Path(__file__).resolve().parents[1] / "validacion" / "casos"
IDS = {"090": "090-columna-con-junta-que-aisla", "091": "091-columna-con-balance-superficial"}

FILES = {("090", "modelo_conductancia.ogrfem2d"): lambda: bm.column090("conductance", 1.0),
         ("090", "modelo_perfecto.ogrfem2d"): lambda: bm.column090("perfect"),
         ("090", "modelo_sin_junta.ogrfem2d"): lambda: bm.column090("none"),
         ("090", "modelo_transitorio.ogrfem2d"):
             lambda: bm.column090("conductance", 1.0, transient=True, steps=300),
         ("091", "modelo_richardson.ogrfem2d"): lambda: bm.column091("richardson"),
         ("091", "modelo_neutral.ogrfem2d"): lambda: bm.column091("neutral")}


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


def _entered(b: dict) -> float:
    return sum(v for k, v in b.items() if k not in ("stored", "latent"))


def measure_090(insulation: str) -> dict:
    c = case("090")["modelo"]
    transient = insulation == "transitorio"
    kind = {"conductancia": "conductance", "perfecto": "perfect", "sin_junta": "none",
            "transitorio": "conductance"}[insulation]
    r, m = results(bm.column090(kind, c["conductancia"], transient=transient,
                                steps=c["pasos"]))
    nodes = np.asarray(m.mesh.nodes)
    y = nodes[:, 1]
    data = r.thermal(0)
    t = np.asarray(data["temperature"])[:len(y)]
    upper = sorted(cc for cs in m.mesh.copies.values() for cc in cs)
    lower = sorted(m.mesh.copies)
    b = data["notes"]["balance"]
    out = {"convergio": bool(data["notes"]["converged"]), "y": y, "t": t,
           "cara_inferior": float(np.mean(t[lower])), "cara_superior": float(np.mean(t[upper])),
           "balance": b}
    if transient:
        e = case("090")["esperado"]["transitorio_30_dias"]
        got = []
        left = nodes[:, 0] == 0.0
        for k, p in enumerate(e["y"]):
            if p == 2.0:
                got.append(float(t[[i for i in lower if left[i]][0]] if k == 3
                                 else t[[i for i in upper if left[i]][0]]))
            else:
                side = [i for i in range(len(y)) if left[i] and i not in (upper if p < 2.0
                                                                          else lower)]
                side = [i for i in side if (y[i] <= 2.0) == (p < 2.0)]
                order = sorted(side, key=lambda i: y[i])
                got.append(float(np.interp(p, y[order], t[order])))
        out["transitorio"] = got
        out["balance_relativo"] = abs(b["stored"] - _entered(b)) / abs(b["stored"])
        return out
    h = {"conductancia": c["conductancia"], "perfecto": 0.0, "sin_junta": 1e300}[insulation]
    want, q = ref.series(y, c["abajo"], c["arriba"], c["junta_en_y"], c["k_inferior"],
                         c["alto"] - c["junta_en_y"], c["k_superior"], h)
    if insulation != "sin_junta":
        want[upper] = c["arriba"] - q * (c["alto"] - c["junta_en_y"]) / c["k_superior"]
    out["error"] = float(np.max(np.abs(t - want)))
    # the heat flux of every element, -k dT/dy: down the column, q (W/m2)
    flux = np.asarray(data["flux"])[:, 1]
    out["q"] = float(q)
    out["error_flujo"] = float(np.max(np.abs(-flux[np.isfinite(flux)] - q)))
    out["balance_relativo"] = abs(_entered(b)) / max(abs(q), 1.0)
    return out


def measure_091(stability: str) -> dict:
    r, m = results(bm.column091(stability))
    nodes = np.asarray(m.mesh.nodes)
    data = r.thermal(0)
    t = np.asarray(data["temperature"])[:len(nodes)]
    top = nodes[:, 1] == 10.0
    b = data["notes"]["balance"]
    return {"convergio": bool(data["notes"]["converged"]), "Ts": t[top],
            "G": float(b["surface"]), "balance": abs(b["surface"] + b["fixed"]),
            "pasadas": int(data["notes"]["iterations"]),
            "notas": data["notes"]["surface_balance"]}


if __name__ == "__main__":
    write_files()
