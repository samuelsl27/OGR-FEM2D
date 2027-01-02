# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The axial links of the model and the forces at the heads of its piles
(spec 016, D5-D7; docs/motor/interfaz.md).

* **A geosynthetic** (a liner, or the liner of an interface, of the
  formulation ``geosynthetic``): a link between every two consecutive nodes
  of its line (corners and middle ones), k = J, slack in compression, its
  strength in tension with its residual (none: elastic), installed as its
  owner.
* **The tip of a pile** (with a tip resistance): a link of length nought
  between the last node of its liner and the node of the ground at its tip,
  along the pile (from its head to its tip: coming closer is compression),
  k = kb Ab / S, slack in tension, its limit Qb / S.
* **The head force of a pile**: (fx, fy) / S on the first node of its liner,
  in every stage (totals, rule 10).

* **A static spring** (spec 042, D14: a condition of kind ``spring``): a link
  to the ground per component with stiffness, installed where it acts.

The OWNERS of the links are those of the beams (model/liners.py): the
liners, then the interfaces, then the piles.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..engine import model as em
from ..engine.reference import link as lk
from . import model as md
from .joints import line_of
from .liners import span_nodes


@dataclass(frozen=True)
class EngineLinks:
    """The link laws and the links, the owner of each, per stage whether
    each is installed (None when there are none), and the forces at the
    heads of the piles per stage."""
    laws: tuple = ()
    links: tuple[em.Link, ...] = ()
    of: tuple[int, ...] = ()
    links_active: tuple = ()
    head_loads: tuple = ()


def geosynthetic_law(p: md.LinerProperty) -> lk.LinkLaw:
    """The law of a geosynthetic's links (D5): kN/m per metre of width."""
    if p.tensile_stiffness is None:
        raise md.ModelError([em.Problem(
            "liner_property", f"liner property {p.id!r}" + (f" ({p.name})" if p.name else ""),
            "a geosynthetic has no axial stiffness J yet: give it before calculating (it has no "
            "default: it moves the result, spec 016, D5)")])
    residual = None if p.tensile_strength is None else p.tensile_residual
    return lk.LinkLaw(p.tensile_stiffness, lk.COMPRESSION, p.tensile_strength, residual)


def springs(m: md.Model) -> list[tuple[int, int, md.Condition]]:
    """(condition, component, it) of every component of a spring with
    stiffness: their links' owners go after the piles, in this order."""
    return [(k, comp, c) for k, c in enumerate(m.conditions) if c.kind == md.SPRING
            for comp in (0, 1) if (c.kx, c.ky)[comp] > 0.0]


def _chain_links(nodes, xy, law: int) -> list[em.Link]:
    out = []
    for a, b in zip(nodes, nodes[1:]):
        (xa, ya), (xb, yb) = xy[a], xy[b]
        length = math.hypot(xb - xa, yb - ya)
        out.append(em.Link(a, b, ((xb - xa) / length, (yb - ya) / length), length, law))
    return out


def engine_links(ctx) -> EngineLinks:
    m = ctx.model
    n = len(m.stages)
    xy = ctx.mesh.nodes
    laws: list = []
    law_of: dict = {}
    links: list[em.Link] = []
    of: list[int] = []
    installed: dict[int, tuple[bool, ...]] = {}

    def law_index(key, make):
        if key not in law_of:
            law_of[key] = len(laws)
            laws.append(make())
        return law_of[key]

    def add(owner, chain, prop, inst):
        k = law_index(("geo", prop.id), lambda: geosynthetic_law(prop))
        new = _chain_links(chain, xy, k)
        links.extend(new)
        of.extend([owner] * len(new))
        installed[owner] = inst
    for k, ln in enumerate(m.liners):
        prop = m.liner_property(ln.property)
        if prop.formulation == md.GEOSYNTHETIC:
            add(k, span_nodes(ctx, ln.span), prop, ln.installed)
    base = len(m.liners)
    for k, x in enumerate(m.interfaces):
        prop = m.liner_property(x.liner)
        if prop.formulation == md.GEOSYNTHETIC:
            add(base + k, list(ctx.mesh.liners[line_of(m, "interface", k)]), prop, x.installed)
    base += len(m.interfaces)
    heads = [[] for _s in range(n)]
    for k, x in enumerate(m.piles):
        owner = base + k
        line = line_of(m, "pile", k)
        chain = ctx.mesh.liners[line]
        installed[owner] = x.installed
        for s in range(n):
            fx, fy = x.head_loads[s]
            if (fx or fy) and x.installed[s]:
                heads[s].append(em.NodalLoad(chain[0], fx / x.spacing, fy / x.spacing))
        if x.tip_resistance is None:
            continue
        tip = chain[-1]
        ground = [je for je in ctx.mesh.joints if je.joint == line and je.side == "minus"
                  and tip in je.plus]
        ground_tip = next(je.minus[je.plus.index(tip)] for je in ground)
        (xa, ya), (xb, yb) = xy[chain[-2]], xy[tip]
        length = math.hypot(xb - xa, yb - ya)
        law = law_index(("tip", k), lambda x=x: lk.LinkLaw(
            x.tip_stiffness * x.base_area / x.spacing, lk.TENSION,
            x.tip_resistance / x.spacing))
        links.append(em.Link(tip, ground_tip, ((xb - xa) / length, (yb - ya) / length), 1.0, law))
        of.append(owner)
    base += len(m.piles)
    for k, comp, c in springs(m):
        law = law_index(("spring", k, comp), lambda c=c, comp=comp: lk.LinkLaw(
            float((c.kx, c.ky)[comp])))
        node = ctx.node_of(c.vertex)
        links.append(em.Link(node, node, ((1.0, 0.0), (0.0, 1.0))[comp], 1.0, law, ground=True))
        of.append(base)
        installed[base] = c.active
        base += 1
    if not links:
        return EngineLinks(links_active=(None,) * n, head_loads=tuple(tuple(h) for h in heads))
    active = tuple(tuple(installed[o][s] for o in of) for s in range(n))
    return EngineLinks(tuple(laws), tuple(links), tuple(of), active,
                       tuple(tuple(h) for h in heads))
