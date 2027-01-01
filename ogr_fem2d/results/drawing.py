# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A field of the results ready to be drawn: triangles, their values, and the
range of the legend (spec 006, RF-5, D11), without Qt.

``field(view, quantity, level)`` subdivides every active element into
triangles and gives each new vertex its position and its value through the
element's own shape functions (Zienkiewicz and Taylor 2000, Eq. 14.27, as
the queries of spec 005):

* the subdivision is regular in the area coordinates: ``2**level`` parts
  per side, ``4**level`` triangles per element (``level`` 2 by default:
  16); in a quadrilateral (spec 021), in (xi, eta), 2 x ``4**level``
  triangles. The positions go through the isoparametric map, so a curved
  side of a T6 or a Q8 is drawn curved, on its arc;
* the values of a stress or a strain are those recovered at the nodes, per
  material (spec 005, D5), interpolated with the shape functions; those of
  a displacement, the finite-element field. At the nodes the value drawn is
  the recovered one; a field that the element holds exactly (linear in a
  T3, quadratic in a T6) is drawn exactly at every vertex;
* every element has its own vertices: the picture is continuous inside a
  material and keeps the jump at a contact between two (spec 005, D9);
* ``absolute`` draws the absolute value (spec 005, what it leaves to 006);
* ``deform`` (spec 037, D12) draws the field on the deformed shape: the
  positions go through the same map from the displaced nodes, x + f u, so
  each node of an element is drawn at its own x + f u (identity) and the
  copies of a node at a joint, each with its own displacement, open as the
  joint does. An element an XFEM joint cuts is not one shape: given its
  parts (``cuts``, the engine's; spec 040, D38), each is drawn on its side
  of the joint with its own nodes, x + f sum N_i u_i, and the two faces of
  the joint are apart f times its jump; without them it is drawn whole,
  with its own nodes, and the joint does not open;
* the field of the difference with a reference stage (spec 037, D14) is
  this same drawing of a ``queries.Difference``.

The picture is an image, not a number: what is compared with a source are
the queries (spec 005), which interpolate exactly at the point asked; the
picture interpolates linearly inside each small triangle.

``value_range`` gives the range of the legend: ``auto_stage`` (the stage's
smallest and greatest value drawn), ``auto_all`` (those of every stage) or
``custom`` (as given). It is the whole range, extremes included: a peak of
stress at the wall of a tunnel is what is looked for, and a percentile
would hide it (OGR Slip2D fits its factors of safety to the 98th
percentile, for outliers of another kind). The bands, the palette and their
colours are the interface's (``ogr-gui``, ADR-0005).

Author: Samuel Sáez López
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..engine.reference import solver
from . import quantities as qt
from .queries import View

AUTO_STAGE, AUTO_ALL, CUSTOM = "auto_stage", "auto_all", "custom"
RANGE_MODES = (AUTO_STAGE, AUTO_ALL, CUSTOM)
DEFAULT_LEVEL = 2


@dataclass(frozen=True)
class Field:
    """What is drawn: per element ``S`` vertices and ``T`` triangles."""
    quantity: str
    stage: int
    level: int
    absolute: bool
    xy: np.ndarray          # (V, 2)
    triangles: np.ndarray   # (T, 3), indices into xy
    values: np.ndarray      # (V,)
    element: np.ndarray     # (T,) the element of each triangle
    material: np.ndarray    # (T,)


def square_subdivision(level: int) -> tuple[np.ndarray, np.ndarray]:
    """The regular subdivision of the square of a quadrilateral (spec 021):
    ``2**level`` parts per side, each cell in two triangles, anticlockwise
    as the element's corners; its vertices (S, 2) in (xi, eta)."""
    if not (isinstance(level, int) and 0 <= level <= 6):
        raise ValueError(f"level {level!r} is not an integer from 0 to 6")
    n = 2 ** level
    local = [(-1.0 + 2.0 * i / n, -1.0 + 2.0 * j / n) for j in range(n + 1) for i in range(n + 1)]
    tris = []
    for j in range(n):
        for i in range(n):
            a, b = j * (n + 1) + i, j * (n + 1) + i + 1
            c, d = b + n + 1, a + n + 1
            tris += [(a, b, c), (a, c, d)]
    return np.array(local), np.array(tris, dtype=np.int64)


def subdivision(level: int) -> tuple[np.ndarray, np.ndarray]:
    """The regular subdivision of the triangle in area coordinates: its
    vertices (S, 3) and its triangles (T, 3), anticlockwise as the
    element's corners 1, 2, 3."""
    if not (isinstance(level, int) and 0 <= level <= 6):
        raise ValueError(f"level {level!r} is not an integer from 0 to 6")
    n = 2 ** level
    index = {}
    bary = []
    for j in range(n + 1):              # along L3
        for i in range(n + 1 - j):      # along L2
            index[(i, j)] = len(bary)
            bary.append((1.0 - (i + j) / n, i / n, j / n))
    tris = []
    for j in range(n):
        for i in range(n - j):
            tris.append((index[(i, j)], index[(i + 1, j)], index[(i, j + 1)]))
            if i + j < n - 1:
                tris.append((index[(i + 1, j)], index[(i + 1, j + 1)], index[(i, j + 1)]))
    return np.array(bary), np.array(tris, dtype=np.int64)


def deformation_scale(view: View, share: float = 0.05) -> tuple[float, float]:
    """The automatic factor of the deformed shape (spec 037, D12): the
    largest displacement of the active elements' nodes drawn as ``share``
    of the size of the mesh, as the displacement vectors; and that largest
    displacement. (0, 0) when nothing moved."""
    conn = view.mesh.elements[np.flatnonzero(view.active)]
    u = np.nan_to_num(view.displacement()[np.unique(conn)])
    largest = float(np.hypot(u[:, 0], u[:, 1]).max()) if len(u) else 0.0
    nodes = np.asarray(view.mesh.nodes)
    span = float(np.ptp(nodes, axis=0).max()) if len(nodes) else 1.0
    return (share * span / largest if largest > 0.0 else 0.0), largest


def deformed_nodes(view: View, scale: float) -> np.ndarray:
    """Every node at x + f u (spec 037, D12; of a ``queries.Difference``, u
    is the displacement since its reference, D14). A node without a
    displacement (NaN) stays where it is."""
    u = np.nan_to_num(view.displacement())
    return np.asarray(view.mesh.nodes, dtype=float) + scale * u


def cut_parts(view: View, cuts) -> list[tuple[int, tuple, np.ndarray]]:
    """(element, the nodes of the part, its triangles in area coordinates
    (T, 3, 3)) of every part of the active elements cut by an XFEM joint
    (``engine.model.CutElement.parts``)."""
    out = []
    for c in cuts or ():
        if not view.active[c.element]:
            continue
        for nodes, triangles in c.parts:
            t = np.asarray(triangles, dtype=float).reshape(-1, 3, 2)      # (xi, eta)
            out.append((c.element, tuple(nodes),
                        np.stack([1.0 - t[..., 0] - t[..., 1], t[..., 0], t[..., 1]], axis=-1)))
    return out


def deformed_parts(view: View, scale: float, cuts) -> list[list[tuple]]:
    """The outline of every part of the cut elements on the deformed shape
    (spec 040, D38): its sides, ((x0, y0), (x1, y1)) each, without those its
    triangles share."""
    nodes = deformed_nodes(view, scale)
    shape = solver.SHAPES[view.mesh.elements.shape[1]]
    out = []
    for _e, own, triangles in cut_parts(view, cuts):
        sides: dict = {}
        for tri in triangles:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                key = frozenset((tuple(np.round(tri[a], 9)), tuple(np.round(tri[b], 9))))
                sides.setdefault(key, []).append((tri[a], tri[b]))
        at = nodes[list(own)]

        def place(bary, at=at):
            return tuple(float(v) for v in np.asarray(shape.shape_functions(*bary)) @ at)
        out.append([(place(s[0][0]), place(s[0][1])) for s in sides.values() if len(s) == 1])
    return out


def field(view: View, quantity: str, level: int = DEFAULT_LEVEL,
          absolute: bool = False, deform: float = 0.0, cuts=None) -> Field:
    """The triangles of ``quantity`` in the stage of ``view`` (see the
    module's notes); no triangle for an inactive element. A quantity of the
    flow (spec 017, ``results/flow.py``) is drawn on the triangles of the
    flow; ValueError in a stage without it."""
    from . import flow as rflow
    from . import thermal as rthermal
    from .queries import Difference
    if (deform or isinstance(view, Difference)) and (quantity in rflow.BY_ID
                                                     or quantity in rthermal.BY_ID):
        raise ValueError(f"{quantity!r} is drawn on the triangles of the flow or of the heat: "
                         "not on the deformed shape nor as a difference with another stage")
    if quantity in rflow.BY_ID:
        return rflow.FlowView(view.results, view.stage).field(quantity, absolute)
    if quantity in rthermal.BY_ID:                     # spec 029: its own elements
        try:
            return rthermal.ThermalView(view.results, view.stage).field(quantity, absolute, level)
        except ValueError as err:
            raise ValueError(f"{quantity!r}: {err}") from None
    q = qt.get(quantity)
    mesh = view.mesh
    parts = cut_parts(view, cuts) if deform else []
    whole = np.array(view.active, dtype=bool)
    whole[[e for e, _n, _t in parts]] = False
    elements = np.flatnonzero(whole)
    conn = mesh.elements[elements]
    shape = solver.SHAPES[conn.shape[1]]
    bary, tris = (square_subdivision(level) if conn.shape[1] in (4, 8)
                  else subdivision(level))
    n = np.array([shape.shape_functions(*b) for b in bary])          # (S, nn)
    nodes = (deformed_nodes(view, deform) if deform
             else np.asarray(mesh.nodes, dtype=float))
    xy = np.einsum("sn,enk->esk", n, nodes[conn])                      # (E, S, 2)
    if q.kind in qt.NODAL:
        at_nodes = view.nodal(q.kind)[conn]                            # (E, nn, 2)
    else:
        at_nodes = view.recovered(q.kind).values[elements]             # (E, nn, 4)
    tensor = np.einsum("sn,enc->esc", n, at_nodes)
    values = view.value(quantity, tensor.reshape(-1, tensor.shape[-1]),
                        np.repeat(elements, len(bary)))
    if absolute:
        values = np.abs(values)
    s = len(bary)
    triangles = (tris[None, :, :] + s * np.arange(len(elements))[:, None, None]).reshape(-1, 3)
    per = len(tris)
    xy, values = xy.reshape(-1, 2), np.asarray(values, dtype=float)
    owners = np.repeat(elements, per)
    for e, own, big in parts:                           # the cut elements (spec 040, D38)
        at = np.einsum("sk,tkb->tsb", bary, big).reshape(-1, 3)
        n = np.array([shape.shape_functions(*b) for b in at])
        source = (view.nodal(q.kind)[list(own)] if q.kind in qt.NODAL
                  else view.recovered(q.kind).values[e])
        new = np.asarray(view.value(quantity, n @ source, np.full(len(at), e)), dtype=float)
        triangles = np.vstack([triangles, len(xy) + (
            tris[None, :, :] + s * np.arange(len(big))[:, None, None]).reshape(-1, 3)])
        xy = np.vstack([xy, n @ nodes[list(own)]])
        values = np.concatenate([values, np.abs(new) if absolute else new])
        owners = np.concatenate([owners, np.full(per * len(big), e)])
    return Field(quantity, view.stage, level, absolute, xy, triangles, values, owners,
                 mesh.element_material[owners])


def _min_max(values) -> tuple[float, float] | None:
    ok = values[~np.isnan(values)]
    if not len(ok):
        return None
    return float(ok.min()), float(ok.max())


def value_range(view: View, quantity: str, mode: str = AUTO_STAGE, level: int = DEFAULT_LEVEL,
                absolute: bool = False, low: float | None = None,
                high: float | None = None, views: dict | None = None,
                drawn: Field | None = None) -> tuple[float, float]:
    """The (smallest, greatest) of the legend (see the module's notes).
    ``views`` (stage -> View) are the views already made, to be used and
    kept, and ``drawn`` the field of ``view`` already drawn: they only save
    the recovery and the drawing done again (v0.0.15: with case 005 the
    range drew the field a second time)."""
    if mode not in RANGE_MODES:
        raise ValueError(f"mode {mode!r} is not one of {RANGE_MODES}")
    if mode == CUSTOM:
        if low is None or high is None or not low < high:
            raise ValueError(f"a custom range needs low < high (got {low!r}, {high!r})")
        return float(low), float(high)
    if low is not None or high is not None:
        raise ValueError(f"low and high are for a custom range; {mode!r} would ignore them "
                         "(rule 7)")
    stages = [view.stage] if mode == AUTO_STAGE else range(view.results.n_stages)
    found = []
    views = {} if views is None else views
    for k in stages:
        if k == view.stage and drawn is not None and (drawn.quantity, drawn.level,
                                                      drawn.absolute) == (quantity, level,
                                                                          absolute):
            got = _min_max(drawn.values)
        else:
            v = view if k == view.stage else views.setdefault(k, View(view.results, k))
            v.ubiquitous = view.ubiquitous              # the model's post-process (spec 025)
            from . import flow as rflow
            if quantity in rflow.BY_ID and view.results.flow(k) is None:
                continue                        # a stage without flow (spec 017)
            from . import thermal as rthermal
            if quantity in rthermal.BY_ID and view.results.thermal(k) is None:
                continue                        # a stage without heat (spec 029)
            got = _min_max(field(v, quantity, level, absolute).values)
        if got is not None:
            found.append(got)
    if not found:
        raise ValueError(f"{quantity!r} has no value to draw in the stages asked")
    return min(lo for lo, _ in found), max(hi for _, hi in found)
