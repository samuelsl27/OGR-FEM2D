# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.27 (spec 009, T13; rule 12) — the strength reduction in the report
(``report/info.py``).

The model: the strip of tests/test_ssr_calculate_v0027.py (Tresca, a
coarse mesh, the search with a tolerance of 0.05), calculated.

Invariants protected:

* **the report of a model with SSR carries it all**: the section of the
  SSR with its stage, the factor and the interval, why the search stopped,
  the counts, the elements reduced and left elastic, and one row per trial
  of the table (converged or not, as the file says); and, in the section
  of what decides the result, the settings, the criterion and the rules
  (``translate.ssr_values``); a model with SSR not yet calculated says so;
  a cancelled SSR says it has no factor;
* **the report of a model without SSR does not change**: no section of the
  SSR, and the sections are those of before;
* every line has its Spanish.

Mutations (v0.0.27, by hand on report/info.py): the section without the
trials; the section for a model without SSR. Each one makes a test fail.
"""
from __future__ import annotations

import tempfile
from dataclasses import replace

import test_ssr_calculate_v0027 as ssr_case
from ogr_fem2d.gui.i18n.es_report import ES
from ogr_fem2d.model import model as md
from ogr_fem2d.model.report_messages import REPORT_MESSAGES
from ogr_fem2d.report import info
from ogr_fem2d.results import calculate as calc
from ogr_fem2d.results import store

SECTIONS = ("summary", "analysis", "field", "boundaries", "materials", "conditions", "mesh",
            "deciding", "results")


def _report(m, **kw):
    with tempfile.TemporaryDirectory() as d:
        path, done = ssr_case._calculated(m, d, **kw)
        opened = calc.open_results(path, m)
        return info.report(m, opened), store.read(calc.results_path(path)).ssr()


def _rows(section) -> dict:
    return {str(label): str(value) for label, value in section.rows}


class TestWithSsr:
    def test_it_carries_it_all(self):
        sections, s = _report(ssr_case._strip())
        assert tuple(x.key for x in sections) == SECTIONS + ("ssr",)
        rows = _rows(sections[-1])
        assert rows["Stage of the SSR"] == "Stage 1"
        lo, hi = s.interval
        assert rows["Critical factor"] == f"F = {s.factor:.6g}, in [{lo:.6g}, {hi:.6g}]"
        assert rows["Why the search stopped"].startswith("found")
        assert rows["Trials"].startswith(f"{len(s.trials)} in the table; {s.computed} computed")
        for t in s.trials:
            said = rows[f"Trial {t.index}: F = {t.factor:.6g}"]
            assert said.startswith("converged" if t.converged else "not converged"), said
        deciding = _rows(sections[SECTIONS.index("deciding")])
        assert any(k.startswith("SSR: what is reduced") for k in deciding)

    def test_not_calculated_and_cancelled(self):
        m = ssr_case._strip()
        sections = info.report(m, None)
        assert _rows(sections[-1]) == {"State": "not calculated: calculate the model"}
        heard = []
        sections, _s = _report(m, progress=heard.append,
                               should_stop=lambda: any(p.event == calc.SSR_TRIAL for p in heard))
        assert _rows(sections[-1])["Why the search stopped"] == (
            "stopped before the end: there is no factor")


class TestWithoutSsr:
    def test_unchanged(self):
        m = replace(ssr_case._strip(), ssr=md.SsrSettings())
        sections, s = _report(m)
        assert s is None and tuple(x.key for x in sections) == SECTIONS
        assert not any("SSR" in str(label) for x in sections for label, _v in x.rows)


class TestInSpanish:
    def test_every_line(self):
        ssr = [x for code, x in REPORT_MESSAGES.items() if code.startswith("fem.report.ssr")
               or code == "fem.report.title.ssr"]
        assert len(ssr) > 15 and [x.english for x in ssr if x.english not in ES] == []
