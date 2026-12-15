---
description: Prepara una versión nueva de OGR FEM2D (número, changelog, suite, páginas de los casos)
---
Prepara la versión $ARGUMENTS siguiendo `docs/publicar.md` (spec 032, D13), pasos 1 a 6:

1. Sube el número en **todos los sitios de `VERSION_SITES`** (`tests/test_release_v0144.py`, la
   lista que manda): hoy `pyproject.toml` y `ogr_fem2d/__init__.py`. Ningún otro archivo lleva la
   versión escrita: «Acerca de», la autoprueba y los instaladores la leen de
   `ogr_fem2d.__version__`. Los pines de `ogr-core` y `ogr-gui` no se tocan aquí.
2. Escribe `docs/changelog/CHANGELOG_v$ARGUMENTS.md` con el estilo de los anteriores: **qué se
   encontró**, no solo qué se escribió, con los caminos equivocados.
3. Corre la suite entera con el registro:
   `OGR_FEM2D_REGISTRO=build/registro QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`.
   Verde: `Failed: 0`, sin fugas ni tramos muertos. Con `SERIAL RUN DUE`, la serie. Un patrón o
   `--fast` no valen.
4. Si la versión toca leyes o el solver, el banco con el mismo registro (`validacion/banco.py --jobs 8`).
5. Genera las páginas: `.venv/Scripts/python validacion/paginas.py --registro build/registro`.
6. **Muéstrame el resumen antes de hacer ningún commit**: la versión, lo encontrado, la suite, los
   casos que no cumplen o no se midieron. La etiqueta y el push son de la propietaria (pasos 7 a 10
   de `docs/publicar.md`).
