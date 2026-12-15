# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The annotations of the model, drawn (spec 037, D17).

The geometry is ``ogr_core.annotations.drawing``: what a dimension says,
which way an arrow points and where a label goes are written there once, for
every program of the suite. This module turns its primitives into Qt items,
adapted from OGR Slip2D's ``ogr_gui/canvas/annotation_items.py`` (read and
not touched; spec 037, D18, proposes it to OGR-GUI): what has a size on
screen (the text, the arrow heads, the ticks of a dimension) ignores the
view's transformation, so it reads the same at every zoom.

An annotation of this program (``model.Annotation``) becomes one of the
core's (``to_core``); the table of the materials becomes a text written from
the materials when it is drawn, so it follows them; the lengths and the
stresses in the units shown.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

from ogr_core.annotations import Annotation, AnnotationKind, AnnotationStyle
from ogr_core.annotations import drawing as d
from ogr_core.units import Quantity as Q
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPathItem, QGraphicsSimpleTextItem
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ...model import model as md
from .. import units

#: over everything the model draws: an annotation annotates the model
Z_ANNOTATION = 18.0

_KINDS = {md.ANNOTATION_TEXT: AnnotationKind.TEXT, md.ANNOTATION_ARROW: AnnotationKind.ARROW,
          md.ANNOTATION_LINE: AnnotationKind.LINE,
          md.ANNOTATION_DIMENSION: AnnotationKind.DIMENSION_LENGTH,
          md.ANNOTATION_MATERIALS: AnnotationKind.TEXT}


def material_table(m: md.Model) -> str:
    """The table of the properties of the materials, a line each, in the
    units shown: E, nu, the unit weight and, with a strength, c and phi."""
    if not m.materials:
        return tr("(no materials)")
    p = lambda v, q: "—" if v is None else units.number(units.to_user_value(m, v, q))
    lines = []
    for mat in m.materials:
        line = tr("%s: E = %s %s, ν = %s, γ = %s %s") % (
            mat.name or mat.id, p(mat.E, Q.PRESSURE), units.label(m, Q.PRESSURE),
            "—" if mat.nu is None else units.number(mat.nu),
            p(mat.unit_weight, Q.UNIT_WEIGHT), units.label(m, Q.UNIT_WEIGHT))
        if mat.cohesion is not None or mat.phi is not None:
            line += tr(", c = %s %s, φ = %s°") % (
                p(mat.cohesion, Q.PRESSURE), units.label(m, Q.PRESSURE),
                "—" if mat.phi is None else units.number(mat.phi))
        lines.append(line)
    return "\n".join(lines)


def to_core(m: md.Model, a: md.Annotation) -> Annotation:
    """``a`` as the core's annotation, in model coordinates."""
    text = material_table(m) if a.kind == md.ANNOTATION_MATERIALS else a.text
    return Annotation(kind=_KINDS[a.kind], points=list(a.points), text=text,
                      style=AnnotationStyle(colour=a.colour, font_size=a.size))


def annotation_items(m: md.Model, a: md.Annotation, tone=lambda c: c) -> list:
    """The graphics items that draw ``a``; ``tone`` turns a colour (the
    grey scale of the display options)."""
    core = to_core(m, a)
    items = []
    if a.kind == md.ANNOTATION_DIMENSION:
        items += _dimension_label(m, core, tone)
    for prim in d.primitives(core):
        if a.kind == md.ANNOTATION_DIMENSION and isinstance(prim, d.Label):
            continue                     # said in the units shown, above
        maker = _ITEMS.get(type(prim))
        if maker is not None:
            items += maker(prim, core, tone)
    for item in items:
        item.setZValue(Z_ANNOTATION)
    return items


# ------------------------------------------------------------------ Qt
def _ink(colour: str, tone) -> QColor:
    """The default colour is the theme's ink (it would not read on a dark
    canvas); a colour chosen as chosen."""
    c = QColor(colour)
    if c == QColor(md.ANNOTATION_COLOUR):
        c = QColor(theme_color("ink"))
    return tone(c)


def _pen(a: Annotation, tone) -> QPen:
    pen = QPen(_ink(a.style.colour, tone), max(float(a.style.line_width), 0.0))
    pen.setCosmetic(True)
    return pen


def _screen_item(item, at) -> QGraphicsItem:
    item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
    item.setPos(QPointF(*at))
    return item


def _stroke(s: d.Stroke, a: Annotation, tone) -> list:
    path = QPainterPath()
    path.moveTo(*s.points[0])
    for p in s.points[1:]:
        path.lineTo(*p)
    if s.closed:
        path.closeSubpath()
    item = QGraphicsPathItem(path)
    pen = _pen(a, tone)
    if s.dashed:
        pen.setStyle(Qt.PenStyle.DashLine)
    item.setPen(pen)
    item.setBrush(Qt.BrushStyle.NoBrush)
    return [item]


def _mark(mk: d.Mark, a: Annotation, tone) -> list:
    path = QPainterPath()
    brush = Qt.BrushStyle.NoBrush
    rotation = 0.0
    if mk.kind == "arrow":
        path.moveTo(0.0, 0.0)
        path.lineTo(-d.ARROW_PX, -d.ARROW_PX / 2.5)
        path.lineTo(-d.ARROW_PX, d.ARROW_PX / 2.5)
        path.closeSubpath()
        brush = QBrush(_ink(a.style.colour, tone))
        rotation = -mk.angle              # the view flips y; this item does not
    elif mk.kind == "tick":
        path.moveTo(0.0, -d.TICK_PX)
        path.lineTo(0.0, d.TICK_PX)
        rotation = -mk.angle
    elif mk.kind == "arc":
        rect = QRectF(-d.ARC_PX, -d.ARC_PX, 2 * d.ARC_PX, 2 * d.ARC_PX)
        path.arcMoveTo(rect, mk.angle)
        path.arcTo(rect, mk.angle, mk.sweep)
    elif mk.kind == "cross":
        path.moveTo(-d.CROSS_PX, 0.0)
        path.lineTo(d.CROSS_PX, 0.0)
        path.moveTo(0.0, -d.CROSS_PX)
        path.lineTo(0.0, d.CROSS_PX)
    else:
        return []
    item = QGraphicsPathItem(path)
    item.setPen(_pen(a, tone))
    item.setBrush(brush)
    item.setRotation(rotation)
    return [_screen_item(item, mk.at)]


def _text_item(text: str, at, place: str, a: Annotation, tone) -> QGraphicsItem:
    item = QGraphicsSimpleTextItem(text)
    font = QFont()
    font.setPointSizeF(max(float(a.style.font_size), 1.0))
    item.setFont(font)
    item.setBrush(QBrush(_ink(a.style.colour, tone)))
    r = item.boundingRect()
    w, h = r.width(), r.height()
    offset = {"above": (-w / 2, -h), "below": (-w / 2, d.TICK_PX),
              "left": (-w - d.TICK_PX, -h / 2), "beside": (d.TICK_PX, -h / 2)}.get(place)
    if offset is not None:
        item.setTransform(QTransform.fromTranslate(*offset))
    return _screen_item(item, at)


def _label(lab: d.Label, a: Annotation, tone) -> list:
    return [_text_item(lab.text, lab.at, lab.place, a, tone)]


def _dimension_label(m: md.Model, a: Annotation, tone) -> list:
    """What a dimension says: its length in the units shown, above the
    middle of its line."""
    (x0, y0), (x1, y1) = a.points[0], a.points[1]
    value = units.to_user_value(m, a.measured_value() or 0.0, Q.LENGTH)
    text = f"{units.number(value)} {units.length_label(m)}"
    return [_text_item(text, (0.5 * (x0 + x1), 0.5 * (y0 + y1)), "above", a, tone)]


_ITEMS = {d.Stroke: _stroke, d.Mark: _mark, d.Label: _label}


def pick(m: md.Model, p, tolerance: float):
    """The index of the annotation nearest to ``p`` within ``tolerance``
    (from its points and its segment), or None."""
    import math
    best, found = tolerance, None
    for k, a in enumerate(m.annotations):
        dist = min(math.dist(p, q) for q in a.points)
        if len(a.points) == 2:
            (ax, ay), (bx, by) = a.points
            vx, vy = bx - ax, by - ay
            n2 = vx * vx + vy * vy
            if n2 > 0:
                t = max(0.0, min(1.0, ((p[0] - ax) * vx + (p[1] - ay) * vy) / n2))
                dist = min(dist, math.dist(p, (ax + t * vx, ay + t * vy)))
        if dist <= best:
            best, found = dist, k
    return found
