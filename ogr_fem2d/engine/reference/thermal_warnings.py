# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The warnings of the heat, each with a stable code and its values (spec 040,
D11; 029-01).

A warning IS its English sentence (``ogr_core.messages.Coded``), the one the
engine wrote before, so what reads it as text reads the same; it also
carries its code and the numbers that went into it, so that the window and
the report say it in the reader's language. The engine knows no language
(rule 11): the translations are the interface's.

Author: Samuel Sáez López
"""
from __future__ import annotations

from ogr_core.messages import Coded, MessageSpec, coded

_NOT_VALID = "the stage stops there and its temperatures are not valid"

WARNINGS = {code: MessageSpec(code, english) for code, english in (
    ("fem.thermal.warning.surface_steady",
     "the surface energy balance: Picard did not converge in {passes} passes (last change "
     "{change:.3g} C, tolerance {tolerance:g} C): its temperatures are not valid (spec 035, D20)"),
    ("fem.thermal.warning.peclet",
     "the advection: the cell Peclet number rho_w c_w |q| h / (2 k) passes 1 in {elements} "
     "element(s), the largest {largest:.4g} at ({x:.6g}, {y:.6g}): there Galerkin's temperatures "
     "may oscillate (spec 034, D9: deduced in one dimension with linear elements); smaller "
     "elements along the flow do not"),
    ("fem.thermal.warning.short_step",
     "the shortest step, {step:.6g} s, is below the bound of the consistent capacity, {bound:.6g} "
     "s, of the element at ({x:.6g}, {y:.6g}) (rho c e^2 / 6 k theta, e its shortest side: an "
     "estimate of one dimension): where the temperature changes fast in such an element it may go "
     "beyond those of the data; the lumped capacity, smaller elements there, or longer steps, do "
     "not"),
    ("fem.thermal.warning.picard_surface",
     "the surface energy balance: Picard did not converge at t = {time:.6g} s in {passes} passes "
     "(last change {change:.3g} C, tolerance {tolerance:g} C): " + _NOT_VALID),
    ("fem.thermal.warning.picard_k",
     "k(T): Picard did not converge at t = {time:.6g} s in {passes} passes (last change "
     "{change:.3g} C, tolerance {tolerance:g} C): " + _NOT_VALID),
    ("fem.thermal.warning.ncz",
     "the phase change: NCZ did not converge at t = {time:.6g} s in {passes} passes (tolerance "
     "{tolerance:g} C; Tubini et al. 2021 prove its convergence for finite volumes, not for every "
     "element: spec 033, D4): " + _NOT_VALID),
    ("fem.thermal.warning.lagging_surface",
     "the conductivity or the surface balance: in {steps} step(s), the first at t = {time:.6g} s, "
     "Picard did not settle in {passes} passes (largest last change {change:.3g} C, tolerance "
     "{tolerance:g} C); those steps keep the conductivity of their last pass, and the energy is "
     "conserved all the same (Tubini et al. 2021, ap. C; spec 033, D4)"),
    ("fem.thermal.warning.lagging_k",
     "the conductivity: in {steps} step(s), the first at t = {time:.6g} s, Picard did not settle "
     "in {passes} passes (largest last change {change:.3g} C, tolerance {tolerance:g} C); those "
     "steps keep the conductivity of their last pass, and the energy is conserved all the same "
     "(Tubini et al. 2021, ap. C; spec 033, D4)"),
    ("fem.thermal.warning.too_cold",
     "the temperature fell to {coldest:.6g} C, below {lowest:.6g} C, where the apparent capacity "
     "by components may be negative (spec 033, plan): the enthalpy is not monotonic there"),
)}


def warning(key: str, **values) -> Coded:
    """The warning ``key`` with its values, as plain numbers."""
    return coded(WARNINGS, f"fem.thermal.warning.{key}",
                 **{k: int(v) if isinstance(v, int) else float(v) for k, v in values.items()})
