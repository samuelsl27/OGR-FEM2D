# OGR FEM2D v0.0.76

**Spec 019, parte C (T9, T10): el acoplamiento del agua en la ventana.**

## Lo nuevo

- **Agua > Drenaje y agua de los poros** (`drainage_set`): un material cada vez, su drenaje, n y Kw
  (sin Kw, «Incompresible»); da solo lo que cambió, y un valor llevado a «ninguno», como `clear`.
- **Agua > Tiempos de las fases**: la columna «Consolidación» (`stage_consolidation`), después de
  los tiempos; la nota dice qué es una consolidación.
- **Análisis > Ajustes**: θ del esquema en el tiempo, en su grupo «Consolidación».
- **La interpretación**: el exceso de presión intersticial, solo en un modelo acoplado; con él,
  también la presión intersticial y las tensiones efectivas aunque el modelo no tenga agua de la 010.
- La frase de la regla `consolidation` en los problemas del modelo; todo con su traducción.

## Tests

- `tests/test_gui_consolidation_v0076.py` (5): el menú en los dos idiomas, los tres diálogos y la
  interpretación con y sin acoplamiento.
- `tests/test_gui_interpret_v0015.py` y `tests/test_gui_flow_v0065.py`: el exceso fuera de la lista
  sin acoplamiento, y la entrada del drenaje detrás de las del flujo.
