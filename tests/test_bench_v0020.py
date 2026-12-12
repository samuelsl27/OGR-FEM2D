# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.20 (spec 008, T8 and T12; decision of the owner of 2026-12-04) — the
bench, validacion/banco.py: the validation cases that are measured on their
own mesh outside the suite, because of what they take (case 009, about 20
minutes; case 010, about 45).

Invariants protected:

* **no case leaves the suite quietly**: the cases that say ``"se_corre_en":
  "banco"`` are exactly those the bench runs (its RUNNERS), each says why,
  and each has its domain and its mesh fixed (a case without them is
  refused by name);
* **the bench reads the case**: the settings of the stages, the law of each
  variant and the tolerances are those of esperado.json (a case with other
  settings gives other stages);
* **its verdict follows the numbers** (rule 7): a plateau inside the
  tolerances is met, a load outside the tolerance is not, a curve that is
  still rising is not, and a curve that stopped short is not, whatever it
  reached; the exit code is 1 when a case does not meet;
* **in processes** (``--jobs N``, 2026-12-05): each case in a process of its
  own, N at a time, what each printed whole, and the exit code of the whole;
* **it measures**: on the coarsest mesh of the studies (h0 = 0.5 m), to 4
  delta_e, the cases do NOT meet their tolerances (the studies say so: that
  mesh is at +2.9 % and +10.2 %), and the bench says so;
* **Drucker-Prager matched in plane strain gives the Mohr-Coulomb load**
  (case 009, its second variant; Drucker and Prager 1952, through de Souza
  Neto et al. 2008, Eq. 6.124 and §8.4.3): on that mesh the two loads agree
  within the plateau tolerance of the case, and the outer and the inner
  cones give more (the case's «ajustes»; the match moves the number).
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# validacion/ is not a package: the bench is a script, loaded here by its path
# (and named in sys.modules, where its dataclass looks for its own module)
_spec = importlib.util.spec_from_file_location("validacion_banco", ROOT / "validacion" / "banco.py")
banco = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = banco
_spec.loader.exec_module(banco)

COARSE = (30.0, 30.0, 0.5, 1.5 ** 0.5)       # the first mesh of the studies
CASE_009 = "009-prandtl-zapata-c-phi"
CASE_010 = "010-zapata-circular-cox"
#: the footings with Q8 (spec 021, T15)
BY_Q8 = ("059-prandtl-zapata-tresca-q8", "060-zapata-circular-cox-q8")
#: the footings measured through their model, since v0.0.25 (spec 008, T21;
#: tests/test_cases_013_015_v0025.py)
BY_MODEL = ("013-prandtl-zapata-tresca-malla-general", "014-prandtl-zapata-c-phi-malla-general",
            "015-zapata-circular-malla-general")
#: the cases of the strength reduction in the bench (spec 009, part D): one file per variant
#: (016, 017) or the case's (the slopes)
BY_SSR = ("016-prandtl-presion-tresca-ssr", "017-prandtl-presion-c-phi-ssr",
          "018-talud-arcilla-griffiths-lane-ssr", "019-talud-c-phi-griffiths-lane-ssr",
          "020-acads-1a-ssr", "021-arai-tagyo-ej1-ssr",
          # the slopes with water, since v0.0.34 (spec 010, T14 and T15)
          "022-talud-sumergido-ssr", "023-arai-tagyo-ej3-ssr",
          # the slopes of spec 020, since v0.0.81 (T11 to T13)
          "053-talud-sismico-loukidis", "054-terraplen-su-variable",
          "055-talud-curva-potencial-baker", "056-talud-grieta-acads-1b")


def _cheap(case):
    """The case with four steps per stage: the coarse curve in a second."""
    out = copy.deepcopy(case)
    out["modelo"]["fases_de_los_estudios"]["escalones"] = 4
    return out


def _quiet(*_a, **_k):
    pass


def _refused(call, text):
    """``call`` raises ValueError naming ``text``."""
    try:
        call()
    except ValueError as err:
        assert text in str(err), err
    else:
        raise AssertionError(f"accepted: expected a ValueError with {text!r}")


class TestTheBenchKnowsItsCases:
    def test_the_cases_that_say_bench_are_those_it_runs(self):
        cases = banco.bench_cases()
        assert set(cases) == set(banco.RUNNERS) == {CASE_009, CASE_010, *BY_Q8, *BY_MODEL, *BY_SSR}
        for name, case in cases.items():
            assert case["por_que_en_el_banco"].strip(), name
            if name in BY_SSR:
                assert case["modelo"]["malla"]["h"] is not None, name
                files = [v["archivo"] for v in case.get("variantes", [])] or [
                    case["modelo"]["archivo"]]
                for f in files:
                    assert (banco.CASES / name / f).exists(), (name, f)
            elif name in BY_MODEL:
                # its mesh is in its model, which the bench opens
                assert case["modelo"]["malla"]["h"] is not None, name
                assert (banco.CASES / name / case["modelo"]["archivo"]).exists(), name
            else:
                assert all(v is not None for v in banco.case_mesh(case)), name

    def test_a_case_without_its_mesh_is_refused(self):
        case = copy.deepcopy(banco.bench_cases()[CASE_010])
        case["modelo"]["malla"]["h0"] = None
        _refused(lambda: banco.case_mesh(case), CASE_010)

    def test_the_list_names_them_and_runs_nothing(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert banco.main(["--lista"]) == 0
        assert CASE_009 in out.getvalue() and CASE_010 in out.getvalue()
        with contextlib.redirect_stdout(io.StringIO()):
            assert banco.main(["no-such-case"]) == 1


class TestTheQuadrilaterals:
    def test_the_q8_footings_are_meshed_with_q8(self):
        """Spec 021 (T15): the bench takes the element of the case; the
        coarsest mesh of the study (h0 = 1 m), two settlements."""
        for name in BY_Q8:
            case = banco.bench_cases()[name]
            assert case["modelo"]["malla"]["elemento"] == "Q8"
            got, failure = banco.footing_curve(_cheap(case), banco.footing_law(case, case["variantes"][0]),
                                               (30.0, 30.0, 1.0, 1.5), [0.25, 0.5])
            assert failure is None and len(got) == 2 and 0.0 < got[0] < got[1], (name, got)


class TestTheBenchReadsTheCase:
    def test_the_settings_are_the_case_s(self):
        case = banco.bench_cases()[CASE_009]
        s = banco.study_settings(case)
        f = case["modelo"]["fases_de_los_estudios"]
        assert (s["tolerance"], s["max_iterations"], s["steps"], s["max_cuts"]) == (
            f["tolerancia"], f["iteraciones_max"], f["escalones"], f["particiones_max"])
        ls, b = s["line_search"], f["busqueda_lineal"]
        assert (ls.tolerance, ls.amplification, ls.largest, ls.smallest, ls.searches) == (
            b["beta_ls"], b["amp"], b["eta_max"], b["eta_min"], b["busquedas"])
        assert banco.study_settings(_cheap(case))["steps"] == 4

    def test_the_law_of_each_variant(self):
        case = banco.bench_cases()[CASE_009]
        mohr, drucker = case["variantes"]
        m = case["modelo"]["material"]
        law = banco.footing_law(case, mohr)
        assert (law.young, law.poisson, law.cohesion) == (m["E"], m["nu"], m["c"])
        assert math.isclose(law.phi, math.radians(20.0)) and math.isclose(law.psi, math.radians(20.0))
        assert banco.footing_law(case, drucker).fit == "plane_strain"
        assert banco.footing_law(case, drucker, "outer").fit == "outer"
        _refused(lambda: banco.footing_law(case, {"ley": {"ley": "cam_clay", "phi": 0.0, "psi": 0.0}}),
                 "no law")


class TestItsVerdictFollowsTheNumbers:
    def __init__(self):
        self.case = banco.bench_cases()[CASE_009]
        self.variant = self.case["variantes"][0]
        self.p = self.case["valor_esperado"]["valor"]

    def _met(self, pressures, failure=None):
        return [c.met for c in banco.plateau_checks(self.case, self.variant, pressures, failure)]

    def test_a_plateau_inside_the_tolerances(self):
        assert self._met([1.0149 * self.p, 1.0150 * self.p]) == [True, True]
        assert self._met([0.9851 * self.p, 0.9850 * self.p]) == [True, True]

    def test_a_load_outside_the_tolerance(self):
        assert self._met([1.0209 * self.p, 1.0210 * self.p]) == [False, True]
        assert self._met([0.9791 * self.p, 0.9790 * self.p]) == [False, True]

    def test_a_curve_still_rising(self):
        assert self._met([1.0080 * self.p, 1.0150 * self.p]) == [True, False]

    def test_a_curve_that_stopped_short_meets_nothing(self):
        assert self._met([1.0149 * self.p, 1.0150 * self.p], "no converge en 48 delta_e") == [False]
        assert self._met([1.0150 * self.p]) == [False]

    def test_the_cones_must_be_above_the_plane_strain_match(self):
        base = ([1.0, 1.1, 1.2], None)
        above = banco.fit_checks({"plane_strain": base, "outer": ([2.0, 2.5, 2.9], None),
                                  "inner": ([1.1, 1.3, 1.4], None)})
        assert [c.met for c in above] == [True, True]
        below = banco.fit_checks({"plane_strain": base, "outer": ([2.0, 2.5, 2.9], None),
                                  "inner": ([1.0, 1.1, 1.2], None)})
        assert [c.met for c in below] == [True, False]
        # a cone that stopped short is compared where it stopped
        short = banco.fit_checks({"plane_strain": base, "outer": ([2.0, 2.5], "no converge"),
                                  "inner": ([0.9], "no converge")})
        assert [c.met for c in short] == [True, False]

    def test_a_variant_the_owner_accepted_passes_up_to_its_error(self):
        """v0.0.82 (spec 020, 054 a): «aceptado» moves the verdict, and only up
        to its error_maximo; the case's tolerance stays."""
        from types import SimpleNamespace
        case = copy.deepcopy(banco.bench_cases()["054-terraplen-su-variable"])
        variant = copy.deepcopy(next(v for v in case["variantes"] if v["id"] == "a"))
        want = variant["F"]
        inside = SimpleNamespace(interval=(1.0495 * want, 1.0547 * want), reason="found")
        past = SimpleNamespace(interval=(1.0549 * want, 1.0560 * want), reason="found")
        assert variant["aceptado"]["error_maximo"] == 0.055
        assert banco.ssr_checks(case, variant, inside)[0].met
        assert not banco.ssr_checks(case, variant, past)[0].met
        del variant["aceptado"]
        assert not banco.ssr_checks(case, variant, inside)[0].met

    def test_the_exit_code(self):
        runners = dict(banco.RUNNERS)
        try:
            for met, code in ((True, 0), (False, 1)):
                for name in runners:
                    banco.RUNNERS[name] = (
                        lambda case, say=None, met=met: [banco.Check("x", 0.0, 1.0, met, "")])
                with contextlib.redirect_stdout(io.StringIO()):
                    assert banco.main([]) == code
        finally:
            banco.RUNNERS.clear()
            banco.RUNNERS.update(runners)


#: A case for run_in_processes, as a child Python: it leaves its mark in the
#: folder, waits (2 s at most) until it sees another case's, and says whether
#: it met one; then it ends with the code its name asks for.
_CHILD = r"""
import pathlib, sys, time
name, folder = sys.argv[1], pathlib.Path(sys.argv[2])
(folder / name).write_text("")
met, end = False, time.time() + 2.0
while time.time() < end and not met:
    met = (folder / "met").exists() or len(list(folder.glob("case_*"))) > 1
    time.sleep(0.02)
if met:
    (folder / "met").write_text("")
print(f"{name}: {'met' if met else 'alone'}")
print(f"{name}: second line")
(folder / name).unlink()
sys.exit(1 if name.endswith("bad") else 0)
"""


class TestInProcesses:
    """``--jobs N`` (2026-12-05): each case in a process of its own, N at a
    time; what each printed, whole; the exit code of the whole bench."""

    def test_they_run_at_once_and_the_failures_are_named(self):
        said = []
        with tempfile.TemporaryDirectory() as folder:
            failed = banco.run_in_processes(
                ["case_a", "case_bad"], 2,
                command=lambda name: [sys.executable, "-c", _CHILD, name, folder],
                say=said.append)
        assert failed == ["case_bad"]
        # both met the other (they ran at once), and each said its two lines together
        assert sorted(said) == ["case_a: met\ncase_a: second line",
                                "case_bad: met\ncase_bad: second line"], said

    def test_main_hands_them_over_and_takes_their_verdict(self):
        # the cases themselves are replaced too: a main that ran them here
        # would take an hour, and says so in ``here``
        calls, here, run, runners = [], [], banco.run_in_processes, dict(banco.RUNNERS)
        try:
            for name in runners:
                banco.RUNNERS[name] = lambda case, say=None: here.append(case["id"]) or []
            for failed, code in (([], 0), (["x"], 1)):
                banco.run_in_processes = lambda names, jobs, failed=failed: (
                    calls.append((tuple(names), jobs)) or list(failed))
                with contextlib.redirect_stdout(io.StringIO()):
                    assert banco.main(["--jobs", "3"]) == code
            with contextlib.redirect_stdout(io.StringIO()):
                assert banco.main(["--jobs", "0"]) == 2
        finally:
            banco.run_in_processes = run
            banco.RUNNERS.clear()
            banco.RUNNERS.update(runners)
        assert calls == [(tuple(banco.bench_cases()), 3)] * 2 and here == []

    def test_a_child_runs_its_case_alone(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert banco.main(["--uno", CASE_009, "--lista"]) == 0
        assert out.getvalue().startswith(CASE_009) and CASE_010 not in out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):                   # the exact name, not a part
            assert banco.main(["--uno", "prandtl", "--lista"]) == 0
        assert out.getvalue() == ""


class TestItMeasures:
    def test_the_coarse_mesh_does_not_meet_and_the_bench_says_so(self):
        for name, low in ((CASE_009, 0.02), (CASE_010, 0.03)):
            case = _cheap(banco.bench_cases()[name])
            variant = case["variantes"][0]
            curve, failure = banco.footing_curve(case, banco.footing_law(case, variant), COARSE,
                                                 [2.0, 4.0], _quiet)
            assert failure is None and len(curve) == 2
            load = banco.plateau_checks(case, variant, curve, failure)[0]
            # above the collapse load (the displacement method bounds it from
            # above, de Souza Neto et al. 2008, §7.5.4) and, on this mesh,
            # outside the tolerance of the case
            assert low < load.value < 0.15 and not load.met, (name, load)

    def test_drucker_prager_in_plane_strain_is_mohr_coulomb_and_the_cones_are_above(self):
        case = _cheap(banco.bench_cases()[CASE_009])
        mohr, drucker = case["variantes"]
        flat = next(c["tolerancia_relativa"] for c in mohr["comparaciones"] if c["magnitud"] == "meseta")
        curves = {"mohr": banco.footing_curve(case, banco.footing_law(case, mohr), COARSE, [2.0, 4.0], _quiet)}
        for fit in ("plane_strain", "outer", "inner"):
            curves[fit] = banco.footing_curve(case, banco.footing_law(case, drucker, fit), COARSE,
                                              [2.0, 4.0], _quiet)
        assert all(failure is None for _c, failure in curves.values())
        p_mohr, p_plane = curves["mohr"][0][-1], curves["plane_strain"][0][-1]
        assert abs(p_plane / p_mohr - 1.0) <= flat, (p_mohr, p_plane)
        checks = banco.fit_checks({k: curves[k] for k in ("plane_strain", "outer", "inner")})
        assert [c.met for c in checks] == [True, True]
        # the outer cone is far above the inner one (de Souza Neto et al.
        # 2008, §8.4.3: 35.7 and 17.3 against 15.0; their numbers are not
        # expected values, the order is)
        assert checks[0].value > checks[1].value > 1.05
