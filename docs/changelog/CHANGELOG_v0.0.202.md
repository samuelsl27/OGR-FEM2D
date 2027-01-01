# v0.0.202 — Las unidades y el tiempo del proyecto, en todos los diálogos y resultados

Fecha: 2027-01-01. Spec 040, parte A (T3–T11). No cambia ningún resultado del cálculo: cambia lo que se lee y cómo se
lee lo que se escribe.

## Qué se encontró

- **Variation with Depth leía pies como metros** (REP-10, I-73): el datum, el gradiente y el corte se guardaban tal
  como se escribían, sin unidad en la cabecera. En un modelo en pies el resultado salía mal sin aviso. Lo mismo la
  cota y la profundidad del agua de una grieta de tracción.
- **Lo mismo en otros diálogos**, al revisarlos uno a uno (REP-21, I-72):
  - las condiciones, la retención y los ajustes del flujo, y la rejilla de presiones (sus puntos se rotulaban en la
    unidad del modelo y se guardaban sin convertir);
  - los pilotes, el polo de la frontera infinita, el área y la inercia de un revestimiento y el geosintético;
  - las cargas, los contornos y los puntos de historia dinámicos.
- **Tres diálogos tomaban la coma por punto decimal** (pilotes, frontera infinita, geosintético). En el resto del
  programa la coma se rechaza.
- **Un E de 1e-5 se veía «0.000»** (I-35). El valor guardado era el bueno.

## Qué cambia

- **Un solo sitio para las unidades** (`gui/units.py`: `measure`, `titled`): el factor y el rótulo de cada magnitud,
  también las compuestas (gradiente, caudal, rigidez de la punta, muelles, masas).
- **Lo que no se toca se guarda como estaba**, hasta el último bit: no pasa por el redondeo de lo que se ve.
- **Un número enseña al menos tres cifras** de su valor.
- **La permeabilidad puede verse en ft/s y ft/d.** Un archivo guardado así no lo abre una versión anterior. La
  infiltración usa la misma unidad.
- **En axisimetría el caudal dice «(whole ring)»** (I-59). El valor ya era el del anillo.
- **El lienzo** escribe la unidad de las condiciones del flujo.
- **Interpretar**: las velocidades, las aceleraciones, las historias, el espectro, la estadística de los sostenimientos
  y las tablas de los sostenimientos, en las unidades del modelo. El CSV exportado sigue en m, kN y kPa, y el diálogo lo
  dice.
- **El tiempo** (018-15): las pestañas de Interpretar y las funciones de tiempo, en la unidad del proyecto. Las de un
  modelo con fases dinámicas siguen en segundos, y lo dicen.
- **Factors by Stage** (REP-15, I-22, I-23): con muchas fases la tabla se desplaza en vez de cortar la cabecera. La
  cabecera es el número de la fase, con su nombre al pasar el ratón. Una restricción dice «yes» o «no» además de su
  casilla y ya no se edita como texto. Se pegan bloques de una hoja, con tabuladores.

## Lo que sigue en SI

- **Lo térmico**, en SI en todos los sistemas (spec 029, D12).
- **El informe** escribe en kN/m la interfaz de un bulón: va a los pendientes.

## Cuánto tarda EJ-UNS-01 v4

Medido con otras cargas en el equipo, así que es una cota por arriba:

- **Solo prepararlo tarda 479 s**, antes de empezar a calcular. El modelo tiene 3537 nudos y cinco años de lluvia.
- El cálculo completo no había acabado al cerrar esta versión. Su medida va en una versión posterior de esta spec.

## Tests

- `test_gui_units_v0202.py` (21): pies → SI → pies en cada diálogo, con el pie (0.3048 m) y la libra
  (4.4482216152605 N) de su definición, no con los factores del programa. El perfil b de SLP-46, escrito en psf y pies,
  da la cohesión y el gradiente del `modelo_b` del caso 054.
- `test_gui_stage_factors_v0202.py` (4): 17 fases.
- `test_gui_window_v0014.py`: los símbolos nuevos que se escriben igual en español.

## Suite

La suite entera, con `ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 6`: **3147 tests, 3141 en la primera pasada**.
De los seis que faltaron:

- dos eran de este cambio y están corregidos: el catálogo de operaciones, que había que regenerar porque cambió un
  docstring, y un test nuevo que asignaba un atributo de solo lectura;
- cuatro comparan con el reloj (cancelar entre fases y el tiempo de dibujo del caso 005) y coincidieron con otros
  cálculos en el equipo.

Los cinco archivos de esos tests, repetidos enteros con el código definitivo, pasan (61 de 61).
