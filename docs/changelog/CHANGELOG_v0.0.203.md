# v0.0.203 — Los mensajes: qué falta, dónde y qué hacer

Fecha: 2027-01-01. Spec 040, parte B (T12–T18). No cambia ningún resultado del cálculo.

## Qué se encontró

- **Un dibujo a medias rompía el refresco de la ventana** (I-12): con una malla hecha y un contorno de material que aún
  no divide ninguna región, el estado de la malla lanzaba un error en lugar de decir que la malla es vieja.
- **Un cálculo o un mallado rechazado decía el primer problema y cuántos quedaban**, sin enseñarlos (I-14, I-32, I-41).
- **Los avisos del motor térmico salían en inglés** en la ventana y en el informe (029-01).
- **El registro de la reducción de resistencia** no decía por qué ni dónde se paró cada ensayo (I-71), ni qué eran los
  ensayos de una fase que ya no converge con F = 1 (I-68).

## Qué cambia

- **Analysis > Check Model** (*Análisis > Comprobar el modelo*): una ventana con todos los problemas y avisos, cada uno
  con su sitio y qué hacer, y un botón que lo enseña en el modelo. Se abre sola cuando se rechaza un cálculo o un
  mallado. No bloquea: se corrige con ella delante y se comprueba otra vez. Usa las mismas reglas que el arranque del
  cálculo, y comprueba fuera del hilo de la ventana.
- **Las frases nombran el dato y su diálogo** (I-42, I-63, I-66, I-70): las reglas del mallador ya tienen la suya, y
  las que llevan números los dicen.
- **El contorno suelto se dibuja a trazos**, y la barra dice qué le falta al dibujo.
- **El registro de la reducción** dice la causa de cada ensayo que no converge, el elemento y el material donde se paró.
- **Los avisos térmicos tienen un código** y se traducen. El archivo de resultados guarda la frase, como antes, y
  además el código. Un archivo anterior enseña su frase tal cual.

## Tests

- `test_gui_problems_v0203.py` (21).
- `test_gui_mesh_v0014.py`: el mensaje dice ahora «Nodes on the external», el rótulo de la casilla, y no el nombre
  interno del ajuste.
- `test_gui_ssr_progress_v0028.py`: los ensayos que fallan dicen el porqué.
- `test_api_analysis_v0013.py`: el trabajo trae además dónde paró cada ensayo (`ssr_stops`) y si la fase de la
  reducción converge con F = 1 (`ssr_stage_solved`).

## Suite

La suite entera, en una copia del árbol con solo esta versión, `ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`:
**3168 tests, 3166 en la primera pasada**. Los dos que faltaron:

- la ventana de problemas no tenía página de ayuda: se ha añadido, y los 20 tests de la ayuda pasan;
- el que compara la fecha del motor compilado con la de sus fuentes, que en una copia recién hecha tienen la fecha de
  hoy. Las fuentes de Rust no cambian, y en el repositorio pasa (12 de 12).
