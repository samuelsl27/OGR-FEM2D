# v0.0.171 — Spec 036, parte B: el modelo, la traducción y lo que se dice

Fecha: 2026-12-16.

## Qué hay

- **Las presiones por punto con el elemento de cada punto** (D11): `water.stage_water`,
  `water.surface_field`, `cracks.zone_values`, `cracks.stage_pressures`, `variations.point_values` y
  `flow.StageFlow.point_pressures`, con `EngineModel.point_elements()` (no `g // per`): los puntos de los
  elementos cortados por juntas XFEM, en su sitio.
- **Las copias XFEM, un nudo del flujo** (D5; 017, D17): `flow.canonical_nodes` y `flow_mesh` con el
  origen de cada nudo (`flow.xfem_origin`); `ctx.mesh.copies` no cambia (la usan las condiciones y las
  cargas).
- **Lo que se dice** (D12, regla 12): con juntas y agua, «juntas: el agua dentro de ellas — la presión del
  terreno a sus dos lados (su media donde difiere); sus tracciones son efectivas»; con juntas XFEM en una
  consolidación, «impermeables». En los valores que deciden y en el informe, con su español.
- **La ayuda** (D14, D20): el tema de las juntas dice lo que se admite, la fuente (de Borst 2017) y que
  σn de la junta es efectiva; los casos 092 a 094. Ningún control nuevo en la ventana.
- **El archivo no cambia** (versión 34): no hay dato nuevo.

## Qué se encontró

- **Anomalía, sin corregir (regla 6), para la propietaria**: **el análisis térmico (029–035) separa las
  copias de una junta XFEM**: `thermal.heat_nodes` parte de `flow.canonical_nodes(ctx.mesh)`, que solo
  une las copias de las juntas conformes; con una junta XFEM, sus copias quedan como nudos del calor
  aparte (21 de 21 en el rectángulo de los tests), y la junta aísla del todo, cuando la 035 dice que «una
  junta XFEM no parte los nudos del calor» (por eso niega la XFEM que aísla). El arreglo sería pasar el
  origen de las copias XFEM, como hace ya el flujo; no se toca hasta su OK (`spec/pendientes.md`, 036-12).

## Tests

`tests/test_xfem_water_model_v0171.py`: 4 tests. Con el flujo de una dimensión, el flujo tiene los nudos
de la malla guardada (ninguna copia: sin el origen, los dientes) y la presión de cada punto, los de los
cortados también, es γw(h − y) exacta; el modelo calcula y la junta lleva el agua; el nivel freático y la
presión constante en su sitio; la nota del agua en las juntas, solo con agua.
