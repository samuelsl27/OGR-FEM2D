# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
What each version of the ``.ogrfem2d`` format adds, taken back off, for the
tests that read a file of an earlier version (not a test file: the runner
only collects test_*.py).

Version 4 (spec 009, D15) adds ``ssr`` and ``ssr_areas`` at the top, ``ssr``
to every material and ``cpu_percent`` to ``solver``; a file of version 3 is
one written now without them. Version 5 (spec 010, D3) adds
``water_surfaces`` and ``water`` at the top and ``water`` to every material;
a file of version 4 is one written now without them.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json

from ogr_fem2d.model import ogr_file

NEWLINE = chr(10)


def as_version_4(d: dict) -> dict:
    """The content ``d`` of a file of version 5 (parsed), as version 4
    wrote it: the same dict, changed."""
    d.pop("water_surfaces")
    d.pop("water")
    for x in d["materials"]:
        x.pop("water")
    d["format_version"] = 4
    return d


def lines_as_version_4(lines: list[str]) -> list[str]:
    """The lines of a file of version 5 as version 4 wrote them for the same
    model: the file is written by the same writer (``ogr_file._dump``), so
    taking the keys off the parsed content and writing it again gives its
    lines."""
    d = as_version_4(json.loads(NEWLINE.join(lines)))
    return (ogr_file._dump(d, "") + NEWLINE).splitlines()


def as_version_3(d: dict) -> dict:
    """The content ``d`` of a file of version 5 or 4 (parsed), as version 3
    wrote it: the same dict, changed."""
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
    """The lines of a file of version 5 or 4 without what versions 4 and 5
    add, and with its number: the lines version 3 wrote for the same model."""
    if '  "format_version": 5,' in lines:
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
