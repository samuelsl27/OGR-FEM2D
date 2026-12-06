# OGR FEM2D v0.0.33

**Spec 010, parte C: el agua en la ventana.** En `main`. No cambia ningún número: todo lo que se
calcula es de las partes A y B.

## T11: el menú *Agua* y las superficies

`gui/menus.py`, `gui/main_window.py`, `gui/inventory.py`, `gui/canvas/controller.py`, `tools.py`,
`view.py`, `paths.py`.

- **El menú *Agua*** ya no es la entrada deshabilitada de la spec 006 (D4). Tiene:
  - *Añadir nivel freático* y *Añadir línea piezométrica*;
  - *Mover vértice de superficie de agua* y *Borrar superficie de agua*;
  - *Propiedades hidráulicas…*, *Ajustes del agua…* y *Rejilla de presiones…*.

  Cada entrada va a su operación (el inventario, D13). Las de mover y borrar están deshabilitadas
  mientras no hay superficies, y dicen cómo añadir una.
- **Dibujar** una superficie es como dibujar un área del SSR. Se hace por clics, por coordenadas
  escritas o por la tabla. Es abierta y de lados rectos: un arco se rechaza, un solo vértice no basta,
  y las dos cosas se dicen.
- **Al terminar, los materiales que la toman** (como en el programa de referencia, P07): un diálogo
  con un cuadro por material. Vienen marcados los que aún no tienen agua; los que ya la tienen dicen
  que, marcados, toman esta en su lugar. Van **en el mismo paso** que la superficie, con el argumento
  nuevo `materials` de `water_surface_set`: la superficie en todas las fases, con el método de su
  clase. Si se cancela, la superficie entra sola.
- **En el lienzo**:
  - la línea, con el color de su clase (la piezométrica, discontinua);
  - el símbolo del agua (un triángulo invertido con la punta sobre la línea) y su id;
  - un tooltip con los materiales que la usan;
  - **el agua embalsada**: bajo cada nivel freático, sobre el contorno externo y dentro de su ancho,
    rellena en claro (`paths.ponded_regions`). Es solo el dibujo: la carga es la del preproceso
    (D4). Una línea piezométrica no embalsa.

## T12: los diálogos

`gui/dialogs/hydraulic.py` y `water_settings.py` (nuevos), `materials.py`, `field_stress.py`.

- **Propiedades hidráulicas**: un material cada vez, con:
  - el método;
  - la superficie de cada fase, una fila por fase (ninguna: sin agua en esa fase). Aquí no hay «la
    primera de su clase» (D11): el diálogo propone la primera y la escribe;
  - Hu del modelo, propio o automático;
  - ru, la u constante y si la rejilla lo gobierna.

  Da **un** `hydraulic_set` con lo que cambió. `hydraulic_set` acepta ahora `surfaces`, la lista por
  fase. Un rechazo se dice en el diálogo, que sigue abierto.
- **Ajustes del agua**: γw, la Hu por defecto y la automática para todos, con los valores por
  defecto a la vista. Da un `water_settings`.
- **Rejilla de presiones**: los puntos en una tabla o pegados como texto (el lector del núcleo), qué
  son los valores y el interpolador. Da un `water_grid_set` o un `water_grid_delete`.
- **Definir materiales**: γsat y si se usa, K y Kz, con «(sin dar)» para quitarlos (`clear`).
- **Tensión de campo**: la opción *Gravitatorio, superficie real* (`gravity_surface`).

## T13: la interpretación, la ayuda y las traducciones

- La interpretación ofrece las efectivas y la presión **solo en un modelo con agua**. Sin agua serían
  las totales y cero.
- La ayuda dice que el agua ya está.
- Todo el texto nuevo tiene su español; los censos de traducción, de menús y de operaciones, en
  verde.

### Lo que se encontró

- **El lienzo fallaba con el campo de la superficie real**: `paths.field_marks` leía el ángulo de un
  campo constante. Lo encontró el test del diálogo de la tensión de campo. Ahora ese campo no tiene
  marcas: su superficie es el terreno del modelo, que ya está dibujado.
- **El símbolo del agua salía al revés**: se dibuja en píxeles, con la y hacia abajo, y el triángulo
  quedaba bajo la línea con la punta arriba. Ahora tiene la base arriba y la punta sobre la línea, y
  el test lo mide.
- **Dos errores del dibujo no tenían su español** (una superficie de agua es abierta; necesita dos
  vértices). Los encontró el censo de la regla 2 en la suite entera.
- **Faltaba la asignación al terminar** (T11, «como P07»): se añadió el argumento `materials`, para
  que la superficie y sus materiales sean un solo paso de deshacer.

### Tests

- `test_gui_water_v0033.py` (17 tests):
  - el menú y sus operaciones, también en español;
  - dibujar, mover y borrar, con deshacer, por clics y por la tabla;
  - la asignación al terminar, en un paso, y cancelada;
  - el diálogo de la asignación y el rechazo de una lista mala;
  - el símbolo, la etiqueta y el agua embalsada, que solo sale bajo un nivel freático por encima del
    terreno;
  - los cinco diálogos, cada uno con la operación que da;
  - las magnitudes de la interpretación con agua y sin ella.
- `test_gui_interpret_v0015`: sin agua, el selector no ofrece las magnitudes del agua.
- Mutaciones (7 de 7 detectadas):
  - `materials` sin aplicar;
  - el controlador sin pasarlos;
  - la piezométrica embalsando;
  - el símbolo al revés;
  - el campo de la superficie sin su caso en el lienzo;
  - el diálogo marcando todos;
  - la interpretación sin filtrar.
