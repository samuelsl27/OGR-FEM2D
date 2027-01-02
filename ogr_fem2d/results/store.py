# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The results file, ``modelo.h5`` (spec 005, RF-1, RF-2, RF-4; D6, D7, D13;
ADR-0003). Its layout, field by field, is in docs/resultados/formato.md.

What goes in it is what the engine gave and what follows from it with
nothing chosen (D6): per stage, the displacements, the stresses, the strains
(B u), the plastic flags, the active elements, the removed nodes and those
of the axis, the reactions, the convergence history, the increments (spec
007, D11) and the settings; a copy of the mesh with the coordinates of the
integration points; the
fingerprint of the model, the versions, the variant of the engine and what
decided the result (rule 12). In the ENGINE'S sign (tension positive), as
the attribute ``sign_convention`` says (D1). Nothing that depends on a
convention.

The values recovered at the nodes depend on a method, and D6 left them
out; since v0.0.15 (spec 006, T36; D6 modified by the owner on 2026-11-27)
a stage MAY carry them, in ``recovered/<kind>``, marked with the method and
its version (``recovery.METHOD``): a reader takes them only when the mark is
that of its own method, and recovers again otherwise, so a better method
is still seen on old results (D6's reason). They are written when
calculating so that the first drawing of a stage does not wait for them
(D15). Optional: a file without them is read as before.

Since v0.0.20 (spec 008, D11, D2) a stage carries the mode of failure of
every integration point (``mode``, bits: 1 shear, 2 tension, 4 residual)
and its state variables (``state``, as many per point as the model's laws
keep, NaN for the points of inactive elements). Optional too: a file of
before is read as before, with no mode (``modes`` is None).

Since v0.0.46 (spec 013, D13) a model with liners has a ``beams`` group (the
nodes of every beam, -1 past its last, and the liner it belongs to), and
every stage a ``beams`` group: which beams are installed, the rotations, the
forces of every beam at its ends (N, V, M at the first node and at the last)
and at its points (s, N, M, Q, yielded), the parts of each component, the
state of its points, and the moments of the rotations held; NaN where a
beam is not installed. Optional: a file without them is read as before.
Since v0.0.50 (spec 014, D13) a model with bolts has a ``bolts`` group (the
head and the tail of every bolt and its spacing out of the plane, which the
engine's forces per metre are multiplied by to give them per bolt), and
every stage a ``bolts`` group: which bolts are installed, per bar (s at its
start and its end, N, on its limit, marked, a constant force), per point of
an interface (s, tau, delta, slipping), per point (s, the displacement
along the bolt), the state of every bar and the displacements of the
bolts' own dofs; per metre, as the engine gives them; NaN where a bolt is
not installed. Optional, as the beams.
Since v0.0.55 (spec 015, D8) a model with joints has a ``joints`` group (per
joint element: the joint of the model, its place along it, its two corners
and its number of pairs), and every stage a ``joints`` group: which joint
elements are installed, per element and pair (sigma_n, tau, d_n, d_s, the
plastic slip, the mode, marked; tension positive, as the engine gives them)
and its state; NaN where one is not in the stage. Optional, as the bolts.
Since v0.0.60 (spec 016, D8, D12) the ``joint`` of a joint element is its
OWNER (model/joints.joint_owners: the joints of the model, then the sides of
the interfaces and of the piles; the joint itself in a model with none of
those), a model with links (geosynthetics, tips of piles) has a ``links``
group (per link: its owner, the liners', interfaces' and piles' order of
model/liners.owner_name, and its two ends), and every stage a ``links``
group (which are installed; per link N, eps, eps_p, the mode and marked;
its state) and, with an infinite boundary, an ``infinite`` group (the forces
of every infinite element, its state) and the directions in which the load
had a resultant no restraint takes (``unbounded``). Optional, as the
joints.

Since v0.0.17 (spec 007, D11) a stage carries its increments: of each, its
load factors, how it ended (converged, converged at the rounding floor, cut)
and why it was cut, its iterations and the extra residuals of the line
search. And a calculation stopped by a stage that did not converge carries,
in ``failed``, how far that stage got (the load factor reached and the
smallest increment tried, spec 007, D2), its increments and its history: the
stage itself is not written. Both are optional, as the recovered values: a
file of before has none, is read as before, and says so (``increments`` is
None).

Since v0.0.32 (spec 010, D12) a stage MAY carry the pore pressure of every
integration point (``pore_pressure``, compression positive, NaN at the
points of inactive elements), when it had water: its ``stress`` is then the
EFFECTIVE stress the engine gives (the laws see only it), and the total one
is ``conventions.user_total_stress``. Optional: a file without it has no
water, and its stresses are total and effective at once.

Since v0.0.75 (spec 019, D11) a stage of a model coupled to its pore water
MAY carry its excess: per node (``excess_nodes``) and per integration point
(``excess_pressure``, NaN at the points of inactive elements), and as
attributes how long it lasted (``duration``, s), its theta and which elements
were coupled (``coupled``, a dataset of 0/1). Its ``pore_pressure`` is then
the TOTAL pressure (that of the stage and the excess). Optional: a file
without it has no excess.

Since v0.0.64 (spec 017, D10) a stage MAY carry its steady flow, in a
``flow`` group (the format's version does not change: optional, like the
rest): the total head at every node of the mesh (NaN where the flow of the
stage is not), the triangles of the flow (by nodes of the mesh: a six-node
element is four of them) and the element of each, per triangle the Darcy
velocity, the gradient, the relative permeability and the permeability
along x and y with it; the nodes of the seepage face where it ended held at
P = 0; the flux at the nodes of given head (positive, water entering) and
the flux applied at the others; and, as attributes, whether it converged,
its passes, the stage it was solved in (one with the data of the stage
before takes its result) and its notes (JSON). A file without it has no
flow.

Since v0.0.131 (spec 029, D21) a stage MAY carry its heat, in a ``thermal``
group (optional, like the flow; the format's version does not change): the
temperature at every node of the mesh (NaN out of the domain of the stage),
per element at its centre the gradient, the flux of heat and the
conductivity tensor (kxx, kyy, kxy; NaN where inactive), the instants of
the stage (its start and the end of every step; one in a steady state) and
the temperature of every history point at each (NaN where the domain is
not); and, as an attribute, its notes (JSON: steady or transient, theta, the
capacity, the steps, the initial field, Picard, the balance, the warnings,
the conditions left out, the adiabatic boundary, the history points). A file
without it has no heat.

Since v0.0.38 (spec 011, D22) a stage solved by the regularized path MAY
carry how (``regularized``, an attribute of its group, JSON: kappa, the
viscous terms, the iterations of the viscous loading, the relaxations, the
overstress before the projection, the residual of the closing, where the
normal path stopped and why, and its increments), and ``failed`` why the
regularized path did not converge either (``regularized``, text). Since
v0.0.184 (spec 038, RF-4) a stage MAY carry how many points ended at the
Mohr-Coulomb apex with psi = 0 (``apex_without_dilatancy``, an integer
attribute of its group; without it, none).
Optional: a file of before has neither, and is read as before.

Since v0.0.27 (spec 009, D14) a file MAY carry the strength reduction, in
``/ssr`` (the format's version does not change: optional, like the rest):
its stage, its settings, the factor, the interval, why it stopped, and the
trials, each in ``/ssr/trials/NNNN`` in the order of the search: its row
(factor, converged, how far it got, its increments...) and, when it
converged, its fields, as those of a stage (``Results.trial`` reads them as
one, so that what reads a stage reads a trial). **The displacement of a
trial is from the start of its stage** (D14; Griffiths and Lane's delta
max of each analysis): the writer subtracts the displacement it started
from. A file without ``/ssr`` is read as before (``ssr`` is None).

* ``Writer``: writes to ``<path>.tmp`` and, at ``finish``, moves it over
  ``<path>`` with ``os.replace`` (D13, the pattern of OGR Slip2D's results
  writer). Stages are added as they come; a write that fails or is left
  unfinished removes the temporary file and leaves the previous ``<path>``
  as it was (RF-2). ``finish`` takes the status: ``complete``, or
  ``incomplete`` / ``cancelled`` with the stage that was not solved and why
  (D7).
* ``read``: opens a file and checks its shape at once (the format, its
  version, every attribute and every field with its size), and only then
  reads, lazily, a stage or a field alone (RF-4). A damaged file, a missing
  field or a later format raise ``ResultsError`` naming what and where;
  nothing is read half way.

h5py (BSD-3-Clause), declared by this program (D8); gzip, the compression
every HDF5 reader has, on the large fields.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import h5py
import numpy as np

from ..engine.analysis import StageOutcome
from ..engine.reference.joint import STATE as JOINT_STATE
from ..engine.reference.solver import Increment, RegularizedRun

FORMAT = "ogr-fem2d-results"
FORMAT_VERSION = 1
COMPLETE, INCOMPLETE, CANCELLED = "complete", "incomplete", "cancelled"
STATUSES = (COMPLETE, INCOMPLETE, CANCELLED)
UNITS_STORED = "m, kN, kPa"
SIGN = "tension positive, lengthening positive (the engine's)"
#: the gzip level (T5: measured on case 005, changelog v0.0.11)
GZIP_LEVEL = 4

HEADER = ("format", "format_version", "written_by", "core", "engine_variant",
          "model_fingerprint", "analysis", "units_stored", "sign_convention", "status",
          "stopped_at", "reason", "n_stages")
MESH = ("nodes", "elements", "element_region", "element_material", "points", "point_element")
STAGE_ATTRS = ("id", "name", "solved", "steps", "tolerance", "cuts")
STAGE_FIELDS = ("displacement", "stress", "strain", "plastic", "active", "removed_nodes",
                "axis_held", "reaction_nodes", "reactions", "history")
#: the tensors whose recovered values a stage may carry (optional)
RECOVERED = ("stress", "strain")
#: the increments of a stage (optional; spec 007, D11): the numbers of each
#: (INCREMENT_COLUMNS) and its status and reason as text
INCREMENTS = ("increments", "increment_status")
INCREMENT_COLUMNS = ("start", "end", "iterations", "searches")
#: the attributes of ``/ssr`` (spec 009, D14) and of each of its trials
SSR_ATTRS = ("stage", "stage_id", "settings", "status", "factor", "lower", "upper", "reason",
             "computed", "batches", "workers", "reduced_elements", "elastic_elements",
             "n_trials")
TRIAL_ATTRS = ("factor", "converged", "solved", "reached", "smallest", "displacement",
               "iterations", "seconds", "failure", "fields")
SSR_STATUSES = (COMPLETE, INCOMPLETE, CANCELLED)
#: the attributes of ``/statistics`` (spec 027, D16) and the rows of its
#: samples, one per calculation; a stage of it, ``stages/NNNN`` with how many
#: samples it counts and whether it has statistics (D6)
STATISTICS_ATTRS = ("method", "samples", "seed", "points", "deviation", "variables", "status",
                    "reason", "workers", "asked")
STATISTICS_ROWS = ("values", "status", "reason", "stages_reached", "largest", "yielded",
                   "factor", "factor_reason", "seconds")
#: written since v0.0.120 (spec 027, D27, D33): the weight of every sample
#: and the folder of the samples kept; a file of before is read without them
#: (the weights 1, no folder)
STATISTICS_OPTIONAL_ROWS = ("weight",)
STATISTICS_OPTIONAL_ATTRS = ("kept",)
STATISTICS_STATUSES = (COMPLETE, CANCELLED)
#: the fields of the heat of a stage (optional; spec 029, D21)
THERMAL_FIELDS = ("temperature", "gradient", "flux", "conductivity", "times", "history")
#: and, when the temperatures strain the model (spec 030, D14), the thermal
#: strain of every integration point since the reference (alpha dT, linear)
THERMAL_OPTIONAL = ("strain", "water")
#: (``water``, spec 033, D15: the unfrozen fraction, the unfrozen water and the ice of
#: every element at its centre, when some material has water)
#: the fields of the flow of a stage (optional; spec 017, D10)
FLOW_FIELDS = ("head", "triangles", "parent", "velocity", "gradient", "kr", "permeability",
               "seepage_nodes", "fixed_nodes", "fixed_flux", "applied_nodes", "applied_flux")
FLOW_INTEGER = ("triangles", "parent", "seepage_nodes", "fixed_nodes", "applied_nodes")
#: the water of every triangle (spec 018, D14), in a file of v0.0.70 on
FLOW_OPTIONAL = ("water_content", "saturation")


class ResultsError(ValueError):
    """A results file that cannot be read as it is, and why."""

    def __init__(self, path, what: str):
        self.path, self.what = Path(path), what
        super().__init__(f"{Path(path).name}: {what}")


@dataclass(frozen=True)
class MeshData:
    nodes: np.ndarray             # (N, 2)
    elements: np.ndarray          # (E, 3 or 6)
    element_region: np.ndarray    # (E,)
    element_material: np.ndarray  # (E,)
    points: np.ndarray            # (P, 2), the engine's order
    point_element: np.ndarray     # (P,)


# ----------------------------------------------------------------- writing
def _big(group, name, data, level):
    data = np.asarray(data)
    if data.size == 0 or level is None:
        return group.create_dataset(name, data=data)
    return group.create_dataset(name, data=data, compression="gzip", compression_opts=level,
                                shuffle=True)


def stress_array(outcome: StageOutcome) -> np.ndarray:
    """The stresses of a stage as (P, 4), NaN at the inactive points."""
    out = np.full((len(outcome.stresses), 4), np.nan)
    for k, s in enumerate(outcome.stresses):
        if s is not None:
            out[k] = s
    return out


def node_table(values, element_material, elements):
    """``(table, at)`` of values per element node (E, n, c): one row per
    node and material, and each element node's row (-1 where NaN, an
    element not active). Refuses values that differ for one node and
    material: they would not come back the same."""
    values = np.asarray(values, dtype=float)
    elements = np.asarray(elements, dtype=np.int64)
    n_el, n_per, comps = values.shape
    live = ~np.isnan(values).all(axis=2)                              # (E, n)
    key = (np.asarray(element_material, dtype=np.int64)[:, None] * (int(elements.max()) + 1)
           + elements)
    keys, first, inverse = np.unique(key[live], return_index=True, return_inverse=True)
    table = values[live][first]
    if not np.array_equal(table[inverse], values[live], equal_nan=True):
        raise ValueError("values that differ for one node and material")
    at = np.full((n_el, n_per), -1, dtype=np.int64)
    at[live] = inverse
    return table, at


def from_node_table(table, at) -> np.ndarray:
    """The values per element node back: ``table[at]``, NaN where -1."""
    out = np.full(at.shape + (table.shape[1],), np.nan)
    live = at >= 0
    out[live] = table[at[live]]
    return out


def _write_beams(g, outcome) -> None:
    """The beams of a stage (spec 013, D13), NaN where one is not installed."""
    forces = outcome.beam_forces
    nb = len(forces)
    on = [f for f in forces if f is not None]
    n_pts = max((len(f.points) for f in on), default=0)
    n_parts = max((len(p) for f in on for p in f.parts), default=0)
    width = max((len(s) for st in outcome.beam_states if st is not None for s in st), default=0)
    ends = np.full((nb, 6), np.nan)
    pts = np.full((nb, n_pts, 5), np.nan)
    parts = np.full((nb, n_pts, n_parts, 2), np.nan)
    states = np.full((nb, n_pts, width), np.nan)
    for j, f in enumerate(forces):
        if f is None:
            continue
        ends[j] = f.ends
        for i, (point, part) in enumerate(zip(f.points, f.parts)):
            pts[j, i] = [float(v) for v in point]
            parts[j, i, :len(part)] = part
        for i, s in enumerate(outcome.beam_states[j] or ()):
            states[j, i, :len(s)] = s
    g.create_dataset("active", data=np.asarray(outcome.beams_active, dtype=np.uint8))
    g.create_dataset("rotations", data=np.asarray(outcome.rotations, dtype=float))
    g.create_dataset("ends", data=ends)
    g.create_dataset("points", data=pts)
    g.create_dataset("parts", data=parts)
    g.create_dataset("states", data=states)
    held = sorted(outcome.rotation_reactions.items())
    g.create_dataset("rotation_reactions", data=np.asarray(held, dtype=float).reshape(len(held), 2))


def _read_beams(g):
    """The beams of a stage as the engine gave them: a dict of the fields of
    StageOutcome (``_write_beams``)."""
    from ..engine.analysis import BeamForces
    active = tuple(bool(v) for v in g["active"][()])
    ends, pts, parts, states = (g[k][()] for k in ("ends", "points", "parts", "states"))
    forces, st = [], []
    for j, on in enumerate(active):
        if not on:
            forces.append(None)
            st.append(None)
            continue
        rows = [r for r in pts[j] if not np.isnan(r[0])]
        forces.append(BeamForces(tuple(float(v) for v in ends[j]),
                                 tuple((float(r[0]), float(r[1]), float(r[2]), float(r[3]),
                                        bool(r[4])) for r in rows),
                                 tuple(tuple((float(a), float(b)) for a, b in parts[j, i]
                                             if not np.isnan(a)) for i in range(len(rows)))))
        st.append([tuple(float(v) for v in states[j, i] if not np.isnan(v))
                   for i in range(len(rows))])
    return dict(rotations=tuple(float(v) for v in g["rotations"][()]), beams_active=active,
                beam_forces=tuple(forces), beam_states=tuple(st),
                rotation_reactions={int(r): float(m) for r, m in g["rotation_reactions"][()]})


def _write_bolts(g, outcome) -> None:
    """The bolts of a stage (spec 014, D13), per metre, NaN where one is
    not installed."""
    forces = outcome.bolt_forces
    nb = len(forces)
    on = [f for f in forces if f is not None]
    n_bars = max((len(f.bars) for f in on), default=0)
    n_int = max((len(f.interface) for f in on), default=0)
    n_pts = max((len(f.points) for f in on), default=0)
    bars = np.full((nb, n_bars, 6), np.nan)
    inter = np.full((nb, n_int, 4), np.nan)
    pts = np.full((nb, n_pts, 2), np.nan)
    states = np.full((nb, n_bars, 8), np.nan)
    for j, f in enumerate(forces):
        if f is None:
            continue
        for i, row in enumerate(f.bars):
            bars[j, i] = [float(v) for v in row]
        for i, row in enumerate(f.interface):
            inter[j, i] = [float(v) for v in row]
        for i, row in enumerate(f.points):
            pts[j, i] = row
        for i, s in enumerate(outcome.bolt_states[j] or ()):
            states[j, i, :len(s)] = s
    g.create_dataset("active", data=np.asarray(outcome.bolts_active, dtype=np.uint8))
    g.create_dataset("bars", data=bars)
    g.create_dataset("interface", data=inter)
    g.create_dataset("points", data=pts)
    g.create_dataset("states", data=states)
    g.create_dataset("displacements", data=np.asarray(outcome.bolt_displacements, dtype=float))


def _read_bolts(g):
    """The bolts of a stage as the engine gave them: a dict of the fields of
    StageOutcome (``_write_bolts``)."""
    from ..engine.analysis import BoltForces
    active = tuple(bool(v) for v in g["active"][()])
    bars, inter, pts, states = (g[k][()] for k in ("bars", "interface", "points", "states"))
    forces, st = [], []
    for j, on in enumerate(active):
        if not on:
            forces.append(None)
            st.append(None)
            continue
        live = [r for r in bars[j] if not np.isnan(r[0])]
        forces.append(BoltForces(
            tuple((float(r[0]), float(r[1]), float(r[2]), bool(r[3]), bool(r[4]), bool(r[5]))
                  for r in live),
            tuple((float(r[0]), float(r[1]), float(r[2]), bool(r[3]))
                  for r in inter[j] if not np.isnan(r[0])),
            tuple((float(r[0]), float(r[1])) for r in pts[j] if not np.isnan(r[0]))))
        st.append([tuple(float(v) for v in states[j, i]) for i in range(len(live))])
    return dict(bolts_active=active, bolt_forces=tuple(forces), bolt_states=tuple(st),
                bolt_displacements=tuple(float(v) for v in g["displacements"][()]))


def _write_joints(g, outcome) -> None:
    """The joints of a stage (spec 015, D8): which joint elements are
    installed, and per element and pair (sigma_n, tau, d_n, d_s, plastic
    slip, mode, marked) and its state, the gap last (spec 053, D3); NaN where
    one is not in the stage."""
    values = outcome.joint_values
    nj = len(values)
    n_pairs = max((len(v) for v in values if v is not None), default=0)
    vals = np.full((nj, n_pairs, 7), np.nan)
    states = np.full((nj, n_pairs, JOINT_STATE), np.nan)
    for j, v in enumerate(values):
        if v is None:
            continue
        for i, row in enumerate(v):
            vals[j, i] = [float(x) for x in row]
        for i, s in enumerate(outcome.joint_states[j] or ()):
            states[j, i, :len(s)] = s
    g.create_dataset("active", data=np.asarray(outcome.joints_active, dtype=np.uint8))
    g.create_dataset("values", data=vals)
    g.create_dataset("states", data=states)


def _read_joints(g):
    """The joints of a stage as the engine gave them (``_write_joints``); a
    file written before v0.0.196 has no gap in its states: nought."""
    active = tuple(bool(v) for v in g["active"][()])
    vals, states = g["values"][()], g["states"][()]
    no_gap = (0.0,) * (JOINT_STATE - states.shape[2])
    values, st = [], []
    for j in range(vals.shape[0]):
        rows = [r for r in vals[j] if not np.isnan(r[0])]
        if not rows:
            values.append(None)
            st.append(None)
            continue
        values.append(tuple((float(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]),
                             int(r[5]), bool(r[6])) for r in rows))
        st.append([tuple(float(v) for v in states[j, i]) + no_gap for i in range(len(rows))])
    return dict(joints_active=active, joint_values=tuple(values), joint_states=tuple(st))


def _write_links(g, outcome) -> None:
    """The links of a stage (spec 016, D6): which are installed, per link
    (N, eps, eps_p, mode, marked) and its state; NaN where one is not."""
    values = outcome.link_values
    vals = np.full((len(values), 5), np.nan)
    states = np.full((len(values), 5), np.nan)
    for k, v in enumerate(values):
        if v is None:
            continue
        vals[k] = [float(x) for x in v]
        states[k] = outcome.link_states[k]
    g.create_dataset("active", data=np.asarray(outcome.links_active, dtype=np.uint8))
    g.create_dataset("values", data=vals)
    g.create_dataset("states", data=states)


def _read_links(g):
    active = tuple(bool(v) for v in g["active"][()])
    vals, states = g["values"][()], g["states"][()]
    values, st = [], []
    for k in range(vals.shape[0]):
        r = vals[k]
        if np.isnan(r[0]):
            values.append(None)
            st.append(None)
            continue
        values.append((float(r[0]), float(r[1]), float(r[2]), int(r[3]), bool(r[4])))
        st.append(tuple(float(v) for v in states[k]))
    return dict(links_active=active, link_values=tuple(values), link_states=tuple(st))


def _write_infinite(g, outcome) -> None:
    """The infinite elements of a stage (spec 016, D3): their forces (their
    state, which a stage that starts from this one needs), and the
    directions of a load no restraint takes."""
    st = outcome.infinite_states
    width = max(len(x) for x in st)
    g.create_dataset("forces", data=np.asarray([tuple(x) + (np.nan,) * (width - len(x))
                                                for x in st], dtype=float))
    g.attrs["unbounded"] = ",".join(outcome.unbounded)


def _read_infinite(g):
    rows = g["forces"][()]
    return dict(infinite_states=tuple(tuple(float(v) for v in r if not np.isnan(v))
                                      for r in rows),
                unbounded=tuple(x for x in str(g.attrs["unbounded"]).split(",") if x))


#: the fields of a dynamic stage (spec 028, D20): per node, two each
DYNAMIC_FIELDS = ("velocity", "acceleration", "largest_displacement", "largest_velocity",
                  "largest_acceleration")
DYNAMIC_ATTRS = ("time", "error", "smallest_step", "largest_step", "notes")


def _write_dynamic(g, d, names, level) -> None:
    """``/stages/NNNN/dynamic`` (spec 028, D20): how it was solved, its
    nodal fields and its histories: the times, and per record and time the
    channels of ``dynamic.CHANNELS`` (the engine's signs), with where each
    record is and its name."""
    from ..engine.dynamic import CHANNELS
    g.attrs["time"], g.attrs["error"] = float(d.time), float(d.error)
    g.attrs["smallest_step"] = float(d.smallest_step)
    g.attrs["largest_step"] = float(d.largest_step)
    g.attrs["notes"] = json.dumps(d.notes)
    for name in DYNAMIC_FIELDS:
        _big(g, name, np.asarray(getattr(d, name), dtype=float).reshape(-1, 2), level)
    _big(g, "times", np.asarray(d.times, dtype=float), level)
    _big(g, "records", np.asarray(d.records, dtype=float), level)
    g.attrs["channels"] = json.dumps(list(CHANNELS)[:np.shape(d.records)[2]])
    points = [] if names is None else list(names)
    g.attrs["points"] = json.dumps([[float(x), float(y), name] for x, y, name in points])


def _write_increments(group, increments) -> None:
    rows = [tuple(getattr(i, name) for name in INCREMENT_COLUMNS) for i in increments]
    group.create_dataset("increments", data=np.asarray(rows, dtype=float)
                         .reshape(len(rows), len(INCREMENT_COLUMNS)))
    text = [(i.status, i.reason) for i in increments]
    group.create_dataset("increment_status", data=np.array(text, dtype=h5py.string_dtype())
                         .reshape(len(text), 2))


def _text(value) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)


def _read_increments(group) -> tuple[Increment, ...]:
    return tuple(Increment(float(n[0]), float(n[1]), _text(t[0]), _text(t[1]), int(n[2]), int(n[3]))
                 for n, t in zip(group["increments"][()], group["increment_status"][()]))


def _increment_problems(group, where: str) -> list[str]:
    """The increments of a stage, when it has them, are as written."""
    have = [name for name in INCREMENTS if name in group]
    if not have:
        return []
    if len(have) != len(INCREMENTS):
        return [f"{where}: '{have[0]}' without the other of {INCREMENTS}"]
    n, t = group["increments"], group["increment_status"]
    if n.ndim != 2 or n.shape[1] != len(INCREMENT_COLUMNS) or t.shape != (n.shape[0], 2):
        return [f"{where}: 'increments' has shape {n.shape} and 'increment_status' {t.shape}"]
    return []


@dataclass(frozen=True)
class Failed:
    """How far the stage that stopped a calculation got (spec 007, D2)."""
    reached: float
    smallest: float
    increments: tuple[Increment, ...]
    history: tuple[tuple[int, int, float], ...]
    #: why the regularized path did not converge either (spec 011, D18), or
    #: None when it was not tried (or in a file of before the v0.0.38)
    regularized: str | None = None


def run_dict(run: RegularizedRun) -> dict:
    """A RegularizedRun as the file keeps it (JSON)."""
    out = run._asdict()
    out["viscosities"] = list(run.viscosities)
    out["normal_increments"] = [list(i) for i in run.normal_increments]
    return out


def run_from(d: dict) -> RegularizedRun:
    """The RegularizedRun of ``run_dict``."""
    return RegularizedRun(**{**d, "viscosities": tuple(d["viscosities"]),
                             "normal_increments": tuple(Increment(*i)
                                                        for i in d["normal_increments"])})


@dataclass(frozen=True)
class SsrTrial:
    """A trial of ``/ssr``, its row (strength_reduction.Row, the number
    of its increments instead of them) and whether it has fields."""
    index: int
    factor: float
    converged: bool
    solved: bool
    reached: float
    smallest: float | None
    displacement: float | None
    iterations: int
    increments: int
    seconds: float
    failure: str
    fields: bool
    #: whether the trial went by the regularized path (spec 011, D21);
    #: False in a file of before the v0.0.39
    regularized: bool = False
    #: why it did not converge (strength_reduction.CAUSES) and where it
    #: stopped (spec 038, D25, D31); "" and None in a file of before the
    #: v0.0.188
    cause: str = ""
    place: tuple[float, float] | None = None
    element: int | None = None


@dataclass(frozen=True)
class Ssr:
    """The strength reduction of a results file (spec 009, D14)."""
    stage: int
    stage_id: str
    settings: dict
    status: str
    factor: float | None
    interval: tuple[float | None, float | None]
    reason: str
    computed: int
    batches: int
    workers: int
    reduced_elements: int
    elastic_elements: int
    trials: tuple[SsrTrial, ...]
    #: the iterations allowed per increment in the stage of the SSR, and how
    #: many elements change their law in it (spec 038, D31, D28); None in a
    #: file of before the v0.0.186
    max_iterations: int | None = None
    material_changes: int | None = None
    #: the stretches of the surface of the ground held in that stage (spec
    #: 042, D3): (start, end, components) each; () with none, and in a file of
    #: before the v0.0.213
    fixed_surface: tuple = ()

    @property
    def warnings(self) -> tuple[str, ...]:
        """What the factor may owe to something else than the failure of
        the ground (rule 12): ``by_the_cap``, ``local``, ``material_changes``,
        ``fixed_surface``."""
        return tuple(k for k in ("by_the_cap", "local", "material_changes", "fixed_surface")
                     if getattr(self, k))

    @property
    def closing(self) -> SsrTrial | None:
        """The trial that closes the critical interval: the smallest factor
        that did not converge."""
        return min((t for t in self.trials if not t.converged), key=lambda t: t.factor,
                   default=None)

    @property
    def by_the_cap(self) -> bool:
        """The closing trial used up the iterations allowed (spec 038,
        D31): the factor may be that of the cap and not of the failure."""
        return self.closing is not None and self.closing.cause == "iterations"

    @property
    def local(self) -> SsrTrial | None:
        """A trial that says where, when every trial that did not converge
        (two at least) stopped at a point of the same element that could not
        be updated (spec 038, D25): the factor may be that of the element
        and not of a mechanism. None otherwise."""
        failed = [t for t in self.trials if not t.converged]
        same = {t.element if t.cause == "point" else None for t in failed}
        return failed[0] if len(failed) > 1 and len(same) == 1 and None not in same else None


def _write_materials(group, materials) -> None:
    """The dataset ``materials`` of ``group``: one row of the engine's
    material table per entry of ``materials`` (a law, or its row already
    made); with the families of every jointed rock (spec 025, D13), which
    its row cannot hold, as the JSON attribute ``families`` (one entry per
    row, null for the others)."""
    from ..engine import interface
    from ..engine.reference import jointed_rock as jr
    rows, extra = [], []
    for x in materials:
        if hasattr(x, "table_row"):
            rows.append(interface.material_row(x))
            extra.append(jr.families_data(x))
        else:
            rows.append(x)
            extra.append(None)
    d = group.create_dataset("materials", data=np.asarray(rows, dtype=float))
    if any(e is not None for e in extra):
        d.attrs["families"] = json.dumps(extra)


def _read_materials(dataset) -> list:
    """The laws of a dataset ``materials`` (``_write_materials``): each
    from its row, a jointed rock with its families."""
    from ..engine.reference import jointed_rock as jr
    from ..engine.reference import solver
    laws = [solver._material_of(row) for row in dataset[()]]
    if "families" in dataset.attrs:
        extra = json.loads(str(dataset.attrs["families"]))
        laws = [jr.with_families(law, e) if e is not None else law
                for law, e in zip(laws, extra)]
    return laws


class Writer:
    """``with Writer(path, ...) as w: w.add_stage(...); w.finish(status)``."""

    def __init__(self, path, *, written_by: str, core: str, engine_variant: str,
                 model_fingerprint: str, analysis: str, mesh: MeshData,
                 deciding: list[tuple[str, object, str]], level: int = GZIP_LEVEL,
                 materials=None, beams=None, bolts=None, joints=None, links=None,
                 history_points=None):
        self.path = Path(path)
        #: (x, y, name) of every history point of the dynamic stages (spec 028)
        self.records = history_points
        self.tmp = self.path.with_name(self.path.name + ".tmp")
        self.level = level
        self.n = 0
        self.done = False
        self._last = None
        self.f = h5py.File(self.tmp, "w")
        try:
            a = self.f.attrs
            a["format"], a["format_version"] = FORMAT, FORMAT_VERSION
            a["written_by"], a["core"], a["engine_variant"] = written_by, core, engine_variant
            a["model_fingerprint"], a["analysis"] = model_fingerprint, analysis
            a["units_stored"], a["sign_convention"] = UNITS_STORED, SIGN
            a["status"], a["stopped_at"], a["reason"], a["n_stages"] = INCOMPLETE, -1, "", 0
            rows = [(str(what), json.dumps(value, ensure_ascii=False), str(why))
                    for what, value, why in deciding]
            self.f.create_dataset("deciding", data=np.array(rows, dtype=h5py.string_dtype())
                                  .reshape(len(rows), 3))
            if beams is not None and len(beams[0]):
                # the beams of the liners (spec 013, D13): their nodes and liners
                b = self.f.create_group("beams")
                b.create_dataset("nodes", data=np.asarray(beams[0], dtype=np.int64))
                b.create_dataset("liner", data=np.asarray(beams[1], dtype=np.int64))
            if bolts is not None and len(bolts):
                # the bolts (spec 014, D13): head, tail and spacing of each
                b = self.f.create_group("bolts")
                b.create_dataset("head_tail_spacing", data=np.asarray(bolts, dtype=float)
                                 .reshape(len(bolts), 5))
            if joints is not None and len(joints):
                # the joints (spec 015, D8): per joint element, the joint of the
                # model, its place along it, its corners and its pairs
                jg = self.f.create_group("joints")
                jg.create_dataset("elements", data=np.asarray(joints, dtype=float)
                                  .reshape(len(joints), 7))
            if links is not None and len(links):
                # the links (spec 016, D6): per link, its owner and its two ends
                lg = self.f.create_group("links")
                lg.create_dataset("links", data=np.asarray(links, dtype=float)
                                  .reshape(len(links), 5))
            if materials is not None:
                # the engine's material table (interface.MATERIAL_COLUMNS), one row
                # per material: the laws the results compute with (spec 008, D10);
                # with what a row cannot hold (spec 025, D13) beside it
                _write_materials(self.f, materials)
            g = self.f.create_group("mesh")
            _big(g, "nodes", np.asarray(mesh.nodes, dtype=float), level)
            _big(g, "elements", np.asarray(mesh.elements, dtype=np.int64), level)
            for name in MESH[2:]:
                dtype = float if name == "points" else np.int64
                _big(g, name, np.asarray(getattr(mesh, name), dtype=dtype), level)
            self.f.create_group("stages")
        except BaseException:
            self._drop()
            raise

    def add_stage(self, stage_id: str, name: str, outcome: StageOutcome, strain,
                  joint_water=None) -> None:
        """A stage; ``joint_water``, the pore pressure at every point of every
        joint element and XFEM stretch (``analysis.joint_pressures``), None
        for one that is not in the stage (spec 040, D37)."""
        g = self.f["stages"].create_group(f"{self.n:04d}")
        self._write_stage(g, stage_id, name, outcome, strain)
        if joint_water is not None and "joints" in g:
            n = g["joints/values"].shape[1]
            p = np.full((len(joint_water), n), np.nan)
            for j, row in enumerate(joint_water):
                if row is not None:
                    p[j, :len(row)] = row
            g["joints"].create_dataset("pressure", data=p)
        self._last = g
        self.n += 1
        self.f.attrs["n_stages"] = self.n

    def _write_stage(self, g, stage_id, name, outcome: StageOutcome, strain, start=None) -> None:
        """The fields of a stage (or of a trial of the SSR, with its
        displacement from ``start``) in the group ``g``."""
        g.attrs["id"], g.attrs["name"] = stage_id, name
        g.attrs["solved"], g.attrs["steps"] = int(outcome.solved), int(outcome.steps)
        g.attrs["tolerance"], g.attrs["cuts"] = float(outcome.tolerance), int(outcome.cuts)
        lvl = self.level
        u = np.asarray(outcome.displacement, dtype=float)
        if start is not None:
            u = u - np.asarray(start, dtype=float)
        _big(g, "displacement", u.reshape(-1, 2), lvl)
        _big(g, "stress", stress_array(outcome), lvl)
        _big(g, "strain", np.asarray(strain, dtype=float), lvl)
        _big(g, "plastic", np.asarray(outcome.plastic, dtype=np.uint8), lvl)
        _big(g, "active", np.asarray(outcome.active, dtype=np.uint8), lvl)
        g.create_dataset("removed_nodes", data=np.asarray(outcome.removed_nodes, dtype=np.int64))
        g.create_dataset("axis_held", data=np.asarray(outcome.axis_held, dtype=np.int64))
        nodes = sorted(outcome.reactions)
        g.create_dataset("reaction_nodes", data=np.asarray(nodes, dtype=np.int64))
        g.create_dataset("reactions", data=np.asarray([outcome.reactions[n] for n in nodes],
                                                      dtype=float).reshape(len(nodes), 2))
        g.create_dataset("history", data=np.asarray(outcome.history, dtype=float)
                         .reshape(len(outcome.history), 3))
        _write_increments(g, outcome.increments)
        if getattr(outcome, "regularized", None) is not None:
            g.attrs["regularized"] = json.dumps(run_dict(outcome.regularized))
        if getattr(outcome, "apex_without_dilatancy", 0):
            g.attrs["apex_without_dilatancy"] = int(outcome.apex_without_dilatancy)
        g.attrs["brittle_repeats"] = int(getattr(outcome, "repeats", 0))
        # the construction of the stage (spec 012, D10), when there is any
        if outcome.entered_nodes or outcome.entered_elements:
            g.create_dataset("entered_nodes", data=np.asarray(outcome.entered_nodes,
                                                              dtype=np.int64))
            g.create_dataset("entered_elements", data=np.asarray(outcome.entered_elements,
                                                                 dtype=np.int64))
        if outcome.held is not None:
            _big(g, "held", np.asarray(outcome.held, dtype=float), lvl)
        if getattr(outcome, "beam_forces", ()):
            _write_beams(g.create_group("beams"), outcome)
        if getattr(outcome, "bolt_forces", ()):
            _write_bolts(g.create_group("bolts"), outcome)
        if getattr(outcome, "joint_values", ()):
            _write_joints(g.create_group("joints"), outcome)
        if getattr(outcome, "link_values", ()):
            _write_links(g.create_group("links"), outcome)
        if getattr(outcome, "infinite_states", ()):
            _write_infinite(g.create_group("infinite"), outcome)
        if outcome.pore_pressures is not None:
            _big(g, "pore_pressure", np.asarray([np.nan if p is None else p
                                                  for p in outcome.pore_pressures], dtype=float),
                 lvl)
        if getattr(outcome, "excess_nodes", None) is not None:
            # the pore water of spec 019 (D11)
            _big(g, "excess_nodes", np.asarray(outcome.excess_nodes, dtype=float), lvl)
            _big(g, "excess_pressure", np.asarray([np.nan if p is None else p
                                                    for p in outcome.excess_points], dtype=float),
                 lvl)
            _big(g, "coupled", np.asarray(outcome.coupled, dtype=np.uint8), lvl)
            g.attrs["duration"] = float(outcome.duration)
            g.attrs["theta"] = float(outcome.theta)
            if getattr(outcome, "excess_volume", None) is not None:      # spec 041, D7
                g.attrs["excess_volume"] = np.asarray(outcome.excess_volume, dtype=float)
        if getattr(outcome, "dynamic", None) is not None:
            _write_dynamic(g.create_group("dynamic"), outcome.dynamic, self.records, lvl)
        if outcome.modes:
            _big(g, "mode", np.asarray(outcome.modes, dtype=np.uint8), lvl)
            width = max((len(s) for s in outcome.states if s is not None), default=0)
            _big(g, "state", np.asarray([s if s is not None else (np.nan,) * width
                                         for s in outcome.states], dtype=float)
                 .reshape(len(outcome.states), width), lvl)

    def add_flow(self, flow: dict) -> None:
        """The flow of the stage just added (spec 017, D10): ``flow`` holds
        FLOW_FIELDS as arrays and ``converged``, ``iterations``,
        ``solved_in`` and ``notes`` (results/flow.as_stored makes it)."""
        g = self._last.create_group("flow")
        for name in FLOW_FIELDS:
            dtype = np.int64 if name in FLOW_INTEGER else float
            _big(g, name, np.asarray(flow[name], dtype=dtype), self.level)
        for name in FLOW_OPTIONAL:
            if flow.get(name) is not None:
                _big(g, name, np.asarray(flow[name], dtype=float), self.level)
        g.attrs["converged"], g.attrs["iterations"] = int(flow["converged"]), int(
            flow["iterations"])
        g.attrs["solved_in"] = int(flow["solved_in"])
        g.attrs["notes"] = json.dumps(flow["notes"], ensure_ascii=False)

    def add_thermal(self, heat: dict) -> None:
        """The heat of the stage just added (spec 029, D21): ``heat`` holds
        THERMAL_FIELDS as arrays and ``notes`` (results/thermal.as_stored)."""
        g = self._last.create_group("thermal")
        for name in THERMAL_FIELDS:
            _big(g, name, np.asarray(heat[name], dtype=float), self.level)
        for name in THERMAL_OPTIONAL:                    # spec 030
            if heat.get(name) is not None:
                _big(g, name, np.asarray(heat[name], dtype=float), self.level)
        g.attrs["notes"] = json.dumps(heat["notes"], ensure_ascii=False)

    def add_ssr(self, stage: int, stage_id: str, settings: dict, workers: int,
                reduced_elements: int, elastic_elements: int,
                max_iterations: int | None = None, material_changes: int | None = None,
                fixed_surface=()) -> None:
        """Open ``/ssr`` (spec 009, D14): the stage it was done on and its
        settings; ``incomplete`` until ``finish_ssr``. Optional (spec 038,
        D31, D28): the iterations allowed per increment in that stage and how
        many elements change their law in it; and the stretches of the
        surface of the ground held in it (spec 042, D3)."""
        g = self.f.create_group("ssr")
        a = g.attrs
        a["stage"], a["stage_id"], a["settings"] = int(stage), stage_id, json.dumps(settings)
        a["status"], a["factor"], a["lower"], a["upper"], a["reason"] = (
            INCOMPLETE, np.nan, np.nan, np.nan, "")
        a["computed"], a["batches"], a["workers"] = 0, 0, int(workers)
        a["reduced_elements"], a["elastic_elements"] = int(reduced_elements), int(elastic_elements)
        a["n_trials"] = 0
        for k, v in (("max_iterations", max_iterations), ("material_changes", material_changes)):
            if v is not None:
                a[k] = int(v)
        if fixed_surface:
            a["fixed_surface"] = json.dumps(fixed_surface)
        g.create_group("trials")

    def add_ssr_trial(self, stage_id: str, row, seconds: float, outcome=None, strain=None,
                      start=None, materials=None, element_material=None) -> int:
        """One trial of ``/ssr`` (``strength_reduction.Row``) and, when it
        converged, its fields: its displacement from ``start``, the
        displacement its stage started from; and the laws it was solved
        with (the engine's material table of the trial, its reduced laws
        and elastic copies, and the material of every element), which its
        strength factor needs. Returns its index."""
        s = self.f["ssr"]
        j = int(s.attrs["n_trials"])
        g = s["trials"].create_group(f"{j:04d}")
        if outcome is not None:
            self._write_stage(g, stage_id, f"F = {row.factor:.6g}", outcome, strain, start)
        else:
            _write_increments(g, row.increments)
        a = g.attrs
        a["factor"], a["converged"], a["solved"] = float(row.factor), int(row.converged), int(row.solved)
        a["reached"] = float(row.reached)
        a["smallest"] = np.nan if row.smallest is None else float(row.smallest)
        a["displacement"] = np.nan if row.displacement is None else float(row.displacement)
        a["iterations"], a["seconds"] = int(row.iterations), float(seconds)
        a["failure"], a["fields"] = row.failure, int(outcome is not None)
        # not "regularized": a trial with fields keeps there, as a stage, how
        # its stage went by the path (_write_stage)
        a["by_regularized_path"] = int(row.regularized)
        if row.cause:                                    # spec 038, D25 and D31
            a["cause"] = row.cause
            if row.place is not None:
                a["place"] = np.asarray(row.place, dtype=float)
            if row.element is not None:
                a["element"] = int(row.element)
        if materials is not None:
            _write_materials(g, materials)
            g.create_dataset("element_material", data=np.asarray(element_material,
                                                                 dtype=np.int64))
        self._last = g
        s.attrs["n_trials"] = j + 1
        return j

    def finish_ssr(self, status: str, factor=None, interval=(None, None), reason: str = "",
                   computed: int = 0, batches: int = 0) -> None:
        """Close ``/ssr``: the factor (None when there is none), the
        interval, why the search stopped (strength_reduction's reasons), how
        many trials were computed in how many batches; or cancelled."""
        if status not in SSR_STATUSES:
            raise ValueError(f"status {status!r} is not one of {SSR_STATUSES}")
        a = self.f["ssr"].attrs
        nan = lambda v: np.nan if v is None else float(v)
        a["status"], a["factor"], a["reason"] = status, nan(factor), reason
        a["lower"], a["upper"] = nan(interval[0]), nan(interval[1])
        a["computed"], a["batches"] = int(computed), int(batches)

    def add_statistics(self, attrs: dict, rows: dict, stages: list) -> None:
        """``/statistics`` (spec 027, D16): its attributes (STATISTICS_ATTRS;
        a list or a dict as JSON), the rows of its samples (STATISTICS_ROWS,
        text as text) and, per stage, None (no sample reached it) or
        ``(n, given, arrays)``: the samples it counts, whether it has
        statistics, and its arrays by their path in the stage's group
        (``points/<quantity>/mean``...)."""
        if attrs.get("status") not in STATISTICS_STATUSES:
            raise ValueError(f"status {attrs.get('status')!r} is not one of "
                             f"{STATISTICS_STATUSES}")
        g = self.f.create_group("statistics")
        for k in STATISTICS_ATTRS + STATISTICS_OPTIONAL_ATTRS:
            if k not in attrs:
                continue
            v = attrs[k]
            g.attrs[k] = json.dumps(v) if isinstance(v, (list, dict, tuple)) else v
        for k in STATISTICS_ROWS + STATISTICS_OPTIONAL_ROWS:
            if k not in rows:
                continue
            v = rows[k]
            if k in ("status", "reason", "factor_reason"):
                g.create_dataset(k, data=np.array(list(v), dtype=h5py.string_dtype()))
            else:
                g.create_dataset(k, data=np.asarray(v))
        sg = g.create_group("stages")
        for k, stage in enumerate(stages):
            if stage is None:
                continue
            n, given, arrays = stage
            h = sg.create_group(f"{k:04d}")
            h.attrs["n"], h.attrs["given"] = int(n), int(given)
            for path, data in arrays.items():
                _big(h, path, np.asarray(data, dtype=float), self.level)

    def add_failed(self, reached: float, smallest: float, increments, history,
                   regularized: str | None = None) -> None:
        """How far the stage that did not converge got (the one ``finish``
        will name): the stage itself is not written. ``regularized``: why
        the regularized path did not converge either (spec 011)."""
        g = self.f.create_group("failed")
        g.attrs["reached"], g.attrs["smallest"] = float(reached), float(smallest)
        if regularized is not None:
            g.attrs["regularized"] = str(regularized)
        _write_increments(g, increments)
        g.create_dataset("history", data=np.asarray(history, dtype=float).reshape(len(history), 3))

    def add_recovered(self, kind: str, values, source, notes: dict, method: str,
                      element_material, elements) -> None:
        """The recovered values of ``kind`` of the stage last added, marked
        with the method that gave them: once per node and material (``table``,
        K x 4) and, per element node, its row (``at``, -1 for an element not
        active). A node has one value per material (recovery, D5), so the
        values per element node are ``table[at]``, the same bits. Case 005,
        measured: the file is 6.1 MB without them, 12.6 MB with them per
        element node, 8.9 MB so."""
        if kind not in RECOVERED:
            raise ValueError(f"no recovered {kind!r}; a stage may have {', '.join(RECOVERED)}")
        table, at = node_table(values, element_material, elements)
        g = self._last.require_group("recovered").create_group(kind)
        g.attrs["method"], g.attrs["notes"] = method, json.dumps(notes)
        _big(g, "table", table, self.level)
        _big(g, "at", at, self.level)
        _big(g, "source", np.asarray(source, dtype=np.int8), self.level)

    def finish(self, status: str = COMPLETE, stopped_at: int | None = None,
               reason: str = "") -> Path:
        if status not in STATUSES:
            raise ValueError(f"status {status!r} is not one of {STATUSES}")
        if (status == COMPLETE) != (stopped_at is None):
            raise ValueError("a complete calculation has no stage where it stopped, and an "
                             "incomplete or cancelled one has")
        a = self.f.attrs
        a["status"], a["stopped_at"], a["reason"] = status, -1 if stopped_at is None else stopped_at, reason
        self.f.close()
        os.replace(self.tmp, self.path)
        self.done = True
        return self.path

    def _drop(self) -> None:
        try:
            self.f.close()
        except Exception:  # noqa: BLE001 - the file may be half made
            pass
        self.tmp.unlink(missing_ok=True)

    def __enter__(self):
        return self

    def __exit__(self, kind, value, tb):
        if not self.done:
            self._drop()
        return False


# ----------------------------------------------------------------- reading
@dataclass(frozen=True)
class Header:
    format_version: int
    written_by: str
    core: str
    engine_variant: str
    model_fingerprint: str
    analysis: str
    units_stored: str
    sign_convention: str
    status: str
    stopped_at: int | None
    reason: str
    n_stages: int


def _shape_problems(f, n_stages: int) -> list[str]:
    out = []
    if "deciding" not in f:
        out.append("no 'deciding'")
    if "mesh" not in f:
        return out + ["no group 'mesh'"]
    m = f["mesh"]
    for name in MESH:
        if name not in m:
            out.append(f"mesh: no '{name}'")
    if out:
        return out
    n_nodes, n_el, n_pt = m["nodes"].shape[0], m["elements"].shape[0], m["points"].shape[0]
    sizes = {"nodes": (n_nodes, 2), "element_region": (n_el,), "element_material": (n_el,),
             "points": (n_pt, 2), "point_element": (n_pt,)}
    for name, shape in sizes.items():
        if m[name].shape != shape:
            out.append(f"mesh: '{name}' has shape {m[name].shape}, not {shape}")
    if "stages" not in f:
        return out + ["no group 'stages'"]
    if "failed" in f:
        g = f["failed"]
        if any(a not in g.attrs for a in ("reached", "smallest")) or "history" not in g \
                or any(name not in g for name in INCREMENTS):
            out.append("'failed' is not as written")
        else:
            out += _increment_problems(g, "failed")
    sizes = (n_nodes, n_el, n_pt, m["elements"].shape[1])
    for k in range(n_stages):
        key = f"{k:04d}"
        if key not in f["stages"]:
            out.append(f"no stage {key}")
            continue
        out += _stage_problems(f["stages"][key], f"stage {key}", sizes)
    if "ssr" in f:
        out += _ssr_problems(f["ssr"], sizes)
    if "statistics" in f:
        out += _statistics_problems(f["statistics"])
    return out


def _statistics_problems(g) -> list[str]:
    """``/statistics`` as written (spec 027, D16)."""
    out = [f"statistics: no attribute '{a}'" for a in STATISTICS_ATTRS if a not in g.attrs]
    out += [f"statistics: no '{r}'" for r in STATISTICS_ROWS if r not in g]
    if out:
        return out
    if _text(g.attrs["status"]) not in STATISTICS_STATUSES:
        out.append(f"statistics: status {g.attrs['status']!r} is not one of "
                   f"{STATISTICS_STATUSES}")
    n = g["values"].shape[0]
    for r in STATISTICS_ROWS:
        if g[r].shape[0] != n:
            out.append(f"statistics: '{r}' has {g[r].shape[0]} rows, not {n}")
    if "stages" not in g:
        out.append("statistics: no group 'stages'")
    else:
        for key, h in g["stages"].items():
            if "n" not in h.attrs or "given" not in h.attrs:
                out.append(f"statistics, stage {key}: no 'n' or 'given'")
    return out


def _stage_problems(g, where: str, sizes) -> list[str]:
    """The fields of a stage, or of a trial of the SSR, as written."""
    n_nodes, n_el, n_pt, n_per = sizes
    out = [f"{where}: no attribute '{a}'" for a in STAGE_ATTRS if a not in g.attrs]
    missing = [name for name in STAGE_FIELDS if name not in g]
    out += [f"{where}: no '{name}'" for name in missing]
    if missing:
        return out
    want = {"displacement": (n_nodes, 2), "stress": (n_pt, 4), "plastic": (n_pt,),
            "active": (n_el,)}
    for name, shape in want.items():
        if g[name].shape != shape:
            out.append(f"{where}: '{name}' has shape {g[name].shape}, not {shape}")
    out += _increment_problems(g, where)
    if ("mode" in g) != ("state" in g):
        out.append(f"{where}: 'mode' and 'state' go together")
    elif "mode" in g and (g["mode"].shape != (n_pt,) or g["state"].shape[0] != n_pt):
        out.append(f"{where}: 'mode' or 'state' is not one per integration point")
    if "dynamic" in g:
        d = g["dynamic"]
        if any(n not in d for n in DYNAMIC_FIELDS + ("times", "records")) or any(
                a not in d.attrs for a in DYNAMIC_ATTRS + ("channels", "points")):
            out.append(f"{where}: 'dynamic' is not as written")
        elif any(d[n].shape != (n_nodes, 2) for n in DYNAMIC_FIELDS) \
                or d["records"].ndim != 3 or d["records"].shape[1] != d["times"].shape[0]:
            out.append(f"{where}: 'dynamic' has fields of another shape")
    if "thermal" in g:
        tg = g["thermal"]
        if any(name not in tg for name in THERMAL_FIELDS) or "notes" not in tg.attrs:
            out.append(f"{where}: 'thermal' is not as written")
        elif tg["temperature"].shape != (n_nodes,) or tg["gradient"].shape != (n_el, 2) \
                or tg["flux"].shape != (n_el, 2) or tg["conductivity"].shape != (n_el, 3) \
                or tg["history"].ndim != 2 or tg["history"].shape[0] != tg["times"].shape[0] \
                or ("strain" in tg and tg["strain"].shape != (n_pt,)) \
                or ("water" in tg and tg["water"].shape != (n_el, 3)):
            out.append(f"{where}: 'thermal' has fields of another shape")
    if "pore_pressure" in g and g["pore_pressure"].shape != (n_pt,):
        out.append(f"{where}: 'pore_pressure' is not one per integration point")
    if "flow" in g:
        fg = g["flow"]
        if any(name not in fg for name in FLOW_FIELDS) or any(
                a not in fg.attrs for a in ("converged", "iterations", "solved_in", "notes")):
            out.append(f"{where}: 'flow' is not as written")
        elif fg["head"].shape != (n_nodes,) or fg["triangles"].ndim != 2                 or fg["velocity"].shape != (fg["triangles"].shape[0], 2):
            out.append(f"{where}: 'flow' has the shapes {fg['head'].shape}, "
                       f"{fg['triangles'].shape}, {fg['velocity'].shape}")
    if g["strain"].shape[0] != n_pt or g["strain"].shape[1:] not in ((3,), (4,)):
        out.append(f"{where}: 'strain' has shape {g['strain'].shape}")
    for kind in (g["recovered"] if "recovered" in g else ()):
        r = g["recovered"][kind]
        if kind not in RECOVERED or "method" not in r.attrs or "notes" not in r.attrs \
                or any(name not in r for name in ("table", "at", "source")):
            out.append(f"{where}: 'recovered/{kind}' is not as written")
        elif r["at"].shape != (n_el, n_per) or r["source"].shape != (n_el, n_per) \
                or r["table"].ndim != 2 or r["table"].shape[1] != 4:
            out.append(f"{where}: 'recovered/{kind}' has shape {r['table'].shape}, "
                       f"{r['at'].shape}")
    return out


def _ssr_problems(s, sizes) -> list[str]:
    """``/ssr`` as written (spec 009, D14)."""
    out = [f"ssr: no attribute '{a}'" for a in SSR_ATTRS if a not in s.attrs]
    if out or "trials" not in s:
        return out + ([] if "trials" in s else ["ssr: no group 'trials'"])
    if str(s.attrs["status"]) not in SSR_STATUSES:
        out.append(f"ssr: status {s.attrs['status']!r} is not one of {SSR_STATUSES}")
    for j in range(int(s.attrs["n_trials"])):
        key = f"{j:04d}"
        if key not in s["trials"]:
            out.append(f"ssr: no trial {key}")
            continue
        g = s["trials"][key]
        where = f"ssr, trial {key}"
        missing = [a for a in TRIAL_ATTRS if a not in g.attrs]
        if missing:
            out += [f"{where}: no attribute '{a}'" for a in missing]
            continue
        if int(g.attrs["fields"]):
            out += _stage_problems(g, where, sizes)
        elif any(name not in g for name in INCREMENTS):
            out.append(f"{where}: no increments")
        else:
            out += _increment_problems(g, where)
    return out


@dataclass(frozen=True)
class StatisticsData:
    """``/statistics`` of a results file (spec 027, D16): its attributes,
    the rows of its samples (STATISTICS_ROWS, as arrays; text as str) and,
    per stage that has a group, (n, given, the paths of its arrays). The
    arrays of a stage are read when asked (``Results.statistic``)."""
    attrs: dict
    rows: dict
    stages: dict


class Results:
    """An opened results file: its header, and its mesh, stages and fields
    read when asked for. Every read opens and closes the file."""

    def __init__(self, path, header: Header, deciding: tuple):
        self.path, self.header, self.deciding = Path(path), header, deciding
        self._mesh: MeshData | None = None

    def _open(self):
        return h5py.File(self.path, "r")

    @property
    def n_stages(self) -> int:
        return self.header.n_stages

    def mesh(self) -> MeshData:
        if self._mesh is None:
            with self._open() as f:
                m = f["mesh"]
                self._mesh = MeshData(*(m[name][()] for name in MESH))
        return self._mesh

    def laws(self) -> list | None:
        """The engine's law of every material (spec 008, D10), from the
        material table the calculation wrote; None for a file of before
        v0.0.20."""
        from ..engine.reference import solver
        with self._open() as f:
            if "materials" not in f:
                return None
            return _read_materials(f["materials"])

    def law_index(self) -> np.ndarray:
        """The row of ``laws()`` of every element: its material."""
        return self.mesh().element_material

    def stage_info(self, k: int) -> dict:
        self._check_stage(k)
        with self._open() as f:
            a = f[self._key(k)].attrs
            return {"id": str(a["id"]), "name": str(a["name"]), "solved": bool(a["solved"]),
                    "steps": int(a["steps"]), "tolerance": float(a["tolerance"]),
                    "cuts": int(a["cuts"])}

    def increments(self, k: int) -> tuple[Increment, ...] | None:
        """Every increment tried in stage ``k`` (spec 007, D11); None in a
        file of before the v0.0.17, which did not keep them."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_increments(g) if "increments" in g else None

    def regularized(self, k: int) -> RegularizedRun | None:
        """How stage ``k`` went by the regularized path (spec 011, D22), or
        None when it did not (or in a file of before the v0.0.38)."""
        self._check_stage(k)
        with self._open() as f:
            a = f[self._key(k)].attrs
            return run_from(json.loads(a["regularized"])) if "regularized" in a else None

    def apex_without_dilatancy(self, k: int) -> int:
        """The points that ended stage ``k`` at the Mohr-Coulomb apex with
        psi = 0 (spec 038, RF-4); 0 too in a file of before the v0.0.184,
        whose engine refused that return."""
        self._check_stage(k)
        with self._open() as f:
            return int(f[self._key(k)].attrs.get("apex_without_dilatancy", 0))

    def brittle_repeats(self, k: int) -> int | None:
        """The increments of stage ``k`` solved again by the brittle drop
        (spec 040, D34); None in a file of before v0.0.207."""
        self._check_stage(k)
        with self._open() as f:
            n = f[self._key(k)].attrs.get("brittle_repeats")
            return None if n is None else int(n)

    def solution(self, k: int) -> dict:
        """How stage ``k`` was solved: its ``stage_info`` and, when the file
        keeps its increments, how many converged (``increments``), how many
        of them at the rounding floor and not within the tolerance
        (``at_floor``, spec 007, D12), the most iterations one took
        (``most_iterations``) and the extra residuals of the line search
        (``searches``); ``increments`` is None in a file of before."""
        out = dict(self.stage_info(k), increments=None, at_floor=0, most_iterations=0, searches=0)
        out["apex_without_dilatancy"] = self.apex_without_dilatancy(k)
        out["brittle_repeats"] = self.brittle_repeats(k)
        run = self.regularized(k)
        out["regularized"] = None if run is None else {
            key: value for key, value in run_dict(run).items() if key != "normal_increments"}
        tried = self.increments(k)
        if tried is not None:
            kept = [i for i in tried if i.status in ("converged", "floor")]
            out.update(increments=len(kept), at_floor=sum(i.status == "floor" for i in kept),
                       most_iterations=max((i.iterations for i in tried), default=0),
                       searches=sum(i.searches for i in tried))
        return out

    def failed(self) -> Failed | None:
        """How far the stage that stopped the calculation got, when it was a
        stage that did not converge; None otherwise."""
        with self._open() as f:
            if "failed" not in f:
                return None
            g = f["failed"]
            return Failed(float(g.attrs["reached"]), float(g.attrs["smallest"]),
                          _read_increments(g),
                          tuple((int(i), int(j), float(r)) for i, j, r in g["history"][()]),
                          str(g.attrs["regularized"]) if "regularized" in g.attrs else None)

    def field(self, k: int, name: str) -> np.ndarray:
        """One field of stage ``k`` (STAGE_FIELDS), read alone."""
        self._check_stage(k)
        if name not in STAGE_FIELDS:
            raise KeyError(f"no field {name!r}; a stage has {', '.join(STAGE_FIELDS)}")
        with self._open() as f:
            return f[self._key(k)][name][()]

    def modes(self, k: int) -> np.ndarray | None:
        """The mode of failure of every point of stage ``k`` (spec 008,
        D11), or None for a file of before v0.0.20."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return g["mode"][()] if "mode" in g else None

    def pore_pressure(self, k: int) -> np.ndarray | None:
        """The pore pressure of every point of stage ``k`` (spec 010, D12;
        NaN where inactive), or None for a stage without water."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return g["pore_pressure"][()] if "pore_pressure" in g else None

    def excess(self, k: int) -> tuple[np.ndarray, np.ndarray] | None:
        """The excess pore pressure of stage ``k`` (spec 019, D11): (per
        node, per point, NaN where inactive), or None for a stage without
        it."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "excess_nodes" not in g:
                return None
            return g["excess_nodes"][()], g["excess_pressure"][()]

    def consolidation(self, k: int) -> dict | None:
        """How stage ``k`` was coupled (spec 019): its duration (s), theta and
        how many elements; and its degree of consolidation (spec 041, D7),
        ``degree`` = 1 - (the integral of the excess over the coupled ground at
        the end of the stage) / (that at the start of the stage ``since``, the
        first of the consolidations in a row it belongs to), None where there
        is none: an instant, a start without excess, or results of before the
        v0.0.210. None for a stage without excess."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "excess_nodes" not in g:
                return None
            degree, since = self._degree(f, k)
            return {"duration": float(g.attrs["duration"]), "theta": float(g.attrs["theta"]),
                    "coupled": int(np.count_nonzero(g["coupled"][()])),
                    "degree": degree, "since": since}

    def _degree(self, f, k: int) -> tuple[float | None, int | None]:
        """(U, the stage it is counted from) of ``consolidation``."""
        def lasts(j):
            a = f[self._key(j)].attrs
            return "excess_volume" in a and float(a["duration"]) > 0.0
        if not lasts(k):
            return None, None
        since = k
        while since > 0 and lasts(since - 1):
            since -= 1
        start = float(f[self._key(since)].attrs["excess_volume"][0])
        if start == 0.0:
            return None, since
        return 1.0 - float(f[self._key(k)].attrs["excess_volume"][1]) / start, since

    def dynamic_info(self, k: int) -> dict | None:
        """How the dynamic stage ``k`` was solved (spec 028): the time of its
        end, the error of its steps, the smallest and the largest, the notes
        (mass, columns of free field, reactions let go), how many steps it
        has and its history points (x, y, name); None for a static one."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "dynamic" not in g:
                return None
            d = g["dynamic"]
            return {**{a: float(d.attrs[a]) for a in DYNAMIC_ATTRS[:-1]},
                    "notes": json.loads(d.attrs["notes"]), "steps": int(len(d["times"]) - 1),
                    "start": float(d["times"][0]),
                    "points": [tuple(p) for p in json.loads(d.attrs["points"])]}

    def dynamic(self, k: int, name: str) -> np.ndarray | None:
        """A nodal field of the dynamic stage ``k`` (N, 2), one of
        ``DYNAMIC_FIELDS``; None for a static one."""
        if name not in DYNAMIC_FIELDS:
            raise KeyError(f"{name!r} is not one of {DYNAMIC_FIELDS}")
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return g["dynamic"][name][()] if "dynamic" in g else None

    def histories(self, k: int) -> tuple[np.ndarray, np.ndarray] | None:
        """(times, values (record, time, channel)) of the dynamic stage
        ``k`` as the engine gave them, or None for a static one."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return ((g["dynamic"]["times"][()], g["dynamic"]["records"][()]) if "dynamic" in g
                    else None)

    def flow_notes(self, k: int) -> dict | None:
        """The notes of the flow of stage ``k`` alone (its time in a
        transient, spec 018, D13), without its fields; None without flow."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return json.loads(g["flow"].attrs["notes"]) if "flow" in g else None

    def thermal(self, k: int) -> dict | None:
        """The heat of stage ``k`` (spec 029, D21): THERMAL_FIELDS as arrays
        and ``notes``; None for a stage without heat."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "thermal" not in g:
                return None
            tg = g["thermal"]
            out = {name: tg[name][()] for name in THERMAL_FIELDS}
            out.update({name: tg[name][()] for name in THERMAL_OPTIONAL if name in tg})
            out["notes"] = json.loads(tg.attrs["notes"])
            return out

    def flow(self, k: int) -> dict | None:
        """The flow of stage ``k`` (spec 017, D10): FLOW_FIELDS as arrays and
        ``converged``, ``iterations``, ``solved_in``, ``notes``; None for a
        stage without flow."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "flow" not in g:
                return None
            fg = g["flow"]
            out = {name: fg[name][()] for name in FLOW_FIELDS}
            out.update({name: fg[name][()] for name in FLOW_OPTIONAL if name in fg})
            out.update(converged=bool(fg.attrs["converged"]),
                       iterations=int(fg.attrs["iterations"]),
                       solved_in=int(fg.attrs["solved_in"]),
                       notes=json.loads(fg.attrs["notes"]))
            return out

    def beams(self):
        """(nodes of every beam, -1 past its last; the liner of each) of a
        model with liners (spec 013, D13), or None."""
        with self._open() as f:
            if "beams" not in f:
                return None
            return f["beams"]["nodes"][()], f["beams"]["liner"][()]

    def beam_stage(self, k: int) -> dict:
        """The beams of stage ``k``: the fields of StageOutcome (rotations,
        beams_active, beam_forces, beam_states, rotation_reactions); empty
        for a stage without beams."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_beams(g["beams"]) if "beams" in g else {}

    def bolts(self):
        """(head x, head y, tail x, tail y, spacing) of every bolt of a model
        with bolts (spec 014, D13), or None."""
        with self._open() as f:
            if "bolts" not in f:
                return None
            return f["bolts"]["head_tail_spacing"][()]

    def bolt_stage(self, k: int) -> dict:
        """The bolts of stage ``k``: the fields of StageOutcome
        (bolts_active, bolt_forces, bolt_states, bolt_displacements), per
        metre; empty for a stage without bolts."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_bolts(g["bolts"]) if "bolts" in g else {}

    def joints(self):
        """(joint, piece, x0, y0, x1, y1, pairs) of every joint element of a
        model with joints (spec 015, D8), or None."""
        with self._open() as f:
            if "joints" not in f:
                return None
            return f["joints"]["elements"][()]

    def joint_stage(self, k: int) -> dict:
        """The joints of stage ``k``: the fields of StageOutcome
        (joints_active, joint_values, joint_states); empty for a stage
        without joints."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_joints(g["joints"]) if "joints" in g else {}

    def joint_pressure(self, k: int):
        """The pressure of the water at every point of the joints of stage
        ``k`` (spec 040, D37), NaN for one not in the stage; None without
        water, and in a file of before v0.0.207."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return g["joints/pressure"][()] if "joints/pressure" in g else None

    def links(self):
        """(owner, ax, ay, bx, by) of every link of a model with links
        (spec 016, D6), or None."""
        with self._open() as f:
            if "links" not in f:
                return None
            return f["links"]["links"][()]

    def link_stage(self, k: int) -> dict:
        """The links of stage ``k``: the fields of StageOutcome (links_active,
        link_values, link_states); empty for a stage without them."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_links(g["links"]) if "links" in g else {}

    def infinite_stage(self, k: int) -> dict:
        """The infinite elements of stage ``k`` (infinite_states, unbounded);
        empty without an infinite boundary."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return _read_infinite(g["infinite"]) if "infinite" in g else {}

    def construction(self, k: int) -> tuple[tuple, tuple, tuple | None]:
        """What entered stage ``k`` (its nodes, its elements) and the fraction
        of the excavation force held by every element (spec 012, D10): empty
        and None for a stage without them, or a file of before v0.0.41."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            nodes = tuple(int(n) for n in g["entered_nodes"][()]) if "entered_nodes" in g else ()
            elements = (tuple(int(e) for e in g["entered_elements"][()])
                        if "entered_elements" in g else ())
            held = tuple(float(v) for v in g["held"][()]) if "held" in g else None
        return nodes, elements, held

    def states(self, k: int) -> np.ndarray | None:
        """The state variables of every point of stage ``k`` (spec 008,
        D2), NaN where inactive, or None for a file of before v0.0.20."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            return g["state"][()] if "state" in g else None

    def recovered(self, k: int, kind: str, method: str):
        """``(values, source, notes)`` recovered when calculating, if stage
        ``k`` has them for ``kind`` by ``method``; None otherwise."""
        self._check_stage(k)
        with self._open() as f:
            g = f[self._key(k)]
            if "recovered" not in g or kind not in g["recovered"]:
                return None
            r = g["recovered"][kind]
            if str(r.attrs["method"]) != method:
                return None
            at = r["at"][()]
            if at.size and int(at.max()) >= r["table"].shape[0]:
                raise ResultsError(self.path, f"stage {k:04d}: 'recovered/{kind}' points "
                                              "past its table")
            return (from_node_table(r["table"][()], at), r["source"][()],
                    json.loads(r.attrs["notes"]))

    def outcome(self, k: int) -> StageOutcome:
        """Stage ``k`` as the engine gave it (the strains apart, ``field``)."""
        info = self.stage_info(k)
        stress = self.field(k, "stress")
        active = self.field(k, "active").astype(bool)
        element = self.mesh().point_element
        stresses = [tuple(float(v) for v in s) if active[e] else None
                    for s, e in zip(stress, element)]
        nodes, forces = self.field(k, "reaction_nodes"), self.field(k, "reactions")
        return StageOutcome(
            [float(v) for v in self.field(k, "displacement").reshape(-1)], stresses,
            {int(n): (float(r[0]), float(r[1])) for n, r in zip(nodes, forces)},
            [bool(v) for v in self.field(k, "plastic")],
            tuple(int(n) for n in self.field(k, "axis_held")), info["solved"],
            [(int(i), int(j), float(r)) for i, j, r in self.field(k, "history")],
            info["steps"], info["tolerance"], info["cuts"], tuple(bool(v) for v in active),
            tuple(int(n) for n in self.field(k, "removed_nodes")), self.increments(k) or (),
            *self._modes_and_states(k, element, active), pore_pressures=self._pressures(k, active),
            regularized=self.regularized(k),
            apex_without_dilatancy=self.apex_without_dilatancy(k),
            repeats=self.brittle_repeats(k) or 0, **dict(zip(
                ("entered_nodes", "entered_elements", "held"), self.construction(k))),
            **self.beam_stage(k), **self.bolt_stage(k), **self.joint_stage(k),
            **self.link_stage(k), **self.infinite_stage(k))

    def _pressures(self, k, active):
        p = self.pore_pressure(k)
        if p is None:
            return None
        element = self.mesh().point_element
        return tuple(float(v) if active[e] else None for v, e in zip(p, element))

    def _modes_and_states(self, k, element, active) -> tuple:
        modes, states = self.modes(k), self.states(k)
        if modes is None:
            return (), ()
        return (tuple(None if not active[e] else tuple(float(v) for v in row)
                      for row, e in zip(states, element)),
                tuple(int(v) for v in modes))

    def _check_stage(self, k: int) -> None:
        if not 0 <= k < self.n_stages:
            raise IndexError(f"stage {k}: the file has {self.n_stages}")

    def _key(self, k: int) -> str:
        return f"stages/{k:04d}"

    def ssr(self) -> Ssr | None:
        """The strength reduction of the file (spec 009, D14), or None
        when it has none."""
        with self._open() as f:
            if "ssr" not in f:
                return None
            s = f["ssr"]
            a = s.attrs
            num = lambda v: None if np.isnan(float(v)) else float(v)
            trials = []
            for j in range(int(a["n_trials"])):
                g = s["trials"][f"{j:04d}"]
                t = g.attrs
                trials.append(SsrTrial(
                    j, float(t["factor"]), bool(t["converged"]), bool(t["solved"]),
                    float(t["reached"]), num(t["smallest"]), num(t["displacement"]),
                    int(t["iterations"]), g["increments"].shape[0], float(t["seconds"]),
                    _text(t["failure"]), bool(t["fields"]),
                    bool(t["by_regularized_path"]) if "by_regularized_path" in t else False,
                    _text(t["cause"]) if "cause" in t else "",
                    tuple(float(v) for v in t["place"]) if "place" in t else None,
                    int(t["element"]) if "element" in t else None))
            return Ssr(int(a["stage"]), _text(a["stage_id"]), json.loads(_text(a["settings"])),
                       _text(a["status"]), num(a["factor"]), (num(a["lower"]), num(a["upper"])),
                       _text(a["reason"]), int(a["computed"]), int(a["batches"]),
                       int(a["workers"]), int(a["reduced_elements"]),
                       int(a["elastic_elements"]), tuple(trials),
                       *(int(a[k]) if k in a else None
                         for k in ("max_iterations", "material_changes")),
                       tuple((tuple(p), tuple(q), held) for p, q, held in
                             json.loads(_text(a["fixed_surface"])))
                       if "fixed_surface" in a else ())

    def statistics(self) -> StatisticsData | None:
        """The probabilistic analysis of the file (spec 027), or None."""
        with self._open() as f:
            if "statistics" not in f:
                return None
            g = f["statistics"]
            attrs = {"kept": ""}
            for k in STATISTICS_ATTRS + tuple(x for x in STATISTICS_OPTIONAL_ATTRS
                                              if x in g.attrs):
                v = g.attrs[k]
                v = _text(v) if isinstance(v, (str, bytes)) else v
                if k == "variables":
                    v = json.loads(v)
                attrs[k] = v.item() if hasattr(v, "item") else v
            rows = {}
            n_rows = g["values"].shape[0]
            if "weight" not in g:
                rows["weight"] = np.ones(n_rows)
            for k in STATISTICS_ROWS + tuple(x for x in STATISTICS_OPTIONAL_ROWS if x in g):
                d = g[k][()]
                rows[k] = ([_text(x) for x in d] if d.dtype.kind in ("O", "S", "U") else d)
            stages = {}
            for key, h in g["stages"].items():
                paths = []
                h.visit(lambda name, h=h: paths.append(name)
                        if isinstance(h[name], h5py.Dataset) else None)
                stages[int(key)] = (int(h.attrs["n"]), bool(h.attrs["given"]), tuple(paths))
            return StatisticsData(attrs, rows, stages)

    def statistic(self, k: int, path: str) -> np.ndarray:
        """The array ``path`` of stage ``k`` of ``/statistics``
        (``points/sigma_1/mean``...); KeyError when there is none."""
        with self._open() as f:
            return f[f"statistics/stages/{k:04d}/{path}"][()]

    def trial_increments(self, j: int) -> tuple[Increment, ...]:
        """Every increment tried in trial ``j`` of the SSR."""
        with self._open() as f:
            return _read_increments(f["ssr/trials"][f"{j:04d}"])

    def trial(self, j: int) -> "Results":
        """The fields of trial ``j`` of the SSR as the one stage (0) of a
        results file: what reads a stage reads a trial (its recovery, its
        queries, its drawing). Its displacement is from the start of its
        stage (D14). ValueError for a trial without fields (it did not
        converge)."""
        ssr = self.ssr()
        if ssr is None or not 0 <= j < len(ssr.trials):
            raise IndexError(f"trial {j}: the file has {0 if ssr is None else len(ssr.trials)}")
        if not ssr.trials[j].fields:
            raise ValueError(f"trial {j} (F = {ssr.trials[j].factor:.6g}) did not converge: "
                             "it has no fields")
        return _TrialResults(self, j)


class _TrialResults(Results):
    """A trial of the SSR read as the one stage of a results file."""

    def __init__(self, results: Results, j: int):
        super().__init__(results.path, replace(results.header, n_stages=1), results.deciding)
        self._mesh = results._mesh
        self.trial_index = j

    def _key(self, k: int) -> str:
        return f"ssr/trials/{self.trial_index:04d}"

    def laws(self) -> list | None:
        """The laws the trial was solved with: reduced, and the elastic
        copies of the elements the areas left out."""
        from ..engine.reference import solver
        with self._open() as f:
            g = f[self._key(0)]
            if "materials" not in g:
                return super().laws()
            return _read_materials(g["materials"])

    def law_index(self) -> np.ndarray:
        with self._open() as f:
            g = f[self._key(0)]
            if "element_material" not in g:
                return super().law_index()
            return g["element_material"][()]


def read(path) -> Results:
    """Open a results file, checking its shape first (RF-4)."""
    path = Path(path)
    if not path.exists():
        raise ResultsError(path, "there is no such file")
    try:
        f = h5py.File(path, "r")
    except OSError as err:
        raise ResultsError(path, f"not an HDF5 file, or a damaged one ({err})") from None
    with f:
        a = f.attrs
        if a.get("format") != FORMAT:
            raise ResultsError(path, f"not a results file of OGR FEM2D (format {a.get('format')!r})")
        missing = [k for k in HEADER if k not in a]
        if missing:
            raise ResultsError(path, "no attribute " + ", ".join(repr(k) for k in missing))
        version = int(a["format_version"])
        if version > FORMAT_VERSION:
            raise ResultsError(path, f"format version {version}, later than this program's "
                                     f"({FORMAT_VERSION}): written by {a['written_by']}")
        if str(a["status"]) not in STATUSES:
            raise ResultsError(path, f"status {a['status']!r} is not one of {STATUSES}")
        n = int(a["n_stages"])
        problems = _shape_problems(f, n)
        if problems:
            raise ResultsError(path, "; ".join(problems))
        stopped = int(a["stopped_at"])
        header = Header(version, str(a["written_by"]), str(a["core"]), str(a["engine_variant"]),
                        str(a["model_fingerprint"]), str(a["analysis"]), str(a["units_stored"]),
                        str(a["sign_convention"]), str(a["status"]),
                        None if stopped < 0 else stopped, str(a["reason"]), n)
        deciding = tuple((str(r[0].decode() if isinstance(r[0], bytes) else r[0]),
                          json.loads(r[1].decode() if isinstance(r[1], bytes) else r[1]),
                          str(r[2].decode() if isinstance(r[2], bytes) else r[2]))
                         for r in f["deciding"][()])
    return Results(path, header, deciding)
