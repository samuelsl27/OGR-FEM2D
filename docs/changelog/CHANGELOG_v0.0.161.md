# OGR FEM2D v0.0.161

**El tutorial del túnel en la CI de Linux y macOS: las notas de la malla, a redondeo.** Pedido por la
propietaria («Investígalo», «Aplícalo») al ver la CI en rojo. Sin tocar `rust/` ni el núcleo.

## Lo encontrado

- **El rojo no lo trajo ni la 037 ni la 033: venía de origen.** La CI que se tenía por la última en verde
  (15-dic) era de la v0.0.143, anterior a los tutoriales (v0.0.146). La primera con
  `test_tutorials_v0146::test_each_model_is_its_steps` y con el autotest del tutorial fue la de la 037
  (v0.0.155), y salió en rojo en Linux, con el autotest del programa congelado también en macOS. Windows
  pasa.
- **No es una dependencia**: entre las dos CI solo cambiaron `pyparsing` y `sse-starlette`. **No es la
  malla guardada**: desde la v0.0.148 el tutorial 01 solo ganó las claves nuevas del formato.
- **Causa probable, sin comprobar aquí** (no hay Linux en este equipo): `same_model` comparaba el JSON
  entero exacto, **las notas de calidad de la malla incluidas**, cuyos ángulos salen de `math.acos`; la
  biblioteca de otro sistema puede redondear distinta su última cifra (lo mismo que encontró la CI de la
  v0.0.9 con los casos 005–007, cuyo test compara desde entonces los nudos bit a bit y las notas a 10⁻¹²).
  El tutorial 01 es el único de los tres con círculo.

## Lo nuevo

- **`tutorials.differences`**: dónde dicen modelos distintos dos archivos, por la ruta de su JSON; todo
  exacto (los nudos y los elementos, bit a bit: spec 003, D11) menos `written_by` y **los números de las
  notas de la malla, a 10⁻¹² relativa**. `same_model` es «sin diferencias».
- **El autotest y el test dicen dónde difieren** (hasta cinco rutas): si la CI sigue en rojo, el registro
  dirá qué cambia en Linux.

## Comprobado

- `tests/test_tutorials_v0146.py::test_the_notes_of_the_mesh_to_the_rounding_the_rest_exact`: la última
  cifra de un ángulo de las notas es el mismo modelo; 10⁻⁶ en ese ángulo, o la última cifra de un nudo, no,
  y se dice la ruta.
- **La suite entera** (`--jobs 6`): 2856 de 2858. Uno, el censo de la regla 2: la línea nueva del autotest
  («differs at …», el registro en inglés de quien construye el programa, como las demás) va con las
  excepciones del autotest. El otro, el intermitente `test_during_the_ssr`. Los dos archivos, solos: 11 de
  11.
