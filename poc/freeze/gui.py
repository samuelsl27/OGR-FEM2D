# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The program with its interface, frozen with PyInstaller (spec 006, T36).

    python poc/freeze/gui.py [model]                 # from the source tree
    dist/ogr-fem2d/ogr-fem2d[.exe] [model]           # frozen (poc/freeze/build.py)
    ... --self-test REPORT                           # the check, without a screen

Without ``--self-test`` it is the program: its window, with the model
given opened.

**The calculation's process.** The core's jobs start their child as
``sys.executable -m ogr_core.api.jobs.worker FOLDER``. Frozen,
``sys.executable`` is this program, which takes no ``-m``: it takes that
command here, first thing, and runs the core's worker itself, so that
meshing and calculating work frozen as they do from the sources. Nothing
of the core is copied or changed: its worker is called as it is.

**The self-test** (``--self-test REPORT``, with ``QT_QPA_PLATFORM=offscreen``)
is the program's own, ``ogr_fem2d.gui.selftest`` (spec 032, D16, moved there
from this file in v0.0.148): case 007 through the window and tutorial 1.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


def _job_child(argv) -> None:
    """The core's job child, when this program was started as one."""
    if len(argv) >= 4 and argv[1:3] == ["-m", "ogr_core.api.jobs.worker"]:
        from ogr_core.api.jobs import worker
        sys.exit(worker.main(argv[3:]))


def main(argv=None) -> int:
    argv = sys.argv if argv is None else argv
    _job_child(argv)
    if not getattr(sys, "frozen", False):              # from the source tree
        sys.path[:0] = [str(_ROOT)]
    if len(argv) >= 3 and argv[1] == "--self-test":
        from ogr_fem2d.gui import selftest              # spec 032, D16: one self-test
        return selftest.self_test(Path(argv[2]))
    from ogr_fem2d.gui.app import main as program
    return program(argv[1:])


if __name__ == "__main__":
    sys.exit(main())
