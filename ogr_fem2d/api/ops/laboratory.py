# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The laboratory test of a material of the project (spec 022, D12-D16;
``model/laboratory.py``): run it at a point, in the specimen or both, and
have its steps back, and as a CSV table if asked. The test is not kept in
the project.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from ogr_core.api import InvalidArgument
from ogr_core.api.coerce import coerce_value

from ...engine import laboratory as elab
from ...model import joint_shear as sh
from ...model import laboratory as lab
from ..registry import OPERATIONS


def _legs(value, analysis: str, sigma0: float) -> tuple:
    if not isinstance(value, list) or not value:
        raise InvalidArgument("legs: a list of at least one leg")
    out = []
    for k, g in enumerate(value):
        if not isinstance(g, dict):
            raise InvalidArgument(f"legs[{k}]: an object")
        steps = coerce_value(g.get("steps", 10), int, f"legs[{k}].steps")
        try:
            if "preset" in g:
                out.append(lab.preset(coerce_value(g["preset"], str, f"legs[{k}].preset"),
                                      analysis, sigma0,
                                      coerce_value(g.get("target"), float, f"legs[{k}].target"),
                                      steps))
                continue
            out.append(lab.LabLeg(
                coerce_value(g.get("lateral"), str, f"legs[{k}].lateral"),
                coerce_value(g.get("lateral_value"), float, f"legs[{k}].lateral_value"),
                coerce_value(g.get("axial"), str, f"legs[{k}].axial"),
                coerce_value(g.get("axial_value"), float, f"legs[{k}].axial_value"), steps))
        except elab.LabError as err:
            raise InvalidArgument(f"legs[{k}]: {err}") from None
    return tuple(out)


@OPERATIONS.operation("laboratory_run", toolset="model")
def laboratory_run(ws, material: str, legs: list, project_id: Optional[str] = None,
                   analysis: str = "axisymmetric", sigma0: float = 100.0,
                   level: str = "both", element: str = "T6", path: Optional[str] = None,
                   overwrite: bool = False, shear: str = "held") -> dict:
    """A laboratory test of a homogeneous state on ``material`` (spec 022):
    ``analysis`` axisymmetric (the triaxial specimen, sigma_theta = sigma_r)
    or plane_strain (eps_z = 0); ``sigma0`` the initial isotropic stress
    (kPa, compression positive); ``legs`` a list of {"lateral": "stress" or
    "strain", "lateral_value", "axial", "axial_value", "steps"}, TOTAL
    targets (kPa compression positive, strains shortening positive), or of
    {"preset": triaxial_compression, triaxial_extension, constant_volume,
    oedometer, uniaxial or pq, "target", "steps"} (the axial strain, the
    axial stress of the oedometer or q of pq at p = sigma0); ``level``
    point, element or both; ``element`` T3, T6, Q4 or Q8 (a 2 x 2 mesh) of
    the specimen. The answer: the quantities of every step of each level
    (p, q, the deviator sigma_a - sigma_r, eps_v, eps_q, sigma1/sigma3...)
    and, with both levels, their largest relative difference and whether
    the bench is good (<= 1e-8). ``path``: the steps also as a CSV table,
    in the units the model shows. ``shear`` (spec 025, D17): held (gamma =
    0, by default) or free (tau = 0 with gamma free, in plane strain with the
    lateral direction by stress: the test of a law that couples the shear,
    the inclined planes of a jointed rock); ``gamma``, the shear strain of
    every step."""
    analysis = coerce_value(analysis, str, "analysis")
    sigma0 = coerce_value(sigma0, float, "sigma0")
    test = lab.LabTest(coerce_value(material, str, "material"), analysis, sigma0,
                       _legs(legs, analysis, sigma0), coerce_value(level, str, "level"),
                       coerce_value(element, str, "element"), coerce_value(shear, str, "shear"))
    with ws.reading(ws.get(project_id).id, "laboratory") as held:
        model = held.model
    try:
        result = lab.run(model, test)
    except elab.LabError as err:
        raise InvalidArgument(str(err)) from None
    out = {"identity": result.identity, "good": result.good,
           "columns": list(lab.COLUMNS),
           "point": None if result.point is None else list(result.point),
           "element": None if result.element is None else list(result.element),
           "units": "kPa, compression positive; strains shortening positive"}
    if path is not None:
        target = ws.resolve_path(path, for_write=True,
                                 overwrite=coerce_value(overwrite, bool, "overwrite"),
                                 suffix=".csv")
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write(lab.to_csv(result, model.units))
        out["path"] = str(target)
    return out


@OPERATIONS.operation("joint_shear_run", toolset="model")
def joint_shear_run(ws, property: str, sigma0: float, legs: list,
                    project_id: Optional[str] = None, level: str = "both", element: str = "T6",
                    path: Optional[str] = None, overwrite: bool = False) -> dict:
    """The direct shear of a joint property (spec 042, D18): it is first
    loaded to the normal stress ``sigma0`` (kPa, compression positive) with
    no shear; then ``legs``, a list of {"normal": "stress" or "opening",
    "normal_value", "shear", "steps"}: the total of the normal stress (kPa)
    or of the opening d_n (m, positive when it opens: constant volume), and
    of the slide d_s (m). ``level`` point (the law alone), element (two
    blocks with the joint between them) or both; ``element`` T3 or T6. The
    answer: sigma_n, tau, d_n, d_s, the plastic slip, the state (elastic,
    slipping, open) and whether it is on its residual, step by step, and with
    both levels their largest relative difference and whether the bench is
    good (<= 1e-8). ``path``: also as a CSV table in the model's units."""
    if not isinstance(legs, list) or not legs:
        raise InvalidArgument("legs: a list of at least one leg")
    got = []
    for k, g in enumerate(legs):
        if not isinstance(g, dict):
            raise InvalidArgument(f"legs[{k}]: an object")
        got.append(sh.ShearLeg(
            coerce_value(g.get("normal", "stress"), str, f"legs[{k}].normal"),
            coerce_value(g.get("normal_value"), float, f"legs[{k}].normal_value"),
            coerce_value(g.get("shear"), float, f"legs[{k}].shear"),
            coerce_value(g.get("steps", 20), int, f"legs[{k}].steps")))
    test = sh.ShearTest(coerce_value(property, str, "property"),
                        coerce_value(sigma0, float, "sigma0"), tuple(got),
                        coerce_value(level, str, "level"), coerce_value(element, str, "element"))
    with ws.reading(ws.get(project_id).id, "laboratory") as held:
        model = held.model
    try:
        result = sh.run(model, test)
    except elab.LabError as err:
        raise InvalidArgument(str(err)) from None
    out = {"identity": result.identity, "good": result.good, "columns": list(sh.COLUMNS),
           "point": None if result.point is None else list(result.point),
           "element": None if result.element is None else list(result.element),
           "units": "kPa and m; sigma_n compression positive, d_n positive opening"}
    if path is not None:
        target = ws.resolve_path(path, for_write=True,
                                 overwrite=coerce_value(overwrite, bool, "overwrite"),
                                 suffix=".csv")
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write(sh.to_csv(result, model.units))
        out["path"] = str(target)
    return out
