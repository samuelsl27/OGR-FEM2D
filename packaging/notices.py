# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
Write ``THIRD-PARTY-NOTICES.md`` (spec 032, D5; RF-3): every library the
frozen program carries, with its licence and where its source is.

    .venv/Scripts/python packaging/notices.py           # rewrite the file
    .venv/Scripts/python packaging/notices.py --check   # 1 if it is out of date

Two lists, both read, not typed:

* **the Python distributions**: the closure of what ``ogr-fem2d`` depends on
  at run time (``importlib.metadata``: name, version, licence, home), from
  the environment the program is frozen in;
* **the crates of the engine**: every package of ``rust/Cargo.lock``, with
  the licence and the repository ``cargo metadata --offline`` gives.

And one written here: the native libraries that come inside those wheels
(Qt, HDF5, GEOS, OpenBLAS…), which have no metadata of their own.
``tests/test_help_v0145.py`` holds the file to ``Cargo.lock`` and to the
distributions the program imports.

Author: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "THIRD-PARTY-NOTICES.md"
#: what the program imports at run time (pyproject.toml, dependencies)
ROOTS = ("ogr-core", "numpy", "scipy", "h5py", "ogr-gui", "PySide6", "qtawesome", "matplotlib")
#: the native libraries inside the wheels: (name, licence, in, source)
NATIVE = (
    ("Python", "PSF-2.0", "the interpreter", "https://www.python.org"),
    ("Qt 6", "LGPL-3.0-only", "PySide6", "https://download.qt.io/official_releases/qt/"),
    ("HDF5", "BSD-3-Clause (HDF5 licence)", "h5py", "https://github.com/HDFGroup/hdf5"),
    ("GEOS", "LGPL-2.1-or-later", "shapely", "https://github.com/libgeos/geos"),
    ("OpenBLAS", "BSD-3-Clause", "numpy, scipy", "https://github.com/OpenMathLib/OpenBLAS"),
    ("libjpeg-turbo, libpng, zlib, FreeType and the other image libraries", "their own "
     "(IJG, libpng, Zlib, FTL)", "pillow, matplotlib", "https://github.com/python-pillow/Pillow"),
    ("Font Awesome Free (icons)", "CC BY 4.0 and SIL OFL 1.1", "qtawesome",
     "https://github.com/FortAwesome/Font-Awesome"),
)


def canonical(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def python_closure(roots=ROOTS) -> dict:
    """Every distribution reached from ``roots`` by its run-time
    requirements in this environment: canonical name -> metadata."""
    seen: dict = {}
    stack = list(roots)
    while stack:
        name = stack.pop()
        key = canonical(name)
        if key in seen:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        seen[key] = dist
        for req in dist.requires or []:
            if "extra ==" in req:
                continue
            marker = req.split(";", 1)[1] if ";" in req else ""
            if marker and not _marker_holds(marker):
                continue
            stack.append(re.match(r"[A-Za-z0-9._-]+", req).group(0))
    return seen


def _marker_holds(marker: str) -> bool:
    try:
        from packaging.markers import Marker
        return Marker(marker).evaluate()
    except Exception:                                  # noqa: BLE001 - no packaging: keep it
        return True


def _licence(dist) -> str:
    m = dist.metadata
    text = m.get("License-Expression") or ""
    if not text:
        classifiers = [c.split("::")[-1].strip() for c in m.get_all("Classifier") or []
                       if c.startswith("License ::")]
        text = ", ".join(classifiers) or (m.get("License") or "").splitlines()[0][:60]
    return text or "see its distribution"


def _home(dist) -> str:
    m = dist.metadata
    urls = [u.split(",", 1)[-1].strip() for u in m.get_all("Project-URL") or []]
    for u in [m.get("Home-page") or ""] + urls:
        if u.startswith("http"):
            return u
    return f"https://pypi.org/project/{m['Name']}/"


def lock_packages(lock: Path = ROOT / "rust" / "Cargo.lock") -> list:
    """(name, version) of every package of ``Cargo.lock``."""
    text = lock.read_text(encoding="utf-8")
    return re.findall(r'\[\[package\]\]\s*name = "([^"]+)"\s*version = "([^"]+)"', text)


def crates() -> list:
    """(name, version, licence, repository) of every crate of the lock file,
    from ``cargo metadata --offline``."""
    out = subprocess.run(["cargo", "metadata", "--format-version", "1", "--offline"],
                         cwd=ROOT / "rust", capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    info = {(p["name"], p["version"]): (p.get("license") or "", p.get("repository") or "")
            for p in data["packages"]}
    rows = []
    for name, version in lock_packages():
        lic, repo = info.get((name, version), ("", ""))
        rows.append((name, version, lic, repo))
    return sorted(rows)


def write() -> str:
    lines = [
        "# Third-party notices — OGR FEM2D",
        "",
        "OGR FEM2D is free software under the **GNU Affero General Public License v3.0 or later**",
        "(`LICENSE`). The source of each version is at its tag,",
        "`https://github.com/samuelsl27/OGR-FEM2D/tree/vX.Y.Z` (Help > About OGR FEM2D gives the",
        "link of the version installed).",
        "",
        "The installed program carries the libraries below, each under its own licence. They are",
        "kept as separate files in the program's folder: the libraries under the LGPL (Qt,",
        "PySide6, shiboken6, GEOS) can be replaced by other builds of the same version.",
        "",
        "*Written by `packaging/notices.py` from the environment the program is frozen in and from",
        "`rust/Cargo.lock`; do not edit by hand.*",
        "",
        "## Python distributions",
        "",
        "| Distribution | Version | Licence | Source |",
        "|---|---|---|---|",
    ]
    for _key, dist in sorted(python_closure().items()):
        lines.append(f"| {dist.metadata['Name']} | {dist.version} | {_licence(dist)} | "
                     f"{_home(dist)} |")
    lines += ["", "## Native libraries inside those distributions", "",
              "| Library | Licence | Comes with | Source |", "|---|---|---|---|"]
    for name, lic, where, src in NATIVE:
        lines.append(f"| {name} | {lic} | {where} | {src} |")
    lines += ["", "## Crates of the engine (`rust/Cargo.lock`)", "",
              "The compiled engine (`ogr_fem2d._engine`) is built from these crates; the MIT,",
              "Apache-2.0, BSD and Zlib licences ask that their notices go with it: each crate's",
              "licence text is in its source, at the repository given.", "",
              "| Crate | Version | Licence | Repository |", "|---|---|---|---|"]
    for name, version, lic, repo in crates():
        if name == "ogr-fem2d-engine":
            lic, repo = "AGPL-3.0-or-later", "this program"
        lines.append(f"| {name} | {version} | {lic} | {repo} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="only say if it is out of date")
    args = parser.parse_args(argv)
    text = write()
    if args.check:
        same = TARGET.exists() and TARGET.read_text(encoding="utf-8") == text
        print("up to date" if same else f"{TARGET.name} is out of date")
        return 0 if same else 1
    TARGET.write_text(text, encoding="utf-8")
    print(f"written {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
