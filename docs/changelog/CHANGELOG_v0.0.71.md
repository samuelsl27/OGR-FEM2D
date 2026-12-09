# OGR FEM2D v0.0.71

**Spec 018, parte C: el transitorio y la succión en la ventana.** En `main`, con la parte B.

## Lo nuevo

- **Agua > Tiempos de las fases** (`stage_times`, `stage_time`): la tabla de las fases con su tiempo
  (s); una celda cambiada es una llamada; vacía, sin tiempo; con el flujo estacionario, el diálogo
  dice que los tiempos no hacen nada todavía.
- **Agua > Ajustes del flujo**: el bloque *Flujo transitorio* (la casilla, el campo inicial y su
  altura de presión, solo con ese campo; los pasos de una fase, 0 automático; las pasadas de un
  paso), deshabilitado mientras el flujo es estacionario.
- **Agua > Propiedad hidráulica (flujo)**: θs, θr, el α y la n de la retención (ocultos con la
  función de van Genuchten, cuyos α y n son los suyos) y mv, sin valores por defecto, con su nota.
- **Agua > Agua de un material**: *Succión en la tensión efectiva* (los cuatro χ por su autor y su
  fórmula, o ninguno) y se de Khalili; solo con el método de elementos finitos.
- **La interpretación**: el contenido de agua y el grado de saturación entre las magnitudes del
  flujo; la pestaña de cada fase de un transitorio dice su tiempo, «(t = 500 s)».
- Todo texto nuevo con su traducción; los iguales en español (los cuatro χ, mv, el tiempo) en las
  listas de los censos, cada uno con su porqué.

## Lista por componente (`spec/constitution/guia-de-interfaz.md`)

- Acción *Tiempos de las fases*: en el menú Agua, traducida, deshabilitada sin modelo con su motivo.
  Mismo nombre que en Slip2D: no aplica (Slip2D no tiene fases).
- Diálogos: títulos que dicen qué se edita; el transitorio en su bloque; las unidades en las
  etiquetas (s, m, 1/m, 1/kPa, kPa); los valores, del modelo; *Aplicar*; probados sin pantalla y
  sin `exec()`.
- Resultado: θ y Sr con su nombre y su procedencia (por triángulo, van Genuchten 1980) en la
  leyenda, como las magnitudes de la 017; sin retención, NaN (no se pinta).

## Tests

- `tests/test_gui_transient_v0071.py` (6): el menú y su traducción; los cuatro diálogos; la
  interpretación (θ, Sr, el tiempo en la pestaña).
- `tests/test_gui_flow_v0065.py`: el menú Agua tiene la entrada nueva.
- Mutaciones, 2 de 2: P0 sin dar desde el diálogo; se sin dar.
