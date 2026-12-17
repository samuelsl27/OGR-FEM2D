# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Comparison G of case 068 (spec 026, D18; VER-CNS-01 D4 and D5): the drained
triaxial tests on loose and dense Hostun sand at sigma_3 = 300 kPa with the
parameters of Schanz (1998), Table 4.1, p. 105, against the curves of his
own calculation in his Figs. 4.18 and 4.20 (pp. 106-107), read by eye on the
page (the dots). Not a validation: the parameters were fitted by the author
to the same tests (rule 1).

Table 4.1: loose nu_ur 0.25, m 0.65, phi_p 34, psi_p 0, Es/E50 1.0, Eur/E50
3.0 (3.29 after his identification of the cap: footnote 10), E50 16 MPa;
dense I 0.25, 0.60, 41, 14, 1.0, 3.0 (3.03), 30 MPa; dense II 0.25, 0.65,
41, 14, 0.9, 3.0 (3.08), 35 MPa. Not given, ours: R_f 0.9 (p. 83), K0nc = 1
- sin phi (Eq. 4.69), p_ref 100 kPa (Eq. 4.33), c 0, the internal
parameters calibrated (D7) with Eur/E50 the one in brackets.

    .venv/Scripts/python spec/completed/026-hardening-soil-y-suelos-blandos/comprobaciones/hostun.py

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

from ogr_fem2d.engine import hardening_soil_calibration as hc  # noqa: E402
from ogr_fem2d.engine import laboratory as lab  # noqa: E402
from ogr_fem2d.engine.reference.hardening_soil import HardeningSoil  # noqa: E402

R = math.radians
#: name: (m, phi, psi, Es/E50, Eur/E50, E50); the figure's dots read at eps_1
#: (sigma1/sigma3, eps_v with dilation negative)
SANDS = {
    "loose (Fig. 4.18)": ((0.65, 34.0, 0.0, 1.0, 3.29, 16000.0),
                          {0.02: (2.8, None), 0.04: (3.15, None), 0.06: (3.4, None),
                           0.10: (3.55, 0.0015), 0.15: (3.6, None)}),
    "dense I (Fig. 4.20, filled)": ((0.60, 41.0, 14.0, 1.0, 3.03, 30000.0),
                                    {0.02: (3.8, None), 0.05: (4.55, None),
                                     0.08: (4.8, -0.034), 0.10: (4.9, None),
                                     0.12: (4.85, -0.048)}),
    "dense II (Fig. 4.20, open)": ((0.65, 41.0, 14.0, 0.9, 3.08, 35000.0),
                                   {0.05: (4.75, None), 0.08: (4.9, None),
                                    0.12: (4.85, -0.054)}),
}


def main() -> None:
    lines = ["Comparison G of case 068: Hostun sand, sigma_3 = 300 kPa, Schanz (1998) Table 4.1",
             "eps_1      ours s1/s3  figure    ours eps_v  figure", ""]
    for name, ((m, phi, psi, es, ur, e50), read) in SANDS.items():
        base = HardeningSoil(ur * e50, 0.25, m, 100.0, 0.0, R(phi), R(psi), 0.9, 0.0, 1.0, 1.0,
                             2.0, 1.0, 1.0)
        law = hc.calibrate(base, hc.Targets(e50, es * e50, 1.0 - math.sin(R(phi))))
        lines.append(f"{name}: E_i^ref {law.e_i_ref:.0f} kPa, alpha {law.alpha:.4f}, "
                     f"K_s/K_c {law.ks_kc:.4f}")
        t = lab.Test("axisymmetric", -300.0, (lab.Leg((lab.STRESS, -300.0), (lab.STRAIN, -0.15),
                                                      300),))
        out = lab.point_test(law, t)
        for e, (ratio, ev) in read.items():
            st = min(out, key=lambda s: abs(-s.strain[1] - e))
            r = st.stress[1] / st.stress[0]
            v = -(2.0 * st.strain[0] + st.strain[1])
            lines.append(f"  {e:5.2f}    {r:8.3f}   {ratio:6.2f}    {v:9.4f}   "
                         f"{'' if ev is None else f'{ev:7.4f}'}")
        lines.append(f"  failure (1 + sin phi)/(1 - sin phi) = "
                     f"{(1 + math.sin(R(phi))) / (1 - math.sin(R(phi))):.3f}")
        lines.append("")
    text = "\n".join(lines) + "\n"
    (HERE / "hostun.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
