# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Analysis > Check Model: every problem of the model, and the warnings that do
not stop it (spec 040, D7).

A row per problem: what is wrong and the menu where it is put right
(``gui/problems.py``), and the detail the rule gives, with its numbers (in
English: it is the message an agent and the log read). Two clicks select the
object of the problem on the canvas, or go to its point. A calculation or a
meshing that is refused opens it with its list.

The list is of the model it was asked of: when the model changes it says so,
and Check Again asks again (the field of a big model takes its time).

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout)

from ogr_ui import disabled_reasons
from ogr_ui.i18n import tr

from .. import problems as pb


class ProblemsDialog(QDialog):
    """The problems of the model of ``window`` (its main window). Not modal:
    the model is put right with it open."""

    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.setWindowTitle(tr("Problems of the Model"))
        self.resize(760, 380)
        self.problems: list = []
        self.warnings: list = []
        self.model = None
        lay = QVBoxLayout(self)
        self.head = QLabel()
        self.head.setWordWrap(True)
        lay.addWidget(self.head)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setWordWrap(True)
        self.tree.setHeaderLabels([tr("Where"), tr("What, and where it is put right"),
                                   tr("Detail")])
        header = self.tree.header()
        for c, mode in enumerate((QHeaderView.ResizeMode.Interactive,
                                  QHeaderView.ResizeMode.Stretch,
                                  QHeaderView.ResizeMode.Interactive)):
            header.setSectionResizeMode(c, mode)
        self.tree.setColumnWidth(0, 170)
        self.tree.setColumnWidth(2, 210)
        self.tree.itemDoubleClicked.connect(lambda item, _c: self.show_row(
            self.tree.indexOfTopLevelItem(item)))
        self.tree.itemSelectionChanged.connect(self._gate)
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        self.again = QPushButton(tr("Check Again"))
        self.again.clicked.connect(lambda _c=False: window.check_model())
        self.show_button = QPushButton(tr("Show on the Model"))
        self.show_button.clicked.connect(lambda _c=False: self.show_row(self.current()))
        close = QPushButton(tr("Close"))
        close.clicked.connect(lambda _c=False: self.close())
        for b in (self.again, self.show_button):
            row.addWidget(b)
        row.addStretch(1)
        row.addWidget(close)
        lay.addLayout(row)
        self._gate()

    def rows(self) -> list:
        return [*self.problems, *self.warnings]

    def current(self) -> int:
        item = self.tree.currentItem()
        return -1 if item is None else self.tree.indexOfTopLevelItem(item)

    def put(self, problems: list, warnings: list, model, refused: str = "") -> None:
        """Show ``problems`` and ``warnings`` (dicts of rule, where and
        message) of ``model``; ``refused``, what was refused for them."""
        self.problems, self.warnings = list(problems), list(warnings)
        self.model = model
        self.tree.clear()
        for k, p in enumerate(self.rows()):
            what = pb.what_text(p)
            if k >= len(self.problems):
                what = tr("Warning: %s") % what
            item = QTreeWidgetItem([pb.where_text(p.get("where", "")), what,
                                    p.get("message", "")])
            for c in range(3):
                item.setToolTip(c, item.text(c))
                item.setTextAlignment(c, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            self.tree.addTopLevelItem(item)
        n = len(self.problems)
        if refused:
            head = refused + " " + tr("What has to be put right:")
        elif n:
            head = tr("The model cannot be calculated yet. What has to be put right:")
        elif self.warnings:
            head = tr("The model can be calculated. What to know before:")
        else:
            head = tr("The model can be calculated: no problems.")
        self._head = head
        self.head.setText(head)
        if self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self._gate()

    def note_model(self, model) -> None:
        """The model of the window is ``model`` now."""
        if self.model is not None and model is not self.model:
            self.head.setText(self._head + " " + tr("The model has changed since: Check Again."))

    def _gate(self) -> None:
        k = self.current()
        where = self.rows()[k].get("where", "") if 0 <= k < len(self.rows()) else ""
        m = self.window_.session.model
        disabled_reasons.gate(self.show_button, m is not None and pb.target(m, where) is not None,
                              tr("This problem is not of one place of the model."))

    def show_row(self, k: int) -> Optional[tuple]:
        """The object of row ``k`` selected on the canvas, or its point in
        the middle of it; what was shown, or None."""
        m = self.window_.session.model
        if m is None or not 0 <= k < len(self.rows()):
            return None
        found = pb.target(m, self.rows()[k].get("where", ""))
        if found is None:
            return None
        kind, value = found
        if kind == "boundary":
            self.window_.select([value])
            xs, ys = zip(*m.boundary(value).vertices)
            self.window_.view.centerOn(0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)))
        else:
            self.window_.view.centerOn(*value)
        return found
