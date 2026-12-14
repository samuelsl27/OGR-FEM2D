# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The laboratory bench of the engine (spec 022, D12-D15; docs/motor/ensayos.md):
tests of a homogeneous state, at a point and in a specimen of a few
elements, with no units (rule 11) and tension positive (rule 10).

**A test** (D13): the analysis (axisymmetry, the triaxial specimen, r, z,
theta with sigma_theta = sigma_r; or plane strain, the biaxial one, x, y
with eps_z = 0), an initial isotropic stress sigma0 (the same in the three
normal directions) and a series of legs. In every leg each of the two
directions, the LATERAL one (x, r) and the AXIAL one (y, z), is controlled
by its stress or by its strain, as TOTALS at the end of the leg (spec 001,
D2), reached in ``steps`` equal steps from where the leg starts. The
strains are counted from the initial state.

**The point** (``point_test``, D14): the law alone. In each step the
strains of the directions controlled by strain are imposed and those
controlled by stress are found by Newton, with the consistent tangent of
the law, from the converged state at the start of the step (as the solver
does, de Souza Neto et al. 2008, Box 4.2), to 1e-12 of the scale of the
stresses; a correction that does not lower the residual is halved (the kink
of Duncan-Chang between primary loading and unloading, spec 022, part F). In axisymmetry the strain increment is (d eps_r, d eps_z, d eps_r,
0): eps_theta = u_r / r = eps_r in a homogeneous radial field; in plane
strain (d eps_x, d eps_y, 0). The law's step is the one the solver calls: a
law with its own step of a finite element analysis (``increment``,
Duncan-Chang, spec 022, D33) is integrated by it, and with ``exact`` by its
``integrate`` (Duncan-Chang's exact update, the source's stress paths: case
062).

**The specimen** (``element_test``, D14): the square 1 x 1 held at x = 0
(the axis) and at y = 0, with the pressure of the target (an edge load,
normal) on the face x = 1 and on the face y = 1, or, in a direction
controlled by strain, its homogeneous displacement (u = eps x or v = eps y)
imposed on every node not held in it, calculated by ``analysis.run`` like
any model. The field is imposed on every node, not only on the face,
because the engine's first iteration of a step moves only the imposed
nodes: with the face alone a T6 has points in tension in that trial, and a
law with little strength refuses it (Mohr-Coulomb's apex with psi = 0, spec
008), where the test itself never goes. The mesh: two triangles
by the diagonal (T3, T6), one quadrilateral (Q4) or a 2 x 2 mesh of Q8 (one
alone has its zero-energy mode, spec 021, D3). One stage per step, with the
step its own (``steps`` 1, no cuts, no line search, no regularized path, a
tolerance of 1e-10), and a first stage with the loads of sigma0, which
moves nothing. The stress of a point and the displacement of the corner
(1, 1) give the state of each step.

**A state that is not homogeneous** (a law whose axes couple the shear, or
an orthotropic one whose sigma_theta is not sigma_r) cannot be the state of
the specimen: the point checks that tau = 0 and, in axisymmetry, sigma_theta =
sigma_r, and refuses the test if not (LabError).

**The free shear** (spec 025, D17): with ``shear`` FREE the test holds tau
= 0 and leaves gamma free, in plane strain and with the lateral direction
controlled by stress in every leg: the biaxial test of a law that couples
the shear with the normal strains (the inclined planes of a jointed rock;
the anisotropic elasticity turned off its axes, spec 022), whose state the
held shear cannot be. At the point gamma is one more unknown of its Newton,
with the target tau = 0. In the specimen the base is held in v and only its
node (0, 0) in u, the pressure of the lateral target acts on the faces x =
0 and x = 1, and the axial direction is as always (v imposed on every node
not held in y, or the pressure on the top): u = eps_x x + gamma y is free.
Its strain is then (u(1, 0), v(0, 1), 0, u(0, 1)): eps_x, eps_y and gamma.

**The identity** (``compare``, D15): the largest difference of the stresses
and the strains of the two levels, relative to their scale; above 1e-8 the
bench is no good and says so.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from dataclasses import dataclass

from . import analysis
from . import model as m
from .mesh_structured import rectangle
from .reference import solver

STRESS, STRAIN = "stress", "strain"
CONTROLS = (STRESS, STRAIN)
#: the shear of the test: held (gamma = 0, spec 022) or free (tau = 0, spec 025, D17)
HELD, FREE = "held", "free"
SHEARS = (HELD, FREE)
ELEMENTS = {"T3": 3, "T6": 6, "Q4": 4, "Q8": 8}
#: Newton at the point: the tolerance relative to the scale of the stresses
#: and the most iterations of a step
POINT_TOLERANCE, POINT_ITERATIONS = 1e-12, 50
#: the most halvings of a correction of the point's Newton that does not
#: lower the residual (spec 022, part F)
BACKTRACKS = 30
#: the specimen: the tolerance of the engine in the bench, and the most
#: iterations of a step
ELEMENT_TOLERANCE, ELEMENT_ITERATIONS = 1e-10, 100
#: the largest relative difference of the two levels for the bench to be
#: good (RF-7)
IDENTITY = 1e-8
#: how far from homogeneous a state may be, relative to its scale
HOMOGENEOUS = 1e-9


class LabError(ValueError):
    """A test the bench cannot run, with its leg and step."""


@dataclass(frozen=True)
class Leg:
    """One leg: the control and the TOTAL target of each direction, and its
    steps. ``lateral`` and ``axial`` are (STRESS or STRAIN, value)."""
    lateral: tuple[str, float]
    axial: tuple[str, float]
    steps: int = 10


@dataclass(frozen=True)
class Test:
    analysis: str
    sigma0: float
    legs: tuple[Leg, ...]
    #: HELD (gamma = 0) or FREE (tau = 0, gamma free; the module's notes)
    shear: str = HELD


@dataclass(frozen=True)
class Step:
    """The state at the end of a step: the stress (xx, yy, zz, xy) of the
    engine (r, z, theta, rz in axisymmetry), the strain from the initial
    state (eps_lateral, eps_axial, eps_out, gamma; eps_out is eps_theta =
    eps_r in axisymmetry and 0 in plane strain) and the law's state. Leg -1
    is the initial state."""
    leg: int
    step: int
    stress: tuple[float, float, float, float]
    strain: tuple[float, float, float, float]
    state: tuple[float, ...] = ()


def test_problems(t: Test) -> list[str]:
    """What makes a test unusable before running it."""
    out = []
    if t.analysis not in (m.PLANE_STRAIN, m.AXISYMMETRIC):
        out.append(f"the analysis {t.analysis!r} is not plane strain or axisymmetry")
    if not _finite(t.sigma0):
        out.append("the initial stress must be a finite number")
    if not t.legs:
        out.append("a test needs at least one leg")
    for k, leg in enumerate(t.legs):
        for name, (control, value) in (("lateral", leg.lateral), ("axial", leg.axial)):
            if control not in CONTROLS:
                out.append(f"leg {k + 1}: the {name} control {control!r} is not one of {CONTROLS}")
            if not _finite(value):
                out.append(f"leg {k + 1}: the {name} target must be a finite number")
        if not (isinstance(leg.steps, int) and leg.steps >= 1):
            out.append(f"leg {k + 1}: the steps must be a whole number >= 1")
    if t.shear not in SHEARS:
        out.append(f"the shear {t.shear!r} is not one of {SHEARS}")
    elif t.shear == FREE:
        if t.analysis != m.PLANE_STRAIN:
            out.append("the free shear is a test of plane strain (spec 025, D17)")
        if any(leg.lateral[0] != STRESS for leg in t.legs):
            out.append("the free shear needs the lateral direction controlled by stress in "
                       "every leg: u = eps_x x + gamma y cannot be imposed (spec 025, D17)")
    return out


def _finite(*values) -> bool:
    import math
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
               for v in values)


def _check(t: Test) -> None:
    found = test_problems(t)
    if found:
        raise LabError("; ".join(found))


def _targets(t: Test, k: int, start: Step):
    """The start and the end of each direction of leg ``k``, in its control:
    the stress or the strain of the direction where the leg starts."""
    leg = t.legs[k]
    out = []
    for d, (control, value) in enumerate((leg.lateral, leg.axial)):
        begin = start.stress[d] if control == STRESS else start.strain[d]
        out.append((control, begin, value))
    return out


# ------------------------------------------------------------------ the point
def point_test(law, t: Test, exact: bool = False) -> list[Step]:
    """The test at a point (see the module): the initial state and the state
    at the end of every step; with ``exact``, by the law's ``integrate`` even
    if it has a step of its own for the solver."""
    _check(t)
    axi = t.analysis == m.AXISYMMETRIC
    s0 = float(t.sigma0)
    state = tuple(0.0 for _ in range(getattr(law, "n_state", 0)))
    now = Step(-1, 0, (s0, s0, s0, 0.0), (0.0, 0.0, 0.0, 0.0), state)
    out = [now]
    for k, leg in enumerate(t.legs):
        ends = _targets(t, k, now)
        if t.shear == FREE:
            ends.append((STRESS, 0.0, 0.0))             # tau = 0, gamma free
        for i in range(1, leg.steps + 1):
            f = i / leg.steps
            goal = [b + (e - b) * f for _c, b, e in ends]
            now = _point_step(law, axi, now, ends, goal, k, i, exact)
            out.append(now)
    return out


#: the stress of each direction of the point: lateral, axial and, with the
#: free shear, tau (its fourth component)
_STRESS_OF = (0, 1, 3)


def _point_step(law, axi: bool, now: Step, ends, goal, k: int, i: int,
                exact: bool = False) -> Step:
    step = (None if exact else getattr(law, "increment", None)) or law.integrate
    # the strain increment of each direction (and gamma, with the free shear)
    d = [0.0] * len(ends)
    free = []
    for j, (control, _b, _e) in enumerate(ends):
        if control == STRAIN:
            d[j] = goal[j] - now.strain[j]
        else:
            free.append(j)
    scale = max(1.0, max(abs(x) for x in now.stress), max(abs(g) for g in goal))
    shear = len(ends) == 3

    def run(dd):
        inc = (dd[0], dd[1], dd[0], 0.0) if axi else (dd[0], dd[1], dd[2] if shear else 0.0)
        try:
            return step(now.stress, now.state, inc)
        except Exception as err:                       # a return the law refuses
            raise LabError(f"leg {k + 1}, step {i}: the law cannot update the stress "
                           f"({err})") from None

    if free:
        # the elastic predictor, as the engine's first correction: the tangent
        # with no increment (elastic) for the directions controlled by stress
        zero = run([0.0] * len(ends))
        imposed = [j for j in range(len(ends)) if j not in free]
        # what the stress of each free direction still needs once the imposed
        # strains have moved it, by the elastic tangent
        rhs = [goal[r] - zero.stress[_STRESS_OF[r]] - sum(_column(zero.tangent, axi, c)[r] * d[c]
                                                          for c in imposed) for r in free]
        delta = _solve(_jacobian(zero.tangent, axi, free), rhs, k, i)
        for n, j in enumerate(free):
            d[j] = delta[n]
    result = run(d)
    for _ in range(POINT_ITERATIONS):
        r = [result.stress[_STRESS_OF[j]] - goal[j] for j in free]
        if all(abs(x) <= POINT_TOLERANCE * scale for x in r):
            break
        jac = _jacobian(result.tangent, axi, free)
        delta = _solve(jac, [-x for x in r], k, i)
        # backtracking: a correction that leaves a larger residual is halved
        # (a law with a kink in its response, Duncan-Chang's switch from
        # primary loading to unloading, spec 022, D23, makes the full
        # Newton correction cycle across the kink)
        size = max(abs(x) for x in r)
        for _half in range(BACKTRACKS + 1):
            trial = list(d)
            for n, j in enumerate(free):
                trial[j] += delta[n]
            got = run(trial)
            if max(abs(got.stress[_STRESS_OF[j]] - goal[j]) for j in free) < size \
                    or _half == BACKTRACKS:
                break
            delta = [0.5 * x for x in delta]
        d, result = trial, got
    else:
        raise LabError(f"leg {k + 1}, step {i}: the point does not reach the stress of the "
                       "leg (beyond the strength of the law?)")
    s = result.stress
    tol = HOMOGENEOUS * max(1.0, max(abs(x) for x in s))
    if abs(s[3]) > tol or (axi and abs(s[2] - s[0]) > tol):
        raise LabError(f"leg {k + 1}, step {i}: the state is not homogeneous (a shear stress, "
                       "or sigma_theta other than sigma_r in axisymmetry): the stress of the "
                       "leg is beyond the strength of the law, or the law couples what the "
                       "specimen cannot hold (with an anisotropic law, the axes along x and y "
                       "and, in axisymmetry, the plane of isotropy r-theta)")
    e = (now.strain[0] + d[0], now.strain[1] + d[1], (now.strain[0] + d[0]) if axi else 0.0,
         now.strain[3] + (d[2] if shear else 0.0))
    return Step(k, i, tuple(s), e, tuple(result.state))


def _column(tangent, axi: bool, j: int):
    """d (sigma_lateral, sigma_axial[, tau]) / d eps_j (eps_2 is gamma, with
    the free shear, plane strain only): in axisymmetry the lateral strain
    moves eps_r and eps_theta together."""
    rows = (0, 1) if axi else (0, 1, 2)
    if j == 0:
        return [tangent[r][0] + (tangent[r][2] if axi else 0.0) for r in rows]
    return [tangent[r][j] for r in rows]


def _jacobian(tangent, axi: bool, free):
    """d sigma_free / d eps_free."""
    cols = {j: _column(tangent, axi, j) for j in free}
    return [[cols[c][r] for c in free] for r in free]


def _solve(a, b, k, i):
    if len(b) == 3:
        import numpy as np
        try:
            return [float(x) for x in np.linalg.solve(np.array(a, dtype=float), np.array(b))]
        except np.linalg.LinAlgError:
            raise LabError(f"leg {k + 1}, step {i}: the point does not reach the stress of the "
                           "leg: no stiffness in the directions controlled by stress (beyond "
                           "the strength of the law?)") from None
    if len(b) == 1:
        if a[0][0] == 0.0:
            raise LabError(f"leg {k + 1}, step {i}: the point does not reach the stress of the "
                           "leg: no stiffness in the direction controlled by stress (beyond the "
                           "strength of the law?)")
        return [b[0] / a[0][0]]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    if det == 0.0:
        raise LabError(f"leg {k + 1}, step {i}: the point does not reach the stress of the "
                       "leg: no stiffness in the directions controlled by stress (beyond the "
                       "strength of the law?)")
    return [(b[0] * a[1][1] - a[0][1] * b[1]) / det, (a[0][0] * b[1] - a[1][0] * b[0]) / det]


# --------------------------------------------------------------- the specimen
def specimen(element: str = "T6"):
    """The mesh of the specimen 1 x 1 (see the module)."""
    if element not in ELEMENTS:
        raise LabError(f"the element {element!r} is not one of {tuple(ELEMENTS)}")
    n = ELEMENTS[element]
    lines = [0.0, 0.5, 1.0] if n == 8 else [0.0, 1.0]
    return rectangle(lines, lines, n)


def element_test(law, t: Test, element: str = "T6",
                 variant=solver.REFERENCE) -> list[Step]:
    """The test in the specimen (see the module): the initial state and the
    state at the end of every step."""
    _check(t)
    mesh = specimen(element)
    axi = t.analysis == m.AXISYMMETRIC
    s0 = float(t.sigma0)
    corner = mesh.nodes.index((1.0, 1.0))
    n_el = len(mesh.elements)
    free = t.shear == FREE
    origin = mesh.nodes.index((0.0, 0.0))
    if free:
        # the base on rollers, its node (0, 0) held in u too (the notes)
        restraints = tuple(m.Restraint(nd, nd == origin, True) for nd in mesh.boundary["bottom"])
        held = {0: {origin}, 1: set(mesh.boundary["bottom"])}
    else:
        restraints = tuple(m.Restraint(nd, True, nd in mesh.boundary["bottom"])
                           for nd in mesh.boundary["left"]) + tuple(
            m.Restraint(nd, False, True) for nd in mesh.boundary["bottom"]
            if nd not in mesh.boundary["left"])
        held = {0: set(mesh.boundary["left"]), 1: set(mesh.boundary["bottom"])}
    settings = dict(steps=1, max_cuts=0, line_search=None, regularized=None,
                    tolerance=ELEMENT_TOLERANCE, max_iterations=ELEMENT_ITERATIONS)
    lateral_faces = ("right", "left") if free else ("right",)

    def stage(lateral, axial):
        loads, imposed = [], []
        for (control, value), faces, comp in ((lateral, lateral_faces, 0),
                                              (axial, ("top",), 1)):
            if control == STRESS:
                loads += [m.EdgeLoad(e, side, (value, 0.0), (value, 0.0), normal=True)
                          for face in faces for e, side in mesh.boundary_sides[face]]
            else:
                # the homogeneous field of the direction on every node not held
                # in it (see the module): u = eps x, v = eps y
                imposed += [m.ImposedDisplacement(nd, comp, value * mesh.nodes[nd][comp])
                            for nd in range(len(mesh.nodes)) if nd not in held[comp]]
        return m.Stage(active=(True,) * n_el, restraints=restraints, imposed=tuple(imposed),
                       edge_loads=tuple(loads), **settings)

    # the targets of each step, from the state the specimen reaches (each
    # level from its own state, as the point does)
    stages = [stage((STRESS, s0), (STRESS, s0))]
    model = m.EngineModel(t.analysis, tuple(mesh.nodes), tuple(mesh.elements),
                          (m.Material(law),), (0,) * n_el, tuple(stages),
                          initial_stresses=((s0, s0, s0, 0.0),) * (
                              m.POINTS_PER_ELEMENT[(len(mesh.elements[0]), t.analysis)] * n_el))
    out = [Step(-1, 0, (s0, s0, s0, 0.0), (0.0, 0.0, 0.0, 0.0),
                tuple(0.0 for _ in range(getattr(law, "n_state", 0))))]
    plan = []
    now = out[0]
    last = None
    # the plan needs the state at the start of each leg: run leg by leg, each
    # leg from the end of the one before (analysis.stage_from's resumption,
    # the same numbers as running every stage again; spec 023)
    for k, leg in enumerate(t.legs):
        ends = _targets(t, k, now)
        first = len(stages)
        for i in range(1, leg.steps + 1):
            f = i / leg.steps
            goal = [(c, b + (e - b) * f) for c, b, e in ends]
            plan.append((k, i))
            stages.append(stage(goal[0], goal[1]))
        model = m.EngineModel(**{**model.__dict__, "stages": tuple(stages)})
        try:
            if last is None:
                outcomes = analysis.run(model, variant)
            else:
                outcomes = [None] * first + list(analysis._stages(
                    model, variant, None, None, first=first, before=last))
        except Exception as err:
            raise LabError(f"leg {k + 1}: the specimen could not be calculated ({err})") from None
        last = outcomes[-1]
        for (kk, ii), o in zip(plan[len(out) - 1:], outcomes[len(out):]):
            u, v = o.displacement[2 * corner], o.displacement[2 * corner + 1]
            st = o.states[0] if o.states else ()
            if free:
                # eps_x = u(1, 0), gamma = u(0, 1) (the notes)
                u = o.displacement[2 * mesh.nodes.index((1.0, 0.0))]
                strain = (u, v, 0.0, o.displacement[2 * mesh.nodes.index((0.0, 1.0))])
            else:
                strain = (u, v, u if axi else 0.0, 0.0)
            out.append(Step(kk, ii, tuple(o.stresses[0]), strain, tuple(st or ())))
        now = out[-1]
    return out


# --------------------------------------------------------------- the identity
def compare(a: list[Step], b: list[Step]) -> float:
    """The largest difference of the stresses and the strains of two runs
    of the same test, each relative to the scale of its kind."""
    if len(a) != len(b):
        return float("inf")
    s_scale = max(1.0, max(abs(x) for st in a for x in st.stress))
    e_scale = max(1e-300, max(abs(x) for st in a for x in st.strain))
    worst = 0.0
    for p, q in zip(a, b):
        worst = max(worst, max(abs(x - y) for x, y in zip(p.stress, q.stress)) / s_scale,
                    max(abs(x - y) for x, y in zip(p.strain, q.strain)) / e_scale)
    return worst
