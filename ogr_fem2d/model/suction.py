# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The suction in the effective stress (spec 018, D8, D9; the formulation in
docs/motor/flujo.md).

The effective stress of Bishop (1959), the air at atmospheric pressure and
compression positive: sigma' = sigma - chi u. In the convention of the
engine (tension positive, sigma = sigma' - p m, spec 010) it is the pressure
the engine takes at a point that changes: **chi p where p < 0, p where
p >= 0**. This module is the one place that turns the pressure of the flow
of a point into the one the engine takes (rule 10).

**The retention** is the core's (``HydraulicProperties.water_content``: van
Genuchten 1980, theta = theta_r + (theta_s - theta_r) [1 + (alpha psi)^n]^-m,
m = 1 - 1/n), with the parameters of the material (spec 018, D3; no
defaults: ``model/flow.core_properties`` gives them). From it, at the suction
head psi = s / gamma_w (m):

    Sr = theta / theta_s           Se = (theta - theta_r) / (theta_s - theta_r)

**The methods of chi** (``model.CHI_METHODS``), at the suction s = -p (kPa):

* ``none``: 0 (the suction is cut: spec 017, D6, as before this spec);
* ``bishop``: Sr (Bishop 1959);
* ``bolzon``: Se (Bolzon, Schrefler and Zienkiewicz 1996);
* ``gudehus``: Sr (2 - Sr) (Gudehus 1995);
* ``khalili``: (s / se)^-0.55 where s > se, 1 otherwise (Khalili, Geiser and
  Blight 2004), se the suction of air entry (kPa) of the material.

All of them are in [0, 1] (Sr and Se are, and the power of Khalili with
s > se is below 1), and 1 at no suction.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_core.hydraulic import HydraulicProperties

from . import model as md

#: the exponent of Khalili et al. (2004)
KHALILI_EXPONENT = -0.55


def water_content(props: HydraulicProperties, suction_head: float) -> float:
    """theta at the suction head (m; <= 0: theta_s), the core's retention."""
    return props.water_content(max(float(suction_head), 0.0))


def saturations(h: md.Hydraulic, props: HydraulicProperties, suction_head: float
                ) -> tuple[float, float]:
    """(Sr, Se) at the suction head (m), with the retention of ``h``."""
    theta = water_content(props, suction_head)
    sr = theta / h.wc_sat
    se = (theta - h.wc_res) / (h.wc_sat - h.wc_res)
    return sr, se


def chi(method: str, suction: float, sr: float, se: float, air_entry: float | None) -> float:
    """chi of ``method`` at the suction (kPa), with Sr and Se there; 1 at
    no suction."""
    if suction <= 0.0:
        return 1.0
    if method == "none":
        return 0.0
    if method == "bishop":
        return sr
    if method == "bolzon":
        return se
    if method == "gudehus":
        return sr * (2.0 - sr)
    if method == "khalili":
        return (suction / air_entry) ** KHALILI_EXPONENT if suction > air_entry else 1.0
    raise ValueError(f"no method of chi {method!r}")


def engine_pressure(mat: md.Material, props: HydraulicProperties | None, p: float,
                    gamma_w: float) -> float:
    """The pressure the engine takes at a point of ``mat`` whose pressure
    of the flow is ``p`` (kPa, compression positive): p where p >= 0, chi p
    where it is negative (0 with the method ``none``)."""
    if p >= 0.0:
        return p
    if mat.chi == "none":
        return 0.0
    s = -p
    sr, se = saturations(mat.hydraulic, props, s / gamma_w)
    return chi(mat.chi, s, sr, se, mat.chi_se) * p
