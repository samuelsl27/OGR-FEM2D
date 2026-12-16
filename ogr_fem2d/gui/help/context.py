# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
F1 in a dialog opens the page of what it sets (spec 032, D8; RF-6, H2).

The window of the model has F1 as the shortcut of Help > Help Topics; a
dialog is a window of its own, where that shortcut does not reach. One
event filter, installed in the application by the window of the model and
owned by it (it goes with the window), sees F1 pressed in any other window
of the program: if the window's class is in ``DIALOG_TOPICS`` it opens that
page, and any other dialog opens the start; the help's own window and the
window of the model are left alone. A test holds every dialog of
``gui/dialogs`` to this table. No dialog had to change.

The help opened from a dialog is a help window **of that dialog** (a modal
dialog blocks every window but its own children): it closes with it.

Author: Samuel Sáez López (UPCT)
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
    "ConvertDialog": "model", "EditCoordinatesDialog": "model", "SelectionFilterDialog": "model",
    # spec 037 (D15, D16): the display options and the limits
    "DisplayOptionsDialog": "model", "LimitsDialog": "model", "ValuesDialog": "model",
    "MeshSetupDialog": "mesh", "SolverSettingsDialog": "compute", "ComputeWindow": "compute",
    # materials and laws
    "MaterialsDialog": "calc-plastic", "VariationsDialog": "calc-elastic",
    "LaboratoryDialog": "calc-advanced", "UbiquitousDialog": "calc-advanced",
    # stages, loads, conditions
    "FieldStressDialog": "calc-stages", "LoadDialog": "calc-stages", "ImposeDialog": "calc-stages",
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
    "StageTimesDialog": "calc-consolidation", "DrainageDialog": "calc-consolidation",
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
    "DynamicSettingsDialog": "calc-dynamic", "DynamicStagesDialog": "calc-dynamic",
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
    "HistoryDialog": "calc-dynamic",
    # spec 037 (D12 to D14): the deformed shape, the reference stage and the charts
    "DeformationScaleDialog": "interpret", "ReferenceStageDialog": "interpret",
    "ChartWindow": "interpret",
    "StagesTableDialog": "model",                                     # spec 037, D19
}


def topic_for(window) -> Optional[str]:
    """The page F1 opens from ``window``: its class's (or a base's), the
    start for any other dialog, None for anything else."""
    for cls in type(window).__mro__:
        if cls.__name__ in DIALOG_TOPICS:
            return DIALOG_TOPICS[cls.__name__]
    return "start" if isinstance(window, QDialog) else None


class F1Filter(QObject):
    """F1 in a window of the program other than the model's and the help's."""

    def __init__(self, main):
        super().__init__(main)
        self.main = main

    def eventFilter(self, watched, event):  # noqa: N802 - Qt's name
        if event.type() != QEvent.Type.KeyPress or event.key() != Qt.Key.Key_F1:
            return False
        window = QApplication.activeWindow()
        if window is None or window is self.main:
            return False
        from . import HelpWindow
        if isinstance(window, HelpWindow):
            return False
        key = topic_for(window)
        if key is None:
            return False
        self.main.help_at(key, window)
        return True


def install(main) -> F1Filter:
    """The filter of ``main``, installed in the application (it goes with
    ``main``: a deleted QObject leaves the application's filters)."""
    f = F1Filter(main)
    QApplication.instance().installEventFilter(f)
    return f
