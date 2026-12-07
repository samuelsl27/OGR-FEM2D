# Tareas — Spec 013, revestimientos

> **Escritas el 2026-12-07** con D1–D16 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D16, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 013.
- [ ] T0b. **Los casos 025 y 026 escritos antes de medir** (D15): `caso.md` y `esperado.json` con la
  fuente, los valores esperados (`comprobaciones/einstein_schwartz.py`,
  `comprobaciones/vigas_clasicas.py`), las tolerancias y su porqué; la malla y el número de vigas
  por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.45: el motor

- [ ] T1. **La viga en la referencia** (`engine/reference/beam.py`): componentes y sección (elástica
  y por capas), los elementos de Euler-Bernoulli y de Timoshenko (2 y 3 nudos), sus fuerzas, su
  rigidez, sus cargas consistentes y los esfuerzos en los extremos.

  *Hecho cuando:* sólido rígido sin fuerzas; la rigidez de Euler-Bernoulli es la de Cr91 (7.87) con
  el axil; Timoshenko tiende a Euler-Bernoulli; la sección elástica, la de capas (1 − 1/n²), la
  plástica total y la compuesta, contra sus valores.
- [ ] T2. **La entrada del motor** (D3, D7, D9, D10, D12): `Component`, `Section`, `Beam`,
  `BeamLoad`; `EngineModel.sections`, `beams`; `Stage.beams_active`, `rotation_restraints`,
  `beam_loads`; las reglas; modelos sin triángulos; `docs/motor/entrada.md`. Empieza
  `CHANGELOG_v0.0.45.md`.
- [ ] T3. **El solver y las fases** (D9, D11, D13): `solve_stage` con vigas y giros; `_stages` con
  lo que entra y sale, las piezas, las cargas y el peso; `StageOutcome` con giros, estados y
  esfuerzos; `stage_from` y el SSR con vigas.

  *Hecho cuando:* sin vigas, los mismos bits; la estática de las vigas solas (voladizo, biapoyada,
  rótula, giro impedido) en las dos formulaciones; instalar y retirar; las piezas con vigas.
- [ ] T4. **Las identidades con terreno**: el anillo en campo hidrostático, rigidez → 0 es Kirsch,
  P20 (la mitad con la mitad retenida), instalar y retirar sin más; el voladizo que agota en Mp;
  regla 7 en el motor (formulación, capas, resistencias, peso, rótula, extremos); Rust =
  referencia.
- [ ] T5. **Cierre de la parte A**: `docs/motor/vigas.md`, el changelog, la versión 0.0.45, la suite
  entera.

## Parte B — v0.0.46: el modelo, el archivo, las operaciones y los resultados

- [ ] T6. **El modelo** (D14): `LinerComponent`, `LinerProperty`, `Liner`; sus reglas; las ediciones;
  las fases al insertar y borrar.
- [ ] T7. **El archivo** versión 8, que lee la 7; la huella; `docs/modelo/formato.md`.
- [ ] T8. **La traducción**: tramo → vigas en orden, giros, rótulas, extremos, fases, secciones;
  `deciding_values` (formulación y capas, regla 12); los errores con el nombre del revestimiento.
- [ ] T9. **Las operaciones**: `liner_property_set`, `liner_property_delete`, `liner_add`,
  `liner_edit`, `liner_delete`; el catálogo.
- [ ] T10. **Los resultados**: los esfuerzos por fase en el `.h5`; `liner_forces`; el informe.
  Cierre de la parte B (changelog, 0.0.46).

## Parte C — v0.0.47: la interfaz

- [ ] T11. **Las propiedades de revestimiento** (diálogo y menú).
- [ ] T12. **Colocar y editar revestimientos** (herramienta sobre un tramo; diálogo con propiedad,
  fases, rótulas y extremos) y **su dibujo** en cada fase.
- [ ] T13. **La tabla y los diagramas** de N, V y M en la interpretación; las traducciones; la lista
  de la guía. Cierre de la parte C (changelog, 0.0.47).

## Parte D — v0.0.48: los casos y el cierre

- [ ] T14. **El caso 026** (STR-16) medido y en la suite.
- [ ] T15. **El caso 025** (STR-07): estudio de malla, medido y en la suite.
- [ ] T16. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/vigas.md`, el plan de
  desarrollo, la hoja de ruta, las fichas VER-STR-07 y VER-STR-16 y el changelog 0.0.48.
