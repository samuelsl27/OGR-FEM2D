# v0.0.194 — El núcleo, a la v0.2.41

Fecha: 2026-12-31.

**Fijación del núcleo: `ogr-core` v0.2.41** (antes, la v0.2.40 de la v0.0.190). Un commit propio (AGENTS.md, «Un
núcleo y varios programas»): `pyproject.toml`, el entorno y lo que pide a este programa el changelog del núcleo, que
es nada.

No hay v0.0.193: el número estaba reservado para la spec 053, que se hacía a la vez y salió después, como v0.0.196.

## Qué cambia para este programa

- **Nada en los resultados.** El núcleo admite ya condiciones de flujo que cambian con el tiempo dentro de una etapa
  (el punto 4 del pedido, `spec/pedidos/pedido-ogr-core-2026-12-17.md`; 018-09), pero este programa aún no las ofrece:
  es la spec 048, que deja de esperar al núcleo (B1–B3 de sus tareas).
- **El fallo que corrige el núcleo no afectaba a este programa.** Un nudo de la cara de rezume que pasaba a tener otra
  condición en una etapa posterior seguía a presión nula. Ocurría entre dos etapas de una misma llamada a
  `solve_transient`, y aquí se la llama una vez por fase, con una sola etapa (`model/flow.py`).
- **Los mensajes nuevos del núcleo** (`SEEPAGE_TIME_MESSAGES`) solo salen con tablas de tiempo, así que no hay nada que
  traducir hasta la 048.
- El motor y su validación no cambian. El crate de Rust, tampoco: sigue en la 0.0.188.

## Tests

- `test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.41.
- La suite entera, con la cabecera `shared: ogr_core 0.2.41`, Python 3.14 y NumPy 2.5.5 en Windows, con `--jobs 6`:
  3076 de 3077. Falla `test_the_module_is_built_from_the_current_sources` (`test_rust_variant_v001.py`), que compara
  las fechas del motor compilado y de sus fuentes: se corrió en un worktree recién creado, donde git da a los fuentes
  la fecha del día. Los fuentes y el motor eran idénticos a los de la carpeta en que se compiló; con las fechas de esa
  carpeta, el archivo pasa entero (5 de 5).

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.41` desde la v0.0.194 (lo corrige su sesión).
