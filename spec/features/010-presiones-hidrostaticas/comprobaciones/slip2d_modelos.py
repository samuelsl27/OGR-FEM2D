# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The models of OGR Slip2D for the comparisons of spec 010 without a
criterion («F_slip2d» of case 022, and SLP-14), written from the
``modelo.ogr`` of Slip2D's validation case 005 (its search settings: a
circular grid search, 30 slices), changing what the case changes. Case 023
is case 005 itself.

    python slip2d_modelos.py <slip2d-clean-copy> <out-folder>

Then, in the clean copy (``git archive HEAD`` of OGR Slip2D), with its own
environment and PYTHONPATH at the copy:

    python -m ogr_cli compute <out>/modelo022a.ogr --method spencer --output <file>

Measured on 2026-12-06 with OGR Slip2D 0.1.547 (bc56180): 022 a, Bishop 1.6022 and
Spencer 1.5989; 022 b, 1.6022 and 1.5970 (the critical centre (14, 31.28),
radius 27.11 m, inside the grid); SLP-14, Bishop 1.0025 and Spencer 1.0170
(centre (71.2, 97.6), radius 87.58 m); case 005, Bishop 1.1200 and Spencer
1.1191.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

FT, PSF, PCF = 0.3048, 0.047880258980335835, 0.15708746384624617


def _template(copy: Path) -> dict:
    path = copy / "validacion" / "casos" / "005-arai-tagyo-1985-ej3" / "modelo.ogr"
    return json.loads(path.read_text(encoding="utf-8"))


def submerged(copy: Path, out: Path) -> None:
    """Case 022, both variants: the slope of Duncan, Wright and Brandon
    (2014), fig. 6.28, with the foundation and platforms of the case."""
    d = _template(copy)
    ext, wt = d["boundaries"]
    ext["polyline"]["vertices"] = [[x * FT, y * FT] for x, y in (
        (0, 0), (140, 0), (140, 45), (105, 45), (30, 15), (0, 15))]
    mat = d["materials"][0]
    mat["strength"]["params"] = {"cohesion": 100 * PSF, "friction_angle": 20.0}
    mat["unit_weight"] = mat["sat_unit_weight"] = 128 * PCF
    mat.update(use_sat_unit_weight=False, water_surface_id=wt["id"], name="suelo")
    d["settings"]["groundwater"]["pore_fluid_unit_weight"] = 62.4 * PCF
    d["settings"]["methods"]["enabled_methods"] = ["bishop_simplified", "spencer"]
    d["settings"]["search"].update(grid_x_min=0.0, grid_x_max=50.0, grid_y_min=14.0,
                                   grid_y_max=50.0)
    for v, level_ft in (("a", 75.0), ("b", 105.0)):
        wt["polyline"]["vertices"] = [[0.0, level_ft * FT], [140 * FT, level_ft * FT]]
        d["name"] = f"Talud sumergido (Duncan, Wright y Brandon 2014), variante {v}"
        d["id"] = str(uuid.uuid4())
        (out / f"modelo022{v}.ogr").write_text(json.dumps(d, indent=2), encoding="utf-8")


def slp14(copy: Path, out: Path) -> None:
    """SLP-14: the 2:1 slope of Spencer (1969) with Ru = 0.5."""
    d = _template(copy)
    ext, _wt = d["boundaries"]
    d["boundaries"] = [ext]
    ext["polyline"]["vertices"] = [[0, 0], [80, 0], [80, 10], [70, 10], [10, 40], [0, 40]]
    mat = d["materials"][0]
    mat["strength"]["params"] = {"cohesion": 10.8, "friction_angle": 40.0}
    mat["unit_weight"] = mat["sat_unit_weight"] = 18.0
    mat.update(pore_pressure="ru", ru=0.5, water_surface_id=None, name="suelo")
    d["settings"]["groundwater"]["method"] = "ru"
    d["settings"]["units"]["failure_direction"] = "L2R"
    d["settings"]["methods"]["enabled_methods"] = ["bishop_simplified", "spencer"]
    d["settings"]["search"].update(grid_x_min=20.0, grid_x_max=100.0, grid_y_min=40.0,
                                   grid_y_max=130.0)
    d["name"] = "VER-SLP-14, Ru = 0.5"
    d["id"] = str(uuid.uuid4())
    (out / "slp14.ogr").write_text(json.dumps(d, indent=2), encoding="utf-8")


if __name__ == "__main__":
    copy, out = Path(sys.argv[1]), Path(sys.argv[2])
    submerged(copy, out)
    slp14(copy, out)
