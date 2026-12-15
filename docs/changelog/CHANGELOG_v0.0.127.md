# OGR FEM2D v0.0.127

**Spec 028, parte D (T13 y T14): el dinámico en la ventana.**

## Lo nuevo

- **El menú Dinámico** (D23), entre Agua y Estadística: Ajustes dinámicos, Fases dinámicas, Funciones
  del tiempo, Cargas dinámicas, Contornos dinámicos, Puntos de control y Frecuencias naturales. Cada
  entrada llega a su operación (el inventario), deshabilitada sin modelo diciendo por qué, en español.
- **Los diálogos** (`gui/dialogs/dynamic.py`), cada cambio una operación y un paso de deshacer, su
  rechazo dicho en el diálogo, que sigue abierto:
  - *Ajustes dinámicos*: el paso de tiempo (sin valor por defecto, dicho), γ y β con su regla de
    estabilidad, Rayleigh por coeficientes o por dos frecuencias y una razón (cada campo habilitado
    solo donde se lee, con su porqué; los α y β que dan las frecuencias, los del motor), la masa, la
    gravedad y la velocidad inicial; las fases dinámicas con sus pasos tal como serán (D7) y los
    elementos en la onda de corte más corta (D24); los valores por defecto por un botón, salvo el paso.
    Da **una** `dynamic_settings` de lo que cambió; un número con más decimales de los que enseña la
    casilla no es un cambio.
  - *Fases dinámicas*: una fila por fase, dinámica o no, con el tiempo de su final; los cambios se
    aplican en un orden que no pasa por ningún modelo rechazado si el final no lo es.
  - *Funciones del tiempo*: nueva, cambiada (tabla o armónica), leída de un registro (con lo que tiene
    de irregular), borrada y dibujada.
  - *Cargas* y *contornos dinámicos*: la tabla de lo que hay y un formulario para añadir en un tramo
    de un contorno o en un vértice, con lo que lee cada tipo; Borrar quita la fila elegida.
  - *Puntos de control*: uno, o una línea de 2 a 10; *frecuencias naturales*: la tabla de la operación.
- **El lienzo** (`marks.dynamic_marks`): los contornos y las cargas de una fase dinámica, en naranja
  discontinuo a lo largo de su tramo o un cuadrado en su vértice, con su tipo (`abs`, `ff`, `tied`,
  `a(t)`…), solo en las fases en que actúan; los puntos de control, una cruz con su nombre, en todas.
- **La interpretación**, menú Dinámico: *Historias y espectro* (la historia de un canal en un punto, el
  espectro de respuesta de su aceleración con la razón de amortiguamiento y el periodo más largo),
  *Cómo se resolvieron las fases dinámicas* (desde, hasta, pasos, el menor y el mayor, el error de los
  pasos, la masa, las columnas de campo libre y los apoyos liberados: regla 12) y *Exportar las
  historias*. Deshabilitado con su porqué sin fase dinámica o sin puntos de control. `results_open`
  da de cada fase su `dynamic` (None en una estática).
- **La traducción**: cada texto nuevo de los diálogos, los menús y la interpretación, con su español.

## Lo encontrado

- **El diálogo de fases, aplicado de la última a la primera, falla al volver estáticas las dos**: una
  fase estática detrás de una dinámica se rechaza (D18). El orden que nunca pasa por un modelo
  rechazado cuando el final no lo es: las que se vuelven estáticas de la primera a la última, los
  tiempos que se acortan igual, y las que se vuelven dinámicas y los tiempos que se alargan de la
  última a la primera. Lo comprueba un test con los cuatro movimientos.
- **Una aceleración impuesta quedaba en un vértice**: el formulario de cargas empieza por la fuerza
  (que va en un vértice) y, al pasar a un movimiento, la casilla seguía marcada. Ahora la casilla se
  pone a lo que pide cada tipo al cambiarlo y solo se puede tocar en los movimientos.
- **La leyenda no sabía decir una velocidad ni una aceleración** (de la parte C, v0.0.126, y la vio la
  suite entera antes de su commit, por eso las partes C y D van en uno): sin su convenio, su unidad
  ni su procedencia, elegir `v_x` o `max_a_x` en la interpretación daba un `KeyError`. Ahora la
  velocidad va en m/s y la aceleración en m/s² en cualquier sistema de unidades, «Positivo según +x y
  +y» o «El mayor de la fase, sin signo», y «En los nudos». Lo comprueba el test de la
  interpretación, que dibuja las dos. Los censos que no se corrieron en la parte C, al día: las reglas
  del modelo (`dynamic`), el catálogo de magnitudes y lo que ofrece el selector sin fase dinámica.
- **Anomalía anterior, sin corregir (regla 6)**: la leyenda tampoco tiene la procedencia de los
  estados de Cam-Clay, de la ley con endurecimiento, de Hardening Soil ni de la roca diaclasada
  (specs 023 a 026: `SOURCE_TEXT` no tiene `cam_clay`, `strain_hardening`, `hardening_soil` ni
  `jointed_rock`); dibujar uno de ellos en la interpretación daría el mismo `KeyError`. Se deja a la
  propietaria.
- **La unidad `g` de un registro es 9.80665 m/s²** (la gravedad normal), no la `gravity` de los
  ajustes (9.81, la que convierte el peso en masa): son dos cosas distintas y así quedan.

## Lista por componente (la guía)

- **Acciones** (7 en el modelo, 3 en la interpretación): en su menú con `tr()` y español;
  deshabilitadas con lo que hay que hacer antes; no aplica el nombre de Slip2D (no tiene dinámico).
- **Diálogos**: título con lo que se edita; bloques con título en los ajustes; cada número con su
  unidad y su rango; los convenios junto al campo (la normal hacia el terreno, el afloramiento o la
  onda que sube, lo que hace una tabla tras su final); los valores del modelo; Aplicar con el verbo y
  Esc que cierra; cada opción con su test que mueve el modelo (regla 7); probados sin pantalla y sin
  `exec()`.
- **Lienzo**: los colores de la suite para lo nuevo (naranja y marrón, legibles en claro y oscuro); no
  aplica el cursor (no cambia).
- **Resultado**: las gráficas con magnitud y unidad en el eje; la tabla de cómo se resolvió cada fase
  con las unidades en la cabecera y el error de los pasos explicado (regla 12); el estado de los
  resultados, el de siempre.
- **Mensajes**: los rechazos dicen qué y dónde; el estado vacío dice qué hacer («Aún no hay ninguna
  fase dinámica: Dinámico > Fases dinámicas»).

## Tests

- `tests/test_gui_dynamic_v0127.py` (23): el menú y sus operaciones, cada diálogo, el lienzo y la
  interpretación con un modelo calculado de dos fases dinámicas.
- `test_gui_window_v0014.py`: el orden de los menús con Dinámico; los símbolos `x`, `y`, `α` y `β`
  iguales en español. `test_model_input_v009.py` (la regla `dynamic`),
  `test_results_quantities_v0011.py` (las clases y las unidades de lo dinámico) y
  `test_gui_interpret_v0015.py` (el selector sin fase dinámica).

**Mutaciones** (por un script, cada una hace fallar un test): (1) los ajustes dan todo y no lo
cambiado; (2) los coeficientes habilitados con las frecuencias; (3) las fases aplicadas en el orden de
las filas; (4) una carga en un vértice dada en el tramo; (5) los contornos de una fase dinámica
dibujados en una estática; (6) la historia del primer punto sea cual sea el elegido.

## Versión

0.0.127 en `ogr_fem2d/__init__.py` y `pyproject.toml`.

---

© 2026 Samuel Sáez López — UPCT — AGPL-3.0-or-later
