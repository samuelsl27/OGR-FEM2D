# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The supports in a table, as they are exported, and a point of one followed
stage by stage (spec 016, D12; RF-6, RF-7).

* ``table(r, kind, k)``: the rows of the liners, the bolts, the joints or
  the links of stage ``k``, flat, with the numbers the window draws (the
  conventions of results/liners.py, bolts.py, joints.py and links.py) and,
  where an element of a support has no value in the stage, its row with
  the cells empty and the REASON (not installed; excavated), never a huge
  number (the program of reference writes 1.79769e+308, D07).
* ``to_csv``: the table as CSV with a heading as the queries' (results/
  table.py): the program and its version, the kind, the stage, the units,
  the convention and the model's fingerprint.
* ``evolution(r, kind, owner, s, quantity)``: that quantity at the point of
  a support nearest to the distance ``s`` along it, in every stage (none,
  with its reason, where it has no value).

Author: Samuel Sáez López
"""
from __future__ import annotations

import csv
import io
import math

from . import bolts as rb
from . import joints as rj
from . import liners as rl
from . import links as rk

KINDS = ("liners", "bolts", "joints", "links")
NOT_INSTALLED, EXCAVATED = "not installed", "excavated"

COLUMNS = {
    "liners": ("owner", "beam", "x0", "y0", "x1", "y1", "s_start", "s_end", "N_start",
               "V_start", "M_start", "N_end", "V_end", "M_end", "yielded", "reason"),
    "bolts": ("owner", "bar", "s_start", "s_end", "N", "at_limit", "marked", "constant", "reason"),
    "joints": ("owner", "s", "x", "y", "sigma_n", "tau", "d_n", "d_s", "plastic_slip", "state",
               "residual", "pressure", "reason"),
    "links": ("owner", "link", "x0", "y0", "x1", "y1", "s_start", "s_end", "N", "strain",
              "state", "residual", "reason"),
}
UNITS = {
    "liners": "N and V kN/m, M kN m/m, distances m",
    "bolts": "N kN per bolt, distances m",
    "joints": "sigma_n, tau and the pressure of the water kPa, d_n, d_s and distances m",
    "links": "N kN/m (per metre out of the plane), strain -, distances m",
}
CONVENTIONS = {
    "liners": "N compression positive; M positive pulls the face on the right of the liner's "
              "direction; V = dM/ds; at a node between two beams N and V on the bisector",
    "bolts": "per bolt, tension positive",
    "joints": "sigma_n compression positive; tau positive when the plus face (on the left) "
              "slides towards its end; d_n positive opening",
    "links": "N tension positive",
}


def _liners(r, k: int) -> list[dict]:
    geo = r.beams()
    if geo is None:
        return []
    nodes, owner = geo
    data = r.beam_stage(k)
    xy = r.mesh().nodes
    got = {(row.liner, row.beam): row for row in rl.rows(r, k)}
    out, count = [], {}
    for j in range(len(nodes)):
        o = int(owner[j])
        place = count.get(o, 0)
        count[o] = place + 1
        row = got.get((o, place))
        if row is not None:
            out.append({"owner": o, "beam": place, "x0": row.start[0], "y0": row.start[1],
                        "x1": row.end[0], "y1": row.end[1], "s_start": row.s_start,
                        "s_end": row.s_end, "N_start": row.n_start, "V_start": row.v_start,
                        "M_start": row.m_start, "N_end": row.n_end, "V_end": row.v_end,
                        "M_end": row.m_end, "yielded": row.yielded, "reason": ""})
            continue
        pts = [tuple(float(c) for c in xy[n]) for n in nodes[j] if n >= 0]
        out.append({"owner": o, "beam": place, "x0": pts[0][0], "y0": pts[0][1],
                    "x1": pts[-1][0], "y1": pts[-1][1], "reason": NOT_INSTALLED})
    return out if data or out else []


def _bolts(r, k: int) -> list[dict]:
    geo = r.bolts()
    if geo is None:
        return []
    data = r.bolt_stage(k)
    found = {t.bolt: t for t in rb.tables(r, k)}
    out = []
    for b in range(len(geo)):
        t = found.get(b)
        if t is None:
            out.append({"owner": b, "reason": NOT_INSTALLED})
            continue
        for i, bar in enumerate(t.bars):
            out.append({"owner": b, "bar": i, "s_start": bar.s_start, "s_end": bar.s_end,
                        "N": bar.n, "at_limit": bar.at_limit, "marked": bar.marked,
                        "constant": bar.constant, "reason": ""})
    return out if data or out else []


def _joints(r, k: int) -> list[dict]:
    geo = r.joints()
    if geo is None:
        return []
    data = r.joint_stage(k)
    out = []
    for t in rj.tables(r, k):
        for p in t.points:
            out.append({"owner": t.joint, "s": p.s, "x": p.x, "y": p.y, "sigma_n": p.sigma_n,
                        "tau": p.tau, "d_n": p.d_n, "d_s": p.d_s, "plastic_slip": p.plastic_slip,
                        "state": p.state, "residual": p.marked, "pressure": p.pressure,
                        "reason": ""})
    if data:
        # the joint elements with no value in the stage, by their corners
        for e, row in enumerate(geo):
            if data["joint_values"][e] is not None:
                continue
            why = NOT_INSTALLED if not data["joints_active"][e] else EXCAVATED
            for x, y in ((float(row[2]), float(row[3])), (float(row[4]), float(row[5]))):
                out.append({"owner": int(row[0]), "x": x, "y": y, "reason": why})
    return out


def _links(r, k: int) -> list[dict]:
    geo = r.links()
    if geo is None:
        return []
    data = r.link_stage(k)
    got = {(row.owner, row.link): row for row in rk.rows(r, k)}
    out, count = [], {}
    for j, g in enumerate(geo):
        o = int(g[0])
        place = count.get(o, 0)
        count[o] = place + 1
        row = got.get((o, place))
        base = {"owner": o, "link": place, "x0": float(g[1]), "y0": float(g[2]),
                "x1": float(g[3]), "y1": float(g[4])}
        if row is None:
            out.append({**base, "reason": NOT_INSTALLED})
        else:
            out.append({**base, "s_start": row.s_start, "s_end": row.s_end, "N": row.force,
                        "strain": row.strain, "state": row.state, "residual": row.marked,
                        "reason": ""})
    return out if data or out else []


_TABLES = {"liners": _liners, "bolts": _bolts, "joints": _joints, "links": _links}


def table(r, kind: str, k: int, owner: int | None = None) -> list[dict]:
    if kind not in KINDS:
        raise ValueError(f"the kind of support is one of {KINDS}")
    rows = _TABLES[kind](r, k)
    return rows if owner is None else [row for row in rows if row["owner"] == owner]


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(v) if math.isfinite(v) else ""
    return str(v)


def to_csv(rows: list[dict], kind: str, stage: str, version: str, fingerprint: str = "") -> str:
    out = io.StringIO()
    for line in (f"OGR FEM2D {version}", f"supports: {kind}", f"stage: {stage}",
                 f"units: {UNITS[kind]}", f"convention: {CONVENTIONS[kind]}",
                 "no value: the cells empty and the reason (not installed, excavated)",
                 f"model_fingerprint: {fingerprint}"):
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS[kind])
    for row in rows:
        w.writerow([_cell(row.get(c)) for c in COLUMNS[kind]])
    return out.getvalue()


def _distance(kind: str, row: dict) -> float | None:
    if kind == "joints":
        return row.get("s")
    if row.get("s_start") is None:
        return None
    return 0.5 * (row["s_start"] + row["s_end"])


def evolution(r, kind: str, owner: int, s: float, quantity: str) -> list[dict]:
    """``quantity`` (a column of the kind's table) at the point of support
    ``owner`` nearest to ``s`` along it, in every stage: {stage, value,
    reason}."""
    if quantity not in COLUMNS.get(kind, ()):
        raise ValueError(f"{quantity!r} is not a column of the {kind} ({COLUMNS.get(kind)})")
    out = []
    for k in range(r.n_stages):
        sid = r.stage_info(k)["id"]
        rows = [row for row in table(r, kind, k, owner) if _distance(kind, row) is not None]
        if not rows:
            out.append({"stage": sid, "value": None, "reason": NOT_INSTALLED})
            continue
        best = min(rows, key=lambda row: abs(_distance(kind, row) - s))
        out.append({"stage": sid, "value": best.get(quantity), "s": _distance(kind, best),
                    "reason": ""})
    return out
