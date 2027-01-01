# v0.0.206 — Dibujar y elegir

Fecha: 2027-01-01. Spec 040, parte E (T32–T37). No cambia ningún resultado del cálculo.

## Qué se encontró

- **Dibujar con el teclado pedía el ratón** para llevar el cursor al campo X, Y, e Intro con el campo vacío no
  terminaba, aunque la barra lo decía (I-02, I-04, I-18).
- **No se veía qué iba a tomar un clic** (I-27), y un punto escrito no servía para colocar (I-76).
- **Un revestimiento o una condición alrededor de un contorno cerrado se quedaba sin el último tramo**: el tramo que
  acaba donde empieza no existe (I-25, I-85).
- **Edit Coordinates redondeaba a seis cifras.** Abrirlo y aceptar movía un vértice en 1234.5678 a 1234.57 sin que
  nadie lo tocara. Es anterior a esta spec.
- **Mover, copiar, girar o borrar varios contornos** dejaba un paso de deshacer por cada uno.
- **La rueda con un giro lateral alejaba la vista** (I-28): todo giro que no fuera hacia arriba contaba como hacia
  abajo.

## Qué cambia

- **Lo que se teclea en el lienzo va al campo X, Y** mientras una herramienta espera un punto. Allí, Intro con el campo
  vacío termina, «a» pide un arco, Retroceso deshace el último punto y Esc cancela.
- **Se resalta el vértice o el tramo que tomaría el clic**, y la barra lo nombra. Un punto escrito elige el tramo en el
  que está.
- **El tramo que cierra la vuelta deja la condición o el revestimiento en todo el contorno.** Contornos > Whole Boundary,
  también en el menú del botón derecho, lo hace con un clic.
- **Al terminar, la barra dice cuántos se han añadido**, no «Cancelled» (I-37).
- **Move, Copy, Rotate y Scale by Points**: los contornos seleccionados, con dos puntos pinchados o escritos, o con el
  ángulo o el factor escrito (037-04).
- **Varios contornos a la vez son un paso de deshacer.** Si uno se rechaza, no cambia ninguno; antes se movían los
  demás. `boundary_edit` de la API admite una lista.
- **Importar y exportar las coordenadas en CSV** (037-05), con la unidad en la cabecera. Un archivo en otra unidad se
  rechaza, y la importación se puede deshacer antes de aceptar.
- **Un vértice que nadie toca en Edit Coordinates conserva su número.**
- **La rueda acerca según lo que gira**, y de lado no hace nada.

Los atajos que dejan de responder tras Guardar como (I-13) y la vista que no se refresca al deshacer una excavación
(I-26) no se han podido reproducir. La segunda tiene ahora un test.

## Tests

- `test_gui_drawing_v0206.py` (16). Las transformaciones se comparan con las coordenadas calculadas a mano.

## Suite

La suite entera, con las partes E, F y G juntas (v0.0.206 a v0.0.208, que van en un solo commit), en una copia del árbol,
`ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`: **3270 tests, 3269 en la primera pasada**. Lo que faltó era de los
tests, no del programa, y los dos archivos corregidos pasan enteros (no se ha repetido la suite por ellos):

- `test_interpret_v0154.py` buscaba la escala escrita en la última línea de la leyenda, que ahora dice qué más se dibuja;
- `test_gui_minor_v0208.py` no devolvía a Qt su función de preguntar por un archivo tal como era.
