# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The random variables of the probabilistic analysis and the samples they
give (spec 027, D1-D4, D9, D11, D13-D15; the plan, «Formulación»), without
the engine: what the model's ``statistics`` (``model.Statistics``) asks.

* ``offered(m)``: the parameters a random variable may be of (D3), each with
  its value in the model, which is its mean (D4): of a material some region
  has, E and nu (where its law reads them), the unit weight (with a mode of
  initial loading that has the weight, or the field of the real surface),
  K and Kz (with that field) and every number of its law that it has; of a
  joint property some joint, interface, pile, network or family uses, kn,
  ks and the numbers of its criterion; of the field stress, sigma_1,
  sigma_3, sigma_z and the angle of the constant one, or the unit weight, K
  and Kz of each stratum of the gravitational one (its number, from 1, is
  the variable's id). A material of Hardening Soil with its internal
  parameters calibrated offers none: every sample would calibrate them
  again, 20 to 80 s that nobody would see (spec 026, D7).
* ``problems(m)``: the rules of D15, when the analysis is active; the
  points of the point estimates are checked by ``check_points`` before
  computing (each a model with its rules: ``model.sample_problems``).
* ``plan(m)``: the samples, a matrix of N rows (one per calculation) by n
  columns (one per variable, in their order), and how they are combined:

  - **the point estimates** of Rosenblueth (1975), PNAS 72(10), with two
    points and the skewness taken nil (p. 3812: P+- = 1/2 and x+- = mean
    +- sigma, Eqs. 6-8), for several independent variables at the 2^n
    corners of Fig. 1 and 2 (p. 3813) with equal weights 1/2^n: row i with
    the variable k at its mean plus sigma_k when bit k of i is set and
    minus when not. The moments of an output by Eq. 1, E(Y^n) = sum w
    y^n, so its standard deviation is that of the population (D8);
    with a correlation (D27), Rosenblueth's weights (Fig. 1, p. 3813), in a
    product over the pairs (``point_weights``), and a point of weight 0 is
    not calculated;
  - **Monte Carlo and the Latin hypercube**: those of the core
    (``ogr_core.statistics.sample_variables``) with the model's seed and a
    ``Distribution`` per variable whose mean is the model's value, in the
    order of the variables; then every variable correlated with another is
    reordered by rank against it (``correlate_pair``). The standard
    deviation of an output, that of the sample, with n - 1 (D8);
  - **the sensitivity** (D11): every variable alone from its minimum to its
    maximum (the mean minus and plus its relative limits) in ``points``
    equal steps, the others at their mean; no standard deviation.

* ``with_values(m, variables, row)``: the model of a sample: the objects of
  the variables with their values, by ``dataclasses.replace`` (the user's
  model is a value and is never touched, RF-6), and the analysis off (a
  sample is a deterministic calculation).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from ogr_core.statistics import (Distribution, DistributionType, SamplingMethod,
                                 correlate_pair, sample_variables)

from . import model as md

#: the distributions a variable may have (the core's, D2)
DISTRIBUTIONS = tuple(d.value for d in DistributionType if d != DistributionType.NONE)
#: the limits of D14: the variables of the point estimates, the samples of
#: Monte Carlo and the Latin hypercube, the points of the sensitivity
MAX_POINT_VARIABLES = 10
MIN_SAMPLES, MAX_SAMPLES = 2, 100_000
MIN_POINTS, MAX_POINTS = 2, 101
#: above this many calculations the window warns before computing (D14)
WARN_CALCULATIONS = 200

#: the definitions of the standard deviation of an output (D8)
POPULATION, SAMPLE, NO_DEVIATION = "population", "sample", "none"

#: the laws that read E, and those that read nu (besides: Duncan-Chang with a
#: constant Poisson's ratio, modified Cam-Clay with its shear by nu)
_READS_E = (md.ELASTIC_LAW, md.MOHR_COULOMB, md.DRUCKER_PRAGER, md.HOEK_BROWN, md.POWER_CURVE,
            md.STRAIN_HARDENING)
_READS_NU = _READS_E + (md.HARDENING_SOIL,)
#: the numbers of a joint property, by its criterion (spec 015)
_JOINT_NUMBERS = {
    md.JOINT_ELASTIC: ("kn", "ks"),
    md.JOINT_MOHR_COULOMB: ("kn", "ks", "cohesion", "phi", "psi", "tension"),
    md.JOINT_BARTON_BANDIS: ("kn", "ks", "jrc", "jcs", "phi_r", "max_angle", "psi"),
}
_JOINT_RESIDUAL = ("residual_cohesion", "residual_phi", "residual_tension")
_CONSTANT_FIELD = ("sigma_1", "sigma_3", "sigma_z", "angle")
_STRATUM = ("unit_weight", "k", "kz")
_WEIGHED = (md.FIELD_AND_BODY, md.BODY_FORCE)


@dataclass(frozen=True)
class Offer:
    """A parameter a random variable may be of, and its value (the mean)."""
    target: str
    target_id: str
    parameter: str
    value: float

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.target, self.target_id, self.parameter)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _material_parameters(m: md.Model, mat: md.Material) -> list[str]:
    if mat.law == md.HARDENING_SOIL and mat.hs_internal == md.HS_CALIBRATED:
        return []
    names = []
    if mat.law in _READS_E:
        names.append("E")
    if (mat.law in _READS_NU or (mat.law == md.DUNCAN_CHANG and mat.dc_poisson == md.DC_CONSTANT)
            or (mat.law == md.CAM_CLAY and mat.cc_shear == md.CC_NU)):
        names.append("nu")
    surface = isinstance(m.field, md.SurfaceGravityField)
    if mat.initial_loading in _WEIGHED or surface:
        names.append("unit_weight")
    if surface:
        names += ["k", "kz"]
    names += [p for p in md.LAW_PARAMETERS.get(mat.law, ()) if p not in names]
    # with a table of values by elevation, the material's own is not used
    # (spec 042, D32; rule 7)
    tables = {v.parameter for v in mat.variations if v.reference == md.TABLE}
    names = [p for p in names if p not in tables]
    return [p for p in names if _number(getattr(mat, p, None))]


def used_joint_properties(m: md.Model) -> set[str]:
    """The ids of the joint properties something of the model uses: a
    joint, a network, an interface, a pile or a family of a material some
    region has (spec 015, 016, 025)."""
    used = {j.property for j in m.joints} | {n.property for n in m.joint_networks}
    for i in m.interfaces:
        used |= {i.joint_plus, i.joint_minus}
    used |= {p.shaft for p in m.piles}
    materials = md.used_materials(m)
    for mat in m.materials:
        if mat.id in materials:
            used |= {f.property for f in mat.families}
    return {u for u in used if u}


def _joint_parameters(p: md.JointProperty) -> list[str]:
    names = list(_JOINT_NUMBERS.get(p.criterion, ()))
    if p.criterion == md.JOINT_MOHR_COULOMB and p.residual:
        names += list(_JOINT_RESIDUAL)
    return [n for n in names if _number(getattr(p, n, None))]


def offered(m: md.Model) -> list[Offer]:
    """Every parameter a random variable may be of, with its value (D3)."""
    out = []
    used = md.used_materials(m)
    for mat in m.materials:
        if mat.id in used:
            out += [Offer(md.VARIABLE_MATERIAL, mat.id, p, float(getattr(mat, p)))
                    for p in _material_parameters(m, mat)]
    joints = used_joint_properties(m)
    for p in m.joint_properties:
        if p.id in joints:
            out += [Offer(md.VARIABLE_JOINT, p.id, n, float(getattr(p, n)))
                    for n in _joint_parameters(p)]
    f = m.field
    if isinstance(f, md.ConstantField):
        out += [Offer(md.VARIABLE_FIELD, "", n, float(getattr(f, n))) for n in _CONSTANT_FIELD
                if _number(getattr(f, n))]
    elif isinstance(f, md.GravityField):
        for i, s in enumerate(f.strata, start=1):
            out += [Offer(md.VARIABLE_FIELD, str(i), n, float(getattr(s, n))) for n in _STRATUM
                    if _number(getattr(s, n))]
    return out


def value_of(m: md.Model, key: tuple[str, str, str]) -> float | None:
    """The value of the parameter ``key`` (target, id, parameter) in the
    model, when it is one offered (D3); None when not."""
    for o in offered(m):
        if o.key == tuple(key):
            return o.value
    return None


def distribution(v: md.RandomVariable, mean: float) -> Distribution:
    """The core's distribution of ``v`` around ``mean`` (D2, D9)."""
    return Distribution(DistributionType(v.distribution), float(mean), float(v.std_dev),
                        float(v.rel_min), float(v.rel_max))


def low_high(v: md.RandomVariable, mean: float) -> tuple[float, float]:
    """The range of ``v``: its mean minus and plus its relative limits."""
    return mean - abs(v.rel_min), mean + abs(v.rel_max)


# ------------------------------------------------------------------ rules
def variable_problems(m: md.Model, v: md.RandomVariable, method: str) -> list[str]:
    """What is wrong with one variable for ``method`` (D15), in the user's
    words; empty when nothing."""
    if not isinstance(v, md.RandomVariable):
        return [f"{v!r} is not a random variable"]
    if v.target not in md.VARIABLE_TARGETS:
        return [f"the object {v.target!r} is not one of {md.VARIABLE_TARGETS}"]
    out = []
    if v.distribution not in DISTRIBUTIONS:
        out.append(f"the distribution {v.distribution!r} is not one of {DISTRIBUTIONS}")
    if not (_number(v.std_dev) and v.std_dev >= 0.0):
        out.append(f"the standard deviation {v.std_dev!r} is not a number >= 0")
    if not (_number(v.rel_min) and _number(v.rel_max) and v.rel_min >= 0.0 and v.rel_max >= 0.0):
        out.append("the relative minimum and maximum are numbers >= 0 (distances from the mean)")
    if v.correlated_with is not None and not (_number(v.correlation)
                                              and -1.0 <= v.correlation <= 1.0):
        out.append(f"the correlation {v.correlation!r} is not from -1 to 1")
    mean = value_of(m, v.key)
    if mean is None:
        what = {md.VARIABLE_MATERIAL: "material", md.VARIABLE_JOINT: "joint property",
                md.VARIABLE_FIELD: "field stress"}[v.target]
        hs = (v.target == md.VARIABLE_MATERIAL and (mat := m.material(v.target_id)) is not None
              and mat.law == md.HARDENING_SOIL and mat.hs_internal == md.HS_CALIBRATED)
        if hs:
            out.append("a material of Hardening Soil with its internal parameters calibrated "
                       "cannot be random: every sample would calibrate them again (give them)")
        else:
            out.append(f"the {what} {v.target_id!r} has no parameter {v.parameter!r} that the "
                       "model uses")
        return out
    if out:
        return out
    if method == md.POINT_ESTIMATE:
        if not v.std_dev > 0.0:
            out.append("the point estimates need a standard deviation above 0")
    elif method in (md.MONTE_CARLO, md.LATIN_HYPERCUBE):
        why = distribution(v, mean).not_random_reason()
        if why:
            out.append({"no_range": "its minimum and maximum are at the mean: it would not be "
                                    "random (give the relative limits)",
                        "no_std_dev": f"the {v.distribution} distribution needs a standard "
                                      "deviation above 0",
                        "no_positive_mean": f"the {v.distribution} distribution takes positive "
                                            f"values only, and the mean is {mean:g}",
                        "none": "it has no distribution"}.get(why, why))
    elif method == md.SENSITIVITY:
        lo, hi = low_high(v, mean)
        if not hi - lo > 0.0:
            out.append("the sensitivity sweeps from the minimum to the maximum: give the "
                       "relative limits")
    return out


def problems(m: md.Model) -> list[tuple[str, str]]:
    """(where, why) of every rule of D15 the analysis breaks; none when it
    is not active (an analysis not done stops nothing)."""
    s = m.statistics
    if not isinstance(s, md.Statistics):
        return [("statistics", "the probabilistic analysis is not as written")]
    if not s.active:
        return []
    out = []
    add = lambda where, why: out.append((where, why))
    if s.method not in md.STATISTIC_METHODS:
        add("statistics", f"the method {s.method!r} is not one of {md.STATISTIC_METHODS}")
        return out
    if s.method in (md.MONTE_CARLO, md.LATIN_HYPERCUBE) and not (
            isinstance(s.samples, int) and not isinstance(s.samples, bool)
            and MIN_SAMPLES <= s.samples <= MAX_SAMPLES):
        add("statistics", f"the samples are a whole number from {MIN_SAMPLES} to {MAX_SAMPLES}")
    if not isinstance(s.keep_samples, bool):
        add("statistics", "keeping the samples is true or false")
    if not (isinstance(s.seed, int) and not isinstance(s.seed, bool) and s.seed >= 0):
        add("statistics", "the seed is a whole number >= 0")
    if s.method == md.SENSITIVITY and not (isinstance(s.points, int) and not isinstance(
            s.points, bool) and MIN_POINTS <= s.points <= MAX_POINTS):
        add("statistics", f"the points of the sensitivity are a whole number from {MIN_POINTS} "
                          f"to {MAX_POINTS}")
    if not s.variables:
        add("statistics", "the probabilistic analysis needs a random variable")
        return out
    if s.method == md.POINT_ESTIMATE and len(s.variables) > MAX_POINT_VARIABLES:
        add("statistics", f"the point estimates take {MAX_POINT_VARIABLES} variables at most "
                          f"(2^{MAX_POINT_VARIABLES} calculations); {len(s.variables)} given: "
                          "use Monte Carlo or the Latin hypercube")
    seen: dict = {}
    for k, v in enumerate(s.variables):
        where = variable_name(v) if isinstance(v, md.RandomVariable) else f"variable {k + 1}"
        for why in variable_problems(m, v, s.method):
            add(where, why)
        if not isinstance(v, md.RandomVariable):
            continue
        if v.key in seen:
            add(where, "the parameter has two random variables")
        seen[v.key] = v
    partners: dict = {}
    for v in s.variables:
        if not isinstance(v, md.RandomVariable) or v.correlated_with is None:
            continue
        where = variable_name(v)
        if s.method == md.SENSITIVITY:
            add(where, "the sensitivity sweeps one variable at a time: remove the correlation")
            continue
        other = (v.target, v.target_id, v.correlated_with)
        if v.correlated_with == v.parameter:
            add(where, "a variable is not correlated with itself")
        elif other not in seen:
            add(where, f"it is correlated with {v.correlated_with!r}, which is not a random "
                       "variable of the same object")
        for key in (v.key, other):
            partners[key] = partners.get(key, 0) + 1
    for key, count in partners.items():
        if count > 1:
            add(variable_name(seen.get(key, md.RandomVariable(*key))),
                "a variable takes part in one correlation at most")
    return out


def variable_name(v: md.RandomVariable) -> str:
    """The variable as the problems name it."""
    if v.target == md.VARIABLE_FIELD:
        obj = "field stress" + (f", stratum {v.target_id}" if v.target_id else "")
    else:
        obj = {md.VARIABLE_MATERIAL: "material", md.VARIABLE_JOINT: "joint property"}.get(
            v.target, v.target) + f" {v.target_id!r}"
    return f"random variable {obj}, {v.parameter}"


# ------------------------------------------------------------ the samples
def point_estimates(means, sigmas) -> np.ndarray:
    """The 2^n points of Rosenblueth's two-point estimates (Rosenblueth
    1975, Eqs. 6-8 with the skewness nil, and Figs. 1-2 for several
    variables):
    row i has the variable k at mean_k + sigma_k when bit k of i is set and
    at mean_k - sigma_k when not. Equal weights, 1/2^n."""
    means = np.asarray(means, dtype=float)
    sigmas = np.asarray(sigmas, dtype=float)
    n = len(means)
    signs = np.array([[1.0 if (i >> k) & 1 else -1.0 for k in range(n)] for i in range(2 ** n)])
    return means[None, :] + signs * sigmas[None, :]


def correlated_pairs(variables) -> list[tuple[int, int, float]]:
    """(a, b, rho) of every correlation of ``variables``: b the variable
    that names a, both of the same object (the rules make the pairs
    disjoint, D9, D27)."""
    out = []
    for b, v in enumerate(variables):
        if v.correlated_with is None:
            continue
        a = next(j for j, w in enumerate(variables)
                 if (w.target, w.target_id, w.parameter) == (v.target, v.target_id,
                                                             v.correlated_with))
        out.append((a, b, float(v.correlation)))
    return out


def point_weights(n: int, pairs) -> tuple[float, ...]:
    """The weights of the 2^n points (in the order of ``point_estimates``)
    with the correlations ``pairs`` (disjoint), times 2^n: the product over
    the pairs of 1 + s_a s_b rho (Rosenblueth 1975, Fig. 1: (1 +- rho)/4 for
    one pair; Fig. 2 with one rho not nil), so that they are 1 each
    without correlation. They add up to 2^n (plan, «La ampliación»)."""
    out = []
    for i in range(2 ** n):
        w = 1.0
        for a, b, rho in pairs:
            sa = 1.0 if (i >> a) & 1 else -1.0
            sb = 1.0 if (i >> b) & 1 else -1.0
            w *= 1.0 + sa * sb * rho
        out.append(w)
    return tuple(out)


def point_moments(values, weights=None) -> tuple[np.ndarray, np.ndarray]:
    """(mean, standard deviation) of the outputs ``values`` (one row per
    point) by Rosenblueth (1975), Eq. 1 with n = 1 and 2: mean = sum w f,
    sigma^2 = sum w f^2 - mean^2, w = 1/2^n (the population's; with one
    variable, his Eqs. 9 and 10). For the identity of the plan; the run
    uses the accumulators, which give the same."""
    f = np.asarray(values, dtype=float)
    if weights is None:
        w = 1.0 / len(f)
        mean = w * f.sum(axis=0)
        return mean, np.sqrt(np.maximum(w * (f * f).sum(axis=0) - mean * mean, 0.0))
    w = np.asarray(weights, dtype=float) / float(np.sum(weights))
    w = w.reshape((-1,) + (1,) * (f.ndim - 1))
    mean = (w * f).sum(axis=0)
    return mean, np.sqrt(np.maximum((w * f * f).sum(axis=0) - mean * mean, 0.0))


@dataclass(frozen=True)
class Plan:
    """The calculations of a probabilistic analysis (the module's notes):
    its method, the variables and their means, the values (N x n), how the
    standard deviation of an output is taken (D8) and, of the sensitivity,
    the variable each row sweeps."""
    method: str
    variables: tuple[md.RandomVariable, ...]
    means: tuple[float, ...]
    values: np.ndarray
    deviation: str
    seed: int | None
    points: int | None
    swept: tuple[int, ...] = ()
    #: the weight of every row (spec 027, D27, D28): of the point estimates with
    #: correlation, Rosenblueth's (Fig. 1) times 2^n, 1 without (the rows of weight
    #: 0 are not calculated); None for the other methods (each sample counts 1)
    weights: tuple[float, ...] | None = None

    @property
    def n(self) -> int:
        return len(self.values)

    def weight(self, i: int) -> float:
        return 1.0 if self.weights is None else self.weights[i]

    @property
    def computed(self) -> tuple[int, ...]:
        """The rows calculated: those of a weight above 0."""
        return tuple(i for i in range(self.n) if self.weight(i) > 0.0)


def plan(m: md.Model) -> Plan:
    """The samples of the model's analysis (the module's notes). It does
    not check the rules: ``problems`` does."""
    s = m.statistics
    variables = tuple(s.variables)
    means = tuple(value_of(m, v.key) for v in variables)
    if s.method == md.POINT_ESTIMATE:
        values = point_estimates(means, [v.std_dev for v in variables])
        pairs = correlated_pairs(variables)
        weights = point_weights(len(variables), pairs) if pairs else None
        return Plan(s.method, variables, means, values, POPULATION, None, None, (), weights)
    if s.method == md.SENSITIVITY:
        rows, swept = [], []
        for k, v in enumerate(variables):
            lo, hi = low_high(v, means[k])
            for j in range(s.points):
                row = list(means)
                row[k] = lo + (hi - lo) * j / (s.points - 1)
                rows.append(row)
                swept.append(k)
        return Plan(s.method, variables, means, np.asarray(rows, dtype=float), NO_DEVIATION,
                    None, s.points, tuple(swept))
    method = (SamplingMethod.LATIN_HYPERCUBE if s.method == md.LATIN_HYPERCUBE
              else SamplingMethod.MONTE_CARLO)
    dists = {k: distribution(v, means[k]) for k, v in enumerate(variables)}
    drawn = sample_variables(dists, s.samples, method, s.seed)
    columns = [list(drawn[k]) for k in range(len(variables))]
    for k, v in enumerate(variables):
        if v.correlated_with is None:
            continue
        a = next(j for j, w in enumerate(variables)
                 if (w.target, w.target_id, w.parameter) == (v.target, v.target_id,
                                                             v.correlated_with))
        columns[k] = correlate_pair(columns[a], columns[k], v.correlation)
    values = np.asarray(columns, dtype=float).T.reshape(s.samples, len(variables))
    return Plan(s.method, variables, means, values, SAMPLE, s.seed, None)


def calculations(m: md.Model) -> int:
    """How many calculations the analysis does, the base not counted (D14)."""
    s = m.statistics
    n = len(s.variables)
    if s.method == md.POINT_ESTIMATE:
        try:
            pairs = correlated_pairs(s.variables)
        except StopIteration:                 # a correlation with no partner: the rules say it
            pairs = []
        return sum(w > 0.0 for w in point_weights(n, pairs)) if pairs else 2 ** n
    if s.method == md.SENSITIVITY:
        return n * s.points
    return s.samples


def with_values(m: md.Model, variables, row) -> md.Model:
    """The model of a sample: every variable's object with its value, and the
    analysis off (the module's notes)."""
    materials = {x.id: {} for x in m.materials}
    joints = {x.id: {} for x in m.joint_properties}
    field: dict = {}
    for v, value in zip(variables, row):
        value = float(value)
        if v.target == md.VARIABLE_MATERIAL:
            materials[v.target_id][v.parameter] = value
        elif v.target == md.VARIABLE_JOINT:
            joints[v.target_id][v.parameter] = value
        else:
            field.setdefault(v.target_id, {})[v.parameter] = value
    out = replace(m, statistics=replace(m.statistics, active=False))
    if any(materials.values()):
        out = replace(out, materials=tuple(replace(x, **materials[x.id]) if materials[x.id]
                                           else x for x in m.materials))
    if any(joints.values()):
        out = replace(out, joint_properties=tuple(replace(x, **joints[x.id]) if joints[x.id]
                                                  else x for x in m.joint_properties))
    if field:
        f = m.field
        if isinstance(f, md.ConstantField):
            f = replace(f, **field.get("", {}))
        else:
            f = replace(f, strata=tuple(replace(s, **field[str(i)]) if str(i) in field else s
                                        for i, s in enumerate(f.strata, start=1)))
        out = replace(out, field=f)
    return out


def check_points(m: md.Model, p: Plan | None = None) -> list[tuple[str, str]]:
    """(where, why) of every point of the point estimates that the model
    does not take (D6, D15: refused before computing, the point named);
    empty for another method."""
    if m.statistics.method != md.POINT_ESTIMATE:
        return []
    p = plan(m) if p is None else p
    out = []
    for i, row in enumerate(p.values):
        if p.weight(i) <= 0.0:
            continue                         # not calculated (D27)
        for prob in md.sample_problems(with_values(m, p.variables, row)):
            values = ", ".join(f"{v.parameter} = {x:g}" for v, x in zip(p.variables, row))
            out.append((f"point {i + 1} of the point estimates ({values})", str(prob)))
    return out
