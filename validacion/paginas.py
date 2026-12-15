# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Las páginas de los casos de validación (spec 032, D9; RF-10 a RF-12).

    .venv/Scripts/python validacion/paginas.py --registro build/registro
    .venv/Scripts/python validacion/paginas.py --registro build/registro --salida build/paginas

Una página por carpeta de ``validacion/casos`` (menos la plantilla) y un
índice, en HTML estático **sin ningún recurso de fuera** (el estilo, en la
propia página), en español como las fichas. Cada página lleva lo que pide el
RF-10: la fuente científica, el tipo de referencia (una ``comparacion`` se
dice como tal: «comparación, no validación»), la malla con que se fijó la
tolerancia, la tolerancia, lo esperado (el ``esperado.json``, legible), la
ficha entera (``caso.md``) y **lo que midió esta versión** con su veredicto,
del registro que escriben los tests de los casos y el banco
(``validacion/registro.py``).

* **Un caso que no cumple sale en rojo** y lo dice arriba (RF-12); uno sin
  anotación en el registro, «no medido en esta versión»; uno que su test
  declara pendiente (un hallazgo sin malla fijada), lo dice.
* **Nunca una página con una marca comercial** (RF-11; spec 032, D14): si el
  texto de un caso nombra un producto, la página no se escribe y el índice
  lo dice («retenida: nombra un producto; cambiar la ficha»). El caso no se
  toca aquí.

Sin dependencias: un conversor mínimo de Markdown (títulos, párrafos,
listas, tablas, código y énfasis) basta para las fichas.

Autor: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "validacion" / "casos"
sys.path.insert(0, str(ROOT))

from validacion import registro  # noqa: E402

#: veredictos de una página
CUMPLE, NO_CUMPLE, NO_MEDIDO, PENDIENTE, RETENIDA = (
    "cumple", "no cumple", "no medido en esta versión", "pendiente", "retenida")
COLOR = {CUMPLE: "#1b7a3a", NO_CUMPLE: "#b3261e", NO_MEDIDO: "#8a6d00",
         PENDIENTE: "#5a5a5a", RETENIDA: "#5a5a5a"}

STYLE = ("body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:980px;margin:2em auto;"
         "padding:0 1em;color:#1d1d1d;line-height:1.45}table{border-collapse:collapse;margin:.6em 0}"
         "td,th{border:1px solid #bbb;padding:.25em .5em;vertical-align:top;text-align:left}"
         "th{background:#eef1f5}code,pre{background:#f4f4f4;font-size:90%}pre{padding:.6em;"
         "overflow-x:auto}.v{color:#fff;padding:.15em .5em;border-radius:3px;font-weight:600}"
         "small{color:#555}")


# ------------------------------------------------------------ the brands
def _forbidden() -> re.Pattern:
    """The pattern of the test of the brands (spec 032, D14), from its file:
    one list, not two."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_fem2d_vendor", ROOT / "tests" / "test_no_vendor_names_v0144.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FORBIDDEN


# ------------------------------------------------------------ markdown
def _inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])", r"<i>\1</i>", out)
    return out


def markdown(text: str) -> str:
    """The Markdown of a sheet, as HTML: headings, paragraphs, lists, tables,
    fenced code, bold, italics and code spans."""
    out, para, lines = [], [], text.splitlines()
    k = 0

    def flush():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
    while k < len(lines):
        line = lines[k]
        s = line.strip()
        if s.startswith("```"):
            flush()
            block = []
            k += 1
            while k < len(lines) and not lines[k].strip().startswith("```"):
                block.append(lines[k])
                k += 1
            out.append("<pre>" + html.escape("\n".join(block)) + "</pre>")
        elif re.match(r"#{1,6} ", s):
            flush()
            level = len(s) - len(s.lstrip("#"))
            out.append(f"<h{min(level + 1, 6)}>{_inline(s[level:].strip())}</h{min(level + 1, 6)}>")
        elif s.startswith("|"):
            flush()
            rows = []
            while k < len(lines) and lines[k].strip().startswith("|"):
                cells = [c.strip() for c in lines[k].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                k += 1
            k -= 1
            if rows:
                head = "".join(f"<th>{_inline(c)}</th>" for c in rows[0])
                body = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>"
                               for r in rows[1:])
                out.append(f"<table><tr>{head}</tr>{body}</table>")
        elif re.match(r"([-*]|\d+\.) ", s):
            flush()
            items = []
            while k < len(lines) and re.match(r"\s*([-*]|\d+\.) ", lines[k]):
                item = re.sub(r"^\s*([-*]|\d+\.) ", "", lines[k])
                k += 1
                while k < len(lines) and lines[k].startswith("  ") and lines[k].strip() and \
                        not re.match(r"\s*([-*]|\d+\.) ", lines[k]):
                    item += " " + lines[k].strip()
                    k += 1
                items.append(f"<li>{_inline(item)}</li>")
            k -= 1
            out.append("<ul>" + "".join(items) + "</ul>")
        elif not s:
            flush()
        else:
            para.append(s)
        k += 1
    flush()
    return "\n".join(out)


# ------------------------------------------------------------ one case
def pending() -> dict:
    """The cases the suite declares pending (a finding without a fixed
    mesh), with why: tests/test_validation_cases_v001.py, PENDING."""
    import ast
    src = (ROOT / "tests" / "test_validation_cases_v001.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        target = getattr(node, "target", None) or (node.targets[0] if isinstance(node, ast.Assign)
                                                   else None)
        if isinstance(target, ast.Name) and target.id == "PENDING":
            return ast.literal_eval(node.value)
    return {}


def bench() -> set:
    out = set()
    for d in CASES.iterdir():
        e = d / "esperado.json"
        if e.exists() and json.loads(e.read_text(encoding="utf-8")).get("se_corre_en") == "banco":
            out.add(d.name)
    return out


def verdict(case: str, notes: list, pending_cases: dict) -> str:
    if notes:
        return NO_CUMPLE if any(n["veredicto"] != registro.CUMPLE for n in notes) else CUMPLE
    return PENDIENTE if case in pending_cases else NO_MEDIDO


def _tolerance(e: dict) -> str:
    if e.get("tolerancia_relativa") is not None:
        return f"{100 * float(e['tolerancia_relativa']):g} % relativa"
    if e.get("tolerancia_absoluta") is not None:
        return f"{float(e['tolerancia_absoluta']):g} absoluta"
    if e.get("tolerancias"):
        return "por magnitud y variante: ver lo esperado"
    return "sin tolerancia (una comparación)"


def _kind(e: dict) -> str:
    kind = e.get("tipo_referencia", "")
    return "comparación, no validación" if kind == "comparacion" else kind


def _mesh(e: dict) -> str:
    for where in (e.get("modelo") or {}, e):
        mesh = where.get("malla") if isinstance(where, dict) else None
        if mesh:
            return json.dumps(mesh, ensure_ascii=False)[:600]
    return "la del caso (ver la ficha)"


def page(folder: Path, notes: list, state: str, version: str) -> str:
    e = json.loads((folder / "esperado.json").read_text(encoding="utf-8"))
    sheet = (folder / "caso.md").read_text(encoding="utf-8")
    title = sheet.splitlines()[0].lstrip("# ").strip()
    badge = f"<span class='v' style='background:{COLOR[state]}'>{html.escape(state)}</span>"
    rows = [("Ficha de trabajo", e.get("ficha", "")), ("Fuente científica", e.get("fuente", "")),
            ("Tipo de referencia", _kind(e)), ("Tolerancia", _tolerance(e)),
            ("Malla y elemento", _mesh(e)), ("Dónde se mide",
                                             "en el banco" if e.get("se_corre_en") == "banco"
                                             else "en la suite de tests")]
    measured = []
    for n in notes:
        measured.append(f"<tr><td><code>{html.escape(n['test'])}</code></td>"
                        f"<td>{html.escape(n['veredicto'])}</td>"
                        f"<td><pre>{html.escape(json.dumps(n['medido'], ensure_ascii=False, indent=1)[:4000])}</pre>"
                        + (f"<br><small>{html.escape(n['mensaje'][:600])}</small>" if n["mensaje"] else "")
                        + "</td></tr>")
    said = {NO_CUMPLE: "<p><b>Este caso NO CUMPLE en esta versión.</b> El fallo está en el código "
                       "o en el valor de referencia; averiguar cuál es el trabajo que hace útil la "
                       "validación.</p>",
            NO_MEDIDO: "<p><b>No medido en esta versión</b>: ni la suite ni el banco lo anotaron "
                       "en el registro de esta corrida.</p>",
            PENDIENTE: "<p><b>Pendiente</b>: un hallazgo sin malla fijada; no se mide (su ficha "
                       "dice por qué).</p>"}.get(state, "")
    return (f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>{html.escape(title)}"
            f" — OGR FEM2D</title><style>{STYLE}</style></head><body>"
            f"<p><a href='index.html'>Casos de validación</a> · OGR FEM2D {html.escape(version)}</p>"
            f"<h1>{html.escape(title)} {badge}</h1>{said}"
            "<table>" + "".join(f"<tr><th>{k}</th><td>{html.escape(str(v))}</td></tr>"
                                for k, v in rows) + "</table>"
            "<h2>Lo medido en esta versión</h2>"
            + ("<table><tr><th>Test</th><th>Veredicto</th><th>Medido</th></tr>"
               + "".join(measured) + "</table>" if measured else "<p>Nada anotado.</p>")
            + "<h2>Lo esperado (<code>esperado.json</code>)</h2><pre>"
            + html.escape(json.dumps(e, ensure_ascii=False, indent=2)) + "</pre>"
            + "<h2>La ficha (<code>caso.md</code>)</h2>" + markdown(sheet)
            + "</body></html>")


# ------------------------------------------------------------ all of them
def generate(record: Optional[Path], out: Path, cases_dir: Path = CASES) -> dict:
    """Write the pages; what each case got: {case: state}."""
    out.mkdir(parents=True, exist_ok=True)
    notes = registro.leer(record) if record is not None and Path(record).is_dir() else {}
    version, commit = registro._version()
    forbidden = _forbidden()
    pend = pending()
    states, index = {}, []
    for folder in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        if folder.name.startswith("000") or not (folder / "esperado.json").exists():
            continue
        case_notes = notes.get(folder.name, [])
        state = verdict(folder.name, case_notes, pend)
        text = page(folder, case_notes, state, version)
        e = json.loads((folder / "esperado.json").read_text(encoding="utf-8"))
        title = (folder / "caso.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        if forbidden.search(text):
            # held back: nothing of the case's text goes out, not even in the index
            state = RETENIDA
            target = out / f"{folder.name}.html"
            if target.exists():
                target.unlink()
            states[folder.name] = state
            index.append(f"<tr><td>{html.escape(folder.name)}</td><td colspan='4'>retenida: el "
                         "texto del caso nombra un producto comercial (cambiar la ficha)</td>"
                         f"<td><span class='v' style='background:{COLOR[state]}'>{state}</span>"
                         " (nombra un producto: cambiar la ficha)</td></tr>")
            continue
        (out / f"{folder.name}.html").write_text(text, encoding="utf-8")
        link = f"<a href='{folder.name}.html'>{html.escape(title.strip())}</a>"
        states[folder.name] = state
        why = ""
        index.append(f"<tr><td>{link}</td><td>{html.escape(e.get('ficha', ''))}</td>"
                     f"<td>{html.escape(str(e.get('fuente', ''))[:160])}</td>"
                     f"<td>{html.escape(_kind(e))}</td><td>{html.escape(_tolerance(e))}</td>"
                     f"<td><span class='v' style='background:{COLOR[state]}'>"
                     f"{html.escape(state)}</span>{why}</td></tr>")
    counts = {s: sum(1 for v in states.values() if v == s) for s in COLOR}
    summary = ", ".join(f"{n} {s}" for s, n in counts.items() if n)
    (out / "index.html").write_text(
        f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>Casos de validación — "
        f"OGR FEM2D {html.escape(version)}</title><style>{STYLE}</style></head><body>"
        f"<h1>Casos de validación de OGR FEM2D {html.escape(version)}</h1>"
        f"<p><small>Commit {html.escape(commit)}. Cada caso se compara con una referencia externa "
        "(una solución cerrada, un caso publicado o una identidad) con una tolerancia fijada antes "
        "de medir; una comparación con otro cálculo se dice como tal. Lo medido es el registro de "
        f"esta versión.</small></p><p>{html.escape(summary)}.</p>"
        "<table><tr><th>Caso</th><th>Ficha</th><th>Fuente</th><th>Tipo</th><th>Tolerancia</th>"
        "<th>En esta versión</th></tr>" + "".join(index) + "</table></body></html>",
        encoding="utf-8")
    return states


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--registro", type=Path, default=None,
                        help="la carpeta del registro (OGR_FEM2D_REGISTRO de la corrida)")
    parser.add_argument("--salida", type=Path, default=ROOT / "build" / "paginas")
    args = parser.parse_args(argv)
    states = generate(args.registro, args.salida)
    for case, state in states.items():
        print(f"{case}: {state}")
    counts = {s: sum(1 for v in states.values() if v == s) for s in COLOR}
    print("páginas en", args.salida, "—", ", ".join(f"{n} {s}" for s, n in counts.items() if n))
    return 1 if counts[NO_CUMPLE] else 0


if __name__ == "__main__":
    sys.exit(main())
