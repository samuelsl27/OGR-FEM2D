# v0.0.174 — Un solo filtro F1 para toda la aplicación (el rojo de la ventana de cálculo en la CI)

Fecha: 2026-12-16.

## Qué hay

- **El F1 de los diálogos (spec 032, D8) es un único filtro de la aplicación**, instalado por la primera
  ventana del modelo y compartido por las siguientes (`help/context.py`, `install()` y `_FILTER`). Antes,
  desde la v0.0.145, cada ventana del modelo instalaba el suyo.
- **El filtro busca la ventana del modelo a partir de la ventana donde se pulsó F1** (`main_of`: ella misma o
  el primero de sus padres que lo sea; para una ventana sin dueño, la última ventana del modelo que se ve).
  Antes respondía la ventana creada la última, porque su filtro era el primero al que se preguntaba: con dos
  ventanas, la ayuda de un diálogo de la primera la abría la segunda.
- `tests/_runner.py`: `_FILTER` en la lista de lo permitido del control de fugas (`INSTALLED`), como el
  `wheel_guard` de `ogr_ui`.

## Qué se encontró

- **El aviso.** La sesión de OGR Core: en su CI (Linux), `test_gui_solver_v0017.py::
  test_it_does_not_stand_still_with_thousands_of_iterations` fallaba siempre (0.37 a 0.61 s contra 0.25),
  siempre en la primera lectura y casi todo en el pintado. Su hipótesis: el test cronometra el primer pintado
  de la ventana, que en un runner de Linux sin GPU es más lento que en Windows.
- **La hipótesis no se sostenía.** El test ya deja fuera el primer pintado (enseña antes otro cálculo, desde
  bbd37de). En la CI del núcleo había pasado con todas las versiones de este programa de la 0.0.29 a la
  0.0.143, con el mismo runner y el mismo Qt 6.12.1; falla desde que coge la 0.0.161. Y en la CI propia
  (8d7f355) fallaba también en **Windows** (0.28 y 0.42 s); con 0e9c196 (0.0.143) pasó en las tres
  plataformas. Era una regresión de este programa entre la 0.0.144 y la 0.0.161.
- **Reproducido aquí**: corriendo en serie los 121 archivos que van antes que él y el test, la lectura 0 tardó
  0.43 s, casi todo en el pintado, como en la CI. Solo, pasa. Un tropiezo aislado (una lectura 121 lenta al
  oír, no al pintar) no se repitió en tres corridas con `faulthandler` armado ni había hilos de más: no era
  esto.
- **La causa, en dos partes.** (1) Desde la v0.0.145 (spec 032, parte B) cada `MainWindow` instalaba en la
  aplicación su propio filtro de eventos en Python: cada evento de cada objeto pasaba por una llamada a Python
  por ventana. (2) Las ventanas que cierran los tests siguen vivas hasta el final de la corrida (5 abiertas y
  cerradas: 5 vivas, también tras `gc.collect()`; el runner congela el montón en cada archivo y las borra al
  final, como Slip2D, D370). Con cientos de ventanas, la lectura 0, la que más eventos genera (aparece la
  barra de desplazamiento del registro y se recoloca todo), pagaba cientos de llamadas por evento.
- **La prueba directa**, lecturas 0 y 1, fase de pintado: sin ventanas vivas, 3.5 ms y 1.4 ms; con 300
  `MainWindow` vivas y sus filtros, 629 ms y 1320 ms; con las mismas 300 ventanas sin sus filtros, 5.4 ms y
  1.4 ms. Las ventanas vivas no cuestan; sus filtros sí.
- **Lo que se evaluó y no se hizo.** (a) Subir el límite del test o darle al primer pintado un límite propio:
  el test medía bien, y el coste era del programa. (b) Borrar en cada archivo las ventanas que dejan los tests
  (el gancho `before_file` del runner): con el filtro único no hace falta (las 300 ventanas sin filtros,
  5 ms), y cambiaría a propósito lo que la suite hace como Slip2D (las borra al final, D370).
- En el programa de verdad no había fuga (las ventanas nuevas llevan `WA_DeleteOnClose`), pero con varias
  ventanas abiertas cada evento hacía una llamada a Python por ventana, y la ayuda de un diálogo la abría la
  ventana equivocada.
- **Aparte**, en la corrida en serie de los 121 archivos con la v0.0.173 falló una vez
  `test_gui_compute_v0015.py::test_cancel_stops_it_and_the_window_goes_on` (la cancelación llegó durante una
  fase y no entre dos); con el arreglo, en la misma serie, pasó. No se investigó.
- **Un camino equivocado de esta sesión**: dos corridas en serie parecían colgadas en
  `test_case_record_v0147.py` y se pararon. No lo estaban: con la salida a un archivo el runner escribe a
  bloques, y el registro se quedaba a mitad de uno mientras el proceso seguía con los archivos siguientes (la
  CPU al 100 % era el caso 069). Con la pila volcada cada 30 s, ese tramo pasó entero; las corridas
  siguientes, con `PYTHONUNBUFFERED=1`.

## Tests

`tests/test_help_f1_filter_v0174.py`: 3 tests (todas las ventanas tienen el mismo filtro; es hijo de la
aplicación y de ninguna ventana; F1 en un diálogo de la primera de dos ventanas lo abre esa ventana). Con el
código de la v0.0.173 (a mano) fallan los tres: el primero porque cada ventana tiene su filtro, y los otros
dos porque ese código no tiene `_FILTER` ni `main_of`. `test_help_v0145.py` (el F1 de los diálogos) y
`test_gui_solver_v0017.py` siguen en verde.

**La prueba de la CI, aquí**: los 121 archivos que corren antes del test y él, en serie y en un proceso,
como la CI: con la v0.0.173, la lectura 0 tardó 0.43 s y el test falló; con el arreglo, **1005/1005**.

## Suite

La suite entera con el registro (`--jobs 8`): **2968/2968**, sin fugas ni tramos muertos (con las suites de
OGR Slip2D y OGR SupraBlock corriendo a la vez en el equipo). Sin banco: la versión no toca leyes ni el solver.
Páginas de los casos: 72 cumplen, 19 sin medir en esta versión (los del banco), 2 pendientes (063 y 064,
hallazgos aceptados en la 022) y 1 retenida (037).
