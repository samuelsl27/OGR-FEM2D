# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The histories of the dynamic stages read from a results file (spec 028,
D20-D22): the channels of every history point, step by step, in the user's
convention; their table; and the response spectrum of an acceleration.

* ``CHANNELS``: what a history keeps. The displacement, the velocity and the
  acceleration along +x and +y (m, m/s, m/s2); the stresses, effective where
  there is water, COMPRESSION positive, and the strains, SHORTENING
  positive (the conversion of ``model/conventions.py``, as every result);
* ``LINER_CHANNELS``: N, V and M of the liner a history point is on, per metre
  out of the plane, between the ends of its beam and the mean of the two at a
  node (spec 042, D21); a point on none has none of them, and a stage in which
  the liner is not installed, no value (NaN);
* ``history(results, point, channel)``: the dynamic stages one after another
  are one history, the time of the functions their axis; the instant two
  stages share is there once;
* ``response_spectrum``: the largest displacement and the largest
  acceleration of an oscillator of each period, with its damping ratio, whose
  base has the acceleration given (Zienkiewicz and Taylor 2000, Eq. 17.64,
  with f = -a(t)). Between two samples the acceleration is taken as linear
  and the motion is the exact one (their p. 490: "the forcing function is
  given by linear interpolation between discrete time points ... evaluating
  the resulting integrals exactly"); the largest values are those at the
  samples. With w = 2 pi / T, wd = w sqrt(1 - z^2), and the acceleration a0 +
  s t in the interval:

      x(t) = e^(-z w t) (A cos wd t + B sin wd t) - (a0 + s t) / w^2
             + 2 z s / w^3,

  A and B from the displacement and the velocity at its start (checked
  against a numerical integration in the tests).

Author: Samuel Sáez López
"""
from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass

import numpy as np

import ogr_fem2d
from ..engine import dynamic as dn

#: id -> (label, unit, the sign that turns the engine's into the user's)
CHANNELS = {
    "ux": ("Horizontal displacement", "m", 1.0), "uy": ("Vertical displacement", "m", 1.0),
    "vx": ("Horizontal velocity", "m/s", 1.0), "vy": ("Vertical velocity", "m/s", 1.0),
    "ax": ("Horizontal acceleration", "m/s2", 1.0), "ay": ("Vertical acceleration", "m/s2", 1.0),
    "sxx": ("Sigma xx", "kPa", -1.0), "syy": ("Sigma yy", "kPa", -1.0),
    "szz": ("Sigma z (out of plane)", "kPa", -1.0), "sxy": ("Tau xy", "kPa", -1.0),
    "exx": ("Strain xx", "-", -1.0), "eyy": ("Strain yy", "-", -1.0),
    "ezz": ("Strain z (out of plane)", "-", -1.0),
    "gxy": ("Shear strain xy (engineering)", "-", -1.0),
    "n": ("Axial force N (compression positive)", "kN/m", -1.0),
    "v": ("Shear force V", "kN/m", 1.0), "m": ("Bending moment M", "kN m/m", 1.0),
}
#: those of a liner: of the history points on one (spec 042, D21)
LINER_CHANNELS = ("n", "v", "m")
if tuple(CHANNELS) != dn.CHANNELS:                      # one order, the engine's
    raise AssertionError("the channels of the results are not those of the engine")


@dataclass(frozen=True)
class History:
    """A channel of a history point along the dynamic stages: the point
    (its place in the model, where it is, its name), the channel, the times
    (s) and the values, the user's."""
    point: int
    x: float
    y: float
    name: str
    channel: str
    times: np.ndarray
    values: np.ndarray

    @property
    def label(self) -> str:
        return CHANNELS[self.channel][0]

    @property
    def unit(self) -> str:
        return CHANNELS[self.channel][1]

    @property
    def largest(self) -> tuple[float, float]:
        """(the value of the largest magnitude, its time)."""
        k = int(np.nanargmax(np.abs(self.values)))
        return float(self.values[k]), float(self.times[k])


def dynamic_stages(results) -> list[int]:
    return [k for k in range(results.n_stages) if results.dynamic_info(k) is not None]


def points(results) -> list[tuple[float, float, str]]:
    """(x, y, name) of the history points of the file."""
    stages = dynamic_stages(results)
    return list(results.dynamic_info(stages[0])["points"]) if stages else []


def on_liner(results, point: int, stages=None) -> bool:
    """Whether the history point keeps the forces of a liner in any of
    ``stages`` (None: in any dynamic one)."""
    first = list(CHANNELS).index(LINER_CHANNELS[0])
    for k in dynamic_stages(results) if stages is None else stages:
        _t, records = results.histories(k)
        if records.shape[2] > first and bool(np.isfinite(records[point, :, first]).any()):
            return True
    return False


def history(results, point: int, channel: str, stages=None) -> History:
    """A channel of a history point, over every dynamic stage or those
    given."""
    if channel not in CHANNELS:
        raise ValueError(f"channel {channel!r} is not one of {tuple(CHANNELS)}")
    every = dynamic_stages(results)
    if not every:
        raise ValueError("the results have no dynamic stage")
    chosen = every if stages is None else [k for k in stages if k in every]
    if not chosen:
        raise ValueError(f"the stages {list(stages)} are not dynamic")
    pts = points(results)
    if not 0 <= point < len(pts):
        raise ValueError(f"there is no history point {point} (there are {len(pts)}, from 0)")
    c, sign = list(CHANNELS).index(channel), CHANNELS[channel][2]
    if channel in LINER_CHANNELS and not on_liner(results, point, chosen):
        raise ValueError(f"the history point {point} is not on a liner installed in these stages, "
                         "or the results are of a version before 0.0.215")
    times, values = [], []
    before = None
    for k in chosen:
        t, records = results.histories(k)
        # the end of a stage is the start of the next: its acceleration, the one after it
        first = 1 if before is not None and k == before + 1 else 0
        times.append(t[first:])
        values.append(sign * records[point, first:, c] if c < records.shape[2]
                      else np.full(len(t) - first, np.nan))
        before = k
    x, y, name = pts[point]
    return History(point, float(x), float(y), name, channel, np.concatenate(times),
                   np.concatenate(values) + 0.0)


def response_spectrum(times, acceleration, periods, ratio: float = 0.05) -> dict:
    """The response of an oscillator of each of ``periods`` (s) with the
    damping ratio ``ratio`` to the acceleration of its base (m/s2, the
    module's notes): ``displacement``, the largest relative one (m);
    ``acceleration``, the largest total one (m/s2); and
    ``pseudo_acceleration``, w^2 times the first."""
    t = np.asarray(times, dtype=float)
    a = np.asarray(acceleration, dtype=float)
    p = np.asarray(periods, dtype=float)
    if not (0.0 <= ratio < 1.0):
        raise ValueError("the damping ratio goes from 0 to below 1")
    if len(t) < 2 or len(t) != len(a) or np.any(np.diff(t) <= 0.0):
        raise ValueError("the history needs at least two times that increase")
    if not len(p) or np.any(p <= 0.0):
        raise ValueError("the periods are positive")
    w = 2.0 * math.pi / p
    wd = w * math.sqrt(1.0 - ratio * ratio)
    x, v = np.zeros(len(p)), np.zeros(len(p))
    largest, total = np.zeros(len(p)), np.zeros(len(p))
    for k in range(len(t) - 1):
        h = t[k + 1] - t[k]
        s = (a[k + 1] - a[k]) / h
        # the particular solution at the start and at the end of the interval
        shift = 2.0 * ratio * s / w ** 3
        p0, p1, dp = -a[k] / w ** 2 + shift, -a[k + 1] / w ** 2 + shift, -s / w ** 2
        c1 = x - p0
        c2 = (v - dp + ratio * w * c1) / wd
        e, cos, sin = np.exp(-ratio * w * h), np.cos(wd * h), np.sin(wd * h)
        free = e * (c1 * cos + c2 * sin)
        x = free + p1
        v = e * wd * (c2 * cos - c1 * sin) - ratio * w * free + dp
        largest = np.maximum(largest, np.abs(x))
        total = np.maximum(total, np.abs(2.0 * ratio * w * v + w ** 2 * x))
    return {"periods": p, "displacement": largest, "acceleration": total,
            "pseudo_acceleration": w ** 2 * largest}


def spectrum_periods(longest: float = 4.0, n: int = 200) -> np.ndarray:
    """``n`` periods alike apart, up to ``longest`` (s)."""
    if not (math.isfinite(longest) and longest > 0.0 and int(n) >= 2):
        raise ValueError("the longest period is positive, and the periods are at least two")
    return longest * np.arange(1, int(n) + 1) / int(n)


# ---------------------------------------------------------------------- as a table
def to_csv(results, channels=None, chosen=None) -> str:
    """The histories as a table: comment lines that say what it is, and a
    row per time with a column per point and channel (``p0_ax``...)."""
    names = list(CHANNELS) if channels is None else list(channels)
    pts = points(results)
    which = list(range(len(pts))) if chosen is None else list(chosen)
    if not which:
        raise ValueError("the results have no history point")
    if channels is None:
        lined = {p: on_liner(results, p) for p in which if 0 <= p < len(pts)}
        got = [history(results, p, c) for p in which for c in names
               if c not in LINER_CHANNELS or lined.get(p)]
    else:
        got = [history(results, p, c) for p in which for c in names]
    out = io.StringIO()
    lines = [f"OGR FEM2D {ogr_fem2d.__version__}", "histories of the dynamic stages",
             "time in s; displacements in m, velocities in m/s, accelerations in m/s2, along +x and "
             "+y; stresses in kPa, effective, compression positive; strains, shortening positive; of a liner, N "
             "(compression positive) and V in kN/m, M in kN m/m"]
    lines += [f"p{p}: ({pts[p][0]!r}, {pts[p][1]!r})" + (f" {pts[p][2]}" if pts[p][2] else "")
              for p in which]
    lines.append(f"model_fingerprint: {results.header.model_fingerprint}")
    for line in lines:
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["time"] + [f"p{h.point}_{h.channel}" for h in got])
    for i, t in enumerate(got[0].times):
        w.writerow([repr(float(t))] + [repr(float(h.values[i])) for h in got])
    return out.getvalue()


def spectrum_csv(h: History, spectrum: dict, ratio: float, fingerprint: str = "") -> str:
    """A response spectrum as a table."""
    out = io.StringIO()
    for line in (f"OGR FEM2D {ogr_fem2d.__version__}",
                 f"response spectrum of {h.label} at ({h.x!r}, {h.y!r}) {h.name}".rstrip(),
                 f"damping ratio: {ratio!r}; periods in s, displacement (relative) in m, "
                 "accelerations in m/s2", f"model_fingerprint: {fingerprint}"):
        out.write(f"# {line}\n")
    w = csv.writer(out, lineterminator="\n")
    keys = ("periods", "displacement", "acceleration", "pseudo_acceleration")
    w.writerow(keys)
    for row in zip(*(spectrum[k] for k in keys)):
        w.writerow([repr(float(v)) for v in row])
    return out.getvalue()
