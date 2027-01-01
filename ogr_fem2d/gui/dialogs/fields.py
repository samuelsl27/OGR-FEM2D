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
from typing import Optional

from ogr_core.units import Quantity as Q
from PySide6.QtWidgets import QLineEdit, QTableWidget, QTableWidgetItem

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


class KeptEdit(QLineEdit):
    """A text box of a value kept in SI and shown times ``factor`` (spec 040,
    D4); not touched, it gives the value back as it was (``units.Kept``)."""

    def __init__(self, value: Optional[float] = None, factor: float = 1.0, parent=None):
        super().__init__(parent)
        self.put(value, factor)

    def put(self, value: Optional[float], factor: float = 1.0) -> None:
        self.kept = units.Kept(value, factor)
        self.setText(self.kept.text)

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

    def read(self, row: int, col: int, empty: bool = True) -> Optional[float]:
        """The value in SI (ValueError when it is not a number)."""
        item = self.table.item(row, col)
        return self.kept[row, col].read("" if item is None else item.text(), empty)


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
