# v0.0.173 — Spec 036: el térmico ya no separa las copias de una junta XFEM (anomalía 036-12)

Fecha: 2026-12-16.

## Qué hay

- **La corrección de la anomalía 036-12**, con el OK de la propietaria («Corrígela», 2026-12-16):
  `thermal.heat_nodes` pasa a `flow.canonical_nodes` el origen de las copias de las juntas XFEM
  (`flow.xfem_origin`), como el flujo desde la v0.0.171. Las copias de una junta XFEM son un nudo del calor,
  como la 035 daba por hecho («una junta XFEM no parte los nudos del calor»).

## Qué se encontró

- Antes de la corrección, en la columna del caso 090 con la junta XFEM sin aislar, la parte de arriba se
  quedaba a 10 °C y la de abajo a 0 °C: la junta aislaba del todo (6.67 °C de error en sus caras), tanto la
  que va por los lados como la que corta elementos. Desde la 031 (v0.0.139) hasta aquí, cualquier análisis
  térmico con juntas XFEM daba ese resultado sin avisar. La deformación térmica con XFEM se negaba (031,
  D1; 036, D7), así que el error no llegaba a la parte mecánica.

## Tests

`tests/test_xfem_heat_v0173.py`: 2 tests (las copias, un nudo del calor; la columna estacionaria con la
junta XFEM, por los lados y cortando elementos, igual que sin junta a 10⁻⁹). Sin la corrección (a mano),
fallan los dos.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **2965/2965**, sin fugas ni tramos
muertos.
