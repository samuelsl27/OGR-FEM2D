# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The queries of a results file (spec 005, RF-11 to RF-13 and RF-15; D9,
D12, D14).

Every value is a field quantity of the catalogue (``quantities``), in the
user's convention (D1) and in the stored units (m, kN, kPa; the table
converts, D15). Each row says where its value comes from (H6):

* ``point``: the value at an integration point, as the engine gave it;
* ``fe``: a displacement, the finite-element field, its shape functions
  times the nodal values;
* ``spr``: a stress or a strain from the values recovered at the nodes
  (``recovery``, D5), interpolated with the element's shape functions
  (Zienkiewicz and Taylor 2000, Eq. 14.27); ``element`` when some node took
  its element's own field, ``spr+element`` when both;
* no value, with the reason: ``excavated`` (in an element not active in the
  stage), ``outside`` (in no element), ``removed`` (a node without an active
  element: it keeps its displacement but has no stress).

A stress or a strain is recovered and interpolated as a TENSOR, and the
quantity (sigma_1, q, ...) is computed from the tensor at the point: the
principal stress of the interpolated tensor, not the interpolation of the
principal stresses.

Where a point is on a contact between materials, a stress or a strain has
one row per material, in the order of the materials, at the same distance:
the jump is shown, not averaged (D9). A displacement, continuous, has one.

``View(results, stage)`` keeps what the queries of a stage share (the
locator, the tensors, the recovered values); the functions take it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..engine.reference import solver
from ..model import conventions
from . import locate, quantities as qt, recovery, store

POINT, FE = "point", "fe"


@dataclass(frozen=True)
class Row:
    point: int                      # the index of the queried point
    x: float
    y: float
    distance: float | None          # along the query; None where it has no sense
    value: float | None
    element: int | None = None
    material: int | None = None
    source: str = ""
    reason: str = ""


@dataclass(frozen=True)
class Query:
    quantity: str
    stage: int
    stage_id: str
    rows: tuple[Row, ...]
    what: str                       # "line", "boundary", "nodes", "points", "history"
    method: str                     # how the values were obtained
    #: the settings that decided the rows, defaults included (rule 12)
    settings: tuple[tuple[str, object], ...] = ()

    @property
    def unit(self) -> str:
        return qt.get(self.quantity).unit

    @property
    def convention(self) -> str:
        return qt.get(self.quantity).convention

    def values(self) -> list[float | None]:
        return [r.value for r in self.rows]


def locator(results: store.Results) -> locate.Locator:
    """The locator of the mesh of ``results``, made once and kept with it
    (no state outside the object, rule 5)."""
    if getattr(results, "_locator", None) is None:
        mesh = results.mesh()
        results._locator = locate.Locator(mesh.nodes, mesh.elements)
    return results._locator


def tensor_of(kind: str, field: np.ndarray, analysis: str, pressures=None,
              excess=None) -> np.ndarray:
    """A stage's stored stress or strain as the user's (P, 4): the stored
    stress is the effective one; the total takes the pore pressure of the
    stage (spec 010, D12; ``conventions``, the one place); the pore pressure
    is (p, p, p, 0), and so is the excess (spec 019, D11)."""
    if kind == qt.EXCESS:
        return conventions.user_pore(excess, len(field))
    if kind == qt.EFFECTIVE:
        return conventions.user_stress(field)
    if kind == qt.STRESS:
        return conventions.user_total_stress(field, pressures)
    if kind == qt.PORE:
        return conventions.user_pore(pressures, len(field))
    return qt.strain4(conventions.user_strain(field), analysis)


#: the stored field each kind is read from
STORED = {qt.STRESS: "stress", qt.EFFECTIVE: "stress", qt.PORE: "stress", qt.EXCESS: "stress",
          qt.STRAIN: "strain"}


def recover(mesh: store.MeshData, active, tensor) -> recovery.Recovered:
    """The values at the nodes of ``tensor`` (P, 4), on a results mesh."""
    return recovery.recover(mesh.nodes, mesh.elements, mesh.element_material, active,
                            mesh.points, mesh.point_element, tensor)


class View:
    """A stage of a results file, as the queries need it."""

    def __init__(self, results: store.Results, stage: int):
        self.results, self.stage = results, stage
        self.mesh = results.mesh()
        self.analysis = results.header.analysis
        self.info = results.stage_info(stage)
        self.active = results.field(stage, "active").astype(bool)
        self.shape = solver.SHAPES[self.mesh.elements.shape[1]]
        self._cache: dict = {}
        #: the post-process of ubiquitous joints (spec 025, D21): the model's,
        #: set by whoever opens the view (empty: no values)
        from . import ubiquitous as ub
        self.ubiquitous = ub.Definition()

    @property
    def locator(self) -> locate.Locator:
        """Where a point is in the mesh, made the first time a point is
        asked (v0.0.15: 0.24 s with case 005, and drawing a field never
        asks one)."""
        if "locator" not in self._cache:
            self._cache["locator"] = locator(self.results)
        return self._cache["locator"]

    # ------------------------------------------------ the user's tensors
    def displacement(self) -> np.ndarray:
        if "u" not in self._cache:
            self._cache["u"] = conventions.user_displacement(
                self.results.field(self.stage, "displacement"))
        return self._cache["u"]

    def nodal(self, kind: str) -> np.ndarray:
        """The pair (x, y) of every node of a kind of ``quantities.NODAL``:
        the displacement, or (spec 028) the velocity, the acceleration or
        the largest values of a dynamic stage; NaN in a static one."""
        if kind == qt.DISPLACEMENT:
            return self.displacement()
        if kind not in self._cache:
            got = self.results.dynamic(self.stage, kind)
            self._cache[kind] = (np.full((len(self.mesh.nodes), 2), np.nan) if got is None
                                 else got)
        return self._cache[kind]

    def pressures(self):
        """The pore pressure of the stage at its points (spec 010), NaN
        where inactive, or None without water."""
        if "p" not in self._cache:
            self._cache["p"] = self.results.pore_pressure(self.stage)
        return self._cache["p"]

    def excess(self):
        """The excess pore pressure of the stage at its points (spec 019),
        NaN where inactive, or None without it."""
        if "pe" not in self._cache:
            got = self.results.excess(self.stage)
            self._cache["pe"] = None if got is None else got[1]
        return self._cache["pe"]

    def tensor(self, kind: str) -> np.ndarray:
        """The user's stress or strain (P, 4) at the points; for the state of
        Cam-Clay (spec 023, D17), (p_c, v, eps_v^p, p') of each point of a
        law of it, NaN at the others."""
        if kind == qt.CAM_CLAY and kind not in self._cache:
            self._cache[kind] = self._cam_clay_tensor()
        if kind == qt.STRAIN_HARDENING and kind not in self._cache:
            self._cache[kind] = self._strain_hardening_tensor()
        if kind == qt.JOINTED_ROCK and kind not in self._cache:
            self._cache[kind] = self._jointed_rock_tensor()
        if kind == qt.HARDENING_SOIL and kind not in self._cache:
            self._cache[kind] = self._hardening_soil_tensor()
        if kind not in self._cache:
            self._cache[kind] = tensor_of(kind, self.results.field(self.stage, STORED[kind]),
                                            self.analysis, self.pressures(),
                                            self.excess() if kind == qt.EXCESS else None)
        return self._cache[kind]

    def recovered(self, kind: str) -> recovery.Recovered:
        """The values at the nodes: those the calculation wrote, when they
        are of this program's method (``recovery.METHOD``), or recovered
        now (spec 006, T36)."""
        key = ("recovered", kind)
        if key not in self._cache:
            # what the calculation recovered is of the stored field: the
            # effective stress, which is the total one only without water
            same = kind in (qt.EFFECTIVE, qt.STRAIN) or (kind == qt.STRESS
                                                         and self.pressures() is None)
            kept = (self.results.recovered(self.stage, STORED[kind], recovery.METHOD)
                    if same else None)
            if kept is not None:
                self._cache[key] = recovery.Recovered(*kept)
            else:
                self._cache[key] = recover(self.mesh, self.active, self.tensor(kind))
        return self._cache[key]

    def _strain_hardening_tensor(self) -> np.ndarray:
        """(kappa, phi*, c, psi*) of each point of a hardening-softening law
        (spec 024, D17), degrees and Mohr-Coulomb's c; NaN at the others and
        at the points not started."""
        n = len(self.mesh.point_element)
        out = np.full((n, 4), np.nan)
        laws = self.results.laws()
        states = self.results.states(self.stage)
        if laws is None or states is None or states.shape[1] < 4:
            return out
        from ..engine.reference.strain_hardening import StrainHardening, dilatancy
        mat = self._law_index()[self.mesh.point_element].astype(int)
        for k, law in enumerate(laws):
            if not isinstance(law, StrainHardening):
                continue
            mine = (mat == k) & (np.nan_to_num(states[:, 1]) > 0.0)
            phi = states[mine, 2]
            s = np.sin(phi)
            out[mine, 0] = states[mine, 0]
            out[mine, 1] = np.degrees(phi)
            out[mine, 2] = states[mine, 3] / np.cos(phi)
            out[mine, 3] = np.degrees(np.arcsin([dilatancy(law, x, 0.0)[0] for x in s]))
        return out

    def _hardening_soil_tensor(self) -> np.ndarray:
        """(gamma_p, p_p, phi_m) of each point of Hardening Soil (spec 026,
        D19), phi_m in degrees from the effective stress of the point (Benz
        2007, Eq. 7.18); NaN at the others and at the points not started."""
        n = len(self.mesh.point_element)
        out = np.full((n, 3), np.nan)
        laws = self.results.laws()
        states = self.results.states(self.stage)
        if laws is None or states is None or states.shape[1] < 3:
            return out
        from ..engine.reference.hardening_soil import HardeningSoil
        stress = np.asarray(self.results.field(self.stage, STORED[qt.STRESS]), dtype=float)
        mat = self._law_index()[self.mesh.point_element].astype(int)
        for k, law in enumerate(laws):
            if not isinstance(law, HardeningSoil):
                continue
            mine = (mat == k) & (np.nan_to_num(states[:, 0]) > 0.0)
            out[mine, 0] = states[mine, 1]
            out[mine, 1] = states[mine, 2]
            s = stress[mine]
            centre = 0.5 * (s[:, 0] + s[:, 1])
            radius = np.hypot(0.5 * (s[:, 0] - s[:, 1]), s[:, 3])
            three = np.stack([centre + radius, centre - radius, s[:, 2]], axis=1)
            hi, lo = three.max(axis=1), three.min(axis=1)
            cc = law.cohesion * math.cos(law.phi) / math.sin(law.phi)
            den = 2.0 * cc - hi - lo
            with np.errstate(divide="ignore", invalid="ignore"):
                sfm = np.where(den > 0.0, (hi - lo) / den, np.nan)
            out[mine, 2] = np.degrees(np.arcsin(np.clip(sfm, -1.0, 1.0)))
        return out

    def _jointed_rock_tensor(self) -> np.ndarray:
        """(gamma^p, eps_n^p) of the three families of each point of a jointed
        rock (spec 025, D19); NaN at the others and where a family is not."""
        from ..engine.reference import jointed_rock as jr
        n = len(self.mesh.point_element)
        out = np.full((n, 6), np.nan)
        laws = self.results.laws()
        states = self.results.states(self.stage)
        if laws is None or states is None:
            return out
        mat = self._law_index()[self.mesh.point_element].astype(int)
        for k, law in enumerate(laws):
            if not isinstance(law, jr.JointedRock):
                continue
            mine = mat == k
            for f in range(law.count):
                at = jr.FIRST + jr.FAMILY_STATE * f
                if states.shape[1] > at + 2:
                    out[mine, 2 * f] = states[mine, at + 1]
                    out[mine, 2 * f + 1] = states[mine, at + 2]
        return out

    def _cam_clay_tensor(self) -> np.ndarray:
        n = len(self.mesh.point_element)
        out = np.full((n, 4), np.nan)
        laws = self.results.laws()
        states = self.results.states(self.stage)
        if laws is None or states is None or states.shape[1] < 3:
            return out
        from ..engine.reference.cam_clay import ModifiedCamClay
        mat = self._law_index()[self.mesh.point_element].astype(int)
        mine = np.array([isinstance(laws[k], ModifiedCamClay) for k in mat], dtype=bool)
        mine &= np.nan_to_num(states[:, 0]) > 0.0
        p = self.tensor(qt.EFFECTIVE)[:, :3].mean(axis=1)
        out[mine, 0:3] = states[mine, 0:3]
        out[mine, 3] = p[mine]
        return out

    # ------------------------------------------------ the laws (spec 008, D10)
    def laws_of(self, elements) -> list:
        """(law, state) of each element of ``elements``, for the quantities
        that need it (quantities.NEEDS_LAW): the engine's law of its
        material and, where any point of the element is marked (the brittle
        drop, spec 008, D5), the mark. Without the laws in the file (before
        v0.0.20), ValueError."""
        if "laws" not in self._cache:
            laws = self.results.laws()
            if laws is None:
                raise ValueError("these results have no material table (before v0.0.20): "
                                 "calculate again for the strength factor")
            states = self.results.states(self.stage)
            marked = np.zeros(len(self.mesh.elements), dtype=bool)
            if states is not None and states.shape[1]:
                hit = (np.nan_to_num(states[:, 0]) != 0.0) & self._brittle_points(laws)
                np.logical_or.at(marked, self.mesh.point_element, hit)
            # a jointed rock (spec 025, D10): the marks of every mechanism, the
            # greatest of the points of the element (marked if one is)
            own = {}
            mechanisms = [k for k, law in enumerate(laws)
                          if getattr(law, "marks_mechanisms", False)]
            if mechanisms and states is not None and states.shape[1]:
                mat = self._law_index()[self.mesh.point_element].astype(int)
                for p in np.flatnonzero(np.isin(mat, mechanisms)):
                    row = np.nan_to_num(states[p])
                    e = int(self.mesh.point_element[p])
                    own[e] = np.maximum(own[e], row) if e in own else row.copy()
            self._cache["laws"] = (laws, marked)
            self._cache["mechanism_marks"] = own
        laws, marked = self._cache["laws"]
        own = self._cache["mechanism_marks"]
        mat = self._law_index()
        return [(laws[int(mat[e])], tuple(float(x) for x in own[int(e)]) if int(e) in own
                 else (1.0,) if marked[e] else ()) for e in np.ravel(elements)]

    def _brittle_points(self, laws) -> np.ndarray:
        """Whether the law of every point marks it when it fails (spec 008,
        D5): only there is the first state variable a mark (Duncan-Chang
        keeps the largest deviator in it, spec 022, D23)."""
        mat = self._law_index()
        brittle = np.array([bool(getattr(law, "brittle", False)) for law in laws])
        return brittle[mat[self.mesh.point_element].astype(int)] if len(brittle) else \
            np.zeros(len(self.mesh.point_element), dtype=bool)

    def _law_index(self) -> np.ndarray:
        """The law of every element: its material, or in a trial of the
        strength reduction its row of the trial's table (spec 009)."""
        if "law_index" not in self._cache:
            self._cache["law_index"] = self.results.law_index()
        return self._cache["law_index"]

    def laws_of_points(self) -> list:
        """(law, state) of every integration point, with ITS OWN mark: at a
        point the strength is the one the point has (spec 008, D10). The
        mark of the element (``laws_of``) is for the values at the nodes
        and at any place of an element, where there is no point to ask; at
        an unmarked point of an element that has marked ones it would judge
        an intact point against the residual strength."""
        self.laws_of(())                                  # the laws, or the refusal
        laws, _marked = self._cache["laws"]
        states = self.results.states(self.stage)
        elements = self.mesh.point_element
        own = ((np.nan_to_num(states[:, 0]) != 0.0) & self._brittle_points(laws)
               if states is not None and states.shape[1]
               else np.zeros(len(elements), dtype=bool))
        mat = self._law_index()
        if states is None or not any(getattr(law, "marks_mechanisms", False) for law in laws):
            return [(laws[int(mat[e])], (1.0,) if hit else ()) for e, hit in zip(elements, own)]
        out = []
        for p, (e, hit) in enumerate(zip(elements, own)):
            law = laws[int(mat[e])]
            if getattr(law, "marks_mechanisms", False):
                # a jointed rock: the point's whole state, its marks (spec 025)
                out.append((law, tuple(float(x) for x in np.nan_to_num(states[p]))))
            else:
                out.append((law, (1.0,) if hit else ()))
        return out

    def point_values(self, quantity: str) -> np.ndarray:
        """The quantity at every integration point of the stage, the
        engine's stress or strain with the point's own state."""
        tensor = self.tensor(qt.get(quantity).kind)
        if quantity == qt.UBIQUITOUS and not self.ubiquitous.rock:
            return qt.of(quantity, tensor, None, self.ubiquitous)
        if quantity in qt.NEEDS_LAW:
            return qt.of(quantity, tensor, self.laws_of_points(), self.ubiquitous)
        return qt.of(quantity, tensor)

    def value(self, quantity: str, tensor, elements) -> np.ndarray:
        """``quantities.of`` with the laws of ``elements`` (one per tensor)
        when the quantity needs them."""
        if quantity == qt.UBIQUITOUS and not self.ubiquitous.rock:
            return qt.of(quantity, tensor, None, self.ubiquitous)
        if quantity in qt.NEEDS_LAW:
            return qt.of(quantity, tensor, self.laws_of(elements), self.ubiquitous)
        return qt.of(quantity, tensor)

    # ------------------------------------------------ values at a point
    def at(self, quantity: str, x: float, y: float, angle: float | None = None):
        """[(value, element, material, source)] at (x, y), one per material
        for a stress or a strain, one for a displacement; or the reason
        there is none. ``angle``: of the line, for a stress on it."""
        kind = qt.get(quantity).kind
        status, hits = self.locator.find(x, y, self.active)
        if status != locate.IN:
            return status
        material = self.mesh.element_material
        out, seen = [], set()
        for e, lc in hits:
            mat = int(material[e])
            if mat in seen:
                continue
            seen.add(mat)
            n = np.asarray(self.shape.shape_functions(*lc))
            nodes = self.mesh.elements[e]
            if kind in qt.NODAL:
                tensor, source = n @ self.nodal(kind)[nodes], FE
            else:
                rec = self.recovered(kind)
                tensor = n @ rec.values[e]
                present = {int(s) for s in rec.source[e]}
                source = "+".join(recovery.SOURCES[s] for s in (recovery.SPR, recovery.ELEMENT)
                                  if s in present)
            value = (qt.on_line(quantity, tensor, angle) if quantity in qt.LINE_BY_ID
                     else self.value(quantity, tensor[None, :], [e])[0])
            out.append((float(value), int(e), mat, source))
            if kind in qt.NODAL:
                break
        return out


class Difference(View):
    """A stage less a reference stage (spec 037, D14): its nodal values
    (the displacement and the dynamic ones), its tensors and those recovered
    at the nodes are those of the stage less those of the reference, taken
    BEFORE a quantity is worked out, so the magnitude of the displacement is
    that of the displacement in between and a principal stress that of the
    change of stress. Only the elements active in both stages are active. A
    quantity that needs the strength of the material has no difference.
    Every query and every drawing of the stage works on it unchanged."""

    #: the quantities refused: a factor of safety of a change of stress is
    #: not a factor of anything
    REFUSED = ("strength_factor", "ubiquitous_factor")

    def __init__(self, view: View, reference: View):
        self.base, self.reference = view, reference
        self.results, self.stage = view.results, view.stage
        self.mesh, self.analysis, self.info = view.mesh, view.analysis, view.info
        self.shape = view.shape
        self.active = view.active & reference.active
        self.ubiquitous = view.ubiquitous
        self._cache = {"locator": view.locator} if "locator" in view._cache else {}

    def displacement(self) -> np.ndarray:
        return self.base.displacement() - self.reference.displacement()

    def nodal(self, kind: str) -> np.ndarray:
        return self.base.nodal(kind) - self.reference.nodal(kind)

    def tensor(self, kind: str) -> np.ndarray:
        return self.base.tensor(kind) - self.reference.tensor(kind)

    def recovered(self, kind: str) -> recovery.Recovered:
        key = ("recovered", kind)
        if key not in self._cache:
            a, b = self.base.recovered(kind), self.reference.recovered(kind)
            self._cache[key] = recovery.Recovered(a.values - b.values, a.source, dict(a.notes))
        return self._cache[key]

    def value(self, quantity: str, tensor, elements) -> np.ndarray:
        if quantity in self.REFUSED:
            raise ValueError(f"{quantity!r} needs the strength of the material: it has no "
                             "difference with another stage")
        return super().value(quantity, tensor, elements)


def method_of(quantity: str) -> str:
    if qt.get(quantity).kind in qt.NODAL:
        return "finite-element field (shape functions)"
    return ("superconvergent patch recovery per material (Zienkiewicz and Taylor 2000, §14.4), "
            "interpolated with the shape functions (Eq. 14.27)")


def _rows_at(view: View, quantity: str, points, distances) -> list[Row]:
    rows = []
    for i, ((x, y), d) in enumerate(zip(points, distances)):
        got = view.at(quantity, x, y)
        if isinstance(got, str):
            rows.append(Row(i, x, y, d, None, reason=got))
            continue
        for value, e, mat, source in got:
            rows.append(Row(i, x, y, d, value, e, mat, source))
    return rows


# --------------------------------------------------------------- the line
def spread(vertices, n: int | None):
    """The points of a polyline and their distance from the first: its
    vertices (``n`` None), or ``n`` >= 2 points at equal distances along
    the whole of it, both ends included."""
    v = [(float(x), float(y)) for x, y in vertices]
    if len(v) < 2:
        raise ValueError("a line needs two points or more")
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(v, v[1:])]
    if any(L == 0.0 for L in lengths):
        raise ValueError("two consecutive points of the line are the same")
    cumulative = [0.0]
    for L in lengths:
        cumulative.append(cumulative[-1] + L)
    if n is None:
        return v, cumulative
    if n < 2:
        raise ValueError("a line needs n >= 2 points")
    total = cumulative[-1]
    points, distances = [], []
    for i in range(n):
        d = total * i / (n - 1)
        k = min(max(0, np.searchsorted(cumulative, d, side="right") - 1), len(lengths) - 1)
        t = (d - cumulative[k]) / lengths[k]
        a, b = v[k], v[k + 1]
        points.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        distances.append(d)
    points[-1] = v[-1]                       # the end exactly
    return points, distances


def _rows_on_line(view: View, quantity: str, vertices, points, distances) -> list[Row]:
    v = [tuple(map(float, p)) for p in vertices]
    lengths = [math.dist(a, b) for a, b in zip(v, v[1:])]
    ends = np.concatenate([[0.0], np.cumsum(lengths)])
    tol = 1e-9 * ends[-1]
    rows = []
    for i, ((x, y), d) in enumerate(zip(points, distances)):
        for k, (a, b) in enumerate(zip(v, v[1:])):
            if not ends[k] - tol <= d <= ends[k + 1] + tol:
                continue
            got = view.at(quantity, x, y, math.atan2(b[1] - a[1], b[0] - a[0]))
            if isinstance(got, str):
                rows.append(Row(i, x, y, d, None, reason=got))
                break                                # of the point, not of the stretch
            rows += [Row(i, x, y, d, value, e, mat, source) for value, e, mat, source in got]
    return rows


def line(view: View, quantity: str, vertices, n: int | None = None) -> Query:
    """The quantity along a line or a polyline (RF-11). A stress on the
    line (``quantities.LINE``; spec 040, D32) is of the direction of the
    stretch its point is on: at a vertex of the polyline, a row of each."""
    points, distances = spread(vertices, n)
    rows = (_rows_on_line(view, quantity, vertices, points, distances)
            if quantity in qt.LINE_BY_ID else _rows_at(view, quantity, points, distances))
    return Query(quantity, view.stage, view.info["id"], tuple(rows), "line", method_of(quantity),
                 (("vertices", tuple(tuple(map(float, p)) for p in vertices)),
                  ("points", "at the vertices" if n is None else n)))


def at(view: View, quantity: str, x: float, y: float) -> Query:
    """The quantity at (x, y) in the stage (spec 006, T31: the value under
    the cursor, interpolated exactly as a line's, D11): a row per material
    that meets there, or one without value saying why (outside the mesh, in
    an excavated region)."""
    return Query(quantity, view.stage, view.info["id"],
                 tuple(_rows_at(view, quantity, [(float(x), float(y))], [None])), "at",
                 method_of(quantity), (("x", float(x)), ("y", float(y))))


# --------------------------------------------- every node and every point
def all_nodes(view: View, quantity: str) -> Query:
    """The quantity at every node (RF-13): a displacement once per node; a
    stress or a strain once per node and material, or without value at a
    node with no active element."""
    m = view.mesh
    kind = qt.get(quantity).kind
    rows = []
    if kind in qt.NODAL:
        values = qt.of(quantity, view.nodal(kind))
        for i, (x, y) in enumerate(m.nodes):
            rows.append(Row(i, float(x), float(y), None, float(values[i]), source=FE))
        return Query(quantity, view.stage, view.info["id"], tuple(rows), "nodes", method_of(quantity))
    rec = view.recovered(kind)
    n_per = rec.values.shape[1]
    value = view.value(quantity, rec.values,
                       np.repeat(np.arange(len(rec.values)), n_per))   # (E, n)
    first: dict = {}
    for e in np.flatnonzero(view.active):
        mat = int(m.element_material[e])
        for a, node in enumerate(m.elements[e]):
            key = (int(node), mat)
            if key not in first:
                first[key] = (float(value[e, a]), int(e), recovery.SOURCES[int(rec.source[e, a])])
    # the materials of each node, gathered once (v0.0.15, T37: looking for them among every
    # key at each node took 56 s with case 005)
    materials: dict = {}
    for node, mat in first:
        materials.setdefault(node, []).append(mat)
    for i, (x, y) in enumerate(m.nodes):
        if i not in materials:
            rows.append(Row(i, float(x), float(y), None, None, reason="removed"))
            continue
        for mat in sorted(materials[i]):
            v, e, source = first[(i, mat)]
            rows.append(Row(i, float(x), float(y), None, v, e, mat, source))
    return Query(quantity, view.stage, view.info["id"], tuple(rows), "nodes", method_of(quantity))


def all_points(view: View, quantity: str) -> Query:
    """The quantity at every integration point, the engine's value (RF-13).
    A displacement is not a quantity of the points: ``all_nodes``."""
    kind = qt.get(quantity).kind
    if kind in qt.NODAL:
        raise ValueError(f"{quantity!r} is a displacement: it is at the nodes (all_nodes)"
                         if kind == qt.DISPLACEMENT else
                         f"{quantity!r} is at the nodes (all_nodes)")
    m = view.mesh
    values = view.point_values(quantity)
    rows = []
    for i, ((x, y), e) in enumerate(zip(m.points, m.point_element)):
        if view.active[e]:
            rows.append(Row(i, float(x), float(y), None, float(values[i]), int(e),
                            int(m.element_material[e]), POINT))
        else:
            rows.append(Row(i, float(x), float(y), None, None, int(e), int(m.element_material[e]),
                            reason="excavated"))
    return Query(quantity, view.stage, view.info["id"], tuple(rows), "points",
                 "the integration points, as the engine gave them")


# ------------------------------------------------------- on a boundary
INSIDE, OUTSIDE, LEFT, RIGHT = "inside", "outside", "left", "right"


def _arc(a, b, centre):
    """(radius, start angle, signed sweep) of the minor arc from a to b."""
    ta = math.atan2(a[1] - centre[1], a[0] - centre[0])
    tb = math.atan2(b[1] - centre[1], b[0] - centre[0])
    sweep = (tb - ta + math.pi) % (2.0 * math.pi) - math.pi
    return math.hypot(a[0] - centre[0], a[1] - centre[1]), ta, sweep


def signed_area(b) -> float:
    """The signed area the closed boundary ``b`` encloses (positive when
    its vertices go anticlockwise), arcs included: half the integral of
    x dy - y dx along it."""
    total = 0.0
    for k in range(b.n_segments):
        a, c = b.segment(k)
        attr = b.attr(k)
        if attr is None or attr.arc is None:
            total += a[0] * c[1] - c[0] * a[1]
        else:
            o = attr.arc
            r, _t, sweep = _arc(a, c, o)
            total += o[0] * (c[1] - a[1]) - o[1] * (c[0] - a[0]) + r * r * sweep
    return 0.5 * total


def boundary_points(b, n_per_segment: int | None = None, distance: float = 0.0,
                    side: str | None = None):
    """The points of a query on the boundary ``b`` of the model (D12): its
    vertices (``n_per_segment`` None) or n points on each segment, on its
    arc if it is one (the start of each segment and n - 1 between; the end
    of an open boundary too), moved ``distance`` along the boundary's normal
    to ``side``: inside or outside for a closed boundary, left or right
    (of its direction) for an open one. At a vertex the normal is the
    bisector of those of its two segments. Returns the points and their
    distance along the boundary."""
    if distance != 0.0:
        allowed = (INSIDE, OUTSIDE) if b.closed else (LEFT, RIGHT)
        if side not in allowed:
            raise ValueError(f"a distance needs its side, one of {allowed} for this boundary")
    if n_per_segment is not None and n_per_segment < 1:
        raise ValueError("n_per_segment >= 1")
    sign = 0.0
    if distance != 0.0:
        if b.closed:
            ccw = signed_area(b) > 0.0                    # the left of an anticlockwise ring is inside
            sign = (1.0 if ccw else -1.0) * (1.0 if side == INSIDE else -1.0)
        else:
            sign = 1.0 if side == LEFT else -1.0

    def piece(k, t):
        """Point, unit tangent and length of segment k at fraction t."""
        a, c = b.segment(k)
        attr = b.attr(k)
        if attr is None or attr.arc is None:
            length = math.hypot(c[0] - a[0], c[1] - a[1])
            tx, ty = (c[0] - a[0]) / length, (c[1] - a[1]) / length
            return (a[0] + t * (c[0] - a[0]), a[1] + t * (c[1] - a[1])), (tx, ty), length
        o = attr.arc
        r, start, sweep = _arc(a, c, o)
        th = start + t * sweep
        s = 1.0 if sweep > 0.0 else -1.0
        point = (o[0] + r * math.cos(th), o[1] + r * math.sin(th))
        if t == 0.0:
            point = a                                    # the vertex itself, not its rounding
        return point, (-s * math.sin(th), s * math.cos(th)), r * abs(sweep)

    def left(tangent):
        return -tangent[1], tangent[0]

    segments = b.n_segments
    points, distances, along = [], [], 0.0
    for k in range(segments):
        count = 1 if n_per_segment is None else n_per_segment
        _p, _t, length = piece(k, 0.0)
        for i in range(count):
            t = i / count
            p, tangent, _ = piece(k, t)
            normal = left(tangent)
            if i == 0 and (b.closed or k > 0):
                prev = (k - 1) % segments
                _q, before, _ = piece(prev, 1.0)
                nb = left(before)
                sx, sy = normal[0] + nb[0], normal[1] + nb[1]
                size = math.hypot(sx, sy)
                if size > 1e-12:
                    normal = (sx / size, sy / size)
            points.append((p[0] + sign * distance * normal[0], p[1] + sign * distance * normal[1]))
            distances.append(along + t * length)
        along += length
    if not b.closed:
        p, tangent, _ = piece(segments - 1, 1.0)
        p = b.vertices[-1]
        normal = left(tangent)
        points.append((p[0] + sign * distance * normal[0], p[1] + sign * distance * normal[1]))
        distances.append(along)
    return points, distances


def on_boundary(view: View, quantity: str, m, boundary_id: str, n_per_segment: int | None = None,
                distance: float = 0.0, side: str | None = None) -> Query:
    """The quantity on a boundary of the model ``m``, or at ``distance`` to
    one ``side`` of it (RF-12, D12). The default distance is 0: on it."""
    b = m.boundary(boundary_id)
    if b is None:
        raise KeyError(f"no boundary {boundary_id!r} in the model")
    points, distances = boundary_points(b, n_per_segment, distance, side)
    return Query(quantity, view.stage, view.info["id"],
                 tuple(_rows_at(view, quantity, points, distances)), "boundary", method_of(quantity),
                 (("boundary", boundary_id),
                  ("points", "at the vertices" if n_per_segment is None else
                   f"{n_per_segment} per segment"),
                  ("distance", float(distance)), ("side", side if distance else "on it")))


# ---------------------------------------------------- through the stages
@dataclass(frozen=True)
class StageValue:
    stage: int
    stage_id: str
    name: str
    solved: bool
    rows: tuple[Row, ...]            # one per material on a contact; one without value otherwise
    #: the time of the stage in a transient flow (s; spec 018, D14), or None
    time: float | None = None


@dataclass(frozen=True)
class History:
    quantity: str
    x: float
    y: float
    stages: tuple[StageValue, ...]


def history(results: store.Results, quantity: str, x: float, y: float,
            views: dict | None = None) -> History:
    """The quantity at (x, y) in every stage of ``results`` (RF-15), each
    with whether the stage was solved. ``views`` (stage -> View) are the
    views already made, used and kept (v0.0.15: each history recovered
    every stage again)."""
    out = []
    views = {} if views is None else views
    from . import flow as rflow
    from . import thermal as rthermal
    # the flow and the heat (spec 040, D35): as «at» gives them in each stage
    other = (rflow.FlowView if quantity in rflow.BY_ID else
             rthermal.ThermalView if quantity in rthermal.BY_ID else None)
    source = "flow" if other is rflow.FlowView else "thermal"
    for k in range(results.n_stages):
        if k not in views:
            views[k] = View(results, k)
        view = views[k]
        if other is None:
            rows = tuple(_rows_at(view, quantity, [(x, y)], [None]))
        else:
            value, reason = None, "outside"
            try:
                value = other(results, k).at(quantity, x, y)
            except ValueError:
                reason = "no_" + ("flow" if source == "flow" else "heat")
            rows = (Row(0, float(x), float(y), None, value, source=source,
                        reason="" if value is not None else reason),)
        notes = results.flow_notes(k) if hasattr(results, "flow_notes") else None
        time = notes.get("time") if notes else None
        if time is None:                                # the heat, or the model's own (D35)
            heat = results.thermal(k) if other is rthermal.ThermalView else None
            time = None if heat is None or not len(heat["times"]) else heat["times"][-1]
        out.append(StageValue(k, view.info["id"], view.info["name"], view.info["solved"], rows,
                              None if time is None else float(time)))
    return History(quantity, float(x), float(y), tuple(out))


# ---------------------------------------------------------- the summary
@dataclass(frozen=True)
class Extreme:
    quantity: str
    at: str                          # "points" or "nodes"
    maximum: float
    max_where: tuple[float, float]
    minimum: float
    min_where: tuple[float, float]


@dataclass(frozen=True)
class Summary:
    stage: int
    stage_id: str
    extremes: tuple[Extreme, ...]
    max_displacement: float
    max_displacement_node: int
    reactions: tuple[float, float]                       # the total
    reactions_by_boundary: tuple[tuple[str, float, float], ...]


def _extreme(quantity, at, values, where) -> Extreme | None:
    values = np.asarray(values, dtype=float)
    ok = np.flatnonzero(~np.isnan(values))
    if not len(ok):
        return None
    hi, lo = ok[np.argmax(values[ok])], ok[np.argmin(values[ok])]
    return Extreme(quantity, at, float(values[hi]), tuple(map(float, where[hi])),
                   float(values[lo]), tuple(map(float, where[lo])))


def boundary_of_nodes(m) -> dict[int, str]:
    """node -> the id of the first boundary of the model (in its order) that
    has it, through the map segment -> nodes of the mesh (spec 003)."""
    from ..model import translate
    ctx = translate.context(m)
    owner: dict[int, str] = {}
    for b in m.boundaries:
        for k in range(b.n_segments):
            seg = ctx.segment_of.get((b.id, k))
            if seg is None:
                continue
            mb = ctx.mesh_boundary[seg]
            for node in tuple(mb.nodes) + tuple(mb.mids):
                owner.setdefault(int(node), b.id)
    return owner


def q_isotropic(view: View) -> bool:
    """Whether no law of the results has axes of its own (spec 022, D10):
    then the quantities in the axes of the material are the global ones."""
    try:
        laws = view.results.laws()
    except Exception:                                   # a file with no table
        return True
    return not qt.anisotropic(laws)


def q_cam_clay(view: View) -> bool:
    """Whether some law of the results is modified Cam-Clay (spec 023, D17):
    only then are the quantities of its state offered."""
    try:
        laws = view.results.laws()
    except Exception:                                   # a file with no table
        return False
    return qt.cam_clay(laws)


def q_strain_hardening(view: View) -> bool:
    """Whether some law of the results is the hardening-softening one (spec
    024, D17): only then are the quantities of its state offered."""
    try:
        laws = view.results.laws()
    except Exception:                                   # a file with no table
        return False
    return qt.strain_hardening(laws)


def q_hardening_soil(view: View) -> bool:
    """Whether some law of the results is Hardening Soil (spec 026, D19):
    only then are the quantities of its state offered."""
    try:
        laws = view.results.laws()
    except Exception:                                   # a file with no table
        return False
    return qt.hardening_soil(laws)


def q_jointed_rock(view: View) -> bool:
    """Whether some law of the results is a jointed rock (spec 025, D19):
    only then are the quantities of its state offered."""
    try:
        laws = view.results.laws()
    except Exception:                                   # a file with no table
        return False
    return qt.jointed_rock(laws)


def summary(view: View, m=None, quantities=None) -> Summary:
    """The extremes of each quantity at the points and at the nodes, where
    they are; the greatest displacement and its node; the reactions, in
    total and, with the model ``m``, by boundary of the model (a node on
    two boundaries counts for the first in the model's order; those on none,
    under "-") (RF-15, D14)."""
    mesh = view.mesh
    # without water the effective stresses are the total ones and the pore
    # pressure is nought: their extremes would say nothing new (spec 010)
    dry = view.pressures() is None
    # the excess only where the stage has it (spec 019)
    no_excess = view.excess() is None
    # the axes of the material only with an anisotropic law (spec 022, D10)
    isotropic = q_isotropic(view)
    # the state of Cam-Clay only with a law of it (spec 023, D17)
    no_cam_clay = not q_cam_clay(view)
    no_strain_hardening = not q_strain_hardening(view)
    no_hardening_soil = not q_hardening_soil(view)
    # the state of a jointed rock only with one; the post-process when defined (spec 025)
    no_jointed = not q_jointed_rock(view)
    no_ubiquitous = not view.ubiquitous.defined
    # those of the dynamic stages, in one (spec 028)
    still = view.results.dynamic_info(view.stage) is None
    ids = ([q.id for q in qt.CATALOGUE
            if not (dry and q.kind == qt.PORE) and not (dry and q.kind == qt.EFFECTIVE
                                                         and q.id not in qt.NEEDS_LAW)
            and not (no_excess and q.kind == qt.EXCESS)
            and not (isotropic and q.id in qt.MATERIAL_AXES)
            and not (no_cam_clay and q.kind == qt.CAM_CLAY)
            and not (no_strain_hardening and q.kind == qt.STRAIN_HARDENING)
            and not (no_hardening_soil and q.kind == qt.HARDENING_SOIL)
            and not (no_jointed and q.kind == qt.JOINTED_ROCK)
            and not (still and q.kind in qt.DYNAMIC)
            and not (no_ubiquitous and q.id == qt.UBIQUITOUS)]
           if quantities is None else list(quantities))
    extremes = []
    for qid in ids:
        kind = qt.get(qid).kind
        if kind in qt.NODAL:
            got = _extreme(qid, "nodes", qt.of(qid, view.nodal(kind)), mesh.nodes)
            extremes += [got] if got else []
            continue
        rec = view.recovered(kind)
        try:
            points = view.point_values(qid)
            at_nodes = view.value(qid, rec.values, np.repeat(np.arange(len(rec.values)),
                                                             rec.values.shape[1])).reshape(-1)
        except ValueError:
            continue          # a quantity that needs the laws, on results that have none
        got = _extreme(qid, "points", points, mesh.points)
        extremes += [got] if got else []
        where = mesh.nodes[mesh.elements].reshape(-1, 2)
        got = _extreme(qid, "nodes", at_nodes, where)
        extremes += [got] if got else []
    u = qt.of("u", view.displacement())
    node = int(np.argmax(u))
    nodes = view.results.field(view.stage, "reaction_nodes")
    forces = view.results.field(view.stage, "reactions").reshape(-1, 2)
    total = (float(forces[:, 0].sum()), float(forces[:, 1].sum())) if len(forces) else (0.0, 0.0)
    by: list = []
    if m is not None:
        owner = boundary_of_nodes(m)
        sums: dict[str, list[float]] = {}
        for n, (rx, ry) in zip(nodes, forces):
            key = owner.get(int(n), "-")
            s = sums.setdefault(key, [0.0, 0.0])
            s[0] += float(rx)
            s[1] += float(ry)
        order = [b.id for b in m.boundaries] + ["-"]
        by = [(k, sums[k][0], sums[k][1]) for k in order if k in sums]
    return Summary(view.stage, view.info["id"], tuple(extremes), float(u[node]), node, total,
                   tuple(by))
