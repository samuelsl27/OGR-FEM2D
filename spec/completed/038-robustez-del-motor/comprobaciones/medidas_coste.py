# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The three measures of spec 038, D14. Not a test: it prints seconds and bytes
of this machine.

    .venv/Scripts/python <this folder>/medidas_coste.py capas
    .venv/Scripts/python <this folder>/medidas_coste.py juntas <spacing> [solo-malla]
    .venv/Scripts/python <this folder>/medidas_coste.py memoria

* ``capas`` (013-07): the lined tunnel of case 025 with a strength in its
  liner, so that the layers are looked at, with 10 and 100 layers: the
  seconds of the stage and those of the beams' updates;
* ``juntas`` (015-14): a square of 40 m with a network of horizontal
  joints every ``spacing`` metres, of 0.6 of it with bridges of 0.4: how many
  joints, the seconds to draw them, to mesh and to calculate;
* ``memoria`` (011-13): the peak memory of one process that solves an
  increment of the circular footing (case 010) on its mesh and on a coarser one.

Author: Samuel Sáez López
"""
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "ogr_fem2d").is_dir())
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from ogr_fem2d.engine import analysis  # noqa: E402
from ogr_fem2d.engine.compiled import RUST  # noqa: E402


def capas():
    import _lined
    from ogr_fem2d.engine.reference import beam as bm
    spent = [0.0, 0]
    update = bm.Beams.update

    def timed(self, *a, **k):
        t = time.perf_counter()
        try:
            return update(self, *a, **k)
        finally:
            spent[0] += time.perf_counter() - t
            spent[1] += 1
    bm.Beams.update = timed
    for strength, what in ((None, "elastico"), (150.0, "con resistencia")):
        for layers in (10, 100):
            kw = {} if strength is None else dict(tension=strength, compression=strength)
            section = replace(_lined.liner_section(**kw), layers=layers)
            _m, e = _lined.tunnel(n_radial=24, n_theta=24, section=section, steps=10,
                                  max_iterations=40)
            spent[:] = [0.0, 0]
            t = time.perf_counter()
            out = analysis.run(e, RUST)[0]
            whole = time.perf_counter() - t
            print(f"capas={layers} {what}: {len(e.beams)} vigas, {len(e.elements)} T6, "
                  f"{sum(i.iterations for i in out.increments)} iteraciones, {whole:.2f} s; "
                  f"vigas {spent[0]:.2f} s en {spent[1]} llamadas "
                  f"({100 * spent[0] / whole:.0f} %)", flush=True)


def juntas(spacing, only_mesh):
    from ogr_fem2d.mesh import geometry as g
    from ogr_fem2d.model import model as md
    from ogr_fem2d.model import edit, translate
    size = 40.0
    m = md.Model(
        boundaries=(md.Boundary("ext", md.EXTERNAL, ((0.0, 0.0), (size, 0.0), (size, size),
                                                     (0.0, size)), True, name="Exterior"),),
        materials=(md.Material("rock", "Roca", 1.0e7, 0.25, 25.0, md.BODY_FORCE),),
        assignments=(md.Assignment((0.37 * size, 0.41 * size), "rock", (False,)),),
        conditions=(md.Condition(md.FREE, md.Span("ext", (size, size), (0.0, size)), None,
                                 (True,)),),
        joint_properties=(md.JointProperty("j", "Junta", kn=1.0e7, ks=1.0e6, cohesion=100.0,
                                           phi=35.0),),
        mesh_settings=g.MeshSettings(boundary_nodes=max(80, int(3 * size / spacing))))
    t = time.perf_counter()
    m = edit.add_joint_network(m, "ext", 0.0, spacing, "j", (0.0, 0.5 * spacing),
                               0.6 * spacing, 0.4 * spacing, 0.5)
    n = len(m.joints)
    print(f"{n} juntas dibujadas en {time.perf_counter() - t:.1f} s", flush=True)
    t = time.perf_counter()
    m = translate.mesh(m)
    meshed = time.perf_counter() - t
    print(f"{n} juntas: {len(m.mesh.elements)} T6, malla {meshed:.1f} s", flush=True)
    if only_mesh:
        return
    t = time.perf_counter()
    e = translate.to_engine(m)
    made = time.perf_counter() - t
    e = replace(e, stages=(replace(e.stages[0], steps=1),))
    t = time.perf_counter()
    out = analysis.run(e, RUST)[0]
    print(f"   traducir {made:.1f} s, calcular {time.perf_counter() - t:.1f} s "
          f"({sum(i.iterations for i in out.increments)} iteraciones, "
          f"{len(e.joints)} elementos de junta)", flush=True)


def memoria():
    import math

    import _footing as ft
    from ogr_core.processes import available_memory, peak_memory, workers_for_memory
    from ogr_fem2d.engine import model as em
    from ogr_fem2d.engine.reference.mohr_coulomb import MohrCoulomb
    law = MohrCoulomb(ft.E, ft.NU, ft.C, math.radians(20.0), math.radians(20.0))
    base = peak_memory()
    for h0 in (0.25, 0.125):
        mesh = ft.mesh_for(30.0, 30.0, h0, 1.5 ** (h0 / 2.0 if h0 != 0.125 else 0.125))
        e = ft.rigid(mesh, [0.02], dict(tolerance=1e-7, max_iterations=50, steps=2, max_cuts=4),
                     law, em.AXISYMMETRIC)
        t = time.perf_counter()
        analysis.run(e, RUST)
        peak = peak_memory()
        print(f"h0={h0}: {len(e.elements)} T6, {2 * len(e.nodes)} gdl, "
              f"{time.perf_counter() - t:.1f} s; pico del proceso {peak / 2**20:.0f} MB "
              f"({base / 2**20:.0f} antes de empezar); caben {workers_for_memory(32, peak)} de 32 "
              f"con {available_memory() / 2**30:.1f} GB libres", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "juntas":
        juntas(float(sys.argv[2]), len(sys.argv) > 3)
    else:
        {"capas": capas, "memoria": memoria}[sys.argv[1]]()
