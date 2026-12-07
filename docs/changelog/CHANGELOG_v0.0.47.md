# OGR FEM2D v0.0.47

**Spec 013, parte C: los revestimientos en la ventana.** En `main`.

## Lo nuevo

- **El menú Soporte**, con sus entradas (antes, una sola deshabilitada que decía «llegan en la fase
  3»): *Propiedades de revestimiento...*, *Añadir revestimiento* (`Ctrl+L`), *Revestimientos...* y
  *Rótula del revestimiento* (un clic en un vértice interior pone o quita la rótula) y *Borrar
  revestimiento*; los bulones, deshabilitados, diciendo que llegan con la spec 014.
- **Las propiedades** (`gui/dialogs/liners.py`, `LinerPropertiesDialog`): la lista a la izquierda y
  la elegida a la derecha, como los materiales: nombre, color, la viga (Euler-Bernoulli por defecto,
  con la nota de que el programa de referencia toma Timoshenko y de que el resultado lo dice), las
  capas y una tabla de componentes (E, ν, espesor o área e inercia, resistencias, peso), en las
  unidades del modelo con la unidad en la cabecera; cada acción es su operación y lo que el modelo
  rechaza se dice en el diálogo.
- **Colocar un revestimiento**: un clic en un segmento lo pone, instalado en la fase que se ve (como
  propone el programa de referencia); un clic en el segmento siguiente alarga el mismo (una
  operación cada vez, un paso de deshacer); en un vértice, se dice que va en un segmento. *Borrar
  revestimiento* quita el del segmento que se pulsa.
- **Los revestimientos** (`LinersDialog`): por revestimiento, su propiedad, la fase en que se
  instala y la de retirada («nunca»), los extremos empotrados y el nombre, cambiados sin borrarlo
  (D9; en la referencia no se puede, P20).
- **El dibujo** (`gui/canvas/view.py`, `marks.liner_lines`): una línea gruesa del color de su
  propiedad a lo largo de su tramo, tenue en una fase en que no está instalado, con una flecha en
  medio que dice su sentido (el del convenio de D2) y un anillo en cada rótula.
- **Los esfuerzos en la interpretación** (`gui/interpret/liners.py`; D13, adelantados de la 016):
  *Revestimientos > Esfuerzos de los revestimientos...*: por revestimiento, una tabla con una fila
  por viga (de dónde a dónde a lo largo de él, N, V y M en cada extremo, si plastificó) y el diagrama
  de N, V o M frente a la distancia (`ogr_ui.xy_chart`, una ventana que no bloquea), cada viga de su
  principio a su final para que se vea un salto. N con compresión positiva y el convenio de M y V
  escritos en el diálogo y en el eje; unos resultados obsoletos o incompletos lo dicen en rojo; una
  fase sin revestimientos lo dice en la barra de estado.

## La lista de la guía de interfaz

Acciones: en su menú, con su traducción, *Añadir revestimiento* con atajo; los bulones,
deshabilitados con su porqué. Diálogos: el título dice qué se edita; las unidades en la cabecera de
cada columna; el convenio escrito junto a lo que lo usa (el módulo en deformación plana, la cara que
tracciona un M positivo, N con compresión positiva); los valores por defecto que mueven el número
(la viga, las capas) dichos en su tooltip; *Aplicar* sin cerrar y con el motivo si se rechaza;
*Cerrar* no aplica. Lienzo: el color de la propiedad, como los materiales. Resultado: tabla con
cabecera y unidades, el estado de los resultados a la vista. Mensaje: dice qué hacer («Primero, una
propiedad de revestimiento: Soporte > Propiedades de revestimiento»).

## Tests

- `tests/test_gui_liners_v0047.py` (6): los menús, el diálogo de propiedades (en MPa, guardado en
  kPa; lo que no es un número; lo que el modelo rechaza), colocar, alargar y borrar, el diálogo de
  revestimientos, el dibujo por fase y los esfuerzos (tabla, diagrama, resultados obsoletos, fase sin
  revestimientos).
- **Mutaciones**, 11 de 11 detectadas (tres al reforzar el test: ver `tasks.md`).
