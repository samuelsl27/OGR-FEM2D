# Tareas — Spec 017, flujo FEM estacionario

> **Escritas el 2026-12-08** con D1–D19 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan, tareas y la petición a OGR-Core** (`pedido_ogr_core_flujo.md`), con
  D1–D19, en un commit propio, con `plan_de_desarrollo.md` al día en la fila y la sección de la 017.
- [ ] T0b. **Los casos 038 a 041 escritos antes de medir** (D15): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/presa_confinada.py`, `pozo_y_dique.py`), las tolerancias y
  su porqué; las mallas por fijar.

## Parte A — v0.0.63: el flujo sobre la malla y sus presiones en el análisis

- [ ] T1. **El modelo** (D3–D5, D8, D9, D11): `PORE_FEM`, `Hydraulic`, `FlowCondition`,
  `FlowSettings`, `DischargeSection`; sus reglas; `gui/problems.py`. Empieza `CHANGELOG_v0.0.63.md`.
- [ ] T2. **El archivo** versión 12, que lee la 11; la huella; las ediciones puras;
  `docs/modelo/formato.md`.
- [ ] T3. **El flujo sobre la malla** (`model/flow.py`; D1, D5, D9, D18): la malla del flujo (T6
  partido, copias, renumeración), las condiciones en los nudos, las propiedades, el solver, el
  resultado por fase; la presión en los puntos.

  *Hecho cuando:* el flujo 1D y el campo lineal anisótropo, exactos con T3 y T6; capas; balance;
  el T6 partido = el T3; las condiciones con su prioridad; sin altura, error.
- [ ] T4. **Las presiones en el análisis** (D6, D7, D12): el método `fem` en `stage_water`, el flujo
  por fase en `to_engine`, el peso saturado donde p > 0, la succión cortada; `deciding_values`.

  *Hecho cuando:* sin flujo, los mismos bits; flujo sin gradiente = nivel freático (p y F); la
  columna con flujo vertical.
- [ ] T5. **Regla 7 y cierre de la parte A**: `docs/motor/flujo.md`, el changelog, la versión 0.0.63,
  la suite entera.

## Parte B — v0.0.64: resultados, consultas, operaciones, apertura e informe

- [ ] T6. **El `.h5`** (D10): el grupo `flow` por fase; *solo el flujo* (D13); `docs/resultados/formato.md`.
- [ ] T7. **El catálogo y las consultas**: las magnitudes; la sección, el balance, las líneas de
  flujo, la freática y la cara de rezume.
- [ ] T8. **Las operaciones** (D13): condiciones, propiedad hidráulica, ajustes, secciones,
  `flow_run`, las consultas; `docs/operaciones/catalogo.md`.
- [ ] T9. **La apertura de Slip2D** (D14) y **el informe** (D9, D12). Cierre de la parte B: el
  changelog, la versión 0.0.64, la suite entera.

## Parte C — v0.0.65: la ventana

- [ ] T10. **Las propiedades y los ajustes**: el método `fem` y la propiedad hidráulica en su
  diálogo; los ajustes del flujo.
- [ ] T11. **Las condiciones del flujo** (herramienta y diálogo) y **las secciones de descarga**
  (dibujar y borrar), con sus símbolos; *calcular solo el flujo*.
- [ ] T12. **La interpretación del flujo**: magnitudes, freática, cara de rezume, líneas de flujo,
  caudal de las secciones, balance. Cierre de la parte C: censos, la lista por componente, el
  changelog, la versión 0.0.65, la suite entera.

## Parte D — v0.0.66: los casos y el cierre

- [ ] T13. **Los casos 038 y 040**: estudio de malla, medidos y en la suite.
- [ ] T14. **El caso 041** (comparación) y **el 039** si ha llegado la axisimetría del núcleo (si no,
  queda en `PENDING` con su motivo).
- [ ] T15. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/`, el plan de desarrollo
  y la hoja de ruta, las fichas con su «Seguimiento», S06 (duda 11), el changelog de la v0.0.66, la
  suite entera.
