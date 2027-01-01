# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
A number of a dialog (spec 006, T24 and T26): kept in SI, shown in the
model's units (``gui.units``) with the unit in the box; a value the user did
not touch is given back exactly as it was, not through the rounding of what
is shown. A value that may be missing (E and nu until given, D16) shows
``none_text`` at the box's minimum and gives None there.

Author: Samuel Sáez López
"""
from __future__ import annotations

import math
import re
from typing import Optional

from ogr_core.units import Quantity as Q
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (QLineEdit, QPlainTextEdit, QStyledItemDelegate, QTableWidget,
                               QTableWidgetItem)

from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_ui.widgets import NumberBox

from ...model import model as md
from .. import units


#: the figures a number of a dialog shows at least (spec 040, D4)
FIGURES = 3
#: the most decimals a box takes
MOST_DECIMALS = 17


def decimals_for(value: float, decimals: int) -> int:
    """The decimals that show ``value`` with ``FIGURES`` right figures, and never
    fewer than ``decimals`` (spec 040, D4): an E of 1e-5 is not «0.000». A value
    that ``decimals`` already shows so keeps them (5, as «5.000»)."""
    if not value or not math.isfinite(value):
        return decimals
    while decimals < MOST_DECIMALS and abs(round(value, decimals) - value) > \
            0.5 * 10.0 ** (1 - FIGURES) * abs(value):
        decimals += 1
    return decimals


class DecimalBox(NumberBox):
    """The number box of the dialogs: a decimal point, and only a point,
    whatever the language and the machine's locale, a comma refused as it is
    typed (D12, modified by the owner on 2026-11-28): OGR GUI's ``NumberBox``
    since 0.2.0 (Qt's own follows the machine's locale, and with Spain's took
    «2.5» as 25). Here with more decimals than asked where the value needs them
    to be seen (``decimals_for``, spec 040, D4)."""

    def __init__(self, parent=None, scientific: bool = False):
        self._asked = 2                                  # Qt's own default
        super().__init__(parent, scientific)

    def setDecimals(self, decimals: int) -> None:  # noqa: N802 (Qt API)
        self._asked = decimals
        super().setDecimals(decimals)

    def setValue(self, value: float) -> None:  # noqa: N802 (Qt API)
        need = decimals_for(value, self._asked)
        if need != self.decimals():
            super().setDecimals(need)
        super().setValue(value)

    def textFromValue(self, value: float) -> str:  # noqa: N802 (Qt API)
        if self._scientific:
            return super().textFromValue(value)
        return format_number(value, decimals_for(value, self.decimals()))


class Number:
    def __init__(self, m: md.Model, value: Optional[float], q: Q, decimals: int = 3,
                 lo: float = -1e12, hi: float = 1e12, none_text: Optional[str] = None):
        self.m, self.si, self.q, self.none_text = m, value, q, none_text
        self.box = DecimalBox()
        self.box.setRange(lo, hi)
        self.box.setDecimals(decimals)
        self.box.setStepType(NumberBox.StepType.AdaptiveDecimalStepType)
        if none_text:
            self.box.setSpecialValueText(none_text)
        label = units.label(m, q)
        if label:
            self.box.setSuffix(" " + label)
        self.box.setValue(lo if value is None else units.to_user_value(m, value, q))
        self.shown = self.box.value()

    def value(self) -> Optional[float]:
        v = self.box.value()
        if v == self.shown:
            return self.si                                  # not touched: as it was
        if self.none_text and v == self.box.minimum():
            return None
        return units.from_user_value(self.m, v, self.q)

    def set(self, value: Optional[float]) -> None:
        """Show another kept value (another material in the same dialog)."""
        self.si = value
        self.box.setValue(self.box.minimum() if value is None
                          else units.to_user_value(self.m, value, self.q))
        self.shown = self.box.value()


class KeptBox(DecimalBox):
    """A number box of a value kept in SI and shown in the unit of the
    magnitude ``measure`` (``units.measure``); not touched, ``si()`` gives the
    value back as it was. ``low`` and ``high`` are of the unit shown."""

    def __init__(self, m: md.Model, value: float, low: float, high: float, decimals: int = 6,
                 measure: str = "", suffix: bool = True):
        super().__init__()
        self.factor, unit = units.measure(m, measure)
        self.setDecimals(decimals)
        self.setRange(low, high)
        if suffix and unit:
            self.setSuffix(" " + unit)
        self.put(value)

    def put(self, value: float) -> None:
        self.kept = value
        self.setValue(value * self.factor)
        self.mark = self.value()

    def si(self) -> float:
        return self.kept if self.value() == self.mark else self.value() / self.factor


#: a whole number, and a number with a point as its decimal mark (D12)
_WHOLE = re.compile(r"[+-]?[0-9]+")
_NUMBER = re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")


def cell_problem(text: str, needed: bool = False, whole: bool = False) -> str:
    """What is wrong in a number as it is typed (spec 040, D15), or nothing."""
    text = text.strip()
    if not text:
        return tr("a number is needed") if needed else ""
    if (_WHOLE if whole else _NUMBER).fullmatch(text):
        return ""
    if whole and _NUMBER.fullmatch(text):
        return tr("«%s» is not a whole number") % text
    if "," in text and _NUMBER.fullmatch(text.replace(",", ".")):
        return tr("«%s»: the decimal mark is a point") % text
    return tr("«%s» is not a number") % text


class KeptEdit(QLineEdit):
    """A text box of a value kept in SI and shown times ``factor`` (spec 040,
    D4); not touched, it gives the value back as it was (``units.Kept``). It is
    checked as it is typed (D15; ``frame.watch``): ``needed`` if it cannot be left
    empty, ``whole`` if it is a count."""

    def __init__(self, value: Optional[float] = None, factor: float = 1.0, parent=None,
                 needed: bool = False, whole: bool = False):
        super().__init__(parent)
        self.needed, self.whole = needed, whole
        self.put(value, factor)

    def put(self, value: Optional[float], factor: float = 1.0) -> None:
        self.kept = units.Kept(value, factor)
        self.setText(self.kept.text)

    def setText(self, text: str) -> None:  # noqa: N802 (Qt API)
        super().setText(text)
        self.mark_wrong()

    def problem(self) -> str:
        """What is wrong in what it holds, or nothing."""
        return cell_problem(self.text(), self.needed, self.whole)

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """One that is disabled asks for nothing: no red border (spec 040, D40)."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self.mark_wrong()

    def mark_wrong(self) -> None:
        """A border of its own while it does not hold a number."""
        wrong = bool(self.problem()) and self.isEnabled()
        if wrong != bool(self.property("wrong")):
            self.setProperty("wrong", wrong)
            self.setStyleSheet("QLineEdit { border: 2px solid #c62828; }" if wrong else "")

    def read(self, empty: bool = True) -> Optional[float]:
        """The value in SI (ValueError when it is not a number)."""
        return self.kept.read(self.text(), empty)


class KeptCells:
    """The cells of a table that hold values kept in SI, as ``KeptEdit``."""

    def __init__(self, table: QTableWidget):
        self.table, self.kept = table, {}

    def put(self, row: int, col: int, value: Optional[float], factor: float = 1.0) -> None:
        kept = self.kept[row, col] = units.Kept(value, factor)
        self.table.setItem(row, col, QTableWidgetItem(kept.text))
        # its column holds numbers: checked as it is typed (``frame.watch``)
        held = list(self.table.property("number_columns") or ())
        if col not in held:
            self.table.setProperty("number_columns", held + [col])

    def read(self, row: int, col: int, empty: bool = True) -> Optional[float]:
        """The value in SI (ValueError when it is not a number)."""
        item = self.table.item(row, col)
        return self.kept[row, col].read("" if item is None else item.text(), empty)


class PointsEdit(QPlainTextEdit):
    """A box of points, one per line: as many numbers in each as ``names`` has,
    separated by commas, semicolons, tabs or spaces, as Paste takes them (spec
    040, D15). The decimal mark is a point (D12), so «0,5, 1» is three numbers,
    and is refused naming its line."""

    def __init__(self, *names: str, parent=None):
        super().__init__(parent)
        self.names = names

    def points(self) -> list[list[float]]:
        """The points (``coordinates.TableError``, saying the line, if one is not
        well given)."""
        from .coordinates import TableError
        out = []
        for k, line in enumerate(self.toPlainText().splitlines()):
            if not line.strip():
                continue
            values = re.split(r"\s*[,;]\s*|\s+", line.strip())
            if len(values) != len(self.names):
                raise TableError(tr("Line %d: it has %d values, and a point has %d (%s).") % (
                    k + 1, len(values), len(self.names), ", ".join(self.names)))
            for name, v in zip(self.names, values):
                what = cell_problem(v, needed=True)
                if what:
                    raise TableError(tr("Line %d, %s: %s") % (k + 1, name, what))
            out.append([float(v) for v in values])
        return out

    def check(self) -> str:
        """What is wrong in the first line that is, or nothing."""
        from .coordinates import TableError
        try:
            self.points()
        except TableError as err:
            return str(err)
        return ""


def fixed_item(text: str) -> QTableWidgetItem:
    """A cell that is read, not written."""
    item = QTableWidgetItem(text)
    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


class WholeCellCheck(QStyledItemDelegate):
    """A cell with a tick alone: a click anywhere in it, or the space bar, changes
    it, not only one on the small square (spec 040, D18; I-49)."""

    def editorEvent(self, event, model, option, index) -> bool:  # noqa: N802 (Qt API)
        if not index.flags() & Qt.ItemFlag.ItemIsUserCheckable \
                or not index.flags() & Qt.ItemFlag.ItemIsEnabled:
            return False
        kind = event.type()
        if kind == QEvent.Type.MouseButtonRelease:
            if event.button() != Qt.MouseButton.LeftButton \
                    or not option.rect.contains(event.position().toPoint()):
                return False
        elif kind != QEvent.Type.KeyPress or event.key() != Qt.Key.Key_Space:
            return kind == QEvent.Type.MouseButtonDblClick
        role = Qt.ItemDataRole.CheckStateRole
        on = Qt.CheckState(index.data(role)) == Qt.CheckState.Checked
        return model.setData(index, Qt.CheckState.Unchecked if on else Qt.CheckState.Checked, role)


class KeptItem(QTableWidgetItem):
    """A cell of a value kept in SI that goes with its row when the rows of the
    table are inserted and removed; ``read_item`` reads it."""

    def __init__(self, value: Optional[float], factor: float = 1.0):
        self.kept = units.Kept(value, factor)
        super().__init__(self.kept.text)


def read_item(item: Optional[QTableWidgetItem], factor: float) -> Optional[float]:
    """The value in SI of a cell, of ``KeptItem`` or one typed in an empty row;
    None when it is empty (TableError when it is not a number)."""
    from .coordinates import TableError
    if item is None:
        return None
    kept = item.kept if isinstance(item, KeptItem) else units.Kept(None, factor)
    try:
        return kept.read(item.text())
    except ValueError:
        raise TableError(item.text().strip()) from None
