# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.144 (spec 032, T2; D14) — no commercial product name in what this
program is made of or distributes.

``AGENTS.md`` («Documentación de referencia»): the reference programs are
read to learn WHAT a function does; the code cannot carry any reference to
those products or their trademarks, nor copy their text. The pattern is OGR
Core's (``tests/test_no_vendor_names_v10.py``) and OGR Slip2D's, with the
same names, **assembled from halves**: spelled out, this file would be the
one place in the tree carrying them and would have to exempt itself. It
does not: it is scanned like every other file.

**What it scans**: every versioned file of the kinds below, outside the
working records. The installer carries the program, its help, its
tutorials, the validation cases' sheets and the notices; the repository
carries the code, the workflows and the documentation of the engine.

**What it does not**: the working records, ``spec/`` and
``docs/changelog/``, which say what the reference program did when it was
reproduced (that is their job, and they are not distributed); and the
validation cases' sheets, ``validacion/casos/*/caso.md`` and
``esperado.json``, which may cite a value published in a manual (AGENTS.md,
a ``comparacion``). Those never reach a public page with a name in them:
``validacion/paginas.py`` refuses to write such a page and says which
(spec 032, D9; the test of part D). Found when this test was written
(2026-12-15): case 037, a comparison, names the reference program in its
sheet and in a key of its ``esperado.json``; reported to the owner, not
changed (rule 6; a case is not touched to make a change pass).
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent

# Split on purpose (above). ``Phase 2`` with a space is a phase of a plan
# and stays legal: the pattern needs the digit right after the name.
_NAME = "Sli" + "de"
_BRANDS = ("Rocs" + "cience", "GeoSt" + "udio", "SLO" + "PE/W", "SE" + "EP/W")
_FEM_NAMES = ("Pha" + "se2", "R" + "S2")

FORBIDDEN = re.compile("|".join(
    [r"\b" + _NAME + r"[0-9]?\b"]
    + [r"\b" + n + r"\b" for n in _FEM_NAMES]
    + [re.escape(s) for s in _BRANDS]))

#: the kinds of file read
SUFFIXES = {".py", ".md", ".json", ".toml", ".yml", ".yaml", ".txt", ".iss", ".wxs", ".wxl",
            ".xml", ".html", ".desktop", ".in", ".sh", ".cfg"}
#: the working records and the cases' sheets (above), from the root
OUT_OF_SCOPE = ("spec/", "docs/changelog/", "validacion/casos/")


def scanned(root: Path = _ROOT) -> list:
    files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                           cwd=root, capture_output=True, text=True, check=True).stdout.split()
    out = []
    for name in files:
        if name.startswith(OUT_OF_SCOPE):
            continue
        path = root / name
        if path.suffix.lower() in SUFFIXES or path.name in ("LICENSE", "README"):
            if path.is_file():
                out.append(path)
    return out


def hits(paths) -> list:
    found = []
    for p in paths:
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if FORBIDDEN.search(line):
                found.append(f"{p.name}:{n}: {line.strip()[:90]}")
    return found


class TestNoVendorNames:
    def test_nothing_scanned_names_a_product(self):
        got = hits(scanned())
        assert not got, ("these lines name a commercial product; cite the original scientific "
                         "source, or say «the reference»:\n" + "\n".join(got[:20]))

    def test_the_scan_looks_at_the_program_and_itself(self):
        names = {p.resolve() for p in scanned()}
        assert Path(__file__).resolve() in names
        assert (_ROOT / "ogr_fem2d" / "gui" / "help" / "__init__.py").resolve() in names
        assert (_ROOT / "README.md").resolve() in names
        assert len(names) > 300

    def test_a_name_written_is_caught(self):
        with tempfile.TemporaryDirectory() as d:
            for word in (_NAME + "2", "Rocs" + "cience", "R" + "S2", "Pha" + "se2"):
                p = Path(d) / "x.py"
                p.write_text(f"# computed as {word} does\n", encoding="utf-8")
                assert hits([p]), word

    def test_what_is_not_a_name_passes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.py"
            p.write_text("# Phase 2 of the plan; slides; OGR Slip2D; RS232; a slide plane\n",
                         encoding="utf-8")
            assert not hits([p])
