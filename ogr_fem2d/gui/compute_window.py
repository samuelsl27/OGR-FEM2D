# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The calculation's window (spec 006, T30; RF-9 to RF-11, RF-18; D9; the
guide, §4, §5 and §14).

A window beside the model, not in front of it: the calculation runs in a
child process (``analysis_run``), so the model window goes on while it
runs, and this one follows it by asking ``job_get`` every
``POLL_MS``. It shows:

* **the queue**: every job of the workspace (``job_list``), newest last,
  with its model, its kind, its state and its time; the one chosen is the
  one followed below. The core runs one job at a time: a second
  calculation while one runs is refused with its reason (``Busy``);
* **the progress**: the stage (of how many, with its name) and, while it
  is being solved, the step, its load factors, the iteration of how many
  allowed, the residual and the cuts (spec 007, D10); of a stage solved,
  its steps and its last iteration (D9: in elasticity, one step of one
  iteration);
* **Cancel**, which stops it at its next iteration within the grace (spec
  007, D10: the stages solved before are written, and the results say
  ``cancelled``), or by killing its process tree. The cancel waits for the
  grace off the window's thread, so the window does not stand still;
* **the log**: each stage as it starts and as it ends, and every iteration
  with its residual (spec 007, D10), kept for every job of the session
  (RF-11). The progress is read, not heard: it carries the last
  iterations the job heard and how many it heard in all, so those between
  two readings are written too; a stage that started and ended between two
  readings is written with what is known of it (solved), never left out;
* **the summary** at the end (guide §5): what was solved and where it was
  written; of a stage that could not be solved, which stage, by its name,
  what the engine said (RF-11) and, when it did not converge, the load
  factor it reached (spec 007, D2); of a cancel, what stayed.

Every text of the window is said through ``tr()``; the engine's own words
in a failure are quoted as they are.

Author: Samuel Sáez López
"""
from __future__ import annotations

import threading
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel,
                               QPlainTextEdit, QProgressBar, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from ogr_ui.i18n import tr

from .. import api
from ..results import calculate as calc
from ..results import store
from . import units
from .problems import problem_text

#: how often a running job is asked where it is (ms)
POLL_MS = 100

FINAL = ("done", "failed", "cancelled", "crashed")

#: a job's kind and state, as the queue says them
KIND_TEXT = {"analysis": "Calculation", "mesh": "Meshing"}
STATE_TEXT = {"queued": "Queued", "running": "Running", "done": "Done", "failed": "Failed",
              "cancelled": "Cancelled", "crashed": "Crashed"}

#: the states of a sample of the probabilistic analysis (spec 027, D6)
SAMPLE_TEXT = {"complete": "complete", "incomplete": "a stage did not converge",
               "invalid": "a value the program does not take"}

COLUMNS = ("Model", "Kind", "State", "Time (s)")


#: the parts of a stage the bar tells apart
PARTS = 1000


def stage_clock(m) -> tuple:
    """(start, end), in seconds, of each stage of ``m`` that runs in time, a
    consolidation or a dynamic one; None of the others."""
    from ..model import dynamic
    moving = dynamic.stage_times(m)
    out, before = [], 0.0
    for k, s in enumerate(m.stages):
        if s.dynamic:
            start, length = moving[k]
            out.append((start, start + length))
        else:
            out.append((before, s.time) if s.consolidation and s.time is not None else None)
        before = before if s.time is None else s.time
    return tuple(out)


class ComputeWindow(QDialog):
    """The queue, the progress, Cancel, the log and the summary."""

    #: (job_id, final state) when a job this window follows ends
    job_ended = Signal(str, str)
    #: the results of the followed job asked for (guide §5: a button to go to them)
    results_wanted = Signal()

    def __init__(self, session, parent=None):
        super().__init__(parent)
        self.session = session
        self.setWindowTitle(tr("Calculation"))
        self.setModal(False)
        self.followed: Optional[str] = None
        #: job -> the stages of the model it calculates: [(id, name)]
        self._stages: dict[str, list] = {}
        #: job -> its log lines; how many stages it logged as done; the
        #: stages it logged as started; its last progress
        self._log: dict[str, list] = {}
        self._logged_done: dict[str, int] = {}
        self._started: dict[str, set] = {}
        self._progress: dict[str, dict] = {}
        #: job -> how many of its iterations are in the log
        self._seen: dict[str, int] = {}
        #: the jobs whose strength reduction began in the log, and how many of its trials are
        #: in it (spec 009, T17)
        self._ssr_begun: set = set()
        self._ssr_logged: dict[str, int] = {}
        #: the samples of the probabilistic analysis logged, by job (spec 027)
        self._samples_begun: set = set()
        self._samples_logged: dict[str, int] = {}
        #: the job whose log is shown, and how many of its lines
        self._shown_log: tuple = (None, 0)
        #: job -> its final status, its summary text, whether its cancel killed it
        self._ended: dict[str, dict] = {}
        self._summary: dict[str, str] = {}
        self._killed: dict[str, bool] = {}
        self._cancelling: set = set()
        self._rows: list[str] = []
        #: job -> the name its model had when it was started (spec 040, D21)
        self._names: dict[str, str] = {}
        #: job -> of each stage that runs in time, its (start, end), and the unit shown:
        #: (units in one second, its label)
        self._clock: dict[str, tuple] = {}

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("Queue")))
        self.queue = QTableWidget(0, len(COLUMNS))
        self.queue.setHorizontalHeaderLabels([tr(c) for c in COLUMNS])
        self.queue.verticalHeader().hide()
        self.queue.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.queue.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.queue.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.queue.setMaximumHeight(120)
        self.queue.itemSelectionChanged.connect(self._chosen)
        lay.addWidget(self.queue)

        self.stage_label = QLabel()
        self.bar = QProgressBar()
        self.step_label = QLabel()
        lay.addWidget(self.stage_label)
        lay.addWidget(self.bar)
        lay.addWidget(self.step_label)

        lay.addWidget(QLabel(tr("Log")))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        lay.addWidget(self.log, 1)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.summary)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.btn_cancel = QPushButton(tr("Cancel the Calculation"))
        self.btn_cancel.clicked.connect(self.cancel)
        self.btn_close = QPushButton(tr("Close"))
        self.btn_close.setToolTip(tr("Closes this window; a calculation goes on: "
                                     "Window > Calculation shows it again."))
        self.btn_close.clicked.connect(self.hide)
        self.btn_results = QPushButton(tr("Interpret"))
        self.btn_results.setToolTip(tr("Shows the results: Analysis > Interpret."))
        self.btn_results.clicked.connect(self.results_wanted.emit)
        buttons.addWidget(self.btn_results)
        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_close)
        lay.addLayout(buttons)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.resize(560, 480)
        self._show_followed()

    # ------------------------------------------------------------ following
    def follow(self, job_id: str, model=None, warnings=()) -> None:
        """Follow a job just started (of ``model``: its stages' names), and
        say its ``warnings``, those of ``analysis_run`` (spec 039, D14)."""
        m = model if model is not None else self.session.model
        if m is not None:
            self._stages[job_id] = [(s.id, s.name) for s in m.stages]
            self._clock[job_id] = (stage_clock(m), units.time_to_user(m, 1.0),
                                   units.time_label(m))
        self.followed = job_id
        n = len(self._stages.get(job_id, ()))
        self._say(job_id, tr("Calculation started (1 stage).") if n == 1 else
                  tr("Calculation started (%d stages).") % n)
        for w in warnings:
            self._say(job_id, tr("Warning: %s") % problem_text(w))
        self.poll()
        if job_id not in self._ended:
            self.timer.start(POLL_MS)

    def running(self) -> list[str]:
        """The jobs of the workspace not yet ended."""
        return [j["job_id"] for j in api.call(self.session.ws, "job_list")["jobs"]
                if j["state"] not in FINAL]

    def poll(self) -> None:
        """Ask every job not ended where it is; follow the followed one."""
        jobs = api.call(self.session.ws, "job_list")["jobs"]
        going = False
        for j in jobs:
            jid = j["job_id"]
            if j["state"] not in FINAL:
                going = True
            if jid not in self._stages or jid in self._ended:
                continue                        # not followed here, or said already
            st = api.call(self.session.ws, "job_get", job_id=jid)
            if st["state"] in FINAL and self._answer_awaited(jid, st):
                going = True                    # its end is said with the cancel's answer
            elif st["state"] in FINAL:
                self._end(jid, st)
            elif st.get("progress"):
                self._heard(jid, st["progress"])
        self._fill_queue(api.call(self.session.ws, "job_list")["jobs"])
        self._show_followed()
        if not going:
            self.timer.stop()

    def wait(self, every_ms: int = POLL_MS) -> None:
        """Until no job is going on, with the window going on (for a test,
        and for closing)."""
        from PySide6.QtCore import QEventLoop
        loop = QEventLoop()
        timer = QTimer()

        def going() -> bool:
            return bool(self.running()) or any(j not in self._ended for j in self._cancelling)

        def ask():
            self.poll()
            if not going():
                loop.quit()
        timer.timeout.connect(ask)
        timer.start(every_ms)
        ask()
        if going():
            loop.exec()
        timer.stop()
        # a job may end between poll() and running(): one reading more says its end
        # (the CI of 2026-11-27, macOS: the summary was still empty)
        self.poll()

    def _answer_awaited(self, job: str, st: dict) -> bool:
        """A job cancelled from here whose ``job_cancel`` has not answered
        yet: whether its process was stopped is in that answer, and the
        summary says it (the CI of 2026-11-27, macOS: the job ended before
        the answer, and the summary said only "Cancelled.")."""
        return st["state"] == "cancelled" and job in self._cancelling and job not in self._killed

    # ------------------------------------------------------------ cancelling
    def cancel(self) -> None:
        """Cancel the followed job (D9: the grace between stages, then the
        process tree), waiting for the grace off the window's thread."""
        job = self.followed
        if job is None or job in self._ended or job in self._cancelling:
            return
        self._cancelling.add(job)
        self._say(job, tr("Cancelling: the calculation stops at its next iteration, or its "
                          "process is stopped."))
        ws = self.session.ws

        def stop():
            try:
                st = api.call(ws, "job_cancel", job_id=job)
                self._killed[job] = bool(st.get("killed"))
            except Exception as err:            # noqa: BLE001 - said in the log
                self._killed[job] = False
                self._log.setdefault(job, []).append(str(err))
        threading.Thread(target=stop, daemon=True).start()
        self._show_followed()
        self.timer.start(POLL_MS)

    def stop_all(self) -> None:
        """Stop every job at once (the program is closing: it asked first)."""
        for jid in self.running():
            st = api.call(self.session.ws, "job_cancel", job_id=jid, grace_s=0.0)
            self._killed[jid] = bool(st.get("killed"))
        self.poll()

    # ------------------------------------------------------------ hearing
    def stage_name(self, job: str, k: int) -> str:
        stages = self._stages.get(job, [])
        if 0 <= k < len(stages):
            sid, name = stages[k]
            return f"{k + 1} ({name})" if name else f"{k + 1} ({sid})"
        return str(k + 1)

    def _say(self, job: str, line: str) -> None:
        self._log.setdefault(job, []).append(line)

    def _done_up_to(self, job: str, done: int, detail: Optional[dict] = None) -> None:
        """Log every stage done up to ``done`` not yet logged; the last with
        its steps and iteration when they are known."""
        for k in range(self._logged_done.get(job, 0), done):
            if detail is not None and k == done - 1:
                if detail.get("solved"):
                    self._say(job, tr("Stage %s solved: %d steps, last iteration %d.") % (
                        self.stage_name(job, k), detail.get("step", 0),
                        detail.get("iteration", 0)))
                else:
                    self._say(job, tr("Stage %s: nothing changes in it, nothing to solve.")
                              % self.stage_name(job, k))
            else:
                self._say(job, tr("Stage %s solved.") % self.stage_name(job, k))
        self._logged_done[job] = max(done, self._logged_done.get(job, 0))

    def _begin(self, job: str, k: int, total: int) -> None:
        """Log that stage ``k`` is being solved, once, after those before it."""
        self._done_up_to(job, k)
        if k not in self._started.setdefault(job, set()):
            self._started[job].add(k)
            self._say(job, tr("Stage %s of %d: solving...") % (self.stage_name(job, k), total))

    def _iterations(self, job: str, prog: dict) -> None:
        """Log the iterations heard since the last reading (spec 007, D10):
        the progress carries the last ones (``recent``: stage, step,
        iteration, residual) and how many were heard in all (``seen``).
        Those that fell out between two readings are counted, not made up."""
        seen = int(prog.get("seen", 0))
        new = seen - self._seen.get(job, 0)
        if new <= 0:
            return
        recent = prog.get("recent") or []
        total = int(prog.get("total") or len(self._stages.get(job, ())))
        if new > len(recent):
            self._say(job, tr("(%d iterations between two readings are not in this log: the "
                              "results keep them all.)") % (new - len(recent)))
        for stage, step, iteration, residual in recent[-new:]:
            self._begin(job, int(stage), total)
            self._say(job, tr("    step %d, iteration %d: residual %.3e")
                      % (step, iteration, residual))
        self._seen[job] = seen

    def _trials(self, job: str, prog: dict) -> None:
        """Log the trials of the strength reduction heard since the last
        reading (spec 009, T17): the progress carries every one (``ssr``:
        factor, converged), so none falls out between two readings."""
        heard = prog.get("ssr") or []
        if prog.get("event") == calc.SSR_STARTED or heard:
            if job not in self._ssr_begun:
                self._ssr_begun.add(job)
                total = int(prog.get("total") or len(self._stages.get(job, ())))
                self._done_up_to(job, total)
                self._say(job, tr("Strength reduction on stage %s: searching the factor...")
                          % (prog.get("stage_name") or prog.get("stage", "")))
                if prog.get("ssr_stage_solved") is False:
                    # spec 040, D10: what its trials are when the stage did not converge
                    self._say(job, tr("    The stage did not converge with its whole strength (F = "
                                      "1): these trials say whether it does with a factor below "
                                      "1."))
        logged, stops = self._ssr_logged.get(job, 0), prog.get("ssr_stops") or []
        for k, (factor, converged) in enumerate(heard[logged:], logged + 1):
            self._say(job, tr("    trial %d: F = %.6g converges") % (k, factor) if converged
                      else tr("    trial %d: F = %.6g does not converge") % (k, factor)
                      + self.stop_text(stops[k - 1] if k <= len(stops) else None))
        self._ssr_logged[job] = max(logged, len(heard))

    #: why a trial stopped, as the engine says it (``strength_reduction.CAUSES``)
    STOPS = {"iterations": "the iterations ran out",
             "point": "a point could not be updated",
             "tangent": "the tangent is singular",
             "line_search": "the line search failed",
             "regularized": "the regularized path failed"}

    def stop_text(self, stop: Optional[dict]) -> str:
        """Why and where a trial that did not converge stopped (spec 040,
        D10), in the units shown; nothing when it is not known."""
        if not stop or not stop.get("cause"):
            return ""
        text = f": {tr(self.STOPS.get(stop['cause'], stop['cause']))}"
        if stop.get("place"):
            m = self.session.model
            x, y = units.to_user(m, stop["place"])
            text += " " + tr("at (%.5g, %.5g) %s") % (x, y, units.length_label(m))
        return text + (f", {stop['material']}" if stop.get("material") else "")

    def _samples(self, job: str, prog: dict) -> None:
        """Log the samples of the probabilistic analysis heard since the
        last reading (spec 027, D18): the progress carries every one
        (``samples``: number, state)."""
        heard = prog.get("samples") if isinstance(prog.get("samples"), list) else []
        if prog.get("event") == calc.STATISTICS_STARTED or heard:
            if job not in self._samples_begun:
                self._samples_begun.add(job)
                n = int(prog.get("samples_total") or prog.get("total") or 0)
                base = prog.get("seconds")
                self._say(job, tr("Probabilistic analysis: %d calculations after the base.") % n
                          + ("" if base is None else " " + tr(
                              "The base took %.1f s: about %.0f s in one process.")
                              % (base, base * n)))
        logged = self._samples_logged.get(job, 0)
        for number, status in heard[logged:]:
            self._say(job, tr("    sample %d: %s") % (number, tr(SAMPLE_TEXT.get(status, status))))
        self._samples_logged[job] = max(logged, len(heard))

    def _heard(self, job: str, prog: dict) -> None:
        self._progress[job] = prog
        event, done = prog.get("event"), int(prog.get("done", 0))
        self._iterations(job, prog)
        self._trials(job, prog)
        self._samples(job, prog)
        if event == calc.DONE:
            self._done_up_to(job, done, prog)
        elif event in (calc.STARTED, calc.ITERATION):
            self._begin(job, done, int(prog.get("total", 0)))

    def _end(self, job: str, st: dict) -> None:
        self._ended[job] = st
        state, s = st["state"], st.get("summary") or {}
        if state == "done":
            written = int(s.get("stages", 0))
            heard = self._heard_in_all(job)
            self._iterations(job, heard)
            self._done_up_to(job, written)
            self._trials(job, heard)
            self._samples(job, heard)
            text = self._summary_done(job, s)
        elif state == "cancelled":
            killed = self._killed.get(job)
            text = (tr("Cancelled: its process was stopped during a stage, and the results "
                       "before it stay as they were.") if killed else
                    tr("Cancelled: the stages solved before are written, and the results say "
                       "they are cancelled.") if killed is False else
                    tr("Cancelled."))
        elif state == "failed":
            text = tr("The calculation failed: %s") % (st.get("error") or "")
        else:
            text = tr("The calculation's process ended without saying why: %s") % (
                st.get("error") or st.get("log_tail") or "")
            if st.get("log_tail"):
                self._say(job, st["log_tail"])
        self._summary[job] = text
        self._say(job, text)
        self._cancelling.discard(job)
        self.job_ended.emit(job, state)

    def _heard_in_all(self, job: str) -> dict:
        """What a job that ended heard to its end (its result: the summary
        and the last iterations), for those after the last reading."""
        try:
            got = self.session.ws.jobs.get(job).load_results()
        except Exception:                       # noqa: BLE001 - a job with no result kept
            return {}
        return got if isinstance(got, dict) else {}

    def _summary_done(self, job: str, s: dict) -> str:
        status, written = s.get("status"), int(s.get("stages", 0))
        where = s.get("results", "")
        if status == store.COMPLETE:
            if written == 1:                    # the singular, whole (a count is not pasted on)
                text = tr("Complete: the stage is solved, written in %s.") % where
            else:
                text = tr("Complete: the %d stages are solved, written in %s.") % (written, where)
            return text + self._ssr_summary(s) + self._statistics_summary(s)
        if status == store.INCOMPLETE:
            stopped = s.get("stopped_at")
            reason = str(s.get("reason", ""))
            engine = reason.split(": ", 1)[1] if reason.startswith("stage ") and ": " in reason \
                else reason
            name = self.stage_name(job, int(stopped or 0))
            # of a stage that did not converge: how far it got (spec 007, D2)
            reached = "" if s.get("reached") is None else " " + tr(
                "It reached %.4g of the stage's load; the smallest increment tried was %.4g "
                "of it.") % (s["reached"], s.get("smallest") or 0.0)
            if written == 1:
                return tr("Incomplete: stage %s could not be solved; the stage before it is "
                          "written in %s. The engine says: %s") % (name, where, engine) + reached
            return tr("Incomplete: stage %s could not be solved; the %d stages before it are "
                      "written in %s. The engine says: %s") % (name, written, where,
                                                               engine) + reached
        return tr("Cancelled: the stages solved before are written, and the results say they "
                  "are cancelled.")

    @staticmethod
    def _statistics_summary(s: dict) -> str:
        """The probabilistic analysis of a calculation done (spec 027)."""
        if s.get("statistics_status") == store.COMPLETE:
            return " " + tr("Probabilistic analysis: done (Interpret > Statistics).")
        if s.get("statistics_reason"):
            return " " + tr("Probabilistic analysis: %s") % s["statistics_reason"]
        return ""

    @staticmethod
    def _ssr_summary(s: dict) -> str:
        """The strength reduction of a calculation done (spec 009, T17)."""
        why = {"found": tr("found"),
               "upper_bound": tr("a lower bound: every trial converged up to the largest factor"),
               "none_converged": tr("no trial converged down to the smallest factor"),
               "trials_exhausted": tr("the trials allowed were used up")}
        reason = s.get("ssr_reason", "")
        if s.get("ssr_status") == store.COMPLETE:
            if s.get("ssr_factor") is None:
                return " " + tr("Strength reduction: no factor (%s).") % why.get(reason, reason)
            # what the factor may owe to something else than the failure
            # (spec 038, D25, D28, D31; rule 12): the report says it whole
            said = {"by_the_cap": tr("Warning: the trial that closes the interval used up the "
                                     "iterations allowed; the factor may be limited by them."),
                    "local": tr("Warning: every trial that does not converge stops at the same "
                                "element; the failure may be local and not a mechanism."),
                    "material_changes": tr("Warning: this stage changes materials; the factor "
                                           "measures that change too."),
                    "fixed_surface": tr("Warning: the surface of the ground is fixed in this "
                                        "stage; the factor is not that of a free surface.")}
            return " ".join([" " + tr("Strength reduction: F = %.4g (%s).") % (
                s["ssr_factor"], why.get(reason, reason))]
                + [said[k] for k in s.get("ssr_warnings", ()) if k in said])
        if reason:
            return " " + tr("Strength reduction not done: an earlier stage did not converge, "
                            "and its trials start from the end of the stage before theirs.")
        return ""

    # ------------------------------------------------------------ showing
    def _fill_queue(self, jobs: list) -> None:
        self._rows = [j["job_id"] for j in jobs]
        self.queue.blockSignals(True)
        self.queue.setRowCount(len(jobs))
        for r, j in enumerate(jobs):
            jid = j["job_id"]
            st = self._ended.get(jid) or {}
            name = self._name(jid, j["project_id"])
            kind = self.session.ws.jobs.get(jid).kind
            cells = (name, tr(KIND_TEXT.get(kind, kind)), tr(STATE_TEXT.get(j["state"], j["state"])),
                     "%.1f" % st["elapsed_s"] if "elapsed_s" in st else "")
            for c, text in enumerate(cells):
                self.queue.setItem(r, c, QTableWidgetItem(text))
            if jid == self.followed:
                self.queue.selectRow(r)
        self.queue.blockSignals(False)

    def _name(self, job: str, project: str) -> str:
        """The name the model of ``job`` had when it was started: one renamed, saved as
        another file or closed since does not rename what was calculated before."""
        if job not in self._names:
            try:
                h = self.session.ws.get(project)
                self._names[job] = h.project.model.summary.title or (
                    h.path.stem if h.path else project)
            except Exception:                   # noqa: BLE001 - a model closed already
                return project
        return self._names[job]

    def _chosen(self) -> None:
        rows = self.queue.selectionModel().selectedRows()
        if rows and rows[0].row() < len(self._rows):
            self.followed = self._rows[rows[0].row()]
            self._show_followed()

    def _show_followed(self) -> None:
        job = self.followed
        ended = job in self._ended
        going = job is not None and not ended
        self.btn_cancel.setEnabled(going and job not in self._cancelling)
        self.btn_cancel.setToolTip("" if going else tr("No calculation is running."))
        st = self._ended.get(job) or {}
        # a job done has its summary, with the stages it wrote
        self.btn_results.setEnabled((st.get("summary") or {}).get("stages", 0) > 0)
        if job is None:
            self.stage_label.setText(tr("No calculation yet: Analysis > Compute."))
            self.bar.setRange(0, 1)
            self.bar.setValue(0)
            self.step_label.setText("")
            self._show_log(None)
            self.summary.setText("")
            return
        prog = self._progress.get(job, {})
        total = int(prog.get("total") or len(self._stages.get(job, ())) or 1)
        done = int(prog.get("done", 0))
        if ended and (self._ended[job].get("summary") or {}).get("stages") is not None:
            done = int(self._ended[job]["summary"]["stages"])
        # the stages done and, of the one being solved, the part of its load or of its time
        self.bar.setRange(0, PARTS * total)
        part = prog.get("load_to", 0.0) if going and prog.get("event") == calc.ITERATION else 0.0
        self.bar.setValue(min(PARTS * done + int(PARTS * min(max(part, 0.0), 1.0)),
                              PARTS * total))
        if going and job in self._cancelling:
            self.stage_label.setText(tr("Cancelling..."))
        elif going and prog.get("event") in (calc.STATISTICS_STARTED, calc.SAMPLE):
            self.stage_label.setText(tr("Probabilistic analysis: %d of %d samples...") % (
                int(prog.get("samples_done") or 0), int(prog.get("samples_total") or 0)))
        elif going and prog.get("event") in (calc.SSR_STARTED, calc.SSR_TRIAL):
            self.stage_label.setText(tr("Strength reduction: trial %d...")
                                     % (len(prog.get("ssr") or []) + 1))
        elif going and prog.get("event") in (calc.STARTED, calc.ITERATION):
            self.stage_label.setText(tr("Stage %s of %d: solving...") % (
                self.stage_name(job, done), total))
        elif going:
            self.stage_label.setText(tr("Preparing the calculation: translating the model..."))
        else:
            self.stage_label.setText(tr(STATE_TEXT.get(self._ended[job]["state"], "")))
        if going and prog.get("event") == calc.SAMPLE:
            self.step_label.setText(tr("Samples that failed so far: %d.") % int(
                prog.get("failed") or 0))
        elif going and prog.get("event") == calc.SSR_TRIAL:
            self.step_label.setText(self.trial_text(prog))
        elif prog.get("event") == calc.DONE and prog.get("solved"):
            self.step_label.setText(tr("Stage %s: %d steps, last iteration %d.") % (
                self.stage_name(job, done - 1), prog.get("step", 0), prog.get("iteration", 0)))
        elif going and prog.get("event") == calc.ITERATION:
            self.step_label.setText(self.iteration_text(job, prog))
        else:
            self.step_label.setText("")
        self._show_log(job)
        self.summary.setText(self._summary.get(job, ""))

    @staticmethod
    def trial_text(prog: dict) -> str:
        """The last trial heard of the strength reduction, and the interval
        the trials so far bracket (spec 009, T17)."""
        said = (tr("Last trial: F = %.6g converges.") if prog.get("converged")
                else tr("Last trial: F = %.6g does not converge.")) % prog.get("factor", 0.0)
        lo, hi = prog.get("lower"), prog.get("upper")
        return said + " " + tr("Interval: [%s, %s].") % (
            "-" if lo is None else "%.6g" % lo, "-" if hi is None else "%.6g" % hi)

    def iteration_text(self, job: str, prog: dict) -> str:
        """Where a stage being solved is (spec 007, D10): the step (of how
        many it will try at least, when it plans them; with the automatic
        size there is no such number), the load factors of the step, or its
        times in a stage that runs in time (spec 040, D21), the iteration of
        how many allowed, the residual and the cuts made."""
        number, planned = prog.get("increment", 0), prog.get("increments") or 0
        step = (tr("Step %d (automatic steps)") % number if not planned else
                tr("Step %d of %d") % (number, planned) if number <= planned else
                tr("Step %d") % number)
        start, end = prog.get("load_from", 0.0), prog.get("load_to", 0.0)
        clock, unit, label = self._clock.get(job, ((), 1.0, "s"))
        k = int(prog.get("done", 0))
        span = clock[k] if k < len(clock) else None
        if span is None:
            where = tr("load %.4g to %.4g of the stage's") % (start, end)
        else:
            a, b = span
            where = tr("time %.5g to %.5g of %.5g %s") % (
                unit * (a + start * (b - a)), unit * (a + end * (b - a)), unit * b, label)
        return tr("%s, %s; iteration %d of %d; residual %.3e; cuts: %d") % (
            step, where, prog.get("iteration", 0), prog.get("max_iterations", 0),
            prog.get("residual", 0.0), prog.get("cuts", 0))

    def _show_log(self, job: Optional[str]) -> None:
        """The log of ``job`` in its box: only its new lines when it is the
        one shown already (a calculation of many iterations has thousands)."""
        lines = self._log.get(job, []) if job is not None else []
        shown_job, shown = self._shown_log
        if shown_job != job or shown > len(lines):
            self.log.setPlainText("\n".join(lines))
        elif shown < len(lines):
            self.log.appendPlainText("\n".join(lines[shown:]))
        self._shown_log = (job, len(lines))

    def log_text(self, job: Optional[str] = None) -> str:
        return "\n".join(self._log.get(job or self.followed, []))

    def summary_text(self, job: Optional[str] = None) -> str:
        return self._summary.get(job or self.followed, "")
