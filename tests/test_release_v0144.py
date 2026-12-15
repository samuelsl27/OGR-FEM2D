# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
v0.0.144 (spec 032, T1; D13) — the version, in every place it is written,
is one, and a release can only be cut from pins that are tags.

Invariants protected:

* ``VERSION_SITES`` is **the list that rules** (the publishing order,
  ``docs/publicar.md``, reads it): every file that writes the version of
  the program, with the pattern that finds it. They all say the same
  version, and it has the form ``X.Y.Z`` of a release;
* both shared packages are **pinned to tags** (``@vX.Y.Z``), never to a
  branch or a commit: an installer is the program at a tag, and so must be
  what it was built against (ADR-0002, ADR-0005);
* the check has teeth: a copy of the sites with one of them changed, or a
  pin to a branch, fails it.

What ``test_project_setup_v001`` already holds stays there: that
``pyproject.toml`` and ``ogr_fem2d.__version__`` agree, that the version has
its changelog, and that the core imported is the one pinned.
"""
from __future__ import annotations

import re
import tempfile
import tomllib
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent

#: file (from the root) -> the pattern whose first group is the version
VERSION_SITES = {
    "pyproject.toml": r'^version\s*=\s*"([^"]+)"',
    "ogr_fem2d/__init__.py": r'^__version__\s*=\s*"([^"]+)"',
}

#: the shared packages, which must be pinned to a tag
PINNED = ("ogr-core", "ogr-gui")


def versions(root: Path) -> dict:
    """Each site and the version it writes (None when it writes none)."""
    out = {}
    for name, pattern in VERSION_SITES.items():
        text = (root / name).read_text(encoding="utf-8")
        m = re.search(pattern, text, re.MULTILINE)
        out[name] = m.group(1) if m else None
    return out


def pins(pyproject: Path) -> dict:
    """Each shared package and its requirement as written."""
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    out = {}
    for req in data["project"]["dependencies"]:
        name = re.match(r"\s*([A-Za-z0-9._-]+)", req).group(1).lower()
        if name in PINNED:
            out[name] = req
    return out


def pin_is_a_tag(req: str) -> bool:
    return re.search(r"@\s*git\+https://\S+@v\d+\.\d+\.\d+\s*$", req.split(";")[0]) is not None


def problems(root: Path) -> list:
    found = versions(root)
    said = []
    if None in found.values():
        said.append(f"a site without its version: {found}")
    if len(set(found.values())) != 1:
        said.append(f"more than one version: {found}")
    for v in set(found.values()) - {None}:
        if not re.fullmatch(r"\d+\.\d+\.\d+", v):
            said.append(f"not a release number: {v}")
    got = pins(root / "pyproject.toml")
    for name in PINNED:
        if name not in got:
            said.append(f"{name} is not a dependency")
        elif not pin_is_a_tag(got[name]):
            said.append(f"{name} is not pinned to a tag: {got[name]}")
    return said


def _copy(where: Path) -> Path:
    for name in VERSION_SITES:
        target = where / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((_ROOT / name).read_text(encoding="utf-8"), encoding="utf-8")
    return where


class TestOneVersion:
    def test_every_site_says_the_same_release(self):
        assert problems(_ROOT) == []

    def test_every_site_exists_and_writes_it(self):
        assert all(versions(_ROOT).values())

    def test_a_site_that_differs_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy(Path(d))
            init = root / "ogr_fem2d" / "__init__.py"
            init.write_text(re.sub(r'__version__\s*=\s*"[^"]+"', '__version__ = "9.9.9"',
                                   init.read_text(encoding="utf-8")), encoding="utf-8")
            assert any("more than one version" in p for p in problems(root))

    def test_a_site_without_the_version_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy(Path(d))
            (root / "ogr_fem2d" / "__init__.py").write_text("# nothing\n", encoding="utf-8")
            assert any("without its version" in p for p in problems(root))

    def test_a_version_that_is_not_a_release_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy(Path(d))
            for name, pattern in VERSION_SITES.items():
                path = root / name
                text = path.read_text(encoding="utf-8")
                old = re.search(pattern, text, re.MULTILINE).group(1)
                path.write_text(text.replace(f'"{old}"', '"0.0.1.dev0"', 1), encoding="utf-8")
            assert any("not a release number" in p for p in problems(root))


class TestThePinsAreTags:
    def test_both_shared_packages_are_pinned_to_tags(self):
        got = pins(_ROOT / "pyproject.toml")
        assert set(got) == set(PINNED)
        assert all(pin_is_a_tag(r) for r in got.values()), got

    def test_a_branch_or_a_range_is_not_a_tag(self):
        assert not pin_is_a_tag("ogr-core @ git+https://github.com/samuelsl27/OGR-Core@main")
        assert not pin_is_a_tag("ogr-core>=0.2")
        assert not pin_is_a_tag("ogr-core @ git+https://github.com/samuelsl27/OGR-Core@3ec4fc8")
        assert pin_is_a_tag("ogr-gui @ git+https://github.com/samuelsl27/OGR-GUI@v0.2.0")

    def test_a_pin_to_a_branch_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = _copy(Path(d))
            py = root / "pyproject.toml"
            py.write_text(re.sub(r"OGR-GUI@v[\d.]+", "OGR-GUI@main",
                                 py.read_text(encoding="utf-8")), encoding="utf-8")
            assert any("ogr-gui is not pinned to a tag" in p for p in problems(root))
