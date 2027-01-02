# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What each version of the ``.ogrfem2d`` format adds, taken back off, for the
tests that read a file of an earlier version (not a test file: the runner
only collects test_*.py).

Version 4 (spec 009, D15) adds ``ssr`` and ``ssr_areas`` at the top, ``ssr``
to every material and ``cpu_percent`` to ``solver``; a file of version 3 is
one written now without them. Version 5 (spec 010, D3) adds
``water_surfaces`` and ``water`` at the top and ``water`` to every material;
a file of version 4 is one written now without them. Version 6 (spec 011,
H1) adds ``regularized``, ``regularized_kappa`` and
``regularized_relaxations`` to ``solver``; a file of version 5 is one
written now without them. Version 7 (spec 012, D10) adds ``materials`` and
``released`` to every assignment; a file of version 6 is one written now
without them. Version 8 (spec 013, D14) adds ``liner_properties`` and
``liners`` at the top; a file of version 7 is one written now without them.
Version 9 (spec 014, D14) adds ``bolt_properties`` and ``bolts``; version 10
(spec 015, D9) adds ``joint_properties``, ``joints`` and ``joint_networks``
at the top and ``joints`` and ``copies`` to the mesh; version 11 (spec 016,
D13) adds ``interfaces``, ``piles`` and ``infinite_pole`` at the top, the
numbers of a geosynthetic to every liner property, ``liners`` to the mesh
and ``liner`` and ``side`` to its joint elements. Version 12 (spec 017,
D11) adds ``flow_conditions``, ``flow`` and ``discharge_sections`` at the
top and ``hydraulic`` to every material. Version 13 (spec 018, D15) adds
``time`` to every stage, the retention and ``mv`` to every hydraulic
property, ``chi`` and ``chi_se`` to the water of every material, and the
transient to ``flow``. Version 14 (spec 019, D15) adds ``consolidation`` to
every stage, ``drainage``, ``porosity`` and ``fluid_bulk`` to the water of
every material, and ``theta`` to ``solver``. Version 15 (spec 020, D16) adds
``kh`` and ``kv`` to every stage, ``variations`` to every material and
``tension_cracks`` at the top. Version 16 (spec 021, D14) adds no key, nor do 17
(spec 022: the law ``anisotropic`` and its parameters) and 18 (spec 022, part F: the law
``duncan_chang``). Version 21 (spec 025, D24) adds ``ubiquitous`` at the top and
``families`` to every material (``without_21``), and 23 (spec 027, D17)
``statistics`` at the top (``without_23``), and 25 (spec 028, D25) ``dynamics`` at the top and
``dynamic`` in every stage (``without_25``), and 26 (spec 029, D24) ``thermal`` at the top
and in every material (``without_26``), and 27 (spec 030, D15) ``expansion`` in the thermal
property of every material and in every liner property (``without_27``), and 28 (spec 031, D18) ``xfem`` in every
joint and every joint network (``without_28``), and 29 (spec 037, D17) ``annotations`` at the
top (``without_29``), 30 (spec 037, D19) ``time_unit`` and ``permeability_unit`` at
the top (``without_30``), and 31 (spec 033, D17) ``freezing`` in the thermal property of
every material and the constants of the water and of the ice in the thermal settings
(``without_31``), 32 (spec 033, ampliación) ``quartz`` and ``surface`` in it (``without_32``),
and 33 (spec 034, D12) ``advection`` in the thermal settings (``without_33``), and 34
(spec 035, D24) ``static``, ``grids`` and ``climates`` in the thermal settings, the new keys
of a thermal condition, ``grid`` in the thermal property of every material and ``insulation``
and ``conductance`` in every joint property (``without_34``), and 35 (spec 038, D15)
``integration`` in the mesh settings (``without_35``), and 36 (spec 041, D13) ``surface`` in
the water of a crack, ``mv_source`` in every hydraulic property, ``initial_excess`` in every
stage, ``end_values`` in a thermal condition, ``content_source`` in ``freezing`` and
``initial_surface`` in the flow (``without_36``), and 37 (spec 042) ``growth`` in the segments
of a boundary (``without_37``).

Author: Samuel Sáez López
"""
from __future__ import annotations

import json

from ogr_fem2d.model import ogr_file

NEWLINE = chr(10)


#: what version 6 adds to ``solver``
SOLVER_6 = ("regularized", "regularized_kappa", "regularized_relaxations")


#: what version 11 adds to a liner property
GEOSYNTHETIC_11 = ("tensile_stiffness", "tensile_strength", "tensile_residual")


def without_37(d: dict) -> dict:
    """``d`` without what version 37 adds (spec 042)."""
    for b in d["boundaries"]:
        for s in b["segments"]:
            s.pop("growth", None)
    for x in d.get("joint_properties", ()):
        x.pop("max_closure", None)
    for c in d.get("conditions", ()):
        c.pop("kx", None)
        c.pop("ky", None)
    for x in d.get("materials", ()):
        for v in x.get("variations", ()):
            v.pop("table", None)
        for name in ("cc_g_ratio", "dc_dphi") + (
                ("tension",) if x.get("law") == "hoek_brown" else ()):
            x.get("parameters", {}).pop(name, None)
    return d


def without_36(d: dict) -> dict:
    """``d`` without what version 36 adds (spec 041, D13); and what came after."""
    without_37(d)
    for c in d.get("tension_cracks", ()):
        c.pop("surface", None)
    for s in d.get("stages", ()):
        s.pop("initial_excess", None)
    if isinstance(d.get("flow"), dict):
        d["flow"].pop("initial_surface", None)
    for x in d.get("materials", ()):
        if isinstance(x.get("hydraulic"), dict):
            x["hydraulic"].pop("mv_source", None)
        w = (x.get("thermal") or {}).get("freezing")
        if isinstance(w, dict):
            w.pop("content_source", None)
    if isinstance(d.get("thermal"), dict):
        for c in d["thermal"].get("conditions", ()):
            c.pop("end_values", None)
    return d


def without_35(d: dict) -> dict:
    """``d`` without what version 35 adds (spec 038, D15 and D29), and what
    came after."""
    without_36(d)
    d["mesh_settings"].pop("integration", None)
    for a in d.get("assignments", ()):
        a.pop("materials_under", None)
        a.pop("excavated_under", None)
    return d


def without_34(d: dict) -> dict:
    """``d`` without what version 34 adds (spec 035, D24), and what came
    after."""
    without_35(d)
    if isinstance(d.get("thermal"), dict):
        for k in tuple(ogr_file.THERMAL_34) + ("grids", "climates"):
            d["thermal"].pop(k, None)
        for c in d["thermal"].get("conditions", ()):
            for k in ogr_file.CONDITION_34:
                c.pop(k, None)
    for x in d.get("materials", ()):
        if isinstance(x.get("thermal"), dict):
            x["thermal"].pop("grid", None)
    for x in d.get("joint_properties", ()):
        x.pop("insulation", None)
        x.pop("conductance", None)
    return d


def without_33(d: dict) -> dict:
    """``d`` without what version 33 adds (spec 034, D12): ``advection`` in
    the thermal settings; and what came after."""
    without_34(d)
    if isinstance(d.get("thermal"), dict):
        for k in ogr_file.THERMAL_33:
            d["thermal"].pop(k, None)
    return d


def without_32(d: dict) -> dict:
    """``d`` without what version 32 adds (spec 033, ampliación, D29):
    ``quartz`` and ``surface`` in ``freezing``; and what came after."""
    without_33(d)
    for x in d.get("materials", ()):
        w = (x.get("thermal") or {}).get("freezing")
        if isinstance(w, dict):
            w.pop("quartz", None)
            w.pop("surface", None)
    return d


def without_31(d: dict) -> dict:
    """``d`` without what version 31 adds (spec 033, D17): ``freezing`` in the
    thermal property of every material, and the constants of the water and of
    the ice in the thermal settings; and what came after."""
    without_32(d)
    for x in d.get("materials", ()):
        if x.get("thermal") is not None:
            x["thermal"].pop("freezing", None)
    if isinstance(d.get("thermal"), dict):
        for k in ogr_file.THERMAL_CONSTANTS:
            d["thermal"].pop(k, None)
    return d


def without_30(d: dict) -> dict:
    """``d`` without what version 30 adds (spec 037, D19): ``time_unit`` and
    ``permeability_unit`` at the top; and what came after."""
    without_31(d)
    d.pop("time_unit", None)
    d.pop("permeability_unit", None)
    return d


def without_29(d: dict) -> dict:
    """``d`` without what version 29 adds (spec 037, D17): ``annotations`` at
    the top; and what came after."""
    without_30(d)
    d.pop("annotations", None)
    return d


def without_28(d: dict) -> dict:
    """``d`` without what version 28 adds (spec 031, D18): ``xfem`` in every
    joint and every joint network; and what came after."""
    without_29(d)
    for x in d.get("joints", ()):
        x.pop("xfem", None)
    for x in d.get("joint_networks", ()):
        x.pop("xfem", None)
    return d


def without_27(d: dict) -> dict:
    """``d`` without what version 27 adds (spec 030, D15): ``expansion`` in the
    thermal property of every material and in every liner property; and what
    came after."""
    without_28(d)
    for x in d["materials"]:
        if x.get("thermal") is not None:
            x["thermal"].pop("expansion", None)
    for x in d.get("liner_properties", ()):
        x.pop("expansion", None)
    return d


def without_26(d: dict) -> dict:
    """``d`` without what version 26 adds (spec 029, D24): ``thermal`` at the
    top and in every material; and what came after."""
    without_27(d)
    d.pop("thermal", None)
    for x in d["materials"]:
        x.pop("thermal", None)
    return d


def without_25(d: dict) -> dict:
    """``d`` without what version 25 adds (spec 028, D25): ``dynamics`` at the
    top and ``dynamic`` in every stage; and what came after."""
    without_26(d)
    d.pop("dynamics", None)
    for s in d["stages"]:
        s.pop("dynamic", None)
    return d


def without_23(d: dict) -> dict:
    """``d`` without what version 23 adds (spec 027, D17): ``statistics`` at
    the top; and what came after."""
    without_25(d)
    d.pop("statistics", None)
    return d


def without_21(d: dict) -> dict:
    """``d`` without what version 21 adds (spec 025, D24): ``ubiquitous`` at
    the top and ``families`` in every material; and what came after."""
    without_23(d)
    d.pop("ubiquitous", None)
    for x in d["materials"]:
        x.pop("families", None)
    return d


def as_version_15(d: dict) -> dict:
    """The content ``d`` of a file of version 16 to 21 (parsed), as version
    15 wrote it: the same keys (spec 021, D14) but those of 21."""
    without_21(d)
    d["format_version"] = 15
    return d


def as_version_14(d: dict) -> dict:
    """The content ``d`` of a file of version 16 or 15 (parsed), as version
    14 wrote it: the same dict, changed (spec 020, D16)."""
    without_21(d)
    for s in d["stages"]:
        s.pop("kh"), s.pop("kv")
    for x in d["materials"]:
        x.pop("variations")
    d.pop("tension_cracks")
    d["format_version"] = 14
    return d


def as_version_13(d: dict) -> dict:
    """The content ``d`` of a file of version 15 or 14 (parsed), as version
    13 wrote it: the same dict, changed (spec 019, D15)."""
    if d["format_version"] in (15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37):
        as_version_14(d)
    for s in d["stages"]:
        s.pop("consolidation")
    for x in d["materials"]:
        if x.get("water") is not None:
            for key in ogr_file.UNDRAINED_KEYS:
                x["water"].pop(key)
    d["solver"].pop("theta")
    d["format_version"] = 13
    return d


def as_version_12(d: dict) -> dict:
    """The content ``d`` of a file of version 14 or 13 (parsed), as version
    12 wrote it: the same dict, changed (spec 018, D15)."""
    if d["format_version"] >= 14:
        as_version_13(d)
    for s in d["stages"]:
        s.pop("time")
    for x in d["materials"]:
        if x.get("water") is not None:
            for key in ogr_file.CHI_KEYS:
                x["water"].pop(key)
        if x.get("hydraulic") is not None:
            for key in ogr_file.RETENTION_KEYS:
                x["hydraulic"].pop(key)
    for key in ogr_file.TRANSIENT_KEYS:
        d["flow"].pop(key, None)
    d["format_version"] = 12
    return d


def as_version_11(d: dict) -> dict:
    """The content ``d`` of a file of version 13 or 12 (parsed), as version
    11 wrote it: the same dict, changed (spec 017, D11)."""
    if d["format_version"] >= 13:
        as_version_12(d)
    for key in ("flow_conditions", "flow", "discharge_sections"):
        d.pop(key)
    for x in d["materials"]:
        x.pop("hydraulic")
    d["format_version"] = 11
    return d


def as_version_10(d: dict) -> dict:
    """The content ``d`` of a file of version 12 or 11 (parsed), as version
    10 wrote it: the same dict, changed (spec 016, D13)."""
    if d["format_version"] >= 12:
        as_version_11(d)
    for key in ("interfaces", "piles", "infinite_pole"):
        d.pop(key)
    for x in d["liner_properties"]:
        for key in GEOSYNTHETIC_11:
            x.pop(key)
    if d["mesh"] is not None:
        d["mesh"].pop("liners")
        for j in d["mesh"]["joints"]:
            j.pop("liner")
            j.pop("side")
    d["format_version"] = 10
    return d


def as_version_9(d: dict) -> dict:
    """The content ``d`` of a file of version 11 or 10 (parsed), as version 9
    wrote it: the same dict, changed (spec 015, D9)."""
    if d["format_version"] >= 11:
        as_version_10(d)
    for key in ("joint_properties", "joints", "joint_networks"):
        d.pop(key)
    if d["mesh"] is not None:
        d["mesh"].pop("joints")
        d["mesh"].pop("copies")
    d["format_version"] = 9
    return d


def as_version_8(d: dict) -> dict:
    """The content ``d`` of a file of version 10 or 9 (parsed), as version 8
    wrote it: the same dict, changed (spec 014, D14)."""
    if d["format_version"] >= 10:
        as_version_9(d)
    d.pop("bolt_properties")
    d.pop("bolts")
    d["format_version"] = 8
    return d


def as_version_7(d: dict) -> dict:
    """The content ``d`` of a file of version 9 or 8 (parsed), as version 7
    wrote it: the same dict, changed."""
    if d["format_version"] >= 9:
        as_version_8(d)
    d.pop("liner_properties")
    d.pop("liners")
    d["format_version"] = 7
    return d


def as_version_6(d: dict) -> dict:
    """The content ``d`` of a file of version 9, 8 or 7 (parsed), as version 6
    wrote it: the same dict, changed."""
    if d["format_version"] >= 8:
        as_version_7(d)
    for a in d["assignments"]:
        a.pop("materials")
        a.pop("released")
    d["format_version"] = 6
    return d


def as_version_5(d: dict) -> dict:
    """The content ``d`` of a file of version 7 or 6 (parsed), as version 5
    wrote it: the same dict, changed."""
    if d["format_version"] >= 7:
        as_version_6(d)
    for key in SOLVER_6:
        d["solver"].pop(key)
    d["format_version"] = 5
    return d


def lines_as_version_5(lines: list[str]) -> list[str]:
    """The lines of a file of version 6 as version 5 wrote them for the same
    model (the same writer, as lines_as_version_4)."""
    d = as_version_5(json.loads(NEWLINE.join(lines)))
    return (ogr_file._dump(d, "") + NEWLINE).splitlines()


def as_version_4(d: dict) -> dict:
    """The content ``d`` of a file of version 6 or 5 (parsed), as version 4
    wrote it: the same dict, changed."""
    if d["format_version"] >= 6:
        as_version_5(d)
    d.pop("water_surfaces")
    d.pop("water")
    for x in d["materials"]:
        x.pop("water")
    d["format_version"] = 4
    return d


def lines_as_version_4(lines: list[str]) -> list[str]:
    """The lines of a file of version 6 or 5 as version 4 wrote them for the
    same model: the file is written by the same writer (``ogr_file._dump``),
    so taking the keys off the parsed content and writing it again gives its
    lines."""
    d = as_version_4(json.loads(NEWLINE.join(lines)))
    return (ogr_file._dump(d, "") + NEWLINE).splitlines()


def as_version_3(d: dict) -> dict:
    """The content ``d`` of a file of version 6, 5 or 4 (parsed), as version
    3 wrote it: the same dict, changed."""
    if "water" in d:
        as_version_4(d)
    d.pop("ssr")
    d.pop("ssr_areas")
    for x in d["materials"]:
        x.pop("ssr")
    d["solver"].pop("cpu_percent")
    d["format_version"] = 3
    return d


def lines_as_version_3(lines: list[str]) -> list[str]:
    """The lines of a file of version 6, 5 or 4 without what versions 4 to 6
    add, and with its number: the lines version 3 wrote for the same model."""
    if any(f'  "format_version": {v},' in lines for v in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
                                                                    19, 20, 21, 22, 23, 24, 25,
                                                                    26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37)):
        lines = lines_as_version_4(lines)
    start = lines.index('  "ssr": {')
    end = lines.index("  },", start)
    lines = lines[:start] + lines[end + 1:]
    out = []
    for line in lines:
        if line in ('  "ssr_areas": [],', '    "cpu_percent": 50,') \
                or line.strip() in ('"ssr": true,', '"ssr": false,'):
            continue
        out.append(line.replace('"format_version": 4', '"format_version": 3'))
    return out
