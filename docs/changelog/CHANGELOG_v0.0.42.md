# OGR FEM2D v0.0.42

**Spec 012, parte C: las fases de construcción en la ventana** (T12 a T14). En `main`.

## T12: el panel de asignación y el lienzo

- **El panel deja de rechazar**: un material asignado en una fase posterior, o en la fase que se ve
  solo, se hace (`material_assign` con su fase, D3), y una excavación de una sola fase deja que la
  región vuelva en la siguiente (D2). El texto del panel y su ayuda, al día.
- **El lienzo dibuja cada región con su material en la fase que se ve** (`region_shapes` con
  `material_in`): el color cambia al cambiar de pestaña.

## T13: la relajación de la excavación

*Cargas → Relajación de la excavación…*: una fila por región excavada en alguna fase y una columna
por fase, con la fracción de su fuerza de excavación liberada al final de cada fase (D1). Las
celdas de las fases en que la región no está excavada no se pueden editar (regla 7). *Aplicar*
escribe cada celda cambiada en su fase con `region_release`, en un orden que mantiene válido cada
paso (las que suben, desde la última fase; las que bajan, desde la primera); lo que el modelo
rechaza se dice en el diálogo.

## T14: el resumen de las fases y lo que dicen los resultados

- *Análisis → Resumen de las fases…* (y en el menú de las pestañas): lo que cambia en cada fase, de
  `stage_summary` (D8), como texto.
- `results_open` da, por fase, cuántos nudos y elementos entraron y cuántos elementos retienen
  parte de su fuerza; **la interpretación lo dice** en «lo que decide» de la fase que se ve:
  «Colocados en esta fase: n nudos: su desplazamiento es el de después de su colocación» (D2,
  regla 12) y «Fuerza de excavación retenida».
- Las traducciones de todo lo nuevo.

## Las pruebas

`tests/test_gui_stages_v0042.py` (5 tests): el color por fase, el diálogo de la relajación (filas,
celdas, una que sube y otra que baja a la vez, un texto que no es un número, un rechazo), el
resumen, los menús y lo que dicen los resultados. Cambiados: `test_gui_materials_v0014` (la región
que vuelve ya no se rechaza), `test_gui_settings_v0014` (el menú de las pestañas con el resumen) y
los censos de traducciones idénticas (`{stages}`).

La lista de la guía de interfaz (`guia-de-interfaz.md`) para los dos diálogos: título con el
nombre del menú; una frase que dice qué es cada número y su convenio (en totales, de 0 a 1); las
celdas que no hacen nada, deshabilitadas con su porqué; *Aplicar* sin cerrar si algo se rechaza,
con el motivo; nada se pierde con *Cancelar*; el resumen, de solo lectura.
