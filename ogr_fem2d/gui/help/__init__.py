# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
Help > Help Topics (F1): the help of this program, in its own window, with
the validation cases (spec 006, RF-21, T36).

* **No network**: every page is written here, through ``tr()`` (rule 2:
  its Spanish is in ``i18n/es_help.py``), and the window's browser loads
  no resource it was not given (``LocalBrowser``): a link goes to another
  page, to a case, or to a case's sheet, and nothing else is followed.
* **The pages say what the program does in this phase**, with the names
  of its menus and keys, and the two things that change a number without
  being drawn: the conventions (rule 10) and the values that decided a
  result (rule 12).
* **The cases** are read from the folder of the validation cases
  (``validacion/casos``: in the source tree, or inside the frozen
  program): each with its sheet, its source, its tolerance, and, for those
  that have a model, a link that opens a COPY of it in a folder the person
  chooses (the case's own file is never the one edited). Without the
  folder (an installed wheel), the page says where the cases are.

Author: Samuel Sáez López
"""
from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QTextBrowser, QTreeWidget,
                               QTreeWidgetItem)
from ogr_ui.i18n import tr

from .. import units

#: the program's name, which is not translated
NAME = "OGR FEM2D"
#: the schemes of the help's links: a page, a case's model, a case's sheet, a
#: tutorial's model (spec 032, C)
SCHEMES = ("page", "case", "sheet", "tutorial")


# ------------------------------------------------------------------ the cases
@dataclass(frozen=True)
class Case:
    id: str              # the folder's name, "005-kirsch-malla-general"
    title: str           # the first heading of its caso.md
    sheet: str           # its working sheet ("VER-STR-01")
    source: str          # its scientific source, as its esperado.json says it
    reference: str       # "analitica", "publicado", "identidad"
    tolerance: str       # "0.5 % relative", "0.01 absolute"
    folder: Path

    @property
    def model(self) -> Optional[Path]:
        p = self.folder / "modelo.ogrfem2d"
        return p if p.exists() else None


def cases_folder() -> Optional[Path]:
    """The folder of the validation cases: inside the frozen program, or in
    the source tree; None when neither has it."""
    here = [Path(getattr(sys, "_MEIPASS", "")) / "validacion" / "casos"] \
        if getattr(sys, "frozen", False) else []
    here.append(Path(__file__).resolve().parents[3] / "validacion" / "casos")
    return next((p for p in here if p.is_dir()), None)


def cases(folder: Optional[Path] = None) -> list[Case]:
    """The cases of the folder, in order; the template (000) left out."""
    folder = cases_folder() if folder is None else folder
    if folder is None:
        return []
    out = []
    for d in sorted(p for p in folder.iterdir() if p.is_dir()):
        sheet, expected = d / "caso.md", d / "esperado.json"
        if d.name.startswith("000") or not (sheet.exists() and expected.exists()):
            continue
        e = json.loads(expected.read_text(encoding="utf-8"))
        first = sheet.read_text(encoding="utf-8").splitlines()[0]
        if e.get("tolerancia_relativa") is not None:
            tol = tr("%s %% relative") % units.number(100 * float(e['tolerancia_relativa']), "g")
        elif e.get("tolerancia_absoluta") is not None:
            tol = tr("%s absolute (over the case's scale)") % units.number(
                float(e['tolerancia_absoluta']), "g")
        else:
            # a comparison (spec 014, case 029): a difference estimated, no tolerance
            tol = tr("a comparison, with no tolerance")
        out.append(Case(d.name, first.lstrip("# ").strip(), str(e.get("ficha", "")),
                        str(e.get("fuente", "")), str(e.get("tipo_referencia", "")), tol, d))
    return out


# ------------------------------------------------------------------ the pages
def _p(*texts: str) -> str:
    return "".join(f"<p>{t}</p>" for t in texts)


def _ul(*items: str) -> str:
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def _start() -> str:
    return (f"<h1>{NAME}</h1>"
            + _p(tr("2-D geotechnical analysis by finite elements: stresses and displacements "
                    "in plane strain or axisymmetry, by stages of construction."),
                 tr("The materials are elastic, isotropic or anisotropic, or follow a plastic law: "
                    "Mohr-Coulomb, Drucker-Prager, Hoek-Brown, Cam-Clay, Duncan-Chang, the "
                    "hardening-softening law, the jointed rock and Hardening Soil. The elements are "
                    "triangles and quadrilaterals, linear or quadratic. The water is hydrostatic or "
                    "comes from the finite-element flow, steady or transient, saturated or not; a "
                    "material can be undrained or consolidate. The supports are liners, bolts, "
                    "structural interfaces, piles and infinite boundaries; the joints follow the "
                    "mesh or cut the elements (XFEM). The factor of safety by strength reduction, "
                    "the dynamic analysis, the heat and the probabilistic analysis complete it."),
                 tr("Each calculation has its page under Calculations, with its sources, the values "
                    "by default that change its result and the validation cases that check it; "
                    "each menu has its page, with every entry; F1 in a dialog opens the page of "
                    "what it sets."))
            + f"<h2>{tr('The work, in order')}</h2>"
            + _ul(f"<a href='page:model'>{tr('Drawing the model')}</a>",
                  f"<a href='page:mesh'>{tr('Meshing')}</a>",
                  f"<a href='page:compute'>{tr('Calculating')}</a>",
                  f"<a href='page:interpret'>{tr('Interpreting the results')}</a>",
                  f"<a href='page:ssr'>{tr('The strength reduction (SSR)')}</a>",
                  f"<a href='page:conventions'>{tr('Units, signs and what decided a result')}</a>",
                  f"<a href='page:bridge'>{tr('The agent bridge')}</a>",
                  f"<a href='page:cases'>{tr('The validation cases')}</a>"))


def _model() -> str:
    return (f"<h1>{tr('Drawing the model')}</h1>"
            + _p(tr("Analysis > Project Settings sets the analysis (plane strain or axisymmetry), "
                    "the units shown and the title. Every value is kept in m, kN and kPa; the "
                    "units shown only change how they are written."))
            + f"<h2>{tr('Boundaries')}</h2>"
            + _p(tr("Boundaries > Add External, Add Excavation, Add Material Boundary, Add Stage "
                    "Boundary and Add Circular Excavation draw by clicks or by typed points. In "
                    "the X, Y field of the status bar: x, y (decimals with a point), @dx, dy "
                    "from the last point, or @distance<angle in degrees, then Enter. A (Arc) "
                    "draws an arc through a point; T (Enter Coordinates) takes a table; Enter "
                    "finishes, Esc cancels, Backspace undoes the last vertex."),
                 tr("Where a boundary cuts another, a vertex is put in both."))
            + f"<h2>{tr('Materials, stages, loads and conditions')}</h2>"
            + _p(tr("Properties > Define Materials gives E, nu, the unit weight and the initial "
                    "loading of each material; Assign Properties puts one in a region by a "
                    "click, or excavates or fills a region, from the stage shown on or in that "
                    "stage only."),
                 tr("Each material has its law, chosen in the same dialog, with its parameters "
                    "and their defaults written: the dilatancy 0 (below the associated flow the "
                    "result says it can depend on the steps and the mesh), no tension cut-off, "
                    "the plane strain match of Drucker-Prager. Hoek-Brown is given by mb, s and a "
                    "or by GSI, mi and D. In the interpretation, View > Yielded Points marks the "
                    "points that yielded, a cross for shear and a circle for tension, and the "
                    "strength factor is one more quantity."),
                 tr("Modified Cam-Clay is given by M, λ, κ and N, the specific volume of the virgin"
                    " line at p′ = p_ref (1 kPa by default), with G or ν constant and the initial "
                    "surface by the OCR or by the preconsolidation pressure. Its state is in the "
                    "interpretation: the preconsolidation pressure, the specific volume, the OCR "
                    "and 2p′/pc (above 1 the wet side, below 1 the dry side), and Yielded Points "
                    "marks in blue the points yielding on the dry side, where it softens and the "
                    "result depends on the mesh."),
                 tr("The hardening-softening law (Vermeer and de Borst 1984) is Mohr-Coulomb with the "
                    "friction and the cohesion mobilised with κ, the effective plastic strain: the "
                    "source's law, with the limit φ, the intact c, εᶠ and εᶜ, or a table of κ, φ, c; the "
                    "limit ψ gives φcv of Rowe's dilatancy, which contracts below it. Its state is in the"
                    " interpretation: κ and the mobilised friction, cohesion and dilatancy, and Yielded "
                    "Points marks in orange the points softening, where the result depends on the mesh."),
                 tr("Analysis > Add Stage, Rename Stage and Delete Stage make the stages; the "
                    "tabs below the canvas choose the one shown."),
                 tr("Loading > Field Stress gives the initial stresses; Add Distributed Load and "
                    "Add Point Load go on segments or vertices, with Factors by Stage. "
                    "Displacements restrains or imposes them on the boundaries; External "
                    "Default is what the external boundary has where nothing else is said."),
                 tr("Loads and imposed displacements are given in totals for each stage: the "
                    "program works out what changes from one stage to the next.")))


def _mesh() -> str:
    return (f"<h1>{tr('Meshing')}</h1>"
            + _p(tr("Mesh > Mesh Setup chooses the mesh type (graded or uniform), the element "
                    "type (triangles of three or six nodes), the quality bound, the nodes on the "
                    "excavations or the element size, and the refinement windows. "
                    "Segment Divisions fixes the nodes of a segment."),
                 tr("Meshing is two steps: Discretize puts the nodes on the boundaries, and "
                    "Discretize and Mesh (Ctrl+M) makes the elements. A mesh is part of the "
                    "model and is saved with it; Reset Mesh removes it."),
                 tr("A case fixes its mesh: a different mesh is a different case.")))


def _compute() -> str:
    return (f"<h1>{tr('Calculating')}</h1>"
            + _p(tr("Analysis > Compute (F9) calculates the saved model (it asks to save it "
                    "first if it has changes) in a process of its own: the window goes on, and Window > Calculation shows the "
                    "queue, the stage being solved with its step, its iteration and its "
                    "residual, the log and the summary. Cancel stops it at its next iteration, "
                    "or stops the process."),
                 tr("Analysis > Calculation Settings sets how every stage is solved: the "
                    "tolerance, the iterations of an increment, the steps of a stage (equal, by "
                    "load factors or of automatic size), the cuts of an increment that does not "
                    "converge and the line search. They change the result once a material "
                    "yields, and are written with it; in a model whose materials are all "
                    "elastic every stage is solved in one step and they change nothing."),
                 tr("Below the associated flow (psi < phi) a stage may not converge on a fine "
                    "mesh. Then it is solved again by the regularized path: a viscous term in "
                    "the return of those materials, relaxed with the load held and closed with "
                    "the laws without it. It is on by default (Analysis > Calculation Settings > "
                    "Non-associated flow), and the results say which stages took it. A stage "
                    "above the collapse load still does not converge. Mohr-Coulomb and "
                    "Drucker-Prager have it; Hoek-Brown and the brittle drop do not."),
                 tr("The results go to a file next to the model, with the same name and .h5. "
                    "It carries the fingerprint of the model it is of: results of a model that "
                    "changed since are said to be of another model, and shown as such, never "
                    "as valid. A calculation that stopped keeps the stages it solved, and says "
                    "so.")))


def _interpret() -> str:
    return (f"<h1>{tr('Interpreting the results')}</h1>"
            + _p(tr("Analysis > Interpret (F10) opens the results: a tab per stage, the quantity "
                    "chosen in the list, its contours and its legend. The legend says the "
                    "quantity, its unit, its convention, the stage and where the values come "
                    "from."),
                 tr("Stresses and strains are recovered at the nodes, material by material "
                    "(superconvergent patch recovery, Zienkiewicz and Taylor 2000, §14.4): a "
                    "contact between two materials keeps a value on each side. Displacements are "
                    "the finite-element field."),
                 tr("Results > Contour Options sets the intervals, the palette and the range; "
                    "the range is that of the stage, that of all stages, or one of your own, and "
                    "always the whole range: a peak is never cut. Absolute Value draws the "
                    "absolute value."),
                 tr("The value under the cursor is interpolated exactly at the point, not read "
                    "off the colours."),
                 tr("Query: along a line or a polyline, on a boundary (or at a distance to one "
                    "side of it), at every node, or at a point through the stages. Each query "
                    "has its table, its chart and its export, and says what decided it."),
                 tr("The normal and the shear stress on a line (Query): those of the plane of the "
                    "line, the normal one compression positive, the shear one positive from its "
                    "first point to its last. At a corner of a polyline there is a value for each "
                    "stretch."),
                 tr("Query > Volume Loss: V_s, the net settlement of the ground surface along x; "
                    "the area the excavation loses, the displacement of its walls into the hole; "
                    "and V_s over the area of the excavation. The first two are equal in a ground "
                    "that does not change its volume, with base and sides that do not move along "
                    "their normal."),
                 tr("Analysis > Report (F11) writes the model, the mesh, what decided the result "
                    "and the results, and saves them as HTML, PDF or text.")))


def _ssr() -> str:
    return (f"<h1>{tr('The strength reduction (SSR)')}</h1>"
            + _p(tr("The factor of safety by strength reduction (Griffiths and Lane 1999): the "
                    "largest factor F with which the strengths c / F, tan φ / F and tan ψ / F "
                    "still carry the stage. Each trial solves the stage of the SSR again, from "
                    "the end of the stage before it, with the strengths reduced; a trial that "
                    "does not converge is a failure, with the calculation settings of the "
                    "model."),
                 tr("Analysis > Strength Reduction turns it on, chooses its stage (the last by "
                    "default) and how the factor is searched: up by the step and then halving "
                    "down to the tolerance, or a sweep from the first factor to the last. "
                    "Properties > Define Materials marks which materials are reduced; an "
                    "elastic material is never reduced, and Hoek-Brown cannot be."),
                 tr("Analysis > Add Search Area draws an area: the elements wholly outside every "
                    "area are elastic in the trials, so the factor is that of the zone. An area "
                    "of exclusion is the other way round. The areas do not enter the mesh."),
                 tr("Analysis > Calculation Settings > Processors to use: the trials run at once "
                    "in that many processes; it changes no number, only the time."),
                 tr("Compute does the stages and then the SSR: the window of the calculation "
                    "shows each trial and the interval. In Interpret, the selector Trial shows "
                    "the critical trial with the maximum shear strain by default; View > "
                    "Displacement Vectors and Results > Strength Reduction Curve show its "
                    "mechanism and the factor against the largest displacement of each trial.")))


def _conventions() -> str:
    return (f"<h1>{tr('Units, signs and what decided a result')}</h1>"
            + _ul(tr("Units: kept in m, kN and kPa; shown in the units of Project Settings."),
                  tr("Stresses and strains are shown compression positive and shortening "
                     "positive, as is the custom in geotechnics; displacements are positive "
                     "along +x and +y. The engine works tension positive: the change is made "
                     "in one place."),
                  tr("In axisymmetry x is the radius and y the axis; the circumferential "
                     "stress is sigma z, and reactions are of the whole ring."))
            + _p(tr("A value that changes the result without being drawn (the analysis, the "
                    "default restraint, the initial loading, the settings of the mesh and of "
                    "the engine) is said with the result: in the panel What decided it of the "
                    "interpretation, in each query and in the report.")))


def _bridge() -> str:
    return (f"<h1>{tr('The agent bridge')}</h1>"
            + _p(tr("Tools > Agent Bridge (MCP) lets the MCP server of this program work on the "
                    "model of this window: what an agent does is drawn here and is undone with "
                    "Edit > Undo. The bridge listens only on this computer, and only to who "
                    "has its key, which is in a file only you can read."),
                 tr("While a calculation is running an agent can ask and follow it, but not "
                    "edit: the results being written are of the model as it was.")))


def _cases() -> str:
    found = cases()
    head = (f"<h1>{tr('The validation cases')}</h1>"
            + _p(tr("Each case is checked against an external reference (a closed solution, a "
                    "published case or an identity), with a tolerance fixed before measuring. "
                    "Their sheets are written in Spanish.")))
    if not found:
        return head + _p(tr("The cases are not with this copy of the program: they are in the "
                            "folder validacion/casos of its source repository."))
    rows = []
    for c in found:
        links = [f"<a href='sheet:{escape(c.id)}'>{tr('Sheet')}</a>"]
        if c.model is not None:
            links.append(f"<a href='case:{escape(c.id)}'>{tr('Open a copy of the model')}</a>")
        rows.append(f"<tr><td><b>{escape(c.title)}</b><br>{escape(c.sheet)}</td>"
                    f"<td>{escape(c.source)}</td><td>{escape(c.tolerance)}</td>"
                    f"<td>{' · '.join(links)}</td></tr>")
    return (head + "<table border='1' cellspacing='0' cellpadding='4'>"
            f"<tr><th>{tr('Case')}</th><th>{tr('Source')}</th><th>{tr('Tolerance')}</th>"
            f"<th></th></tr>" + "".join(rows) + "</table>")


# ------------------------------------------------------------ menus and topics
def _case_links(numbers) -> str:
    """The cases of a topic, by their number, as links to their sheet and,
    when they have a model, to a copy of it."""
    found = {c.id.split("-")[0]: c for c in cases()}
    if not found:
        return _p(tr("The cases are not with this copy of the program: they are in the "
                     "folder validacion/casos of its source repository."))
    items = []
    for n in numbers:
        c = found.get(n)
        if c is None:
            continue
        links = [f"<a href='sheet:{escape(c.id)}'>{escape(c.title)}</a>"]
        if c.model is not None:
            links.append(f"<a href='case:{escape(c.id)}'>{tr('Open a copy of the model')}</a>")
        kind = tr("a comparison, not a validation") if c.reference == "comparacion" else \
            escape(c.source.split(":")[0].split(",")[0])
        items.append(" · ".join(links) + f" <i>({kind})</i>")
    return _ul(*items)


def topic_page(topic) -> str:
    """The page of a calculation (spec 032, D8; RF-7)."""
    return (f"<h1>{tr(topic.title)}</h1>" + _p(*(tr(w) for w in topic.what))
            + f"<h2>{tr('Sources')}</h2>" + _ul(*(escape(s) for s in topic.sources))
            + f"<h2>{tr('Values by default that change the result')}</h2>"
            + _ul(*(tr(d) for d in topic.defaults))
            + f"<h2>{tr('Validation cases')}</h2>" + _case_links(topic.cases))


def menu_entries(window: str) -> tuple:
    """The menus of a window, in order: (title, entries) without the
    separators; ``window`` is "main" or "interpret"."""
    if window == "main":
        from .. import menus
        return tuple((m, tuple(k for k in menus.MENUS.get(m, ()) if k != "-"))
                     for m in menus.ORDER)
    from ..interpret.window import INTERPRET_MENUS
    return tuple((m, tuple(k for k in keys if k != "-")) for m, keys in INTERPRET_MENUS)


def menu_page(window: str, title: str) -> str:
    """The page of a menu: each entry, its key and what it does (D8)."""
    from . import entries
    texts = entries.MAIN_TEXT if window == "main" else entries.INTERPRET_TEXT
    said = entries.MAIN if window == "main" else entries.INTERPRET
    where = tr("the window of the model") if window == "main" else \
        tr("the interpretation window")
    rows = []
    for key in dict(menu_entries(window))[title]:
        if key == RECENT_ENTRY:
            name, short, text = "Open Recent", "", RECENT_TEXT
        elif key == WINDOWS_ENTRY:
            name, short, text = "Open Windows", "", WINDOWS_TEXT
        else:
            (name, short), text = texts[key], said[key]
        rows.append(f"<tr><td><b>{escape(tr(name))}</b></td><td>{escape(short)}</td>"
                    f"<td>{escape(tr(text))}</td></tr>")
    return (f"<h1>{escape(tr(title))}</h1>" + _p(tr("A menu of %s.") % where)
            + "<table border='1' cellspacing='0' cellpadding='4'>"
            + f"<tr><th>{tr('Entry')}</th><th>{tr('Key')}</th><th>{tr('What it does')}</th></tr>"
            + "".join(rows) + "</table>")


def _entry_name(window: str, key: str) -> str:
    from . import entries
    texts = entries.MAIN_TEXT if window == "main" else entries.INTERPRET_TEXT
    return texts[key][0]


def tutorial_page(t) -> str:
    """A tutorial (spec 032, D10): what it is, each step by its menu and
    entry, what the closed form says, and its model to open as a copy."""
    from ... import tutorials
    steps = []
    for s in t.steps + t.after:
        where = f"{tr(s.menu)} &gt; {tr(_entry_name(s.window, s.entry))}"
        if s.window == "interpret":
            where = tr("Interpretation") + ": " + where
        steps.append(f"<li><b>{where}</b>. {escape(tr(s.note))}</li>")
    has_model = tutorials.folder() is not None and tutorials.model_path(t.key).exists()
    link = (_p(f"<a href='tutorial:{escape(t.key)}'>{tr('Open a copy of the model')}</a> — "
               + tr("the model of these steps, meshed; only Compute is left."))
            if has_model else "")
    return (f"<h1>{tr(t.title)}</h1>" + _p(tr(t.intro)) + link
            + f"<h2>{tr('The steps')}</h2><ol>" + "".join(steps) + "</ol>"
            + f"<h2>{tr('What it should give')}</h2>" + _p(tr(t.closing)))


def _tutorials() -> str:
    from ... import tutorials
    return (f"<h1>{tr('Tutorials')}</h1>"
            + _p(tr("Three models of our own, each built step by step from the menus, with the "
                    "closed form it is checked against. A test builds and calculates each one "
                    "in every version, so that the steps never fall behind the program."))
            + _ul(*(f"<a href='page:tutorial-{escape(t.key)}'>{tr(t.title)}</a>"
                    for t in tutorials.TUTORIALS)))


#: File > Open Recent, a submenu and not an action
RECENT_ENTRY = "@recent"
RECENT_TEXT = "The models opened last, kept on this computer; Clear the List empties it."
#: Window > Open Windows, a submenu and not an action (spec 037, D8)
WINDOWS_ENTRY = "@windows"
WINDOWS_TEXT = "The windows of the program open now; choosing one brings it to the front."


#: the first pages, in the order of the list: (key, title, body)
FIRST = (("start", NAME, _start), ("model", "Drawing the model", _model),
         ("mesh", "Meshing", _mesh), ("compute", "Calculating", _compute),
         ("interpret", "Interpreting the results", _interpret),
         ("ssr", "The strength reduction (SSR)", _ssr),
         ("conventions", "Units, signs and what decided a result", _conventions),
         ("bridge", "The agent bridge", _bridge))


def _groups() -> tuple:
    """The help's tree: (group title, ((key, title, body), ...)). Every page
    is in one group; ``PAGES`` is them all, in order."""
    from .topic_data import TOPICS
    calcs = tuple(("calc-" + t.key, t.title, (lambda t=t: topic_page(t))) for t in TOPICS)
    main = tuple((f"menu-main-{m}", m, (lambda m=m: menu_page("main", m)))
                 for m, _keys in menu_entries("main"))
    interp = tuple((f"menu-interpret-{m}", m, (lambda m=m: menu_page("interpret", m)))
                   for m, _keys in menu_entries("interpret"))
    from ... import tutorials
    tuts = tuple((f"tutorial-{tt.key}", tt.title, (lambda tt=tt: tutorial_page(tt)))
                 for tt in tutorials.TUTORIALS)
    return (("Getting started", FIRST), ("Calculations", calcs),
            ("Menus of the model window", main), ("Menus of the interpretation", interp),
            ("Tutorials", (("tutorials", "Tutorials", _tutorials),) + tuts),
            ("Validation cases", (("cases", "The validation cases", _cases),)))


GROUPS = _groups()
#: every page, in the order of the tree: (key, title, body)
PAGES = tuple(p for _g, pages in GROUPS for p in pages)


def page(key: str) -> str:
    """The HTML of a page, in the reader's language."""
    for k, _title, body in PAGES:
        if k == key:
            return body()
    raise KeyError(f"no help page {key!r}")


# ------------------------------------------------------------------ the window
class LocalBrowser(QTextBrowser):
    """A browser that follows no link itself and loads no resource it was
    not given: no network (RF-21)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.refused: list[str] = []

    def loadResource(self, kind, url):  # noqa: N802 - Qt's name
        self.refused.append(url.toString())
        return None


class HelpWindow(QDialog):
    """The pages as a tree on the left (``GROUPS``), the page on the right.
    ``parent`` is the window it belongs to: the window of the model, or the
    dialog where F1 was pressed (a modal dialog blocks every window that is
    not its own; spec 032, D8)."""

    def __init__(self, main, parent=None):
        super().__init__(parent if parent is not None else main)
        self.main = main
        self.setWindowTitle(tr("Help"))
        lay = QHBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.items: dict[str, QTreeWidgetItem] = {}
        for group, pages in GROUPS:
            top = QTreeWidgetItem([tr(group)])
            top.setData(0, 256, pages[0][0])                 # a group shows its first page
            self.tree.addTopLevelItem(top)
            for key, title, _body in pages:
                item = QTreeWidgetItem([tr(title)])
                item.setData(0, 256, key)                    # Qt.UserRole
                top.addChild(item)
                self.items[key] = item
        self.tree.setMaximumWidth(300)
        self.tree.currentItemChanged.connect(
            lambda item, _old: item is not None and self.show_page(item.data(0, 256)))
        self.browser = LocalBrowser()
        self.browser.anchorClicked.connect(self.follow)
        lay.addWidget(self.tree)
        lay.addWidget(self.browser, 1)
        self.resize(980, 680)
        self.key = ""
        self.show_page("start")

    def show_page(self, key: str) -> None:
        self.key = key
        self.browser.setHtml(page(key))
        item = self.items[key]
        if self.tree.currentItem() is not item:
            self.tree.blockSignals(True)
            self.tree.setCurrentItem(item)
            self.tree.blockSignals(False)

    def show_sheet(self, case_id: str) -> None:
        c = next(c for c in cases() if c.id == case_id)
        self.key = "sheet:" + case_id
        self.browser.setMarkdown((c.folder / "caso.md").read_text(encoding="utf-8"))

    def follow(self, url: QUrl) -> Optional[str]:
        """A link: a page, a sheet, or a copy of a case's model; anything
        else is not followed (said). What was said, or None."""
        scheme, what = url.scheme(), url.path() or url.toString().split(":", 1)[-1]
        if scheme == "page":
            self.show_page(what)
        elif scheme == "sheet":
            self.show_sheet(what)
        elif scheme == "case":
            return self.open_case(what)
        elif scheme == "tutorial":
            return self.open_tutorial(what)
        else:
            said = tr("The help follows no link out of it: %s") % url.toString()
            self.main.statusBar().showMessage(said, 15000)
            return said
        return None

    def ask_folder(self) -> Optional[str]:
        from .. import files
        return files.ask_folder(self, tr("Where the copy of the case goes"))

    def open_case(self, case_id: str) -> Optional[str]:
        """A copy of the case's model, in a folder asked for, opened in the
        window; the case's own file is never opened. What was said, or None."""
        c = next(c for c in cases() if c.id == case_id)
        folder = self.ask_folder()
        if not folder:
            return None
        target = Path(folder) / f"caso-{c.id.split('-')[0]}.ogrfem2d"
        if target.exists():
            said = tr("There is already a file %s: choose another folder.") % target.name
            self.main.statusBar().showMessage(said, 15000)
            return said
        shutil.copyfile(c.model, target)
        self.main.open_path(str(target))
        return None

    def open_tutorial(self, key: str) -> Optional[str]:
        """A copy of a tutorial's model, in a folder asked for, opened in the
        window; the tutorial's own file is never opened. What was said, or None."""
        from ... import tutorials
        folder = self.ask_folder()
        if not folder:
            return None
        target = Path(folder) / f"tutorial-{key.split('-')[0]}.ogrfem2d"
        if target.exists():
            said = tr("There is already a file %s: choose another folder.") % target.name
            self.main.statusBar().showMessage(said, 15000)
            return said
        shutil.copyfile(tutorials.model_path(key), target)
        self.main.open_path(str(target))
        return None
