# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
El registro de lo que mide cada caso de validación en una versión (spec 032,
D9; RF-10 a RF-12).

Los tests de los casos comparan con su ``esperado.json`` y, hasta la
v0.0.147, callaban: nada guardaba lo que calculaba la versión. Este módulo
lo anota **sin cambiar ningún test**: un decorador en cada test de un caso
y una línea con lo medido.

    from validacion import registro

    @registro.caso("081-junta-tunel-kirsch-xfem")
    def test_the_stiff_joint(self):
        got = ...
        registro.mide(got)            # un dict (o un número) con lo medido
        assert got["tau"] <= tol

**Sin la variable ``OGR_FEM2D_REGISTRO``** el decorador devuelve la función
tal cual y ``mide`` no hace nada: ningún coste y ningún estado (regla 5).
**Con ella** (la carpeta donde se anota), el decorador envuelve el test:
anota el caso en curso, lo llama y escribe
``<carpeta>/<caso>__<módulo>.<Clase.método>.json`` con el veredicto
(«cumple» si el test pasó, «no cumple» con el mensaje si no), lo medido, la
versión y el commit; y vuelve a lanzar lo que el test lanzó. Un archivo por
test y caso: dos tramos del runner no chocan. El banco anota igual, con
``anota``. ``validacion/paginas.py`` lee la carpeta.

Autor: Samuel Sáez López (UPCT)
"""
from __future__ import annotations

import functools
import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import Optional

#: la variable que enciende el registro: la carpeta donde se anota
ENV = "OGR_FEM2D_REGISTRO"
CUMPLE, NO_CUMPLE = "cumple", "no cumple"
ROOT = Path(__file__).resolve().parents[1]

#: los casos del test en curso (con el registro encendido) y lo que mide
_en_curso: list = []
#: lo más que se guarda de un test (un test que mide dentro de un bucle de
#: miles de pares guarda los primeros y cuenta los demás) y de una lista
MAS_MEDIDAS, MAS_ELEMENTOS = 40, 24


def carpeta() -> Optional[Path]:
    value = os.environ.get(ENV)
    return Path(value) if value else None


def _json(value):
    """Lo medido, en algo que JSON sabe escribir (un ndarray, una tupla, un
    número de NumPy, un NaN)."""
    if isinstance(value, dict):
        return {str(k): _json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        head = [_json(v) for v in value[:MAS_ELEMENTOS]]
        return head + ([f"… y {len(value) - MAS_ELEMENTOS} más"] if len(value) > MAS_ELEMENTOS
                       else [])
    if hasattr(value, "tolist"):
        return _json(value.tolist())
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (int, str, bool)) or value is None:
        return value
    try:
        f = float(value)
        return f if math.isfinite(f) else str(f)
    except (TypeError, ValueError):
        return str(value)


def _version() -> tuple[str, str]:
    text = (ROOT / "ogr_fem2d" / "__init__.py").read_text(encoding="utf-8")
    version = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE).group(1)
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    return version, commit


def anota(caso: str, test: str, veredicto: str, mensaje: str = "", medido=None,
          donde: Optional[Path] = None) -> Optional[Path]:
    """Escribe una anotación (también la del banco); None sin registro."""
    donde = carpeta() if donde is None else donde
    if donde is None:
        return None
    donde.mkdir(parents=True, exist_ok=True)
    version, commit = _version()
    nombre = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{caso}__{test}") + ".json"
    path = donde / nombre
    path.write_text(json.dumps({"caso": caso, "test": test, "veredicto": veredicto,
                                "mensaje": mensaje[:2000],
                                # la lista ya va acotada por mide (MAS_MEDIDAS); cada medida, por _json
                                "medido": [_json(m) for m in (medido or [])],
                                "version": version, "commit": commit},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def caso(*casos: str):
    """El decorador de un test que mide ``casos`` (uno o varios)."""
    for c in casos:
        if not re.fullmatch(r"\d{3}-[a-z0-9-]+", c):
            raise ValueError(f"no es el nombre de la carpeta de un caso: {c!r}")

    def decorar(fn):
        fn.__registro_casos__ = casos
        if carpeta() is None:
            return fn

        @functools.wraps(fn)
        def envuelto(*args, **kwargs):
            medido: list = []
            _en_curso.append(medido)
            veredicto, mensaje = CUMPLE, ""
            try:
                return fn(*args, **kwargs)
            except BaseException as err:
                veredicto, mensaje = NO_CUMPLE, f"{type(err).__name__}: {err}"
                raise
            finally:
                _en_curso.pop()
                test = f"{fn.__module__}.{fn.__qualname__}"
                for c in casos:
                    anota(c, test, veredicto, mensaje, medido)
        return envuelto
    return decorar


def mide(valor=None, **valores) -> None:
    """Lo medido por el test en curso (un dict, un número o nombre=valor);
    sin registro, o fuera de un test decorado, nada."""
    if not _en_curso:
        return
    medido = _en_curso[-1]
    for v in ([valores] if valores else []) + ([valor] if valor is not None else []):
        if len(medido) < MAS_MEDIDAS:
            medido.append(_json(v))
        elif len(medido) == MAS_MEDIDAS:
            medido.append("… (más medidas del mismo test, no guardadas)")


def leer(donde: Path) -> dict:
    """Las anotaciones de una carpeta, por caso: [anotación, ...]."""
    out: dict = {}
    for path in sorted(Path(donde).glob("*.json")):
        nota = json.loads(path.read_text(encoding="utf-8"))
        out.setdefault(nota["caso"], []).append(nota)
    return out
