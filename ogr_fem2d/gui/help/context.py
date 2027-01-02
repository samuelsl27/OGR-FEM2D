# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
F1 in a dialog opens the page of what it sets (spec 032, D8; RF-6, H2).

The window of the model has F1 as the shortcut of Help > Help Topics; a
dialog is a window of its own, where that shortcut does not reach. One
event filter, installed in the application by the first window of the model
and shared by every later one, sees F1 pressed in any other window of the
program: if the window's class is in ``DIALOG_TOPICS`` it opens that page,
and any other dialog opens the start; the help's own window and the windows
of the model are left alone. A test holds every dialog of ``gui/dialogs``
to this table. No dialog had to change.

The help opened from a dialog is a help window **of that dialog** (a modal
dialog blocks every window but its own children): it closes with it, and it
is opened by the window of the model the dialog belongs to.

**One filter for the whole application** (v0.0.174). From v0.0.145 to
v0.0.173 every window of the model installed a filter of its own, and every
event of every object of the program went through a call to Python for
each: in the suite, where the windows the tests close stay alive until the
end of the run, the first reading of the calculation's window took 0.3 to
0.6 s with hundreds of them (in the CI of OGR Core and in this program's,
on Linux and on Windows), and 5 ms with the same windows and no filters.
The filter now finds the window of the model from the window where F1 was
pressed; before, the window made last answered for every dialog.

Author: Samuel Sáez López
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QDialog

#: the class of a dialog or window -> the key of its page
DIALOG_TOPICS = {
    # the model, the mesh, the calculation
    "ProjectSettingsDialog": "model", "CoordinatesDialog": "model", "ImportReportDialog": "model",
    # spec 037 (D9, D10): the editing of the boundaries selected
    "OffsetDialog": "model", "RotateDialog": "model", "ScaleDialog": "model",
    "ExternalAroundDialog": "model", "DivisionsDialog": "mesh",
    "ConvertDialog": "model", "EditCoordinatesDialog": "model", "SelectionFilterDialog": "model",
    # spec 037 (D15, D16): the display options and the limits
    "DisplayOptionsDialog": "model", "LimitsDialog": "model", "ValuesDialog": "model",
    "MeshSetupDialog": "mesh", "SolverSettingsDialog": "compute", "ComputeWindow": "compute",
    "ProblemsDialog": "compute",
    # materials and laws
    "MaterialsDialog": "calc-plastic", "VariationsDialog": "calc-elastic",
    "LaboratoryDialog": "calc-advanced", "JointShearDialog": "calc-advanced", "UbiquitousDialog": "calc-advanced",
    # stages, loads, conditions
    "FieldStressDialog": "calc-stages", "LoadDialog": "calc-stages", "ImposeDialog": "calc-stages",
    "SpringDialog": "calc-stages",
    "StageFactorsDialog": "calc-stages", "RelaxationDialog": "calc-stages",
    "StageSummaryDialog": "calc-stages",
    # the strength reduction
    "SsrSettingsDialog": "calc-ssr", "SeismicDialog": "calc-ssr", "CrackWaterDialog": "calc-ssr",
    # the water
    "HydraulicDialog": "calc-water", "WaterMaterialsDialog": "calc-water",
    "WaterSettingsDialog": "calc-water", "WaterGridDialog": "calc-water",
    "HydraulicPropertyDialog": "calc-water", "FlowConditionDialog": "calc-water",
    "FlowConditionsDialog": "calc-water", "FlowSettingsDialog": "calc-water",
    "DischargeSectionsDialog": "calc-water", "FlowRunDialog": "calc-water",
    "DrainageDialog": "calc-consolidation", "ConsolidationDialog": "calc-consolidation",
    # the supports
    "LinerPropertiesDialog": "calc-supports", "LinersDialog": "calc-supports",
    "BoltPropertiesDialog": "calc-supports", "BoltPatternDialog": "calc-supports",
    "BoltsDialog": "calc-supports", "InterfaceDialog": "calc-supports",
    "InterfacesDialog": "calc-supports", "PileDialog": "calc-supports",
    "PilesDialog": "calc-supports", "InfiniteDialog": "calc-supports",
    # the joints
    "JointPropertiesDialog": "calc-joints", "JointsDialog": "calc-joints",
    "JointNetworksDialog": "calc-joints",
    # the dynamic analysis, the heat, the probabilistic analysis
    "DynamicSettingsDialog": "calc-dynamic",
    "TimeFunctionsDialog": "calc-dynamic", "HistoryPointsDialog": "calc-dynamic",
    "DynamicLoadsDialog": "calc-dynamic", "DynamicBoundariesDialog": "calc-dynamic",
    "NaturalFrequenciesDialog": "calc-dynamic",
    "ThermalSettingsDialog": "calc-thermal", "ThermalPropertyDialog": "calc-thermal",
    "ThermalConditionDialog": "calc-thermal", "ThermalConditionsDialog": "calc-thermal",
    "HeatSectionsDialog": "calc-thermal", "HeatTextDialog": "calc-thermal",
    "TemperatureGridsDialog": "calc-thermal", "ClimatesDialog": "calc-thermal",
    "StatisticsSettingsDialog": "calc-statistics", "RandomVariablesDialog": "calc-statistics",
    # the interpretation
    "InterpretWindow": "interpret", "QueryWindow": "interpret", "BoundaryQueryDialog": "interpret",
    "LinerForcesDialog": "calc-supports", "BoltForcesDialog": "calc-supports",
    "SupportsDialog": "calc-supports", "JointValuesDialog": "calc-joints",
    # spec 040 (D33, D36)
    "VolumeLossDialog": "interpret", "SupportStatistics": "calc-statistics",
    "HistoryDialog": "calc-dynamic",
    # spec 037 (D12 to D14): the deformed shape, the reference stage and the charts
    "DeformationScaleDialog": "interpret", "ReferenceStageDialog": "interpret",
    "ChartWindow": "interpret",
    "ContourOptionsDialog": "interpret",                              # of OGR-GUI
    "StagesTableDialog": "model",                                     # spec 037, D19
}


def topic_for(window) -> Optional[str]:
    """The page F1 opens from ``window``: its class's (or a base's), the
    start for any other dialog, None for anything else."""
    for cls in type(window).__mro__:
        if cls.__name__ in DIALOG_TOPICS:
            return DIALOG_TOPICS[cls.__name__]
    return "start" if isinstance(window, QDialog) else None


def main_of(window):
    """The window of the model ``window`` belongs to: itself, or the first
    of its parents that is one; for a window of nobody's, one of the windows
    of the model shown, the last; None if there is none."""
    from ..main_window import MainWindow
    w = window
    while w is not None:
        if isinstance(w, MainWindow):
            return w
        w = w.parentWidget()
    shown = MainWindow.open_windows()
    return shown[-1] if shown else None


class F1Filter(QObject):
    """F1 in a window of the program other than a model's and the help's:
    one for the whole application, however many windows are open."""

    def eventFilter(self, watched, event):  # noqa: N802 - Qt's name
        if event.type() != QEvent.Type.KeyPress or event.key() != Qt.Key.Key_F1:
            return False
        window = QApplication.activeWindow()
        if window is None:
            return False
        from . import HelpWindow
        if isinstance(window, HelpWindow):
            return False
        main = main_of(window)
        if main is None or window is main:
            return False
        key = topic_for(window)
        if key is None:
            return False
        main.help_at(key, window)
        return True


#: the application's filter, made by the first window of the model
_FILTER: Optional[F1Filter] = None


def install() -> F1Filter:
    """The application's filter: installed the first time a window of the
    model is made, and the same one for every window after it (it finds the
    window of the model from the window where F1 was pressed)."""
    global _FILTER
    import shiboken6
    if _FILTER is None or not shiboken6.isValid(_FILTER):
        app = QApplication.instance()
        _FILTER = F1Filter(app)
        app.installEventFilter(_FILTER)
    return _FILTER
