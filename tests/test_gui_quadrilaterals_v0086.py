# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.86 (spec 021, part D) — the quadrilaterals and the mapped mesh in the
window (D16):

* **the dialog** offers the mapped mesh and the four- and eight-node
  quadrilaterals; with the mapped mesh it takes the size only (the number
  of elements, B and the windows disabled: rule 7), and a mesh of Q8 is
  made through Discretize and Mesh;
* **quadrilaterals with the graded mesh** are refused, said in the dialog,
  which stays open;
* **in view** (rule 12): the status bar says Q8, its tooltip the rule of
  the element; the canvas draws every side of the quadrilaterals once,
  the curved ones through their mid-side node;
* **in Spanish**: the new words of the dialog and of the status bar.
"""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from ogr_fem2d.gui.canvas.view import MeshItem  # noqa: E402
from ogr_fem2d.gui.main_window import MainWindow  # noqa: E402
from ogr_fem2d.mesh import geometry as g  # noqa: E402
from ogr_fem2d.model import model as md  # noqa: E402

APP = QApplication.instance() or QApplication([])
_KEEP = []


def _window():
    """Two blocks of four sides, one material."""
    w = MainWindow()
    _KEEP.append(w)
    w.act_new()
    w.do("boundary_add", type=md.EXTERNAL, closed=True,
         points_xy=[[0.0, 0.0], [10.0, 0.0], [10.0, 4.0], [10.0, 6.0], [0.0, 6.0], [0.0, 4.0]])
    w.do("boundary_add", type=md.MATERIAL, closed=False, points_xy=[[0.0, 4.0], [10.0, 4.0]])
    mat = w.do("material_set", name="rock", E=1e6, nu=0.25)["material"]
    w.do("material_assign", material=mat, x=5.0, y=2.0)
    w.do("material_assign", material=mat, x=5.0, y=5.0)
    return w


def _close(w):
    w.confirm_discard = lambda: True
    w.close()


def _choose(dlg, kind, npe, size=None):
    dlg.kind.setCurrentIndex(dlg.kind.findData(kind))
    dlg.element.setCurrentIndex(dlg.element.findData(npe))
    if size is not None:
        dlg.size.setValue(size)


class TestTheDialog:

    def test_a_mapped_mesh_of_q8(self):
        w = _window()
        try:
            dlg = w.mesh_setup_dialog()
            assert dlg.kind.findData(g.MAPPED) >= 0
            assert dlg.element.findData(4) >= 0 and dlg.element.findData(8) >= 0
            _choose(dlg, g.MAPPED, 8, 1.0)
            assert not dlg.count.isEnabled() and not dlg.bound.isEnabled()
            assert not dlg.windows_box.isEnabled() and dlg.uniform.isEnabled()
            changes = dlg.changes()
            assert changes["kind"] == g.MAPPED and changes["nodes_per_element"] == 8
            assert changes["size"] == 1.0
            dlg.do_discretize()
            assert dlg.mesh_button.isEnabled(), dlg.error.text()
            dlg.do_mesh()
            assert dlg.result() == 1, dlg.error.text()
            mesh = w.session.model.mesh
            assert mesh is not None and all(len(e) == 8 for e in mesh.elements)
            assert len(mesh.elements) == 10 * 6
            assert "Q8" in w.mesh_text()
            assert "reduced 2 x 2" in w.mesh_notes()
        finally:
            _close(w)

    def test_quadrilaterals_with_the_graded_mesh_are_refused(self):
        w = _window()
        try:
            dlg = w.mesh_setup_dialog()
            _choose(dlg, g.GRADED, 4)
            dlg.nodes.setValue(20)
            dlg.do_discretize()
            assert not dlg.mesh_button.isEnabled()
            assert dlg.error.text() != ""
            assert w.session.model.mesh is None
        finally:
            _close(w)


class TestTheCanvas:

    def test_every_side_once(self):
        from ogr_fem2d.mesh import geometry as gm
        from ogr_fem2d.model import translate
        w = _window()
        try:
            w.do("mesh_settings", kind="mapped", nodes_per_element=4, size=2.0,
                 clear=["boundary_nodes"])
            m = translate.mesh(w.session.model)
            item = MeshItem(m.mesh)
            # 5 x 3 cells: 5 * 4 + 6 * 3 = 38 sides, each one move and one line
            path = item._path
            lines = sum(1 for k in range(path.elementCount()) if path.elementAt(k).isLineTo())
            assert lines == 38, lines
            assert gm.MAPPED == m.mesh.notes["kind"]
        finally:
            _close(w)


class TestInSpanish:

    def test_the_words(self):
        from ogr_fem2d.gui import i18n as fem_i18n
        table = fem_i18n.spanish()
        for english in ("Mapped", "4-noded quadrilaterals", "8-noded quadrilaterals",
                        "not used by the mapped mesh", "Mesh: %d nodes, %d elements Q%d",
                        "Eight-node quadrilaterals with the reduced 2 x 2 Gauss rule",
                        "Four-node quadrilaterals with the 2 x 2 Gauss rule",
                        "Quadrilaterals only with the mapped mesh."):
            assert english in table, english
