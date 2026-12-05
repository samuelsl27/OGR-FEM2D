# OGR FEM2D v0.0.28

**Spec 009, parte C: la interfaz del SSR.** En `main`, con la spec, el plan y las tareas aprobados
por la propietaria el 2026-12-05 (D1–D18), y su «continúa con el resto de tareas hasta completar la
spec».

## T15: el diálogo del SSR, la casilla por material y los procesadores

- **Análisis › Reducción de resistencia…** (`gui/dialogs/ssr_settings.py`). El diálogo tiene:
  - si se hace el SSR al calcular;
  - la fase: la última por defecto, o cualquiera;
  - cómo se busca el factor: la búsqueda o el barrido;
  - el primer factor, el paso, la tolerancia (solo en la búsqueda), el último factor (solo en el
    barrido), los límites y las pruebas permitidas;
  - cuántos materiales se reducen y cuántas áreas hay, dicho pero no editado aquí;
  - los valores por defecto del programa, escritos y con un botón que los vuelve a poner.

  Da un solo `ssr_configure`, con lo que cambió, y una negativa se dice en el diálogo, que sigue
  abierto. Lo que no aplica se deshabilita y dice por qué.
- **«Aplicar la reducción de resistencia (SSR)»** en Propiedades › Definir materiales. Va por
  `material_set`. Está deshabilitada en un material elástico, con el porqué. Con Hoek-Brown, el
  diálogo dice que no se reduce y que el cálculo lo rechaza marcado.
- **«Procesadores a usar»** en Análisis › Ajustes del cálculo: el porcentaje del modelo, con «En
  este equipo: n de N» por la regla del núcleo (`workers_for_share`), y la nota de que no cambia
  ningún número. Va por `analysis_configure`.
- La acción, en su menú y en el inventario de acciones (`ssr_configure`). Todo el texto, en español.

### La lista de la guía de interfaz

- **Acción**:
  - en Análisis, junto a Ajustes del cálculo, con `tr()` y su traducción;
  - deshabilitada sin modelo, con el porqué;
  - no hay acción igual en Slip2D: no aplica.
- **Diálogo**:
  - el título dice qué se edita, y los campos van en bloques con título;
  - los factores no tienen unidad: no aplica;
  - el rango, en cada campo;
  - los valores por defecto salen del modelo y se ven;
  - el botón principal es Aplicar, Esc cierra;
  - cada ajuste mueve el número, y eso lo prueban los tests del motor (T2) y de las operaciones
    (T10);
  - probado sin pantalla y sin `exec()`.
- **Mensaje**: la negativa dice qué y en qué campo, una vez.

### Tests

`tests/test_gui_ssr_v0028.py`, 6 tests:
- el diálogo lee el modelo y da lo que cambió;
- los valores por defecto y lo que aplica en cada modo;
- la negativa, con el diálogo abierto;
- la marca del material;
- los procesadores;
- las acciones, en su menú y en español.

Los censos de traducción, de menús y del inventario pasan.

## T16: las áreas en el lienzo

Análisis › Añadir área de búsqueda, Añadir área de exclusión, Mover vértice de un área y Borrar área
(`gui/canvas/controller.py` y `tools.py`):
- un área se dibuja como un contorno, con clics, puntos escritos o Intro, pero **solo con lados
  rectos** (un arco se rechaza y se dice); llega al modelo por `ssr_area_set`, en un paso de
  deshacer;
- para mover un vértice se hace clic en él y después donde va;
- para borrar un área basta un clic en su borde o dentro de ella (la más pequeña que lo contenga).

**Un modelo tiene áreas de una sola clase**: con áreas de una, la acción de la otra se deshabilita y
dice por qué; sin áreas, mover y borrar dicen cómo añadir una.

**La clase se ve**: cada área se dibuja con trazo de punto y raya en el color de su clase (cian la
de búsqueda, magenta la de exclusión) y con un rayado distinto. Su globo dice qué hace. Las áreas no
son contornos y no entran en la malla.

### La lista de la guía de interfaz

- **Acción**:
  - en Análisis, en su bloque, con `tr()` y su traducción;
  - deshabilitada con el porqué;
  - no hay acción igual en Slip2D: no aplica.
- **Lienzo**:
  - los colores y trazos de cada clase, nuevos en la suite: no hay áreas en Slip2D;
  - la respuesta al cursor es la del dibujo de contornos, porque es la misma herramienta.

### Tests

`tests/test_gui_ssr_areas_v0028.py`, 6 tests:
- dibujar un área de cada clase;
- los arcos y los tres vértices;
- mover un vértice y borrar un área, con deshacer;
- una clase por modelo;
- la clase dibujada;
- el menú, en español.

## T17: el progreso por prueba

La ventana de cálculo (`gui/compute_window.py`) enseña el SSR:
- **en el registro**, después de las fases, «Reducción de resistencia en la fase …» y una línea por
  prueba, con su factor y si converge, en su orden;
- **mientras una prueba se oye**, la última y el intervalo que acotan las de hasta ahora;
- **en el resumen**, el factor y por qué paró la búsqueda, dicho en palabras, o que no se hizo y por
  qué.

**Ninguna prueba se pierde entre dos lecturas.** El trabajo (`api/worker.py`) lleva en el progreso la
lista de todas las pruebas oídas, que también deja en su resultado al acabar. Las iteraciones, en
cambio, se cuentan y no se inventan.

**Parar funciona durante el SSR.** El archivo de parada llega al cálculo, que lo pasa a las pruebas,
también en el pool. El trabajo acaba cancelado, con las fases escritas y válidas, y `/ssr` dice
`cancelled`.

### Tests

`tests/test_gui_ssr_progress_v0028.py`, 3 tests, con un cálculo de verdad en su proceso:
- cada prueba del archivo está en el registro, en su orden, con el resumen;
- la última prueba y el intervalo;
- la parada durante el SSR.

El censo del resultado de un trabajo (`test_api_analysis_v0013`) lleva ahora `ssr`, vacío en un
modelo sin SSR, y los tres campos del SSR del resumen.

## T18: la interpretación de una prueba

`gui/interpret/window.py`:
- **El selector «Prueba»** tiene las fases y cada prueba que convergió, con la crítica marcada. Las
  que no convergieron no tienen campos y no están.
- **Por defecto**, con unos resultados con SSR, se ve la prueba crítica con la deformación de corte
  máxima. Mientras se ve una prueba, las pestañas de fase se deshabilitan.
- **Una prueba se pide como una fase**: las operaciones con `trial` (T12), para el campo, el valor
  bajo el cursor, los puntos plastificados y las consultas. La leyenda dice qué prueba es, su
  factor, su fase y que un desplazamiento es desde el principio de la fase.
- **Los vectores de desplazamiento** (Ver › Vectores de desplazamiento) tienen una flecha por nudo,
  de u_x y u_y en los nudos de la prueba o de la fase. El mayor se dibuja como la vigésima parte del
  modelo, y la leyenda dice su tamaño y la escala.
- **Las áreas se dibujan con el resultado**, porque el lienzo de resultados es el del modelo.
- **Un resultado sin SSR se ve como antes**: las fases, con el selector deshabilitado y su porqué.

### Tests

`tests/test_gui_ssr_interpret_v0028.py`, 5 tests:
- el selector y la prueba crítica por defecto;
- cada prueba con sus campos, comparados con los de la operación, con el valor bajo el cursor y la
  leyenda;
- los vectores, de los desplazamientos de la prueba, con su escala;
- las áreas;
- sin SSR, como antes.

## T19: la curva (cierra la parte C)

Resultados › Curva de la reducción de resistencia, en la ventana de interpretación. Dibuja el factor
de cada prueba frente al mayor desplazamiento de un nudo durante ella:
- las convergidas, como una línea;
- cada una que no convergió, como una línea horizontal a su factor, porque no tiene desplazamiento:
  no se encontró un estado;
- la crítica, marcada.

Usa el gráfico XY de OGR GUI (`ogr_ui.xy_chart`), no modal, que basta. Sin SSR, la acción se
deshabilita y dice por qué.

**La ayuda** tiene la página «La reducción de resistencia (SSR)», con lo que hace cada menú, y su
español.

### Tests

En `tests/test_gui_ssr_interpret_v0028.py`, 3 tests más:
- la curva lleva todas las pruebas de la tabla, con la crítica;
- sin SSR, deshabilitada;
- la página de ayuda, en español.
