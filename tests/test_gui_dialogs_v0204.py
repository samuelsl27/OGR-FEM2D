# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What every dialog shares (v0.0.204, spec 040, D12-D16).

Invariants:

* no dialog of the window asks for more height than ``MOST``, in English or in
  Spanish, and its buttons are inside it at that height (D12);
* a message, however long, does not change the height a dialog asks for; no dialog
  hides a row (D13): a census of the source;
* with something typed and not applied, another material or property, Esc and the
  cross ask once; Cancel goes back to what was shown, Discard leaves it, Apply applies
  it and a refusal stays where it was refused; the button Cancel does not ask (D14);
* a number is checked as it is typed, and what is not one names its box, its row and
  column, or its line (D15);
* Mesh Setup gives back what the other types of mesh had; the components of a liner
  are seen from the first column; «No thermal property» disables its form (D16).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QScrollArea)  # noqa: E402

import _flow  # noqa: E402
import test_gui_flow_v0065 as tg  # noqa: E402
import test_thermal_model_v0131 as tm  # noqa: E402
from ogr_fem2d.gui.dialogs import frame  # noqa: E402
from ogr_fem2d.gui.dialogs.coordinates import TableError  # noqa: E402
from ogr_fem2d.gui.dialogs.fields import KeptEdit, PointsEdit, cell_problem  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402
from ogr_ui import i18n  # noqa: E402

#: the height a dialog may ask for, in pixels: a screen of 1080 scaled to 150 % has
#: 720, less its title bar and the task bar
MOST = 640
#: the dialogs that need something chosen or given first, with it
WITH = {"load_dialog": [("point",)], "offset_dialog": [(True,)],
        "dynamic_dialog": [(k,) for k in (
            "dynamic_settings", "dynamic_stages", "time_functions", "dynamic_loads",
            "dynamic_boundaries", "history_points", "natural_frequencies")]}
#: these need a boundary chosen on the canvas
CHOSEN = ("convert_dialog", "coordinates_edit_dialog", "rotate_dialog", "scale_dialog")


def _dialogs(w):
    for name in sorted(n for n in dir(type(w)) if n.endswith("_dialog")):
        if name == "problems_dialog" or name in CHOSEN:
            continue
        for args in WITH.get(name, [()]):
            d = getattr(w, name)(*args)
            if isinstance(d, QDialog):
                yield " ".join((name, *map(str, args))), d


class TestTheHeight:
    def test_every_dialog_fits_and_keeps_its_buttons(self):
        seen = []
        for language in ("en", "es"):
            i18n.set_language(language)
            try:
                with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
                    for name, d in _dialogs(o.w):
                        d.show()
                        QApplication.processEvents()
                        need = max(d.minimumSizeHint().height(), d.minimumHeight())
                        assert need <= MOST, (language, name, need)
                        d.resize(d.width(), MOST)
                        QApplication.processEvents()
                        for b in d.findChildren(QDialogButtonBox):
                            low = b.mapTo(d, QPoint(0, b.height())).y()
                            assert low <= d.height(), (language, name, low)
                        seen.append(name)
                        d.hide()
            finally:
                i18n.set_language("en")
        assert len(seen) >= 2 * 40, len(seen)

    def test_the_form_scrolls_and_the_buttons_do_not(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            d = o.w.materials_dialog()
            body = d.findChild(QScrollArea, "dialog_body")
            assert body is not None and body.isAncestorOf(d.E.box)
            assert not body.isAncestorOf(d.apply_button) and not body.isAncestorOf(d.error)

    def test_a_message_does_not_move_the_dialog(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            for d in (o.w.materials_dialog(), o.w.mesh_setup_dialog(),
                      o.w.liner_properties_dialog(), o.w.flow_condition_dialog()):
                d.show()
                QApplication.processEvents()
                before = (QDialog.size(d), d.minimumSizeHint())
                frame.message_label(d).setText("a long message " * 60)
                QApplication.processEvents()
                assert (QDialog.size(d), d.minimumSizeHint()) == before
                d.hide()

    def test_no_dialog_hides_a_row(self):
        where = Path(frame.__file__).parent
        found = [p.name for p in sorted(where.glob("*.py"))
                 if "setRowVisible" in p.read_text(encoding="utf-8")]
        assert found == [], found


class TestWhatIsNotApplied:
    """D14, one test for each kind of dialog."""

    def test_the_lists_of_properties(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            w = o.w
            for op, dialog, things in (
                    ("liner_property_set", w.liner_properties_dialog, "liner_properties"),
                    ("bolt_property_set", w.bolt_properties_dialog, "bolt_properties"),
                    ("joint_property_set", w.joint_properties_dialog, "joint_properties")):
                for name in ("one", "two"):
                    w.session.call(op, name=name)
                names = lambda: [x.name for x in getattr(w.session.model, things)]  # noqa
                d = dialog()
                assert not d.unapplied()
                d.ask = lambda *_a: 1 / 0                  # nothing typed: nothing asked
                d.list.setCurrentRow(1)
                d.list.setCurrentRow(0)
                self._walk(d, names)

    def test_the_time_functions(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            w = o.w
            for name in ("one", "two"):
                w.session.call("time_function_set", name=name, kind="table",
                               points=[[0, 1], [1, 1]])
            d = w.dynamic_dialog("time_functions")
            self._walk(d, lambda: [f.name for f in w.session.model.dynamics.functions])

    def _walk(self, d, names):
        asked = []

        def answer(what):
            return lambda _d, name: asked.append(name) or what
        d.name.setText("new")
        d.ask = answer("cancel")
        d.list.setCurrentRow(1)
        assert d.list.currentRow() == 0 and d.name.text() == "new" and names()[0] == "one"
        d.ask = answer("discard")
        d.list.setCurrentRow(1)
        assert d.list.currentRow() == 1 and d.name.text() == "two" and names()[0] == "one"
        d.list.setCurrentRow(0)
        d.name.setText("new")
        d.ask = answer("apply")
        d.list.setCurrentRow(1)
        assert d.list.currentRow() == 1 and d.name.text() == "two"
        assert names() == ["new", "two"]
        assert asked == ["new"] * 3

    def test_a_refusal_stays_in_its_material(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            w = o.w
            w.session.call("material_set", name="Other")
            d = w.materials_dialog()
            d.ask = lambda _d, _n: "apply"
            d.law.setCurrentIndex(d.law.findData(md.STRAIN_HARDENING))
            d.sh_hardening.setCurrentIndex(d.sh_hardening.findData(md.SH_TABLE))
            d._add_sh_row()
            d.sh_table.item(0, 1).setText("x")
            d.list.setCurrentRow(1)
            assert d.list.currentRow() == 0 and d.error.text()
            assert d.sh_table.item(0, 1).text() == "x"      # what was typed is there

    def test_the_lists_that_choose_a_material(self):
        with tg._Open(tm.plate(), calculated=False) as o:
            w = o.w
            w.session.call("material_set", name="Other")
            first = w.session.model.materials[0].id
            for dialog, change, kept in (
                    (w.thermal_property_dialog, lambda d: d.capacity.setText("5"),
                     lambda m: m.material(first).thermal.capacity == 5.0),
                    (w.hydraulic_property_dialog, lambda d: d.ks.setText("5"),
                     lambda m: m.material(first).hydraulic.ks == 5.0),
                    (w.hydraulic_dialog,
                     lambda d: (d.method.setCurrentIndex(d.method.findData(md.PORE_RU)),
                                d.ru.box.setValue(0.25)),
                     lambda m: m.material(first).ru == 0.25)):
                d = dialog(first)
                assert not d.unapplied(), dialog
                change(d)
                assert d.unapplied()
                d.ask = lambda _d, _n: "cancel"
                d.material.setCurrentIndex(1)
                assert d.material.currentIndex() == 0 and d.unapplied()
                d.ask = lambda _d, _n: "apply"
                d.material.setCurrentIndex(1)
                assert d.material.currentIndex() == 1 and kept(w.session.model)
                assert not d.unapplied()
                # and the first one, again, is what was applied, not what was before
                d.ask = lambda *_a: 1 / 0
                d.material.setCurrentIndex(0)
                change(d)
                assert not d.unapplied(), dialog

    def test_esc_asks_and_the_button_cancel_does_not(self):
        with tg._Open(tm.plate(), calculated=False) as o:
            d = o.w.thermal_property_dialog(o.w.session.model.materials[0].id)
            asked = []
            d.show()
            d.capacity.setText("5")
            d.ask = lambda _d, name: asked.append(name) or "cancel"
            d.reject()
            assert d.isVisible() and len(asked) == 1
            d.close()
            assert d.isVisible() and len(asked) == 2
            d.ask = lambda _d, name: asked.append(name) or "discard"
            d.reject()
            assert not d.isVisible() and len(asked) == 3
            d = o.w.thermal_property_dialog(o.w.session.model.materials[0].id)
            d.show()
            d.capacity.setText("5")
            d.ask = lambda *_a: 1 / 0
            d.findChild(QDialogButtonBox).button(
                QDialogButtonBox.StandardButton.Cancel).click()
            assert not d.isVisible()


class TestTheNumbers:
    def test_what_is_wrong_in_a_number(self):
        assert cell_problem("") == "" and cell_problem("", needed=True)
        for text in ("1", "-1.5", ".5", "2e-6", " 3 ", "+4."):
            assert cell_problem(text) == "", text
        assert "decimal mark is a point" in cell_problem("0,5")
        for text in ("x", "1 2", "nan", "inf", "1e", "--1"):
            assert cell_problem(text), text
        assert cell_problem("3", whole=True) == "" and "whole" in cell_problem("3.5", whole=True)

    def test_a_box_as_it_is_typed(self):
        with tg._Open(tm.plate(), calculated=False) as o:
            d = o.w.thermal_property_dialog(o.w.session.model.materials[0].id)
            QTest.keyClicks(d.expansion, "x")
            assert d.expansion.property("wrong") and "Thermal expansion α" in d.error.text()
            d._accept()
            assert d.result() == 0 and "Thermal expansion α" in d.error.text()
            QTest.keyClick(d.expansion, "\b")
            assert not d.expansion.property("wrong") and d.error.text() == ""
            # a check does not take away what the operation said
            d.error.setText("refused")
            QTest.keyClicks(d.expansion, "1")
            assert d.error.text() == "refused"

    def test_every_box_that_is_not_a_number_is_named(self):
        """Each ``KeptEdit`` of every dialog, with its name in the message."""
        seen = 0
        with tg._Open(tm.plate(), calculated=False) as o:
            for name, d in _dialogs(o.w):
                for edit in d.findChildren(KeptEdit):
                    if not edit.isEnabled():
                        continue
                    was = edit.text()
                    edit.setText("x")
                    said = frame.wrong_number(d)
                    label = frame.name_of(d, edit)
                    assert label and said.startswith(label) and "«x»" in said, (name, said)
                    edit.setText(was)
                    seen += 1
                d.hide()
        assert seen >= 30, seen

    def test_a_cell_names_its_row_and_its_column(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            d = o.w.seismic_dialog()
            d.table.item(0, 2).setText("0,1")
            assert "Row 1" in d.error.text() and "kv" in d.error.text()
            assert d.table.item(0, 2).background().color().name() == frame.WRONG
            d._accept()
            assert d.result() == 0 and "kv" in d.error.text()
            d.table.item(0, 2).setText("0.1")
            assert d.error.text() == ""
            d._accept()
            assert o.w.session.model.stages[0].kv == 0.1

    def test_the_points_take_any_separator_and_name_their_line(self):
        box = PointsEdit("T", "k")
        box.setPlainText("0, 9\n100; 11\n\n200\t12\n300 13\n 400 , 14 ")
        assert box.points() == [[0, 9], [100, 11], [200, 12], [300, 13], [400, 14]]
        for text, want in (("0, 1\n0,5, 1", "Line 2"), ("1, x", "k"), ("1,,2", "Line 1"),
                           ("5", "Line 1")):
            box.setPlainText(text)
            try:
                box.points()
            except TableError as err:
                assert want in str(err), (text, str(err))
            else:
                raise AssertionError(text)
            assert box.check()


class TestTheDetails:
    def test_no_thermal_property_disables_its_form(self):
        with tg._Open(tm.plate(), calculated=False) as o:
            d = o.w.thermal_property_dialog(o.w.session.model.materials[0].id)
            assert not d.clear.isChecked() and d.conductivity.isEnabled()
            d.clear.setChecked(True)
            for box in (d.conductivity, d.table, d.capacity, d.water, d.boxes["porosity"]):
                assert not box.isEnabled()
            assert d.conductivity.toolTip()
            d.clear.setChecked(False)
            assert d.conductivity.isEnabled() and not d.conductivity.toolTip()
            # and it is above what it empties
            d.show()
            QApplication.processEvents()
            assert d.clear.mapTo(d, QPoint(0, 0)).y() < d.conductivity.mapTo(d, QPoint(0, 0)).y()

    def test_what_a_geosynthetic_takes(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            o.w.session.call("liner_property_set", name="a", expansion=1e-5)
            d = o.w.liner_properties_dialog()
            assert d.table.isEnabled() and not d.tensile_stiffness.isEnabled()
            assert "Geosynthetic" in d.tensile_stiffness.toolTip() or d.tensile_stiffness.toolTip()
            d.formulation.setCurrentIndex(d.formulation.findData(md.GEOSYNTHETIC))
            assert not d.table.isEnabled() and not d.expansion.isEnabled()
            d.tensile_stiffness.setText("2000")
            assert d.apply(), d.message.text()
            p = o.w.session.model.liner_properties[0]
            assert (p.formulation, p.expansion) == (md.GEOSYNTHETIC, 0.0)

    def test_the_components_from_their_first_column(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            for name in ("a", "b"):
                o.w.session.call("liner_property_set", name=name,
                                 components=[{"E": 3e7, "nu": 0.2, "thickness": 0.25}])
            d = o.w.liner_properties_dialog()
            d.resize(500, 400)
            d.show()
            QApplication.processEvents()
            bar = d.table.horizontalScrollBar()
            assert bar.maximum() > 0
            bar.setValue(bar.maximum())
            d.list.setCurrentRow(1)
            assert bar.value() == 0

    def test_the_graded_mesh_is_kept_while_it_is_mapped(self):
        with tg._Open(_flow.rectangle(npe=6), calculated=False) as o:
            w = o.w
            w.session.call("mesh_settings", kind="graded", nodes_per_element=6,
                           boundary_nodes=24, max_size=1.5, clear=["size", "elements"],
                           quality_bound=2.0,
                           windows=[{"polygon": [[0, 0], [1, 0], [1, 1], [0, 1]], "size": 0.3}])
            was = w.session.model.mesh_settings
            d = w.mesh_setup_dialog()
            d.kind.setCurrentIndex(d.kind.findData(g.MAPPED))
            assert not d.mesh_button.isEnabled() and "Element size" in d.mesh_button.toolTip()
            d.size.setValue(1.0)
            assert d.mesh_button.isEnabled()
            d._accept()
            assert d.result() == 1, d.error.text()
            m = w.session.model.mesh_settings
            assert (m.kind, m.boundary_nodes, m.windows) == (g.MAPPED, None, ())
            # another dialog, back to the graded one: as it was, to the last bit
            d = w.mesh_setup_dialog()
            assert d.nodes.value() == 24 and not d.nodes.isEnabled()
            assert d.changes() == {}
            d.kind.setCurrentIndex(d.kind.findData(g.GRADED))
            d._accept()
            assert d.result() == 1, d.error.text()
            now = w.session.model.mesh_settings
            assert (now.boundary_nodes, now.max_size, now.quality_bound, now.windows) == (
                24, 1.5, 2.0, was.windows) and now.size is None
