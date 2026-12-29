# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.22 (spec 008, D5 bis) — a variant of the engine that does not read the
mark of a brittle law is refused by its name.

The solver writes the mark and the variants only read it (ogr_fem2d/engine/
reference/solver.py, "The brittle drop"): the increment is repeated until
no unmarked point ends it yielding. A variant that gave back unmarked a
point that was marked would have that increment repeated for ever. Found
with a mutation of the Rust variant (the mark never read), which hung the
tests instead of failing them.

Invariants protected:

* **a variant that forgets the mark is refused**, with a TypeError that
  names it, as one that does not carry the state is (spec 008, D2);
* **one that keeps it is not**: the same variant passing the states on
  solves the stage to the result of the variant it wraps.

Mutation (v0.0.22): the check removed (the test then never ends: the
runner's own limit, or the mutation driver's, is what catches it).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

import _brittle_hole as bh
from ogr_fem2d.engine.compiled import RUST


class _Wrapped:
    """The Rust variant; ``forgetful``, every state it gives back is zero."""

    def __init__(self, forgetful: bool):
        self.name = "forgetful" if forgetful else "faithful"
        self.forgetful = forgetful

    def linear_solver(self, *args):
        # its linear solver too (spec 011, B2): the wrapper differs from Rust only in the states
        return RUST.linear_solver(*args)

    def elastic_stiffness(self, *args):
        # and the elastic stiffness (spec 038, D13), whose last bits are its own
        return RUST.elastic_stiffness(*args)

    def prepare(self, geometry):
        inner, forgetful = RUST.prepare(geometry), self.forgetful

        class Prepared:
            def internal_forces(self, stresses):
                return inner.internal_forces(stresses)

            def integrate(self, start, strains, states=None):
                return inner.integrate(start, strains, states)

            def update(self, start, du, states=None):
                out = inner.update(start, du, states)
                return replace(out, states=np.zeros_like(out.states)) if forgetful else out

        return Prepared()


class TestAVariantThatForgetsTheMark:
    def test_it_is_refused_by_its_name(self):
        case = bh.Case("011")
        try:
            bh.solve(case, 8, 1.69, _Wrapped(forgetful=True), 5)
        except TypeError as err:
            assert "forgetful" in str(err) and "marked" in str(err)
        else:
            raise AssertionError("a variant that forgets the mark solved the stage")

    def test_one_that_keeps_it_is_not(self):
        case = bh.Case("011")
        kept = bh.solve(case, 8, 1.69, _Wrapped(forgetful=False), 5)[2]
        direct = bh.solve(case, 8, 1.69, RUST, 5)[2]
        assert kept.states == direct.states and kept.repeats == direct.repeats > 0
        assert kept.stresses == direct.stresses
