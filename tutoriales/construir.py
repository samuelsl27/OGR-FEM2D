# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Write the model of each tutorial, built by the operations of its steps
(spec 032, D10; ``ogr_fem2d/tutorials.py``).

    .venv/Scripts/python tutoriales/construir.py            # the three
    .venv/Scripts/python tutoriales/construir.py --medir    # and calculate them

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from ogr_fem2d import tutorials  # noqa: E402


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    failed = 0
    for t in tutorials.TUTORIALS:
        with tempfile.TemporaryDirectory() as d:
            built = tutorials.build(t.key, Path(d))
            target = tutorials.model_path(t.key, HERE)
            shutil.copyfile(built, target)
            print(f"{t.key}: {target.name} ({target.stat().st_size} bytes)")
            if "--medir" in argv:
                got = tutorials.measure(t.key, built, HERE)
                for name, r in got.items():
                    print(f"   {name}: {r['valor']:.6g} frente a {r['esperado']:.6g}, "
                          f"error {100 * r['error']:+.3f} % -> {'cumple' if r['cumple'] else 'NO CUMPLE'}")
                    failed |= not r["cumple"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
