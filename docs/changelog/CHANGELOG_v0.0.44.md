# OGR FEM2D v0.0.44

**El informe de un modelo con agua, corregido, y el cierre de la spec 012.** En `main`.

## El informe de un modelo con superficies de agua

Encontrado en la spec 012 (v0.0.41) y dicho sin corregir (regla 6); corregido con el OK de la
propietaria del 2026-12-07.

- **Lo que pasaba**: desde la v0.0.32, «lo que decide el resultado» da la superficie de agua de cada
  material por fase como un diccionario (`translate.water_values`), y el informe solo sabía
  escribir un valor como número o como texto (`report.info._n`). El informe de cualquier modelo con
  superficies de agua (el del caso 023, por ejemplo) salía con `TypeError`, también en la ventana
  de información y en `results_report`.
- **La corrección**: `_n` escribe un valor por fase como «fase: valor», cada uno a su manera, y una
  fase sin valor como «-», como cualquier valor que falta. Nada más cambia: un número y una lista,
  como antes.
- **Por qué no se vio**: ningún test generaba el informe de un modelo con superficies de agua.
  `tests/test_report_water_v0044.py` lo hace con el modelo del caso 023 (texto y HTML) y con una
  fase sin agua. Mutación (quitar la rama del diccionario): los 3 tests fallan con el `TypeError` de
  antes.

## La spec 012, cerrada

Cerrada por la propietaria el 2026-12-07, con las tareas T0 a T16 hechas (v0.0.40 a v0.0.43).
