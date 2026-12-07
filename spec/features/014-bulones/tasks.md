# Tareas — Spec 014, bulones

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
  día en la fila y la sección de la 014.
- [ ] T0b. **Los casos 027, 028 y 029 escritos antes de medir** (D15): `caso.md` y `esperado.json`
  con la fuente, los valores (`comprobaciones/barra_interfaz.py`, `comprobaciones/carranza_torres.py`),
  las tolerancias y su porqué; las mallas por fijar.

  *Hecho cuando:* los casos están en un commit propio, antes de cualquier medida.

## Parte A — v0.0.49: el motor

- [ ] T1. **El bulón en la referencia** (`engine/reference/bolt.py`): la sección, las filas de un
  punto (propio o atado), la barra, la interfaz, las leyes (acero con capacidad y marca, fuerza
  constante, interfaz perfectamente plástica), `SystemBolt` y `Bolts`.

  *Hecho cuando:* las filas de un punto atado reparten como una fuerza puntual; la rigidez es
  simétrica; un sólido rígido no da fuerzas; la barra con interfaz sobre roca rígida converge a su
  solución cerrada.
- [ ] T2. **La entrada del motor** (D2, D8, D9, D12): `Bolt`, `BoltLoad`; `EngineModel.bolt_sections`,
  `bolts`; `Stage.bolts_active`, `bolt_loads`; las reglas (incluida la del elemento activo de cada
  punto atado y de cada interfaz); `docs/motor/entrada.md`. Empieza `CHANGELOG_v0.0.49.md`.
- [ ] T3. **El solver y las fases** (D4, D5, D8, D11, D13): el grupo compuesto de vigas y bulones en
  `solve_stage`; la marca y la repetición; `_stages` con lo que entra y sale, las piezas y las
  cargas; `StageOutcome` con los bulones; `stage_from` y el SSR con bulones.

  *Hecho cuando:* sin bulones, los mismos bits; el anclado entre dos bloques; el adherido en
  deformación homogénea (T3 y T6); la rotura frágil y la perfectamente plástica; los dos
  pretensados; instalar y retirar; las piezas con bulones.
- [ ] T4. **Regla 7 en el motor y Rust = referencia** (capacidad, residual, k, q_max, pretensado y su
  modo, separación por las cifras por metro).
- [ ] T5. **Cierre de la parte A**: el changelog, la versión 0.0.49, la suite entera.

## Parte B — v0.0.50: el modelo, el archivo, la traducción, las operaciones y los resultados

- [ ] T6. **El modelo** (D14): `BoltProperty`, `Bolt`; sus reglas; las ediciones.
- [ ] T7. **El archivo** versión 9, que lee la 8; la huella; `docs/modelo/formato.md`.
- [ ] T8. **La traducción**: cruces con la malla (lados rectos y curvos, nudos, lados recorridos),
  puntos y grados por tipo, candidatos, secciones por metro, fases, la fuerza de arranque;
  `deciding_values` (la separación y los modos, regla 12); los errores con el nombre del bulón.
- [ ] T9. **El patrón** (D7) y **las operaciones**: `bolt_property_set`, `bolt_property_delete`,
  `bolt_add`, `bolt_pattern_add`, `bolt_edit`, `bolt_delete`, `bolt_ungroup`; el catálogo.
- [ ] T10. **Los resultados**: por fase en el `.h5`, por bulón; `bolt_forces`; el informe. Cierre de
  la parte B (changelog, 0.0.50).

## Parte C — v0.0.51: la interfaz

- [ ] T11. **Las propiedades de bulón** (diálogo y menú).
- [ ] T12. **Colocar y editar bulones** (dos clics; el patrón sobre un tramo; editar, desagrupar,
  borrar) y **su dibujo** en cada fase.
- [ ] T13. **La tabla y el gráfico** del axil (y de τ) en la interpretación; las traducciones; la
  lista de la guía. Cierre de la parte C (changelog, 0.0.51).

## Parte D — v0.0.52: los casos y el cierre

- [ ] T14. **Los casos 027 y 028** (STR-12, STR-20): estudio de malla, medidos y en la suite.
- [ ] T15. **El caso 029** (STR-21): medido con dos mallas y en la suite como comparación.
- [ ] T16. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/bulones.md`, el plan de
  desarrollo, la hoja de ruta, las fichas VER-STR-12, -20 y -21, S06 y el changelog 0.0.52.
