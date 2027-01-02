# v0.0.213 — El modelo que engaña: las restricciones y las juntas, como se dibujan

Fecha: 2027-01-02. Spec 042, parte A (T2–T10). Cambia lo que se crea, no lo guardado: un modelo de antes conserva su
condición por defecto y sus extremos de junta, y da el mismo resultado.

## Qué se encontró

- **Un modelo nuevo nacía con la superficie del terreno fija** (REP-11). En el talud de Griffiths y Lane (1999) eso
  sube el factor del SSR, y el resultado no lo decía.
- **Con un campo constante, un contorno con la cara de arriba libre descarga el terreno.** Lo cazó el primer tutorial al
  rehacerlo con el defecto nuevo: la tensión de Kirsch en el hastial salía −1.6 MPa en vez de 25. Una caja con un campo
  constante está cortada a profundidad y no tiene superficie del terreno: ahí el defecto nuevo fija todo el contorno,
  como el de antes.
- **El menú *Por defecto del externo* fallaba** con el contorno infinito como defecto: no estaba en su lista. Estaba sin
  anotar.
- **REP-14 no era un fallo.** El modelo entero estaba libre de moverse en x, y el cálculo lo decía bien. Lo que
  confundía es que además nombraba como «pieza suelta» una región que era el modelo entero.
- **El extremo de una junta sobre la línea de una excavación no se puede abrir**: la malla tiene elementos a los dos
  lados, también cuando la región está excavada. D5 abre solo los extremos sobre el contorno externo. El otro caso queda
  anotado en `spec/pendientes.md`.

## Qué cambia

- **Un modelo nuevo nace con los laterales fijos en x, la base en x e y y la superficie libre** (D2), el contorno de
  Griffiths y Lane (1999, pág. 391). Con una tensión de campo constante, todo el contorno fijo en x e y. Se ve dibujado tramo a tramo y se cambia en *Desplazamientos > Por defecto del
  externo*.
- **El factor del SSR avisa si una restricción sujeta la superficie** (D3), con los tramos: en la ventana del cálculo, en
  el informe y en la API.
- **Un desplazamiento impuesto en una sola componente** dice en el diálogo que en la otra sigue la restricción del
  tramo, y el informe dice dónde la sujeta el defecto (D4, REP-13).
- **Los extremos de una junta nacen abiertos donde llegan al contorno externo** (D5, REP-12); en una red se elige entre
  eso, todos abiertos o todos cerrados. El informe dice qué extremos del contorno quedan cerrados.
- **El mensaje de un modelo que se mueve entero** ya no nombra una pieza (D6).
- **La masa de un material sin peso** se puede escribir en el diálogo cuando hay una fase dinámica (D8, REP-28).
- **El campo por la superficie real** vale también en axisimetría (REP-30), con K = Kz, como el de estratos.

## Tests

- `test_new_model_v0213.py` (16): el talud montado desde cero da el factor del caso 018 con el defecto nuevo, y otro con
  el de antes; la carga sobre dos bloques pasa por la junta con los extremos abiertos; la superficie horizontal en
  axisimetría es el campo de estratos.
- Siete tests que montaban el modelo desde cero dicen ahora de forma explícita su condición por defecto.
