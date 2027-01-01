# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.208 (spec 040, part G; D39) — the minor findings of the reproduction.

* **the windows that ask for a file** open in the model's folder, then in
  the last one used with it (I-10), and only ``gui/files.py`` opens one;
* **no button gives its «checked» to an argument** (I-29): Export of the
  laboratory test took False for a path, and did nothing;
* **a new material** takes a colour no other has (I-33); the first, the one
  of always;
* **an infinite boundary** has its sign on the canvas (I-21);
* **Add Pile** asks for the properties it lacks (I-46);
* **several conditions are deleted at once**, with the dialog open, and
  changing one keeps what the table does not show: the h of a thermosyphon,
  its rule, the n-factors, a climate (I-86);
* **a new function of time is empty** (I-87), and is the model's on Apply;
* **the last laboratory test** of the model comes back (I-30);
* **a stage of a history that was not solved says why** (I-47);
* **the report of a bolt** gives its bond in the units of the model;
* **the guide, component by component** (037-01), in what can be measured:
  Enter applies and never deletes, every box has a name, what is disabled is
  not in red, and the form takes the height of its dialog.

Author: Samuel Sáez López
"""
from __future__ import annotations

import ast
import os
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QComboBox,  # noqa: E402
                               QDialogButtonBox, QFileDialog, QLineEdit, QPushButton,
                               QScrollArea, QTableWidget, QWidget)

import _flow  # noqa: E402
import _results  # noqa: E402
import test_gui_flow_v0065 as tg  # noqa: E402
import test_gui_interpret_v0015 as gi  # noqa: E402
import test_thermal_model_v0131 as tm  # noqa: E402
from ogr_core.materials.palette import MATERIAL_PALETTE  # noqa: E402
from ogr_fem2d.gui import files  # noqa: E402
from ogr_fem2d.gui.dialogs import frame  # noqa: E402
from ogr_fem2d.gui.dialogs.fields import KeptEdit  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

GUI = Path(files.__file__).resolve().parent


class TestTheFolder:
    def test_the_models_then_the_last_used(self):
        asked = []

        def save(_parent, _title, folder, _filters):
            asked.append(Path(folder))
            return answer[0], ""
        kept = QFileDialog.__dict__["getSaveFileName"]      # the staticmethod itself
        QFileDialog.getSaveFileName = staticmethod(save)
        try:
            with tg._Open(_flow.rectangle(npe=3), calculated=False) as o, \
                    tempfile.TemporaryDirectory() as other:
                answer = [str(Path(other) / "x.csv")]
                assert files.ask_save(o.w, "t", "f") == answer[0]
                answer[0] = ""                                  # cancelled: nothing changes
                assert files.ask_save(o.w, "t", "f") is None
                assert files.ask_save(o.w, "t", "f") is None
                assert asked == [Path(o.w.session.path).parent, Path(other), Path(other)]
                assert asked[0] != Path.cwd()
        finally:
            QFileDialog.getSaveFileName = kept

    def test_nobody_else_asks_for_a_file(self):
        found = [p.relative_to(GUI).as_posix() for p in GUI.rglob("*.py")
                 if "QFileDialog" in p.read_text(encoding="utf-8")]
        assert found == ["files.py"], found


def _slots_that_take_checked():
    """(file, line, slot) of every ``x.clicked.connect(self.name)`` or
    ``triggered`` whose method has a first argument with a default that is
    not called for it: Qt gives it False."""
    out = []
    for p in GUI.rglob("*.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            methods = {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef)}
            for call in (n for n in ast.walk(cls) if isinstance(n, ast.Call)):
                f = call.func
                if not (isinstance(f, ast.Attribute) and f.attr == "connect"
                        and isinstance(f.value, ast.Attribute)
                        and f.value.attr in ("clicked", "triggered") and call.args
                        and ast.unparse(f.value.value) != "self.view"):     # a signal of its own
                    continue
                slot = call.args[0]
                if isinstance(slot, ast.Attribute) and isinstance(slot.value, ast.Name) \
                        and slot.value.id == "self" and slot.attr in methods:
                    args = [a.arg for a in methods[slot.attr].args.args[1:]]
                    if args and args[0] not in ("on", "checked") and not args[0].startswith("_"):
                        out.append((p.relative_to(GUI).as_posix(), call.lineno, slot.attr))
    return out


class TestTheButtons:
    def test_none_gives_its_checked_to_an_argument(self):
        assert _slots_that_take_checked() == []

    def test_the_laboratory_exports_and_remembers(self):
        with tg._Open(_flow.rectangle(npe=3), calculated=False) as o:
            d = o.w.laboratory_dialog()
            d.sigma0.set(250.0)
            d.remove()
            d.add_named()
            d.add_named()
            d.table.cellWidget(1, 4).setValue(7)
            target = Path(o.w.session.path).with_suffix(".csv")
            kept, files.ask_save = files.ask_save, lambda *_a: str(target)
            try:
                assert d.calculate(), d.status.text()
                d.export_button.click()
            finally:
                files.ask_save = kept
            assert target.exists() and "axial" in target.read_text(encoding="utf-8")
            was = d.arguments()
            assert was["sigma0"] == 250.0 and [g["steps"] for g in was["legs"]][1] == 7
            d.reject()
            again = o.w.laboratory_dialog()
            assert again.arguments() == was
            # a window of its own, and nothing of it in the model
            assert o.w.session.history()[0] in (0, [], ()) or not o.w.session.is_dirty()


class TestTheMaterials:
    def test_each_new_one_with_its_colour(self):
        with tg._Open(_flow.rectangle(npe=3), calculated=False) as o:
            n = len(o.w.session.model.materials)
            for k in range(3):
                assert o.w.do("material_set", name=f"M{k}", E=1e4, nu=0.3) is not None
            colours = [x.color for x in o.w.session.model.materials]
            assert len(set(colours)) == n + 3 and set(colours[n:]) <= set(MATERIAL_PALETTE)
            o.w.do("material_set", name="mine", E=1e4, nu=0.3, color="#123456")
            assert o.w.session.model.materials[-1].color == "#123456"

    def test_the_first_has_the_one_of_always(self):
        from ogr_fem2d.model import edit
        m = edit.add_material(md.Model())
        assert m.materials[0].color == md.Material("x").color


class TestTheCanvas:
    def test_the_sign_of_an_infinite_boundary(self):
        import _cases_016 as c16
        with tg._Open(c16.kirsch((30000.0, 15000.0)), calculated=False) as o:
            items = [i for i in o.w.view.condition_items if i.data(0)[1] == md.INFINITE]
            assert len(items) == 4
            assert all(not i.path().isEmpty() for i in items)

    def test_the_selection_is_seen_in_both_themes(self):
        """At least 3 to 1 on the canvas (WCAG 2.1, 1.4.11, with its relative luminance)."""
        from ogr_fem2d.gui.canvas.view import ModelView

        def luminance(h):
            r, g, b = (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
                       for x in (int(h[k:k + 2], 16) / 255.0 for k in (1, 3, 5)))
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        for colour, ground in zip(ModelView.SELECTION_COLOURS, ("#fafafa", "#1f1f1f")):
            a, b = sorted((luminance(colour), luminance(ground)), reverse=True)
            assert (a + 0.05) / (b + 0.05) >= 3.0, (colour, ground)

    def test_a_pile_asks_for_what_it_lacks(self):
        with tg._Open(_flow.rectangle(npe=3), calculated=False) as o:
            asked = []
            o.w.act_liner_properties = lambda: asked.append("liner")
            o.w.act_joint_properties = lambda: asked.append("joint")
            o.w.act_add_pile()
            assert asked == ["liner"]                       # still none: no drawing starts
            o.w.act_liner_properties = lambda: (asked.append("liner"), o.w.do(
                "liner_property_set", name="Pilote"))
            o.w.act_joint_properties = lambda: (asked.append("joint"), o.w.do(
                "joint_property_set", name="Fuste"))
            o.w.act_add_pile()
            assert asked == ["liner", "liner", "joint"]
            assert getattr(o.w, "_line_to_draw", None) == "pile", o.w.statusBar().currentMessage()


def _frozen() -> md.Model:
    """The plate of spec 029, with a thermosyphon and n-factors on it."""
    m = tm.plate()
    first = m.thermal_conditions[0]
    n = len(m.stages)
    syphon = replace(first, kind=md.THERMAL_THERMOSYPHON, h=12.5, maximum=-1.0, difference=0.5,
                     values=(-9.0,) * n, name="termosifón")
    air = replace(m.thermal_conditions[1], kind=md.THERMAL_TEMPERATURE, n_freezing=0.5, n_thawing=1.7,
                  values=(3.0,) * n, name="aire")
    return replace(m, thermal=replace(m.thermal, transient=True, initial=md.THERMAL_UNIFORM,
                                      initial_temperature=1.0),
                   stages=tuple(replace(s, time=86400.0 * (k + 1)) for k, s in enumerate(m.stages)),
                   thermal_conditions=(syphon, air))


class TestTheConditions:
    def test_a_change_keeps_what_the_table_does_not_show(self):
        with tg._Open(_frozen(), calculated=False) as o:
            d = o.w.thermal_conditions_dialog()
            d.table.item(0, 2).setText("-7")
            d.table.item(1, 2).setText("4")
            d._accept()
            a, b = o.w.session.model.thermal_conditions
            assert (a.values[0], a.h, a.maximum, a.difference) == (-7.0, 12.5, -1.0, 0.5)
            assert (b.values[0], b.n_freezing, b.n_thawing) == (4.0, 0.5, 1.7)

    def test_several_deleted_with_the_dialog_open(self):
        with tg._Open(_frozen(), calculated=False) as o:
            d = o.w.thermal_conditions_dialog()
            d.table.selectAll()
            d._delete()
            assert d.deleted() == [1, 0] and d.result() == 0
            assert len(o.w.session.model.thermal_conditions) == 2       # not yet
            d.reject()
            assert len(o.w.session.model.thermal_conditions) == 2
            d = o.w.thermal_conditions_dialog()
            d.table.selectRow(0)
            d._delete()
            d._accept()
            assert [c.name for c in o.w.session.model.thermal_conditions] == ["aire"]

    def test_those_of_the_flow_too(self):
        with tg._Open(_flow.rectangle(npe=3), calculated=False) as o:
            n = len(o.w.session.model.flow_conditions)
            d = o.w.flow_conditions_dialog()
            d.table.selectRow(0)
            d._delete()
            d._accept()
            assert len(o.w.session.model.flow_conditions) == n - 1


def _every(w):
    import test_gui_dialogs_v0204 as td
    yield from td._dialogs(w)


class TestTheGuide:
    """D40: what can be measured of the list of the guide, in every dialog."""

    def test_enter_applies_and_never_deletes(self):
        seen = 0
        with tg._Open(tm.plate(), calculated=False) as o:
            for name, d in _every(o.w):
                d.show()
                QApplication.processEvents()
                for b in d.findChildren(QPushButton):
                    foot = isinstance(b.parent(), QDialogButtonBox)
                    if not b.isDefault():
                        continue
                    seen += 1
                    assert foot or b.text() == "Calculate", (name, b.text())
                    R, box = QDialogButtonBox.ButtonRole, b.parent()
                    roles = [box.buttonRole(x) for x in box.buttons()] if foot else []
                    if R.AcceptRole in roles or R.ApplyRole in roles:
                        assert box.buttonRole(b) in (R.AcceptRole, R.ApplyRole), (name, b.text())
                d.hide()
        assert seen >= 30, seen

    def test_enter_with_a_row_selected_keeps_it(self):
        from ogr_fem2d.model import edit
        m = edit.add_heat_section(tm.plate(), [(0.5, 0.0), (0.5, 1.0)], "s")
        with tg._Open(m, calculated=False) as o:
            d = o.w.heat_sections_dialog()
            d.show()
            d.table.selectRow(0)
            QTest.keyClick(d, Qt.Key.Key_Return)
            assert len(o.w.session.model.heat_sections) == 1 and d.isVisible()
            d.hide()

    def test_every_box_has_a_name(self):
        seen = 0
        for m in (_flow.rectangle(npe=6), tm.plate()):
            with tg._Open(m, calculated=False) as o:
                for name, d in _every(o.w):
                    for box in d.findChildren(QWidget):
                        if not isinstance(box, (QLineEdit, QAbstractSpinBox, QComboBox)) or \
                                isinstance(box.parent(), (QAbstractSpinBox, QComboBox)) or \
                                any(isinstance(p, QTableWidget) for p in _above(box)):
                            continue
                        seen += 1
                        assert frame.name_of(d, box) or box.toolTip(), (name, box)
        assert seen >= 200, seen

    def test_what_is_disabled_asks_for_nothing(self):
        with tg._Open(tm.plate(), calculated=False) as o:
            for name, d in _every(o.w):
                for edit in d.findChildren(KeptEdit):
                    assert edit.isEnabled() or not edit.property("wrong"), name

    def test_the_form_has_all_the_height(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            d = o.w.materials_dialog()
            d.show()
            QApplication.processEvents()
            body = d.findChild(QScrollArea, "dialog_body")
            assert body.height() > 0.7 * d.height(), (body.height(), d.height())
            d.hide()


def _above(w):
    while w.parent() is not None:
        w = w.parent()
        yield w


class TestTheFunctions:
    def test_a_new_one_is_empty(self):
        with tg._Open(_flow.rectangle(npe=3), calculated=False) as o:
            d = o.w.dynamic_dialog("time_functions")
            assert d.new() is None
            assert d.points.toPlainText() == "" and d.points.placeholderText()
            assert o.w.session.model.dynamics.functions == ()
            d.points.setPlainText("0 1\n10 2")
            assert d.apply() is None, d.notes.text()
            f, = o.w.session.model.dynamics.functions
            assert f.points == ((0.0, 1.0), (10.0, 2.0)) and d.list.count() == 1


class TestTheReport:
    def test_the_bond_of_a_bolt_in_the_units_of_the_model(self):
        from ogr_fem2d.model import edit
        from ogr_fem2d.report import info
        m = edit.add_bolt_property(_flow.rectangle(npe=3))
        k = m.bolt_properties[-1].id
        m = replace(m, units="imperial_psf", bolt_properties=(
            replace(m.bolt_properties[-1], id=k, kind=md.FULLY_BONDED, bond_stiffness=1000.0,
                    bond_strength=100.0, area=0.01),))
        said = str([s for s in info.report(m) if s.key == "bolts"])
        # 1 kPa = 20.885434 psf and 1 kN/m = 68.521766 lbf/ft, by definition
        assert "k 20885.4 psf" in said and "q_max 6852.18 lbs/ft" in said, said
        assert "0.107639 ft" in said and "kN/m" not in said, said


class TestTheHistory:
    def test_it_says_why_a_stage_was_not_solved(self):
        with gi._Open(_results.excavated_tunnel(3)) as o:
            got = o.w.session.call("results_query", quantity="sigma_1", kind="history",
                                   x=5.0, y=0.0)
            solved = [s["solved"] for s in got["stages"]]
            assert not all(solved) and any(solved), solved
            assert all(bool(s["why"]) != s["solved"] for s in got["stages"])


if __name__ == "__main__":
    from _runner import main
    main(__file__)
