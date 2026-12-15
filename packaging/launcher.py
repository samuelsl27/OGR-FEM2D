# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Entry script of the frozen OGR FEM2D (spec 032, D2; as OGR Slip2D's).

* A frozen program has no ``python -m``. The core's jobs start their child
  as ``<executable> -m ogr_core.api.jobs.worker <folder>`` (meshing and
  calculating): that call runs the core's worker, as the interpreter would
  (spec 006, T36; pending in OGR-Core as a frozen child).
* ``--self-test REPORT`` runs ``ogr_fem2d.gui.selftest`` (spec 032, D16).
* Anything else is the program, with the model of its argument opened
  (spec 032, D18).
"""
import sys

if sys.argv[1:3] == ["-m", "ogr_core.api.jobs.worker"]:
    from ogr_core.api.jobs import worker

    raise SystemExit(worker.main(sys.argv[3:]))

if len(sys.argv) >= 3 and sys.argv[1] == "--self-test":
    from ogr_fem2d.gui import selftest  # noqa: E402

    raise SystemExit(selftest.self_test(__import__("pathlib").Path(sys.argv[2])))

from ogr_fem2d.gui.app import main  # noqa: E402

raise SystemExit(main(sys.argv[1:]))
