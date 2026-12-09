# Tareas — Spec 018, no saturado y transitorio

> **Escritas el 2026-12-09** con D1–D20 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan, tareas y el hallazgo para OGR-Core** (`pedido_ogr_core_018.md`), con
  D1–D20, en un commit propio, con `plan_de_desarrollo.md` al día en la fila y la sección de la 018.
- [x] T0b. **Los casos 042 a 047 escritos antes de medir** (D17): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/columna_gardner.py`, `disipacion.py`, `acuifero.py`,
  `bishop.py`, comprobadas con diferencias finitas), las tolerancias y su porqué; las mallas y los
  pasos por fijar.

## Parte A — v0.0.69: el modelo, el transitorio y la succión en el análisis

- [x] T1. **El modelo** (D2–D5, D9): `Stage.time`; `FlowSettings` (transient, initial,
  initial_pressure_head, time_steps, step_iterations); `Hydraulic` (wc_sat, wc_res, wc_alpha, wc_n,
  mv); `Material` (chi, chi_se); sus reglas. Empieza `CHANGELOG_v0.0.69.md`.
- [x] T2. **El archivo** versión 13, que lee la 12; la huella; las ediciones puras;
  `docs/modelo/formato.md`.
- [x] T3. **La succión** (`model/suction.py`; D8, D9): θ, Sr, Se y los cuatro χ.

  *Hecho cuando:* cada χ en un punto contra su fórmula; θ contra van Genuchten en un punto.
- [x] T4. **El transitorio** (`model/flow.py`; D2, D4, D5, D13, D19): `core_properties` con la
  retención y Ss; la fase como etapa del núcleo desde el campo de la anterior; lo que se niega.

  *Hecho cuando:* el largo tiende al estacionario; mv = 0 = estacionario; el balance de un paso; la
  difusión 1D frente a erfc; tiempos, dominio, retención y mv negados con su motivo.
- [x] T5. **χ en el análisis** (`model/water.py`, `translate.py`; D8): χ·p en los materiales `fem`;
  `flow_values` del transitorio y de χ.

  *Hecho cuando:* sin transitorio ni χ, los mismos bits; la columna de Bishop; χ = 1 no cambia nada.
- [x] T6. **Regla 7 y cierre de la parte A**: `docs/motor/flujo.md`, el changelog, la versión
  0.0.69, la suite entera.

  *Hecho el 2026-12-09* (CHANGELOG_v0.0.69). Lo encontrado: `_node_props` del núcleo (el primer
  elemento del nudo; reportado, se mide en el 044); los tiempos de un transitorio, comprobados al
  calcular y no como regla del modelo (bloqueaban añadir una fase); la columna de Bishop sin χ, exacta
  solo con una línea de la malla en el nivel freático. Mutaciones, 14 de 14 (la duración absoluta,
  con el test de las fases encadenadas que se añadió para ella).

## Parte B — v0.0.70: resultados, operaciones, apertura e informe

- [x] T7. **El `.h5`** (D13, D14): el tiempo y el agua de cada fase; θ y Sr; la historia con el
  tiempo; `docs/resultados/formato.md`.
- [x] T8. **Las operaciones** (D15): los argumentos nuevos; el tiempo de una fase;
  `docs/operaciones/catalogo.md`.
- [x] T9. **La apertura de Slip2D** (D16) y **el informe** (D13). Cierre de la parte B: el
  changelog, la versión 0.0.70, la suite entera.

  *Hecho el 2026-12-09* (CHANGELOG_v0.0.70), en un mismo commit con la parte C. Lo encontrado: la
  historia de un punto no admite las magnitudes del flujo (sin cambio). Mutaciones, 4 de 4.

## Parte C — v0.0.71: la ventana

- [x] T10. **Los diálogos**: el tiempo de las fases; el transitorio en los ajustes del flujo; la
  retención y mv; χ y se.
- [x] T11. **La interpretación**: θ y Sr; el tiempo de la fase. Cierre de la parte C: censos, la
  lista por componente, el changelog, la versión 0.0.71, la suite entera.

  *Hecho el 2026-12-09* (CHANGELOG_v0.0.71). Mutaciones, 2 de 2.

## Parte D — v0.0.72: los casos y el cierre

- [x] T12. **Los casos 042, 043 y 045**: estudio de malla y de paso, medidos y en la suite.
- [x] T13. **Los casos 044 y 046**: lo mismo; en el 044, el hallazgo de `_node_props` medido.
- [x] T14. **El caso 047** (comparación).

  *Hecho el 2026-12-09* (CHANGELOG_v0.0.72; `comprobaciones/ssr_047.txt`): seca 2.48, estacionaria
  1.73, 90 h 1.80 y 2.01, 1500 h 2.23 y 2.61, frente a Huang y Jia 2.43-2.50, 1.70-1.78, 1.92-2.08 y
  2.03, 2.38-2.42 y 2.80; T6 de 4 m sin estudio (comparación).
- [x] T15. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/`, el plan de desarrollo
  y la hoja de ruta, las fichas con su «Seguimiento», el changelog de la v0.0.72, la suite entera.

  *Hecho el 2026-12-09* (CHANGELOG_v0.0.72). 042 (0.0009 %), 043 (0.28 %), 044 (0.40 %), 045
  (0.30 %) y 046 (0.098 %) en la suite. Lo encontrado: `_node_props` medido (0.96 % → 0.35 % con
  una malla gruesa; dentro con la del caso); γw del 044; el escalón inicial pone el error del 043 y
  el 045. Pendiente de la propietaria: cerrar la spec, las D no elegidas por ella, la gráfica de RF-1,
  el balance integrado (D13) y el pedido de `_node_props`.

*Cerrada el 2026-12-09 por la propietaria*, que aprobó D1–D20, deja la gráfica de RF-1 y el balance
integrado (D13) como están y pide a OGR-Core la corrección de `_node_props` (`pedido_ogr_core_018.md`).
