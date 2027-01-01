# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.28 (spec 009, T17; RF-13) — the progress of the strength reduction in
the calculation's window, trial by trial, and its stop.

The model: the strip of tests/test_ssr_calculate_v0027.py (Tresca, a coarse
mesh, the search with a tolerance of 0.05), calculated through the window,
in a job of its own process.

Invariants protected:

* **what is seen is what the calculation's progress says**: the log has,
  after the stages, the start of the SSR and one line per trial with its
  factor and whether it converged, in their order, as many as the file's
  table, none lost between two readings (the progress carries every one);
  the summary says the factor and why the search stopped; while a trial is
  heard, the window says the last one and the interval the trials so far
  bracket;
* **a stop during the SSR stops it**: the job ends cancelled, the stages
  are written and valid, the file's ``/ssr`` says cancelled (on a finer
  strip and a tighter tolerance, 15 trials of about a third of a second
  here: on the coarse one the whole search took a tenth of a second, and on
  macOS it ended before the stop arrived, v0.0.29);
* every text in Spanish too (the translation census).
"""
from __future__ import annotations

#: Its stop has to arrive while the trials of the search are going on: in a run
#: with --jobs it runs alone, at the end (ogr_core.testing.runner, SERIAL_LANE), so
#: no other chunk shares its cores (spec 039, D4: it failed now and then in one).
SERIAL_LANE = True

import os
import tempfile
import time
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from _models import meshed  # noqa: E402
from _settings import recent_kept  # noqa: E402
import test_ssr_calculate_v0027 as ssr_case  # noqa: E402
from ogr_fem2d.gui.compute_window import ComputeWindow  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402

APP = QApplication.instance() or QApplication([])


class _Open:
    def __init__(self, m):
        self.m = m

    def __enter__(self):
        self._recent = recent_kept()
        self._recent.__enter__()
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "modelo.ogrfem2d"
        ogr_file.write(self.m, self.path)
        self.w = MainWindow()
        self.w.open_path(str(self.path))
        return self

    def __exit__(self, *exc):
        self.w.confirm_discard = lambda: True
        self.w.confirm_stop_calculation = lambda: True
        self.w.close()
        self.dir.cleanup()
        self._recent.__exit__(*exc)


class TestTheTrialsSeen:
    def test_every_trial_in_the_log(self):
        with _Open(ssr_case._strip()) as o:
            assert o.w.compute() is None
            win = o.w.compute_window
            win.wait()
            s = store.read(calc.results_path(o.path)).ssr()
            log = win.log_text().splitlines()
            start = next(k for k, line in enumerate(log)
                         if line.startswith("Strength reduction on stage"))
            assert any(line.startswith("Stage 1") for line in log[:start])
            said = [line.strip() for line in log[start + 1:] if line.strip().startswith("trial")]
            want = [f"trial {k}: F = {t.factor:.6g} " + ("converges" if t.converged
                                                         else "does not converge")
                    for k, t in enumerate(s.trials, 1)]
            # each with why it stopped, when it did not converge (spec 040, D10)
            assert [line.split(": the ")[0] for line in said] == want, (said, want)
            assert all((": the " in line) != t.converged for line, t in zip(said, s.trials)), said
            assert f"Strength reduction: F = {s.factor:.4g} (found)." in win.summary_text()

    def test_the_last_trial_and_the_interval(self):
        prog = {"event": calc.SSR_TRIAL, "factor": 1.25, "converged": False, "lower": 1.0,
                "upper": 1.25, "ssr": [[1.0, True], [1.5, False], [1.25, False]]}
        assert ComputeWindow.trial_text(prog) == (
            "Last trial: F = 1.25 does not converge. Interval: [1, 1.25].")
        assert ComputeWindow.trial_text(dict(prog, converged=True, upper=None)) == (
            "Last trial: F = 1.25 converges. Interval: [1, -].")


class TestTheStop:
    def test_during_the_ssr(self):
        m = ssr_case._strip(tolerance=0.0001)
        m = meshed(replace(m, mesh=None, mesh_settings=replace(m.mesh_settings,
                                                                boundary_nodes=150)))
        with _Open(m) as o:
            o.w.compute()
            win = o.w.compute_window
            job = o.w.session.ws.jobs.get(win.followed)
            began = time.monotonic()
            deadline = began + 120.0
            turns, slowest, last = 0, 0.0, began
            while time.monotonic() < deadline:
                APP.processEvents()
                win.poll()
                now = time.monotonic()
                turns, slowest, last = turns + 1, max(slowest, now - last), now
                prog = win._progress.get(win.followed, {})
                # a job waits "queued" until the pool of processes has room for it:
                # with the machine busy (the suite in 8 processes) it starts so, and
                # waiting only while "running" left before any progress (v0.0.153)
                if prog.get("event") == calc.SSR_TRIAL \
                        or job.status()["state"] not in ("queued", "running"):
                    break
                time.sleep(0.05)
            st = job.status()
            assert win._progress.get(win.followed, {}).get("event") == calc.SSR_TRIAL, \
                (st["state"], win._progress.get(win.followed), "job %s s" % st.get("elapsed_s"),
                 "loop %.2f s, %d turns, slowest %.2f s" % (time.monotonic() - began, turns,
                                                           slowest),
                 {k: st.get(k) for k in ("summary", "result") if k in st})
            win.cancel()
            win.wait()
            assert job.status()["state"] == "cancelled"
            opened = calc.open_results(o.path, o.m)
            assert opened.status == calc.VALID and opened.results.ssr().status == "cancelled"
