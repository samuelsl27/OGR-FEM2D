# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The axial links in a stage, as the user reads them (spec 016, D6, D8): per
owner (a geosynthetic liner, the geosynthetic of an interface, the tip of a
pile; model/liners.owner_name), its links in order along it, each with its
ends, their distance along the line, N (TENSION POSITIVE, per metre out of
the plane, as the engine gives it), the strain, its state (elastic, slack,
at its limit) and whether it is on its residual. What is not installed is
not there. What the results file keeps (``Results.links``, ``link_stage``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: the states of a link, by the engine's mode
STATES = {0: "elastic", 1: "slack", 2: "at_limit"}


@dataclass(frozen=True)
class LinkRow:
    owner: int
    link: int                           # its place along its owner, from 0
    start: tuple[float, float]
    end: tuple[float, float]
    s_start: float
    s_end: float
    force: float                        # N, tension positive, per metre
    strain: float
    state: str
    marked: bool


def rows(r, k: int) -> list[LinkRow]:
    """The rows of stage ``k`` of the results ``r`` (empty without links)."""
    geo = r.links()
    if geo is None:
        return []
    data = r.link_stage(k)
    if not data:
        return []
    out = []
    along: dict[int, tuple[int, float]] = {}
    for j, row in enumerate(geo):
        owner = int(row[0])
        a, b = (float(row[1]), float(row[2])), (float(row[3]), float(row[4]))
        count, s0 = along.get(owner, (0, 0.0))
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        along[owner] = (count + 1, s0 + length)
        v = data["link_values"][j]
        if v is None:
            continue
        out.append(LinkRow(owner, count, a, b, s0, s0 + length, float(v[0]), float(v[1]),
                           STATES.get(int(v[3]), "elastic"), bool(v[4])))
    return out


def extremes(table: list[LinkRow]) -> dict[int, dict]:
    """Per owner, the largest N, the smallest, and how many links are slack
    or at their limit."""
    out: dict[int, dict] = {}
    for row in table:
        e = out.setdefault(row.owner, {"N_max": row.force, "N_min": row.force, "slack": 0,
                                       "at_limit": 0, "links": 0})
        e["N_max"], e["N_min"] = max(e["N_max"], row.force), min(e["N_min"], row.force)
        e["slack"] += int(row.state == "slack")
        e["at_limit"] += int(row.state == "at_limit")
        e["links"] += 1
    return out


def as_dict(row: LinkRow) -> dict:
    return {"owner": row.owner, "link": row.link, "start": list(row.start), "end": list(row.end),
            "s_start": row.s_start, "s_end": row.s_end, "N": row.force, "strain": row.strain,
            "state": row.state, "residual": row.marked}
