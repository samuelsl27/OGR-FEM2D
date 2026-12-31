# v0.0.199 — El núcleo, a la v0.2.42

Fecha: 2026-12-31.

**Fijación del núcleo: `ogr-core` v0.2.42** (antes, la v0.2.41 de la v0.0.194). Un commit propio (AGENTS.md, «Un
núcleo y varios programas»): `pyproject.toml`, el entorno y lo que pide a este programa el changelog del núcleo, que
es nada.

## Qué cambia para este programa

- **Nada en los resultados.** El núcleo trae lo que quedaba del pedido del 2026-12-17
  (`spec/pedidos/pedido-ogr-core-2026-12-17.md`: los puntos 1, 2, 3, 5, 6, 7, 9, 10, 11 y 13), todo opcional.
- **Aún no se usa nada de ello.** Cada entrada de `spec/pendientes.md` dice qué función del núcleo la resuelve: el flujo
  en cuadriláteros (017-11, 034-09), el caudal por una sección que conserva el agua (017-14), las condiciones nuevas
  (017-07), la velocidad en cada paso (034-08), las condiciones de un `.ogr` por contorno (017-15), el DXF (004-08,
  006-11), el programa congelado (006-08, 032-12), el pool (009-09) y las carpetas ocultas de los tests (INF-05).
- **Las elipses de un DXF siguen sin leerse** y contadas en el informe, como antes: el núcleo solo las da si se piden.
- 011-15 está medido por el núcleo: ni `faer` en el flujo ni el mallador piden un cambio. Cerrarla queda para la
  propietaria.
- El motor y su validación no cambian. El crate de Rust, tampoco.

## Tests

- `test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.42.
- La suite entera, con la cabecera `shared: ogr_core 0.2.42`, en Windows y con `--jobs 12`: **3121 de 3121**, sin fugas
  ni tramos muertos. Los 91 casos de validación de la suite cumplen, como con la v0.2.41.

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.42` desde la v0.0.199 (lo corrige su sesión).
