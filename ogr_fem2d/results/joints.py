# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The joints in a stage, as the user reads them (spec 015, D8): per joint of
the model, its pairs of nodes along it from its first vertex, each with its
distance along the joint, its place, sigma_n COMPRESSION POSITIVE (the
geotechnical custom, ``conventions.user_joint_normal``), tau (positive when
its plus face, on its left, slides towards its end), the jumps d_n
(positive when it opens) and d_s, the plastic slip, its state (elastic,
slipping, open) and whether it is on its residual. A pair at the end of two
joint elements is given once. What is not in the stage (excavated, not
installed) is not there: "no data", never a huge number (the program of
reference writes 1.79769e+308, D07). What the results file keeps
(``Results.joints``, ``joint_stage``).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..model import conventions as cv

#: the states of a pair, by the engine's mode
STATES = {0: "elastic", 1: "slipping", 2: "open"}


@dataclass(frozen=True)
class JointPoint:
    s: float                            # m along the joint from its first vertex
    x: float
    y: float
    sigma_n: float                      # compression positive
    tau: float
    d_n: float                          # positive opening
    d_s: float
    plastic_slip: float
    state: str
    marked: bool
    #: the pressure of the water inside the joint there (spec 040, D37), or
    #: None: no water, or a file of before v0.0.207
    pressure: float | None = None


@dataclass(frozen=True)
class JointTable:
    """A joint of the model in a stage: its pairs in order along it."""
    joint: int
    points: tuple[JointPoint, ...]


def tables(r, k: int) -> list[JointTable]:
    """The joints of stage ``k`` of the results ``r`` with some element in
    the stage (empty without joints)."""
    geo = r.joints()
    if geo is None:
        return []
    data = r.joint_stage(k)
    if not data:
        return []
    water = r.joint_pressure(k)
    by_joint: dict[int, list] = {}
    for e, row in enumerate(geo):
        by_joint.setdefault(int(row[0]), []).append((int(row[1]), e, row))
    out = []
    for joint in sorted(by_joint):
        s0, seen, points = 0.0, set(), []
        for _piece, e, row in sorted(by_joint[joint], key=lambda x: x[0]):
            x0, y0, x1, y1, n = (float(v) for v in row[2:7])
            length = math.hypot(x1 - x0, y1 - y0)
            values = data["joint_values"][e]
            if values is not None:
                where = [(0.0, x0, y0), (length, x1, y1)]
                if int(n) == 3:
                    where.append((0.5 * length, 0.5 * (x0 + x1), 0.5 * (y0 + y1)))
                for k_pair, ((ds, x, y), v) in enumerate(zip(where, values)):
                    p = None if water is None else float(water[e][k_pair])
                    key = round(s0 + ds, 12)
                    if key in seen:
                        continue
                    seen.add(key)
                    points.append(JointPoint(s0 + ds, x, y, float(cv.user_joint_normal(v[0])),
                                             v[1], v[2], v[3], v[4], STATES.get(v[5], "elastic"),
                                             bool(v[6]),
                                             None if p is None or math.isnan(p) else p))
            s0 += length
        if points:
            out.append(JointTable(joint, tuple(sorted(points, key=lambda p: p.s))))
    return out


def extremes(found: list[JointTable]) -> dict[int, dict]:
    """Per joint, the largest sigma_n and |tau|, and how many pairs slip or
    are open."""
    return {t.joint: {"sigma_n": max(p.sigma_n for p in t.points),
                      "tau": max(abs(p.tau) for p in t.points),
                      "slipping": sum(1 for p in t.points if p.state == "slipping"),
                      "open": sum(1 for p in t.points if p.state == "open"),
                      "points": len(t.points)} for t in found}


def as_dict(t: JointTable) -> dict:
    return {"joint": t.joint,
            "points": [{"s": p.s, "x": p.x, "y": p.y, "sigma_n": p.sigma_n, "tau": p.tau,
                        "d_n": p.d_n, "d_s": p.d_s, "plastic_slip": p.plastic_slip,
                        "state": p.state, "residual": p.marked, "pressure": p.pressure}
                       for p in t.points]}
