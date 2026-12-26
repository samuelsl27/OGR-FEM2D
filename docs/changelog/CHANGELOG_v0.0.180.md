# v0.0.180 — La UPCT no es institución del programa

Fecha: 2026-12-26.

## Qué se encontró

La Universidad Politécnica de Cartagena figuraba como institución del programa, y no lo es: es la universidad donde
el autor hace el doctorado. Salía en «Acerca de», en el editor de los instaladores, en el aviso de copyright y en
la cabecera de los archivos.

## Qué cambia

- «Acerca de», los instaladores y el README dan como autor y titular a Samuel Sáez López, sin institución.
- La cabecera de los archivos y el aviso de `LICENSE` son `Copyright (C) 2026 Samuel Sáez López`.
- `ogr_fem2d.__institution__` desaparece.
- `tests/test_packaging_v0148.py` comprueba que el editor de los instaladores es el autor.

## Qué queda

- **Un proyecto nuevo sigue naciendo con la empresa «UPCT», y el pie del informe la nombra**: los dos textos vienen
  de OGR-Core, y este programa fija la `v0.2.26`. OGR-Core ya lo tiene corregido en su `main`; aquí llega al subir
  la fijación a la versión que lo lleve.
- El motor no cambia: en `rust/` solo cambian las cabeceras.
