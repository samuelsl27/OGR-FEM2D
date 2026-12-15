# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.141 (spec 031, part C: T8) — the XFEM joints in the window.

Invariants protected:

* the joints dialog has the XFEM column (D16): checking it changes the
  joint, and the ends of an XFEM joint are not offered (D3, rule 7);
* the networks dialog carries the choice to its joints;
* the canvas draws an XFEM joint dashed and rings the nodes with copies of
  the mesh (D14, RF-8); the texts, in Spanish (rule 2).
"""
from __future__ import annotations

from PySide6.QtCore import Qt

from test_gui_joints_v0056 import _close, _window, _with_property


class TestTheDialogs:
    def test_the_xfem_column_and_the_ends(self):
        w = _window()
        try:
            _with_property(w)
            w.do("joint_add", property="j1", vertices=[[0.0, 3.0], [10.0, 5.0]])
            dlg = w.joints_dialog()
            assert dlg.COLUMNS[-1] == "XFEM"
            _prop, first, last, _i, _s, xfem = dlg.rows[0]
            assert first.isEnabled() and not xfem.isChecked()
            xfem.setChecked(True)
            assert not first.isEnabled() and not last.isEnabled()
            assert dlg.apply()
            assert w.session.model.joints[0].xfem
        finally:
            _close(w)

    def test_a_network_of_xfem_joints(self):
        w = _window()
        try:
            _with_property(w)
            nets = w.joint_networks_dialog()
            nets.region.setCurrentIndex(0)
            nets.angle.setText("60")
            nets.spacing.setText("3")
            nets.x.setText("5")
            nets.y.setText("5")
            nets.xfem.setChecked(True)
            assert nets.apply()
            m = w.session.model
            assert m.joint_networks[0].xfem and all(j.xfem for j in m.joints)
        finally:
            _close(w)


class TestTheCanvas:
    def test_dashed_and_the_copies_ringed(self):
        w = _window()
        try:
            _with_property(w)
            w.do("joint_add", property="j1", vertices=[[0.0, 3.0], [10.0, 5.0]], xfem=True)
            view = w.view
            pens = [it.pen().style() for it in view.joint_items]
            assert pens == [Qt.PenStyle.DashLine]
            w.do("mesh_settings", boundary_nodes=16)
            w.do("mesh_generate")
            assert view.copy_items, "no node with copies ringed"
        finally:
            _close(w)

    def test_the_texts_in_spanish(self):
        from ogr_fem2d.gui.i18n import spanish
        es = spanish()
        for text in ("XFEM", "XFEM: the mesh does not follow its joints (they cut the elements)"):
            assert text in es
