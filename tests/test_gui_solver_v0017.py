# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.17 (spec 007, T14; D9, D10; RF-10; the guide, §2, §4, §5, §8, §10) —
the calculation settings in the window, and the calculation's window
iteration by iteration.

Invariants protected:

* **the dialog shows the model and gives ONE operation of what changed**:
  its fields are the model's settings; with nothing touched it gives
  nothing and leaves no step to undo; each field changed is one argument of
  ``analysis_configure``, one step to undo, and reaches the model; a number
  not touched goes back as it was, not through what is written;
* **the three ways of stepping a stage**: the one chosen is the one given,
  and only its fields can be written;
* **no default for what has none** (guide §10): the automatic size and the
  load factors start empty and say so, and applying without them is refused
  in the dialog, saying what is missing;
* **a refusal is said in the dialog, which stays open**: what is not a
  number (a comma included), and what the model refuses, by its rule;
* **the defaults are the program's, in view, and one button writes them**
  (rule 12, guide §10): read from ``model.SolverSettings``, not written
  apart;
* **the action is in its menu, in Spanish too, and reaches its operation**
  (rules 2 and 3; D13);
* **what the dialog sets goes with the results** (rule 12): calculated
  through the window, the results file carries the tolerance given;
* **the calculation's window says where a stage is** (D10): the step, of
  how many, its load factors, the iteration of how many allowed, the
  residual and the cuts; without a number of steps when none is planned;
* **every iteration is in the log, once and in its order**: readings that
  overlap write each iteration once, under the line of its stage; those
  that fell out between two readings are counted, not made up; a
  calculation that ends before it is read once has them all the same;
* **the window does not stand still**: sixty thousand iterations read in
  three hundred readings, none of them over 0.25 s, the log's box given
  only its new lines (the window's first painting is not one of the
  readings: found in the CI);
* **a stage that did not converge is said with how far it got** (D2), in
  the summary of the calculation and beside the field in the interpretation;
  the interpretation says how the stage shown was solved (D11).
"""
from __future__ import annotations

#: It compares with the clock: in a run with --jobs it runs alone, at the end
#: (ogr_core.testing.runner, SERIAL_LANE), so no other chunk shares its cores.
SERIAL_LANE = True

import gc
import os
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_ui import i18n as ui_i18n  # noqa: E402

import _models  # noqa: E402
import _results  # noqa: E402
from _settings import recent_kept  # noqa: E402
from ogr_fem2d.gui import inventory, menus  # noqa: E402
from ogr_fem2d.gui.dialogs.solver_settings import shown  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_fem2d.model import ogr_file  # noqa: E402
from ogr_fem2d.results import calculate as calc  # noqa: E402
from ogr_fem2d.results import store  # noqa: E402

APP = QApplication.instance() or QApplication([])
AUTOMATIC = (3.0, 0.05, 0.25, 0.01)


class _Open:
    """A model saved in a folder and open in a window, closed after."""

    def __init__(self, m: md.Model):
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

    @property
    def solver(self) -> md.SolverSettings:
        return self.w.session.model.solver

    def steps(self) -> int:
        return len(self.w.session.history()[0])


def _tunnel():
    return _models.meshed(_models.tunnel())


class TestTheDialog:
    def test_it_shows_the_model_and_gives_what_changed(self):
        m = _tunnel()
        m = _models.replace(m, solver=md.SolverSettings(tolerance=1.2345678901234e-6,
                                                        max_iterations=33, max_cuts=6, steps=12,
                                                        line_search=False))
        with _Open(m) as o:
            dlg = o.w.solver_settings_dialog()
            assert dlg.windowTitle() == "Calculation Settings"
            assert dlg.tolerance.text() == "1.2345678901234e-06"
            assert (dlg.max_iterations.value(), dlg.max_cuts.value(), dlg.steps.value(),
                    dlg.line_search.isChecked()) == (33, 6, 12, False)
            assert dlg.by_steps.isChecked() and dlg.mode() == "equal"
            assert dlg.changes() == {}
            dlg._accept()
            assert dlg.result() == 1 and o.steps() == 0 and o.solver == m.solver
            changes = (
                (lambda d: d.tolerance.setText("1e-5"), {"tolerance": 1e-5}),
                (lambda d: d.max_iterations.setValue(40), {"max_iterations": 40}),
                (lambda d: d.max_cuts.setValue(9), {"max_cuts": 9}),
                (lambda d: d.line_search.setChecked(True), {"line_search": True}),
                (lambda d: d.steps.setValue(7), {"steps": 7}),
            )
            for k, (change, want) in enumerate(changes):
                dlg = o.w.solver_settings_dialog()
                change(dlg)
                assert dlg.changes() == want
                dlg._accept()
                assert dlg.result() == 1, dlg.error.text()
                assert o.steps() == k + 1
                name, value = next(iter(want.items()))
                assert getattr(o.solver, name) == value
            # the tolerance, not touched, went back as it was every time
            o.w.act_undo()
            o.w.act_undo()
            o.w.act_undo()
            o.w.act_undo()
            assert o.solver.tolerance == 1e-5
            o.w.act_undo()
            assert o.solver == m.solver and o.solver.tolerance == 1.2345678901234e-6

    def test_the_three_ways_of_stepping(self):
        with _Open(_tunnel()) as o:
            dlg = o.w.solver_settings_dialog()
            assert dlg.steps.isEnabled() and not dlg.factors.isEnabled()
            assert not dlg.automatic_box.isEnabled()
            dlg.by_factors.setChecked(True)
            assert dlg.factors.isEnabled() and not dlg.steps.isEnabled()
            dlg.factors.setText("0.25  0.5 1")
            assert dlg.changes() == {"factors": [0.25, 0.5, 1.0]}
            dlg._accept()
            assert (o.solver.mode, o.solver.factors) == ("factors", (0.25, 0.5, 1.0))
            dlg = o.w.solver_settings_dialog()
            assert dlg.by_factors.isChecked() and dlg.factors.text() == "0.25 0.5 1.0"
            assert dlg.changes() == {}
            dlg.by_automatic.setChecked(True)
            assert dlg.automatic_box.isEnabled() and not dlg.factors.isEnabled()
            for box, value in zip((dlg.desired, dlg.first, dlg.largest, dlg.smallest), AUTOMATIC):
                box.setValue(value)
            assert dlg.changes() == {"automatic": {"desired_iterations": 3.0, "first": 0.05,
                                                   "largest": 0.25, "smallest": 0.01}}
            dlg._accept()
            assert (o.solver.mode, o.solver.automatic, o.solver.factors) == ("automatic",
                                                                            AUTOMATIC, None)
            dlg = o.w.solver_settings_dialog()
            assert dlg.by_automatic.isChecked() and dlg.changes() == {}
            assert (dlg.desired.value(), dlg.first.value()) == (3.0, 0.05)
            dlg.by_steps.setChecked(True)
            assert dlg.changes() == {"steps": 20}
            dlg._accept()
            assert (o.solver.mode, o.solver.steps, o.solver.automatic) == ("equal", 20, None)
            assert o.steps() == 3

    def test_no_default_for_what_has_none(self):
        with _Open(_tunnel()) as o:
            dlg = o.w.solver_settings_dialog()
            assert dlg.factors.text() == "" and dlg.factors.placeholderText() == "(to be given)"
            assert [box.text() for box in (dlg.desired, dlg.first, dlg.largest, dlg.smallest)] \
                == ["(to be given)"] * 3 + ["(none)"]
            dlg.by_factors.setChecked(True)
            dlg._accept()
            assert dlg.result() == 0 and "still to be given" in dlg.error.text()
            dlg.by_automatic.setChecked(True)
            dlg.desired.setValue(3.0)
            dlg.first.setValue(0.1)
            dlg._accept()
            assert dlg.result() == 0 and "needs its desired iterations" in dlg.error.text()
            dlg.largest.setValue(0.5)                    # the smallest may be none
            dlg._accept()
            assert dlg.result() == 1 and o.solver.automatic == (3.0, 0.1, 0.5, 0.0)

    def test_a_refusal_is_said_and_the_dialog_stays(self):
        with _Open(_tunnel()) as o:
            before = o.solver
            for write, said in ((lambda d: d.tolerance.setText("small"), "must be a number"),
                                (lambda d: d.tolerance.setText("1,5e-7"), "must be a number"),
                                (lambda d: d.tolerance.setText("0"), "tolerance > 0"),
                                (lambda d: (d.by_factors.setChecked(True),
                                            d.factors.setText("0.5 0.4 1")), "must increase"),
                                (lambda d: (d.by_factors.setChecked(True),
                                            d.factors.setText("0.5; 1")), "numbers with spaces"),
                                (lambda d: (d.by_automatic.setChecked(True),
                                            d.desired.setValue(3.0), d.first.setValue(0.5),
                                            d.largest.setValue(0.25)), "first <= largest")):
                dlg = o.w.solver_settings_dialog()
                write(dlg)
                dlg._accept()
                assert dlg.result() == 0 and said in dlg.error.text(), (said, dlg.error.text())
            assert o.solver == before and o.steps() == 0

    def test_the_defaults_in_view_and_written_by_a_button(self):
        d = md.SolverSettings()
        m = _models.replace(_tunnel(), solver=md.SolverSettings(
            tolerance=1e-4, max_iterations=9, max_cuts=1, steps=3, automatic=AUTOMATIC,
            line_search=False))
        with _Open(m) as o:
            dlg = o.w.solver_settings_dialog()
            note = dlg.defaults_note.text()
            for value in (shown(d.tolerance), f"{d.max_iterations} iterations",
                          f"{d.steps} equal steps", f"{d.max_cuts} cuts", "line search on"):
                assert value in note, (value, note)
            assert "elastic" in dlg.elastic_note.text() and not dlg.elastic_note.isHidden()
            dlg.defaults_button.click()
            assert o.solver == m.solver                  # written in the dialog, not applied
            assert (dlg.tolerance.text(), dlg.by_steps.isChecked(), dlg.steps.value()) == \
                (shown(d.tolerance), True, d.steps)
            dlg._accept()
            assert dlg.result() == 1 and o.solver == d and o.steps() == 1


class TestTheAction:
    def test_in_its_menu_in_spanish_reaching_its_operation(self):
        assert inventory.MAPPED["solver_settings"] == "analysis_configure"
        entries = menus.MENUS["Analysis"]
        assert entries.index("solver_settings") == entries.index("project_settings") + 1
        w = MainWindow()
        try:
            act = w.actions_by_key["solver_settings"]
            assert act in w._menus["Analysis"].actions() and act.text() == "Calculation Settings..."
            assert not act.isEnabled() and "File > New" in act.statusTip()     # no model yet
            w.act_new()
            assert act.isEnabled()
        finally:
            w.confirm_discard = lambda: True
            w.close()
        try:
            ui_i18n.set_language("es")
            w = MainWindow()
            w.act_new()
            assert w.actions_by_key["solver_settings"].text() == "Ajustes del cálculo..."
            dlg = w.solver_settings_dialog()
            assert dlg.windowTitle() == "Ajustes del cálculo"
            assert "Valores por defecto del programa" in dlg.defaults_note.text()
            assert dlg.by_steps.text() == "Escalones iguales"
            dlg.tolerance.setText("1e-5")
            dlg._accept()
            assert w.actions_by_key["undo"].text() == "Deshacer: Ajustes del cálculo"
        finally:
            ui_i18n.set_language("en")
            w.confirm_discard = lambda: True
            w.close()


class TestWithTheResults:
    def test_what_the_dialog_sets_goes_with_them(self):
        with _Open(_results.excavated_tunnel(3)) as o:
            dlg = o.w.solver_settings_dialog()
            dlg.tolerance.setText("1e-5")
            dlg._accept()
            o.w.act_save()
            assert o.w.compute() is None
            win = o.w.compute_window
            win.wait()
            opened = calc.open_results(o.path, o.w.session.model)
            assert opened.status == calc.VALID
            kept = {what: (value, why) for what, value, why in opened.results.deciding}
            assert kept["solver: tolerance"] == (1e-5, "set by the user")
            assert opened.results.stage_info(1)["tolerance"] == 1e-5
            # the iterations of the stage that is solved (the second: the others change
            # nothing), all of them, read while it ran or at its end
            log = win.log_text().splitlines()
            its = [line for line in log if "iteration" in line and "step" in line
                   and "residual" in line]
            assert len(its) == 2 and its[0].startswith("    step 1, iteration 0: residual ")
            assert its[1].startswith("    step 1, iteration 1: residual ")
            before = log.index(its[0])
            assert log[before - 1] == "Stage 2 (Stage 2) of 3: solving..."
            assert sum("Stage 2 (Stage 2) solved" in line for line in log) == 1
            # a window that read nothing while it ran has them too, from the job's result
            from ogr_fem2d.gui.compute_window import ComputeWindow
            late = ComputeWindow(o.w.session)
            late._stages[win.followed] = [(s.id, s.name) for s in o.m.stages]
            late.followed = win.followed
            late.poll()
            assert [line for line in late.log_text().splitlines() if "iteration" in line] == its
            assert late.summary_text() == win.summary_text()
            late.close()
            # and the interpretation says how the stage shown was solved (D11)
            o.w.interpret()
            inter = o.w.interpret_window
            inter.stage_tabs.setCurrentIndex(1)
            said = dict(dict(inter.decided_parts())["The results"])
            assert said["Solution of the stage"] == (
                "increments: 1; cut: 0; most iterations in one increment: 1; tolerance: 1e-05")
            inter.stage_tabs.setCurrentIndex(0)                 # it changes nothing: not solved
            assert "Solution of the stage" not in dict(dict(inter.decided_parts())["The results"])


def _iteration(done, seen, recent, **more):
    out = {"event": calc.ITERATION, "done": done, "total": 3, "increment": 3, "increments": 20,
           "load_from": 0.1, "load_to": 0.15, "iteration": 2, "max_iterations": 50,
           "residual": 1.234e-5, "cuts": 0, "seen": seen, "recent": recent}
    out.update(more)
    return out


class TestTheCalculationWindow:
    def _followed(self, o):
        win = o.w.compute_window
        win._stages["j"] = [(s.id, s.name) for s in o.m.stages]
        win.followed = "j"
        return win

    def test_it_says_where_a_stage_is(self):
        with _Open(_results.excavated_tunnel(3)) as o:
            win = self._followed(o)
            win._heard("j", _iteration(0, 1, [[0, 3, 2, 1.234e-5]]))
            win._show_followed()
            assert win.stage_label.text() == "Stage 1 (Stage 1) of 3: solving..."
            assert win.step_label.text() == ("Step 3 of 20, load 0.1 to 0.15 of the stage's; "
                                             "iteration 2 of 50; residual 1.234e-05; cuts: 0")
            win._heard("j", _iteration(0, 2, [[0, 5, 1, 0.5]], increment=5, increments=0, cuts=2,
                                       iteration=1, residual=0.5))
            win._show_followed()
            assert win.step_label.text() == ("Step 5 (automatic steps), load 0.1 to 0.15 of "
                                             "the stage's; iteration 1 of 50; residual 5.000e-01; cuts: 2")
            assert win.bar.value() == 150 and win.bar.maximum() == 3000   # 0.15 of one of 3

    def test_every_iteration_in_the_log_once_and_in_order(self):
        with _Open(_results.excavated_tunnel(3)) as o:
            win = self._followed(o)
            a, b, c, d = [0, 1, 0, 1.0], [0, 1, 1, 1e-3], [0, 1, 2, 1e-9], [1, 1, 0, 1.0]
            win._heard("j", _iteration(0, 2, [a, b]))
            win._heard("j", _iteration(0, 2, [a, b]))                  # read twice: nothing new
            win._heard("j", _iteration(0, 3, [a, b, c]))
            win._heard("j", {"event": calc.DONE, "done": 1, "total": 3, "solved": True,
                             "step": 1, "iteration": 2, "seen": 3, "recent": [a, b, c]})
            win._heard("j", _iteration(1, 4, [a, b, c, d]))
            assert win.log_text("j").splitlines() == [
                "Stage 1 (Stage 1) of 3: solving...",
                "    step 1, iteration 0: residual 1.000e+00",
                "    step 1, iteration 1: residual 1.000e-03",
                "    step 1, iteration 2: residual 1.000e-09",
                "Stage 1 (Stage 1) solved: 1 steps, last iteration 2.",
                "Stage 2 (Stage 2) of 3: solving...",
                "    step 1, iteration 0: residual 1.000e+00"]
            # a reading that comes after more iterations than the progress carries
            e, f = [1, 9, 3, 1e-4], [1, 9, 4, 1e-8]
            win._heard("j", _iteration(1, 14, [e, f]))
            assert win.log_text("j").splitlines()[7:] == [
                "(8 iterations between two readings are not in this log: the results keep "
                "them all.)",
                "    step 9, iteration 3: residual 1.000e-04",
                "    step 9, iteration 4: residual 1.000e-08"]
            win._show_followed()
            assert win.log.toPlainText() == win.log_text("j")
            win._heard("j", _iteration(1, 15, [f, [1, 10, 0, 0.05]]))
            win._show_followed()
            assert win.log.toPlainText() == win.log_text("j")           # only the new line added
            assert win.log.toPlainText().splitlines()[-1] == "    step 10, iteration 0: residual 5.000e-02"

    def test_it_does_not_stand_still_with_thousands_of_iterations(self):
        """What is measured is a reading of a window that has painted before:
        it shows another calculation first, text and all. In the CI of
        cb0424b and of 5786d4d (2026-11-29) one reading of the 300 took 0.26
        to 0.28 s on Windows and on macOS, against 2 ms a reading here; the
        second time the failure said which: the first, which had in it the
        first painting of the window (here 6 to 9 ms of that reading's 7 to
        10 are its painting, and 2 to 3 once the window has painted before).
        Four collections of the garbage, the longest of 0.1 ms: a first
        guess, that it was a full collection over the suite's heap, was
        wrong. A failure says which reading it was and what of it was the
        hearing, the showing and the painting, how many collections there
        were while it was measured, and the longest."""
        with _Open(_results.excavated_tunnel(3)) as o:
            win = self._followed(o)
            win.show()
            whole, write = [], win.log.setPlainText
            win.log.setPlainText = lambda text: (whole.append(len(text)), write(text))
            collections, began = [], [0.0]

            def collected(phase, _info):
                if phase == "start":
                    began[0] = time.perf_counter()
                else:
                    collections.append(time.perf_counter() - began[0])

            # the window's first painting is not a reading: another calculation, shown first
            win._stages["before"] = win._stages["j"]
            win.followed = "before"
            win._heard("before", _iteration(0, 3, [[0, 1, k, 0.1] for k in range(3)]))
            win._show_followed()
            APP.processEvents()
            win.followed = "j"
            whole.clear()
            longest, at, parts, seen = 0.0, -1, (), 0
            gc.callbacks.append(collected)
            try:
                for reading in range(300):
                    recent = [[0, 1 + (seen + k) // 5, (seen + k) % 5, 10.0 ** -((seen + k) % 5)]
                              for k in range(200)]
                    seen += 200
                    t0 = time.perf_counter()
                    win._heard("j", _iteration(0, seen, recent))
                    t1 = time.perf_counter()
                    win._show_followed()
                    t2 = time.perf_counter()
                    APP.processEvents()
                    took = time.perf_counter() - t0
                    if took > longest:
                        longest, at, parts = took, reading, (t1 - t0, t2 - t1, t0 + took - t2)
            finally:
                gc.callbacks.remove(collected)
            assert longest < 0.25, (longest, at, parts, len(collections),
                                    max(collections, default=0.0))
            assert len(win.log_text("j").splitlines()) == 60_001
            assert win.log.document().blockCount() == 60_001
            # the box was written whole once, when this job came to be the one shown; after
            # that only the new lines were added (written whole each time it still kept under
            # 0.25 s here, and would not with a longer calculation)
            assert len(whole) == 1, len(whole)

    def test_a_stage_that_did_not_converge_says_how_far_it_got(self):
        with _Open(_results.excavated_tunnel(3)) as o:
            win = self._followed(o)
            s = {"status": store.INCOMPLETE, "stages": 1, "results": "m.h5", "stopped_at": 1,
                 "reason": "stage '2': NotConvergedError: step 17 did not converge",
                 "reached": 0.490625, "smallest": 0.003125}
            said = win._summary_done("j", s)
            assert said.startswith("Incomplete: stage 2 (Stage 2) could not be solved; the stage "
                                   "before it is written in m.h5. The engine says: "
                                   "NotConvergedError: step 17 did not converge")
            assert said.endswith("It reached 0.4906 of the stage's load; the smallest increment "
                                 "tried was 0.003125 of it.")
            other = win._summary_done("j", dict(s, reached=None, smallest=None))
            assert "It reached" not in other and other.endswith("did not converge")

    def test_and_so_does_the_interpretation(self):
        """Results stopped by a stage that did not converge: written here as
        the calculation writes them (the model of the program cannot yield
        until spec 008)."""
        m = _results.excavated_tunnel(3)
        with _Open(m) as o:
            from ogr_fem2d.engine.reference import solver
            done = _results.calculated(m, o.dir.name)
            tried = (solver.Increment(0.0, 0.5, solver.CONVERGED, "", 4, 0),
                     solver.Increment(0.5, 1.0, solver.CUT, "step 2 did not converge", 50, 0),
                     solver.Increment(0.5, 0.75, solver.FAILED, "step 3 did not converge", 50, 0))
            path = calc.results_path(o.path)
            mesh, strain, first = done.mesh(), done.field(0, "strain"), done.outcome(0)
            header, deciding = done.header, list(done.deciding)
            with store.Writer(path, written_by=header.written_by, core=header.core,
                              engine_variant=header.engine_variant,
                              model_fingerprint=header.model_fingerprint, analysis=m.analysis,
                              mesh=mesh, deciding=deciding) as w:
                w.add_stage("1", "Stage 1", first, strain)
                w.add_failed(0.5, 0.25, tried, [(1, 0, 0.5), (1, 1, 1e-9)])
                w.finish(store.INCOMPLETE, 1, "stage '2': NotConvergedError: step 3")
            o.w.interpret()
            said = dict(dict(o.w.interpret_window.decided_parts())["The results"])
            assert said["State"] == "Incomplete"
            assert said["Stage 2 (Stage 2): not converged"] == (
                "load factor reached: 0.5; smallest increment tried: 0.25; increments "
                "converged: 1; cut: 1")
