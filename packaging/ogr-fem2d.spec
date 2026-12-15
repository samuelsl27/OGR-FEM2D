# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
# PyInstaller spec of OGR FEM2D (spec 032, D2; from OGR Slip2D's, its spec 011).
# Run it through packaging/build.py, which sets OGR_FEM2D_ICON and checks the
# result. One folder (onedir): Qt and PySide6 stay as separate, replaceable
# shared libraries (LGPL-3; spec 032, D5).
# -*- mode: python -*-

import importlib.util

from PyInstaller.utils.hooks import collect_data_files, collect_submodules
import os
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("ogr_fem2d_build", Path(SPECPATH) / "build.py")
ogr_build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ogr_build)

ROOT = ogr_build.ROOT
NAME = ogr_build.exe_name()
ICON = os.environ.get("OGR_FEM2D_ICON") or None
VERSION = ogr_build.version()

# Never imported by the window: the MCP server and the command line are
# installed with pip (spec 032, out of scope), and the rest are libraries
# some hooks drag in.
EXCLUDES = ["tkinter", "mcp", "ogr_fem2d.mcp", "ogr_fem2d.cli", "pytest", "IPython", "PyQt5", "PyQt6", "PySide2",
            "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
            "PySide6.QtQuick", "PySide6.QtQml", "PySide6.Qt3DCore", "PySide6.QtMultimedia",
            "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtGraphs"]

a = Analysis(
    [str(Path(SPECPATH) / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(path), folder) for path, folder in ogr_build.package_data_files()]
    + collect_data_files("ogr_ui") + collect_data_files("qtawesome"),
    # imported by name at run time, never by a static import the analysis sees
    # imported by name at run time (the jobs' child, the self-test), and every
    # module of the program and of the shared packages: their operations are
    # found by name in a registry
    hiddenimports=["ogr_fem2d.gui.selftest", "ogr_core.api.jobs.worker", "ogr_fem2d.api.worker",
                   *collect_submodules("ogr_fem2d", filter=lambda name: not name.startswith(
                       ("ogr_fem2d.cli", "ogr_fem2d.mcp"))), *collect_submodules("ogr_core"),
                   *collect_submodules("ogr_ui")],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=NAME, console=False, icon=ICON,
          upx=False, debug=False, strip=False)
coll = COLLECT(exe, a.binaries, a.datas, name=NAME, upx=False, strip=False)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{ogr_build.APP_NAME}.app",
        icon=ICON,
        bundle_identifier=ogr_build.BUNDLE_ID,
        version=VERSION,
        info_plist={
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "© 2026 Samuel Sáez López — AGPL-3.0-or-later",
            # spec 032, D18: .ogrfem2d opens with the program, with its icon
            "CFBundleDocumentTypes": [{
                "CFBundleTypeName": "OGR FEM2D project",
                "CFBundleTypeRole": "Editor",
                "LSHandlerRank": "Owner",
                "CFBundleTypeIconFile": "ogr-fem2d.icns",
                "LSItemContentTypes": [ogr_build.UTI],
            }],
            "UTExportedTypeDeclarations": [{
                "UTTypeIdentifier": ogr_build.UTI,
                "UTTypeDescription": "OGR FEM2D project",
                "UTTypeConformsTo": ["public.json", "public.data"],
                "UTTypeIconFile": "ogr-fem2d.icns",
                "UTTypeTagSpecification": {"public.filename-extension": ["ogrfem2d"]},
            }],
        },
    )
