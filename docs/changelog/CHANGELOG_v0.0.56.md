# OGR FEM2D v0.0.56

**Spec 015, parte D: las juntas en la ventana.** En `main`.

## Lo nuevo

- **Propiedades → Propiedades de junta...** (`gui/dialogs/joints.py`): la lista y la propiedad elegida,
  como las de los bulones: nombre, color, el criterio (ninguno, elástica; Mohr-Coulomb;
  Barton-Bandis), kn y ks, la resistencia de cada criterio, la dilatancia, la residual (con su casilla;
  en Barton-Bandis, JRC = 0) y la casilla del SSR; los campos que el criterio no toma, deshabilitados
  diciendo por qué; en las unidades del modelo, guardados en SI.
- **Propiedades → Juntas...**: una fila por junta, su propiedad, sus dos extremos, la fase en que se
  instala y la de «desliza desde»; Aplicar escribe lo cambiado con `joint_edit`.
- **Contornos → Añadir junta** (Ctrl+J): la herramienta de dibujar contornos con la propiedad
  elegida (preguntada si hay varias) y la fase que se ve; al terminar, `joint_add` (cortada con los
  contornos que cruza y recortada en el exterior). **Contornos → Redes de juntas...**: una nueva o una
  del modelo para editarla (rehace sus juntas), desagruparla o borrarla. **Contornos → Borrar junta**:
  la herramienta de borrar contornos (la junta se va con su contorno).
- **El lienzo**: cada junta sobre su contorno, más gruesa, en el color de su propiedad, atenuada en
  una fase en que no está instalada.
- **La interpretación → Juntas**: *Valores de las juntas...* (`gui/interpret/joints.py`), la tabla de
  la fase que se ve, una fila por par a lo largo de la junta (σn de compresión positiva, τ, δn, δs,
  el deslizamiento plástico, el estado y la residual), y el gráfico de una magnitud frente a la
  distancia; *Juntas que deslizan o abiertas*, cuadrados y círculos en los pares que deslizan o están
  abiertos.
- **No hay menú nuevo en la barra**: la spec 006 (RF-13) fija los menús; las juntas van donde las pone
  la referencia (Contornos, Propiedades), y en la interpretación, un menú Juntas como los de
  revestimientos y bulones.

## La lista de la guía de interfaz

- Acciones: en su menú, con `tr()` y su traducción; Añadir junta con atajo (Ctrl+J).
- Diálogos: títulos y bloques con título; cada número con su unidad; el convenio (σn de compresión
  positiva en los resultados; δn positivo al abrirse) escrito; los valores por defecto del modelo (los
  de la referencia), que van con el resultado (regla 12); Aplicar y Cerrar; probados sin pantalla.
- Lienzo: el color de la propiedad; atenuado fuera de su fase.
- Resultados: unidades en la cabecera; obsoleto, dicho; una fase sin juntas lo dice.
- Errores: lo rechazado por el modelo, con su objeto, en el diálogo o en la barra de estado.

## Tests

- `tests/test_gui_joints_v0056.py` (6): los menús; el diálogo de propiedades (el criterio, las
  unidades, la residual, lo que no es un número); una polilínea dibujada es una junta de la fase que
  se ve, cortada con el exterior; los diálogos de juntas y de redes (añadir, editar, desagrupar); el
  dibujo; la tabla, el gráfico y las marcas de la interpretación.
- Al día: el inventario de acciones (`gui/inventory.py`) y las palabras iguales en castellano de
  `tests/test_gui_window_v0014.py` (Barton-Bandis, JRC, JCS).
- **Mutaciones**, 10 de 10 detectadas a la primera: los campos de Mohr-Coulomb siempre habilitados; la
  residual sin su casilla; los valores sin pasar de las unidades del modelo; la junta en la primera
  fase y no en la que se ve; la junta dibujada como contorno de otra clase; el dibujo sin atenuar; el
  primer extremo ignorado; los pares elásticos marcados; el gráfico de otra magnitud; editar una red
  que añade otra.

## Lo que se encontró (regla 6)

- **El plan ponía un menú Juntas en la barra**, que la spec 006 (RF-13) no admite (el test de la
  barra lo dijo): las acciones van a Contornos y Propiedades, como en la referencia.
