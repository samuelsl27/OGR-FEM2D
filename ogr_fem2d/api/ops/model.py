# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The operations that edit a model (spec 006, T12; RF-6 to RF-8): every edit
of ``model/edit.py``, ``stages.py``, ``cuts.py`` and ``shapes.py`` as a named
operation, each one undo step.

The names are those of OGR Slip2D where they do the same (``boundary_add``,
``boundary_edit``, ``material_set``, ``material_assign``,
``material_delete``, ``load_set``, ``load_delete``); what Slip2D does not
have takes the same form (``stage_add``, ``field_set``, ``condition_set``).

A stretch of a boundary is given by the boundary and two of its vertices
(``start``, ``end``, forward in its order of vertices), or by the boundary
alone for all of it (spec 004, ``Span``). Points are ``[x, y]`` in metres;
values in kN, kPa and kN/m3, as the model keeps them; the field stress
compression positive, and a normal load positive into the ground (spec
004, D6).

Drawing a boundary or moving one puts the vertices of its cuts with the
others (``cuts.cut``, RF-2) unless ``cut`` is false, and the answer lists
them.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Any, Optional

from ogr_core.api import InvalidArgument, unknown
from ogr_core.api.coerce import coerce_value, point, points

from ...engine.initial_stress import Stratum
from ...model import cuts, shapes, stages
from ...model import edit as ed
from ...model import model as md
from ..messages import say
from ..registry import OPERATIONS
from ..workspace import edit, model_errors

BOUNDARY_OPS = ("delete", "rename", "change_type", "set_closed", "translate", "move_vertex",
                "insert_vertex", "delete_vertex", "set_arc", "set_divisions",
                # spec 037 (D10)
                "rotate", "scale", "copy", "set_vertices")


def _opt(value, hint, where):
    return None if value is None else coerce_value(value, hint, where)


def _span(boundary, start, end) -> md.Span:
    if not isinstance(boundary, str) or not boundary:
        raise InvalidArgument(say("fem.argument.text", where="boundary"))
    if (start is None) != (end is None):
        raise InvalidArgument(say("fem.span.both"))
    return md.Span(boundary, None if start is None else point(start, "start"),
                   None if end is None else point(end, "end"))


def _where(boundary, start, end, vertex):
    """(span, vertex): a stretch of a boundary, or a vertex."""
    if (boundary is None) == (vertex is None):
        raise InvalidArgument(say("fem.where.one"))
    if vertex is not None:
        return None, point(vertex, "vertex")
    return _span(boundary, start, end), None


def _stage_id(m: md.Model, stage) -> str | None:
    if stage is None:
        return None
    ids = [s.id for s in m.stages]
    if stage not in ids:
        raise unknown("stage", stage, ids)
    return stage


def _cut(m: md.Model, bid: str, do: bool, added: list) -> md.Model:
    if not do:
        return m
    c = cuts.cut(m, bid)
    added.extend({"boundary": b, "point": list(p)} for b, p in c.added)
    return c.model


# ------------------------------------------------------------ boundaries
#: the kinds a boundary is drawn as here: a joint is drawn with joint_add (spec 015)
_DRAWN_KINDS = tuple(k for k in md.BOUNDARY_KINDS if k != md.JOINT)


@OPERATIONS.operation("boundary_add", toolset="model", mutates=True)
def boundary_add(ws, type: str, points_xy: list, project_id: Optional[str] = None,
                 name: str = "", closed: Optional[bool] = None, arcs: Optional[list] = None,
                 boundary: Optional[str] = None, cut: bool = True) -> dict:
    """Draw a boundary (external, material, excavation, stage or
    tension_crack: an open line with x strictly monotonic whose zone above has
    no tension, spec 020, D2) through ``points_xy``; ``arcs`` gives the centre of the segments that are arcs
    ([{"segment": k, "centre": [x, y]}]). Its cuts with the others become
    vertices of both, unless cut is false."""
    if type not in _DRAWN_KINDS:
        raise unknown("boundary type", type, list(_DRAWN_KINDS))
    pts = points(points_xy, "points_xy")
    closed = _opt(closed, bool, "closed")
    do_cut = coerce_value(cut, bool, "cut")
    attrs = []
    for k, a in enumerate(arcs or ()):
        if not isinstance(a, dict) or set(a) != {"segment", "centre"}:
            raise InvalidArgument(say("fem.arcs.shape", index=k))
        attrs.append(md.SegmentAttr(coerce_value(a["segment"], int, f"arcs[{k}].segment"),
                                    point(a["centre"], f"arcs[{k}].centre")))
    added: list = []
    out: dict = {}

    def change(m):
        bid = boundary or ed.next_id(m, type)
        out["boundary"] = bid
        m = ed.add_boundary(m, type, pts, closed, tuple(sorted(attrs, key=lambda s: s.index)),
                            bid, name)
        return _cut(m, bid, do_cut, added)

    handle, _m = edit(ws, project_id, say("fem.step.boundary_add"), change)
    return {"project_id": handle.id, "boundary": out["boundary"], "cuts": added}


@OPERATIONS.operation("external_around", toolset="model", mutates=True)
def external_around(ws, left: float, right: float, bottom: float, top: float,
                    project_id: Optional[str] = None, cut: bool = True) -> dict:
    """Draw the external boundary as a rectangle around what is drawn, at
    the four margins given (m). None has a default: how far the external
    boundary is changes the result, and it is the engineer's to say (spec
    042, D12)."""
    margins = [coerce_value(v, float, k) for k, v in
               (("left", left), ("right", right), ("bottom", bottom), ("top", top))]
    do_cut = coerce_value(cut, bool, "cut")
    added: list = []
    out: dict = {}

    def change(m):
        out["boundary"] = ed.next_id(m, md.EXTERNAL)
        m = ed.add_external_around(m, *margins, out["boundary"])
        out["points"] = [list(v) for v in m.boundary(out["boundary"]).vertices]
        return _cut(m, out["boundary"], do_cut, added)

    handle, _m = edit(ws, project_id, say("fem.step.boundary_add"), change)
    return {"project_id": handle.id, **out, "cuts": added}


@OPERATIONS.operation("boundary_circle", toolset="model", mutates=True)
def boundary_circle(ws, type: str, centre: list, project_id: Optional[str] = None,
                    radius: Optional[float] = None, through: Optional[list] = None,
                    name: str = "", boundary: Optional[str] = None, cut: bool = True) -> dict:
    """Draw a circle as four arcs, by its centre and its radius or a point
    it goes through."""
    c = point(centre, "centre")
    if (radius is None) == (through is None):
        raise InvalidArgument(say("fem.circle.one"))
    with model_errors():
        if radius is not None:
            vertices, segments = shapes.circle(c, coerce_value(radius, float, "radius"))
        else:
            vertices, segments = shapes.circle_through(c, point(through, "through"))
    return boundary_add(ws, type, [list(v) for v in vertices], project_id, name, True,
                        [{"segment": s.index, "centre": list(s.arc)} for s in segments],
                        boundary, cut)


#: what ``boundary_edit`` does to several boundaries at once
_TOGETHER = ("delete", "translate", "rotate", "scale", "copy")


@OPERATIONS.operation("boundary_edit", toolset="model", mutates=True)
def boundary_edit(ws, boundary: Any, op: str, project_id: Optional[str] = None,
                  name: Optional[str] = None, new_type: Optional[str] = None,
                  closed: Optional[bool] = None, dx: float = 0.0, dy: float = 0.0,
                  point_xy: Optional[list] = None, to_xy: Optional[list] = None,
                  index: Optional[int] = None, segment: Optional[int] = None,
                  centre: Any = None, divisions: Optional[int] = None,
                  with_dependents: bool = False, cut: bool = True,
                  angle: Optional[float] = None, sx: Optional[float] = None,
                  sy: Optional[float] = None, vertices_xy: Optional[list] = None,
                  growth: float = 1.0) -> dict:
    """Edit or delete a boundary: delete, rename, change_type, set_closed,
    translate, move_vertex (point_xy to to_xy, in every boundary that has
    it), insert_vertex (point_xy on segment), delete_vertex (index),
    set_arc (segment, centre or null), set_divisions (segment, divisions
    or null, and growth: how many times each division is longer than the one
    before, from the segment's first vertex; 1, equal); and (spec 037, D10) rotate (angle in degrees about centre),
    scale (sx, and sy or sx, about centre), copy (moved by dx, dy: its id
    in ``copy``), set_vertices (vertices_xy). ``boundary``: an id, or for
    delete, translate, rotate, scale and copy a list of them (spec 040,
    D26): all of them or none, one step to undo (the copies' ids in
    ``copies``)."""
    if op not in BOUNDARY_OPS:
        raise unknown("boundary_edit op", op, list(BOUNDARY_OPS))
    many = isinstance(boundary, (list, tuple))
    ids = [coerce_value(b, str, "boundary") for b in (boundary if many else [boundary])]
    if not ids or (many and op not in _TOGETHER):
        raise InvalidArgument(say("fem.boundary.together", ops=", ".join(_TOGETHER)))
    do_cut = coerce_value(cut, bool, "cut")
    added: list = []
    copied: list = []

    def change(m):
        for bid in ids:
            m = change_one(m, bid)
        return m

    def change_one(m, boundary):
        if op == "delete":
            return ed.delete_boundary(m, boundary, coerce_value(with_dependents, bool,
                                                                "with_dependents"))
        if op == "rename":
            return ed.rename_boundary(m, boundary, name or "")
        if op == "change_type":
            if new_type not in _DRAWN_KINDS:
                raise unknown("boundary type", new_type, list(_DRAWN_KINDS))
            return ed.set_boundary_kind(m, boundary, new_type)
        if op == "set_closed":
            return ed.set_closed(m, boundary, coerce_value(closed, bool, "closed"))
        if op == "translate":
            m = ed.translate_boundary(m, boundary, coerce_value(dx, float, "dx"),
                                      coerce_value(dy, float, "dy"))
            return _cut(m, boundary, do_cut, added)
        if op == "move_vertex":
            m = ed.move_vertex(m, point(point_xy, "point_xy"), point(to_xy, "to_xy"))
            return _cut(m, boundary, do_cut, added)
        if op == "rotate":
            m = ed.rotate_boundary(m, boundary, point(centre, "centre"),
                                   coerce_value(angle, float, "angle"))
            return _cut(m, boundary, do_cut, added)
        if op == "scale":
            m = ed.scale_boundary(m, boundary, point(centre, "centre"),
                                  coerce_value(sx, float, "sx"), _opt(sy, float, "sy"))
            return _cut(m, boundary, do_cut, added)
        if op == "copy":
            m, new_id = ed.copy_boundary(m, boundary, coerce_value(dx, float, "dx"),
                                         coerce_value(dy, float, "dy"))
            copied.append(new_id)
            return _cut(m, new_id, do_cut, added)
        if op == "set_vertices":
            if not isinstance(vertices_xy, (list, tuple)) or len(vertices_xy) < 2:
                raise InvalidArgument(say("fem.vertices.few"))
            m = ed.set_vertices(m, boundary, [point(v, f"vertices_xy[{k}]")
                                              for k, v in enumerate(vertices_xy)])
            return _cut(m, boundary, do_cut, added)
        if op == "insert_vertex":
            return ed.insert_vertex(m, boundary, coerce_value(segment, int, "segment"),
                                    point(point_xy, "point_xy"))
        if op == "delete_vertex":
            return ed.delete_vertex(m, boundary, coerce_value(index, int, "index"))
        if op == "set_arc":
            return ed.set_arc(m, boundary, coerce_value(segment, int, "segment"),
                              None if centre is None else point(centre, "centre"))
        return ed.set_divisions(m, boundary, coerce_value(segment, int, "segment"),
                                _opt(divisions, int, "divisions"),
                                coerce_value(growth, float, "growth"))

    handle, _m = edit(ws, project_id, say("fem.step.boundary_edit", op=op), change)
    out = {"project_id": handle.id, "boundary": boundary, "op": op, "cuts": added}
    if copied:
        out["copy"], out["copies"] = copied[0], copied
    return out


# ------------------------------------------------------------- materials
_MATERIAL = {"name": str, "E": float, "nu": float, "unit_weight": float,
             "initial_loading": str, "color": str, "law": str, "fit": str, "ssr": bool,
             "use_sat_unit_weight": bool, "aniso_kind": str, "dc_poisson": str, "cc_shear": str,
             "cc_initial": str, "sh_hardening": str, "sh_dilatancy": str, "hs_internal": str}
#: the values of a material that may be cleared besides the laws' (spec 010)
_CLEARED = ("sat_unit_weight", "k", "kz")
#: the parameters of the plastic laws (spec 008, D15), all numbers
_LAW_NUMBERS = tuple(sorted({n for names in md.LAW_PARAMETERS.values() for n in names}
                           - {"fit", "aniso_kind", "dc_poisson", "cc_shear", "cc_initial",
                              "sh_hardening", "sh_dilatancy", "sh_table", "hs_internal"}))


@OPERATIONS.operation("material_set", toolset="model", mutates=True)
def material_set(ws, project_id: Optional[str] = None, material: Optional[str] = None,
                 name: Optional[str] = None, E: Optional[float] = None,
                 nu: Optional[float] = None, unit_weight: Optional[float] = None,
                 initial_loading: Optional[str] = None, color: Optional[str] = None,
                 law: Optional[str] = None, cohesion: Optional[float] = None,
                 phi: Optional[float] = None, psi: Optional[float] = None,
                 tension: Optional[float] = None, residual_cohesion: Optional[float] = None,
                 residual_phi: Optional[float] = None, residual_tension: Optional[float] = None,
                 fit: Optional[str] = None, sigma_ci: Optional[float] = None,
                 mb: Optional[float] = None, s: Optional[float] = None, a: Optional[float] = None,
                 gsi: Optional[float] = None, mi: Optional[float] = None,
                 disturbance: Optional[float] = None, mg: Optional[float] = None,
                 residual_mb: Optional[float] = None, residual_s: Optional[float] = None,
                 residual_a: Optional[float] = None, residual_gsi: Optional[float] = None,
                 clear: Optional[list] = None, ssr: Optional[bool] = None,
                 sat_unit_weight: Optional[float] = None,
                 use_sat_unit_weight: Optional[bool] = None, k: Optional[float] = None,
                 kz: Optional[float] = None, pc_a: Optional[float] = None,
                 pc_b: Optional[float] = None, pc_d: Optional[float] = None,
                 pc_dilation: Optional[float] = None,
                 variations: Optional[list] = None, aniso_kind: Optional[str] = None,
                 e1: Optional[float] = None, e2: Optional[float] = None,
                 e3: Optional[float] = None, nu12: Optional[float] = None,
                 nu13: Optional[float] = None, nu23: Optional[float] = None,
                 g12: Optional[float] = None, aniso_angle: Optional[float] = None,
                 dc_k: Optional[float] = None, dc_kur: Optional[float] = None,
                 dc_n: Optional[float] = None, dc_rf: Optional[float] = None,
                 dc_ef: Optional[float] = None, dc_pa: Optional[float] = None,
                 dc_poisson: Optional[str] = None, dc_kb: Optional[float] = None,
                 dc_m: Optional[float] = None, dc_dphi: Optional[float] = None,
                 cc_m: Optional[float] = None,
                 cc_lambda: Optional[float] = None, cc_kappa: Optional[float] = None,
                 cc_n: Optional[float] = None, cc_pref: Optional[float] = None,
                 cc_shear: Optional[str] = None, cc_g: Optional[float] = None,
                 cc_g_ratio: Optional[float] = None,
                 cc_initial: Optional[str] = None, cc_ocr: Optional[float] = None,
                 cc_pc: Optional[float] = None, sh_hardening: Optional[str] = None,
                 sh_phi: Optional[float] = None, sh_psi: Optional[float] = None,
                 sh_c: Optional[float] = None, sh_ef: Optional[float] = None,
                 sh_ec: Optional[float] = None, sh_table: Optional[list] = None,
                 sh_dilatancy: Optional[str] = None, families: Optional[list] = None,
                 hs_e50: Optional[float] = None, hs_eoed: Optional[float] = None,
                 hs_eur: Optional[float] = None, hs_m: Optional[float] = None,
                 hs_pref: Optional[float] = None, hs_rf: Optional[float] = None,
                 hs_k0: Optional[float] = None, hs_tension: Optional[float] = None,
                 hs_ocr: Optional[float] = None, hs_smin: Optional[float] = None,
                 hs_internal: Optional[str] = None, hs_ei: Optional[float] = None,
                 hs_alpha: Optional[float] = None, hs_kskc: Optional[float] = None) -> dict:
    """Create a material (without ``material``) or change one: name, E and
    nu (kPa; none until given), unit weight (kN/m3), initial loading
    (field_stress, field_stress_and_body_force, body_force, none), colour;
    and its law (spec 008, D15): elastic, mohr_coulomb (cohesion kPa, phi,
    psi degrees; tension kPa, none = no limit; residual_cohesion,
    residual_phi, residual_tension), drucker_prager (cohesion, phi, psi;
    fit plane_strain, outer or inner) or hoek_brown (sigma_ci kPa; mb, s, a
    or gsi, mi, disturbance; mg; residual_mb, residual_s, residual_a or
    residual_gsi; tension kPa, a cut-off sigma_1 <= tension, none = the
    criterion's own, s sigma_ci / mb, spec 042, D31). ``clear``: parameters to set back to none. ``ssr``:
    whether the strength reduction reduces it (true by default; an elastic
    material is never reduced; Hoek-Brown cannot be, spec 009, D9).
    sat_unit_weight (kN/m3) and use_sat_unit_weight: the unit weight below a
    water table, used only if asked (spec 010, D5); k and kz: K and Kz of the
    gravitational field with the real surface (spec 010, D6). Its water is
    hydraulic_set's. power_curve (spec 020, D8, D9): tau = pc_a (sigma_n +
    pc_d)^pc_b (kPa; 1/2 < pc_b <= 1), and pc_dilation, the dilatancy ratio r
    (psi = r phi of the tangent, 0 to 1, 0 by default). ``variations`` (spec
    020, D13): [{"parameter": "E" or "cohesion", "reference": "datum",
    "layer_top" or "slope_distance" (the depth is the shortest distance to the
    ground surface, spec 042, D32), "datum": elevation (datum only), "rate":
    per metre of depth, "cutoff": a maximum (a minimum if the rate is
    negative) or none}], the material's value at the reference; or
    {"parameter", "reference": "table", "table": [[elevation, value], ...]},
    growing elevations, linear between them and constant outside, which does
    not use the material's own value; [] takes them away. anisotropic
    (spec 022, D2-D8): elastic with no E and nu (they are cleared when the
    law is set); aniso_kind transverse (e1, e2, nu12, nu13, g12; plane of
    isotropy 1-3) or orthotropic (also e3, nu23), kPa, nu_ij = -eps_j/eps_i
    under a stress along i; aniso_angle, degrees from x to axis 1,
    anticlockwise (0 by default); axis 3 is out of the plane. duncan_chang
    (spec 022, part F): the hyperbolic law of Duncan and Chang (1970) with
    no E (it is cleared when the law is set): cohesion and phi (degrees) of
    its strength, dc_k and dc_kur (the modulus numbers of primary loading and
    of unloading-reloading), dc_n (exponent), dc_rf (failure ratio, 0 to 1),
    dc_ef (kPa, the modulus past failure and with sigma_3 <= 0), dc_pa (kPa,
    101.325 by default); dc_poisson constant (nu, the material's) or bulk
    (dc_kb, dc_m: B = Kb pa (sigma_3/pa)^m, Duncan et al. 1980; nu is
    cleared); dc_dphi (degrees, 0 by default), what phi falls for ten times
    the confining pressure, phi then the one at pa, only with cohesion 0
    (Duncan et al. 1980, Eq. 12). cam_clay (spec 023): modified Cam-Clay with no E (it is cleared
    when the law is set): cc_m (M, the slope of the critical state line),
    cc_lambda and cc_kappa (the slopes of the virgin and swelling lines in
    v - ln p'), cc_n (N, the specific volume of the virgin line at p' =
    cc_pref, kPa, 1 by default); cc_shear g (cc_g, kPa, constant), nu (the
    material's nu, constant) or ratio (cc_g_ratio, G / p_c, G following the
    size of the yield surface); cc_initial ocr (cc_ocr = p_c/p' at each point)
    or pc (cc_pc, the preconsolidation pressure, kPa). Setting the law or the
    form g or ratio clears nu; each form clears the value of the others; each initial surface clears
    the other's value. strain_hardening (spec 024): the hardening-softening
    Mohr-Coulomb of Vermeer and de Borst (1984), with E and nu; sh_psi, the
    limit dilatancy (degrees); sh_hardening source (sh_phi, the limit
    friction in degrees, sh_c, the intact cohesion in kPa, sh_ef and, for the
    softening of the cohesion, sh_ec) or table (sh_table, 1 to 50 rows
    [kappa, phi in degrees, c in kPa], kappa from 0 and growing);
    sh_dilatancy rowe or no_contraction. The hardening by a table clears
    sh_phi, sh_c, sh_ef and sh_ec; the source's clears the table.
    hardening_soil (spec 026): Hardening Soil (Schanz 1998; Benz 2007) with no
    E (it is cleared when the law is set) and nu its nu_ur; cohesion, phi
    and psi of its failure; hs_e50, hs_eoed and hs_eur (kPa, E_50^ref,
    E_oed^ref and E_ur^ref at p_ref), hs_m (the power), hs_pref (kPa, 100 by
    default), hs_rf (R_f, 0.9), hs_k0 (K_0^nc, 1 - sin phi until given),
    hs_tension (kPa, 0), hs_ocr (1), hs_smin (kPa, p_ref/100 until given);
    hs_internal calibrated (E_i^ref, alpha and K_s/K_c calibrated from
    hs_e50, hs_eoed and K_0^nc; it clears hs_ei, hs_alpha, hs_kskc) or given
    (hs_ei kPa, hs_alpha, hs_kskc; it clears hs_e50, hs_eoed, hs_k0).
    ``families`` (spec 025, D20): the planes of weakness of a jointed rock,
    up to three [{"inclination": degrees from x to the trace of the planes,
    anticlockwise, "property": the id of a Mohr-Coulomb or Barton-Bandis
    joint property}], with the law elastic, mohr_coulomb or hoek_brown as
    its matrix, in plane strain; [] takes them away (kn and ks of the
    property do not act: strength only)."""
    args = dict(name=name, E=E, nu=nu, unit_weight=unit_weight, initial_loading=initial_loading,
                color=color, law=law, cohesion=cohesion, phi=phi, psi=psi, tension=tension,
                residual_cohesion=residual_cohesion, residual_phi=residual_phi,
                residual_tension=residual_tension, fit=fit, sigma_ci=sigma_ci, mb=mb, s=s, a=a,
                gsi=gsi, mi=mi, disturbance=disturbance, mg=mg, residual_mb=residual_mb,
                residual_s=residual_s, residual_a=residual_a, residual_gsi=residual_gsi, ssr=ssr,
                sat_unit_weight=sat_unit_weight, use_sat_unit_weight=use_sat_unit_weight,
                k=k, kz=kz, pc_a=pc_a, pc_b=pc_b, pc_d=pc_d, pc_dilation=pc_dilation,
                aniso_kind=aniso_kind, e1=e1, e2=e2, e3=e3, nu12=nu12, nu13=nu13, nu23=nu23,
                g12=g12, aniso_angle=aniso_angle, dc_k=dc_k, dc_kur=dc_kur, dc_n=dc_n,
                dc_rf=dc_rf, dc_ef=dc_ef, dc_pa=dc_pa, dc_poisson=dc_poisson, dc_kb=dc_kb,
                dc_m=dc_m, dc_dphi=dc_dphi, cc_m=cc_m, cc_lambda=cc_lambda, cc_kappa=cc_kappa, cc_n=cc_n,
                cc_pref=cc_pref, cc_shear=cc_shear, cc_g=cc_g, cc_g_ratio=cc_g_ratio,
                cc_initial=cc_initial,
                cc_ocr=cc_ocr, cc_pc=cc_pc, sh_hardening=sh_hardening, sh_phi=sh_phi,
                sh_psi=sh_psi, sh_c=sh_c, sh_ef=sh_ef, sh_ec=sh_ec, sh_dilatancy=sh_dilatancy,
                hs_e50=hs_e50, hs_eoed=hs_eoed, hs_eur=hs_eur, hs_m=hs_m, hs_pref=hs_pref,
                hs_rf=hs_rf, hs_k0=hs_k0, hs_tension=hs_tension, hs_ocr=hs_ocr,
                hs_smin=hs_smin, hs_internal=hs_internal, hs_ei=hs_ei, hs_alpha=hs_alpha,
                hs_kskc=hs_kskc)
    given = {k: coerce_value(v, _MATERIAL.get(k, float), k) for k, v in args.items()
             if v is not None}
    if sh_table is not None:
        given["sh_table"] = _sh_table(sh_table)
    if "initial_loading" in given and given["initial_loading"] not in md.INITIAL_LOADINGS:
        raise unknown("initial loading", given["initial_loading"], list(md.INITIAL_LOADINGS))
    if "law" in given and given["law"] not in md.LAWS:
        raise unknown("law", given["law"], list(md.LAWS))
    if "fit" in given and given["fit"] not in md.DP_FITS:
        raise unknown("fit", given["fit"], list(md.DP_FITS))
    if "aniso_kind" in given and given["aniso_kind"] not in md.ANISO_KINDS:
        raise unknown("anisotropic kind", given["aniso_kind"], list(md.ANISO_KINDS))
    if "dc_poisson" in given and given["dc_poisson"] not in md.DC_FORMS:
        raise unknown("form of Poisson's ratio", given["dc_poisson"], list(md.DC_FORMS))
    if "cc_shear" in given and given["cc_shear"] not in md.CC_SHEAR_FORMS:
        raise unknown("form of the shear", given["cc_shear"], list(md.CC_SHEAR_FORMS))
    if "cc_initial" in given and given["cc_initial"] not in md.CC_INITIALS:
        raise unknown("initial surface", given["cc_initial"], list(md.CC_INITIALS))
    if "sh_hardening" in given and given["sh_hardening"] not in md.SH_HARDENINGS:
        raise unknown("hardening law", given["sh_hardening"], list(md.SH_HARDENINGS))
    if "sh_dilatancy" in given and given["sh_dilatancy"] not in md.SH_DILATANCIES:
        raise unknown("dilatancy", given["sh_dilatancy"], list(md.SH_DILATANCIES))
    if "hs_internal" in given and given["hs_internal"] not in md.HS_INTERNALS:
        raise unknown("internal parameters", given["hs_internal"], list(md.HS_INTERNALS))
    clearable = ([n for n in _LAW_NUMBERS if n not in md.DEFAULTED_PARAMETERS] + ["sh_table"]
                 + list(_CLEARED))
    for item in clear or []:
        if item not in clearable:
            raise unknown("parameter to clear", item, clearable)
        given[item] = None
    if variations is not None:
        given["variations"] = _variations(variations)
    if families is not None:
        given["families"] = _families(families)
    out: dict = {}

    def change(m):
        values = dict(given)
        if "law" in values:
            # another law: the parameters of the others go (spec 008, D15); the
            # cut-off of Mohr-Coulomb is not the one of Hoek-Brown (spec 042, D31)
            now = None if material is None else m.material(material)
            if now is not None and now.law != values["law"]:
                values.setdefault("tension", None)
            keep = set(md.LAW_PARAMETERS[values["law"]]) | set(md.DEFAULTED_PARAMETERS)
            for name in _LAW_NUMBERS + ("sh_table",):
                if name not in keep:
                    values.setdefault(name, None)
            if values["law"] == md.ANISOTROPIC:
                # its stiffness is its constants: E and nu go (spec 022, rule 7)
                values.setdefault("E", None)
                values.setdefault("nu", None)
            else:
                values.setdefault("aniso_kind", md.TRANSVERSE)
                values.setdefault("aniso_angle", 0.0)
            if values["law"] == md.DUNCAN_CHANG:
                # its modulus is K pa (sigma_3/pa)^n: E goes (spec 022, rule 7)
                values.setdefault("E", None)
            else:
                values.setdefault("dc_pa", md.DC_PA)
                values.setdefault("dc_poisson", md.DC_CONSTANT)
                values.setdefault("dc_dphi", 0.0)
            if values["law"] == md.CAM_CLAY:
                # its bulk modulus is v p'/kappa: E goes (spec 023, rule 7)
                values.setdefault("E", None)
            else:
                values.setdefault("cc_pref", md.CC_PREF)
                values.setdefault("cc_shear", md.CC_G)
                values.setdefault("cc_initial", md.CC_OCR)
            if values["law"] != md.STRAIN_HARDENING:
                values.setdefault("sh_hardening", md.SH_SOURCE)
                values.setdefault("sh_dilatancy", md.SH_ROWE)
            if values["law"] == md.HARDENING_SOIL:
                # its stiffness is E_ur^ref (sigma_3*/...)^m: E goes (spec 026, rule 7)
                values.setdefault("E", None)
            else:
                values.setdefault("hs_pref", md.HS_PREF)
                values.setdefault("hs_rf", md.HS_RF)
                values.setdefault("hs_tension", 0.0)
                values.setdefault("hs_ocr", 1.0)
                values.setdefault("hs_internal", md.HS_CALIBRATED)
        # the internal parameters asked: what the other way takes goes (spec 026, rule 7)
        if given.get("hs_internal") == md.HS_GIVEN:
            for name in ("hs_e50", "hs_eoed", "hs_k0"):
                values.setdefault(name, None)
        if given.get("hs_internal") == md.HS_CALIBRATED:
            for name in ("hs_ei", "hs_alpha", "hs_kskc"):
                values.setdefault(name, None)
        # the hardening law asked: what the other one takes goes (spec 024, rule 7)
        if given.get("sh_hardening") == md.SH_TABLE:
            for name in ("sh_phi", "sh_c", "sh_ef", "sh_ec"):
                values.setdefault(name, None)
        if given.get("sh_hardening") == md.SH_SOURCE:
            values.setdefault("sh_table", None)
        if values.get("dc_poisson") == md.DC_BULK:
            # Poisson's ratio from the bulk modulus: nu goes (spec 022, rule 7)
            values.setdefault("nu", None)
        # what the call asks (not the defaults set back above for another law)
        shear, start = given.get("cc_shear"), given.get("cc_initial")
        if shear in (md.CC_G, md.CC_RATIO) or (values.get("law") == md.CAM_CLAY
                                               and shear is None):
            # G constant or proportional to p_c: nu goes (spec 023, rule 7)
            values.setdefault("nu", None)
        for form, value in md.CC_SHEAR_VALUE.items():
            if shear is not None and form != shear and value != "nu":
                values.setdefault(value, None)
        if start == md.CC_PC:
            values.setdefault("cc_ocr", None)
        if start == md.CC_OCR:
            values.setdefault("cc_pc", None)
        if material is None:
            out["material"] = ed.next_material_id(m)
            return ed.add_material(m, out["material"], **values)
        out["material"] = material
        return ed.set_material(m, material, **values)

    handle, _m = edit(ws, project_id, say("fem.step.material_set"), change)
    return {"project_id": handle.id, "material": out["material"]}


def _families(value, what: str = "families") -> tuple:
    """The families of planes of material_set and ubiquitous_set (spec 025):
    [{"inclination", "property"}]; their rules are the model's."""
    if not isinstance(value, list) or not all(
            isinstance(f, dict) and set(f) == {"inclination", "property"} for f in value):
        raise InvalidArgument(say("fem.families.shape", what=what))
    return tuple(md.JointFamily(coerce_value(f["inclination"], float, f"{what}[{k}].inclination"),
                                coerce_value(f["property"], str, f"{what}[{k}].property"))
                 for k, f in enumerate(value))


@OPERATIONS.operation("ubiquitous_set", toolset="model", mutates=True)
def ubiquitous_set(ws, families: list, project_id: Optional[str] = None,
                   rock: bool = False) -> dict:
    """The post-process of ubiquitous joints (spec 025, D8, D21): up to
    three families [{"inclination": degrees from x to the trace of the
    planes, anticlockwise, "property": the id of a Mohr-Coulomb or
    Barton-Bandis joint property}] ([] takes it away) and ``rock``, whether
    the factor is the least of the joints and of the strength factor of the
    rock (false: of the joints only). The factor is read from the results
    (quantity ubiquitous_factor): it changes none, and the results stay
    valid."""
    fams = _families(families)
    flag = coerce_value(rock, bool, "rock")
    handle, _m = edit(ws, project_id, say("fem.step.ubiquitous_set"),
                      lambda m: ed.set_ubiquitous(m, fams, flag))
    return {"project_id": handle.id, "families": len(fams), "rock": flag}


def _sh_table(value) -> tuple:
    """The table of the hardening-softening law of material_set (spec 024):
    rows [kappa, phi, c] of numbers; its ranges are the model's rules."""
    if not (isinstance(value, (list, tuple)) and all(
            isinstance(r, (list, tuple)) and len(r) == 3
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in r)
            for r in value)):
        raise InvalidArgument(say("fem.sh_table.shape"))
    return tuple(tuple(float(x) for x in r) for r in value)


def _variations(value) -> tuple:
    """The variations with depth of material_set (spec 020, D13)."""
    if not isinstance(value, list):
        raise InvalidArgument(say("fem.variations.shape"))
    out = []
    for k, v in enumerate(value):
        if not isinstance(v, dict) or not set(v) <= {"parameter", "reference", "datum", "rate",
                                                     "cutoff", "table"} or "parameter" not in v:
            raise InvalidArgument(say("fem.variations.shape"))
        table = v.get("table")
        if table is not None:
            if not (isinstance(table, (list, tuple)) and all(
                    isinstance(r, (list, tuple)) and len(r) == 2
                    and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in r)
                    for r in table)):
                raise InvalidArgument(say("fem.variations.shape"))
            table = tuple(tuple(float(x) for x in r) for r in table)
        out.append(md.Variation(
            coerce_value(v["parameter"], str, f"variations[{k}].parameter"),
            coerce_value(v.get("reference", md.DATUM), str, f"variations[{k}].reference"),
            None if v.get("datum") is None else coerce_value(v["datum"], float,
                                                             f"variations[{k}].datum"),
            coerce_value(v.get("rate", 0.0), float, f"variations[{k}].rate"),
            None if v.get("cutoff") is None else coerce_value(v["cutoff"], float,
                                                              f"variations[{k}].cutoff"),
            table))
    return tuple(out)


@OPERATIONS.operation("material_duplicate", toolset="model", mutates=True)
def material_duplicate(ws, material: str, project_id: Optional[str] = None,
                       name: Optional[str] = None) -> dict:
    """A copy of a material with every property, a new id and ``name`` (by
    default the original's with " (copy)"); no region takes it until it is
    assigned (spec 037, D19)."""
    out: dict = {}

    def change(m):
        m, out["material"] = ed.duplicate_material(
            m, coerce_value(material, str, "material"),
            None if name is None else coerce_value(name, str, "name"))
        return m
    handle, _m = edit(ws, project_id, say("fem.step.material_duplicate"), change)
    return {"project_id": handle.id, "material": out["material"]}


@OPERATIONS.operation("material_delete", toolset="model", mutates=True)
def material_delete(ws, material: str, project_id: Optional[str] = None) -> dict:
    """Delete a material no region has."""
    handle, _m = edit(ws, project_id, say("fem.step.material_delete"),
                      lambda m: ed.delete_material(m, material))
    return {"project_id": handle.id, "deleted": material}


@OPERATIONS.operation("material_assign", toolset="model", mutates=True)
def material_assign(ws, material: str, x: float, y: float, project_id: Optional[str] = None,
                    stage: Optional[str] = None, this_stage_only: bool = False) -> dict:
    """The region that holds (x, y) takes ``material``: in every stage
    without ``stage``; from ``stage`` on, or in it only (spec 012, D3: the
    stresses stay, the state variables go back to nought)."""
    xy = (coerce_value(x, float, "x"), coerce_value(y, float, "y"))
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    handle, _m = edit(ws, project_id, say("fem.step.material_assign"),
                      lambda m: stages.assign_material(m, xy, material, _stage_id(m, stage), only))
    return {"project_id": handle.id, "material": material, "point": list(xy)}


@OPERATIONS.operation("region_excavate", toolset="model", mutates=True)
def region_excavate(ws, x: float, y: float, stage: str, project_id: Optional[str] = None,
                    excavated: bool = True, this_stage_only: bool = False) -> dict:
    """Excavate (or fill) the region that holds (x, y) from ``stage`` on,
    or in that stage only."""
    xy = (coerce_value(x, float, "x"), coerce_value(y, float, "y"))
    exc = coerce_value(excavated, bool, "excavated")
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    handle, _m = edit(ws, project_id, say("fem.step.region_excavate"),
                      lambda m: stages.set_excavated(m, xy, _stage_id(m, stage), exc, only))
    return {"project_id": handle.id, "point": list(xy), "stage": stage, "excavated": exc}


@OPERATIONS.operation("region_release", toolset="model", mutates=True)
def region_release(ws, x: float, y: float, stage: str, released: float,
                   project_id: Optional[str] = None, this_stage_only: bool = False) -> dict:
    """The fraction (0 to 1, a total) of the excavation force of the region
    that holds (x, y) released by the end of ``stage``, from it on while
    the region stays excavated, or in it only; the rest is held on its
    boundary (spec 012, D1). 1, the default, releases it all."""
    xy = (coerce_value(x, float, "x"), coerce_value(y, float, "y"))
    fraction = coerce_value(released, float, "released")
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    handle, _m = edit(ws, project_id, say("fem.step.region_release"),
                      lambda m: stages.set_released(m, xy, _stage_id(m, stage), fraction, only))
    return {"project_id": handle.id, "point": list(xy), "stage": stage, "released": fraction}


@OPERATIONS.operation("stage_summary", toolset="model")
def stage_summary(ws, project_id: Optional[str] = None) -> dict:
    """What changes in each stage (spec 012, D8): the regions excavated and
    those that enter, the changes of material, the fractions released, the
    conditions that start and stop acting, and the factors that change."""
    handle = ws.get(project_id)
    with ws.reading(handle.id, "model") as held:
        return {"project_id": handle.id, "stages": stages.summary(held.model)}


# ---------------------------------------------------------------- stages
@OPERATIONS.operation("stage_add", toolset="model", mutates=True)
def stage_add(ws, project_id: Optional[str] = None, index: Optional[int] = None,
              name: str = "", stage: Optional[str] = None) -> dict:
    """Insert a stage at ``index`` (0 is in front; by default the end). It
    copies the stage before it, or the first one in front of it."""
    out: dict = {}

    def change(m):
        k = len(m.stages) if index is None else coerce_value(index, int, "index")
        out["stage"] = stage or ed.next_stage_id(m)
        if not 0 <= k <= len(m.stages):
            raise InvalidArgument(say("fem.stage.index", index=k, count=len(m.stages)))
        return stages.insert_stage(m, k, out["stage"], name)

    handle, _m = edit(ws, project_id, say("fem.step.stage_add"), change)
    return {"project_id": handle.id, "stage": out["stage"]}


@OPERATIONS.operation("stage_delete", toolset="model", mutates=True)
def stage_delete(ws, stage: str, project_id: Optional[str] = None) -> dict:
    """Delete a stage, and its column of every table."""
    handle, _m = edit(ws, project_id, say("fem.step.stage_delete"),
                      lambda m: stages.delete_stage(m, _stage_id(m, stage)))
    return {"project_id": handle.id, "deleted": stage}


@OPERATIONS.operation("stage_table", toolset="model", mutates=True)
def stage_table(ws, edits: Optional[list] = None, stages_values: Optional[list] = None,
                time_step: Optional[float] = None, project_id: Optional[str] = None) -> dict:
    """Edit the table of the stages as one step to undo. ``edits``, done in
    order: {"insert": index} puts in a stage as stage_add does, {"delete":
    index} takes one out (indices from 0, in the table as the edits before
    leave it). ``stages_values``: then, one entry per stage of the result,
    with what changes of it: {"name", "time" (s, or null), "consolidation",
    "dynamic", "initial_excess" (kPa)}. ``time_step``: the step of the dynamic stages (s). The model
    is checked once, at the end."""
    steps = []
    for k, e in enumerate(edits or []):
        if not isinstance(e, dict) or len(e) != 1 or next(iter(e)) not in ("insert", "delete"):
            raise InvalidArgument(say("fem.stage.edit", where=f"edits[{k}]"))
        ((what, index),) = e.items()
        steps.append((what, coerce_value(index, int, f"edits[{k}]")))
    kinds = {"name": str, "time": float, "consolidation": bool, "dynamic": bool,
             "initial_excess": float}
    rows = []
    for k, row in enumerate(stages_values or []):
        if not isinstance(row, dict) or set(row) - set(kinds):
            raise InvalidArgument(say("fem.stage.values", where=f"stages_values[{k}]"))
        rows.append({key: None if v is None and key == "time" else
                     coerce_value(v, kinds[key], f"stages_values[{k}].{key}")
                     for key, v in row.items()})
    step = _opt(time_step, float, "time_step")

    def change(m):
        try:
            return stages.edit_table(m, steps, rows, step, ed.next_stage_id)
        except IndexError as err:
            raise InvalidArgument(say("fem.stage.index", index=err.args[0],
                                      count=len(m.stages))) from None
        except ValueError as err:
            if isinstance(err, md.ModelError):
                raise
            raise InvalidArgument(say("fem.stage.rows", count=err.args[0],
                                      given=len(rows))) from None

    handle, m = edit(ws, project_id, say("fem.step.stage_table"), change)
    return {"project_id": handle.id, "stages": [s.id for s in m.stages]}


@OPERATIONS.operation("stage_rename", toolset="model", mutates=True)
def stage_rename(ws, stage: str, name: str, project_id: Optional[str] = None) -> dict:
    """Give a stage another name (its id stays)."""
    handle, _m = edit(ws, project_id, say("fem.step.stage_rename"),
                      lambda m: stages.rename_stage(m, _stage_id(m, stage), name))
    return {"project_id": handle.id, "stage": stage, "name": name}


@OPERATIONS.operation("stage_time", toolset="model", mutates=True)
def stage_time(ws, stage: str, time: Optional[float] = None,
               project_id: Optional[str] = None) -> dict:
    """The time of a stage for a transient flow (spec 018, D2): seconds from
    the start of the transient to the end of the stage (none: no time). The
    times of a transient grow strictly; only the first stage may have 0, and
    then it is the steady flow of its conditions."""
    value = None if time is None else coerce_value(time, float, "time")
    handle, _m = edit(ws, project_id, say("fem.step.stage_time"),
                      lambda m: stages.set_stage_time(m, _stage_id(m, stage), value))
    return {"project_id": handle.id, "stage": stage, "time": value}


@OPERATIONS.operation("stage_consolidation", toolset="model", mutates=True)
def stage_consolidation(ws, stage: str, consolidation: bool, time: Optional[float] = None,
                        project_id: Optional[str] = None,
                        initial_excess: Optional[float] = None) -> dict:
    """Whether a stage is a consolidation (spec 019, D5): it couples the pore
    water of its porous materials (those with a hydraulic property) and of
    the undrained ones, and lasts from the time of the stage before (0 for
    the first) to its own, ``time`` (s; stage_time's), its loads linear in
    time along it. A stage that is not is an instant: only its undrained
    materials are coupled, with no time. The excess drains where the stage
    has a condition of the flow of a head or of a seepage face
    (flow_condition_set); elsewhere the boundary is impermeable. The steps of
    the stage (analysis_configure) are its steps of time; theta, the
    scheme's. ``initial_excess`` (kPa, 0 by default; spec 041, D6) is added to
    the excess of every coupled element when the stage starts: what it leaves
    out of balance goes in along the stage, as its loads do."""
    flag = coerce_value(consolidation, bool, "consolidation")
    value = None if time is None else coerce_value(time, float, "time")
    excess = _opt(initial_excess, float, "initial_excess")

    def change(m):
        sid = _stage_id(m, stage)
        if value is not None:
            m = stages.set_stage_time(m, sid, value)
        return stages.set_stage_consolidation(m, sid, flag, excess)
    handle, m = edit(ws, project_id, say("fem.step.stage_consolidation"), change)
    k = m.stage_index(_stage_id(m, stage))
    return {"project_id": handle.id, "stage": stage, "consolidation": flag,
            "time": m.stages[k].time, "initial_excess": m.stages[k].initial_excess}


@OPERATIONS.operation("stage_seismic", toolset="model", mutates=True)
def stage_seismic(ws, stage: str, kh: float = 0.0, kv: float = 0.0,
                  project_id: Optional[str] = None, onward: bool = False) -> dict:
    """The pseudo-static coefficients of a stage (spec 020, D5-D7), totals
    like the loads: kh positive to the right (+x), kv positive up (+y); the
    body force of every point of the ground is gamma (kh, kv - 1), not that
    of the loads, the ponded water or the supports. ``onward``: the same in
    every later stage too (a stage without them has none)."""
    h = coerce_value(kh, float, "kh")
    v = coerce_value(kv, float, "kv")
    later = coerce_value(onward, bool, "onward")

    def change(m):
        k = m.stage_index(_stage_id(m, stage))
        ids = [s.id for s in m.stages[k:]] if later else [m.stages[k].id]
        for sid in ids:
            m = stages.set_stage_seismic(m, sid, h, v)
        return m
    handle, _m = edit(ws, project_id, say("fem.step.stage_seismic"), change)
    return {"project_id": handle.id, "stage": stage, "kh": h, "kv": v, "onward": later}


@OPERATIONS.operation("tension_crack_set", toolset="model", mutates=True)
def tension_crack_set(ws, boundary: str, water: str = "dry", percent: float = 100.0,
                      elevation: Optional[float] = None, depth: Optional[float] = None,
                      surface: Optional[str] = None, project_id: Optional[str] = None) -> dict:
    """The water of a tension crack (a boundary of type tension_crack; spec
    020, D3): dry, filled (to the ground), percent_filled (percent of the
    crack's depth), filled_below_elevation (elevation), filled_to_depth
    (depth below the ground), use_water_table or use_piezometric (up to the
    water surface ``surface`` of that kind, which has to cover the zone: spec
    041, D3); its pressure, gamma_w times the depth below the
    level, acts as a pore pressure in the zone above the line, the larger
    with any other."""
    if water not in md.CRACK_WATERS:
        raise unknown("water of a crack", water, list(md.CRACK_WATERS))
    crack = md.TensionCrack(boundary, water, coerce_value(percent, float, "percent"),
                            None if elevation is None else coerce_value(elevation, float,
                                                                        "elevation"),
                            None if depth is None else coerce_value(depth, float, "depth"),
                            surface)

    def change(m):
        return ed.set_tension_crack(m, crack)
    handle, _m = edit(ws, project_id, say("fem.step.tension_crack_set"), change)
    return {"project_id": handle.id, "boundary": boundary, "water": water}


# ----------------------------------------------------------------- field
@OPERATIONS.operation("field_set", toolset="model", mutates=True)
def field_set(ws, kind: str, project_id: Optional[str] = None, sigma_1: float = 0.0,
              sigma_3: float = 0.0, sigma_z: float = 0.0, angle: float = 0.0,
              surface: Optional[float] = None, strata: Optional[list] = None) -> dict:
    """The field stress, compression positive (kPa): constant (sigma_1,
    sigma_3, sigma_z, angle of sigma_1 from x in degrees), gravity
    (surface, strata [{bottom, unit_weight, k, kz}] from the top down), or
    gravity_surface: the weight of the soil column of each point up to the
    real ground, with K and Kz of each material (material_set k, kz) on the
    effective stress (spec 010, D6)."""
    if kind not in ("constant", "gravity", "gravity_surface"):
        raise unknown("field kind", kind, ["constant", "gravity", "gravity_surface"])
    if kind == "gravity_surface":
        f = md.SurfaceGravityField()
    elif kind == "constant":
        f = md.ConstantField(*(coerce_value(v, float, k) for k, v in (
            ("sigma_1", sigma_1), ("sigma_3", sigma_3), ("sigma_z", sigma_z), ("angle", angle))))
    else:
        layers = []
        for k, s in enumerate(strata or ()):
            if not isinstance(s, dict) or set(s) != {"bottom", "unit_weight", "k", "kz"}:
                raise InvalidArgument(say("fem.strata.shape", index=k))
            layers.append(Stratum(*(coerce_value(s[n], float, f"strata[{k}].{n}")
                                    for n in ("bottom", "unit_weight", "k", "kz"))))
        f = md.GravityField(coerce_value(surface, float, "surface"), tuple(layers))
    handle, _m = edit(ws, project_id, say("fem.step.field_set"), lambda m: ed.set_field(m, f))
    return {"project_id": handle.id, "kind": kind}


# ------------------------------------------------------------ conditions
@OPERATIONS.operation("condition_set", toolset="model", mutates=True)
def condition_set(ws, kind: str, project_id: Optional[str] = None,
                  boundary: Optional[str] = None, start: Optional[list] = None,
                  end: Optional[list] = None, vertex: Optional[list] = None,
                  ux: Optional[float] = None, uy: Optional[float] = None, name: str = "",
                  condition: Optional[int] = None, kx: float = 0.0, ky: float = 0.0) -> dict:
    """A restraint (x, y, xy), a release (free) or an imposed displacement
    (displacement: ux and/or uy in m) on a stretch of a boundary or at a
    vertex, in every stage; or a spring to the ground (spring: kx and/or ky
    in kN/m per metre out of the plane, of the whole ring in axisymmetry) at
    a vertex, with no force when it is installed (condition_stage says in
    which stages it is; link_forces gives its force: spec 042, D14). With
    ``condition`` (its index), that one is changed instead."""
    if kind not in md.CONDITION_KINDS:
        raise unknown("condition kind", kind, list(md.CONDITION_KINDS))
    span, v = _where(boundary, start, end, vertex)
    dux, duy = _opt(ux, float, "ux"), _opt(uy, float, "uy")
    sx, sy = coerce_value(kx, float, "kx"), coerce_value(ky, float, "ky")
    out: dict = {}

    def change(m):
        if condition is None:
            out["condition"] = len(m.conditions)
            return ed.add_condition(m, kind, span, v, dux, duy, name, sx, sy)
        k = coerce_value(condition, int, "condition")
        out["condition"] = k
        old = m.conditions[k] if 0 <= k < len(m.conditions) else None
        n = len(m.stages)
        active = old.active if old is not None and old.active else (True,) * n
        factors = old.factors if old is not None and old.factors else (1.0,) * n
        return ed.set_condition(m, k, kind=kind, span=span, vertex=v, ux=dux, uy=duy, name=name,
                                kx=sx, ky=sy,
                                active=() if kind == md.DISPLACEMENT else active,
                                factors=factors if kind == md.DISPLACEMENT else ())

    handle, _m = edit(ws, project_id, say("fem.step.condition_set"), change)
    return {"project_id": handle.id, "condition": out["condition"]}


@OPERATIONS.operation("condition_delete", toolset="model", mutates=True)
def condition_delete(ws, condition: int, project_id: Optional[str] = None) -> dict:
    """Delete a condition, by its index (project_summary counts them)."""
    k = coerce_value(condition, int, "condition")
    handle, _m = edit(ws, project_id, say("fem.step.condition_delete"),
                      lambda m: ed.delete_condition(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("condition_stage", toolset="model", mutates=True)
def condition_stage(ws, condition: int, stage: str, project_id: Optional[str] = None,
                    active: Optional[bool] = None, factor: Any = "unchanged",
                    this_stage_only: bool = False) -> dict:
    """A restraint active or not (a spring, installed or not) from ``stage`` on (or in it only); the
    factor of an imposed displacement there (null: it does not act)."""
    k = coerce_value(condition, int, "condition")
    only = coerce_value(this_stage_only, bool, "this_stage_only")

    def change(m):
        sid = _stage_id(m, stage)
        if active is not None:
            m = stages.set_condition_active(m, k, sid, coerce_value(active, bool, "active"), only)
        if factor != "unchanged":
            m = stages.set_condition_factor(m, k, sid, _opt(factor, float, "factor"), only)
        return m

    handle, _m = edit(ws, project_id, say("fem.step.condition_stage"), change)
    return {"project_id": handle.id, "condition": k, "stage": stage}


@OPERATIONS.operation("condition_default", toolset="model", mutates=True)
def condition_default(ws, kind: str, project_id: Optional[str] = None) -> dict:
    """The condition of the external boundary where nothing else is said: x,
    y, xy, free or infinite on every side; or sides_base, its vertical sides
    at the least and greatest x fixed in x, its horizontal base in x and y and
    the rest free (spec 042, D2), what a new model has."""
    if kind not in md.DEFAULT_RESTRAINTS:
        raise unknown("restraint", kind, list(md.DEFAULT_RESTRAINTS))
    handle, _m = edit(ws, project_id, say("fem.step.condition_default"),
                      lambda m: ed.set_default_restraint(m, kind))
    return {"project_id": handle.id, "default_restraint": kind}


# ----------------------------------------------------------------- loads
@OPERATIONS.operation("load_set", toolset="loads", mutates=True)
def load_set(ws, kind: str, magnitude: float, project_id: Optional[str] = None,
             boundary: Optional[str] = None, start: Optional[list] = None,
             end: Optional[list] = None, vertex: Optional[list] = None,
             magnitude_end: Optional[float] = None, orientation: Optional[str] = None,
             angle: float = 0.0, name: str = "", load: Optional[int] = None) -> dict:
    """A distributed load on a stretch of a boundary (kPa, from magnitude to
    magnitude_end; normal by default, positive into the ground) or a point
    load at a vertex (kN per metre out of plane; vertical by default), with
    factor 1 in every stage; with ``load`` (its index), that one is changed."""
    if kind not in ("distributed", "point"):
        raise unknown("load kind", kind, ["distributed", "point"])
    value = coerce_value(magnitude, float, "magnitude")
    a = coerce_value(angle, float, "angle")
    if kind == "distributed":
        if vertex is not None:
            raise InvalidArgument(say("fem.load.distributed_span"))
        span = _span(boundary, start, end)
        orient = orientation or md.NORMAL
        options = md.ORIENTATIONS
    else:
        if boundary is not None or vertex is None:
            raise InvalidArgument(say("fem.load.point_vertex"))
        v = point(vertex, "vertex")
        orient = orientation or md.VERTICAL
        options = md.POINT_ORIENTATIONS
    if orient not in options:
        raise unknown("orientation", orient, list(options))
    out: dict = {}

    def change(m):
        if load is None:
            out["load"] = len(m.loads)
            if kind == "distributed":
                return ed.add_distributed_load(m, span, value, _opt(magnitude_end, float,
                                                                    "magnitude_end"), orient, a, name)
            return ed.add_point_load(m, v, value, orient, a, name)
        k = coerce_value(load, int, "load")
        out["load"] = k
        if kind == "distributed":
            end_value = value if magnitude_end is None else coerce_value(magnitude_end, float,
                                                                          "magnitude_end")
            return ed.set_load(m, k, span=span, start_value=value, end_value=end_value,
                               orientation=orient, angle=a, name=name)
        return ed.set_load(m, k, vertex=v, magnitude=value, orientation=orient, angle=a, name=name)

    handle, _m = edit(ws, project_id, say("fem.step.load_set"), change)
    return {"project_id": handle.id, "load": out["load"]}


@OPERATIONS.operation("load_delete", toolset="loads", mutates=True)
def load_delete(ws, load: int, project_id: Optional[str] = None) -> dict:
    """Delete a load, by its index (project_summary counts them)."""
    k = coerce_value(load, int, "load")
    handle, _m = edit(ws, project_id, say("fem.step.load_delete"), lambda m: ed.delete_load(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("load_stage", toolset="loads", mutates=True)
def load_stage(ws, load: int, stage: str, factor: float, project_id: Optional[str] = None,
               this_stage_only: bool = False) -> dict:
    """The factor of a load from ``stage`` on (or in it only): the total
    there is factor x magnitude, 0 takes it off."""
    k = coerce_value(load, int, "load")
    f = coerce_value(factor, float, "factor")
    only = coerce_value(this_stage_only, bool, "this_stage_only")
    handle, _m = edit(ws, project_id, say("fem.step.load_stage"),
                      lambda m: stages.set_load_factor(m, k, _stage_id(m, stage), f, only))
    return {"project_id": handle.id, "load": k, "stage": stage, "factor": f}


# ---------------------------------------------------------------- liners
def _components(value) -> tuple:
    """The components of a liner's section from a list of objects with E,
    nu, thickness, area, inertia, tension, compression and unit_weight."""
    if not isinstance(value, list) or not value:
        raise InvalidArgument(say("fem.argument.components"))
    out = []
    for k, c in enumerate(value):
        if not isinstance(c, dict):
            raise InvalidArgument(say("fem.argument.components"))
        unknown_keys = set(c) - set(_LINER_COMPONENT)
        if unknown_keys:
            raise unknown("component value", sorted(unknown_keys)[0], list(_LINER_COMPONENT))
        out.append(md.LinerComponent(**{key: _opt(c.get(key), float, f"component {k}, {key}")
                                        for key in _LINER_COMPONENT if key != "unit_weight"},
                                     unit_weight=coerce_value(c.get("unit_weight", 0.0), float,
                                                              f"component {k}, unit_weight")))
    return tuple(out)


_LINER_COMPONENT = ("E", "nu", "thickness", "area", "inertia", "tension", "compression",
                    "unit_weight")


@OPERATIONS.operation("liner_property_set", toolset="model", mutates=True)
def liner_property_set(ws, project_id: Optional[str] = None, property: Optional[str] = None,
                       name: Optional[str] = None, color: Optional[str] = None,
                       formulation: Optional[str] = None, layers: Optional[int] = None,
                       components: Optional[list] = None,
                       tensile_stiffness: Optional[float] = None,
                       tensile_strength: Optional[float] = None,
                       tensile_residual: Optional[float] = None,
                       expansion: Optional[float] = None) -> dict:
    """Create a liner property (without ``property``) or change one (spec
    013): name, colour, the formulation of its beams (euler_bernoulli, the
    default, or timoshenko), the layers of its plastic components (100 by
    default), and its components: a list of objects with E and nu (kPa), a
    thickness (m) or an area (m2/m) and an inertia (m4/m), tension and
    compression (kPa, both or neither: elastic) and unit_weight (kN/m3). In
    plane strain the modulus of a component is E / (1 - nu^2), per metre.
    A geosynthetic (formulation geosynthetic, spec 016, D5): no bending,
    tension only; its tensile_stiffness J (kN/m, no default), its
    tensile_strength (kN/m; none: elastic) and its tensile_residual. The
    expansion (spec 030): the linear thermal expansion alpha of its beams
    (1/C, 0: none); with the thermal analysis every component stretches
    (1 + nu) alpha dT (a geosynthetic has none)."""
    given: dict = {}
    if name is not None:
        given["name"] = coerce_value(name, str, "name")
    if color is not None:
        given["color"] = coerce_value(color, str, "color")
    if formulation is not None:
        if formulation not in md.FORMULATIONS:
            raise unknown("formulation", formulation, list(md.FORMULATIONS))
        given["formulation"] = formulation
    if layers is not None:
        given["layers"] = coerce_value(layers, int, "layers")
    if components is not None:
        given["components"] = _components(components)
    for key, value in (("tensile_stiffness", tensile_stiffness),
                       ("tensile_strength", tensile_strength),
                       ("tensile_residual", tensile_residual), ("expansion", expansion)):
        if value is not None:
            given[key] = coerce_value(value, float, key)
    out: dict = {}

    def change(m):
        if property is None:
            out["property"] = ed.next_liner_property_id(m)
            return ed.add_liner_property(m, out["property"], **given)
        out["property"] = property
        return ed.set_liner_property(m, property, **given)

    handle, _m = edit(ws, project_id, say("fem.step.liner_property_set"), change)
    return {"project_id": handle.id, "property": out["property"]}


@OPERATIONS.operation("liner_property_delete", toolset="model", mutates=True)
def liner_property_delete(ws, property: str, project_id: Optional[str] = None) -> dict:
    """Delete a liner property no liner has."""
    handle, _m = edit(ws, project_id, say("fem.step.liner_property_delete"),
                      lambda m: ed.delete_liner_property(m, property))
    return {"project_id": handle.id, "deleted": property}


def _hinges(value) -> tuple:
    """The hinges, a list of points (none, one or more)."""
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise InvalidArgument(say("fem.argument.hinges"))
    return tuple(point(h, f"hinges, {k}") for k, h in enumerate(value))


@OPERATIONS.operation("liner_add", toolset="model", mutates=True)
def liner_add(ws, property: str, boundary: str, project_id: Optional[str] = None,
              start: Optional[list] = None, end: Optional[list] = None, name: str = "",
              install: Optional[str] = None, remove: Optional[str] = None,
              hinges: Optional[list] = None, fixed_start: bool = False,
              fixed_end: bool = False) -> dict:
    """Put a liner of ``property`` on a stretch of a boundary (or all of it):
    its beams share the nodes of the mesh there (spec 013, D3), from its
    start to its end (the direction of its signs, D2: M positive pulls the
    face on its right). Installed from stage ``install`` (the first by
    default) and, with ``remove``, taken out from that stage on (D9);
    ``hinges``, vertices inside the stretch where the moment is nought (D7);
    ``fixed_start`` and ``fixed_end``: the rotation of each end held."""
    span = _span(boundary, start, end)
    hs = _hinges(hinges)
    out: dict = {}

    def change(m):
        out["liner"] = len(m.liners)
        m = ed.add_liner(m, property, span, coerce_value(name, str, "name"), hs,
                         coerce_value(fixed_start, bool, "fixed_start"),
                         coerce_value(fixed_end, bool, "fixed_end"))
        if install is not None or remove is not None:
            m = stages.set_liner_stages(m, out["liner"], _stage_id(m, install) or m.stages[0].id,
                                        _stage_id(m, remove))
        return m

    handle, _m = edit(ws, project_id, say("fem.step.liner_add"), change)
    return {"project_id": handle.id, "liner": out["liner"]}


@OPERATIONS.operation("liner_edit", toolset="model", mutates=True)
def liner_edit(ws, liner: int, project_id: Optional[str] = None,
               property: Optional[str] = None, name: Optional[str] = None,
               install: Optional[str] = None, remove: Any = "unchanged",
               hinges: Optional[list] = None, fixed_start: Optional[bool] = None,
               fixed_end: Optional[bool] = None, boundary: Optional[str] = None,
               start: Optional[list] = None, end: Optional[list] = None) -> dict:
    """Change a liner, by its index (project_summary counts them): its
    property, name, the stage it is installed in and the one it is taken
    out in (null: never), without deleting it (spec 013, D9); its hinges and
    whether the rotation of each end is held; with ``boundary`` (and
    ``start``, ``end``), its stretch."""
    k = coerce_value(liner, int, "liner")
    changes: dict = {}
    if boundary is not None:
        changes["span"] = _span(boundary, start, end)
    if property is not None:
        changes["property"] = coerce_value(property, str, "property")
    if name is not None:
        changes["name"] = coerce_value(name, str, "name")
    if hinges is not None:
        changes["hinges"] = _hinges(hinges)
    for key, value in (("fixed_start", fixed_start), ("fixed_end", fixed_end)):
        if value is not None:
            changes[key] = coerce_value(value, bool, key)

    def change(m):
        if changes:
            m = ed.set_liner(m, k, **changes)
        if install is not None or remove != "unchanged":
            first, last = stages.liner_stages(m, ed._index(m.liners, k, "liner"))
            m = stages.set_liner_stages(m, k, _stage_id(m, install) or first,
                                        last if remove == "unchanged" else _stage_id(m, remove))
        return m

    handle, _m = edit(ws, project_id, say("fem.step.liner_edit"), change)
    return {"project_id": handle.id, "liner": k}


@OPERATIONS.operation("liner_delete", toolset="model", mutates=True)
def liner_delete(ws, liner: int, project_id: Optional[str] = None) -> dict:
    """Delete a liner, by its index."""
    k = coerce_value(liner, int, "liner")
    handle, _m = edit(ws, project_id, say("fem.step.liner_delete"),
                      lambda m: ed.delete_liner(m, k))
    return {"project_id": handle.id, "deleted": k}


# ----------------------------------------------------------------- bolts
_BOLT_NUMBERS = ("E", "diameter", "area", "capacity", "residual", "spacing", "bond_stiffness",
                 "bond_strength", "bonded_length", "bonded_percent", "pretension")
_BOLT_NULLABLE = ("diameter", "area", "capacity", "residual", "bond_stiffness", "bond_strength",
                  "bonded_length")


@OPERATIONS.operation("bolt_property_set", toolset="model", mutates=True)
def bolt_property_set(ws, project_id: Optional[str] = None, property: Optional[str] = None,
                      name: Optional[str] = None, color: Optional[str] = None,
                      kind: Optional[str] = None, values: Optional[dict] = None) -> dict:
    """Create a bolt property (without ``property``) or change one (spec
    014): name, colour, kind (end_anchored: a spring between its two ends,
    also a strut; fully_bonded: bonded to the ground along it, the default;
    interface: with the stiffness and the strength of its bond, a friction
    bolt or a soil nail; tieback: a free length from its head and a bonded
    one at its end) and ``values``, an object with any of: E (kPa),
    diameter (m) or area (m2), capacity and residual (kN, in tension, both
    or null for both: elastic), spacing (m, out of the plane: the engine
    works per metre), bond_stiffness (kN per m of bolt and per m of slip)
    and bond_strength (kN/m, null: elastic), plate (true: the head moves with
    the ground), bonded_length (m, null: bonded_percent of the length),
    (a diameter given takes the area's place, and the other way round),
    bonded_percent, pretension (kN) and constant_force (true: in its stage
    of installation the pretension is a force, then a bar from it). The
    defaults are those of the program of reference: E 2e8 kPa, 19 mm, 100 kN
    and 0, 1 m, plate, 20 %, a constant force."""
    given: dict = {}
    if name is not None:
        given["name"] = coerce_value(name, str, "name")
    if color is not None:
        given["color"] = coerce_value(color, str, "color")
    if kind is not None:
        if kind not in md.BOLT_KINDS:
            raise unknown("kind", kind, list(md.BOLT_KINDS))
        given["kind"] = kind
    for key, value in (values or {}).items():
        if key in ("plate", "constant_force"):
            given[key] = coerce_value(value, bool, key)
        elif key in _BOLT_NUMBERS:
            given[key] = (_opt(value, float, key) if key in _BOLT_NULLABLE
                          else coerce_value(value, float, key))
        else:
            raise unknown("bolt value", key, list(_BOLT_NUMBERS) + ["plate", "constant_force"])
    # the section by its diameter or by its area: the one given takes the other's place
    for key, other in (("area", "diameter"), ("diameter", "area")):
        if given.get(key) is not None and other not in given:
            given[other] = None
    out: dict = {}

    def change(m):
        if property is None:
            out["property"] = ed.next_bolt_property_id(m)
            return ed.add_bolt_property(m, out["property"], **given)
        out["property"] = property
        return ed.set_bolt_property(m, property, **given)

    handle, _m = edit(ws, project_id, say("fem.step.bolt_property_set"), change)
    return {"project_id": handle.id, "property": out["property"]}


@OPERATIONS.operation("bolt_property_delete", toolset="model", mutates=True)
def bolt_property_delete(ws, property: str, project_id: Optional[str] = None) -> dict:
    """Delete a bolt property no bolt has."""
    handle, _m = edit(ws, project_id, say("fem.step.bolt_property_delete"),
                      lambda m: ed.delete_bolt_property(m, property))
    return {"project_id": handle.id, "deleted": property}


@OPERATIONS.operation("bolt_add", toolset="model", mutates=True)
def bolt_add(ws, property: str, head: list, tail: list, project_id: Optional[str] = None,
             name: str = "", install: Optional[str] = None,
             remove: Optional[str] = None) -> dict:
    """Put a bolt of ``property`` from ``head`` to ``tail`` (points [x, y];
    the head is where it is put in, its plate, and the pull of a pull-out
    test; spec 014, D2). Installed from stage ``install`` (the first by
    default) and, with ``remove``, taken out from that stage on (D8)."""
    h, tl = point(head, "head"), point(tail, "tail")
    out: dict = {}

    def change(m):
        out["bolt"] = len(m.bolts)
        return ed.add_bolt(m, property, h, tl, coerce_value(name, str, "name"),
                           _stage_id(m, install), _stage_id(m, remove))

    handle, _m = edit(ws, project_id, say("fem.step.bolt_add"), change)
    return {"project_id": handle.id, "bolt": out["bolt"]}


@OPERATIONS.operation("bolt_pattern_add", toolset="model", mutates=True)
def bolt_pattern_add(ws, property: str, boundary: str, spacing: float, length: float,
                     project_id: Optional[str] = None, start: Optional[list] = None,
                     end: Optional[list] = None, orientation: str = "normal",
                     point_from: Optional[list] = None, angle: float = 0.0,
                     flip: Optional[bool] = None, install: Optional[str] = None,
                     remove: Optional[str] = None) -> dict:
    """Put a row of bolts of ``property`` along a stretch of a boundary (or
    all of it; spec 014, D7): heads every ``spacing`` (m) along it from its
    start, the last within it, or round a whole closed boundary short of
    the start (no bolt twice); each ``length`` (m) long; ``orientation``
    normal (to its segment; at a vertex inside the stretch, the bisector of
    the two normals; on an arc, radial), radial (from ``point_from``) or
    angle (``angle`` degrees from the horizontal); into the ground of the
    stage it is installed in, or the other way with ``flip`` true. They
    share a pattern id (``bolt_ungroup`` undoes it)."""
    span = _span(boundary, start, end)
    if orientation not in ("normal", "radial", "angle"):
        raise unknown("orientation", orientation, ["normal", "radial", "angle"])
    centre = None if point_from is None else point(point_from, "point_from")
    out: dict = {}

    def change(m):
        before = len(m.bolts)
        m = ed.add_bolt_pattern(m, property, span, coerce_value(spacing, float, "spacing"),
                                coerce_value(length, float, "length"), orientation, centre,
                                coerce_value(angle, float, "angle"),
                                None if flip is None else coerce_value(flip, bool, "flip"),
                                _stage_id(m, install), _stage_id(m, remove))
        out["bolts"] = list(range(before, len(m.bolts)))
        out["pattern"] = m.bolts[-1].pattern
        return m

    handle, _m = edit(ws, project_id, say("fem.step.bolt_pattern_add"), change)
    return {"project_id": handle.id, "bolts": out["bolts"], "pattern": out["pattern"]}


@OPERATIONS.operation("bolt_edit", toolset="model", mutates=True)
def bolt_edit(ws, bolt: int, project_id: Optional[str] = None, property: Optional[str] = None,
              name: Optional[str] = None, head: Optional[list] = None,
              tail: Optional[list] = None, install: Optional[str] = None,
              remove: Any = "unchanged", pull: Optional[float] = None,
              pull_stage: Optional[str] = None, pull_factor: Optional[float] = None) -> dict:
    """Change a bolt, by its index (project_summary counts them): its
    property, name, head and tail; the stage it is installed in and the one
    it is taken out in (null: never), without deleting it (spec 014, D8);
    ``pull``, a pull-out force on its head (kN, out of the ground; a bolt
    with an interface and no plate, D9), factor 1 in every stage, and
    ``pull_stage`` with ``pull_factor``: its factor from that stage on."""
    k = coerce_value(bolt, int, "bolt")
    changes: dict = {}
    if property is not None:
        changes["property"] = coerce_value(property, str, "property")
    if name is not None:
        changes["name"] = coerce_value(name, str, "name")
    if head is not None:
        changes["head"] = point(head, "head")
    if tail is not None:
        changes["tail"] = point(tail, "tail")
    if pull is not None:
        changes["pull"] = coerce_value(pull, float, "pull")

    def change(m):
        if changes:
            m = ed.set_bolt(m, k, **changes)
        if install is not None or remove != "unchanged":
            first, last = stages.bolt_stages(m, ed._index(m.bolts, k, "bolt"))
            m = stages.set_bolt_stages(m, k, _stage_id(m, install) or first,
                                       last if remove == "unchanged" else _stage_id(m, remove))
        if pull_stage is not None:
            m = stages.set_bolt_pull_factor(m, k, _stage_id(m, pull_stage),
                                            coerce_value(pull_factor if pull_factor is not None
                                                         else 1.0, float, "pull_factor"))
        return m

    handle, _m = edit(ws, project_id, say("fem.step.bolt_edit"), change)
    return {"project_id": handle.id, "bolt": k}


@OPERATIONS.operation("bolt_delete", toolset="model", mutates=True)
def bolt_delete(ws, bolt: int, project_id: Optional[str] = None) -> dict:
    """Delete a bolt, by its index."""
    k = coerce_value(bolt, int, "bolt")
    handle, _m = edit(ws, project_id, say("fem.step.bolt_delete"),
                      lambda m: ed.delete_bolt(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("bolt_ungroup", toolset="model", mutates=True)
def bolt_ungroup(ws, pattern: str, project_id: Optional[str] = None) -> dict:
    """The bolts of a pattern on their own (spec 014, D7)."""
    handle, _m = edit(ws, project_id, say("fem.step.bolt_ungroup"),
                      lambda m: ed.ungroup_bolts(m, coerce_value(pattern, str, "pattern")))
    return {"project_id": handle.id, "ungrouped": pattern}


# ---------------------------------------------------------------- joints
_JOINT_NUMBERS = ("kn", "ks", "cohesion", "phi", "psi", "tension", "residual_cohesion",
                  "residual_phi", "residual_tension", "jrc", "jcs", "phi_r", "max_angle")


@OPERATIONS.operation("joint_property_set", toolset="model", mutates=True)
def joint_property_set(ws, project_id: Optional[str] = None, property: Optional[str] = None,
                       name: Optional[str] = None, color: Optional[str] = None,
                       criterion: Optional[str] = None, values: Optional[dict] = None) -> dict:
    """Create a joint property (without ``property``) or change one (spec
    015): name, colour, criterion (elastic, the default; mohr_coulomb;
    barton_bandis) and ``values``, an object with any of: kn and ks (kPa/m),
    cohesion and tension (kPa), phi and psi (degrees), residual (true: the
    residual c, phi and tension after its peak; in Barton-Bandis, JRC = 0),
    residual_cohesion, residual_phi, residual_tension, jrc, jcs (kPa), phi_r
    and max_angle (degrees, 70 by default: Barton and Choubey 1977), ssr
    (true: the strength reduction reduces it, the default). The defaults are
    those of the program of reference: kn 1e8 and ks 1e7 kPa/m, phi 35, JRC
    9, JCS 90000 kPa, phi_r 28. max_closure (m; null, the default: kn
    constant): the largest closure of Bandis, and kn is then the stiffness
    with no stress (spec 042, D16). The heat (spec 035, D3): insulation ("none",
    the default: the joint does not insulate; "perfect": no heat crosses it;
    "conductance": it crosses through conductance, W/m2/C, no default), in
    the stages the joint is installed."""
    given: dict = {}
    if name is not None:
        given["name"] = coerce_value(name, str, "name")
    if color is not None:
        given["color"] = coerce_value(color, str, "color")
    if criterion is not None:
        if criterion not in md.JOINT_CRITERIA:
            raise unknown("criterion", criterion, list(md.JOINT_CRITERIA))
        given["criterion"] = criterion
    for key, value in (values or {}).items():
        if key in ("residual", "ssr"):
            given[key] = coerce_value(value, bool, key)
        elif key == "insulation":
            if value not in md.JOINT_INSULATIONS:
                raise unknown("insulation", value, list(md.JOINT_INSULATIONS))
            given[key] = value
        elif key in ("conductance", "max_closure"):
            given[key] = None if value is None else coerce_value(value, float, key)
        elif key in _JOINT_NUMBERS:
            given[key] = coerce_value(value, float, key)
        else:
            raise unknown("joint value", key, list(_JOINT_NUMBERS)
                          + ["residual", "ssr", "insulation", "conductance", "max_closure"])
    out: dict = {}

    def change(m):
        if property is None:
            out["property"] = ed.next_joint_property_id(m)
            return ed.add_joint_property(m, out["property"], **given)
        out["property"] = property
        return ed.set_joint_property(m, property, **given)

    handle, _m = edit(ws, project_id, say("fem.step.joint_property_set"), change)
    return {"project_id": handle.id, "property": out["property"]}


@OPERATIONS.operation("joint_property_delete", toolset="model", mutates=True)
def joint_property_delete(ws, property: str, project_id: Optional[str] = None) -> dict:
    """Delete a joint property no joint and no network has."""
    handle, _m = edit(ws, project_id, say("fem.step.joint_property_delete"),
                      lambda m: ed.delete_joint_property(m, property))
    return {"project_id": handle.id, "deleted": property}


@OPERATIONS.operation("joint_add", toolset="model", mutates=True)
def joint_add(ws, property: str, vertices: list, project_id: Optional[str] = None,
              open_start: Optional[bool] = None, open_end: Optional[bool] = None, install: Optional[str] = None,
              slip: Optional[str] = None, name: str = "", xfem: bool = False) -> dict:
    """Put a joint of ``property`` along the polyline ``vertices`` ([[x, y],
    ...]; spec 015): cut with the boundaries it crosses, as any boundary,
    and trimmed at the external one; its plus face on its left; its ends
    closed (its two faces one node there) or open (they part, where it
    reaches a free boundary or another joint); not given, an end is open
    where it reaches the external boundary and closed elsewhere (spec 042,
    D5); installed from stage
    ``install`` (the first by default) and slipping from ``slip`` (from its
    installation by default; elastic before). With ``xfem`` the mesh does not
    follow it: it cuts the elements (spec 031); its ends are then what the
    geometry gives."""
    pts = [point(v, "vertex") for v in (vertices or [])]
    out: dict = {}

    def change(m):
        out["joint"] = len(m.joints)
        return ed.add_joint(m, property, pts, _opt(open_start, bool, "open_start"),
                            _opt(open_end, bool, "open_end"), _stage_id(m, install),
                            _stage_id(m, slip), coerce_value(name, str, "name"),
                            coerce_value(xfem, bool, "xfem"))

    handle, _m = edit(ws, project_id, say("fem.step.joint_add"), change)
    return {"project_id": handle.id, "joint": out["joint"]}


@OPERATIONS.operation("joint_edit", toolset="model", mutates=True)
def joint_edit(ws, joint: int, project_id: Optional[str] = None,
               property: Optional[str] = None, open_start: Optional[bool] = None,
               open_end: Optional[bool] = None, install: Optional[str] = None,
               slip: Optional[str] = None, xfem: Optional[bool] = None) -> dict:
    """Change a joint, by its index (project_summary counts them): its
    property, its ends, the stage it is installed in and the one it slips
    from (spec 015, D7), and whether the mesh follows it or it cuts the
    elements (``xfem``, spec 031)."""
    k = coerce_value(joint, int, "joint")
    changes: dict = {}
    if property is not None:
        changes["property"] = coerce_value(property, str, "property")
    for key, value in (("open_start", open_start), ("open_end", open_end), ("xfem", xfem)):
        if value is not None:
            changes[key] = coerce_value(value, bool, key)

    def change(m):
        j = m.joints[ed._index(m.joints, k, "joint")]
        if install is not None or slip is not None:
            first = j.installed.index(True) if True in j.installed else 0
            slips = j.slips.index(True) if True in j.slips else first
            inst = _stage_id(m, install) or m.stages[first].id
            sl = _stage_id(m, slip) or (inst if install is not None and slip is None
                                         else m.stages[max(slips, first)].id)
            changes["installed"], changes["slips"] = ed.joint_stages(m, inst, sl)
        return ed.set_joint(m, k, **changes)

    handle, _m = edit(ws, project_id, say("fem.step.joint_edit"), change)
    return {"project_id": handle.id, "joint": k}


@OPERATIONS.operation("joint_delete", toolset="model", mutates=True)
def joint_delete(ws, joint: int, project_id: Optional[str] = None) -> dict:
    """Delete a joint, by its index, and its boundary."""
    k = coerce_value(joint, int, "joint")
    handle, _m = edit(ws, project_id, say("fem.step.joint_delete"),
                      lambda m: ed.delete_joint(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("joint_network_add", toolset="model", mutates=True)
def joint_network_add(ws, property: str, region: str, angle: float, spacing: float,
                      project_id: Optional[str] = None, origin: Optional[list] = None,
                      length: Optional[float] = None, bridge: float = 0.0, shift: float = 0.0,
                      open_ends: Optional[bool] = None, install: Optional[str] = None,
                      slip: Optional[str] = None, xfem: bool = False) -> dict:
    """Put a family of parallel joints of ``property`` inside the closed
    boundary ``region`` (spec 015, D10): at ``angle`` degrees from the
    horizontal, ``spacing`` (m) apart, one through ``origin`` ([x, y]); of
    infinite length (cut by the boundary) or ``length`` (m) with ``bridge``
    (m) between two of one line and the lines shifted by ``shift`` (a
    fraction of length + bridge). With no randomness: the same data, the
    same network. Its joints share its id (``joint_ungroup`` undoes it);
    their ends, without ``open_ends``, are open where they reach the external
    boundary and closed elsewhere (spec 042, D5).
    With ``xfem`` its joints cut the elements (spec 031)."""
    o = (0.0, 0.0) if origin is None else point(origin, "origin")
    out: dict = {}

    def change(m):
        before = len(m.joints)
        m = ed.add_joint_network(m, coerce_value(region, str, "region"),
                                 coerce_value(angle, float, "angle"),
                                 coerce_value(spacing, float, "spacing"), property, o,
                                 _opt(length, float, "length"), coerce_value(bridge, float, "bridge"),
                                 coerce_value(shift, float, "shift"),
                                 _opt(open_ends, bool, "open_ends"),
                                 _stage_id(m, install), _stage_id(m, slip),
                                 xfem=coerce_value(xfem, bool, "xfem"))
        out["joints"] = list(range(before, len(m.joints)))
        out["network"] = m.joint_networks[-1].id
        return m

    handle, _m = edit(ws, project_id, say("fem.step.joint_network_add"), change)
    return {"project_id": handle.id, "joints": out["joints"], "network": out["network"]}


@OPERATIONS.operation("joint_network_edit", toolset="model", mutates=True)
def joint_network_edit(ws, network: str, project_id: Optional[str] = None,
                       values: Optional[dict] = None) -> dict:
    """Change a network (``values``: angle, spacing, origin, length, bridge,
    shift, open_ends, property, xfem) and make its joints again."""
    changes: dict = {}
    for key, value in (values or {}).items():
        if key in ("angle", "spacing", "bridge", "shift"):
            changes[key] = coerce_value(value, float, key)
        elif key == "length":
            changes[key] = _opt(value, float, key)
        elif key == "origin":
            changes[key] = point(value, key)
        elif key == "open_ends":
            changes[key] = _opt(value, bool, key)
        elif key == "xfem":
            changes[key] = coerce_value(value, bool, key)
        elif key == "property":
            changes[key] = coerce_value(value, str, key)
        else:
            raise unknown("network value", key, ["angle", "spacing", "origin", "length",
                                                 "bridge", "shift", "open_ends", "property",
                                                 "xfem"])
    handle, _m = edit(ws, project_id, say("fem.step.joint_network_edit"),
                      lambda m: ed.set_joint_network(m, coerce_value(network, str, "network"),
                                                     **changes))
    return {"project_id": handle.id, "network": network}


@OPERATIONS.operation("joint_network_delete", toolset="model", mutates=True)
def joint_network_delete(ws, network: str, project_id: Optional[str] = None) -> dict:
    """Delete a network and its joints."""
    handle, _m = edit(ws, project_id, say("fem.step.joint_network_delete"),
                      lambda m: ed.delete_joint_network(m, coerce_value(network, str, "network")))
    return {"project_id": handle.id, "deleted": network}


@OPERATIONS.operation("joint_ungroup", toolset="model", mutates=True)
def joint_ungroup(ws, network: str, project_id: Optional[str] = None) -> dict:
    """The joints of a network on their own (spec 015, D10)."""
    handle, _m = edit(ws, project_id, say("fem.step.joint_ungroup"),
                      lambda m: ed.ungroup_joints(m, coerce_value(network, str, "network")))
    return {"project_id": handle.id, "ungrouped": network}


# ------------------------------------------------- spec 016: interfaces and piles
@OPERATIONS.operation("interface_add", toolset="model", mutates=True)
def interface_add(ws, liner: str, vertices: list, project_id: Optional[str] = None,
                  joint_plus: str = "", joint_minus: str = "", closed: bool = False,
                  open_start: bool = False, open_end: bool = False,
                  install: Optional[str] = None, name: str = "") -> dict:
    """Put a structural interface along the polyline ``vertices`` ([[x, y],
    ...]; a ring when ``closed``; spec 016, D4): a liner of the liner
    property ``liner`` (a geosynthetic too) with the joint property of its
    plus face, on its left, and of its minus face ("" for none: the liner
    rides on that face). Cut with the boundaries it crosses, as a joint; it
    does not part the regions. Installed from stage ``install`` (the first
    by default) to the last: it is not taken out."""
    pts = [point(v, "vertex") for v in (vertices or [])]
    out: dict = {}

    def change(m):
        out["interface"] = len(m.interfaces)
        return ed.add_interface(m, coerce_value(liner, str, "liner"), pts,
                                coerce_value(joint_plus, str, "joint_plus"),
                                coerce_value(joint_minus, str, "joint_minus"),
                                coerce_value(closed, bool, "closed"),
                                coerce_value(open_start, bool, "open_start"),
                                coerce_value(open_end, bool, "open_end"),
                                _stage_id(m, install), coerce_value(name, str, "name"))

    handle, _m = edit(ws, project_id, say("fem.step.interface_add"), change)
    return {"project_id": handle.id, "interface": out["interface"]}


@OPERATIONS.operation("interface_edit", toolset="model", mutates=True)
def interface_edit(ws, interface: int, project_id: Optional[str] = None,
                   liner: Optional[str] = None, joint_plus: Optional[str] = None,
                   joint_minus: Optional[str] = None, open_start: Optional[bool] = None,
                   open_end: Optional[bool] = None, install: Optional[str] = None,
                   name: Optional[str] = None) -> dict:
    """Change an interface, by its index: its liner, the joint of each face
    ("" for none), its ends, the stage it is installed in, its name."""
    k = coerce_value(interface, int, "interface")
    changes: dict = {}
    for key, value, kind in (("liner", liner, str), ("joint_plus", joint_plus, str),
                             ("joint_minus", joint_minus, str), ("open_start", open_start, bool),
                             ("open_end", open_end, bool), ("name", name, str)):
        if value is not None:
            changes[key] = coerce_value(value, kind, key)

    def change(m):
        if install is not None:
            changes["installed"] = ed._installed_from(m, _stage_id(m, install))
        return ed.set_interface(m, k, **changes)

    handle, _m = edit(ws, project_id, say("fem.step.interface_edit"), change)
    return {"project_id": handle.id, "interface": k}


@OPERATIONS.operation("interface_delete", toolset="model", mutates=True)
def interface_delete(ws, interface: int, project_id: Optional[str] = None) -> dict:
    """Delete an interface, by its index, and its line."""
    k = coerce_value(interface, int, "interface")
    handle, _m = edit(ws, project_id, say("fem.step.interface_delete"),
                      lambda m: ed.delete_interface(m, k))
    return {"project_id": handle.id, "deleted": k}


_PILE_NUMBERS = (("spacing", float), ("diameter", float), ("perimeter", float),
                 ("tip_stiffness", float), ("tip_area", float), ("tip_resistance", float),
                 ("open_head", bool))


def _pile_numbers(values: dict) -> dict:
    return {key: coerce_value(values[key], kind, key) for key, kind in _PILE_NUMBERS
            if values.get(key) is not None}


@OPERATIONS.operation("pile_add", toolset="model", mutates=True)
def pile_add(ws, section: str, shaft: str, vertices: list, project_id: Optional[str] = None,
             spacing: float = 1.0, diameter: float = 1.0, perimeter: Optional[float] = None,
             tip_stiffness: float = 0.0, tip_area: Optional[float] = None,
             tip_resistance: Optional[float] = None, open_head: bool = True,
             install: Optional[str] = None, name: str = "") -> dict:
    """Put a pile along the polyline ``vertices`` (its head at the first;
    spec 016, D7): its section (a liner property of beams, elastic, PER
    PILE), the joint property of its shaft, its spacing S out of the plane
    (m), its diameter (m) and perimeter (none: pi D), its tip (stiffness kPa/m,
    area m2, none: pi D^2 / 4, resistance kN per pile, none: no tip), and
    whether its head is open. The engine works per metre: the section, the
    tip and the head force are divided by S, the shaft's forces scaled by
    perimeter / (2 S)."""
    pts = [point(v, "vertex") for v in (vertices or [])]
    numbers = _pile_numbers(dict(spacing=spacing, diameter=diameter, perimeter=perimeter,
                                 tip_stiffness=tip_stiffness, tip_area=tip_area,
                                 tip_resistance=tip_resistance, open_head=open_head))
    out: dict = {}

    def change(m):
        out["pile"] = len(m.piles)
        return ed.add_pile(m, coerce_value(section, str, "section"),
                           coerce_value(shaft, str, "shaft"), pts, _stage_id(m, install),
                           coerce_value(name, str, "name"), **numbers)

    handle, _m = edit(ws, project_id, say("fem.step.pile_add"), change)
    return {"project_id": handle.id, "pile": out["pile"]}


@OPERATIONS.operation("pile_edit", toolset="model", mutates=True)
def pile_edit(ws, pile: int, project_id: Optional[str] = None, section: Optional[str] = None,
              shaft: Optional[str] = None, spacing: Optional[float] = None,
              diameter: Optional[float] = None, perimeter: Optional[float] = None,
              tip_stiffness: Optional[float] = None, tip_area: Optional[float] = None,
              tip_resistance: Optional[float] = None, open_head: Optional[bool] = None,
              head_loads: Optional[dict] = None, install: Optional[str] = None,
              name: Optional[str] = None) -> dict:
    """Change a pile, by its index: its properties, its numbers, the stage
    it is installed in, and the force at its head per pile in stages
    (``head_loads``: {stage id: [fx, fy]} in kN, totals; the stages not
    named keep theirs)."""
    k = coerce_value(pile, int, "pile")
    changes = _pile_numbers(dict(spacing=spacing, diameter=diameter, perimeter=perimeter,
                                 tip_stiffness=tip_stiffness, tip_area=tip_area,
                                 tip_resistance=tip_resistance, open_head=open_head))
    for key, value in (("section", section), ("shaft", shaft), ("name", name)):
        if value is not None:
            changes[key] = coerce_value(value, str, key)

    def change(m):
        x = m.piles[ed._index(m.piles, k, "pile")]
        if install is not None:
            changes["installed"] = ed._installed_from(m, _stage_id(m, install))
        if head_loads is not None:
            if not isinstance(head_loads, dict):
                raise InvalidArgument("head_loads is {stage id: [fx, fy]}")
            heads = list(x.head_loads)
            for sid, f in head_loads.items():
                fx, fy = point(f, "head force")
                heads[m.stage_index(_stage_id(m, sid))] = (fx, fy)
            changes["head_loads"] = tuple(heads)
        return ed.set_pile(m, k, **changes)

    handle, _m = edit(ws, project_id, say("fem.step.pile_edit"), change)
    return {"project_id": handle.id, "pile": k}


@OPERATIONS.operation("pile_delete", toolset="model", mutates=True)
def pile_delete(ws, pile: int, project_id: Optional[str] = None) -> dict:
    """Delete a pile, by its index, and its line."""
    k = coerce_value(pile, int, "pile")
    handle, _m = edit(ws, project_id, say("fem.step.pile_delete"), lambda m: ed.delete_pile(m, k))
    return {"project_id": handle.id, "deleted": k}


@OPERATIONS.operation("infinite_pole_set", toolset="model", mutates=True)
def infinite_pole_set(ws, pole: Optional[list] = None, project_id: Optional[str] = None) -> dict:
    """The pole of the infinite boundary (spec 016, D2): the point [x, y]
    the infinite elements go out from; none, the centroid of the external
    boundary (it goes with the result, rule 12). The infinite boundary
    itself is a condition (kind infinite) or the default one."""
    p = None if pole is None else point(pole, "pole")
    handle, _m = edit(ws, project_id, say("fem.step.infinite_pole_set"),
                      lambda m: ed.set_infinite_pole(m, p))
    return {"project_id": handle.id, "pole": None if p is None else list(p)}


# ------------------------------------------------------------------ annotations (spec 037, D17)
@OPERATIONS.operation("annotation_set", toolset="model", mutates=True)
def annotation_set(ws, project_id: Optional[str] = None, kind: Optional[str] = None,
                   points: Optional[list] = None, text: Optional[str] = None,
                   colour: Optional[str] = None, size: Optional[float] = None,
                   annotation: Optional[int] = None) -> dict:
    """Add an annotation (``kind``: text, arrow, line, dimension or
    material_table; its ``points``, [[x, y], ...]: one for a text and the
    table of the materials, two for the others; ``text``, ``colour``
    #rrggbb and ``size`` of its text in points) or change one
    (``annotation``, its index). Annotations take no part in the analysis:
    a result is not made old by one."""
    from ogr_core.api import coerce as co
    ps = None if points is None else co.points(points, "points", minimum=1)
    given = {k: v for k, v in (("text", text), ("colour", colour)) if v is not None}
    for k, v in given.items():
        coerce_value(v, str, k)
    if size is not None:
        given["size"] = coerce_value(size, float, "size")
    out: dict = {}

    def change(m):
        if annotation is None:
            if kind is None or ps is None:
                raise InvalidArgument(say("fem.annotation.needs"))
            out["annotation"] = len(m.annotations)
            return ed.add_annotation(m, coerce_value(kind, str, "kind"), ps, **given)
        k = coerce_value(annotation, int, "annotation")
        out["annotation"] = k
        return ed.set_annotation(m, k, ps, **given)

    handle, _m = edit(ws, project_id, say("fem.step.annotation_set"), change)
    return {"project_id": handle.id, "annotation": out["annotation"]}


@OPERATIONS.operation("annotation_delete", toolset="model", mutates=True)
def annotation_delete(ws, annotation: int, project_id: Optional[str] = None) -> dict:
    """Delete an annotation, by its index."""
    k = coerce_value(annotation, int, "annotation")
    handle, _m = edit(ws, project_id, say("fem.step.annotation_delete"),
                      lambda m: ed.delete_annotation(m, k))
    return {"project_id": handle.id, "deleted": k}
