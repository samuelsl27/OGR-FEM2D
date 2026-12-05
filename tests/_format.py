# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
What each version of the ``.ogrfem2d`` format adds, taken back off, for the
tests that read a file of an earlier version (not a test file: the runner
only collects test_*.py).

Version 4 (spec 009, D15) adds ``ssr`` and ``ssr_areas`` at the top, ``ssr``
to every material and ``cpu_percent`` to ``solver``; a file of version 3 is
one written now without them.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations


def as_version_3(d: dict) -> dict:
    """The content ``d`` of a file of version 4 (parsed), as version 3
    wrote it: the same dict, changed."""
    d.pop("ssr")
    d.pop("ssr_areas")
    for x in d["materials"]:
        x.pop("ssr")
    d["solver"].pop("cpu_percent")
    d["format_version"] = 3
    return d


def lines_as_version_3(lines: list[str]) -> list[str]:
    """The lines of a file of version 4 without what version 4 adds, and
    with its number: the lines version 3 wrote for the same model."""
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
