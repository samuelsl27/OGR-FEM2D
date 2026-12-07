# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The forces of the liners in a stage, as the user reads them (spec 013,
D2, D13): one row per beam, along its liner from its start, with N
COMPRESSION POSITIVE (``conventions.user_axial``), M and V as the engine's
(M positive pulls the face on the right of the liner's direction, V =
dM/ds), whether a point of the beam yielded, and the N and M of every
component of its section at its points.

What the results file keeps (``Results.beams``, ``beam_stage``), with the
model for the names; the distance along a liner is the sum of the lengths of
its beams (``beam.length``: the chord of an Euler-Bernoulli beam, the arc of
a curved Timoshenko one).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from ..engine.reference import beam as bm
from ..model import conventions as cv


@dataclass(frozen=True)
class LinerRow:
    liner: int
    beam: int                           # its place along the liner, from 0
    start: tuple[float, float]
    end: tuple[float, float]
    s_start: float                      # the distance along the liner, m
    s_end: float
    n_start: float                      # compression positive
    v_start: float
    m_start: float
    n_end: float
    v_end: float
    m_end: float
    yielded: bool
    parts: tuple                        # per point, (N_i compression positive, M_i) per component


def rows(r, k: int) -> list[LinerRow]:
    """The rows of stage ``k`` of the results ``r`` (empty without liners,
    or with none installed in it)."""
    beams = r.beams()
    if beams is None:
        return []
    nodes, liner = beams
    data = r.beam_stage(k)
    if not data:
        return []
    xy = r.mesh().nodes
    out = []
    along: dict[int, tuple[int, float]] = {}
    for j, f in enumerate(data["beam_forces"]):
        owner = int(liner[j])
        count, s0 = along.get(owner, (0, 0.0))
        pts = [tuple(float(c) for c in xy[n]) for n in nodes[j] if n >= 0]
        length = bm.length(pts)
        along[owner] = (count + 1, s0 + length)
        if f is None:
            continue
        n1, v1, m1, n2, v2, m2 = f.ends
        un1, un2 = cv.user_axial([n1, n2])
        parts = tuple(tuple((float(cv.user_axial(a)), float(b)) for a, b in p) for p in f.parts)
        out.append(LinerRow(owner, count, pts[0], pts[-1], s0, s0 + length, float(un1), v1, m1,
                            float(un2), v2, m2, any(p[4] for p in f.points), parts))
    return out


def extremes(table: list[LinerRow]) -> dict[int, dict]:
    """Per liner, the largest |N|, |V| and |M| at the ends of its beams and
    how many beams yielded."""
    out: dict[int, dict] = {}
    for row in table:
        e = out.setdefault(row.liner, {"N": 0.0, "V": 0.0, "M": 0.0, "yielded": 0, "beams": 0})
        e["N"] = max(e["N"], abs(row.n_start), abs(row.n_end))
        e["V"] = max(e["V"], abs(row.v_start), abs(row.v_end))
        e["M"] = max(e["M"], abs(row.m_start), abs(row.m_end))
        e["yielded"] += int(row.yielded)
        e["beams"] += 1
    return out


def as_dict(row: LinerRow) -> dict:
    return {"liner": row.liner, "beam": row.beam, "start": list(row.start),
            "end": list(row.end), "s_start": row.s_start, "s_end": row.s_end,
            "N_start": row.n_start, "V_start": row.v_start, "M_start": row.m_start,
            "N_end": row.n_end, "V_end": row.v_end, "M_end": row.m_end,
            "yielded": row.yielded,
            "parts": [[list(c) for c in p] for p in row.parts]}

