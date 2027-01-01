# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
v0.0.197 (spec 039, D10; 006-09) — what the frozen validation cases leave out.

Invariants protected:

* **nothing excluded is imported**: a process that loads what
  ``poc/freeze/casos.py`` loads has none of ``EXCLUDES`` among its modules,
  so leaving them out cannot break the frozen program (before the CI builds
  it);
* the command of PyInstaller carries every exclusion;
* ``largest`` adds up the files by folder, the largest first;
* **a library is counted once** (v0.0.200): neither the total nor the folders
  follow the symbolic links PyInstaller puts at the top on Linux and macOS,
  so the folders add up to the total. Where the system lets no link be made
  (Windows without the privilege), a file that says it is one stands for it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("freeze_build", _ROOT / "poc/freeze/build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


class TestTheFrozenCases:
    def test_they_import_nothing_excluded(self):
        code = ("import runpy, sys; sys.path[:0] = [r'%s', r'%s']; "
                "runpy.run_path(r'%s', run_name='casos'); "
                "print(' '.join(sorted({m.split('.')[0] for m in sys.modules})))"
                % (_ROOT, _ROOT / "tests", _ROOT / "poc/freeze/casos.py"))
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              check=True, cwd=_ROOT)
        loaded = set(done.stdout.split())
        assert {"numpy", "scipy", "ogr_fem2d"} <= loaded, done.stdout
        assert sorted(loaded & set(build.EXCLUDES)) == []

    def test_the_command_leaves_them_out(self):
        asked = []
        kept = build.subprocess
        build.subprocess = SimpleNamespace(
            run=lambda command, **_k: asked.append(command) or SimpleNamespace(returncode=0))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                assert build.build() == 0
        finally:
            build.subprocess = kept
        command = asked[0]
        out = [command[k + 1] for k, x in enumerate(command) if x == "--exclude-module"]
        assert out == list(build.EXCLUDES) and "PySide6" in out


class TestTheLargest:
    def test_by_folder(self):
        with tempfile.TemporaryDirectory() as d:
            inside = Path(d) / "_internal"
            for name, size in (("scipy/a.so", 300), ("scipy/deep/b.so", 300), ("numpy/c.so", 500),
                               ("loose.dll", 40), ("small/x", 1)):
                f = inside / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"0" * size)
            assert build.largest(Path(d), 3) == [("scipy", 600), ("numpy", 500), ("(files)", 40)]
            assert build.said_largest(Path(d)).startswith("largest folders: scipy")

    def test_a_linked_library_counts_once(self):
        kept = Path.is_symlink
        with tempfile.TemporaryDirectory() as d:
            program = Path(d)
            library = program / "_internal" / "scipy.libs" / "libopenblas.so"
            library.parent.mkdir(parents=True)
            library.write_bytes(b"0" * 300)
            (program / "ogr-fem2d-casos").write_bytes(b"0" * 20)
            link = program / "_internal" / library.name
            try:
                try:
                    os.symlink(library, link)
                except OSError:
                    link.write_bytes(library.read_bytes())
                    Path.is_symlink = lambda self: self == link or kept(self)
                assert link.is_file() and link.stat().st_size == 300
                assert build.total(program) == 320              # the library and the executable
                assert build.largest(program) == [("scipy.libs", 300)]
            finally:
                Path.is_symlink = kept
