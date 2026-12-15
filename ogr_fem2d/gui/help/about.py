# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Help > About OGR FEM2D and Help > Check for Updates (spec 032, D5, D19).

* **About**: the version of the program, of its core (``ogr-core``) and of
  its interface pieces (``ogr-gui``), the licence, **the source of this
  version** (the link to its tag: the AGPL offers the corresponding source
  that way), and the notices of every library the program carries
  (``THIRD-PARTY-NOTICES.md``, in the source tree or inside the frozen
  program), read in a browser that loads nothing it was not given.
* **Check for Updates** says which version this is and where the versions
  are published. **It contacts no server** (RF-4): looking is the reader's
  choice, in their own browser.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPushButton, QVBoxLayout
from ogr_ui.i18n import tr

import ogr_fem2d

#: where the source and the versions are
REPOSITORY = "https://github.com/samuelsl27/OGR-FEM2D"
RELEASES = REPOSITORY + "/releases"
NOTICES = "THIRD-PARTY-NOTICES.md"


def source_link(version: Optional[str] = None) -> str:
    """The source of a version: its tag in the repository."""
    return f"{REPOSITORY}/tree/v{version or ogr_fem2d.__version__}"


def versions() -> dict:
    """The program's version and those of the two shared packages it runs
    with ("?" when a package says none)."""
    import ogr_core
    import ogr_ui
    out = {"OGR FEM2D": ogr_fem2d.__version__,
           "ogr-core": getattr(ogr_core, "__version__", "?")}
    try:
        out["ogr-gui"] = metadata.version("ogr-gui")
    except metadata.PackageNotFoundError:
        out["ogr-gui"] = getattr(ogr_ui, "__version__", "?")
    return out


def notices_path() -> Optional[Path]:
    """The notices of the libraries: inside the frozen program, or at the
    root of the source tree; None when neither has them."""
    places = [Path(getattr(sys, "_MEIPASS", "")) / NOTICES] if getattr(sys, "frozen", False) \
        else []
    places.append(Path(__file__).resolve().parents[3] / NOTICES)
    return next((p for p in places if p.is_file()), None)


def about_text() -> str:
    v = versions()
    return (f"<h3>OGR FEM2D {v['OGR FEM2D']}</h3>"
            + f"<p>{tr('2-D geotechnical analysis by finite elements, part of the OpenGeoRock Suite.')}</p>"
            + "<p>Samuel Sáez López, Universidad Politécnica de Cartagena (UPCT).</p>"
            + f"<p>{tr('Core: ogr-core %s. Interface pieces: ogr-gui %s.') % (v['ogr-core'], v['ogr-gui'])}</p>"
            + f"<p>{tr('Licence: AGPL-3.0-or-later. This program comes with no warranty.')}</p>"
            + f"<p>{tr('The source of this version: %s') % source_link()}</p>"
            + f"<p>{tr('Icons: Font Awesome Free (CC BY 4.0, SIL OFL 1.1), through qtawesome (MIT).')}</p>")


def updates_text() -> str:
    return (tr("This is OGR FEM2D %s.") % ogr_fem2d.__version__ + "\n\n"
            + tr("The versions, with their installers and their notes, are published at %s.")
            % RELEASES + "\n\n"
            + tr("The program does not look for them itself: it contacts no server."))


class AboutDialog(QDialog):
    """The text of ``about_text`` and a button that shows the notices."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("About OGR FEM2D"))
        lay = QVBoxLayout(self)
        self.label = QLabel(about_text())
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.notices_button = QPushButton(tr("Third-Party Notices..."))
        buttons.addButton(self.notices_button, QDialogButtonBox.ButtonRole.ActionRole)
        self.notices_button.clicked.connect(self.show_notices)
        self.notices_button.setEnabled(notices_path() is not None)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.notices: Optional[QDialog] = None

    def show_notices(self) -> QDialog:
        """The notices, read only, in a browser that loads nothing."""
        from . import LocalBrowser
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Third-Party Notices"))
        lay = QVBoxLayout(dlg)
        view = LocalBrowser()
        view.setMarkdown(notices_path().read_text(encoding="utf-8"))
        lay.addWidget(view)
        dlg.resize(820, 620)
        dlg.show()
        self.notices = dlg
        return dlg
