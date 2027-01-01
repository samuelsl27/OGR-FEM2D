# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
What every dialog shares (spec 040, D12-D15):

* **no dialog is taller than the screen** (D12): ``fit`` puts what it holds in a
  scroll area when it asks for more than ``TALLEST`` pixels, and leaves its message
  and its buttons fixed below it;
* **a message does not move the dialog** (D13): its label has the height of
  ``MESSAGE_LINES`` lines, and a longer one scrolls inside them;
* **what does not apply is disabled, not hidden** (D13; the guide, §11): ``row_on``
  disables a row of a form with its label, and its tooltip says why;
* **a number is checked as it is typed** (D15): ``fit`` watches the text boxes
  (``fields.KeptEdit``), the tables and the boxes of points of the dialog; what is not
  a number is marked, and the message names the box, or the row and the column;
  ``not_a_number`` says the first one when the dialog is accepted;
* **nothing typed is applied nor lost in silence** (D14; the guide, §9): a dialog that
  is an ``Unapplied`` asks once, «Apply», «Discard changes» or «Cancel», when it is
  closed or shows another material with something not applied.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QModelIndex, QObject, QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QComboBox, QDialog,
                               QDialogButtonBox, QFormLayout, QFrame, QGroupBox,
                               QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QScrollArea, QTableWidget, QVBoxLayout, QWidget)

from ogr_ui.dialog_size import VerticalScrollArea, hold_wrapped_height, open_at_content_size
from ogr_ui.i18n import tr

from .fields import KeptEdit, cell_problem

#: the most height, in pixels, a dialog asks for before what it holds scrolls: it is
#: whole in a screen of 768, and in one of 1080 scaled to 150 %
TALLEST = 600
#: the lines of a message that are seen without scrolling it
MESSAGE_LINES = 2
#: the height of the title bar and the frame a window manager adds
WINDOW_FRAME = 48
#: the background of a cell, and the border of a box, that does not hold a number
WRONG = "#f4b6b0"


class _Body(VerticalScrollArea):
    """A scroll area that asks for the height of what it holds."""

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        inner = self.widget()
        if inner is None:
            return super().sizeHint()
        hint = inner.sizeHint()
        bar = self.verticalScrollBar().sizeHint().width()
        height = hint.height()
        if inner.hasHeightForWidth():
            height = max(height, inner.heightForWidth(hint.width()))
        return QSize(hint.width() + bar, height)


def message_label(dialog) -> Optional[QLabel]:
    """The label where ``dialog`` says its messages."""
    for name in ("error", "message"):
        label = getattr(dialog, name, None)
        if isinstance(label, QLabel):
            return label
    return None


def _index(column: QVBoxLayout, widget: QWidget) -> int:
    for k in range(column.count()):
        if column.itemAt(k).widget() is widget:
            return k
    return -1


def _fix_message(dialog, column: QVBoxLayout) -> Optional[QWidget]:
    """Put the message of the dialog in an area of a fixed height; that area."""
    label = message_label(dialog)
    k = -1 if label is None else _index(column, label)
    if k < 0:
        return None
    column.takeAt(k)
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    area = QScrollArea()
    area.setObjectName("message_area")
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setFixedHeight(MESSAGE_LINES * label.fontMetrics().lineSpacing() + 4)
    area.setWidget(label)
    column.insertWidget(k, area)
    return area


def _tail(column: QVBoxLayout, area: Optional[QWidget]) -> int:
    """Where the message and the buttons at the foot of the column start."""
    k = column.count()
    while k:
        item = column.itemAt(k - 1)
        w = item.widget()
        if not (item.spacerItem() is not None or isinstance(w, QDialogButtonBox)
                or (area is not None and w is area)):
            break
        k -= 1
    return k


def _height(column: QVBoxLayout) -> int:
    """The least height the column can be given, with its texts wrapped."""
    column.activate()
    least = column.totalMinimumSize()
    need = least.height()
    if column.hasHeightForWidth():
        need = max(need, column.heightForWidth(max(least.width(), 1)))
    return need


def _scroll(column: QVBoxLayout, tail: int) -> None:
    body = QWidget()
    inner = QVBoxLayout(body)
    inner.setContentsMargins(0, 0, 0, 0)
    inner.setSpacing(column.spacing())
    for _ in range(tail):
        stretch = column.stretch(0)
        item = column.takeAt(0)
        if item.widget() is not None:
            inner.addWidget(item.widget(), stretch)
        elif item.layout() is not None:
            inner.addLayout(item.layout(), stretch)
        else:
            inner.addItem(item)
    area = _Body()
    area.setObjectName("dialog_body")
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidgetResizable(True)
    area.setMinimumHeight(200)
    area.setWidget(body)
    column.insertWidget(0, area, 1)


def fit(dialog: QDialog, at_least: QSize, column: Optional[QVBoxLayout] = None) -> None:
    """Open ``dialog`` at what its content asks for, within the screen, with its
    buttons always in sight (see the module's notes). ``column`` is the layout that
    holds the form, its message and the buttons: the dialog's own if it is not given."""
    column = dialog.layout() if column is None else column
    area = _fix_message(dialog, column)
    if _height(column) > TALLEST:
        _scroll(column, _tail(column, area))
    watch(dialog)
    open_at_content_size(dialog, at_least)
    hold_wrapped_height(dialog)
    screen = dialog.screen()
    if screen is not None:
        most = screen.availableGeometry().height() - WINDOW_FRAME
        if dialog.height() > most:
            dialog.resize(dialog.width(), max(most, dialog.minimumHeight()))


# ------------------------------------------------------------------ the rows (D13)
def _label_of(form: QFormLayout, field: QWidget) -> Optional[QWidget]:
    return form.labelForField(field)


def row_on(form: QFormLayout, field: QWidget, on: bool, why: str = "") -> None:
    """Enable the row of ``field``, or disable it with its label, its tooltip saying
    ``why``. The tooltip it had comes back with it."""
    told = field.property("tooltip_of_its_own")
    if told is None:
        told = field.toolTip()
        field.setProperty("tooltip_of_its_own", told)
    for w in (field, _label_of(form, field)):
        if w is not None:
            w.setEnabled(on)
            w.setToolTip(told if on else why)


def item_on(combo: QComboBox, data, on: bool, why: str = "") -> None:
    """Enable an item of a drop-down list, or disable it with its reason."""
    k = combo.findData(data)
    item = combo.model().item(k)
    item.setEnabled(on)
    item.setToolTip("" if on else why)


# ------------------------------------------------------- what is not a number (D15)
def name_of(dialog: QWidget, field: QWidget) -> str:
    """The label of ``field`` in the forms of the dialog, without its colon."""
    for form in dialog.findChildren(QFormLayout):
        w = form.labelForField(field)
        if isinstance(w, QLabel) and w.text():
            return w.text().strip().rstrip(":")
    return field.accessibleName() or field.objectName()


def _say(dialog, text: str) -> None:
    label = message_label(dialog)
    if label is not None:
        label.setText(text)


def _say_wrong(dialog, text: str) -> None:
    """What a check found as it was typed; with nothing, only what a check said
    before goes: another message stays."""
    label = message_label(dialog)
    if label is None:
        return
    if text or (label.text() and label.text() == label.property("said_by_a_check")):
        label.setText(text)
    label.setProperty("said_by_a_check", text)


def _edit_problem(dialog, edit: KeptEdit) -> str:
    what = edit.problem() if edit.isEnabled() else ""
    return f"{name_of(dialog, edit)}: {what}" if what else ""


def number_columns(table: QTableWidget) -> set:
    """The columns of ``table`` that hold numbers, as its dialog said with
    ``numbers_in``; none if it did not."""
    return set(table.property("number_columns") or ())


def numbers_in(table: QTableWidget, *columns: int, needed: tuple = ()) -> None:
    """Say which columns of ``table`` hold numbers, and which of them cannot be left
    empty: they are checked as they are typed."""
    table.setProperty("number_columns", list(columns))
    table.setProperty("needed_columns", list(needed))


def _table_problem(table: QTableWidget, row: int, col: int) -> str:
    item = table.item(row, col)
    if item is None or not item.flags() & Qt.ItemFlag.ItemIsEditable \
            or table.cellWidget(row, col) is not None:
        return ""
    needed = col in (table.property("needed_columns") or ())
    what = cell_problem(item.text(), needed)
    if not what:
        return ""
    head, side = table.horizontalHeaderItem(col), table.verticalHeaderItem(row)
    name = head.text() if head is not None else str(col + 1)
    line = side.text() if side is not None and side.text() else str(row + 1)
    return tr("Row %s, column «%s»: %s") % (line, name, what)


def _check_cell(dialog, table: QTableWidget, item) -> None:
    """Mark a cell as it is typed, and say what is wrong in it."""
    if item.column() not in number_columns(table):
        return
    wrong = _table_problem(table, item.row(), item.column())
    table.blockSignals(True)
    try:
        if wrong:
            item.setBackground(QColor(WRONG))
            item.setForeground(QColor("#000000"))
        elif item.data(Qt.ItemDataRole.BackgroundRole) is not None:
            item.setData(Qt.ItemDataRole.BackgroundRole, None)
            item.setData(Qt.ItemDataRole.ForegroundRole, None)
        item.setToolTip(wrong)
    finally:
        table.blockSignals(False)
    table.viewport().update()
    _say_wrong(dialog, wrong)


def _points_problem(box: QPlainTextEdit) -> str:
    check = getattr(box, "check", None)
    return check() if check is not None and box.isEnabled() else ""


def wrong_number(dialog: QWidget) -> str:
    """What the first box, cell or line of the dialog that does not hold the number it
    should says, and the focus on it; empty if all of them do."""
    for edit in dialog.findChildren(KeptEdit):
        text = _edit_problem(dialog, edit)
        if text:
            edit.setFocus()
            return text
    for table in dialog.findChildren(QTableWidget):
        if not table.isEnabled():
            continue
        for row in range(table.rowCount()):
            for col in sorted(number_columns(table)):
                text = _table_problem(table, row, col)
                if text:
                    table.setCurrentCell(row, col)
                    return text
    for box in dialog.findChildren(QPlainTextEdit):
        text = _points_problem(box)
        if text:
            box.setFocus()
            return text
    return ""


def not_a_number(dialog: QWidget) -> None:
    """Say which box does not hold a number: what a dialog does when it is accepted
    and reading it found one."""
    _say(dialog, wrong_number(dialog) or tr("A box does not hold a number."))


class _Watch(QObject):
    """The checks of a dialog as it is typed."""

    def __init__(self, dialog: QWidget):
        super().__init__(dialog)
        self.setObjectName("number_watch")

    def edit(self, edit: KeptEdit) -> None:
        dialog = self.parent()
        edit.mark_wrong()
        _say_wrong(dialog, _edit_problem(dialog, edit))

    def cell(self, table: QTableWidget, item) -> None:
        _check_cell(self.parent(), table, item)

    def points(self, box: QPlainTextEdit) -> None:
        _say_wrong(self.parent(), _points_problem(box))


def following(dialog: QWidget, do: Callable) -> Callable:
    """``do``, that leaves in ``dialog.model`` the model it gives: a dialog that stays
    open after Apply compares with what is now, not with what was when it opened, or
    a value put back would not be written. ``dialog.again()`` gives the model; the
    window sets it."""
    def run(op: str, **kwargs):
        got = do(op, **kwargs)
        again = getattr(dialog, "again", None)
        if again is not None:
            dialog.model = again()
        return got
    return run


def commit_cells(dialog: QWidget) -> None:
    """What is being typed in a cell, written in it: a button pressed with the editor
    of the cell open would read the cell as it was (spec 040, D18; I-78)."""
    for table in dialog.findChildren(QTableWidget):
        if table.state() == QTableWidget.State.EditingState:
            at = table.currentIndex()
            table.setCurrentIndex(QModelIndex())         # Qt commits and closes the editor
            table.setCurrentIndex(at)


def watch(dialog: QWidget) -> None:
    """Check the numbers of the dialog as they are typed. ``textEdited`` is what a
    person types, never what the dialog fills in."""
    if dialog.findChild(_Watch, "number_watch") is not None:
        return
    w = _Watch(dialog)
    for edit in dialog.findChildren(KeptEdit):
        edit.textEdited.connect(lambda _t, e=edit: w.edit(e))
    for table in dialog.findChildren(QTableWidget):
        if number_columns(table):
            table.itemChanged.connect(lambda item, t=table: w.cell(t, item))
    for box in dialog.findChildren(QPlainTextEdit):
        if getattr(box, "check", None) is not None:
            box.textChanged.connect(lambda b=box: w.points(b) if b.hasFocus() else None)
    if dialog.findChildren(QTableWidget):
        for button in dialog.findChildren(QAbstractButton):
            button.pressed.connect(lambda: commit_cells(dialog))


# ----------------------------------------------------- what is not applied (D14)
def typed(widget: QWidget, without: tuple = ()) -> tuple:
    """What the boxes, the lists and the tables of ``widget`` hold, to compare."""
    out = []
    for w in widget.findChildren(QWidget):
        if any(w is x or x.isAncestorOf(w) for x in without):
            continue
        if isinstance(w, QLineEdit):
            if not isinstance(w.parent(), (QAbstractSpinBox, QComboBox)):
                out.append(w.text())
        elif isinstance(w, QAbstractSpinBox):
            out.append(w.text())
        elif isinstance(w, QComboBox):
            out.append(w.currentText())
        elif isinstance(w, QPlainTextEdit):
            out.append(w.toPlainText())
        elif isinstance(w, QTableWidget):
            out.append(tuple((i.text(), str(i.checkState())) if i is not None else None
                             for r in range(w.rowCount()) for c in range(w.columnCount())
                             for i in (w.item(r, c),)))
        elif isinstance(w, QGroupBox) and w.isCheckable():
            out.append(w.isChecked())
        elif isinstance(w, QAbstractButton) and w.isCheckable():
            out.append(w.isChecked())
    return tuple(out)


APPLY, DISCARD, CANCEL = "apply", "discard", "cancel"


def ask_unapplied(dialog: QWidget, name: str) -> str:
    """«Apply», «Discard changes» or «Cancel», once (the guide, §9)."""
    box = QMessageBox(dialog)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(dialog.windowTitle())
    box.setText(tr("The changes of %s are not applied.") % name if name
                else tr("The changes are not applied."))
    apply = box.addButton(tr("Apply"), QMessageBox.ButtonRole.AcceptRole)
    drop = box.addButton(tr("Discard changes"), QMessageBox.ButtonRole.DestructiveRole)
    cancel = box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(apply)
    box.setEscapeButton(cancel)
    box.exec()
    return {apply: APPLY, drop: DISCARD}.get(box.clickedButton(), CANCEL)


class Unapplied:
    """A dialog (it goes before ``QDialog`` in the bases) that asks before it loses
    what was typed. It calls ``mark`` once it has filled its boxes, and gives
    ``apply_typed`` (apply; False, and said, if it was refused), ``chooser`` (the list
    that chooses what is shown, which is no change) and ``typed_name`` (whose changes
    they are)."""

    #: what was asked, for a test to answer without a window
    ask: Callable = staticmethod(ask_unapplied)
    _mark: Optional[tuple] = None
    #: the item shown of the list that chooses it (``turn_combo``)
    _at: Optional[int] = None

    def chooser(self) -> tuple:
        return ()

    def typed_name(self) -> str:
        return ""

    def typed_more(self) -> tuple:
        """What it holds that is not in a box (a colour)."""
        return ()

    def apply_typed(self) -> bool:
        raise NotImplementedError

    def discard(self) -> None:
        """Leave what was typed: a dialog that stays open shows what is kept."""
        self.forget()

    def _typed(self) -> tuple:
        return typed(self, self.chooser()) + self.typed_more()

    def mark(self) -> None:
        self._mark = self._typed()

    def forget(self) -> None:
        """Nothing is shown that could be lost."""
        self._mark = None

    def unapplied(self) -> bool:
        return self._mark is not None and self._typed() != self._mark

    def settle(self) -> bool:
        """True if what is shown can be left: nothing was changed, or it was applied,
        or it was discarded."""
        if not self.unapplied():
            return True
        answer = self.ask(self, self.typed_name())
        if answer == APPLY:
            return self.apply_typed()
        if answer == DISCARD:
            self.discard()
            return True
        return False

    def turn_to(self, k: int) -> None:
        """Another row of ``self.list`` was chosen: shown if what was typed in the one
        before can be left, and the list goes back to that one if not. The dialog
        gives ``shown_row`` and ``_show(row)``."""
        self._row(self.shown_row())                      # what is applied is that one
        if self.settle():
            self._row(k)
            self._show(k)

    def _row(self, k: int) -> None:
        self.list.blockSignals(True)
        self.list.setCurrentRow(k)
        self.list.blockSignals(False)

    def reject(self) -> None:
        """Esc and the cross of the window."""
        if self.settle():
            super().reject()

    def turn_combo(self, combo: QComboBox) -> None:
        """Another item of ``combo``, which chooses what is shown, was chosen: as
        ``turn_to``, for a dialog that closes when it applies. It gives
        ``show_chosen``."""
        k = combo.currentIndex()
        if self._at is not None and k != self._at:
            combo.blockSignals(True)
            combo.setCurrentIndex(self._at)
            left = self.settle()
            combo.setCurrentIndex(k if left else self._at)
            combo.blockSignals(False)
            if not left:
                return
        self._at = k
        self.show_chosen()

    def dismiss(self) -> None:
        """The button Cancel: it says what it does, and asks nothing."""
        self.forget()
        super().reject()
