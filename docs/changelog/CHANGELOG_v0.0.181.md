# v0.0.181 — El núcleo, a la v0.2.36

Fecha: 2026-12-27.

**Fijación del núcleo: `ogr-core` v0.2.36** (antes, la v0.2.26 de la v0.0.73). Un commit propio (AGENTS.md, «Un
núcleo y varios programas»): `pyproject.toml`, el entorno y lo que piden a este programa los changelogs del núcleo.
De la 0.2.27 a la 0.2.36, los diez dicen que nada: casi todo lo que traen es de los métodos de equilibrio límite de
OGR Slip2D.

## Qué se encontró

- **La v0.0.180 decía una cosa que no es verdad**: que un proyecto nuevo de este programa nacía con la empresa «UPCT»
  y que el pie de su informe la nombraba. Eso pasaba con el resumen y el informe de OGR-Core. Este programa tiene los
  suyos (`model.Summary`, `report/info.py`), sin campo de empresa. Queda corregido en su changelog.

## Qué cambia para este programa

- **Un `.ogr` de Slip2D con el contorno exterior cruzado o que se toca** y del que no sale un terreno único se rechaza
  al importarlo con el mensaje de este programa. Con la v0.2.26 salía un error interno: `'MultiPolygon' object has no
  attribute 'exterior'` (núcleo v0.2.36, D526 de Slip2D).
- **En Linux, la reducción de resistencia y el análisis probabilista pueden usar más procesos**: la memoria máxima de
  un trabajador incluía la del proceso que lo creó, y el reparto contaba con menos de los que cabían (núcleo v0.2.34).
- El motor y su validación no cambian.

## Tests

- `test_model_slip2d_v009.py`, `TestAnExternalThatFoldsBack`: los dos contornos, uno que se cruza y otro que se toca.
  Con el núcleo v0.2.26 falla con el error de arriba.
- `test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.36.
- La suite entera, con la cabecera `shared: ogr_core 0.2.36`: 2970 de 2970, con `--jobs 8`

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.36` desde la v0.0.181 (lo corrige su sesión).
