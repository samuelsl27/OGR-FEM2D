# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The report of a model and of its results, as text or HTML (spec 006, RF-4,
D17), without Qt.

``report(model, opened=None)`` gives its sections, in this order:

1. the summary of the project (title, author, date, notes);
2. the analysis: its kind, the units shown and those kept, the stages;
3. the field stress, compression positive (spec 004, D6);
4. the boundaries: their kind, vertices, arcs and forced divisions;
5. the materials: E, nu, unit weight, initial loading, and of a plastic
   one its law with its parameters and its residual values (spec 008,
   RF-16); and the assignments, region by region and stage by stage;
6. the conditions and the loads, with their state in every stage;
7. the mesh: its settings, nodes and elements, the bound B and the angle it
   guarantees, the worst angles, the nodes the mesher added on the
   segments, whether its ending with arcs is proven, and its warnings; or
   that there is none, or that it is of another geometry;
8. **what decides the result** (``translate.deciding_values``, rule 12):
   every value that was not drawn, with why;
9. the results: their state (valid, stale, incomplete, cancelled, missing,
   damaged), who wrote them and with which engine, and by stage whether it
   was solved, how (its increments, those cut, the most iterations one
   took, the tolerance, and those that converged at the rounding floor and
   not within it; spec 007, D11 and D12), the greatest displacement, the
   extremes of sigma_1 and sigma_3 at the points and at the nodes, the
   points that yielded (by shear, by tension, at their residual strength)
   and the least strength factor, when a material is plastic (spec 008,
   RF-16, D10, D11), and the reactions, in total and (with valid results)
   by boundary (spec 005, D14); and of a stage that did not converge, the
   load factor it reached and the smallest increment it tried (spec 007,
   D2).

A section is a key, a title and its rows (a label and a value); the titles,
the labels and the fixed words are coded lines (``model/report_messages``,
spec 006 T33): the same English text, which the window says in the
reader's language (rule 2). Values are in the units the model shows
(``ogr_core.units``), with their label; the model keeps m, kN and kPa, and
the report says so. ``to_text`` and ``to_html`` say the same.

Author: Samuel Sáez López
"""
from __future__ import annotations

import html
import math
from dataclasses import dataclass

import numpy as np
from ogr_core.units import Quantity as Q
from ogr_core.units.unit_system import get_system

from ogr_core.messages import as_nested

from ..engine.reference.anisotropic import ELASTIC_LAWS
from ..model import model as md
from ..model import terrain, translate
from ..model.report_messages import part, say, thermal_warnings, word


#: the quantities whose extremes the report gives, stage by stage
EXTREMES = ("sigma_1", "sigma_3")


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    rows: tuple[tuple[str, str], ...]


def _n(v) -> str:
    """A number as a person reads it: six significant figures; several (the
    residual values of a law, the m_b, s, a of Hoek-Brown), each so; a value
    by stage, "stage: value" each."""
    if v is None:
        return "-"
    if isinstance(v, dict):
        # a value by stage (the water surface of a material, spec 010, D3):
        # "stage: value", each so (a dict made the report fail until v0.0.44)
        return ", ".join(f"{k}: {x if isinstance(x, str) else _n(x)}" for k, x in v.items())
    if isinstance(v, str):
        return v                      # a word among the numbers (spec 025: a property)
    if isinstance(v, (list, tuple)):
        # rows of values (the families of a jointed rock, spec 025): "; " between rows
        sep = "; " if v and all(isinstance(x, (list, tuple)) for x in v) else ", "
        return sep.join(_n(x) for x in v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return f"{float(v):.6g}"


def listed(values) -> str:
    """Several numbers of one value (the residual values of a law, the m_b,
    s, a of Hoek-Brown) as the report writes them."""
    return _n(list(values))


class _Units:
    def __init__(self, m: md.Model):
        self.system = get_system(m.units)

    def __call__(self, value, quantity: Q) -> str:
        if value is None:
            return "-"
        return f"{_n(self.system.to_user(value, quantity))} {self.system.label_for(quantity)}"

    def point(self, p) -> str:
        return "(" + ", ".join(_n(self.system.to_user(c, Q.LENGTH)) for c in p) + ")"


def _stages_row(m: md.Model, values) -> list:
    """A value per stage, each ``{stage}: {value}``, joined as before."""
    return [part("fem.report.by_stage", stage=s.id, value=v) for s, v in zip(m.stages, values)]


def _yes(flag: bool):
    return word("yes" if flag else "no")


def _summary(m) -> Section:
    s = m.summary
    return Section("summary", say("fem.report.title.summary"),
                   ((say("fem.report.title_"), s.title or "-"),
                    (say("fem.report.author"), s.author or "-"),
                    (say("fem.report.date"), s.date or "-"),
                    (say("fem.report.notes"), s.notes or "-")))


def _analysis(m, u) -> Section:
    rows = [(say("fem.report.analysis"), say("fem.report.state.value", state=word(m.analysis))),
            (say("fem.report.units_shown"), f"{m.units}"),
            (say("fem.report.units_kept"), say("fem.report.units_kept.value")),
            (say("fem.report.stages"), str(len(m.stages)))]
    rows += [(say("fem.report.stage_n", n=k + 1), f"{s.id}: {s.name or '-'}")
             for k, s in enumerate(m.stages)]
    return Section("analysis", say("fem.report.title.analysis"), tuple(rows))


def _field(m, u) -> Section:
    f = m.field
    if isinstance(f, md.ConstantField):
        rows = [(say("fem.report.field"), say("fem.report.field.constant")),
                ("sigma_1", u(f.sigma_1, Q.PRESSURE)), ("sigma_3", u(f.sigma_3, Q.PRESSURE)),
                ("sigma_z", u(f.sigma_z, Q.PRESSURE)),
                (say("fem.report.angle_sigma1"), say("fem.report.degrees", value=_n(f.angle)))]
    elif isinstance(f, md.SurfaceGravityField):
        rows = [(say("fem.report.field"), say("fem.report.field.surface"))]
        for x in m.materials:
            rows.append((f"{x.id}" + (f" ({x.name})" if x.name else ""),
                         say("fem.report.field.k", k=_n(x.k) if x.k is not None else "-",
                             kz=_n(x.kz) if x.kz is not None else "-")))
    else:
        rows = [(say("fem.report.field"), say("fem.report.field.gravity")),
                (say("fem.report.surface"), u(f.surface, Q.LENGTH))]
        for k, s in enumerate(f.strata):
            rows.append((say("fem.report.stratum", n=k + 1),
                         say("fem.report.stratum.value", bottom=u(s.bottom, Q.LENGTH),
                             gamma=u(s.unit_weight, Q.UNIT_WEIGHT), k=_n(s.k), kz=_n(s.kz))))
    return Section("field", say("fem.report.title.field"), tuple(rows))


def _boundaries(m, u) -> Section:
    rows = []
    for b in m.boundaries:
        arcs = sum(1 for s in b.segments if s.arc is not None)
        divided = [f"{s.index}: {s.divisions}" + (f" × {_n(s.growth)}" if s.growth != 1.0 else "")
                   for s in b.segments if s.divisions is not None]
        args = {"kind": word(b.kind), "closed": word("closed" if b.closed else "open"),
                "vertices": len(b.vertices), "arcs": arcs}
        text = (say("fem.report.boundary.divided", divisions="; ".join(divided), **args)
                if divided else say("fem.report.boundary", **args))
        rows.append((f"{b.id}" + (f" ({b.name})" if b.name else ""), text))
        rows.append((say("fem.report.boundary.vertices", boundary=b.id),
                     " ".join(u.point(v) for v in b.vertices)))
    return Section("boundaries", say("fem.report.title.boundaries"),
                   tuple(rows) or ((say("fem.report.title.boundaries"),
                                    say("fem.report.state.value", state=word("none"))),))


def _materials(m, u) -> Section:
    rows = []
    for mat in m.materials:
        rows.append((f"{mat.id}" + (f" ({mat.name})" if mat.name else ""),
                     say("fem.report.material.value", E=u(mat.E, Q.PRESSURE), nu=_n(mat.nu),
                         gamma=u(mat.unit_weight, Q.UNIT_WEIGHT), loading=mat.initial_loading)))
        rows += _law(mat, u)
    for a in m.assignments:
        rows.append((say("fem.report.region_at", point=u.point(a.point)),
                     say("fem.report.region.value", material=a.material,
                         stages=_stages_row(m, [_yes(e) for e in a.excavated]))))
        # the construction by stages (spec 012, D3, D1)
        if a.materials:
            rows.append((say("fem.report.region_materials", point=u.point(a.point)),
                         say("fem.report.by_stages", stages=_stages_row(m, list(a.materials)))))
        if a.released:
            rows.append((say("fem.report.region_released", point=u.point(a.point)),
                         say("fem.report.by_stages",
                             stages=_stages_row(m, [_n(v) for v in a.released]))))
    return Section("materials", say("fem.report.title.materials"),
                   tuple(rows) or ((say("fem.report.materials"),
                                    say("fem.report.state.value", state=word("none"))),))


def _law(mat, u) -> list:
    """The law of a plastic material with its parameters, and its residual
    values if it has them, as the model keeps them (spec 008, D15)."""
    def stress(value):
        return word("none") if value is None else u(value, Q.PRESSURE)

    law, residual = None, None
    if mat.law == md.MOHR_COULOMB:
        law = say("fem.report.law.mohr_coulomb", c=stress(mat.cohesion), phi=_n(mat.phi),
                  psi=_n(mat.psi), tension=stress(mat.tension))
        if mat.residual_cohesion is not None:
            residual = say("fem.report.law.mohr_coulomb.residual",
                           c=stress(mat.residual_cohesion), phi=_n(mat.residual_phi),
                           tension=stress(mat.residual_tension))
    elif mat.law == md.DRUCKER_PRAGER:
        law = say("fem.report.law.drucker_prager", c=stress(mat.cohesion), phi=_n(mat.phi),
                  psi=_n(mat.psi), fit=word(mat.fit))
    elif mat.law == md.HOEK_BROWN:
        if mat.gsi is not None:
            law = say("fem.report.law.hoek_brown.gsi", sigma_ci=stress(mat.sigma_ci),
                      gsi=_n(mat.gsi), mi=_n(mat.mi), d=_n(mat.disturbance), mg=_n(mat.mg),
                      tension=stress(mat.tension))
        else:
            law = say("fem.report.law.hoek_brown", sigma_ci=stress(mat.sigma_ci), mb=_n(mat.mb),
                      s=_n(mat.s), a=_n(mat.a), mg=_n(mat.mg), tension=stress(mat.tension))
        if mat.residual_gsi is not None:
            residual = say("fem.report.law.hoek_brown.residual_gsi", gsi=_n(mat.residual_gsi))
        elif mat.residual_mb is not None:
            residual = say("fem.report.law.hoek_brown.residual", mb=_n(mat.residual_mb),
                           s=_n(mat.residual_s), a=_n(mat.residual_a))
    elif mat.law == md.ANISOTROPIC:
        values = dict(e1=stress(mat.e1), e2=stress(mat.e2), nu12=_n(mat.nu12), nu13=_n(mat.nu13),
                      g12=stress(mat.g12), angle=_n(mat.aniso_angle))
        if mat.aniso_kind == md.ORTHOTROPIC:
            law = say("fem.report.law.anisotropic.orthotropic", e3=stress(mat.e3),
                      nu23=_n(mat.nu23), **values)
        else:
            law = say("fem.report.law.anisotropic.transverse", **values)
    elif mat.law == md.DUNCAN_CHANG:
        poisson = (say("fem.report.law.duncan_chang.bulk", kb=_n(mat.dc_kb), m=_n(mat.dc_m))
                   if mat.dc_poisson == md.DC_BULK
                   else say("fem.report.law.duncan_chang.constant", nu=_n(mat.nu)))
        law = say("fem.report.law.duncan_chang", k=_n(mat.dc_k), kur=_n(mat.dc_kur),
                  n=_n(mat.dc_n), rf=_n(mat.dc_rf), c=stress(mat.cohesion),
                  phi=_n(mat.phi) + (f" - {_n(mat.dc_dphi)} log10(sigma_3/pa)" if mat.dc_dphi
                                     else ""),
                  pa=stress(mat.dc_pa), ef=stress(mat.dc_ef), poisson=poisson)
    elif mat.law == md.CAM_CLAY:
        shear = (say("fem.report.law.cam_clay.nu", nu=_n(mat.nu)) if mat.cc_shear == md.CC_NU
                 else say("fem.report.law.cam_clay.ratio", ratio=_n(mat.cc_g_ratio))
                 if mat.cc_shear == md.CC_RATIO
                 else say("fem.report.law.cam_clay.g", g=stress(mat.cc_g)))
        initial = (say("fem.report.law.cam_clay.pc", pc=stress(mat.cc_pc))
                   if mat.cc_initial == md.CC_PC
                   else say("fem.report.law.cam_clay.ocr", ocr=_n(mat.cc_ocr)))
        law = say("fem.report.law.cam_clay", m=_n(mat.cc_m), lam=_n(mat.cc_lambda),
                  kappa=_n(mat.cc_kappa), n=_n(mat.cc_n), pref=stress(mat.cc_pref), shear=shear,
                  initial=initial)
    elif mat.law == md.STRAIN_HARDENING:
        law = _strain_hardening_law(mat, stress)
    elif mat.law == md.HARDENING_SOIL:
        internal = (say("fem.report.law.hardening_soil.given", ei=stress(mat.hs_ei),
                        alpha=_n(mat.hs_alpha), kskc=_n(mat.hs_kskc))
                    if mat.hs_internal == md.HS_GIVEN
                    else say("fem.report.law.hardening_soil.calibrated", e50=stress(mat.hs_e50),
                             eoed=stress(mat.hs_eoed),
                             k0=_n(None if mat.phi is None else round(md.hs_k0(mat), 6))))
        law = say("fem.report.law.hardening_soil", eur=stress(mat.hs_eur), nu=_n(mat.nu),
                  m=_n(mat.hs_m), pref=stress(mat.hs_pref), c=stress(mat.cohesion),
                  phi=_n(mat.phi), psi=_n(mat.psi), rf=_n(mat.hs_rf),
                  tension=stress(mat.hs_tension), ocr=_n(mat.hs_ocr),
                  smin=stress(md.hs_smin(mat)), internal=internal)
    elif mat.law == md.POWER_CURVE:
        law = say("fem.report.law.power_curve", a=_n(mat.pc_a), b=_n(mat.pc_b),
                  d=stress(mat.pc_d), r=_n(mat.pc_dilation))
    rows = [] if law is None else [(say("fem.report.material.law", material=mat.id), law)]
    if residual is not None:
        rows.append((say("fem.report.material.residual", material=mat.id), residual))
    for k, f in enumerate(mat.families):
        # the families of a jointed rock (spec 025, D20)
        rows.append((say("fem.report.material.family", material=mat.id, k=k + 1),
                     say("fem.report.family", inclination=_n(f.inclination),
                         property=f.property)))
    return rows


def _where(c, u):
    if getattr(c, "vertex", None) is not None:
        return part("fem.report.at_vertex", point=u.point(c.vertex))
    s = c.span
    if s.start is None and s.end is None:
        return part("fem.report.all_of", boundary=s.boundary)
    return part("fem.report.from_to", boundary=s.boundary, start=u.point(s.start),
                end=u.point(s.end))


def _conditions_loads(m, u) -> Section:
    rows = [(say("fem.report.default_external"), word(terrain.default_word(m)))]
    for k, c in enumerate(m.conditions):
        label = (say("fem.report.condition_named", n=k, name=c.name) if c.name
                 else say("fem.report.condition", n=k))
        if c.kind == md.DISPLACEMENT:
            what = say("fem.report.imposed", where=_where(c, u), ux=u(c.ux, Q.LENGTH),
                       uy=u(c.uy, Q.LENGTH), factors=_stages_row(m, [_n(f) for f in c.factors]))
        elif c.kind == md.SPRING:
            what = say("fem.report.spring", where=_where(c, u), kx=u(c.kx, Q.STIFFNESS),
                       ky=u(c.ky, Q.STIFFNESS),
                       active=_stages_row(m, [_yes(a) for a in c.active]))
        else:
            what = say("fem.report.restraint", where=_where(c, u), kind=c.kind,
                       active=_stages_row(m, [_yes(a) for a in c.active]))
        rows.append((label, what))
    for k, ld in enumerate(m.loads):
        label = (say("fem.report.load_named", n=k, name=ld.name) if ld.name
                 else say("fem.report.load", n=k))
        angled = ld.orientation == md.ANGLE_FROM_HORIZONTAL or (
            isinstance(ld, md.DistributedLoad) and ld.orientation == md.ANGLE_TO_BOUNDARY)
        args = {"where": _where(ld, u), "orientation": ld.orientation,
                "factors": _stages_row(m, [_n(f) for f in ld.factors])}
        if angled:
            args["angle"] = _n(ld.angle)
        if isinstance(ld, md.DistributedLoad):
            what = say("fem.report.distributed_angle" if angled else "fem.report.distributed",
                       start=u(ld.start_value, Q.PRESSURE), end=u(ld.end_value, Q.PRESSURE),
                       **args)
        else:
            what = say("fem.report.point_load_angle" if angled else "fem.report.point_load",
                       force=u(ld.magnitude, Q.FORCE), **args)
        rows.append((label, what))
    return Section("conditions", say("fem.report.title.conditions"), tuple(rows))


def _mesh(m, u) -> Section:
    if m.mesh is None:
        return Section("mesh", say("fem.report.title.mesh"),
                       ((say("fem.report.mesh"), say("fem.report.mesh.none")),))
    notes = m.mesh.notes
    q = notes.get("quality", {})
    rows = []
    if m.mesh.source != translate.source_of(m):
        rows.append((say("fem.report.state"), say("fem.report.mesh.stale")))
    rows += [(say("fem.report.kind"), say("fem.report.state.value",
                                          state=word(str(notes.get("kind"))))),
             (say("fem.report.nodes_per_element"), _n(notes.get("nodes_per_element"))),
             (say("fem.report.nodes"), str(len(m.mesh.nodes))),
             (say("fem.report.elements"), str(len(m.mesh.elements))),
             (say("fem.report.bound_b"), say("fem.report.bound_b.value",
                                             b=_n(notes.get("quality_bound")),
                                             angle=_n(notes.get("angle_guaranteed")))),
             (say("fem.report.smallest_angle"),
              say("fem.report.degrees", value=_n(q.get("min_angle", {}).get("worst")))),
             (say("fem.report.largest_angle"),
              say("fem.report.degrees", value=_n(q.get("max_angle", {}).get("worst")))),
             (say("fem.report.boundary_nodes"), _n(notes.get("boundary_nodes")))]
    npe = notes.get("nodes_per_element")
    if npe in (4, 8):
        rows.append((say("fem.report.integration"), say(
            "fem.report.integration.q8.full" if notes.get("integration") == "full"
            else f"fem.report.integration.q{npe}")))
    if notes.get("kind") == "mapped":
        rows.append((say("fem.report.mapped_size"), _n(notes.get("size"))))
        rows.append((say("fem.report.mapped_divisions"),
                     ", ".join(f"{name}: {n}" for name, n in notes.get("divisions", ()))))
    for added in notes.get("added_on_segments", ()):
        rows.append((say("fem.report.added_on", segment=added["segment"]),
                     " ".join(u.point(p) for p in added["points"])))
    if m.analysis == md.AXISYMMETRIC:
        # the engine restrains them itself (spec 002, D1 bis): a value that
        # decides the result and is not drawn (rule 12; spec 006, RF-20)
        on_axis = sum(1 for x, _y in m.mesh.nodes if x == 0.0)
        rows.append((say("fem.report.axis_nodes"), say("fem.report.axis_nodes.value", n=on_axis)))
    if notes.get("arc_termination_proven") is False:
        rows.append((say("fem.report.arcs"), str(notes.get("arc_unproven"))))
    rows += [(say("fem.report.warning"), w) for w in m.mesh.warnings]
    return Section("mesh", say("fem.report.title.mesh"), tuple(rows))


def _deciding(m) -> Section:
    rows = tuple((what, say("fem.report.deciding.value",
                            value=_n(value) if not isinstance(value, str) else value,
                            why=as_nested(why)))
                 for what, value, why in translate.deciding_values(m))
    return Section("deciding", say("fem.report.title.deciding"), rows)


#: the messages of the results' state, said by their code
_MESSAGES = {"no results: calculate the model": "fem.report.message.no_results",
             "the model changed after the calculation": "fem.report.message.changed"}


def _state(opened):
    state = word(opened.status)
    if not opened.message:
        return say("fem.report.state.value", state=state)
    code = _MESSAGES.get(opened.message)
    return say("fem.report.state.said", state=state,
               message=part(code) if code else opened.message)


def _results(m, u, opened) -> Section:
    title = say("fem.report.title.results")
    if opened is None:
        return Section("results", title, ((say("fem.report.state"),
                                           say("fem.report.state.value",
                                               state=word("not_opened"))),))
    rows = [(say("fem.report.state"), _state(opened))]
    if opened.other_version:
        rows.append((say("fem.report.written_by"), opened.other_version))
    try:
        r = opened.read_anyway()
    except Exception:                                          # missing, damaged
        return Section("results", title, tuple(rows))
    from ..results import queries
    h = r.header
    rows += [(say("fem.report.engine"), h.engine_variant),
             (say("fem.report.kept_as"), f"{h.units_stored}; {h.sign_convention}")]
    valid = opened.status == "valid"
    # the laws the results were calculated with, not those of the model now
    plastic = any(not isinstance(law, ELASTIC_LAWS) for law in r.laws() or ())
    for k in range(r.n_stages):
        view = queries.View(r, k)
        info = view.info
        label = part("fem.report.stage_named", stage=info["id"], name=info["name"]) \
            if info["name"] else part("fem.report.stage", stage=info["id"])
        s = queries.summary(view, m if valid else None, EXTREMES)
        rows.append((say("fem.report.state.value", state=label),
                     say("fem.report.stage.value",
                         solved=word("solved" if info["solved"] else "not_solved"),
                         u=u(s.max_displacement, Q.LENGTH), node=s.max_displacement_node)))
        if info["solved"]:
            s_k = r.solution(k)
            rows.append((say("fem.report.solution", stage=label), solution(s_k)))
            if s_k.get("regularized"):
                rows.append((say("fem.report.regularized", stage=label),
                             regularized(s_k["regularized"])))
            if s_k["brittle_repeats"]:                  # spec 040, D34 (rule 12)
                rows.append((say("fem.report.brittle_repeats", stage=label),
                             str(s_k["brittle_repeats"])))
            if s_k["apex_without_dilatancy"]:
                rows.append((say("fem.report.apex_no_dilatancy", stage=label),
                             apex_no_dilatancy(s_k["apex_without_dilatancy"])))
            if plastic:
                rows += _yield_state(r, view, label, u,
                                     [x.id for x in m.materials] if valid else None)
        for e in s.extremes:
            rows.append((say("fem.report.extreme", stage=label, quantity=e.quantity,
                             at=word(e.at)),
                         say("fem.report.extreme.value", max=u(e.maximum, Q.PRESSURE),
                             max_at=u.point(e.max_where), min=u(e.minimum, Q.PRESSURE),
                             min_at=u.point(e.min_where))))
        rows.append((say("fem.report.reactions", stage=label),
                     say("fem.report.reactions.value", rx=u(s.reactions[0], Q.FORCE),
                         ry=u(s.reactions[1], Q.FORCE))))
        for bid, rx, ry in s.reactions_by_boundary:
            rows.append((say("fem.report.reactions_on", stage=label, boundary=bid),
                         f"({u(rx, Q.FORCE)}, {u(ry, Q.FORCE)})"))
    failed = r.failed()
    if failed is not None:
        k = h.stopped_at
        stage = m.stages[k] if k is not None and k < len(m.stages) else None
        label = (part("fem.report.stage_named", stage=stage.id, name=stage.name) if stage.name
                 else part("fem.report.stage", stage=stage.id)) if stage is not None \
            else part("fem.report.stage_n", n=(k or 0) + 1)
        rows.append((say("fem.report.failed", stage=label),
                     not_converged(failed.reached, failed.smallest,
                                   sum(i.status in ("converged", "floor")
                                       for i in failed.increments),
                                   sum(i.status == "cut" for i in failed.increments))))
        if failed.regularized:
            rows.append((say("fem.report.failed_regularized", stage=label), failed.regularized))
    return Section("results", title, tuple(rows))


def _yield_state(r, view, label, u, ids=None) -> list:
    """The points of the active elements of a stage that yielded in its
    last step, by their mode, and those at their residual strength, which
    are the marked ones, yielding or not (spec 008, D11); and the least
    strength factor at the points (D10), with how many have no number.
    Nothing for results that kept no mode (before v0.0.20)."""
    modes = r.modes(view.stage)
    if modes is None:
        return []
    mesh = view.mesh
    active = view.active[mesh.point_element]
    rows = [(say("fem.report.yielded", stage=label),
             say("fem.report.yielded.value", yielded=int(np.count_nonzero(modes & 3)),
                 total=int(np.count_nonzero(active)), shear=int(np.count_nonzero(modes & 1)),
                 tension=int(np.count_nonzero(modes & 2)),
                 residual=int(np.count_nonzero(modes & 4))))]
    rows += _cam_clay_state(r, view, label, modes, active, ids)
    rows += _strain_hardening_state(r, view, label, modes, active, ids)
    rows += _hardening_soil_state(r, view, label, modes, active, ids)
    rows += _jointed_state(r, view, label, active, ids)
    try:
        factor = np.asarray(view.point_values("strength_factor"), dtype=float)
    except ValueError:
        return rows                                    # results without the laws
    with_number = np.flatnonzero(active & ~np.isnan(factor))
    if len(with_number):
        least = with_number[np.argmin(factor[with_number])]
        rows.append((say("fem.report.strength", stage=label),
                     say("fem.report.strength.value", least=_n(factor[least]),
                         at=u.point(mesh.points[least]),
                         none=int(np.count_nonzero(active & np.isnan(factor))))))
    return rows


def _strain_hardening_law(mat, stress) -> str:
    """The hardening-softening law of a material, as the report says it
    (spec 024): its hardening law or its table, and its dilatancy with
    phi_cv."""
    from ..engine.reference.strain_hardening import sin_cv
    cv = "-"
    if mat.complete and mat.sh_hardening in md.SH_HARDENINGS:
        try:
            cv = _n(round(math.degrees(math.asin(sin_cv(md.strain_hardening_law(mat)))), 4))
        except (ValueError, TypeError, ZeroDivisionError):
            cv = "-"
    dilatancy = say("fem.report.law.strain_hardening.no_contraction" if mat.sh_dilatancy
                    == md.SH_NO_CONTRACTION else "fem.report.law.strain_hardening.rowe", cv=cv)
    if mat.sh_hardening == md.SH_TABLE:
        table = "-" if mat.sh_table is None else "; ".join(
            f"({_n(k)}, {_n(f)}, {stress(c)})" for k, f, c in mat.sh_table)
        return say("fem.report.law.strain_hardening.table", e=stress(mat.E), nu=_n(mat.nu),
                   table=table, psi=_n(mat.sh_psi), dilatancy=dilatancy)
    softening = (say("fem.report.law.strain_hardening.ec", ec=_n(mat.sh_ec))
                 if mat.sh_ec is not None else say("fem.report.law.strain_hardening.no_ec"))
    return say("fem.report.law.strain_hardening.source", e=stress(mat.E), nu=_n(mat.nu),
               phi=_n(mat.sh_phi), psi=_n(mat.sh_psi), c=stress(mat.sh_c), ef=_n(mat.sh_ef),
               softening=softening, dilatancy=dilatancy)


def _strain_hardening_state(r, view, label, modes, active, ids=None) -> list:
    """By material of the hardening-softening law (spec 024, D8, D9): its
    active points softening in the last step, and those whose hardening
    started above 0 to take their initial stress (the mark 2 of their
    state)."""
    from ..engine.reference.strain_hardening import StrainHardening
    from ..engine.reference.laws import SOFTENING
    laws = r.laws() or []
    states = r.states(view.stage)
    if states is None:
        return []
    mat = view.mesh.element_material[view.mesh.point_element].astype(int)
    rows = []
    for k, law in enumerate(laws):
        if not isinstance(law, StrainHardening):
            continue
        mine = active & (mat == k)
        marks = (np.nan_to_num(states[:, 1]) == 2.0) if states.shape[1] >= 2 else \
            np.zeros(len(mine), dtype=bool)
        material = ids[k] if ids is not None and k < len(ids) else str(k + 1)
        rows.append((say("fem.report.strain_hardening", stage=label, material=material),
                     say("fem.report.strain_hardening.value",
                         softening=int(np.count_nonzero(mine & (modes & SOFTENING > 0))),
                         total=int(np.count_nonzero(mine)),
                         enlarged=int(np.count_nonzero(mine & marks)))))
    return rows


def _jointed_state(r, view, label, active, ids=None) -> list:
    """By material of a jointed rock and by family (spec 025, D19): its
    active points where the family slipped or opened in the last step (the
    mode of the family in the state)."""
    from ..engine.reference import jointed_rock as jr
    laws = r.laws() or []
    states = r.states(view.stage)
    if states is None:
        return []
    mat = view.mesh.element_material[view.mesh.point_element].astype(int)
    rows = []
    for k, law in enumerate(laws):
        if not isinstance(law, jr.JointedRock):
            continue
        mine = active & (mat == k)
        material = ids[k] if ids is not None and k < len(ids) else str(k + 1)
        for f in range(law.count):
            at = jr.FIRST + jr.FAMILY_STATE * f + 3
            mode = (np.nan_to_num(states[:, at]) if states.shape[1] > at
                    else np.zeros(len(mine)))
            rows.append((say("fem.report.jointed", stage=label, material=material, k=f + 1),
                         say("fem.report.jointed.value",
                             slipping=int(np.count_nonzero(mine & (mode == jr.SLIPPING))),
                             open=int(np.count_nonzero(mine & (mode == jr.OPEN))),
                             total=int(np.count_nonzero(mine)))))
    return rows


def _hardening_soil_state(r, view, label, modes, active, ids=None) -> list:
    """By material of Hardening Soil (spec 026, D12, D19): its active points
    on the cone, on the failure, on the cap and on the cut-off in the last
    step."""
    from ..engine.reference.hardening_soil import HardeningSoil
    from ..engine.reference.laws import CAP, FAILURE, SHEAR, TENSION
    laws = r.laws() or []
    mat = view.mesh.element_material[view.mesh.point_element].astype(int)
    rows = []
    for k, law in enumerate(laws):
        if not isinstance(law, HardeningSoil):
            continue
        mine = active & (mat == k)
        material = ids[k] if ids is not None and k < len(ids) else str(k + 1)

        def count(bits, without=0):
            return int(np.count_nonzero(mine & (modes & bits > 0) & (modes & without == 0)))
        rows.append((say("fem.report.hardening_soil", stage=label, material=material),
                     say("fem.report.hardening_soil.value", cone=count(SHEAR, FAILURE),
                         failure=count(FAILURE), cap=count(CAP), tension=count(TENSION),
                         total=int(np.count_nonzero(mine)))))
    return rows


def _cam_clay_state(r, view, label, modes, active, ids=None) -> list:
    """By material of modified Cam-Clay (spec 023, D7, D12): its active
    points yielding on the dry side in the last step, and those whose initial
    surface was enlarged to their stress (the mark of their state)."""
    from ..engine.reference.cam_clay import ModifiedCamClay
    from ..engine.reference.laws import DRY
    laws = r.laws() or []
    states = r.states(view.stage)
    if states is None:
        return []
    mat = view.mesh.element_material[view.mesh.point_element].astype(int)
    rows = []
    for k, law in enumerate(laws):
        if not isinstance(law, ModifiedCamClay):
            continue
        mine = active & (mat == k)
        marks = (np.nan_to_num(states[:, 3]) > 0.0) if states.shape[1] >= 4 else \
            np.zeros(len(mine), dtype=bool)
        material = ids[k] if ids is not None and k < len(ids) else str(k + 1)
        rows.append((say("fem.report.cam_clay", stage=label, material=material),
                     say("fem.report.cam_clay.value", dry=int(np.count_nonzero(mine & (modes & DRY > 0))),
                         total=int(np.count_nonzero(mine)),
                         enlarged=int(np.count_nonzero(mine & marks)))))
    return rows


def not_converged(reached: float, smallest: float, increments: int, cuts: int):
    """How far a stage that did not converge got, as the report says it."""
    return say("fem.report.failed.value", reached=_n(reached), smallest=_n(smallest),
               increments=increments, cuts=cuts)


def apex_no_dilatancy(points: int):
    """The points of a stage at the Mohr-Coulomb apex with psi = 0 (spec 038,
    RF-4), as the report and the window say it."""
    return say("fem.report.apex_no_dilatancy.value", points=points)


def regularized(run: dict):
    """How a stage went by the regularized path (spec 011, D22;
    ``store.Results.solution``, its ``regularized``), as the report says it."""
    values = dict(kappa=_n(run["kappa"]),
                  viscosities=", ".join(_n(v) for v in run["viscosities"]),
                  load=run["load_iterations"], relaxations=run["relaxations"],
                  overstress=_n(run["overstress"]), closing=_n(run["closing_residual"]))
    if run["normal_reached"] is None:
        return say("fem.report.regularized.forced", **values)
    return say("fem.report.regularized.value", normal=_n(run["normal_reached"]), **values)


def solution(s: dict):
    """How a stage was solved (``store.Results.solution``), as the report
    says it."""
    if s["increments"] is None:
        return say("fem.report.solution.old", steps=s["steps"], cuts=s["cuts"],
                   tolerance=_n(s["tolerance"]))
    code = "fem.report.solution.floor" if s["at_floor"] else "fem.report.solution.value"
    return say(code, increments=s["increments"], cuts=s["cuts"],
               iterations=s["most_iterations"], tolerance=_n(s["tolerance"]),
               floor=s["at_floor"])


def report(m: md.Model, opened=None) -> tuple[Section, ...]:
    """The sections of the report of ``m`` and, with ``opened`` (what
    ``results.calculate.open_results`` gives), of its results."""
    u = _Units(m)
    out = (_summary(m), _analysis(m, u), _field(m, u), _boundaries(m, u), _materials(m, u),
           _conditions_loads(m, u), _mesh(m, u), _deciding(m), _results(m, u, opened))
    lined = _liners(m, u, opened)
    if lined is not None:
        out = out + (lined,)
    bolted = _bolts(m, u, opened)
    if bolted is not None:
        out = out + (bolted,)
    jointed = _joints(m, u, opened)
    if jointed is not None:
        out = out + (jointed,)
    flowed = _flow(m, u, opened)
    if flowed is not None:
        out = out + (flowed,)
    consolidated = _consolidation(m, u, opened)
    if consolidated is not None:
        out = out + (consolidated,)
    heated = _thermal(m, opened)
    if heated is not None:
        out = out + (heated,)
    ssr = _ssr(m, u, opened)
    out = out if ssr is None else out + (ssr,)
    stats = _statistics(m, opened)
    return out if stats is None else out + (stats,)


def _statistics(m: md.Model, opened) -> Section | None:
    """The probabilistic analysis (spec 027, D10, D19; rule 12): its method,
    its samples by state, the factor's mean and deviation and the two
    probabilities of failure with their method (the threshold 1); what
    decides it is in ``deciding``. None for a model without it whose results
    have none: its report does not change."""
    from ..results import statistics as rs
    got = None
    try:
        r = opened.read_anyway() if opened is not None else None
        got = rs.summary(r) if r is not None and r.statistics() is not None else None
    except Exception:                                          # missing, damaged
        got = None
    if got is None and not m.statistics.active:
        return None
    title = say("fem.report.title.statistics")
    if got is None:
        return Section("statistics", title, ((say("fem.report.state"),
                                              say("fem.report.statistics.not_calculated")),))
    c = got["counts"]
    rows = [(say("fem.report.statistics.method"), got["method"]),
            (say("fem.report.statistics.samples"),
             say("fem.report.statistics.samples.value", computed=got["computed"],
                 planned=got["planned"], complete=c["complete"], incomplete=c["incomplete"],
                 invalid=c["invalid"], workers=got["workers"]))]
    if got["status"] == "cancelled":
        rows.append((say("fem.report.state"), say("fem.report.statistics.cancelled")))
    for f in got["failed"]:
        rows.append((say("fem.report.statistics.failed", sample=f["sample"]),
                     f"{word(f['status'])}: {f['reason']}"))
    ssr = got.get("ssr")
    if ssr is not None and got["method"] != md.SENSITIVITY:
        rows.append((say("fem.report.statistics.factor"),
                     say("fem.report.statistics.no_factor") if ssr["mean"] is None else
                     say("fem.report.statistics.factor.value", mean=_n(ssr["mean"]),
                         std=_n(ssr["std"]) if ssr["std"] is not None else "-",
                         n=ssr["with_factor"])))
        for key in ("pf_normal", "pf_fraction"):
            pf = ssr.get(key)
            if pf is not None and pf["value"] is not None:
                rows.append((say(f"fem.report.statistics.{key}"),
                             say("fem.report.statistics.pf.value", pf=_n(100 * pf["value"]),
                                 method=part(f"fem.report.statistics.{key}.method"))))
    return Section("statistics", title, tuple(rows))


def _liners(m: md.Model, u, opened) -> Section | None:
    """The liners (spec 013): their properties, where each is and in which
    stages, and, with results, the largest forces of each in every stage
    (N compression positive) and how many of its beams yielded."""
    if not m.liners and not m.liner_properties and not any(
            c.kind == md.SPRING for c in m.conditions):
        return None
    rows = []
    for p in m.liner_properties:
        comps = []
        for c in p.components:
            size = (f"t {u(c.thickness, Q.LENGTH)}" if c.thickness is not None
                    else f"A {_n(c.area)} m2/m, I {_n(c.inertia)} m4/m")
            strengths = ("-" if c.tension is None else
                         f"{u(c.tension, Q.PRESSURE)} / {u(c.compression, Q.PRESSURE)}")
            comps.append(say("fem.report.liner_component", E=u(c.E, Q.PRESSURE), nu=_n(c.nu),
                             size=size, strengths=strengths,
                             gamma=u(c.unit_weight, Q.UNIT_WEIGHT)))
        rows.append((say("fem.report.liner_property",
                         property=f"{p.id}" + (f" ({p.name})" if p.name else "")),
                     say("fem.report.liner_property.value", formulation=p.formulation,
                         layers=p.layers, components="; ".join(comps))))
    from ..model import liners as _ml
    for k, x in enumerate(m.interfaces):
        first = x.installed.index(True) if True in x.installed else 0
        rows.append((say("fem.report.interface", interface=_ml.owner_name(m, len(m.liners) + k)),
                     say("fem.report.interface.value", liner=x.liner, plus=x.joint_plus or "-",
                         minus=x.joint_minus or "-", stage=m.stages[first].id)))
    for k, x in enumerate(m.piles):
        first = x.installed.index(True) if True in x.installed else 0
        tip = ("-" if x.tip_resistance is None else
               f"Qb {u(x.tip_resistance, Q.FORCE)}, "
               f"kb {u(x.tip_stiffness, Q.JOINT_STIFFNESS)}, Ab {u(x.base_area, Q.AREA)}")
        rows.append((say("fem.report.pile",
                         pile=_ml.owner_name(m, len(m.liners) + len(m.interfaces) + k)),
                     say("fem.report.pile.value", section=x.section, shaft=x.shaft,
                         spacing=u(x.spacing, Q.LENGTH), diameter=u(x.diameter, Q.LENGTH),
                         perimeter=u(x.shaft_perimeter, Q.LENGTH), tip=tip,
                         stage=m.stages[first].id)))
    for k, ln in enumerate(m.liners):
        on = [s.id for s, v in zip(m.stages, ln.installed) if v]
        rows.append((say("fem.report.liner", liner=f"{k}" + (f" ({ln.name})" if ln.name else "")),
                     say("fem.report.liner.value", property=ln.property,
                         boundary=ln.span.boundary, stages=", ".join(on) or "-",
                         hinges=", ".join(u.point(h) for h in ln.hinges) or "-",
                         ends=_n([ln.fixed_start, ln.fixed_end]))))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        if r is not None:
            from ..model import liners as ml
            from ..results import liners as rl
            from ..results import links as rk
            for k in range(r.n_stages):
                info = r.stage_info(k)
                label = part("fem.report.stage_named", stage=info["id"], name=info["name"]) \
                    if info["name"] else part("fem.report.stage", stage=info["id"])
                for liner, e in sorted(rl.extremes(rl.rows(r, k)).items()):
                    head = (say("fem.report.liner_forces", stage=label, liner=liner)
                            if liner < len(m.liners) else
                            say("fem.report.support_forces", stage=label,
                                owner=ml.owner_name(m, liner)))
                    rows.append((head,
                                 say("fem.report.liner_forces.value", N=u(e["N"], Q.FORCE),
                                     V=u(e["V"], Q.FORCE), M=u(e["M"], Q.MOMENT),
                                     yielded=e["yielded"], beams=e["beams"])))
                # the links (spec 016): the geosynthetics and the tips of the piles
                for owner, e in sorted(rk.extremes(rk.rows(r, k)).items()):
                    rows.append((say("fem.report.support_forces", stage=label,
                                     owner=ml.owner_name(m, owner)),
                                 say("fem.report.link_forces.value", N_min=u(e["N_min"], Q.FORCE),
                                     N_max=u(e["N_max"], Q.FORCE), slack=e["slack"],
                                     at_limit=e["at_limit"], links=e["links"])))
    return Section("liners", say("fem.report.title.liners"), tuple(rows))


def _bolts(m: md.Model, u, opened) -> Section | None:
    """The bolts (spec 014): their properties, where each is and in which
    stages, and, with results, per stage the largest axial force of each
    (per bolt, tension positive), the bars at their limit and the points of
    its interface that slip."""
    if not m.bolts and not m.bolt_properties:
        return None
    rows = []
    for p in m.bolt_properties:
        interface = ("-" if p.bond_stiffness is None else
                     f"k {u(p.bond_stiffness, Q.PRESSURE)}, q_max "
                     f"{u(p.bond_strength, Q.BOND_STRENGTH)}")
        rows.append((say("fem.report.bolt_property",
                         property=f"{p.id}" + (f" ({p.name})" if p.name else "")),
                     say("fem.report.bolt_property.value", kind=p.kind, E=u(p.E, Q.PRESSURE),
                         area=u(p.section_area, Q.AREA), capacity=u(p.capacity, Q.FORCE),
                         residual=u(p.residual, Q.FORCE), spacing=u(p.spacing, Q.LENGTH),
                         interface=interface, pretension=u(p.pretension, Q.FORCE))))
    for k, b in enumerate(m.bolts):
        on = [s.id for s, v in zip(m.stages, b.installed) if v]
        rows.append((say("fem.report.bolt", bolt=f"{k}" + (f" ({b.name})" if b.name else "")),
                     say("fem.report.bolt.value", property=b.property, head=u.point(b.head),
                         tail=u.point(b.tail), stages=", ".join(on) or "-")))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        if r is not None:
            from ..results import bolts as rb
            for k in range(r.n_stages):
                info = r.stage_info(k)
                label = part("fem.report.stage_named", stage=info["id"], name=info["name"])                     if info["name"] else part("fem.report.stage", stage=info["id"])
                for bolt, e in sorted(rb.extremes(rb.tables(r, k)).items()):
                    rows.append((say("fem.report.bolt_forces", stage=label, bolt=bolt),
                                 say("fem.report.bolt_forces.value", N=u(e["N"], Q.FORCE),
                                     limit=e["limit"], bars=e["bars"], slipping=e["slipping"],
                                     points=e["points"])))
    return Section("bolts", say("fem.report.title.bolts"), tuple(rows))


def _joints(m: md.Model, u, opened) -> Section | None:
    """The joints (spec 015): their properties, where each is, its ends and
    its stages, and, with results, per stage the largest sigma_n
    (compression positive) and |tau| of each and how many pairs slip or
    are open."""
    if not m.joints and not m.joint_properties:
        return None
    from ..model import joints as mj
    rows = []
    for p in m.joint_properties:
        if p.criterion == md.JOINT_MOHR_COULOMB:
            strength = (f"c {_n(p.cohesion)} kPa, phi {_n(p.phi)}, psi {_n(p.psi)}, "
                        f"tension {_n(p.tension)} kPa")
            if p.residual:
                strength += (f"; residual c {_n(p.residual_cohesion)}, phi "
                             f"{_n(p.residual_phi)}, tension {_n(p.residual_tension)}")
        elif p.criterion == md.JOINT_BARTON_BANDIS:
            strength = (f"JRC {_n(p.jrc)}, JCS {_n(p.jcs)} kPa, phi_r {_n(p.phi_r)}, "
                        f"phi_max {_n(p.max_angle)}, psi {_n(p.psi)}")
        else:
            strength = "-"
        if p.max_closure is not None:
            strength += f"; max closure {_n(p.max_closure)} m (Bandis)"
        rows.append((say("fem.report.joint_property",
                         property=f"{p.id}" + (f" ({p.name})" if p.name else "")),
                     say("fem.report.joint_property.value", criterion=p.criterion,
                         kn=_n(p.kn), ks=_n(p.ks), strength=strength, ssr=word(
                             "yes" if p.ssr else "no"))))
    for k, j in enumerate(m.joints):
        b = m.boundary(j.boundary)
        on = [s.id for s, v in zip(m.stages, j.installed) if v]
        slips = [s.id for s, v in zip(m.stages, j.slips) if v]
        rows.append((say("fem.report.joint", joint=mj.joint_name(m, k)),
                     say("fem.report.joint.value", property=j.property,
                         vertices=len(b.vertices) if b is not None else 0,
                         ends=f"{'open' if j.open_start else 'closed'}, "
                              f"{'open' if j.open_end else 'closed'}",
                         stages=", ".join(on) or "-", slips=", ".join(slips) or "-")))
    if any(j.xfem for j in m.joints) and m.mesh is not None:
        # the XFEM joints (spec 031, D3, D4, D6; rule 12): what is represented
        # of each, the slivers and the rule
        from ..model import xfem as mx
        try:
            laid = mx.laid(m, m.mesh)
        except (md.ModelError, ValueError):
            laid = None
        if laid is not None:
            en = laid.enrichment
            for i, k in enumerate(laid.joints):
                cut = sum(1 for c in en.cut if any(s.joint == i and s.minus_element == c.element
                                                   for s in en.segments))
                rows.append((say("fem.report.joint_xfem", joint=mj.joint_name(m, k)),
                             say("fem.report.joint_xfem.value",
                                 represented=_n(en.represented[i]), drawn=_n(en.drawn[i]),
                                 cut=cut, copies=len(en.copies), through=en.through,
                                 near=_n(en.near), merged=en.merged,
                                 tau=_n(en.tau))))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        if r is not None:
            from ..results import joints as rj
            for k in range(r.n_stages):
                info = r.stage_info(k)
                label = part("fem.report.stage_named", stage=info["id"], name=info["name"])                     if info["name"] else part("fem.report.stage", stage=info["id"])
                for joint, e in sorted(rj.extremes(rj.tables(r, k)).items()):
                    rows.append((say("fem.report.joint_values", stage=label,
                                     joint=mj.owner_name(m, joint)
                                     if joint < len(mj.joint_owners(m)) else str(joint)),
                                 say("fem.report.joint_values.value",
                                     sigma_n=u(e["sigma_n"], Q.PRESSURE),
                                     tau=u(e["tau"], Q.PRESSURE), slipping=e["slipping"],
                                     open=e["open"], points=e["points"])))
    return Section("joints", say("fem.report.title.joints"), tuple(rows))


def _flow(m: md.Model, u, opened) -> Section | None:
    """The flow (spec 017, D9, D10, D12; rule 12): its conditions, and,
    with results, per stage whether it converged and in how many passes,
    the stage it was solved in, the balance, the seepage face, the flux of
    every discharge section and what was said of it (conditions ignored,
    suction cut, total heads over the ground where no water table ponds, the
    warnings of the solver)."""
    from ..model import flow as fl
    if not fl.uses_flow(m):
        return None
    rows = []
    for k, c in enumerate(m.flow_conditions):
        where = (f"{c.span.boundary} {c.span.start}-{c.span.end}" if c.span is not None
                 else str(c.vertex))
        values = (", ".join(_n(v) for v in c.values) if c.values else "-")
        on = [s.id for s, v in zip(m.stages, c.active) if v]
        rows.append((say("fem.report.flow_condition", condition=str(k)),
                     say("fem.report.flow_condition.value", kind=c.kind, where=where,
                         values=values, stages=", ".join(on) or "-",
                         face=word("yes" if c.seepage_face else "no"))))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        if r is not None:
            from ..results import flow as rflow
            for k in range(r.n_stages):
                if r.flow(k) is None:
                    continue
                fv = rflow.FlowView(r, k)
                d, b = fv.data, fv.balance()
                info = r.stage_info(k)
                label = part("fem.report.stage_named", stage=info["id"], name=info["name"])                     if info["name"] else part("fem.report.stage", stage=info["id"])
                notes = d["notes"]
                rows.append((say("fem.report.flow_stage", stage=label),
                             say("fem.report.flow_stage.value",
                                 converged=word("yes" if d["converged"] else "no"),
                                 iterations=d["iterations"],
                                 solved_in=r.stage_info(d["solved_in"])["id"],
                                 inflow=_n(b.inflow), outflow=_n(b.outflow),
                                 imbalance=_n(b.imbalance),
                                 face=len(d["seepage_nodes"]),
                                 cut=notes.get("suction_cut", 0),
                                 ignored=", ".join(str(i) for i in notes.get("ignored", []))
                                 or "-",
                                 ponding=", ".join(str(i) for i in notes.get("ponding", []))
                                 or "-")))
                if "time" in notes:                       # a transient (spec 018, D13)
                    rows.append((say("fem.report.flow_transient", stage=label),
                                 say("fem.report.flow_transient.value",
                                     time=_n(notes["time"]), span=_n(notes.get("span", 0.0)),
                                     steps=notes.get("time_steps", 0),
                                     dt=_n(notes.get("dt", 0.0)),
                                     stored=_n(notes.get("stored_water", 0.0)),
                                     change=_n(notes.get("storage_change", 0.0)))))
                if notes.get("suction_taken"):
                    rows.append((say("fem.report.flow_suction", stage=label),
                                 notes["suction_taken"]))
                if notes.get("warning"):
                    rows.append((say("fem.report.flow_warning", stage=label),
                                 str(notes["warning"])))
                for s in m.discharge_sections:
                    rows.append((say("fem.report.flow_section", stage=label,
                                     section=s.name or "-"), _n(fv.section(s.vertices))))
    return Section("flow", say("fem.report.title.flow"), tuple(rows))


def _consolidation(m: md.Model, u, opened) -> Section | None:
    """The coupling to the pore water (spec 019; rule 12): per stage whether
    it is a consolidation and its time, and, with results, how long it lasted,
    theta, how many elements were coupled and the largest excess at its end.
    None for a model without it: its report does not change."""
    from ..model import translate
    if not translate.consolidates(m):
        return None
    rows = []
    for s in m.stages:
        rows.append((say("fem.report.consolidation_stage", stage=s.id),
                     say("fem.report.consolidation_stage.value",
                         consolidation=word("yes" if s.consolidation else "no"),
                         time="-" if s.time is None else _n(s.time))))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        if r is not None:
            for k in range(r.n_stages):
                c = r.consolidation(k)
                if c is None:
                    continue
                info = r.stage_info(k)
                label = (part("fem.report.stage_named", stage=info["id"], name=info["name"])
                         if info["name"] else part("fem.report.stage", stage=info["id"]))
                nodes, _points = r.excess(k)
                top = float(np.nanmax(np.abs(nodes))) if len(nodes) else 0.0
                rows.append((say("fem.report.consolidation_result", stage=label),
                             say("fem.report.consolidation_result.value",
                                 duration=_n(c["duration"]), theta=_n(c["theta"]),
                                 coupled=c["coupled"], excess=u(top, Q.PRESSURE))))
                if c["since"] is not None:                # spec 041, D7
                    since = r.stage_info(c["since"])["id"]
                    rows.append((say("fem.report.consolidation_degree", stage=label),
                                 say("fem.report.consolidation_degree.none", since=since)
                                 if c["degree"] is None else
                                 say("fem.report.consolidation_degree.value",
                                     degree=_n(c["degree"]), since=since)))
    return Section("consolidation", say("fem.report.title.consolidation"), tuple(rows))


def _thermal(m: md.Model, opened) -> Section | None:
    """The heat (spec 029; rule 12): per stage, with results, how it was
    solved, its range of temperature, its balance and its warnings. None for
    a model without a thermal analysis: its report does not change."""
    if not m.thermal.enabled:
        return None
    rows = [(say("fem.report.thermal_mode"),
             say("fem.deciding.thermal_mode.transient" if m.thermal.transient
                 else "fem.deciding.thermal_mode.steady"))]
    from ..model import thermal as _thermal
    if _thermal.expands(m):
        # spec 030 (D14): every expansion that acts, of a material or a liner property
        owners = [(f"{mat.id!r}", mat.thermal.expansion) for mat in m.materials
                  if mat.thermal is not None and mat.thermal.expansion]
        owners += [(f"{x.id!r}", x.expansion) for x in m.liner_properties if x.expansion]
        for owner, alpha in owners:
            rows.append((say("fem.report.thermal_expansion", owner=owner),
                         say("fem.report.thermal_expansion.value", alpha=_n(alpha))))
    if opened is not None:
        try:
            r = opened.read_anyway()
        except Exception:                                          # missing, damaged
            r = None
        for k in range(r.n_stages if r is not None else 0):
            d = r.thermal(k)
            if d is None:
                continue
            info = r.stage_info(k)
            label = (part("fem.report.stage_named", stage=info["id"], name=info["name"])
                     if info["name"] else part("fem.report.stage", stage=info["id"]))
            n, b = d["notes"], d["notes"].get("balance", {})
            t = d["temperature"][~np.isnan(d["temperature"])]
            rows.append((say("fem.report.thermal_stage", stage=label),
                         say("fem.report.thermal_stage.value",
                             low=_n(float(t.min()) if len(t) else float("nan")),
                             high=_n(float(t.max()) if len(t) else float("nan")),
                             converged=word("yes" if n.get("converged") else "no"),
                             steps=n.get("steps", 0), stored=_n(b.get("stored", 0.0)),
                             fixed=_n(b.get("fixed", 0.0)), convection=_n(b.get("convection", 0.0)),
                             flux=_n(b.get("flux", 0.0)), source=_n(b.get("source", 0.0)))))
            if "advection" in b:                               # spec 034 (D10, D11)
                pe = n.get("advection", {}).get("peclet", {}).get("largest")
                rows.append((say("fem.report.thermal_advection", stage=label),
                             say("fem.report.thermal_advection.value",
                                 advection=_n(b["advection"]),
                                 peclet=_n(pe) if pe is not None else "-")))
            if "surface" in b:                                 # spec 035 (D21)
                rows.append((say("fem.report.thermal_surface", stage=label),
                             say("fem.report.thermal_surface.value", surface=_n(b["surface"]))))
            for dv in n.get("thermosyphons", {}).get("devices", []):      # spec 035 (D13)
                rows.append((say("fem.report.thermal_device", stage=label,
                                 condition=dv["condition"]),
                             say("fem.report.thermal_device.value", working=dv["working_steps"],
                                 steps=dv["steps"], heat=_n(dv["heat"]))))
            if "latent" in b:                                  # spec 033 (D16)
                rows.append((say("fem.report.thermal_latent", stage=label),
                             say("fem.report.thermal_latent.value", latent=_n(b["latent"]))))
            for w in thermal_warnings(n):
                rows.append((say("fem.report.thermal_warning", stage=label), w))
            strain = d.get("strain")
            if strain is not None and np.isfinite(strain).any():
                rows.append((say("fem.report.thermal_strain", stage=label),
                             say("fem.report.thermal_strain.value",
                                 low=_n(float(np.nanmin(strain))),
                                 high=_n(float(np.nanmax(strain))))))
    return Section("thermal", say("fem.report.title.thermal"), tuple(rows))


def ssr_warnings(s, u) -> list:
    """What the factor may owe to something else than the failure of the
    ground (spec 038, D25, D28, D31; rule 12), as rows of the report: the
    cap of iterations, a single element, a change of materials in the
    stage, a surface of the ground that is held (spec 042, D3). Empty for the results of before the v0.0.186."""
    rows = []
    if s.by_the_cap:
        rows.append((say("fem.report.ssr.by_the_cap"),
                     say("fem.report.ssr.by_the_cap.value", factor=_n(s.closing.factor),
                         cap=s.max_iterations)))
    if s.local is not None:
        rows.append((say("fem.report.ssr.local"),
                     say("fem.report.ssr.local.value", x=u(s.local.place[0], Q.LENGTH),
                         y=u(s.local.place[1], Q.LENGTH), element=s.local.element)))
    if s.material_changes:
        rows.append((say("fem.report.ssr.material_changes"),
                     say("fem.report.ssr.material_changes.value", elements=s.material_changes)))
    for p, q, held in s.fixed_surface:
        rows.append((say("fem.report.ssr.fixed_surface"),
                     say("fem.report.ssr.fixed_surface.value", start=u.point(p), end=u.point(q),
                         held=" ".join(held))))
    return rows


def _ssr(m: md.Model, u, opened) -> Section | None:
    """The strength reduction (spec 009, T13; rule 12): the factor, the
    interval, why the search stopped, the counts and the table of trials;
    what decides it is in ``deciding``. None for a model without SSR whose
    results have none: its report does not change."""
    s = None
    try:
        s = opened.read_anyway().ssr() if opened is not None else None
    except Exception:                                          # missing, damaged
        s = None
    if s is None and not m.ssr.active:
        return None
    title = say("fem.report.title.ssr")
    if s is None:
        return Section("ssr", title, ((say("fem.report.state"),
                                       say("fem.report.ssr.not_calculated")),))
    rows = [(say("fem.report.ssr.stage"), say("fem.report.stage", stage=s.stage_id))]
    if s.status == "cancelled":
        rows.append((say("fem.report.ssr.reason"), say("fem.report.ssr.cancelled")))
        return Section("ssr", title, tuple(rows))
    rows += [(say("fem.report.ssr.factor"),
              say("fem.report.ssr.no_factor") if s.factor is None else
              say("fem.report.ssr.factor.value", factor=_n(s.factor),
                  lower=_n(s.interval[0]), upper=_n(s.interval[1]))),
             (say("fem.report.ssr.reason"), say(f"fem.report.ssr.{s.reason}")),
             (say("fem.report.ssr.trials"),
              say("fem.report.ssr.trials.value", trials=len(s.trials), computed=s.computed,
                  batches=s.batches, workers=s.workers)),
             (say("fem.report.ssr.elements"),
              say("fem.report.ssr.elements.value", reduced=s.reduced_elements,
                  elastic=s.elastic_elements))]
    taken = sum(t.regularized for t in s.trials)
    if taken:
        rows.append((say("fem.report.ssr.regularized"),
                     say("fem.report.ssr.regularized.value", n=taken, trials=len(s.trials))))
    rows += ssr_warnings(s, u)
    for t in s.trials:
        if t.converged and not t.solved:
            value = say("fem.report.ssr.trial.unsolved")
        elif t.converged:
            value = say("fem.report.ssr.trial.converged", u=u(t.displacement, Q.LENGTH),
                        iterations=t.iterations)
        else:
            value = say("fem.report.ssr.trial.failed", reached=_n(t.reached),
                        smallest=_n(t.smallest), iterations=t.iterations)
            if t.cause:
                value = say("fem.report.ssr.trial.cause", said=as_nested(value),
                            cause=as_nested(say(f"fem.report.ssr.cause.{t.cause}")))
            if t.place is not None:
                value = say("fem.report.ssr.trial.place", said=as_nested(value),
                            x=u(t.place[0], Q.LENGTH), y=u(t.place[1], Q.LENGTH))
        if t.regularized:
            value = say("fem.report.ssr.trial.by_the_path" if t.converged
                        else "fem.report.ssr.trial.nor_the_path", said=as_nested(value))
        rows.append((say("fem.report.ssr.trial", trial=t.index, factor=_n(t.factor)), value))
    return Section("ssr", title, tuple(rows))


def decided(m: md.Model) -> tuple[Section, Section]:
    """The mesh and what decides the result, without the results: what the
    interpretation shows beside a field (spec 006, RF-20)."""
    return _mesh(m, _Units(m)), _deciding(m)


def to_text(sections) -> str:
    out = []
    for s in sections:
        out += [s.title, "-" * len(s.title)]
        width = max((len(label) for label, _ in s.rows), default=0)
        out += [f"{label.ljust(width)}  {value}" for label, value in s.rows]
        out.append("")
    return "\n".join(out)


def to_html(sections) -> str:
    e = html.escape
    out = ['<!DOCTYPE html>', '<html><head><meta charset="utf-8"><title>OGR FEM2D</title></head>',
           "<body>"]
    for s in sections:
        out.append(f'<h2 id="{e(s.key)}">{e(s.title)}</h2>')
        out.append("<table>")
        out += [f"<tr><th>{e(label)}</th><td>{e(value)}</td></tr>" for label, value in s.rows]
        out.append("</table>")
    out.append("</body></html>")
    return "\n".join(out)
