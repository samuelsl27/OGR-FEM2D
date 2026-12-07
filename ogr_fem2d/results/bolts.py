# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The forces of the bolts in a stage, as the user reads them (spec 014, D3,
D6, D13): per bolt, PER BOLT (the engine's per metre times its spacing,
``conventions.user_bolt``), TENSION POSITIVE. One row per bar along the
bolt from its head: s at its start and at its end, N, the axial stress
N / A when the area is known, whether it is at its limit, whether it is
marked (broken) and whether it was a constant force; the points of its
interface (s, tau, delta, whether it slips); and the displacement along
the bolt of each point. What the results file keeps (``Results.bolts``,
``bolt_stage``).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from ..model import conventions as cv


@dataclass(frozen=True)
class BoltBar:
    bolt: int
    bar: int                            # its place along the bolt, from 0
    s_start: float                      # m from the head
    s_end: float
    n: float                            # per bolt, tension positive
    at_limit: bool
    marked: bool
    constant: bool


@dataclass(frozen=True)
class BoltTable:
    """A bolt in a stage: its head and tail, its spacing, its bars, its
    interface points (s, tau per bolt, delta, slips) and its points (s, the
    displacement along it)."""
    bolt: int
    head: tuple[float, float]
    tail: tuple[float, float]
    spacing: float
    bars: tuple[BoltBar, ...]
    interface: tuple[tuple[float, float, float, bool], ...]
    points: tuple[tuple[float, float], ...]


def tables(r, k: int) -> list[BoltTable]:
    """The installed bolts of stage ``k`` of the results ``r`` (empty
    without bolts, or with none installed in it)."""
    geo = r.bolts()
    if geo is None:
        return []
    data = r.bolt_stage(k)
    if not data:
        return []
    out = []
    for j, f in enumerate(data["bolt_forces"]):
        if f is None:
            continue
        hx, hy, tx, ty, s = (float(v) for v in geo[j])
        bars = tuple(BoltBar(j, i, b[0], b[1], float(cv.user_bolt(b[2], s)), b[3], b[4], b[5])
                     for i, b in enumerate(f.bars))
        inter = tuple((p[0], float(cv.user_bolt(p[1], s)), p[2], p[3]) for p in f.interface)
        out.append(BoltTable(j, (hx, hy), (tx, ty), s, bars, inter, f.points))
    return out


def extremes(found: list[BoltTable]) -> dict[int, dict]:
    """Per bolt, the largest N, how many bars are at their limit, and how
    many points of its interface slip."""
    out = {}
    for t in found:
        out[t.bolt] = {"N": max((b.n for b in t.bars), default=0.0),
                       "limit": sum(1 for b in t.bars if b.at_limit), "bars": len(t.bars),
                       "slipping": sum(1 for p in t.interface if p[3]),
                       "points": len(t.interface)}
    return out


def as_dict(t: BoltTable) -> dict:
    return {"bolt": t.bolt, "head": list(t.head), "tail": list(t.tail), "spacing": t.spacing,
            "bars": [{"bar": b.bar, "s_start": b.s_start, "s_end": b.s_end, "N": b.n,
                      "at_limit": b.at_limit, "marked": b.marked, "constant_force": b.constant}
                     for b in t.bars],
            "interface": [{"s": p[0], "tau": p[1], "delta": p[2], "slipping": p[3]}
                          for p in t.interface],
            "points": [{"s": p[0], "u": p[1]} for p in t.points]}
