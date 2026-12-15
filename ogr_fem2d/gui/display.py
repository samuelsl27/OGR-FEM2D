# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The display options (spec 037, D15): what the canvases of both windows draw
and how, kept in the preferences of this machine, not in the model (a model
looks the same to whoever opens it; how it is drawn is each user's).

Adapted from OGR Slip2D's ``DisplayOptions`` (``ogr_gui/canvas/canvas_view``,
read and not touched), with the layers of this program: the loads, the
conditions, the supports (liners and bolts), the joints, the water, the field
stress and the annotations; the numbers of the nodes and of the elements of
the mesh; the size of the arrows of the loads; the decimals of the
coordinates the status bar says; and the grey scale, for printing.

Every option moves something drawn or said; a test shows each (rule 7).

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, replace

#: the key in the preferences
KEY = "display_options"
#: the bounds of the numbers (a stored value out of them is not trusted)
ARROW_SCALE = (0.1, 10.0)
DECIMALS = (0, 8)


@dataclass(frozen=True)
class DisplayOptions:
    loads: bool = True
    conditions: bool = True
    supports: bool = True
    joints: bool = True
    water: bool = True
    field: bool = True
    annotations: bool = True
    node_numbers: bool = False
    element_numbers: bool = False
    #: the length of the arrows of the loads, times the one drawn by default
    arrow_scale: float = 1.0
    #: the decimals of the coordinates of the cursor and of a measure
    decimals: int = 3
    grayscale: bool = False


#: the layers, as the dialog names them, in its order
LAYER_TEXT = (("loads", "Loads"), ("conditions", "Boundary conditions"),
              ("supports", "Liners and bolts"), ("joints", "Joints"),
              ("water", "Water"), ("field", "Field stress"), ("annotations", "Annotations"),
              ("node_numbers", "Node numbers"), ("element_numbers", "Element numbers"),
              ("grayscale", "Grey scale (for printing)"))


def from_text(text) -> DisplayOptions:
    """The options kept as ``text`` (JSON); a key unknown, a value of
    another type or out of bounds is ignored, not trusted."""
    out = DisplayOptions()
    try:
        data = json.loads(text) if isinstance(text, str) else {}
    except ValueError:
        return out
    if not isinstance(data, dict):
        return out
    kept = {}
    for f in fields(DisplayOptions):
        v = data.get(f.name)
        default = getattr(out, f.name)
        if isinstance(default, bool):
            if isinstance(v, bool):
                kept[f.name] = v
        elif isinstance(default, int):
            if isinstance(v, int) and not isinstance(v, bool) and DECIMALS[0] <= v <= DECIMALS[1]:
                kept[f.name] = v
        elif isinstance(v, (int, float)) and not isinstance(v, bool) \
                and ARROW_SCALE[0] <= v <= ARROW_SCALE[1]:
            kept[f.name] = float(v)
    return replace(out, **kept)


def to_text(options: DisplayOptions) -> str:
    return json.dumps(asdict(options), sort_keys=True)


def load(prefs) -> DisplayOptions:
    """The options kept in ``prefs`` (``ogr_ui.user_prefs.Preferences``)."""
    return from_text(prefs.settings().value(KEY))


def save(prefs, options: DisplayOptions) -> None:
    s = prefs.settings()
    s.setValue(KEY, to_text(options))
    s.sync()


def grey(colour):
    """``colour`` (a ``QColor``) in grey, by its luminance (ITU-R BT.601),
    its alpha kept."""
    from PySide6.QtGui import QColor
    g = round(0.299 * colour.red() + 0.587 * colour.green() + 0.114 * colour.blue())
    out = QColor(g, g, g)
    out.setAlpha(colour.alpha())
    return out
