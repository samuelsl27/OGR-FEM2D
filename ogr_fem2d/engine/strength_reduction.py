# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The shear strength reduction (SSR) of the engine (spec 009; the
documentation, docs/motor/reduccion.md): the search of the critical factor
and the sweep (D1, D2, D18), over an oracle that says, for a batch of
factors, which trials converge.

The search (D1): a first trial at the estimate (1.0 by default); while the
trials converge, up by the step (0.5) up to the first that does not; while
they do not, down to the half up to the first that does; then a bisection
between the largest factor that converges and the smallest that does not,
until they are at most the tolerance (0.01) apart. **The critical factor is
the largest that converges**, and the result gives the interval too. The
factors are the sums and halves themselves, not rounded. Limits: F between
f_min and f_max (0.01 and 100), at most max_trials trials (40). It stops
for one of four reasons (RF-4): ``found``; ``upper_bound``, every trial
converged up to f_max (a lower bound of the factor); ``none_converged``,
none did down to f_min (no factor); ``trials_exhausted``, the interval
reached. The bisection rests on the monotony of the problem in F: a factor
that has a solution has one at every smaller factor (Sysala et al. 2021,
IJNAMG 45, Lemma 3.1, p. 6 of the arXiv copy, proved for the associated
law); its algorithm is that of Farnsworth (2015, p. 14).

The sweep (D2): every factor from the estimate to the final one by the
step; the critical, the largest that converged before the first that did
not.

**Several processes (D18).** The oracle receives a batch of factors (each
an independent trial from the same state, D4) and answers each. With a
width W > 1 the search asks, in one batch, the next trials of its own tree
of decisions (both answers of the next trial, and theirs, level by level up
to W), and then walks the path of the answers. Only the trials on the path
of the search in series count: the trials, the factor, the interval and the
reason are the same with any width; those off the path are discarded, and
counted. The sweep asks all its factors, W at a time.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, NamedTuple, Optional, Sequence

SEARCH, SWEEP = "search", "sweep"
MODES = (SEARCH, SWEEP)
#: why a search or a sweep stopped (RF-4)
FOUND, UPPER_BOUND, NONE_CONVERGED, TRIALS_EXHAUSTED = (
    "found", "upper_bound", "none_converged", "trials_exhausted")


@dataclass(frozen=True)
class Settings:
    """How the critical factor is searched (D1, D2): the mode, the estimate
    the first trial is at, the step up (and of the sweep), the tolerance of
    the bisection (absolute), the final factor of the sweep, the limits of F
    and of the number of trials. The defaults are D1's, written in the file
    and shown with the result (rule 12)."""
    mode: str = SEARCH
    initial: float = 1.0
    step: float = 0.5
    tolerance: float = 0.01
    final: float = 2.0
    f_min: float = 0.01
    f_max: float = 100.0
    max_trials: int = 40

    def problems(self) -> list[str]:
        """Why these settings cannot be used (empty when they can)."""
        out = []
        numbers = (self.initial, self.step, self.tolerance, self.final, self.f_min, self.f_max)
        if self.mode not in MODES:
            out.append(f"the mode {self.mode!r} is not one of {MODES}")
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in numbers):
            return out + ["the factors, the step and the tolerance need finite numbers"]
        if not 0.0 < self.f_min < self.f_max:
            out.append("the limits need 0 < f_min < f_max")
        elif not self.f_min <= self.initial <= self.f_max:
            out.append("the estimate needs f_min <= initial <= f_max")
        if not self.step > 0.0:
            out.append("the step needs to be > 0")
        if not self.tolerance > 0.0:
            out.append("the tolerance needs to be > 0")
        if self.mode == SWEEP and not self.initial < self.final <= self.f_max:
            out.append("the sweep needs initial < final <= f_max")
        if not (isinstance(self.max_trials, int) and self.max_trials >= 1):
            out.append("the number of trials needs a whole number >= 1")
        return out


class Answer(NamedTuple):
    """What the oracle says of one factor: whether its trial converged, and
    whatever the caller keeps of it (the trial's row and fields)."""
    converged: bool
    payload: Any = None


class Trial(NamedTuple):
    """A trial of the result: its factor, whether it converged, its payload."""
    factor: float
    converged: bool
    payload: Any = None


@dataclass(frozen=True)
class Result:
    """The critical factor (None when no trial converged), the interval
    reached (the largest factor that converged and the smallest that did
    not; None where there is none), the reason it stopped, the trials in the
    order of the search in series, and how many trials were computed in all
    (with the discarded ones, D18) in how many batches."""
    factor: Optional[float]
    interval: tuple[Optional[float], Optional[float]]
    reason: str
    trials: tuple[Trial, ...]
    computed: int
    batches: int

    @property
    def discarded(self) -> int:
        return self.computed - len(self.trials)


#: The oracle: the answers of a batch of factors, in their order.
Oracle = Callable[[Sequence[float]], Sequence[Any]]


class _State(NamedTuple):
    lo: Optional[float]     # the largest factor that converged
    hi: Optional[float]     # the smallest that did not
    count: int              # the trials on the path so far


def _natural_next(s: _State, st: Settings) -> Optional[float]:
    """The next factor of the search in series from ``s``, or None when it
    has finished (D1)."""
    if s.lo is None and s.hi is None:
        return st.initial
    if s.hi is None:                                   # all converged: up
        return None if s.lo >= st.f_max else min(s.lo + st.step, st.f_max)
    if s.lo is None:                                   # none converged: down
        return None if s.hi <= st.f_min else max(0.5 * s.hi, st.f_min)
    if s.hi - s.lo <= st.tolerance:
        return None
    return 0.5 * (s.lo + s.hi)


def _next(s: _State, st: Settings) -> Optional[float]:
    return None if s.count >= st.max_trials else _natural_next(s, st)


def _advance(s: _State, factor: float, converged: bool) -> _State:
    return _State(factor if converged else s.lo, s.hi if converged else factor, s.count + 1)


def _answer(raw) -> Answer:
    return raw if isinstance(raw, Answer) else Answer(bool(raw))


def _ask(oracle: Oracle, factors: list[float]) -> list[Answer]:
    answers = [_answer(a) for a in oracle(list(factors))]
    if len(answers) != len(factors):
        raise ValueError(f"the oracle answered {len(answers)} of {len(factors)} factors")
    return answers


def _batch(s: _State, st: Settings, known: dict, width: int) -> list[float]:
    """The next trials of the tree of decisions from ``s``, level by level,
    that are not known yet: at most ``width`` (D18)."""
    out, level = [], [s]
    while level and len(out) < width:
        following = []
        for state in level:
            f = _next(state, st)
            if f is None:
                continue
            if f in known:
                following.append(_advance(state, f, known[f].converged))
                continue
            if f not in out:
                out.append(f)
                if len(out) == width:
                    break
            following += [_advance(state, f, True), _advance(state, f, False)]
        level = following
    return out


def search(oracle: Oracle, settings: Settings = Settings(), width: int = 1) -> Result:
    """The search of D1 (the module's notes), asking the oracle in batches
    of at most ``width`` factors (D18); the result does not depend on
    ``width``."""
    _check(settings, width)
    known: dict[float, Answer] = {}
    state, path, batches = _State(None, None, 0), [], 0
    while True:
        f = _next(state, settings)
        if f is None:
            break
        if f not in known:
            batch = _batch(state, settings, known, width)
            known.update(zip(batch, _ask(oracle, batch)))
            batches += 1
        answer = known[f]
        path.append(Trial(f, answer.converged, answer.payload))
        state = _advance(state, f, answer.converged)
    if _natural_next(state, settings) is not None:
        reason = TRIALS_EXHAUSTED
    elif state.hi is None:
        reason = UPPER_BOUND
    elif state.lo is None:
        reason = NONE_CONVERGED
    else:
        reason = FOUND
    return Result(state.lo, (state.lo, state.hi), reason, tuple(path), len(known), batches)


def sweep_factors(settings: Settings) -> list[float]:
    """The factors of the sweep: initial + k step up to the final one, each
    computed from the estimate (not added up); at most max_trials."""
    st = settings
    n = int(math.floor((st.final - st.initial) / st.step * (1.0 + 1e-12))) + 1
    out = [st.initial + k * st.step for k in range(n)]
    return out[:st.max_trials]


def sweep(oracle: Oracle, settings: Settings, width: int = 1) -> Result:
    """The sweep of D2: every factor, ``width`` at a time; the critical, the
    largest that converged before the first that did not."""
    _check(settings, width)
    factors = sweep_factors(settings)
    answers, batches = [], 0
    for i in range(0, len(factors), width):
        answers += _ask(oracle, factors[i:i + width])
        batches += 1
    trials = tuple(Trial(f, a.converged, a.payload) for f, a in zip(factors, answers))
    first_failed = next((t.factor for t in trials if not t.converged), None)
    before = [t.factor for t in trials if t.converged
              and (first_failed is None or t.factor < first_failed)]
    lo = before[-1] if before else None
    full = len(sweep_factors(Settings(**{**settings.__dict__, "max_trials": 10 ** 9})))
    if first_failed is None:
        reason = TRIALS_EXHAUSTED if full > len(factors) else UPPER_BOUND
    else:
        reason = NONE_CONVERGED if lo is None else FOUND
    return Result(lo, (lo, first_failed), reason, trials, len(trials), batches)


def run_mode(oracle: Oracle, settings: Settings, width: int = 1) -> Result:
    """The search or the sweep, as the settings say."""
    return (search if settings.mode == SEARCH else sweep)(oracle, settings, width)


def _check(settings: Settings, width: int) -> None:
    found = settings.problems()
    if found:
        raise ValueError("; ".join(found))
    if not (isinstance(width, int) and width >= 1):
        raise ValueError(f"the width needs a whole number >= 1, not {width!r}")
