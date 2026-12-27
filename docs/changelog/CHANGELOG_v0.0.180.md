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

- **Corregido en la v0.0.181**: aquí se decía que un proyecto nuevo de este programa nacía con la empresa «UPCT» y
  que el pie de su informe la nombraba. No es así. Eso pasaba con el resumen y el informe de OGR-Core, que este
  programa no usa: tiene los suyos, sin campo de empresa.
- El motor no cambia: en `rust/` solo cambian las cabeceras.
