# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Comparison F of case 068 (spec 026, D18): the internal parameters that Benz
(2007) publishes, App. D, Tables D.1-D.3 (pp. 179-181), for ten materials.
With his internal parameters, what the law and the tests of the calibration
(engine/hardening_soil_calibration.py, D7) give of his data E_50^ref,
E_oed^ref and K_0^nc; and the internal parameters our calibration finds
from his data. Not a validation: the tables are of his HS-Small model (their
titles), whose hardening differs (his Eq. 7.33). Written to
internos_benz.txt.

    .venv/Scripts/python spec/completed/026-hardening-soil-y-suelos-blandos/comprobaciones/internos_benz.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from ogr_fem2d.engine import hardening_soil_calibration as hc  # noqa: E402
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil  # noqa: E402

R = math.radians
#: Benz (2007), Tables D.1-D.3: E50, Eoed, Eur (kPa), m, c (kPa), phi, psi
#: (degrees), nu, K0nc; and his internal Ei (kPa), alpha, Ks/Kc. p_ref 100
#: kPa, R_f 0.9, sigma_t 0 in all
TABLES = {
    "D.1 Sand(D)": (30000, 30000, 90000, 0.55, 0, 42, 16, 0.25, 0.40, (65488, 1.47, 1.84)),
    "D.1 Sand(L)": (12000, 16000, 60000, 0.75, 0, 34, 0, 0.25, 0.44, (23800, 1.56, 2.01)),
    "D.1 Clay": (2150, 1050, 11500, 0.80, 0, 20, 0, 0.20, 0.66, (14050, 0.78, 4.76)),
    "D.2 Fill": (10000, 10000, 30000, 0.50, 10, 25, 0, 0.20, 0.58, (24206, 0.80, 1.62)),
    "D.2 Keuper (up)": (33000, 33000, 100000, 0.40, 25, 25, 0, 0.20, 0.58, (81216, 0.83, 1.72)),
    "D.2 Keuper (lo)": (16000, 16000, 48000, 0.40, 25, 25, 0, 0.20, 0.58, (39353, 0.83, 1.71)),
    "D.2 Limestone": (190000, 190000, 575000, 0.30, 200, 35, 0, 0.20, 0.43, (415649, 1.52, 1.95)),
    "D.3 Fill": (14000, 14000, 42000, 0.50, 3, 27, 0, 0.20, 0.55, (32786, 0.88, 1.62)),
    "D.3 Sand": (35000, 35000, 105000, 0.50, 0, 35, 0, 0.20, 0.43, (72888, 1.43, 1.64)),
    "D.3 Clay": (12000, 7000, 35000, 0.90, 7, 31, 0, 0.20, 0.48, (34582, 0.93, 1.93)),
}


def main() -> None:
    lines = ["Comparison F of case 068: Benz (2007), App. D", "",
             "With his internal parameters: E50, Eoed, K0 of the law against his data", ""]
    rows = []
    for name, (e50, eoed, eur, m, c, phi, psi, nu, k0, (ei, al, kk)) in TABLES.items():
        law = HardeningSoil(eur, nu, m, 100.0, float(c), R(phi), R(psi), 0.9, 0.0, ei, al, kk,
                            1.0, 1.0)
        got = hc.measured(law, k0)
        lines.append(f"{name:16s} E50 {got[0]:10.1f} / {e50:7d} ({got[0] / e50 - 1:+.4f})   "
                     f"Eoed {got[1]:10.1f} / {eoed:7d} ({got[1] / eoed - 1:+.4f})   "
                     f"K0 {got[2]:.4f} / {k0:.2f} ({got[2] - k0:+.4f})")
        rows.append((name, law, hc.Targets(e50, eoed, k0), (ei, al, kk)))
    lines += ["", "Our calibration from his data, against his internal parameters", ""]
    for name, law, targets, (ei, al, kk) in rows:
        t0 = time.time()
        try:
            cal = hc.calibrate(law, targets)
            lines.append(f"{name:16s} Ei {cal.e_i_ref:10.1f} / {ei:7d} ({cal.e_i_ref / ei - 1:+.4f})"
                         f"   alpha {cal.alpha:.4f} / {al:.2f} ({cal.alpha / al - 1:+.4f})   "
                         f"Ks/Kc {cal.ks_kc:.4f} / {kk:.2f} ({cal.ks_kc / kk - 1:+.4f})   "
                         f"({time.time() - t0:.0f} s)")
        except hc.CalibrationError as err:
            lines.append(f"{name:16s} no calibration: {err}")
    text = "\n".join(lines) + "\n"
    (HERE / "internos_benz.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
