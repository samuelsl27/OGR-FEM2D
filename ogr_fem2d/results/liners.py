# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The forces of the liners in a stage, as the user reads them (spec 013,
D2, D13): one row per beam, along its liner from its start, with N
COMPRESSION POSITIVE (``conventions.user_axial``), M and V as the engine's
(M positive pulls the face on the right of the liner's direction, V =
dM/ds), whether a point of the beam yielded, and the N and M of every
component of its section at its points.

**At a node between two beams of a liner, N and V are read in the axes of
the bisector of the two** (``at_vertices``; decision of the owner of
2026-12-07, spec 013, D17): the force on the section there, f = N e - V n
in the axes (e, n) of each beam's end, is the same vector from both sides,
and its components on the mean tangent are those of the section of the
polygon at its vertex. In a straight liner nothing changes; on an arc of
chords the axes of each chord are half the angle off the arc, which made N
and V converge only with h (case 026). The engine keeps each beam's own
axes (``BeamForces.ends``). What the results file keeps
(``Results.beams``, ``beam_stage``), with the model for the names; the distance along a liner is the sum of the lengths of
its beams (``beam.length``: the chord of an Euler-Bernoulli beam, the arc of
a curved Timoshenko one).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..engine.reference import beam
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


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n)


def at_vertices(beams_xy, ends, closed: bool = False) -> list[tuple]:
    """The ends of the beams of one liner, in its order, with N and V at
    every node between two of them read in the axes of the bisector of
    their tangents there (the module's notes; D17): ``beams_xy`` the nodes
    of each beam, ``ends`` its (N, V, M, N, V, M) in its own axes;
    ``closed``, a ring (its last node is its first). M is a scalar and
    stays."""
    frames = [beam.end_frames(xy) for xy in beams_xy]
    out = [list(e) for e in ends]
    count = len(ends)

    def turn(nv, e, n, e2, n2):
        # the force on the section, f = N e - V n, on the axes (e2, n2)
        fx, fy = nv[0] * e[0] - nv[1] * n[0], nv[0] * e[1] - nv[1] * n[1]
        return fx * e2[0] + fy * e2[1], -(fx * n2[0] + fy * n2[1])
    for j in range(count):
        for side in (0, 1):
            k = j + (1 if side else -1)
            if not 0 <= k < count:
                if not closed:
                    continue
                k %= count
            (ea, _na), (eb, _nb) = frames[j]
            mine = eb if side else ea
            (oa, _ona), (ob, _onb) = frames[k]
            other = oa if side else ob
            t = _unit((mine[0] + other[0], mine[1] + other[1]))
            e, n = (frames[j][side][0], frames[j][side][1])
            i = 3 * side
            out[j][i], out[j][i + 1] = turn((out[j][i], out[j][i + 1]), e, n, t, (-t[1], t[0]))
    return [tuple(e) for e in out]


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
    pts_of = [[tuple(float(c) for c in xy[n]) for n in nodes[j] if n >= 0]
              for j in range(len(nodes))]
    # the ends of every installed beam, N and V at the vertices of its liner
    # in the bisector's axes (D17)
    turned: dict[int, tuple] = {}
    for owner in sorted(set(int(x) for x in liner)):
        mine = [j for j in range(len(nodes)) if int(liner[j]) == owner
                and data["beam_forces"][j] is not None]
        if not mine:
            continue
        ring = pts_of[mine[0]][0] == pts_of[mine[-1]][-1] and len(mine) > 2
        for j, e in zip(mine, at_vertices([pts_of[j] for j in mine],
                                          [data["beam_forces"][j].ends for j in mine], ring)):
            turned[j] = e
    for j, f in enumerate(data["beam_forces"]):
        owner = int(liner[j])
        count, s0 = along.get(owner, (0, 0.0))
        pts = pts_of[j]
        length = bm.length(pts)
        along[owner] = (count + 1, s0 + length)
        if f is None:
            continue
        n1, v1, m1, n2, v2, m2 = turned[j]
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

