# v0.0.205 — Las fases, el agua de un material y el cálculo que se sigue

Fecha: 2027-01-01. Spec 040, parte D (T25–T31). No cambia ningún resultado del cálculo.

## Qué se encontró

- **Insertar o borrar una fase descolocaba los pilotes y las interfaces**: lo que llevan por fase (si están
  instalados, la fuerza en la cabeza) no se movía con la tabla, y el modelo quedaba rechazado.
- **Las fases se editaban en tres ventanas** (Stages, Stage Times y Dynamic Stages), con un paso de deshacer por
  casilla. La fuerza en la cabeza de un pilote solo se podía dar en la fase mostrada (I-48).
- **Un diálogo con Aplicar y Cerrar comparaba con el modelo de cuando se abrió** (revestimientos, bulones, juntas,
  interfaces, pilotes y frontera infinita): un valor cambiado, aplicado y devuelto a su valor de partida **no se
  escribía**, sin decirlo. Es anterior a esta spec.
- **El flujo no se podía elegir en un material sin darle antes su propiedad hidráulica**, que está en otra ventana
  (I-50, I-56), y «No stage has flow» no decía dónde se cambia (I-58).
- **Calcular congelaba la ventana mientras se traducía el modelo** (I-45). En STR-31, con 11 fases y un pilote, son
  114 s, y 113 de ellos buscan la altura del terreno sobre cada punto. Se hace fuera del hilo de la ventana; hacerlo
  más rápido queda en los pendientes.
- **«Step 21 of 20»**: el número previsto es un mínimo, y con escalones automáticos no existe (I-51).
- **La cola de cálculos cambiaba de nombre** los anteriores cuando el modelo se guardaba con otro (I-17, I-20).

## Qué cambia

- **Una sola tabla de fases**, en Análisis > Fases: nombre, tiempo, consolidación, dinámica y el paso de tiempo.
  Insertar y Borrar trabajan en la tabla, y Aceptar lo escribe todo en **un paso de deshacer**. Stage Times y Dynamic
  Stages abren la misma tabla en su columna. Las fases nuevas se llaman «Stage N».
- **Operación nueva de la API: `stage_table`**, que hace lo mismo de una vez.
- **Los pilotes y las interfaces siguen a la tabla de fases.** La fuerza en la cabeza de cada pilote tiene su tabla,
  con una columna por fase, y admite pegar un bloque.
- **Los diálogos con Aplicar comparan con el modelo de ahora.**
- **Define Materials tiene una sección «Water»**: dice de dónde toma el material su presión, su propiedad hidráulica y
  χ, con un botón a cada diálogo, abierto en ese material.
- **El flujo por elementos finitos se admite sin la propiedad hidráulica.** Es un modelo sin acabar, como el que no
  tiene E: lo rechazan Comprobar el modelo y el cálculo, con el nombre del material.
- **Preparar el cálculo no congela la ventana** y se puede cancelar. Las verticales se cortan con la malla por lotes,
  con los mismos números bit a bit.
- **El progreso**: «Step 21 (automatic steps)»; en una consolidación o una fase dinámica, «time 1.5 to 2 of 3 d», en la
  unidad del proyecto; y la barra avanza dentro de la fase.
- **La cola guarda el nombre** que tenía el modelo al lanzar el cálculo.
- **La ventana de cálculo se restaura y pasa al frente** al calcular. Que no se abriera con F9 (I-43, I-65) no se ha
  podido reproducir.

## Tests

- `test_gui_stages_v0205.py` (16) y `test_gui_compute_v0205.py` (11). Este último cancela desde la ventana un cálculo
  a media fase plástica (007-07).
- Adaptados: los que abrían Stage Times o Dynamic Stages, los que leían el texto del progreso, y
  `test_flow_model_v0063.py`, que pedía el rechazo del flujo sin propiedad al editar y ahora lo pide al calcular.

## Suite

La suite entera, con las partes C y D juntas (v0.0.204 y v0.0.205, que van en un solo commit), en una copia del árbol,
`ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`: **3208 tests, todos en verde, en dos pasadas**. En la primera
el equipo se quedó sin memoria (había otros cálculos en marcha): un test falló con `MemoryError` y el trozo 6 de 8 murió
antes de acabar. Los 40 archivos que faltaban se repitieron aparte, con `--jobs 4`: 441 tests de 441.
