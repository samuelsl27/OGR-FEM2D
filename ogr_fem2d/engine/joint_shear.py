# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The direct shear of a joint in the bench (spec 042, D18; docs/motor/
ensayos.md): the law of a joint on a path of its own, at a point and between
two blocks, tension positive and with no units, as the tests of a material
(laboratory.py).

**A test**: a normal stress sigma0 the joint is first loaded to, with no
shear, and a series of legs. In every leg the SHEAR jump goes to a total and
the normal direction is controlled by its stress (the constant normal load of
the shear box) or by its opening d_n (constant volume), totals too, in
``steps`` equal steps.

**The point** (``point_test``): ``joint.update_point`` alone; the opening of a
step controlled by stress comes from a scalar Newton kept in a bracket (sigma
does not decrease with d_n). A point with a residual that reaches its peak is
marked and its step solved again, as the solver does (spec 015, D7).

**The specimen** (``element_test``): two blocks 1 x 1 with the joint between
them, calculated by ``analysis.run`` as any model. The lower one does not
move. Every node of the upper one has the u of the test; its load is a
pressure on its top or, controlled by the opening, the v of its face on the
joint. With nu = 0 in the blocks the field is uniform, and their E changes
nothing of the joint. It is the test of case 032.

**The identity** (``compare``): as that of the laboratory, 1e-8.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import analysis
from . import model as m
from .laboratory import (ELEMENT_ITERATIONS, ELEMENT_TOLERANCE, IDENTITY,  # noqa: F401
                         LabError, _finite, specimen)
from .reference import joint as jt
from .reference import solver
from .reference.elastic import Elastic

STRESS, OPENING = "stress", "opening"
CONTROLS = (STRESS, OPENING)
#: the elements of the blocks: a joint is between triangles (spec 021, D12)
ELEMENTS = {"T3": 3, "T6": 6}


@dataclass(frozen=True)
class Leg:
    """One leg: the control and the TOTAL target of the normal direction,
    the total shear jump at its end, and its steps."""
    normal: tuple[str, float]
    shear: float
    steps: int = 10


@dataclass(frozen=True)
class Test:
    sigma0: float
    legs: tuple[Leg, ...]


@dataclass(frozen=True)
class Step:
    """The state at the end of a step. Leg -1 is sigma0 with no shear."""
    leg: int
    step: int
    sigma: float
    tau: float
    d_n: float
    d_s: float
    plastic_slip: float
    mode: int
    marked: bool


def test_problems(t: Test) -> list[str]:
    out = []
    if not (_finite(t.sigma0) and t.sigma0 < 0.0):
        out.append("the joint is first loaded in compression: its normal stress is not nought")
    if not t.legs:
        out.append("a test needs at least one leg")
    for k, leg in enumerate(t.legs):
        control, value = leg.normal
        if control not in CONTROLS:
            out.append(f"leg {k + 1}: the normal control {control!r} is not one of {CONTROLS}")
        if not _finite(value, leg.shear):
            out.append(f"leg {k + 1}: its targets are finite numbers")
        elif control == STRESS and value >= 0.0:
            out.append(f"leg {k + 1}: with no compression the joint opens: control its opening")
        if not (isinstance(leg.steps, int) and leg.steps >= 1):
            out.append(f"leg {k + 1}: the steps must be a whole number >= 1")
    return out


def _check(law: jt.JointLaw, t: Test) -> None:
    found = jt.law_problems(law) + test_problems(t)
    if law.kn <= 0.0 or law.ks <= 0.0:
        found.append("the shear box needs kn and ks above 0")
    if found:
        raise LabError("; ".join(found))


def _step_of(k: int, i: int, r, state) -> Step:
    return Step(k, i, r.sigma, r.tau, state[3], state[4], state[5], r.mode, state[2] != 0.0)


def _targets(leg: Leg, now: Step):
    control, value = leg.normal
    begin = now.sigma if control == STRESS else now.d_n
    for i in range(1, leg.steps + 1):
        f = i / leg.steps
        yield i, begin + (value - begin) * f, now.d_s + (leg.shear - now.d_s) * f


# ------------------------------------------------------------------ the point
def point_test(law: jt.JointLaw, t: Test) -> list[Step]:
    _check(law, t)
    state = (0.0,) * jt.STATE
    out: list[Step] = []
    r, state = _advance(law, state, STRESS, t.sigma0, 0.0, 0, 0)
    out.append(_step_of(-1, 0, r, state))
    for k, leg in enumerate(t.legs):
        _closed(out[-1], leg, k)
        for i, normal, shear in list(_targets(leg, out[-1])):
            r, state = _advance(law, state, leg.normal[0], normal, shear, k + 1, i)
            out.append(_step_of(k, i, r, state))
    return out


def _closed(now: Step, leg: Leg, k: int) -> None:
    """An open joint has no stiffness: no stress can be given to it."""
    if now.mode == jt.OPEN and leg.normal[0] == STRESS:
        raise LabError(f"leg {k + 1}: the joint is open and holds no stress: close it first with "
                       "a leg controlled by its opening")


def _advance(law, state, control, normal, shear, k, i):
    """(result, state) of a step, again with the mark if it reaches its peak."""
    ds = shear - state[4]
    for _ in range(2):
        r, new, reached = (jt.update_point(law, state, normal - state[3], ds, False)
                           if control == OPENING else _by_stress(law, state, normal, ds, k, i))
        if not reached:
            break
        state = state[:2] + (1.0,) + state[3:]
    return r, new


def _by_stress(law, state, target, ds, k, i):
    def at(dn):
        got = jt.update_point(law, state, dn, ds, False)
        return got, got[0].sigma - target

    tol = 1e-13 * max(abs(target), abs(state[0]), 1e-300)
    size = (abs(target) + abs(state[0])) / law.kn + abs(ds) + 1e-300
    lo, hi = -size, size
    for _ in range(200):
        if at(lo)[1] <= 0.0 <= at(hi)[1]:
            break
        lo, hi = 2.0 * lo, 2.0 * hi
    else:
        raise LabError(f"leg {k}, step {i}: the joint does not reach the normal stress")
    dn = 0.0
    for _ in range(200):
        got, g = at(dn)
        if abs(g) <= tol or hi - lo <= 1e-16 * size:
            return got
        if g > 0.0:
            hi = dn
        else:
            lo = dn
        slope = got[0].tangent[0][0]
        new = dn - g / slope if slope > 0.0 else 0.5 * (lo + hi)
        dn = new if lo < new < hi else 0.5 * (lo + hi)
    return at(dn)[0]


# --------------------------------------------------------------- the specimen
def element_test(law: jt.JointLaw, t: Test, element: str = "T6",
                 variant=solver.REFERENCE) -> list[Step]:
    _check(law, t)
    if element not in ELEMENTS:
        raise LabError(f"the element {element!r} is not one of {tuple(ELEMENTS)}")
    block = specimen(element)
    n, n_el = len(block.nodes), len(block.elements)
    nodes = tuple(block.nodes) + tuple((x, y + 1.0) for x, y in block.nodes)
    elements = tuple(block.elements) + tuple(tuple(a + n for a in el) for el in block.elements)
    lower = {block.nodes[a]: a for a in block.boundary["top"]}
    upper = {block.nodes[a]: a + n for a in block.boundary["bottom"]}
    joints = []
    top = {_ends(block, e, side): e for e, side in block.boundary_sides["top"]}
    bottom = {_ends(block, e, side): e for e, side in block.boundary_sides["bottom"]}
    for (a, b), e in sorted(top.items()):
        xs = (a, b) + ((0.5 * (a + b),) if element == "T6" else ())
        joints.append(m.Joint(tuple(lower[(x, 1.0)] for x in xs),
                              tuple(upper[(x, 0.0)] for x in xs), (e, bottom[(a, b)] + n_el), 0))
    face = sorted({a for j in joints for a in j.plus})
    settings = dict(steps=1, max_cuts=0, line_search=None, regularized=None,
                    tolerance=ELEMENT_TOLERANCE, max_iterations=ELEMENT_ITERATIONS)
    held = tuple(m.Restraint(a, True, True) for a in range(n))

    def stage(control, normal, shear):
        imposed = [m.ImposedDisplacement(a, 0, shear) for a in range(n, 2 * n)]
        loads = ()
        if control == STRESS:
            loads = tuple(m.EdgeLoad(e + n_el, side, (normal, 0.0), (normal, 0.0), normal=True)
                          for e, side in block.boundary_sides["top"])
        else:
            imposed += [m.ImposedDisplacement(a, 1, normal) for a in face]
        return m.Stage(active=(True,) * (2 * n_el), restraints=held, imposed=tuple(imposed),
                       edge_loads=loads, **settings)

    blocks = m.Material(Elastic(10.0 * max(law.kn, law.ks), 0.0))
    stages = [stage(STRESS, t.sigma0, 0.0)]
    out: list[Step] = []
    last = None
    plan = [(-1, 0)]
    for k in range(-1, len(t.legs)):
        first = len(stages) if k >= 0 else 0
        if k >= 0:
            leg = t.legs[k]
            _closed(out[-1], leg, k)
            for i, normal, shear in _targets(leg, out[-1]):
                plan.append((k, i))
                stages.append(stage(leg.normal[0], normal, shear))
        model = m.EngineModel(m.PLANE_STRAIN, nodes, elements, (blocks,), (0,) * (2 * n_el),
                              tuple(stages), joint_laws=(law,), joints=tuple(joints))
        try:
            got = (analysis.run(model, variant) if last is None else
                   list(analysis._stages(model, variant, None, None, first=first, before=last)))
        except Exception as err:
            raise LabError(f"leg {k + 1}: the specimen could not be calculated ({err})") from None
        last = got[-1]
        for (kk, i), o in zip(plan[len(out):], got):
            s, tau, dn, ds, slip, mode, marked = o.joint_values[0][0][:7]
            out.append(Step(kk, i, s, tau, dn, ds, slip, int(mode), bool(marked)))
    return out


def _ends(block, e: int, side: int) -> tuple[float, float]:
    """The abscissas of a horizontal side, in order."""
    el = block.elements[e]
    return tuple(sorted((block.nodes[el[side]][0], block.nodes[el[(side + 1) % 3]][0])))


def compare(a: list[Step], b: list[Step]) -> float:
    """The largest difference of the tractions and of the jumps of two runs,
    each relative to the scale of its kind."""
    if len(a) != len(b):
        return math.inf
    s_scale = max(max(abs(x.sigma), abs(x.tau)) for x in a) or 1.0
    d_scale = max(max(abs(x.d_n), abs(x.d_s)) for x in a) or 1.0
    return max(max(abs(p.sigma - q.sigma) / s_scale, abs(p.tau - q.tau) / s_scale,
                   abs(p.d_n - q.d_n) / d_scale, abs(p.d_s - q.d_s) / d_scale,
                   abs(p.plastic_slip - q.plastic_slip) / d_scale) for p, q in zip(a, b))
