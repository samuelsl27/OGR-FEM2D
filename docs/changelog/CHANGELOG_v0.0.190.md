# v0.0.190 — El núcleo, a la v0.2.40

Fecha: 2026-12-30.

**Fijación del núcleo: `ogr-core` v0.2.40** (antes, la v0.2.38 de la v0.0.189). Un commit propio (AGENTS.md, «Un
núcleo y varios programas»): `pyproject.toml`, el entorno y lo que piden a este programa los changelogs del núcleo.
Los de la 0.2.39 y la 0.2.40 dicen que nada.

La v0.2.40 trae tres puntos del pedido que se envió al núcleo el mismo día
(`spec/pedidos/pedido-ogr-core-2026-12-17.md`): el 11 bis, el 11 ter y el 14.

## Qué cambia para este programa

- **Cancelar un trabajo en Windows ya no espera a `taskkill`** (11 ter). El núcleo mide 0,09 s de mediana frente a
  1,28 s, con 786 procesos abiertos; aquí no se ha repetido esa medida.
- **Un trabajo que ya había escrito cómo acababa cuando le llegó la orden de matarlo dice `killed: False`.** La ventana
  de cálculo solo usa ese dato para el texto de un trabajo cancelado, así que no cambia.
- **Un rechazo con detalles que JSON no sabe escribir llega con su motivo** (11 bis). Este programa ya pasa texto y
  datos simples desde la v0.0.186 y lo sigue haciendo: dicen más.
- **La cita de Iman y Conover (1982) está completa** en el núcleo (14).
- El motor y su validación no cambian. El crate de Rust, tampoco: sigue en la 0.0.188.

## Tests

- `test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.40.
- La suite entera, con la cabecera `shared: ogr_core 0.2.40`, Python 3.14 y NumPy 2.5.5 en Windows, con `--jobs 6`:
  3055 de 3056. Falla `test_case_005` (`test_gui_interpret_v0015.py`), que mide lo que tarda la ventana en dibujar:
  1,35 s con un límite de 1,0. Repetido solo, 1,18, 1,31 y 1,19 s, con otra suite en marcha en el equipo. No lo trae
  este núcleo: el mismo día, solo, dio de 1,04 a 1,28 s con la v0.2.36 y de 0,94 a 1,24 s con la v0.2.38. La causa no
  se conoce.

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.40` desde la v0.0.190 (lo corrige su sesión).
