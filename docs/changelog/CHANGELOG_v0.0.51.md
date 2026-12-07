# OGR FEM2D v0.0.51

**Spec 014, parte C: los bulones en la ventana.** En `main`; no toca `rust/`.

## Lo nuevo

- **Soporte → Propiedades de bulón...** (`gui/dialogs/bolts.py`): la lista y la propiedad elegida, en
  tres bloques (la barra, la interfaz, el anclaje) y el pretensado; el tipo habilita los campos que
  admite y deshabilita los demás diciendo por qué; los valores en las unidades del modelo (E en MPa,
  el diámetro en mm, el área en mm², la rigidez de la adherencia en MPa = MN/m/m, su resistencia en
  MN/m) y guardados en SI; lo que el modelo rechaza, dicho en el diálogo.
- **Soporte → Añadir bulón**: dos clics (la cabeza y la cola), enganchados, o escritos (la cola
  también relativa a la cabeza, `@longitud<ángulo`); el siguiente empieza enseguida; instalado en la
  fase que se ve.
- **Soporte → Añadir patrón de bulones...**: la propiedad, la longitud, la separación, la orientación
  (normal al segmento, radial desde un punto, con un ángulo), hacia el terreno o al revés, y sus
  fases; después, el vértice de inicio y el de final en el orden del contorno; **el mismo vértice dos
  veces es el contorno cerrado entero**, sin repetir el bulón de cierre (lo que P04 no permitía).
- **Soporte → Bulones...** (fases y fuerza de arranque sin borrar el bulón), **Desagrupar patrón de
  bulones** y **Borrar bulón** (un clic en el bulón).
- **El dibujo**: cada bulón de su cabeza a su cola, del color de su propiedad, atenuado en una fase
  en que no está instalado, con una barra en la cabeza.
- **La interpretación, Bulones → Fuerzas de los bulones...** (`gui/interpret/bolts.py`): la tabla de
  la fase, una fila por barra desde la cabeza (N, N/A, en su límite, rota, fuerza constante) y el
  gráfico del axil o de la fuerza de la interfaz frente a la distancia a la cabeza, con la capacidad y
  la residual (o la resistencia de la adherencia); por bulón, tracción positiva, dicho; los
  resultados obsoletos, dichos.
- El lugar que decía que los bulones llegaban en la spec 014 se va con ellos.

## La lista de la guía de interfaz

- Acciones: en su menú, con `tr()` y su traducción; Añadir bulón con atajo (Ctrl+B).
- Diálogos: títulos y bloques con título; cada número con su unidad pegada; el convenio (por bulón,
  tracción positiva; el motor por metro) escrito; los valores por defecto del modelo (los de la
  referencia), que van con el resultado (regla 12); Aplicar y Cerrar; probados sin pantalla.
- Lienzo: el color de la propiedad; atenuado fuera de su fase.
- Resultados: unidades en la cabecera; obsoleto, dicho; capacidades a la vista.
- Errores: lo rechazado por el modelo, con su objeto, en el diálogo o en la barra de estado; una fase
  sin bulones lo dice.

## Tests

- `tests/test_gui_bolts_v0051.py` (7): los menús; el diálogo de propiedades (el tipo, las unidades,
  lo que no es un número, lo que rechaza el modelo, el cambio a un tipo sin interfaz); dos clics y uno
  escrito; el patrón alrededor del hueco (16, hacia la roca) y el desagrupar; el diálogo de bulones;
  el dibujo; la tabla y el gráfico de la interpretación, con lo obsoleto.
- Al día: `tests/test_gui_liners_v0047.py` (el lugar de los bulones que venían) y la lista de las
  palabras iguales en castellano de `tests/test_gui_window_v0014.py` (N, N / A, Residual).
- **Mutaciones**, 12 de 13 detectadas a la primera y 13 de 13 al final (en `tasks.md`).
