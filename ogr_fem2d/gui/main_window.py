# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The main window of OGR FEM2D (spec 006, T20; RF-13, RF-21; D4, D13).

* **the actions**, one registry (``_mk``, as OGR Slip2D's): each with its
  text through ``tr()``, its icon and shortcut of the suite, and an entry
  in ``inventory`` (the operation it calls, or why none);
* **the menus** in the order of the work (``menus.ORDER``); those of later
  phases with one disabled entry that says when they come (D4), through
  ``ogr_ui.disabled_reasons``, which shows the reason of a disabled entry
  on the status bar;
* **the model** is the session's (``session.Session``): the window calls
  operations and draws again when the session says something changed. The
  title says the model, its file, whether it has unsaved changes, and the
  kind of analysis (the reference program let one forget it, P17);
* what asks the user (a file to open, discarding changes) is a method of
  its own (``ask_open_path``, ``confirm_discard``), so that a test drives
  the window without a modal dialog.

Author: Samuel Sáez López
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QApplication, QDialog, QInputDialog, QLabel, QMainWindow,
                               QMenu, QMessageBox, QStackedWidget, QTabBar, QVBoxLayout, QWidget)

from ogr_core.api import OgrApiError
from ogr_core.units import Quantity as Q
from ogr_ui import disabled_reasons
from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_ui.resources.icons import icon
from ogr_ui.user_prefs import Preferences
from ogr_ui.widgets.status_bar import OgrStatusBar

from ..api.ops.project import mesh_state
from ..model import model as md
from . import i18n as fem_i18n
from . import files, menus, navigation, problems, units
from .canvas import controller as tc
from .canvas import tools as ct
from .assign_panel import AssignPanel
from .canvas.view import ModelView
from .dialogs.mesh_setup import guaranteed_angle
from .session import Session

FILE_FILTER = "OGR FEM2D (*.ogrfem2d);;OGR Slip2D (*.ogr);;DXF (*.dxf)"

#: where the language and the theme are kept on this machine (ogr_ui; a
#: test run gives it a folder of its own, OGR_SETTINGS_DIR)
PREFERENCES = Preferences("OGR FEM2D", "ogr-fem2d")
#: the recent models, in the same settings (T28)
RECENT_KEY, RECENT_MAX = "recent_files", 8

#: the restraints, as the menus name them
RESTRAINT_NAMES = {md.X: "Restrained in X", md.Y: "Restrained in Y",
                   md.XY: "Restrained in X and Y", md.FREE: "Free (no restraint)",
                   md.SIDES_BASE: "Sides fixed in X, base in X and Y, surface free (all fixed with a constant field)",
                   md.INFINITE: "Infinite (Displacements > Infinite Boundary...)"}


#: the windows opened with File > New Window, kept alive until they close
_OPEN: list = []


class MainWindow(QMainWindow):
    def __init__(self, session: Optional[Session] = None, parent=None):
        super().__init__(parent)
        fem_i18n.install()
        self.session = session if session is not None else Session()
        #: the folders last used to open and save (``files``), and the last laboratory
        #: test of each model (I-30): of this window, not written anywhere
        self.folders_used: dict[str, str] = {}
        self._laboratory: dict = {}
        self._own_session = session is None
        self._actions: dict[str, QAction] = {}
        self._menus: dict[str, object] = {}
        self.setStatusBar(OgrStatusBar(self))
        self.analysis_label = QLabel()
        self.statusBar().insertPermanentWidget(0, self.analysis_label)
        self.mesh_label = QLabel()
        self.statusBar().insertPermanentWidget(1, QLabel(" │ "))
        self.statusBar().insertPermanentWidget(2, self.mesh_label)
        self._empty = QLabel()
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view = ModelView()
        self.view.cursor_moved.connect(self._show_cursor)
        self.stage_tabs = QTabBar()
        self.stage_tabs.setShape(QTabBar.Shape.RoundedSouth)
        self.stage_tabs.currentChanged.connect(self._stage_chosen)
        self.stage_tabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.stage_tabs.customContextMenuRequested.connect(
            lambda pos: self.stage_menu().exec(self.stage_tabs.mapToGlobal(pos)))
        self.stage_tabs.tabBarDoubleClicked.connect(lambda _k: self.act_stage_rename())
        canvas = QWidget()
        lay = QVBoxLayout(canvas)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.view, 1)
        lay.addWidget(self.stage_tabs)
        self._stack = QStackedWidget()
        self._stack.addWidget(self._empty)
        self._stack.addWidget(canvas)
        self.setCentralWidget(self._stack)
        self.tools = tc.ToolController(self)
        #: the stretch just placed: (action, its key, its index, boundary, start, end)
        self._last_stretch = None
        self.assign_panel = AssignPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.assign_panel)
        self.assign_panel.hide()
        self.view.clicked.connect(self.tools.clicked)
        self.view.released.connect(self.tools.released)      # spec 037, D9, D11
        self.view.annotated.connect(self.place_annotation)   # spec 037, D17
        self.view.picked.connect(self.annotation_picked)
        self._pick_purpose = None
        #: the boundaries selected, and the kinds a click may select (spec 037, D9)
        self.selection: list[str] = []
        self.selection_kinds: set = set(md.BOUNDARY_KINDS)
        self.view.cursor_moved.connect(self.tools.moved)
        self.view.key_pressed.connect(self.tools.key)
        # what is typed while drawing goes to the X, Y field, and Enter there finishes
        # when it is empty (spec 040, D23)
        self.view.text_typed.connect(self.tools.typed_text)
        self.statusBar().coord_input.installEventFilter(self)
        # the X, Y field reads absolute, relative and polar points itself (ogr_ui 0.1.3),
        # from the reference the tools give it; the point comes absolute, in the units shown
        self.statusBar().manual_coords_submitted.connect(self.tools.typed_point)
        self._build_actions()
        self._apply_shortcuts()
        self._build_menus()
        self._build_toolbar()
        self._wire_snap()                     # spec 037, D1: the toggles govern the canvas
        # F1 in a dialog opens its page (spec 032, D8): one filter for every window (v0.0.174)
        from .help import context as help_context
        self._f1 = help_context.install()
        disabled_reasons.install(self)
        self.session.on_changed(lambda _op: self.refresh())
        self.refresh()

    # ------------------------------------------------------------ the X, Y field
    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        """The keys of the X, Y field that are for the tool and not for the
        text (spec 040, D23): Enter without a point, Esc, and Backspace with
        nothing written."""
        field = self.statusBar().coord_input if hasattr(self, "tools") else None
        if obj is field and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.tools.entered(field.text()):
                    field.clear()
                    return True
            elif key == Qt.Key.Key_Escape:
                field.clear()
                self.view.setFocus()
                self.tools.key(key)
                return True
            elif key == Qt.Key.Key_Backspace and not field.text() and self.tools.key(key):
                return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------ actions
    @property
    def actions_by_key(self) -> dict[str, QAction]:
        return dict(self._actions)

    def _mk(self, key: str, text: str, slot, icon_key: Optional[str] = None,
            shortcut: Optional[str] = None) -> QAction:
        """An action of the window. Its keys are those of ``menus.SHORTCUTS``,
        applied after every action is made (spec 037, D6); ``shortcut`` here
        is overridden by the table."""
        act = QAction(tr(text), self)
        if icon_key:
            act.setIcon(icon(icon_key))
            act.setProperty("ogr_icon_key", icon_key)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        self._actions[key] = act
        return act

    def _build_actions(self) -> None:
        self._mk("new", "New", self.act_new, "new_project", "Ctrl+N")
        self._mk("new_window", "New Window", self.act_new_window, None, "Ctrl+Shift+N")
        self._mk("open", "Open...", self.act_open, "open_project", "Ctrl+O")
        self._mk("save", "Save", self.act_save, "save", "Ctrl+S")
        self._mk("save_as", "Save As...", self.act_save_as, "save_as", "Ctrl+Shift+S")
        self._mk("import_slip2d", "Import OGR Slip2D Model...",
                 lambda: self.act_import("OGR Slip2D (*.ogr)"), None)
        self._mk("import_dxf", "Import DXF...", lambda: self.act_import("DXF (*.dxf)"),
                 "import_dxf")
        self._mk("clear_recent", "Clear the List", self.act_clear_recent, None)
        # spec 037 (D15, D16): navigating, measuring and the display options
        navigation.build(self)
        # spec 037 (D17): the annotations
        for kind, key, text in ((md.ANNOTATION_TEXT, "add_text", "Add Text"),
                                (md.ANNOTATION_ARROW, "add_arrow", "Add Arrow"),
                                (md.ANNOTATION_LINE, "add_line", "Add Line"),
                                (md.ANNOTATION_DIMENSION, "add_dimension", "Add Dimension"),
                                (md.ANNOTATION_MATERIALS, "add_material_table",
                                 "Add Material Table")):
            self._mk(key, text, lambda _c=False, k=kind: self.act_annotate(k), None)
        self._mk("edit_annotation", "Edit Annotation Text...",
                 lambda: self.pick_annotation("edit"), None)
        self._mk("delete_annotation", "Delete Annotation",
                 lambda: self.pick_annotation("delete"), None)
        # spec 037 (D9, D10): the selection and the editing of boundaries
        self._mk("select_all", "Select All", self.act_select_all, None)
        self._mk("selection_filter", "Selection Filter...", self.act_selection_filter, None)
        self._mk("delete_selected", "Delete Selected", self.delete_selected, "delete")
        self._mk("move_boundary", "Move Boundary...", lambda: self.act_move_boundary(False),
                 None)
        self._mk("copy_boundary", "Copy Boundary...", lambda: self.act_move_boundary(True),
                 "copy")
        self._mk("rotate_boundary", "Rotate Boundary...", self.act_rotate_boundary, None)
        self._mk("scale_boundary", "Scale Boundary...", self.act_scale_boundary, None)
        # spec 040 (D26): the same by points clicked or typed
        for key, text, what in (("move_by_points", "Move by Points", ct.TRANSLATE),
                                ("copy_by_points", "Copy by Points", ct.COPY),
                                ("rotate_by_points", "Rotate by Points", ct.ROTATE),
                                ("scale_by_points", "Scale by Points", ct.SCALE)):
            self._mk(key, text, lambda _c=False, k=what: self.tools.start_transform(k), None)
        self._mk("convert_boundary", "Convert Boundary...", self.act_convert_boundary, None)
        self._mk("edit_coordinates", "Edit Coordinates...", self.act_edit_coordinates, None)
        # spec 037 (D2): the view as a figure
        self._mk("export_image", "Export Image...", self.act_export_image, None)
        self._mk("copy_image", "Copy Image", self.act_copy_image, "copy")
        self._mk("prefs", "Preferences...", self.act_preferences, "preferences")
        self._mk("exit", "Exit", self.close, None, "Ctrl+Q")
        self._mk("undo", "Undo", self.act_undo, "undo", "Ctrl+Z")
        self._mk("redo", "Redo", self.act_redo, "redo", "Ctrl+Y")
        self._mk("window_main", "Model", self.act_front, None)
        self._mk("window_compute", "Calculation", self.act_compute_window, None)
        self._mk("check_model", "Check Model...", lambda: self.check_model(), None)
        self._mk("compute", "Compute", self.act_compute, "compute", "F9")
        self._mk("interpret", "Interpret", self.act_interpret, "interpret", "F10")
        self._mk("report", "Report...", self.act_report, "info_viewer", "F11")
        self._mk("zoom_all", "Zoom All", self.view.zoom_all, "zoom_all", "F2")
        self._mk("zoom_in", "Zoom In", lambda: self.view.zoom_by(1.5), "zoom_in", "F5")
        self._mk("zoom_out", "Zoom Out", lambda: self.view.zoom_by(1 / 1.5), "zoom_out", "F4")
        self._mk("show_grid", "Grid", self.act_show_grid, "grid", "F7").setCheckable(True)
        self._mk("show_mesh", "Mesh", self.act_show_mesh, None).setCheckable(True)
        # spec 037 (D5, D7): the toolbar and the rulers, shown or not
        self._mk("show_toolbar", "Toolbar", self.act_show_toolbar, None).setCheckable(True)
        self._mk("show_ruler", "Ruler", self.act_show_ruler, "ruler").setCheckable(True)
        self._actions["show_grid"].setChecked(self.view.show_grid)
        self._actions["show_mesh"].setChecked(self.view.show_mesh)
        self._mk("help", "Help Topics", self.act_help, "help", "F1")
        self._mk("about", "About OGR FEM2D...", self.act_about, "about")
        # spec 032 (D19): the rest of the Help menu
        self._mk("tutorials", "Tutorials", lambda: self.help_at("tutorials"), None)
        self._mk("validation_cases", "Validation Cases", lambda: self.help_at("cases"), None)
        self._mk("check_updates", "Check for Updates...", self.act_check_updates, None)
        self._mk("project_settings", "Project Settings...", self.act_project_settings,
                 "project_settings")
        self._mk("solver_settings", "Calculation Settings...", self.act_solver_settings, None)
        self._mk("ssr_settings", "Strength Reduction...", self.act_ssr_settings, None)
        # the dynamic analysis (spec 028, T13)
        for key, text in (("dynamic_settings", "Dynamic Settings..."),
                          ("dynamic_stages", "Dynamic Stages..."),
                          ("time_functions", "Time Functions..."),
                          ("dynamic_loads", "Dynamic Loads..."),
                          ("dynamic_boundaries", "Dynamic Boundaries..."),
                          ("history_points", "History Points..."),
                          ("natural_frequencies", "Natural Frequencies...")):
            self._mk(key, text, lambda _=False, k=key: self.act_dynamic(k), None)
        # the probabilistic analysis (spec 027, T8)
        self._mk("statistics_settings", "Probabilistic Settings...", self.act_statistics_settings,
                 None)
        self._mk("random_variables", "Random Variables...", self.act_random_variables, None)
        # the laboratory bench (spec 022, D17)
        self._mk("laboratory_test", "Laboratory Test...", self.act_laboratory, None)
        self._mk("joint_shear_test", "Joint Shear Test...", self.act_joint_shear, None)
        self._mk("ssr_area_search", "Add Search Area",
                 lambda: self.tools.start(tc.DRAW, "ssr_search"), None)
        self._mk("ssr_area_exclusion", "Add Exclusion Area",
                 lambda: self.tools.start(tc.DRAW, "ssr_exclusion"), None)
        self._mk("ssr_area_move", "Move Area Vertex",
                 lambda: self.tools.start(tc.MOVE_AREA_VERTEX), None)
        self._mk("ssr_area_delete", "Delete Area", lambda: self.tools.start(tc.DELETE_AREA), None)
        # the water (spec 010, T11 and T12)
        self._mk("water_table_add", "Add Water Table",
                 lambda: self.tools.start(tc.DRAW, "water_table"), "water_table")
        self._mk("piezo_add", "Add Piezometric Line",
                 lambda: self.tools.start(tc.DRAW, "piezometric"), "piezo_line")
        self._mk("water_move_vertex", "Move Water Surface Vertex",
                 lambda: self.tools.start(tc.MOVE_WATER_VERTEX), None)
        self._mk("water_delete", "Delete Water Surface",
                 lambda: self.tools.start(tc.DELETE_WATER), None)
        self._mk("hydraulic", "Hydraulic Properties...", self.act_hydraulic, None)
        self._mk("water_settings", "Water Settings...", self.act_water_settings, None)
        self._mk("water_grid", "Pore Pressure Grid...", self.act_water_grid, None)
        # the flow (spec 017, T10 and T11)
        self._mk("hydraulic_property", "Hydraulic Property (Flow)...",
                 self.act_hydraulic_property, None)
        self._mk("flow_condition", "Add Flow Condition...", self.act_flow_condition, None)
        self._mk("flow_conditions", "Flow Conditions...", self.act_flow_conditions, None)
        self._mk("delete_flow_condition", "Delete Flow Condition", lambda: self.tools.start_place(
            {"op": "flow_condition_delete"}), None)
        self._mk("flow_settings", "Flow Settings...", self.act_flow_settings, None)
        self._mk("stage_times", "Stage Times...", self.act_stage_times, None)
        # the coupling to the pore water (spec 019, D16)
        self._mk("drainage", "Drainage and Pore Water...", self.act_drainage, None)
        self._mk("discharge_add", "Add Discharge Section",
                 lambda: self.tools.start(tc.DRAW, "discharge_section"), None)
        self._mk("discharge_sections", "Discharge Sections...", self.act_discharge_sections,
                 None)
        self._mk("flow_run", "Compute Flow Only", self.act_flow_run, None)
        # the heat (spec 029, T8)
        self._mk("thermal_settings", "Thermal Settings...", self.act_thermal_settings, None)
        self._mk("thermal_property", "Thermal Properties...", self.act_thermal_property, None)
        self._mk("thermal_condition", "Add Thermal Condition...", self.act_thermal_condition,
                 None)
        self._mk("thermal_conditions", "Thermal Conditions...", self.act_thermal_conditions, None)
        # spec 035 (D25): the grids of temperatures and the climates
        self._mk("temperature_grids", "Temperature Grids...", self.act_temperature_grids, None)
        self._mk("climates", "Climates...", self.act_climates, None)
        self._mk("delete_thermal_condition", "Delete Thermal Condition",
                 lambda: self.tools.start_place({"op": "thermal_condition_delete"}), None)
        self._mk("thermal_functions", "Time Functions (Thermal)...",
                 lambda: self.act_dynamic("time_functions"), None)
        self._mk("thermal_points", "History Points (Thermal)...",
                 lambda: self.act_dynamic("history_points"), None)
        self._mk("heat_section_add", "Add Heat Transfer Section",
                 lambda: self.tools.start(tc.DRAW, "heat_section"), None)
        self._mk("heat_sections", "Heat Transfer Sections...", self.act_heat_sections, None)
        self._mk("thermal_run", "Compute Heat Only", self.act_thermal_run, None)
        self._mk("stage_insert", "Add Stage", self.act_stage_insert, None)
        self._mk("stage_rename", "Rename Stage...", self.act_stage_rename, None)
        self._mk("stages_table", "Stages...", self.act_stages_table, None)       # spec 037, D19
        self._mk("stage_delete", "Delete Stage", self.act_stage_delete, None)
        self._mk("stage_summary", "Stage Summary...", self.act_stage_summary, None)
        self._mk("field_stress", "Field Stress...", self.act_field_stress, None)
        self._mk("mesh_setup", "Mesh Setup...", self.act_mesh_setup, None, "Ctrl+U")
        self._mk("mesh_discretize", "Discretize", self.act_discretize, None)
        self._mk("mesh_generate", "Discretize and Mesh", self.act_mesh, None, "Ctrl+M")
        self._mk("mesh_reset", "Reset Mesh", self.act_mesh_reset, None)
        self._mk("segment_divisions", "Segment Divisions...", self.act_divisions, None)
        for key, text, kind in (("restrain_x", "Restrain X", md.X),
                                ("restrain_y", "Restrain Y", md.Y),
                                ("restrain_xy", "Restrain X, Y", md.XY),
                                ("release", "Free", md.FREE)):
            self._mk(key, text, lambda _c=False, k=kind: self.tools.start_place(
                {"op": "condition_set", "kind": k}), None)
        self._mk("impose", "Impose Displacement...", self.act_impose, None)
        self._mk("add_spring", "Add Spring...", self.act_spring, None)
        self._mk("default_restraint", "External Default...", self.act_default_restraint,
                 None)
        self._mk("delete_condition", "Delete Condition", lambda: self.tools.start_place(
            {"op": "condition_delete"}), None)
        self._mk("add_distributed", "Add Distributed Load...",
                 lambda: self.act_load("distributed"), "distributed_load")
        self._mk("add_point", "Add Point Load...", lambda: self.act_load("point"),
                 "line_load")
        self._mk("delete_load", "Delete Load", lambda: self.tools.start_place(
            {"op": "load_delete"}), "delete_load")
        self._mk("stage_factors", "Factors by Stage...", self.act_stage_factors, None)
        self._mk("relaxation", "Excavation Relaxation...", self.act_relaxation, None)
        # spec 020 (D17): the seismic, the tension cracks
        self._mk("seismic", "Seismic Loading...", self.act_seismic, "seismic_load")
        self._mk("tension_crack_water", "Tension Crack Water...", self.act_crack_water, None)
        # the liners (spec 013)
        self._mk("liner_properties", "Liner Properties...", self.act_liner_properties, None)
        self._mk("add_liner", "Add Liner", self.act_add_liner, None, "Ctrl+L")
        self._mk("liners", "Liners...", self.act_liners, None)
        self._mk("liner_hinge", "Liner Hinge", lambda: self.tools.start_place(
            {"op": "liner_hinge"}), None)
        self._mk("delete_liner", "Delete Liner", lambda: self.tools.start_place(
            {"op": "liner_delete"}), None)
        # the bolts (spec 014)
        self._mk("bolt_properties", "Bolt Properties...", self.act_bolt_properties, None)
        self._mk("add_bolt", "Add Bolt", self.act_add_bolt, None, "Ctrl+B")
        self._mk("add_bolt_pattern", "Add Bolt Pattern...", self.act_add_bolt_pattern, None)
        self._mk("bolts", "Bolts...", self.act_bolts, None)
        self._mk("ungroup_bolts", "Ungroup Bolt Pattern", lambda: self.tools.start_bolt_pick(
            {"op": "bolt_ungroup"}), None)
        self._mk("delete_bolt", "Delete Bolt", lambda: self.tools.start_bolt_pick(
            {"op": "bolt_delete"}), None)
        # the joints (spec 015)
        self._mk("joint_properties", "Joint Properties...", self.act_joint_properties, None)
        self._mk("add_joint", "Add Joint", self.act_add_joint, None)
        self._mk("joints", "Joints...", self.act_joints, None)
        self._mk("joint_networks", "Joint Networks...", self.act_joint_networks, None)
        # the structural interfaces, the piles and the infinite boundary (spec 016)
        self._mk("structural_interfaces", "Structural Interfaces...", self.act_interfaces, None)
        self._mk("add_interface", "Add Structural Interface", self.act_add_interface, None)
        self._mk("piles", "Piles...", self.act_piles, None)
        self._mk("add_pile", "Add Pile", self.act_add_pile, None)
        self._mk("infinite_boundary", "Infinite Boundary...", self.act_infinite, None)
        self._mk("delete_joint", "Delete Joint", lambda: self.tools.start(tc.DELETE_BOUNDARY),
                 None)
        self._mk("define_materials", "Define Materials...", self.act_materials,
                 "define_materials")
        self._mk("assign", "Assign Properties...", self.act_assign, "assign")
        t = self.tools
        self._mk("add_excavation", "Add Excavation", lambda: t.start(tc.DRAW, md.EXCAVATION),
                 "add_polygon")
        self._mk("add_external", "Add External", lambda: t.start(tc.DRAW, md.EXTERNAL),
                 "ext_boundary")
        self._mk("external_around", "Add External Around...", self.act_external_around, None)
        self._mk("add_material", "Add Material Boundary", lambda: t.start(tc.DRAW, md.MATERIAL),
                 "mat_boundary")
        self._mk("add_stage", "Add Stage Boundary", lambda: t.start(tc.DRAW, md.STAGE),
                 "add_polyline")
        self._mk("add_tension_crack", "Add Tension Crack",
                 lambda: t.start(tc.DRAW, md.TENSION_CRACK), "tension_crack")
        self._mk("add_circle", "Add Circular Excavation",
                 lambda: t.start(tc.CIRCLE, md.EXCAVATION), "add_circle")
        self._mk("draw_arc", "Arc", t.start_arc, None, "A")
        self._mk("coords_table", "Enter Coordinates...", self.act_coords_table, None, "T")
        self._mk("finish_boundary", "Finish Boundary", t.finish, None)
        self._mk("whole_boundary", "Whole Boundary", t.want_whole, None)     # spec 040, D25
        self._mk("move_vertex", "Move Vertex", lambda: t.start(tc.MOVE), "move_vertex")
        self._mk("insert_vertex", "Insert Vertex", lambda: t.start(tc.INSERT), "insert_vertex")
        self._mk("delete_vertex", "Delete Vertex", lambda: t.start(tc.DELETE_VERTEX),
                 "delete_vertex")
        self._mk("delete_boundary", "Delete Boundary", lambda: t.start(tc.DELETE_BOUNDARY),
                 "boundary_delete")
        self._mk("agent_bridge", "Agent Bridge (MCP)", self.act_agent_bridge,
                 None).setCheckable(True)
        for key, (text, why) in menus.SOON.items():
            act = self._mk(key, text, lambda: None)
            disabled_reasons.gate(act, False, tr(why))
        for menu, (key, text, why) in menus.FUTURE.items():
            act = self._mk(key, text, lambda: None)
            disabled_reasons.gate(act, False, tr(why))

    #: the toolbar's groups (spec 037, D5): OGR Slip2D's, for this program's
    #: actions; an action without an icon is left out
    TOOLBAR = (("new", "open", "save", "save_as"), ("undo", "redo"),
               ("project_settings", "compute", "interpret", "report"),
               ("zoom_all", "zoom_in", "zoom_out", "show_grid", "show_ruler"),
               ("add_external", "add_excavation", "add_material", "add_stage", "add_circle",
                "delete_boundary"),
               ("move_vertex", "insert_vertex", "delete_vertex"),
               ("add_distributed", "add_point", "seismic", "delete_load"),
               ("water_table_add", "piezo_add", "add_tension_crack"),
               ("define_materials", "assign"), ("copy_image", "help"))

    def _apply_shortcuts(self) -> None:
        """The keys of ``menus.SHORTCUTS`` (spec 037, D6): the table rules;
        an action not in it has none."""
        for key, act in self._actions.items():
            keys = menus.SHORTCUTS.get(key, ())
            act.setShortcuts([QKeySequence(k) for k in keys])

    def _build_toolbar(self) -> None:
        from PySide6.QtWidgets import QToolBar
        tb = QToolBar(tr("Main"), self)
        tb.setObjectName("main_toolbar")
        tb.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)
        for group in self.TOOLBAR:
            for key in group:
                act = self._actions[key]
                if act.property("ogr_icon_key"):
                    tb.addAction(act)
            tb.addSeparator()
        self.toolbar = tb
        self._actions["show_toolbar"].setChecked(True)

    def act_show_toolbar(self) -> None:
        self.toolbar.setVisible(self._actions["show_toolbar"].isChecked())

    def act_show_ruler(self) -> None:
        self.view.show_ruler = self._actions["show_ruler"].isChecked()
        self.view.viewport().update()

    def _build_menus(self) -> None:
        bar = self.menuBar()
        for title in menus.ORDER:
            m = bar.addMenu(tr(title))
            self._menus[title] = m
            for entry in menus.MENUS.get(title, ()):
                if entry == "-":
                    m.addSeparator()
                elif entry == menus.WINDOWS:
                    self.windows_menu = m.addMenu(tr("Open Windows"))
                    self.windows_menu.aboutToShow.connect(self.fill_windows)
                    self.fill_windows()
                elif entry == menus.RECENT:
                    self.recent_menu = m.addMenu(tr("Open Recent"))
                    self.recent_menu.aboutToShow.connect(self.fill_recent)
                    self.fill_recent()
                else:
                    m.addAction(self._actions[entry])

    # ------------------------------------------------------------ the state
    def title(self) -> str:
        m = self.session.model
        if m is None:
            return "OGR FEM2D"
        name = m.summary.title or (self.session.path.stem if self.session.path else tr("Untitled"))
        star = "*" if self.session.unsaved else ""
        kind = tr("Axisymmetric") if m.analysis == "axisymmetric" else tr("Plane strain")
        return f"{name}{star} — {kind} — OGR FEM2D"

    def refresh(self) -> None:
        """Title, the state of every action and the empty-state guide."""
        self.setWindowTitle(self.title())
        has = self.session.model is not None
        undo, redo = self.session.history()
        disabled_reasons.gate(self._actions["save"], has, tr("There is no model: File > New."))
        disabled_reasons.gate(self._actions["save_as"], has, tr("There is no model: File > New."))
        for key in ("export_image", "copy_image"):
            disabled_reasons.gate(self._actions[key], has, tr("There is no model: File > New."))
        disabled_reasons.gate(self._actions["undo"], bool(undo), tr("Nothing to undo."))
        disabled_reasons.gate(self._actions["redo"], bool(redo), tr("Nothing to redo."))
        if undo:
            self._actions["undo"].setText(tr("Undo") + f": {fem_i18n.say(undo[-1])}")
        else:
            self._actions["undo"].setText(tr("Undo"))
        if redo:
            self._actions["redo"].setText(tr("Redo") + f": {fem_i18n.say(redo[-1])}")
        else:
            self._actions["redo"].setText(tr("Redo"))
        self._empty.setText(tr("No model: File > New, or File > Open."))
        self._stack.setCurrentIndex(1 if has else 0)
        for key in ("zoom_all", "zoom_in", "zoom_out"):
            disabled_reasons.gate(self._actions[key], has, tr("There is no model: File > New."))
        m = self.session.model
        self.analysis_label.setText(self.analysis_text())
        for key in ("project_settings", "solver_settings", "ssr_settings", "report", "check_model",
                    "statistics_settings", "random_variables",
                    "dynamic_settings", "dynamic_stages", "time_functions", "dynamic_loads",
                    "dynamic_boundaries", "history_points", "natural_frequencies",
                    "laboratory_test", "joint_shear_test", "stage_insert",
                    "stage_rename", "stages_table", "field_stress",
                    "mesh_setup", "mesh_discretize", "mesh_generate", "define_materials",
                    "assign", "restrain_x", "restrain_y", "restrain_xy", "release",
                    "impose", "add_spring", "default_restraint", "delete_condition", "add_distributed",
                    "add_point", "delete_load", "stage_factors", "relaxation", "stage_summary",
                    "segment_divisions", "seismic", "add_tension_crack"):
            disabled_reasons.gate(self._actions[key], has, tr("There is no model: File > New."))
        areas = () if m is None else m.ssr_areas
        kinds = {a.kind for a in areas}
        no_model = tr("There is no model: File > New.")
        for key, kind in (("ssr_area_search", md.SSR_SEARCH),
                          ("ssr_area_exclusion", md.SSR_EXCLUSION)):
            other = kinds - {kind}
            disabled_reasons.gate(self._actions[key], has and not other,
                                  no_model if not has else
                                  tr("The areas of a model are of one kind: delete the others "
                                     "first (Analysis > Delete Area)."))
        for key in ("water_table_add", "piezo_add", "water_settings", "water_grid",
                    "hydraulic", "hydraulic_property", "flow_condition", "flow_settings",
                    "stage_times", "drainage", "discharge_add", "discharge_sections"):
            disabled_reasons.gate(self._actions[key], has, no_model)
        cracked = has and any(b.kind == md.TENSION_CRACK for b in m.boundaries)
        disabled_reasons.gate(self._actions["tension_crack_water"], cracked,
                              no_model if not has else
                              tr("There are no tension cracks: Boundaries > Add Tension "
                                 "Crack."))
        flows = () if m is None else m.flow_conditions
        for key in ("flow_conditions", "delete_flow_condition"):
            disabled_reasons.gate(self._actions[key], bool(flows),
                                  no_model if not has else
                                  tr("There are no flow conditions: Groundwater > Add Flow "
                                     "Condition."))
        for key in ("thermal_settings", "thermal_property", "thermal_condition",
                    "thermal_functions", "thermal_points", "heat_section_add",
                    "temperature_grids", "climates"):
            disabled_reasons.gate(self._actions[key], has, no_model)
        heat = () if m is None else m.thermal_conditions
        for key in ("thermal_conditions", "delete_thermal_condition"):
            disabled_reasons.gate(self._actions[key], bool(heat),
                                  no_model if not has else
                                  tr("There are no thermal conditions: Thermal > Add Thermal "
                                     "Condition."))
        disabled_reasons.gate(self._actions["heat_sections"], has and bool(m.heat_sections),
                              no_model if not has else
                              tr("There are no heat transfer sections: Thermal > Add Heat "
                                 "Transfer Section."))
        heated = has and m.mesh is not None and m.thermal.enabled
        disabled_reasons.gate(self._actions["thermal_run"], heated,
                              no_model if not has else
                              tr("The heat is solved on the mesh with the thermal analysis "
                                 "enabled: Thermal > Thermal Settings, then Mesh > Discretize "
                                 "and Mesh."))
        meshed = has and m.mesh is not None
        disabled_reasons.gate(self._actions["flow_run"], meshed,
                              no_model if not has else
                              tr("The flow is solved on the mesh: Mesh > Discretize and Mesh."))
        surfaces = () if m is None else m.water_surfaces
        for key in ("water_move_vertex", "water_delete"):
            disabled_reasons.gate(self._actions[key], bool(surfaces),
                                  no_model if not has else
                                  tr("There are no water surfaces: Groundwater > Add Water "
                                     "Table."))
        for key in ("ssr_area_move", "ssr_area_delete"):
            disabled_reasons.gate(self._actions[key], bool(areas),
                                  no_model if not has else
                                  tr("There are no areas: Analysis > Add Search Area."))
        disabled_reasons.gate(self._actions["stage_delete"], has and len(m.stages) > 1,
                              tr("The only stage cannot be deleted: add another first.")
                              if has else tr("There is no model: File > New."))
        self.view.length_factor = units.length_factor(m)
        state = None if m is None else mesh_state(m)
        #: what a drawing still has to finish (spec 040, D8): said on the status
        #: bar, and its boundaries marked on the canvas; asked when the mesh is
        #: not of this geometry (with one that is, there is nothing of it)
        self.unfinished = [] if m is None or state == "current" or not m.boundaries else [
            {"rule": p.rule, "where": p.where, "message": p.message} for p in md.problems(m)
            if p.rule in md.DRAWING_RULES]
        self.view.loose = tuple(dict.fromkeys(
            found[1] for p in self.unfinished if p["rule"] == "dangling"
            for found in [problems.target(m, p["where"])] if found and found[0] == "boundary"))
        disabled_reasons.gate(self._actions["mesh_reset"], state not in (None, "none"),
                              tr("There is no mesh."))
        self.view.mesh_stale = state == "stale"
        disabled_reasons.gate(self._actions["compute"], state == "current", {
            None: tr("There is no model: File > New."),
            "none": tr("There is no mesh: Mesh > Discretize and Mesh."),
            "stale": tr("The mesh is of another geometry: Mesh > Discretize and Mesh."),
        }.get(state, ""))
        h5 = None if self.session.path is None else self.session.path.with_suffix(".h5")
        disabled_reasons.gate(self._actions["interpret"], h5 is not None and h5.exists(),
                              tr("There are no results: Analysis > Compute."))
        self.mesh_label.setText(self.mesh_text())
        self.mesh_label.setToolTip(self.mesh_notes())
        self.assign_panel.refresh(m)
        win = getattr(self, "_interpret_window", None)
        if win is not None and win.isVisible():
            win.note_state()
        if "draw_arc" in self._actions:
            self.refresh_tools()
        dlg = getattr(self, "_problems_dialog", None)
        if dlg is not None:
            dlg.note_model(m)
        self._fill_stage_tabs(m)
        self.view.set_model(m, self.stage_tabs.currentIndex() if m is not None else 0)
        ids = {b.id for b in m.boundaries} if m is not None else set()
        self.selection = [i for i in self.selection if i in ids]
        self.view.set_selection(self.selection)
        self.refresh_selection_actions()
        if m is not None and not m.boundaries:
            self.statusBar().showMessage(
                tr("Draw the external boundary: Boundaries > Add External."), 10000)

    def analysis_text(self) -> str:
        """The kind of analysis and the units shown, for the status bar
        (P17: the reference program let one forget the kind)."""
        m = self.session.model
        if m is None:
            return ""
        kind = tr("Axisymmetric") if m.analysis == md.AXISYMMETRIC else tr("Plane strain")
        s = units.system(m)
        return " · ".join((kind, s.label_for(Q.LENGTH), s.label_for(Q.PRESSURE)))

    def mesh_text(self) -> str:
        """The mesh's state, for the status bar: none, of another
        geometry (calculating will refuse it, RF-12), or its size."""
        m = self.session.model
        if m is None:
            return ""
        if self.unfinished:                                # spec 040, D8
            return tr("The drawing is not finished: %s") % problems.first_text(self.unfinished)
        state = mesh_state(m)
        if state == "none":
            return tr("No mesh: Mesh > Discretize and Mesh")
        if state == "stale":
            return tr("Mesh of another geometry: Mesh > Discretize and Mesh")
        npe = m.mesh.notes.get("nodes_per_element") or len(m.mesh.elements[0])
        if npe in (4, 8):                                  # spec 021
            return tr("Mesh: %d nodes, %d elements Q%d") % (len(m.mesh.nodes),
                                                           len(m.mesh.elements), npe)
        return tr("Mesh: %d nodes, %d elements T%d") % (len(m.mesh.nodes),
                                                       len(m.mesh.elements), npe)

    def mesh_notes(self) -> str:
        """What decided the mesh, and its warnings (rule 12; RF-20)."""
        m = self.session.model
        if m is None or m.mesh is None:
            return ""
        notes = m.mesh.notes
        lines = []
        b = notes.get("quality_bound")
        if b is not None:
            lines.append(tr("Quality bound B = %.4g (smallest angle guaranteed %.1f°)")
                         % (b, guaranteed_angle(b)))
        worst = notes.get("quality", {}).get("min_angle", {}).get("worst")
        if worst is not None:
            lines.append(tr("Smallest angle of the mesh: %.2f°") % worst)
        # the rule of the quadrilaterals (spec 021, D3, D15): it moves the number
        if notes.get("nodes_per_element") == 8:
            lines.append(tr("Eight-node quadrilaterals with the complete 3 x 3 Gauss rule")
                         if notes.get("integration") == "full" else
                         tr("Eight-node quadrilaterals with the reduced 2 x 2 Gauss rule"))
        elif notes.get("nodes_per_element") == 4:
            lines.append(tr("Four-node quadrilaterals with the 2 x 2 Gauss rule"))
        for w in m.mesh.warnings:
            lines.append(tr("Warning of the mesher: %s") % w)
        return "\n".join(lines)

    def _show_cursor(self, x: float, y: float) -> None:
        """The cursor's coordinates in the units shown, with the decimals of
        the display options (spec 037, D15)."""
        ux, uy = units.to_user(self.session.model, (x, y))
        d = self.view.display.decimals
        self.statusBar().coord_label.setText(
            f"X: {format_number(ux, d, signed=True)}   Y: {format_number(uy, d, signed=True)}")

    def _fill_stage_tabs(self, m) -> None:
        """One tab per stage, the one shown kept (RF-15)."""
        names = [] if m is None else [s.name or tr("Stage %s") % s.id for s in m.stages]
        current = self.stage_tabs.currentIndex()
        self.stage_tabs.blockSignals(True)
        while self.stage_tabs.count():
            self.stage_tabs.removeTab(0)
        for name in names:
            self.stage_tabs.addTab(name)
        if names:
            self.stage_tabs.setCurrentIndex(min(max(current, 0), len(names) - 1))
        self.stage_tabs.blockSignals(False)

    def _stage_chosen(self, k: int) -> None:
        if k >= 0:
            self.view.set_stage(k)

    @property
    def stage(self) -> int:
        """The stage shown, which is the one edited (RF-15)."""
        return max(self.stage_tabs.currentIndex(), 0)

    def ask_image(self):
        from . import figures
        return figures.ask(self)

    def act_export_image(self) -> Optional[str]:
        """File > Export Image…: the whole model as a PNG (spec 037, D2)."""
        path, width = self.ask_image()
        if not path:
            return None
        return self.export_image(path, width)

    def export_image(self, path: str, width: int) -> str:
        from . import figures
        _ok, said = figures.export(self.view.scene(), path, width)
        self.statusBar().showMessage(said, 10000)
        return said

    def act_copy_image(self) -> str:
        """Edit > Copy Image: what the canvas shows, on the clipboard."""
        from . import figures
        said = figures.copy(self.view)
        self.statusBar().showMessage(said, 5000)
        return said

    def act_show_grid(self) -> None:
        self.set_grid(self._actions["show_grid"].isChecked())

    def set_grid(self, on: bool) -> None:
        """The grid drawn, View > Grid (F7) and GRID of the status bar: one
        state, whichever is used (spec 037, D1)."""
        self.view.show_grid = bool(on)
        if self._actions["show_grid"].isChecked() != bool(on):
            self._actions["show_grid"].setChecked(bool(on))
        if self.statusBar().grid.isChecked() != bool(on):
            self.statusBar().grid.setChecked(bool(on))
        self.view.viewport().update()

    def _wire_snap(self) -> None:
        """SNAP, ORTHO and OSNAP of the status bar set the canvas's snap
        engine, GRID the grid drawn (spec 037, D1: until v0.0.150 they were
        shown and did nothing, the snap fixed at its defaults). F8 and F3
        press the status bar's toggles, as OGR Slip2D: one place holds the
        state, and the word on screen and the engine cannot disagree."""
        from PySide6.QtGui import QShortcut
        bar = self.statusBar()
        settings = self.tools.snap.settings
        bar.snap.setChecked(settings.snap)
        bar.ortho.setChecked(settings.ortho)
        bar.osnap.setChecked(settings.osnap)
        bar.grid.setChecked(self.view.show_grid)
        bar.snap_toggled.connect(lambda on: setattr(self.tools.snap.settings, "snap", bool(on)))
        bar.ortho_toggled.connect(lambda on: setattr(self.tools.snap.settings, "ortho", bool(on)))
        bar.osnap_toggled.connect(lambda on: setattr(self.tools.snap.settings, "osnap", bool(on)))
        bar.grid_toggled.connect(self.set_grid)
        self._snap_keys = []
        for key, label in (("F8", bar.ortho), ("F3", bar.osnap), (menus.SNAP_KEY, bar.snap)):
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(lambda lb=label: lb.setChecked(not lb.isChecked()))
            self._snap_keys.append(sc)

    def act_show_mesh(self) -> None:
        self.view.show_mesh = self._actions["show_mesh"].isChecked()
        self.view.set_model(self.session.model)
        self.view.set_selection(self.selection)

    # ------------------------------------------------------------ selection (spec 037)
    SELECTION_KEYS = ("move_boundary", "copy_boundary", "rotate_boundary", "scale_boundary",
                      "move_by_points", "copy_by_points", "rotate_by_points", "scale_by_points",
                      "convert_boundary", "edit_coordinates", "delete_selected")

    def select(self, ids, add: bool = False) -> None:
        """Select the boundaries ``ids`` (D9); with ``add``, a boundary
        already selected is taken away and a new one added (Shift)."""
        if add:
            sel = list(self.selection)
            for i in ids:
                if i in sel:
                    sel.remove(i)
                else:
                    sel.append(i)
        else:
            sel = list(dict.fromkeys(ids))
        self.selection = sel
        self.view.set_selection(sel)
        self.refresh_selection_actions()
        m = self.session.model
        if sel and m is not None:
            names = ", ".join(md.boundary_name(m.boundary(i)) for i in sel[:4])
            more = "…" if len(sel) > 4 else ""
            self.statusBar().showMessage(tr("Selected: %s") % (names + more), 8000)

    def refresh_selection_actions(self) -> None:
        if not hasattr(self, "_actions") or "move_boundary" not in self._actions:
            return
        why = tr("Select a boundary first: click it, or drag a window around it.")
        for key in self.SELECTION_KEYS:
            disabled_reasons.gate(self._actions[key], bool(self.selection), why)
        disabled_reasons.gate(self._actions["edit_coordinates"], len(self.selection) == 1,
                              tr("Select one boundary: Edit Coordinates edits one at a time."))
        disabled_reasons.gate(self._actions["select_all"], self.session.model is not None,
                              tr("There is no model: File > New."))

    def act_select_all(self) -> None:
        m = self.session.model
        if m is not None:
            self.select([b.id for b in m.boundaries if b.kind in self.selection_kinds])

    def selection_filter_dialog(self):
        from .dialogs.boundary_edit import SelectionFilterDialog
        return SelectionFilterDialog(self.selection_kinds, self)

    def act_selection_filter(self) -> None:
        dlg = self.selection_filter_dialog()
        if dlg.exec():
            self.selection_kinds = dlg.allowed()
            m = self.session.model
            kinds = {b.id: b.kind for b in m.boundaries} if m is not None else {}
            self.select([i for i in self.selection if kinds.get(i) in self.selection_kinds])

    def selection_pivot(self) -> tuple[float, float]:
        """The centre of the box of the boundaries selected, in the units shown."""
        m = self.session.model
        pts = [v for b in m.boundaries if b.id in self.selection for v in b.vertices]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return units.to_user(m, (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))))

    def _each_selected(self, op: str, **kwargs) -> Optional[dict]:
        """``boundary_edit`` with ``op`` on the boundaries selected, one
        step of undo for all of them (spec 040, D26): what it gave, or None
        when it was refused, and then none is changed."""
        ids = list(self.selection)
        if len(ids) < 2:
            return self._do("boundary_edit", boundary=ids[0], op=op, **kwargs) if ids else None
        return self._do("boundary_edit", boundary=ids, op=op, **kwargs)

    def transform_selected(self, what: str, args: dict) -> None:
        """A transformation by points of the boundaries selected (spec 040,
        D26); the copies, selected after."""
        n = len(self.selection)
        got = self._each_selected(what, **args)
        if got is None:
            return
        if what == ct.COPY:
            self.select(got["copies"])
        self.statusBar().showMessage(tr("Boundaries transformed: %d") % n, 8000)

    def offset_dialog(self, copy: bool):
        from .dialogs.boundary_edit import OffsetDialog
        return OffsetDialog(copy, units.length_label(self.session.model), self)

    def act_move_boundary(self, copy: bool = False) -> None:
        """Move or copy the boundaries selected by (dx, dy) (D10)."""
        dlg = self.offset_dialog(copy)
        if not dlg.exec():
            return
        m = self.session.model
        dx, dy = (units.from_user_value(m, dlg.values[k], units.Q.LENGTH) for k in ("dx", "dy"))
        if not copy:
            self._each_selected("translate", dx=dx, dy=dy)
            return
        got = self._each_selected("copy", dx=dx, dy=dy)
        if got is not None:
            self.select(got["copies"])

    def external_around_dialog(self):
        from .dialogs.boundary_edit import ExternalAroundDialog
        return ExternalAroundDialog(units.length_label(self.session.model), self)

    def act_external_around(self) -> None:
        """The external boundary around what is drawn (spec 042, D12)."""
        dlg = self.external_around_dialog()
        if dlg.exec():
            m = self.session.model
            self._do("external_around", **{k: units.from_user_value(m, v, units.Q.LENGTH)
                                           for k, v in dlg.values.items()})

    def rotate_dialog(self):
        from .dialogs.boundary_edit import RotateDialog
        return RotateDialog(self.selection_pivot(), units.length_label(self.session.model), self)

    def act_rotate_boundary(self) -> None:
        dlg = self.rotate_dialog()
        if dlg.exec():
            v = dlg.values
            pivot = units.from_user(self.session.model, (v["px"], v["py"]))
            self._each_selected("rotate", angle=v["angle"], centre=list(pivot))

    def scale_dialog(self):
        from .dialogs.boundary_edit import ScaleDialog
        return ScaleDialog(self.selection_pivot(), units.length_label(self.session.model), self)

    def act_scale_boundary(self) -> None:
        dlg = self.scale_dialog()
        if dlg.exec():
            v = dlg.values
            pivot = units.from_user(self.session.model, (v["px"], v["py"]))
            self._each_selected("scale", sx=v["sx"], sy=v["sy"], centre=list(pivot))

    def convert_dialog(self):
        from .dialogs.boundary_edit import ConvertDialog
        m = self.session.model
        return ConvertDialog(m.boundary(self.selection[0]).kind, self)

    def act_convert_boundary(self) -> None:
        dlg = self.convert_dialog()
        if dlg.exec():
            self._each_selected("change_type", new_type=dlg.new_kind())

    def coordinates_edit_dialog(self):
        from .dialogs.boundary_edit import EditCoordinatesDialog
        m = self.session.model
        b = m.boundary(self.selection[0])
        return EditCoordinatesDialog([units.to_user(m, v) for v in b.vertices],
                                     units.length_label(m), self, self.ask_csv_path)

    def act_edit_coordinates(self) -> None:
        dlg = self.coordinates_edit_dialog()
        if dlg.exec():
            m = self.session.model
            # a vertex whose row was not touched keeps its number, not a rounding of it
            same = {units.to_user(m, v): v for v in m.boundary(self.selection[0]).vertices}
            pts = [list(same.get(p) or units.from_user(m, p)) for p in dlg.result_points]
            self._do("boundary_edit", boundary=self.selection[0], op="set_vertices",
                     vertices_xy=pts)

    # ------------------------------------------------------------ annotations (spec 037)
    ANNOTATION_PROMPTS = {
        md.ANNOTATION_TEXT: "Click where the text goes.",
        md.ANNOTATION_ARROW: "Click the tail of the arrow, then its head.",
        md.ANNOTATION_LINE: "Click the two ends of the line.",
        md.ANNOTATION_DIMENSION: "Click the two points to measure.",
        md.ANNOTATION_MATERIALS: "Click where the table of the materials goes."}

    def act_annotate(self, kind: str) -> None:
        self.tools.cancel()
        self.view.start_annotation(kind)
        self.statusBar().showMessage(tr(self.ANNOTATION_PROMPTS[kind]) + " "
                                     + tr("Esc cancels."), 15000)

    def annotation_text(self, current: str = "") -> Optional[str]:
        """The text of an annotation, asked (None: cancelled)."""
        text, ok = QInputDialog.getText(self, tr("Annotation"), tr("Text:"), text=current)
        return text if ok and text.strip() else None

    def place_annotation(self, kind: str, points) -> None:
        text = ""
        if kind == md.ANNOTATION_TEXT:
            text = self.annotation_text()
            if text is None:
                return
        self.statusBar().clearMessage()
        self._do("annotation_set", kind=kind, points=[list(p) for p in points], text=text)

    def pick_annotation(self, purpose: str) -> None:
        """Click an annotation to edit its text or to delete it."""
        self.tools.cancel()
        self._pick_purpose = purpose
        self.view.set_nav_mode(self.view.PICK)
        self.statusBar().showMessage(tr("Click the annotation.") + " " + tr("Esc cancels."), 15000)

    def annotation_picked(self, x: float, y: float) -> None:
        from .canvas.annotations import pick
        m, purpose, self._pick_purpose = self.session.model, self._pick_purpose, None
        k = pick(m, (x, y), self.tools.tol) if m is not None else None
        if k is None:
            self.statusBar().showMessage(tr("There is no annotation there."), 8000)
        elif purpose == "delete":
            self._do("annotation_delete", annotation=k)
        elif m.annotations[k].kind == md.ANNOTATION_TEXT:
            self.edit_annotation(k)
        else:
            self.statusBar().showMessage(tr("Only a text annotation has a text to edit."), 8000)

    def edit_annotation(self, k: int) -> None:
        got = self.annotation_text(self.session.model.annotations[k].text)
        if got is not None:
            self._do("annotation_set", annotation=k, text=got)

    def delete_selected(self) -> None:
        """Delete the boundaries selected (Del), one step of undo for all."""
        if self._each_selected("delete") is not None:
            self.select([])

    def show_error(self, err: Exception) -> None:
        """An operation's refusal, on the status bar (it does not insist,
        guide §7)."""
        text = fem_i18n.say(getattr(err, "message", str(err)))
        hint = getattr(err, "hint", None)
        self.statusBar().showMessage(text + (f" {fem_i18n.say(hint)}" if hint else ""), 10000)

    # ------------------------------------------------------------ asking
    def ask_csv_path(self, save: bool) -> Optional[str]:
        """The file of a table of coordinates, to read or to write (spec 040,
        D27)."""
        pattern = tr("Comma-separated values (*.csv)")
        return (files.ask_save(self, tr("Export CSV"), pattern) if save else
                files.ask_open(self, tr("Import CSV"), pattern))

    def ask_open_path(self) -> Optional[str]:
        return files.ask_open(self, tr("Open"), FILE_FILTER)

    def ask_save_path(self) -> Optional[str]:
        return files.ask_save(self, tr("Save As"), "OGR FEM2D (*.ogrfem2d)")

    def confirm_discard(self) -> bool:
        box = QMessageBox(QMessageBox.Icon.Warning, tr("Unsaved changes"),
                          tr("The model has changes that are not saved."), parent=self)
        discard = box.addButton(tr("Discard changes"), QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is discard

    # ------------------------------------------------------------ doing
    def do(self, op: str, /, **kwargs):
        """An operation on the model; its refusal on the status bar."""
        try:
            return self.session.call(op, **kwargs)
        except OgrApiError as err:
            self.show_error(err)
            return None

    _do = do

    # ------------------------------------------------------------ tools
    def act_coords_table(self) -> None:
        from .dialogs.coordinates import CoordinatesDialog
        dlg = CoordinatesDialog(self, length=units.length_label(self.session.model),
                                ask_path=self.ask_csv_path)
        if dlg.exec():
            self.tools.points(dlg.result_points)

    def refresh_tools(self) -> None:
        """What the tools can do now: drawing needs a model, a step of
        drawing needs a boundary being drawn."""
        has = self.session.model is not None
        drawing = self.tools.mode == tc.DRAW
        for key in ("add_excavation", "add_external", "add_material", "add_stage", "add_circle",
                    "move_vertex", "insert_vertex", "delete_vertex", "delete_boundary",
                    "add_joint", "delete_joint", "add_interface", "add_pile"):
            disabled_reasons.gate(self._actions[key], has, tr("There is no model: File > New."))
        m = self.session.model
        disabled_reasons.gate(
            self._actions["external_around"],
            has and bool(m.boundaries) and not any(b.kind == md.EXTERNAL for b in m.boundaries),
            tr("There is no model: File > New.") if not has else
            tr("Draw first what goes inside: Boundaries > Add.") if not m.boundaries else
            tr("The model has its external boundary already."))
        for key in ("draw_arc", "coords_table", "finish_boundary"):
            disabled_reasons.gate(self._actions[key], drawing,
                                  tr("Draw a boundary first: Boundaries > Add."))
        disabled_reasons.gate(
            self._actions["whole_boundary"],
            self.tools.mode == tc.PLACE and self.tools.action.get("op") in self.WHOLE_OPS,
            tr("First choose what to put on it: a restraint, a load, a condition or a liner."))

    def _leave_current(self) -> bool:
        """The current model is closed, its changes discarded if the user
        says so; False if the user keeps it."""
        if self.session.model is None:
            return True
        if self.session.unsaved and not self.confirm_discard():
            return False
        self._do("project_close", discard_changes=True)
        return True

    def act_new(self) -> None:
        if self._leave_current():
            self._do("project_new")

    def open_path(self, path: str) -> Optional[dict]:
        if not self._leave_current():
            return None
        got = self._do("project_open", path=str(path))
        if got and got.get("report"):
            from .dialogs.import_report import ImportReportDialog
            self.report_window = ImportReportDialog(Path(path).name, got["report"],
                                                    got["problems"], self)
            self.report_window.show()               # beside the model, not in the way
            self.statusBar().showMessage(
                tr("Converted: see the report of what came and what did not."), 10000)
        elif got:
            self.remember_recent(path)
        return got

    # ------------------------------------------------------------ recent files
    def recent_files(self) -> list[str]:
        """The models opened or saved last, newest first (kept on this
        machine, as the language)."""
        value = PREFERENCES.settings().value(RECENT_KEY, [])
        if isinstance(value, str):
            value = [value]
        return [str(v) for v in (value or [])]

    @staticmethod
    def _store_recent(files: list) -> None:
        s = PREFERENCES.settings()
        s.setValue(RECENT_KEY, files)
        s.sync()

    def remember_recent(self, path) -> None:
        p = str(Path(path).resolve())
        files = [p] + [f for f in self.recent_files() if f != p]
        self._store_recent(files[:RECENT_MAX])
        self.fill_recent()

    # ------------------------------------------------------------ windows (spec 037, D8)
    def act_new_window(self) -> "MainWindow":
        """File > New Window: another window of the program with a model of
        its own (spec 006, D6: «una ventana principal por modelo, varias a
        la vez»). Independent, not a view of the same model, as Slip2D's: two
        windows on one model would let one change the results shown in the
        other without a sign."""
        win = MainWindow()
        win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        _OPEN.append(win)
        win.destroyed.connect(lambda _o=None, w=win: _OPEN.remove(w) if w in _OPEN else None)
        win.show()
        win.raise_()
        return win

    @staticmethod
    def open_windows() -> list:
        """The windows of the program shown now, in their order."""
        from PySide6.QtWidgets import QApplication
        return [w for w in QApplication.topLevelWidgets()
                if isinstance(w, MainWindow) and w.isVisible()]

    def fill_windows(self) -> None:
        """Window > Open Windows: every window of the program, this one
        ticked; choosing one brings it to the front."""
        menu = self.windows_menu
        menu.clear()
        for k, win in enumerate(self.open_windows() or [self], 1):
            act = menu.addAction(f"&{k} {win.windowTitle()}")
            act.setCheckable(True)
            act.setChecked(win is self)
            act.triggered.connect(lambda _c=False, w=win: (w.show(), w.raise_(),
                                                           w.activateWindow()))

    def fill_recent(self) -> None:
        menu = self.recent_menu
        menu.clear()
        files = self.recent_files()
        for k, f in enumerate(files):
            act = menu.addAction(f"&{k + 1} {Path(f).name}")
            act.setToolTip(f)
            act.setStatusTip(f)
            act.triggered.connect(lambda _c=False, f=f: self.open_recent(f))
        if not files:
            empty = menu.addAction(tr("(no model opened yet)"))
            empty.setEnabled(False)
        menu.addSeparator()
        menu.addAction(self._actions["clear_recent"])
        disabled_reasons.gate(self._actions["clear_recent"], bool(files),
                              tr("The list is empty."))

    def open_recent(self, path: str) -> None:
        if not Path(path).exists():                 # said, and taken off the list
            self._store_recent([f for f in self.recent_files() if f != path])
            self.fill_recent()
            self.statusBar().showMessage(tr("%s is no longer there: taken off the list.")
                                         % path, 10000)
            return
        self.open_path(path)

    def act_clear_recent(self) -> None:
        self._store_recent([])
        self.fill_recent()

    def act_import(self, filters: str) -> None:
        path = self.ask_import_path(filters)
        if path:
            self.open_path(path)

    def ask_import_path(self, filters: str) -> Optional[str]:
        return files.ask_open(self, tr("Import"), filters)

    def act_open(self) -> None:
        path = self.ask_open_path()
        if path:
            self.open_path(path)

    def act_save(self) -> None:
        if self.session.model is None:
            return
        if self.session.path is None:
            self.act_save_as()
        else:
            self._do("project_save")

    def act_save_as(self) -> None:
        path = self.ask_save_path()
        if path and self._do("project_save", path=path, overwrite=True) is not None:
            self.remember_recent(path)

    def act_undo(self) -> None:
        self._do("project_history", action="undo")

    def act_redo(self) -> None:
        self._do("project_history", action="redo")

    # ------------------------------------------------------------ settings, stages
    def project_settings_dialog(self):
        """The dialog, connected: what it gives is one ``project_settings``."""
        from .dialogs.project_settings import ProjectSettingsDialog
        return ProjectSettingsDialog(self.session.model, self._applying("project_settings"),
                                     self)

    def act_project_settings(self) -> None:
        if self.session.model is not None:
            self.project_settings_dialog().exec()

    def solver_settings_dialog(self):
        """The dialog, connected: what it gives is one ``analysis_configure``
        (spec 007, D9)."""
        from .dialogs.solver_settings import SolverSettingsDialog
        return SolverSettingsDialog(self.session.model, self._applying("analysis_configure"),
                                    self)

    def act_solver_settings(self) -> None:
        if self.session.model is not None:
            self.solver_settings_dialog().exec()

    def ssr_settings_dialog(self):
        """The dialog, connected: what it gives is one ``ssr_configure``
        (spec 009, D15)."""
        from .dialogs.ssr_settings import SsrSettingsDialog
        return SsrSettingsDialog(self.session.model, self._applying("ssr_configure"), self)

    def act_ssr_settings(self) -> None:
        if self.session.model is not None:
            self.ssr_settings_dialog().exec()

    def statistics_settings_dialog(self):
        """The dialog, connected: what it gives is one ``statistics_configure``
        (spec 027, T8)."""
        from .dialogs.statistics import StatisticsSettingsDialog
        from ..results import calculate as calc
        h5 = None if self.session.path is None else calc.results_path(self.session.path)
        size = h5.stat().st_size if h5 is not None and h5.exists() else None
        return StatisticsSettingsDialog(self.session.model,
                                        self._applying("statistics_configure"), self, size)

    def act_statistics_settings(self) -> None:
        if self.session.model is not None:
            self.statistics_settings_dialog().exec()

    # ------------------------------------------------------- the dynamic analysis
    def dynamic_dialog(self, key: str):
        """The dialog of a Dynamic entry (spec 028, T13), connected: every
        change, an operation; its refusal said in the dialog."""
        from .dialogs import dynamic as dd
        if key == "dynamic_settings":
            return dd.DynamicSettingsDialog(self.session.model,
                                            self._applying("dynamic_settings"), self)
        if key == "dynamic_stages":                  # the table of the stages (spec 040, D18)
            from .dialogs.stages import StagesTableDialog
            return self.stages_table_dialog(StagesTableDialog.DYNAMIC)
        dialog = {"time_functions": dd.TimeFunctionsDialog,
                  "dynamic_loads": dd.DynamicLoadsDialog,
                  "dynamic_boundaries": dd.DynamicBoundariesDialog,
                  "history_points": dd.HistoryPointsDialog,
                  "natural_frequencies": dd.NaturalFrequenciesDialog}[key]
        return dialog(lambda: self.session.model, self.said, self)

    def act_dynamic(self, key: str) -> None:
        if self.session.model is not None:
            self.dynamic_dialog(key).exec()

    def random_variables_dialog(self):
        """The random variables (spec 027, T8): each change, an operation."""
        from .dialogs.statistics import RandomVariablesDialog
        return RandomVariablesDialog(lambda: self.session.model, self.said, self)

    def act_random_variables(self) -> None:
        if self.session.model is not None:
            self.random_variables_dialog().exec()

    def laboratory_dialog(self):
        """The laboratory test on a material of the model (spec 022, D17):
        what it calculates is ``laboratory_run``."""
        from .dialogs.laboratory import LaboratoryDialog
        dlg = LaboratoryDialog(self.session.model, self.said, self)
        kept = self._laboratory.get(self.session.project_id)     # I-30: not in the model
        if kept is not None:
            dlg.restore(kept)
        dlg.finished.connect(lambda _r, p=self.session.project_id:
                             self._laboratory.__setitem__(p, dlg.arguments()))
        return dlg

    def act_laboratory(self) -> None:
        if self.session.model is not None:
            self.laboratory_dialog().exec()

    def joint_shear_dialog(self):
        """The direct shear of a joint property (spec 042, D18): what it
        calculates is ``joint_shear_run``."""
        from .dialogs.joint_shear import JointShearDialog
        return JointShearDialog(self.session.model, self.said, self)

    def act_joint_shear(self) -> None:
        if self.session.model is not None:
            self.joint_shear_dialog().exec()

    # ------------------------------------------------------------ the water
    def hydraulic_dialog(self, material: Optional[str] = None):
        """The dialog, connected: what it gives is one ``hydraulic_set``
        (spec 010, T12)."""
        from .dialogs.hydraulic import HydraulicDialog
        return HydraulicDialog(self.session.model, self._applying("hydraulic_set"), self,
                               material, lambda: self.session.model)

    def ask_water_materials(self, kind: str) -> Optional[list]:
        """The materials that take a water surface just drawn (as P07);
        None if the dialog is cancelled (the surface goes in without
        them)."""
        from .dialogs.hydraulic import WaterMaterialsDialog
        m = self.session.model
        if m is None or not m.materials:
            return None
        d = WaterMaterialsDialog(m, kind, self)
        return d.chosen() if d.exec() == QDialog.DialogCode.Accepted else None

    def act_hydraulic(self) -> None:
        if self.session.model is not None:
            self.hydraulic_dialog().exec()

    # ------------------------------------------------------------ the flow
    def hydraulic_property_dialog(self, material: Optional[str] = None):
        """The dialog, connected: one ``hydraulic_property_set`` (spec
        017, T10)."""
        from .dialogs.flow import HydraulicPropertyDialog
        return HydraulicPropertyDialog(self.session.model,
                                       self._applying("hydraulic_property_set"), self, material,
                                       lambda: self.session.model)

    def act_hydraulic_property(self) -> None:
        if self.session.model is not None:
            self.hydraulic_property_dialog().exec()

    def flow_condition_dialog(self):
        from .dialogs.flow import FlowConditionDialog
        return FlowConditionDialog(self.session.model, self)

    def act_flow_condition(self) -> None:
        """The condition chosen goes where the next clicks put it (spec 017,
        T11), as the restraints."""
        dlg = self.flow_condition_dialog()
        if self.session.model is not None and dlg.exec():
            self.tools.start_place({"op": "flow_condition_set", **dlg.params()})

    def flow_conditions_dialog(self):
        from .dialogs.flow import FlowConditionsDialog
        return FlowConditionsDialog(self.session.model, self.stage,
                                    lambda op, kw: self._applying(op)(kw), self)

    def act_flow_conditions(self) -> None:
        if self.session.model is not None and self.session.model.flow_conditions:
            self.flow_conditions_dialog().exec()

    def flow_settings_dialog(self):
        from .dialogs.flow import FlowSettingsDialog
        return FlowSettingsDialog(self.session.model, self._applying("flow_settings"), self)

    def act_flow_settings(self) -> None:
        if self.session.model is not None:
            self.flow_settings_dialog().exec()

    def stage_times_dialog(self):
        """The table of the stages, on its times (spec 040, D18)."""
        from .dialogs.stages import StagesTableDialog
        return self.stages_table_dialog(StagesTableDialog.TIME)

    def act_stage_times(self) -> None:
        if self.session.model is not None:
            self.stage_times_dialog().exec()

    def drainage_dialog(self, material: str | None = None):
        from .dialogs.drainage import DrainageDialog
        return DrainageDialog(self.session.model, self._applying("drainage_set"), self,
                              material)

    def seismic_dialog(self):
        from .dialogs.complements import SeismicDialog
        return SeismicDialog(self.session.model, self._applying("stage_seismic"), self)

    def act_seismic(self) -> None:
        if self.session.model is not None:
            self.seismic_dialog().exec()

    def crack_water_dialog(self):
        from .dialogs.complements import CrackWaterDialog
        return CrackWaterDialog(self.session.model, self._applying("tension_crack_set"), self)

    def act_crack_water(self) -> None:
        if self.session.model is not None:
            self.crack_water_dialog().exec()

    def act_drainage(self) -> None:
        if self.session.model is not None:
            self.drainage_dialog().exec()

    def discharge_sections_dialog(self):
        from .dialogs.flow import DischargeSectionsDialog
        return DischargeSectionsDialog(self.session.model,
                                       self._applying("discharge_section_delete"), self)

    def act_discharge_sections(self) -> None:
        if self.session.model is not None:
            self.discharge_sections_dialog().exec()

    def act_flow_run(self) -> None:
        """The flow of every stage alone (spec 017, D13): what it said."""
        from .dialogs.flow import FlowRunDialog
        if self.session.model is None:
            return
        got = self.do("flow_run")
        if got is not None:
            FlowRunDialog(got, self, self.session.model).exec()

    # ------------------------------------------------------------ the heat
    def thermal_settings_dialog(self):
        from .dialogs.thermal import ThermalSettingsDialog
        return ThermalSettingsDialog(self.session.model, self._applying("thermal_settings"),
                                     self)

    def act_thermal_settings(self) -> None:
        if self.session.model is not None:
            self.thermal_settings_dialog().exec()

    def thermal_property_dialog(self, material: Optional[str] = None):
        from .dialogs.thermal import ThermalPropertyDialog
        return ThermalPropertyDialog(self.session.model, self._applying("thermal_property_set"),
                                     self, material, lambda: self.session.model)

    def act_thermal_property(self) -> None:
        if self.session.model is not None:
            self.thermal_property_dialog().exec()

    def thermal_condition_dialog(self):
        from .dialogs.thermal import ThermalConditionDialog
        return ThermalConditionDialog(self.session.model, self)

    def act_thermal_condition(self) -> None:
        """The condition chosen goes where the next clicks put it (spec 029,
        T8), as the restraints."""
        dlg = self.thermal_condition_dialog()
        if self.session.model is not None and dlg.exec():
            self.tools.start_place({"op": "thermal_condition_set", **dlg.params()})

    def thermal_conditions_dialog(self):
        from .dialogs.thermal import ThermalConditionsDialog
        return ThermalConditionsDialog(self.session.model, self.stage,
                                       lambda op, kw: self._applying(op)(kw), self)

    def act_thermal_conditions(self) -> None:
        if self.session.model is not None and self.session.model.thermal_conditions:
            self.thermal_conditions_dialog().exec()

    def temperature_grids_dialog(self):
        from .dialogs.thermal import TemperatureGridsDialog
        return TemperatureGridsDialog(self.session.model,
                                      lambda op, kw: self._applying(op)(kw), self)

    def act_temperature_grids(self) -> None:
        if self.session.model is not None:
            self.temperature_grids_dialog().exec()

    def climates_dialog(self):
        from .dialogs.thermal import ClimatesDialog
        return ClimatesDialog(self.session.model, lambda op, kw: self._applying(op)(kw), self)

    def act_climates(self) -> None:
        if self.session.model is not None:
            self.climates_dialog().exec()

    def heat_sections_dialog(self):
        from .dialogs.thermal import HeatSectionsDialog
        return HeatSectionsDialog(self.session.model, self._applying("heat_section_delete"),
                                  self)

    def act_heat_sections(self) -> None:
        if self.session.model is not None:
            self.heat_sections_dialog().exec()

    def act_thermal_run(self) -> None:
        """The heat of every stage alone (spec 029, D22): what it said."""
        from .dialogs.thermal import HeatTextDialog
        if self.session.model is None:
            return
        got = self.do("thermal_run")
        if got is not None:
            HeatTextDialog(got, "Compute Heat Only", self).exec()

    def water_settings_dialog(self):
        """The dialog, connected: one ``water_settings``."""
        from .dialogs.water_settings import WaterSettingsDialog
        return WaterSettingsDialog(self.session.model, self._applying("water_settings"), self)

    def act_water_settings(self) -> None:
        if self.session.model is not None:
            self.water_settings_dialog().exec()

    def water_grid_dialog(self):
        """The dialog, connected: one ``water_grid_set`` or
        ``water_grid_delete``."""
        from .dialogs.water_settings import WaterGridDialog
        return WaterGridDialog(self.session.model,
                               lambda op, kw: self._applying(op)(kw), self)

    def act_water_grid(self) -> None:
        if self.session.model is not None:
            self.water_grid_dialog().exec()

    def field_stress_dialog(self):
        """The dialog, connected: what it gives is one ``field_set``."""
        from .dialogs.field_stress import FieldStressDialog
        return FieldStressDialog(self.session.model, self._applying("field_set"), self)

    def act_field_stress(self) -> None:
        if self.session.model is not None:
            self.field_stress_dialog().exec()

    def _applying(self, op: str):
        """For a dialog: do ``op`` with what it gives; the refusal's text,
        or None."""
        def apply(changes):
            try:
                self.session.call(op, **changes)
            except OgrApiError as err:
                return fem_i18n.say(getattr(err, "message", str(err)))
            return None
        return apply

    # ------------------------------------------------------------ the mesh
    def mesh_setup_dialog(self):
        """The dialog, connected: settings by ``mesh_settings``, then the
        two steps."""
        from .dialogs.mesh_setup import MeshSetupDialog
        # what the other types of mesh had, while this model is open (040, D16)
        pid, others = getattr(self, "_mesh_others", (None, {}))
        if pid != self.session.project_id:
            pid, others = self._mesh_others = (self.session.project_id, {})
        return MeshSetupDialog(self.session.model, self._applying("mesh_settings"),
                               self.discretize, self.mesh, self, others)

    def act_mesh_setup(self) -> None:
        if self.session.model is not None:
            self.mesh_setup_dialog().exec()

    def discretize(self) -> Optional[str]:
        """The first step: the nodes of the boundaries, drawn and counted;
        the refusal's text, or None."""
        try:
            got = self.session.call("mesh_discretize")
        except OgrApiError as err:
            return self._said_refusal(err, tr("Not meshed: %s"))
        points = {tuple(p) for s in got["segments"] for p in s["nodes"]}
        self.view.show_discretization(sorted(points))
        self.statusBar().showMessage(
            tr("Discretized: %d nodes on %d segments. Then: Mesh > Discretize and Mesh.")
            % (len(points), len(got["segments"])), 10000)
        return None

    def mesh(self) -> Optional[str]:
        """The mesh, made in a child process while the window goes on
        drawing (decided on 2026-11-25: 2 to 4 s with the meshes of the
        cases), with a dialog that can cancel it; then put in the model, one
        step to undo, and what decided it on the status bar. The refusal's
        text, or None."""
        from ogr_ui.dialogs.progress_dialog import TaskProgressDialog
        try:
            job = self.session.call("mesh_generate", background=True)["job_id"]
        except OgrApiError as err:
            return self._said_refusal(err, tr("Not meshed: %s"))
        dlg = TaskProgressDialog(self, tr("Meshing"), on_cancel=lambda: self.session.call(
            "job_cancel", job_id=job, grace_s=0.0))
        dlg.lbl_status.setText(tr("Meshing..."))
        self.mesh_dialog = dlg
        dlg.show()
        state = self.wait_job(job)
        dlg.finish()
        if state != "done":
            text = (tr("Meshing cancelled: the model is as it was.") if state == "cancelled"
                    else tr("The mesher failed: %s") % self._job_error(job))
            self.statusBar().showMessage(text, 10000)
            return text
        try:
            got = self.session.call("mesh_collect", job_id=job)
        except OgrApiError as err:
            return self._said_refusal(err)
        if got["quality_bound"] is None:                 # the mapped mesh (spec 021)
            said = tr("Meshed: %d nodes, %d elements, mapped.") % (got["nodes"],
                                                                     got["elements"])
        else:
            said = tr("Meshed: %d nodes, %d elements; smallest angle %.1f° (B = %.4g).") % (
                got["nodes"], got["elements"], got["min_angle"] or 0.0, got["quality_bound"])
        if got["warnings"]:
            said += " " + tr("Warnings of the mesher: %d (see the mesh on the status bar).") \
                % len(got["warnings"])
        self.statusBar().showMessage(said, 15000)
        return None

    def wait_job(self, job: str, every_ms: int = 100) -> str:
        """Wait for a job while the window goes on (an event loop of its
        own, asking every ``every_ms``); its final state."""
        from PySide6.QtCore import QEventLoop, QTimer
        loop, timer, state = QEventLoop(), QTimer(), {}

        def ask():
            st = self.session.call("job_get", job_id=job)
            if st["state"] in ("done", "failed", "cancelled", "crashed"):
                state["final"] = st["state"]
                loop.quit()
        timer.timeout.connect(ask)
        timer.start(every_ms)
        ask()
        if "final" not in state:
            loop.exec()
        timer.stop()
        return state["final"]

    def _job_error(self, job: str) -> str:
        st = self.session.call("job_get", job_id=job)
        return str(st.get("error") or st.get("log_tail") or st.get("state"))

    def _said_refusal(self, err, template: str = "%s") -> str:
        """A refusal, on the status bar, naming the object of the model that
        causes it (RF-11, RF-12); with its problems, their list too (spec
        040, D7), unless a dialog is open in front: it says the text."""
        found = (getattr(err, "details", None) or {}).get("problems") or []
        if found and not isinstance(found[0], dict):
            found = []
        if found:
            text = template % problems.first_text(found)
        else:
            text = template % fem_i18n.say(getattr(err, "message", str(err)))
            hint = getattr(err, "hint", None)
            text += f" {fem_i18n.say(hint)}" if hint and template != "%s" else ""
        self.statusBar().showMessage(text, 15000)
        if found and QApplication.activeModalWidget() is None:
            self.show_problems(found, [], template % "")
        return text

    # ------------------------------------------------------------ the problems (spec 040, D7)
    @property
    def problems_dialog(self):
        """The window of the problems, made the first time it is asked for."""
        if getattr(self, "_problems_dialog", None) is None:
            from .dialogs.problems import ProblemsDialog
            self._problems_dialog = ProblemsDialog(self)
        return self._problems_dialog

    def show_problems(self, found: list, warnings: list, refused: str = "") -> None:
        dlg = self.problems_dialog
        dlg.put(found, warnings, self.session.model, refused.strip().rstrip(":") + "."
                if refused.strip() else "")
        dlg.show()
        dlg.raise_()

    def off_thread(self, fn, title: str):
        """``fn()`` off the window's thread, with the window alive and a
        Cancel (``ogr_ui.background.run_task``; spec 040, D7 and D20); None
        when it was cancelled. Without a display, here."""
        from ogr_ui import background
        try:
            return background.run_task(self, lambda _progress: fn(), title)
        except background.TaskCancelled:
            self.statusBar().showMessage(tr("Cancelled."), 5000)
            return None

    def _checked(self, title: str | None = None):
        """What the start of a calculation would refuse of the model shown,
        and its warnings, off the window's thread (the field of a big model
        takes its time): worked out once per model, as ``start_problems`` and
        ``start_warnings`` of the workspace. None when it was cancelled."""
        from ..api.workspace import start_problems, start_warnings
        held = self.session.handle.project
        return self.off_thread(
            lambda: ([{"rule": p.rule, "where": p.where, "message": p.message}
                      for p in start_problems(held)], start_warnings(held)),
            title or tr("Checking the model"))

    def check_model(self) -> Optional[tuple]:
        """Analysis > Check Model: the problems a calculation would be
        refused for, and the warnings, in their window; ``(problems,
        warnings)``, or None."""
        if self.session.model is None:
            return None
        got = self._checked()
        if got is not None:
            self.show_problems(*got)
        return got

    def act_discretize(self) -> None:
        self.discretize()

    def act_mesh(self) -> None:
        """Both steps at once."""
        if self.session.model is not None and self.discretize() is None:
            self.mesh()

    def act_mesh_reset(self) -> None:
        self._do("mesh_reset")

    # ------------------------------------------------------------ calculating
    @property
    def compute_window(self):
        """The calculation's window, made the first time it is asked for."""
        if getattr(self, "_compute_window", None) is None:
            from .compute_window import ComputeWindow
            self._compute_window = ComputeWindow(self.session, self)
            self._compute_window.job_ended.connect(self.calculated)
            self._compute_window.results_wanted.connect(self.act_interpret)
        return self._compute_window

    def confirm_save_to_compute(self) -> bool:
        box = QMessageBox(QMessageBox.Icon.Question, tr("Compute"),
                          tr("The results are written beside the model's file, with its "
                             "fingerprint: the model is saved first."), parent=self)
        save = box.addButton(tr("Save and Compute"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is save

    def compute(self) -> Optional[str]:
        """Calculate the model in a child process (RF-9), followed by the
        calculation's window; the model is saved first, as the results
        are written beside its file (it asks). The refusal's text, or None."""
        if self.session.model is None:
            return None
        if self.session.path is None or self.session.unsaved:
            if not self.confirm_save_to_compute():
                return None
            self.act_save()
            if self.session.path is None or self.session.unsaved:
                return None                             # Save As was cancelled
        # what takes its time before the calculation's own process starts, off this
        # thread and with a Cancel (spec 040, D20); analysis_run finds it done
        if self._checked(tr("Preparing the calculation: translating the model...")) is None:
            return None
        m = self.session.model
        try:
            started = self.session.call("analysis_run")
        except OgrApiError as err:
            return self._said_compute_refusal(err)
        win = self.compute_window
        win.follow(started["job_id"], m, started["warnings"])
        self._to_front(win)
        self.statusBar().showMessage(tr("Calculating: Window > Calculation shows how it goes."),
                                     10000)
        return None

    def _said_compute_refusal(self, err) -> str:
        """A refusal to calculate, naming the object of the model that
        causes it (RF-11, RF-12)."""
        return self._said_refusal(err, tr("Not calculated: %s"))

    def act_compute(self) -> None:
        self.compute()

    @property
    def interpret_window(self):
        """The interpretation's window, made the first time it is asked for."""
        if getattr(self, "_interpret_window", None) is None:
            from .interpret.window import InterpretWindow
            self._interpret_window = InterpretWindow(self)
        return self._interpret_window

    def interpret(self) -> Optional[str]:
        """The results of the model, read again and shown; the refusal's
        text, or None."""
        win = self.interpret_window
        said = win.open()
        win.show()
        win.raise_()
        return said

    def act_interpret(self) -> None:
        self.interpret()

    @property
    def help_window(self):
        """The help's window (spec 006, T36), made the first time it is asked for."""
        if getattr(self, "_help_window", None) is None:
            from .help import HelpWindow
            self._help_window = HelpWindow(self)
        return self._help_window

    def act_help(self) -> None:
        w = self.help_window
        w.show()
        w.raise_()

    def help_at(self, key: str, window=None):
        """The help at the page ``key``: in this window's help, or, from
        another window (a dialog where F1 was pressed, spec 032, D8), in a
        help of that window's own, which goes with it. The help shown."""
        if window is None or window is self:
            w = self.help_window
        else:
            from .help import HelpWindow
            w = HelpWindow(self, parent=window)
            window._ogr_help = w                  # kept as long as the dialog
        w.show_page(key)
        w.show()
        w.raise_()
        return w

    @property
    def info_window(self):
        """The report's window, made the first time it is asked for."""
        if getattr(self, "_info_window", None) is None:
            from .info_window import InfoWindow
            self._info_window = InfoWindow(self.session, self)
        return self._info_window

    def act_report(self) -> Optional[str]:
        win = self.info_window
        said = win.read()
        win.show()
        win.raise_()
        return said

    def act_compute_window(self) -> None:
        self._to_front(self.compute_window)

    @staticmethod
    def _to_front(win) -> None:
        """Shown, restored if it was minimized, and in front (spec 040, D21)."""
        if win.isMinimized():
            win.showNormal()
        win.show()
        win.raise_()
        win.activateWindow()

    def calculated(self, job: str, state: str) -> None:
        """A calculation ended: its summary on the status bar (guide §5)."""
        self.statusBar().showMessage(self.compute_window.summary_text(job), 20000)
        self.refresh()
        win = getattr(self, "_interpret_window", None)
        if win is not None and win.isVisible():
            win.open()                                   # the results just written

    # ------------------------------------------------------------ the agent bridge
    @property
    def agent_bridge(self):
        """The window's agent bridge (D8), made the first time it is asked for."""
        if getattr(self, "_agent_bridge", None) is None:
            from .agent_bridge import AgentBridge
            self._agent_bridge = AgentBridge(self)
        return self._agent_bridge

    def act_agent_bridge(self, on: bool) -> Optional[str]:
        """Serve this window to the MCP server, or stop; what it says."""
        act = self._actions["agent_bridge"]
        if on:
            try:
                port = self.agent_bridge.start()
            except OSError as err:
                act.setChecked(False)
                text = tr("The agent bridge could not start: %s") % err
                self.statusBar().showMessage(text, 15000)
                return text
            text = tr("Agent bridge on (127.0.0.1:%d): the MCP server works on this window, and "
                      "its edits are undone here.") % port
        else:
            self.agent_bridge.stop()
            text = tr("Agent bridge off: the MCP server works on its own models.")
        act.setChecked(self.agent_bridge.running)
        self.statusBar().showMessage(text, 15000)
        return text

    def confirm_stop_calculation(self) -> bool:
        box = QMessageBox(QMessageBox.Icon.Warning, tr("A calculation is running"),
                          tr("Closing stops the calculation that is running: its results "
                             "will not be complete."), parent=self)
        stop = box.addButton(tr("Stop it and Close"), QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is stop

    def running_jobs(self) -> list[str]:
        return [j["job_id"] for j in self.session.call("job_list")["jobs"]
                if j["state"] in ("queued", "running")]

    # ------------------------------------------------------------ materials
    def said(self, op: str, /, **kwargs):
        """For a dialog: (the operation's result, None) or (None, the
        refusal's text)."""
        try:
            return self.session.call(op, **kwargs), None
        except OgrApiError as err:
            return None, fem_i18n.say(getattr(err, "message", str(err)))

    def materials_dialog(self, material: Optional[str] = None):
        from .dialogs.materials import MaterialsDialog
        return MaterialsDialog(lambda: self.session.model, self.said, self, material,
                               self._open_water)

    def _open_water(self, which: str, material: str) -> None:
        """One of the two dialogs of the water of a material, on it."""
        (self.hydraulic_dialog if which == "hydraulic" else
         self.hydraulic_property_dialog)(material).exec()

    def act_materials(self, material: Optional[str] = None) -> None:
        if self.session.model is not None:
            self.materials_dialog(material or None).exec()

    def act_assign(self) -> None:
        """The assignment panel, beside the canvas."""
        if self.session.model is not None:
            self.assign_panel.show()
            self.assign_panel.raise_()
            self.resizeDocks([self.assign_panel], [240], Qt.Orientation.Horizontal)

    def assign_at(self, x: float, y: float, what=None) -> None:
        """Assign ``what`` (the panel's choice by default) to the region
        at (x, y), in the stage shown."""
        m = self.session.model
        what = what or self.assign_panel.what
        if m is None or what is None:
            return
        stage = m.stages[self.stage].id
        only = self.assign_panel.this_stage_only.isChecked()
        if what[0] == "material":
            done = self._do("material_assign", material=what[1], x=x, y=y, stage=stage,
                            this_stage_only=only)
        else:
            done = self._do("region_excavate", x=x, y=y, stage=stage, excavated=what[1],
                            this_stage_only=only)
        if done is not None:
            self.statusBar().showMessage(tr("Assigned in the stage shown."), 5000)

    def region_menu(self, x: float, y: float) -> Optional[QMenu]:
        """The menu of the region at (x, y) (D7): its material, excavate,
        fill, the materials; None if the click is in no region."""
        from ..model import regions
        m = self.session.model
        if m is None:
            return None
        try:
            regions.region_of(m, (x, y))
        except md.ModelError:
            return None
        menu = QMenu(self)
        sub = menu.addMenu(tr("Assign Material"))
        from .dialogs.materials import swatch
        for mat in m.materials:
            act = sub.addAction(swatch(mat.color), mat.name or mat.id)
            act.triggered.connect(lambda _c=False, i=mat.id: self.assign_at(
                x, y, ("material", i)))
        sub.setEnabled(bool(m.materials))
        menu.addAction(tr("Excavate")).triggered.connect(
            lambda: self.assign_at(x, y, ("excavate", True)))
        menu.addAction(tr("Fill")).triggered.connect(
            lambda: self.assign_at(x, y, ("excavate", False)))
        menu.addSeparator()
        menu.addAction(self._actions["define_materials"])
        return menu

    def region_context(self, x: float, y: float) -> None:
        self.canvas_context(x, y)

    def canvas_context(self, x: float, y: float) -> None:
        """The right button on the canvas (spec 037, D3)."""
        from PySide6.QtGui import QCursor
        self.canvas_menu(x, y).exec(QCursor.pos())

    def _entry(self, menu: QMenu, key: str, slot) -> QAction:
        """An entry of a context menu: the text and the icon of the action
        ``key`` of the menus (rule 3: the same thing is in its menu), done
        on the object the menu is of."""
        source = self._actions[key]
        act = menu.addAction(source.icon(), source.text())
        act.triggered.connect(lambda _c=False: slot())
        return act

    def _on_object(self, start, **target) -> None:
        """An action that asks its values in a dialog and then waits for a
        click (a load, an imposed displacement), done at once on the object
        of the context menu: what it would place, placed on ``target``."""
        start()
        if self.tools.mode == tc.PLACE:
            action = self.tools.action
            self.tools.cancel(quiet=True)
            self.place(action, **target)

    def canvas_menu(self, x: float, y: float) -> QMenu:
        """The context menu at (x, y) (spec 037, D3; spec 006, D7): while a
        boundary is drawn, its steps; else that of the nearest object, a
        vertex before a segment before a region; on nothing, the view's."""
        menu = QMenu(self)
        m = self.session.model
        t = self.tools
        if t.mode == tc.DRAW:
            self._entry(menu, "finish_boundary", t.finish)
            menu.addAction(tr("Undo the Last Vertex")).triggered.connect(
                lambda: t.key(Qt.Key.Key_Backspace))
            self._entry(menu, "draw_arc", t.start_arc)
            menu.addSeparator()
            menu.addAction(tr("Cancel")).triggered.connect(lambda: t.cancel())
            return menu
        p = (x, y)
        if t.mode == tc.PLACE:                              # spec 040, D25
            s = ct.pick_segment(m, p, t.tol)
            if s is not None and t.action.get("op") in self.WHOLE_OPS:
                self._entry(menu, "whole_boundary", lambda: t.place_whole(s[0]))
                menu.addSeparator()
            menu.addAction(tr("Finish")).triggered.connect(lambda: t.cancel())
            return menu
        from .canvas.annotations import pick as pick_annotation
        k = pick_annotation(m, p, t.tol) if m is not None else None
        if k is not None:                                   # spec 037, D17
            if m.annotations[k].kind == md.ANNOTATION_TEXT:
                self._entry(menu, "edit_annotation", lambda: self.edit_annotation(k))
            self._entry(menu, "delete_annotation", lambda: self._do("annotation_delete",
                                                                    annotation=k))
            return menu
        v = ct.pick_vertex(m, p, t.tol) if m is not None else None
        s = ct.pick_segment(m, p, t.tol) if m is not None and v is None else None
        if v is not None:
            bid, index, xy = v

            def move():
                t.start(tc.MOVE)
                t.picked = v
                t.say(tr("Click or type where the vertex goes."))
            self._entry(menu, "move_vertex", move)
            self._entry(menu, "delete_vertex", lambda: self._do(
                "boundary_edit", boundary=bid, op="delete_vertex", index=index))
            menu.addSeparator()
            self._entry(menu, "add_point", lambda: self._on_object(
                lambda: self.act_load("point"), vertex=xy))
            for key, kind in (("restrain_x", md.X), ("restrain_y", md.Y),
                              ("restrain_xy", md.XY), ("release", md.FREE)):
                self._entry(menu, key, lambda k=kind: self.place(
                    {"op": "condition_set", "kind": k}, vertex=xy))
            self._entry(menu, "impose", lambda: self._on_object(self.act_impose, vertex=xy))
            self._entry(menu, "add_spring", lambda: self._on_object(self.act_spring, vertex=xy))
            menu.addSeparator()
            self._entry(menu, "delete_condition", lambda: self.place(
                {"op": "condition_delete"}, vertex=xy))
            self._entry(menu, "delete_load", lambda: self.place({"op": "load_delete"}, vertex=xy))
            return menu
        if s is not None:
            bid, segment, at = s
            start, end = m.boundary(bid).segment(segment)
            target = {"boundary": bid, "start": start, "end": end}
            for key, kind in (("restrain_x", md.X), ("restrain_y", md.Y),
                              ("restrain_xy", md.XY), ("release", md.FREE)):
                self._entry(menu, key, lambda k=kind: self.place(
                    {"op": "condition_set", "kind": k}, **target))
            self._entry(menu, "impose", lambda: self._on_object(self.act_impose, **target))
            self._entry(menu, "add_distributed", lambda: self._on_object(
                lambda: self.act_load("distributed"), **target))
            menu.addSeparator()
            self._entry(menu, "delete_condition", lambda: self.place(
                {"op": "condition_delete"}, **target))
            self._entry(menu, "delete_load", lambda: self.place({"op": "load_delete"}, **target))
            menu.addSeparator()
            self._entry(menu, "insert_vertex", lambda: self._do(
                "boundary_edit", boundary=bid, op="insert_vertex", segment=segment,
                point_xy=list(at)))
            self._entry(menu, "delete_boundary", lambda: self._do(
                "boundary_edit", boundary=bid, op="delete"))
            return menu
        region = self.region_menu(x, y)
        if region is not None:
            return region
        for key in ("zoom_all", "show_grid", "show_mesh"):
            menu.addAction(self._actions[key])
        return menu

    # ------------------------------------------------------------ conditions, loads
    def impose_dialog(self):
        from .dialogs.loads import ImposeDialog
        return ImposeDialog(self.session.model, self)

    def act_impose(self) -> None:
        dlg = self.impose_dialog()
        if self.session.model is not None and dlg.exec():
            self.tools.start_place({"op": "condition_set", **dlg.params()})

    def spring_dialog(self):
        from .dialogs.loads import SpringDialog
        return SpringDialog(self.session.model, self)

    def act_spring(self) -> None:
        """A static spring to the ground at the vertices clicked (spec 042, D14)."""
        dlg = self.spring_dialog()
        if self.session.model is not None and dlg.exec():
            self.tools.start_place({"op": "condition_set", **dlg.params()})

    def load_dialog(self, kind: str):
        from .dialogs.loads import LoadDialog
        return LoadDialog(self.session.model, kind, self)

    def act_load(self, kind: str) -> None:
        dlg = self.load_dialog(kind)
        if self.session.model is not None and dlg.exec():
            self.tools.start_place({"op": "load_set", **dlg.params()})

    def stage_factors_dialog(self):
        from .dialogs.loads import StageFactorsDialog
        return StageFactorsDialog(self.session.model, self.said, self)

    def act_stage_factors(self) -> None:
        if self.session.model is not None:
            self.stage_factors_dialog().exec()

    def relaxation_dialog(self):
        """The fractions of the excavation force released (spec 012, D1)."""
        from .dialogs.stages import RelaxationDialog
        return RelaxationDialog(self.session.model, self.said, self)

    def act_relaxation(self) -> None:
        if self.session.model is not None:
            self.relaxation_dialog().exec()

    def liner_properties_dialog(self):
        """The properties of the liners (spec 013, D14)."""
        from .dialogs.liners import LinerPropertiesDialog
        return LinerPropertiesDialog(lambda: self.session.model, self.said, self)

    def act_liner_properties(self) -> None:
        if self.session.model is not None:
            self.liner_properties_dialog().exec()

    def liners_dialog(self):
        """The liners of the model, their property, stages and ends (D9)."""
        from .dialogs.liners import LinersDialog
        return self._following(LinersDialog)

    def act_liners(self) -> None:
        if self.session.model is not None:
            self.liners_dialog().exec()

    def act_add_liner(self) -> None:
        """A liner on the segments clicked next (a stretch that grows with
        each segment that continues it), of the property chosen, installed
        in the stage shown (D9: the program of reference proposes it too)."""
        m = self.session.model
        if m is None:
            return
        if not m.liner_properties:
            self.statusBar().showMessage(tr("Define a liner property first: Support > Liner "
                                            "Properties."), 8000)
            self.act_liner_properties()
            m = self.session.model
            if not m.liner_properties:
                return
        props = list(m.liner_properties)
        k = 0
        if len(props) > 1:
            k = self.ask_choice(tr("Add Liner"), tr("Liner property:"),
                                [p.name or p.id for p in props], 0)
            if k is None:
                return
        self.tools.start_place({"op": "liner_add", "property": props[k].id,
                                "install": m.stages[self.stage].id})

    def bolt_properties_dialog(self):
        """The properties of the bolts (spec 014, D14)."""
        from .dialogs.bolts import BoltPropertiesDialog
        return BoltPropertiesDialog(lambda: self.session.model, self.said, self)

    def act_bolt_properties(self) -> None:
        if self.session.model is not None:
            self.bolt_properties_dialog().exec()

    def bolts_dialog(self):
        """The bolts of the model, their property, stages and pull (D8, D9)."""
        from .dialogs.bolts import BoltsDialog
        return self._following(BoltsDialog)

    def act_bolts(self) -> None:
        if self.session.model is not None:
            self.bolts_dialog().exec()

    def _bolt_property(self, title: str) -> Optional[str]:
        """The bolt property to place (asked when there are several), a
        property defined first when there is none."""
        m = self.session.model
        if m is None:
            return None
        if not m.bolt_properties:
            self.statusBar().showMessage(tr("Define a bolt property first: Support > Bolt "
                                            "Properties."), 8000)
            self.act_bolt_properties()
            m = self.session.model
            if not m.bolt_properties:
                return None
        props = list(m.bolt_properties)
        k = 0
        if len(props) > 1:
            k = self.ask_choice(title, tr("Bolt property:"), [p.name or p.id for p in props], 0)
            if k is None:
                return None
        return props[k].id

    # ------------------------------------------------------------ joints
    def joint_properties_dialog(self):
        """The properties of the joints (spec 015, D9)."""
        from .dialogs.joints import JointPropertiesDialog
        return JointPropertiesDialog(lambda: self.session.model, self.said, self)

    def act_joint_properties(self) -> None:
        if self.session.model is not None:
            self.joint_properties_dialog().exec()

    def joints_dialog(self):
        """The joints of the model: property, ends and stages (D3, D7)."""
        from .dialogs.joints import JointsDialog
        return self._following(JointsDialog)

    def act_joints(self) -> None:
        if self.session.model is not None:
            self.joints_dialog().exec()

    def joint_networks_dialog(self):
        """The networks of parallel joints (D10)."""
        from .dialogs.joints import JointNetworksDialog
        return JointNetworksDialog(self.session.model, self.stage, self.said, self)

    def act_joint_networks(self) -> None:
        if self.session.model is None:
            return
        if self._joint_property(tr("Joint Networks")) is not None:
            self.joint_networks_dialog().exec()

    def _joint_property(self, title: str) -> Optional[str]:
        """The joint property to draw with (asked when there are several), a
        property defined first when there is none."""
        m = self.session.model
        if m is None:
            return None
        if not m.joint_properties:
            self.statusBar().showMessage(tr("Define a joint property first: Properties > Joint "
                                            "Properties."), 8000)
            self.act_joint_properties()
            m = self.session.model
            if not m.joint_properties:
                return None
        props = list(m.joint_properties)
        k = 0
        if len(props) > 1:
            k = self.ask_choice(title, tr("Joint property:"), [p.name or p.id for p in props], 0)
            if k is None:
                return None
        return props[k].id

    def act_add_joint(self) -> None:
        """A joint drawn as a polyline (spec 015), of the property chosen,
        installed in the stage shown; cut with the boundaries it crosses and
        trimmed at the external."""
        prop = self._joint_property(tr("Add Joint"))
        if prop is not None:
            self._joint_to_draw = prop
            self.tools.start(tc.DRAW, md.JOINT)

    # ------------------------------------------- interfaces, piles, infinite
    def interfaces_dialog(self):
        """The structural interfaces of the model (spec 016, D4)."""
        from .dialogs.interfaces import InterfacesDialog
        return self._following(InterfacesDialog)

    def act_interfaces(self) -> None:
        if self.session.model is not None:
            self.interfaces_dialog().exec()

    def act_add_interface(self) -> None:
        """An interface drawn as a polyline (spec 016, D4); what it is, asked
        when its line is drawn."""
        m = self.session.model
        if m is None:
            return
        if not m.liner_properties:
            self.statusBar().showMessage(tr("Define a liner property first: Support > Liner "
                                            "Properties."), 8000)
            return
        self._line_to_draw = "interface"
        self.tools.start(tc.DRAW, md.JOINT)

    def _following(self, dialog):
        """A dialog with Apply and Close, that follows the model (``frame.following``)."""
        dlg = dialog(self.session.model, self.said, self)
        dlg.again = lambda: self.session.model
        return dlg

    def piles_dialog(self):
        """The piles of the model (spec 016, D7)."""
        from .dialogs.interfaces import PilesDialog
        return self._following(PilesDialog)

    def act_piles(self) -> None:
        if self.session.model is not None:
            self.piles_dialog().exec()

    def act_add_pile(self) -> None:
        """A pile drawn as a polyline from its head (spec 016, D7)."""
        m = self.session.model
        if m is None:
            return

        def beams(x):
            return any(p.formulation in md.BEAM_FORMULATIONS for p in x.liner_properties)
        # what it lacks is asked for at once, as Add Joint does (I-46)
        for lacks, ask in ((lambda x: not beams(x), self.act_liner_properties),
                           (lambda x: not x.joint_properties, self.act_joint_properties)):
            if lacks(m):
                self.statusBar().showMessage(tr("A pile needs a liner property of beams (Support > "
                                                "Liner Properties) and a joint property "
                                                "(Properties > Joint Properties)."), 8000)
                ask()
                m = self.session.model
                if lacks(m):
                    return
        self._line_to_draw = "pile"
        self.tools.start(tc.DRAW, md.JOINT)

    def infinite_dialog(self):
        """The infinite boundary (spec 016, D1, D2)."""
        from .dialogs.interfaces import InfiniteDialog
        return self._following(InfiniteDialog)

    def act_infinite(self) -> None:
        if self.session.model is not None:
            self.infinite_dialog().exec()

    def line_drawn(self, args: dict) -> Optional[dict]:
        """A line drawn for an interface or a pile: what it is, asked, and
        put with ``interface_add`` or ``pile_add``."""
        m = self.session.model
        what, self._line_to_draw = getattr(self, "_line_to_draw", None), None
        from .dialogs import interfaces as di
        dlg = (di.InterfaceDialog if what == "interface" else di.PileDialog)(m, self.stage, self)
        if not dlg.exec():
            return None
        try:
            values = dlg.values()
        except ValueError as err:
            self.statusBar().showMessage(tr("Not a number: %s") % err.args[0], 8000)
            return None
        op = "interface_add" if what == "interface" else "pile_add"
        return self.do(op, vertices=args["points_xy"], **values)

    def joint_drawn(self, args: dict) -> Optional[dict]:
        """What the drawing tool gives for a joint, put with ``joint_add``."""
        if getattr(self, "_line_to_draw", None) in ("interface", "pile"):
            return self.line_drawn(args)
        m = self.session.model
        prop = getattr(self, "_joint_to_draw", None) or (
            m.joint_properties[0].id if m is not None and m.joint_properties else None)
        if prop is None:
            self.statusBar().showMessage(tr("Define a joint property first: Properties > Joint "
                                            "Properties."), 8000)
            return None
        stage = m.stages[self.stage].id
        return self.do("joint_add", property=prop, vertices=args["points_xy"], install=stage)

    def act_add_bolt(self) -> None:
        """Bolts by two points each (head, tail), of the property chosen,
        installed in the stage shown (spec 014)."""
        prop = self._bolt_property(tr("Add Bolt"))
        if prop is not None:
            self.tools.start_bolt({"op": "bolt_add", "property": prop,
                                   "install": self.session.model.stages[self.stage].id})

    def bolt_pattern_dialog(self):
        from .dialogs.bolts import BoltPatternDialog
        return BoltPatternDialog(self.session.model, self.stage, self)

    def act_add_bolt_pattern(self) -> None:
        """A row of bolts (spec 014, D7): its settings, then the stretch
        picked from a vertex to another."""
        if self._bolt_property(tr("Add Bolt Pattern")) is None:
            return
        dlg = self.bolt_pattern_dialog()
        if dlg.exec():
            self.start_bolt_pattern(dlg.action())

    def start_bolt_pattern(self, action: Optional[dict]) -> None:
        if action is not None:
            self.tools.start_place(action)
            self.statusBar().showMessage(tr("Click the vertex where the row starts [Esc: "
                                            "stop]."), 15000)

    def place_bolt_pattern(self, action: dict, vertex) -> None:
        """The first vertex of the row, then the last: from one to the other
        along the boundary's order; the same vertex twice, the whole closed
        boundary (spec 014, D7)."""
        if vertex is None:
            self.statusBar().showMessage(tr("A row of bolts goes from a vertex to another: "
                                            "click a vertex."), 8000)
            return
        v = tuple(vertex)
        first = action.get("first")
        if first is None:
            action["first"] = v
            self.statusBar().showMessage(tr("Click the vertex where the row ends (the same one: "
                                            "the whole boundary) [Esc: stop]."), 15000)
            return
        action.pop("first")
        m = self.session.model
        holders = [b for b in m.boundaries if first in b.vertices and v in b.vertices
                   and (first != v or b.closed)]
        if not holders:
            self.statusBar().showMessage(tr("The two vertices are not of one boundary."), 8000)
            return
        b = holders[0]
        kwargs = {k: x for k, x in action.items() if k != "op"}
        where = ({"boundary": b.id} if first == v else
                 {"boundary": b.id, "start": list(first), "end": list(v)})
        got = self._do("bolt_pattern_add", **kwargs, **where)
        if got is not None:
            self.statusBar().showMessage(tr("%d bolts added, one row (Support > Ungroup Bolt "
                                            "Pattern parts it).") % len(got["bolts"]), 8000)
            self.tools.cancel(quiet=True)
            self.refresh_tools()

    def bolt_picked(self, action: dict, k: int) -> None:
        """The bolt clicked deleted, or its row ungrouped."""
        m = self.session.model
        if action["op"] == "bolt_delete":
            self._do("bolt_delete", bolt=k)
            return
        pattern = m.bolts[k].pattern
        if not pattern:
            self.statusBar().showMessage(tr("That bolt is not of a row."), 5000)
            return
        self._do("bolt_ungroup", pattern=pattern)

    def stage_summary_dialog(self):
        """What changes in each stage (spec 012, D8), from its operation."""
        from .dialogs.stages import StageSummaryDialog
        rows = self.session.call("stage_summary")["stages"]
        return StageSummaryDialog(self.session.model, rows, self)

    def act_stage_summary(self) -> None:
        if self.session.model is not None:
            self.stage_summary_dialog().exec()

    def ask_choice(self, title: str, label: str, options: list, current: int):
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getItem(self, title, label, options, current, False)
        return options.index(text) if ok else None

    def act_default_restraint(self) -> None:
        """What the external has where no condition says otherwise (the
        reference program fixed it without showing it: it is drawn)."""
        m = self.session.model
        if m is None:
            return
        kinds = [md.SIDES_BASE, *md.RESTRAINTS]
        if m.default_restraint == md.INFINITE:
            kinds.append(md.INFINITE)
        names = [tr(RESTRAINT_NAMES[k]) for k in kinds]
        k = self.ask_choice(tr("External Default"), tr("Where no condition says otherwise, "
                            "the external is:"), names, kinds.index(m.default_restraint))
        if k is not None:
            self._do("condition_default", kind=kinds[k])

    def act_divisions(self) -> None:
        """The divisions of the segments clicked next (0: the mesher
        decides, spec 003)."""
        if self.session.model is None:
            return
        got = self.ask_divisions()
        if got is not None:
            n, growth = got
            self.tools.start_place({"op": "set_divisions", "divisions": n or None,
                                    "growth": growth})

    def ask_divisions(self) -> Optional[tuple[int, float]]:
        from .dialogs.boundary_edit import DivisionsDialog
        dlg = DivisionsDialog(self)
        return (int(dlg.values["divisions"]), dlg.values["growth"]) if dlg.exec() else None

    #: what may go on a whole boundary at once (spec 040, D25)
    WHOLE_OPS = ("condition_set", "load_set", "flow_condition_set", "thermal_condition_set",
                 "liner_add")

    @staticmethod
    def _grown(b, last, start, end):
        """The stretch ``last`` (its start and its end) with the segment from
        ``start`` to ``end`` that continues it; (None, None), the whole
        boundary, when the segment closes the turn (spec 040, D25: a stretch
        that ends where it starts is none); None when it does not continue it."""
        s0, e0 = tuple(last[0]), tuple(last[1])
        start, end = tuple(start), tuple(end)
        after, before = start == e0, end == s0
        if after and before and b.closed:
            return None, None
        return (s0, end) if after else (start, e0) if before else None

    def _said_grown(self, span) -> None:
        self.statusBar().showMessage(
            tr("The stretch is the whole boundary now.") if span[0] is None else
            tr("The stretch grows to the segment clicked."), 5000)

    def place(self, action: dict, vertex=None, boundary=None, start=None, end=None) -> None:
        """Do ``action`` on a vertex, on a segment (start to end) or, without
        either, on the whole boundary (spec 040, D25). A
        segment that continues the stretch just placed by the same action
        widens it, one condition or load (said), as the stretch of the
        model is from vertex to vertex (004, D7)."""
        m = self.session.model
        op = action["op"]
        if op == "set_divisions":
            if vertex is not None:
                self.statusBar().showMessage(tr("Click a segment, not a vertex."), 5000)
                return
            b = m.boundary(boundary)
            self._do("boundary_edit", boundary=boundary, op="set_divisions",
                     segment=b.vertices.index(tuple(start)), divisions=action["divisions"],
                     growth=action.get("growth", 1.0))
            return
        if op == "liner_hinge":
            self.place_hinge(vertex)
            return
        if op in ("liner_add", "liner_delete"):
            self.place_liner(action, vertex, boundary, start, end)
            return
        if op == "bolt_pattern":
            self.place_bolt_pattern(action, vertex)
            return
        last = self._last_stretch
        if (start is not None and last is not None and last[0] is action
                and last[3] == boundary and last[4] is not None
                and op in ("condition_set", "load_set", "flow_condition_set",
                           "thermal_condition_set")):
            _a, key, k, _b, s0, e0 = last
            span = self._grown(m.boundary(boundary), (s0, e0), start, end)
            if span is not None:
                kwargs = {x: v for x, v in action.items() if x != "op"}
                if self._do(op, **kwargs, **{key: k}, boundary=boundary,
                            **self._stretch(span)) is not None:
                    self._last_stretch = (action, key, k, boundary, *span)
                    self._said_grown(span)
                return
        where = ({"vertex": list(vertex)} if vertex is not None else
                 {"boundary": boundary, **self._stretch((start, end))})
        if op in ("condition_delete", "load_delete", "flow_condition_delete",
                  "thermal_condition_delete"):
            k = self._found(m, op, vertex, boundary, start, end)
            if k is None:
                self.statusBar().showMessage(tr("Nothing of that kind there."), 5000)
            else:
                self._do(op, **({"load": k} if op == "load_delete" else {"condition": k}))
            return
        if op == "thermal_condition_set":
            kind = action["kind"]
            if (kind == md.THERMAL_NODAL_FLUX and vertex is None) or (
                    kind in (md.THERMAL_FLUX, md.THERMAL_CONVECTION) and vertex is not None):
                self.statusBar().showMessage(
                    tr("A heat flux at a node goes on a vertex.")
                    if kind == md.THERMAL_NODAL_FLUX else
                    tr("A heat flux or a convection goes on a segment."), 8000)
                return
        if op == "flow_condition_set":
            kind = action["kind"]
            if (kind == md.NODAL_FLOW and vertex is None) or (
                    kind == md.INFILTRATION and vertex is not None):
                self.statusBar().showMessage(
                    tr("A flow at a node goes on a vertex.") if kind == md.NODAL_FLOW else
                    tr("An infiltration goes on a segment."), 8000)
                return
        kwargs = {k: v for k, v in action.items() if k != "op"}
        if op == "load_set" and (kwargs["kind"] == "point") != (vertex is not None):
            self.statusBar().showMessage(
                tr("A point load goes on a vertex.") if kwargs["kind"] == "point" else
                tr("A distributed load goes on a segment."), 8000)
            return
        if op == "condition_set" and kwargs["kind"] == md.SPRING and vertex is None:
            self.statusBar().showMessage(tr("A spring goes on a vertex."), 8000)
            return
        got = self._do(op, **kwargs, **where)
        key = "load" if op == "load_set" else "condition"
        self._last_stretch = (None if got is None or vertex is not None else
                              (action, key, got[key], boundary, start, end))

    @staticmethod
    def _stretch(span) -> dict:
        """The start and the end of a stretch as the operations take them;
        nothing for the whole boundary."""
        return {} if span[0] is None else {"start": list(span[0]), "end": list(span[1])}

    def place_hinge(self, vertex) -> None:
        """A hinge at the vertex clicked on the liner whose stretch has it
        inside (spec 013, D7), or the hinge there taken away."""
        m = self.session.model
        if vertex is None:
            self.statusBar().showMessage(tr("A hinge goes on a vertex inside a liner."), 5000)
            return
        v = tuple(vertex)
        for k, ln in enumerate(m.liners):
            b = m.boundary(ln.span.boundary)
            segs = md.span_indices(b, ln.span) or []
            inside = {b.vertices[(i + 1) % len(b.vertices)] for i in segs[:-1]}
            if v in inside:
                hinges = [list(h) for h in ln.hinges if tuple(h) != v]
                if len(hinges) == len(ln.hinges):
                    hinges.append(list(v))
                self._do("liner_edit", liner=k, hinges=hinges)
                return
        self.statusBar().showMessage(tr("A hinge goes on a vertex inside a liner."), 5000)

    def place_liner(self, action: dict, vertex, boundary, start, end) -> None:
        """A liner on the segment clicked, or the one just placed grown to
        it when it continues it (spec 013); or the liner on the segment
        deleted."""
        m = self.session.model
        if vertex is not None:
            self.statusBar().showMessage(tr("A liner goes on a segment, not on a vertex."), 5000)
            return
        b = m.boundary(boundary)
        seg = (b.vertices.index(tuple(start)) if start is not None
               and tuple(start) in b.vertices else None)
        if action["op"] == "liner_delete":
            k = next((k for k in range(len(m.liners) - 1, -1, -1)
                      if m.liners[k].span.boundary == boundary
                      and seg in (md.span_indices(b, m.liners[k].span) or [])), None)
            if k is None:
                self.statusBar().showMessage(tr("Nothing of that kind there."), 5000)
            else:
                self._do("liner_delete", liner=k)
            return
        last = self._last_stretch
        if (start is not None and last is not None and last[0] is action
                and last[3] == boundary and last[4] is not None):
            _a, _key, k, _b, s0, e0 = last
            span = self._grown(b, (s0, e0), start, end)
            if span is not None:
                if self._do("liner_edit", liner=k, boundary=boundary,
                            **self._stretch(span)) is not None:
                    self._last_stretch = (action, "liner", k, boundary, *span)
                    self._said_grown(span)
                return
        kwargs = {x: v for x, v in action.items() if x != "op"}
        got = self._do("liner_add", **kwargs, boundary=boundary, **self._stretch((start, end)))
        self._last_stretch = (None if got is None else
                              (action, "liner", got["liner"], boundary, start, end))

    @staticmethod
    def _found(m, op, vertex, boundary, start, end):
        """The last condition (or load) at that vertex or on that segment."""
        items = (m.conditions if op == "condition_delete" else m.flow_conditions
                 if op == "flow_condition_delete" else m.thermal_conditions
                 if op == "thermal_condition_delete" else m.loads)
        for k in range(len(items) - 1, -1, -1):
            it = items[k]
            v = getattr(it, "vertex", None)
            span = getattr(it, "span", None)
            if vertex is not None and v is not None and tuple(v) == tuple(vertex):
                return k
            if boundary is not None and span is not None and span.boundary == boundary:
                b = m.boundary(boundary)
                seg = b.vertices.index(tuple(start)) if tuple(start) in b.vertices else None
                if seg is not None and seg in (md.span_indices(b, span) or []):
                    return k
        return None

    def stage_menu(self) -> QMenu:
        """The tabs' context menu: the actions of the Analysis menu."""
        menu = QMenu(self)
        for key in ("stage_insert", "stage_rename", "stage_delete", "stage_summary"):
            menu.addAction(self._actions[key])
        return menu

    def ask_text(self, title: str, label: str, current: str) -> Optional[str]:
        text, ok = QInputDialog.getText(self, title, label, text=current)
        return text if ok else None

    def act_stage_insert(self) -> None:
        """A stage after the one shown, which then shows (RF-15)."""
        from .dialogs.stages import new_stage_name
        k = self.stage + 1
        m = self.session.model
        name = new_stage_name(s.name for s in m.stages) if m is not None else ""
        if self._do("stage_add", index=k, name=name) is not None:
            self.stage_tabs.setCurrentIndex(k)

    def stages_table_dialog(self, column: int = 0):
        from .dialogs.stages import StagesTableDialog
        return StagesTableDialog(lambda: self.session.model, self.said, self, column)

    def act_stages_table(self) -> None:
        if self.session.model is not None:
            self.stages_table_dialog().exec()

    def act_stage_rename(self) -> None:
        m = self.session.model
        if m is None:
            return
        s = m.stages[self.stage]
        name = self.ask_text(tr("Rename Stage"), tr("Name of the stage:"), s.name)
        if name is not None:                  # the same name is no step (the workspace)
            self._do("stage_rename", stage=s.id, name=name)

    def act_stage_delete(self) -> None:
        """The stage shown; one step to undo, so it does not ask (guide §9)."""
        m = self.session.model
        if m is not None:
            self._do("stage_delete", stage=m.stages[self.stage].id)

    def act_front(self) -> None:
        self.raise_()
        self.activateWindow()

    def preferences_dialog(self):
        """The dialog of the language and the theme, connected: a new
        language is saved and applies on the next start (D12, as Slip2D);
        a theme applies now and is saved."""
        from ogr_ui.dialogs.preferences_dialog import PreferencesDialog
        from ogr_ui.themes import current_theme
        dlg = PreferencesDialog(self, current_theme())
        dlg.language_changed.connect(self.change_language)
        dlg.theme_changed.connect(self.change_theme)
        return dlg

    def act_preferences(self) -> None:
        self.preferences_dialog().exec()

    def change_language(self, code: str) -> None:
        PREFERENCES.save_language(code)
        self.statusBar().showMessage(tr("The language changes the next time OGR FEM2D starts."),
                                     10000)

    def change_theme(self, name: str) -> None:
        from PySide6.QtWidgets import QApplication
        from ogr_ui.themes import apply_theme
        apply_theme(QApplication.instance(), name)
        PREFERENCES.save_theme(name)

    def about_dialog(self):
        """About OGR FEM2D (spec 032, D5, D19): the versions, the licence,
        the source of this version and the notices of what it carries."""
        from .help.about import AboutDialog
        return AboutDialog(self)

    def act_about(self) -> None:
        self.about_dialog().exec()

    def act_check_updates(self) -> None:
        """What version this is and where the versions are; nothing is
        asked of any server (spec 032, D19; RF-4)."""
        from .help.about import updates_text
        QMessageBox.information(self, tr("Check for Updates"), updates_text())

    # ------------------------------------------------------------ closing
    def closeEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """With a calculation running it asks once, and stops it for real
        (guide §14); with changes not saved, it asks to discard them. Both
        are asked before anything is done, so a Cancel leaves all as it was."""
        running = self.running_jobs()
        if running and not self.confirm_stop_calculation():
            event.ignore()
            return
        if self.session.unsaved and not self.confirm_discard():
            event.ignore()
            return
        if running:
            self.compute_window.stop_all()
            self.compute_window.hide()
        if getattr(self, "_agent_bridge", None) is not None:
            self._agent_bridge.stop()
        for name in ("_interpret_window", "_info_window", "_help_window"):
            if getattr(self, name, None) is not None:
                getattr(self, name).close()
        if self._own_session:
            self.session.close()
        super().closeEvent(event)
