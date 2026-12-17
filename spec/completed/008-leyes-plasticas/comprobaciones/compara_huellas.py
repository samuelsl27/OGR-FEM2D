# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Compara dos huellas de huella_casos.py, bit a bit (NaN igual a NaN)."""
import sys

import numpy as np

a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
assert sorted(a.files) == sorted(b.files), "distintos casos"
bad = [k for k in a.files if not np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == "f")]
print(f"{len(a.files) - len(bad)} de {len(a.files)} iguales bit a bit")
for k in bad:
    print("  DISTINTO:", k, np.nanmax(np.abs(a[k].astype(float) - b[k].astype(float))))
