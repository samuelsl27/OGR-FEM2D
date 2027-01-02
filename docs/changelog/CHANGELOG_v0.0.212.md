# v0.0.212 — Un transitorio sin retención o desde un nivel freático, y el cierre de la spec 041

Fecha: 2027-01-02. Spec 041, parte E (T18–T21), la última. No cambia ningún resultado de un modelo que no use lo nuevo.

## Qué se encontró

- **Un transitorio saturado exigía una retención que no usaba** (I-60): había que inventarla para montar GW-17.
- **En EJ-THM-01, el exceso de terreno helado en el lateral venía de dibujar los tubos como una cortina continua.** Con
  los 47 tubos como huecos da 1.5–1.6 y 2.6 m a los 80 y 130 días. El programa de referencia calcula 1.52 y 2.59, y la
  cortina daba 2.36 y 3.42. En la clave, 2.2–2.3 y 3.2–3.3 m, frente a 2.03 y 3.06. A los 30 días la cortina todavía no
  ha cerrado en el lateral entre dos tubos: 0 m, frente a 0.59. Es una comparación, no una validación.

## Qué cambia

- **Un material que no se desatura no necesita retención** en un transitorio (D17), y se dice con el resultado. Si al
  empezar o al final de una fase tiene succión, el cálculo se niega y la pide. Una retención dada a medias también se
  niega: no haría nada, y nadie lo diría.
- **Un transitorio puede empezar desde un nivel freático del modelo** (D18, parte de 018-08). Si el nivel no cubre todo
  el dominio, se niega.

## Documentos

- `docs/motor/flujo.md` y `docs/modelo/formato.md`.
- `spec/pendientes.md`: 10 entradas resueltas y tres nuevas, una ya resuelta (041-01) y dos abiertas (041-02, 041-03).
- La spec pasa a `spec/completed/041-agua-consolidacion-y-termico/`, con sus comprobaciones. D1–D19 quedan para la
  revisión de la propietaria.

## Tests

- `test_transient_inputs_v0212.py` (11): el caso 043 sin retención, igual que con ella; la negativa si se desatura; y un
  nivel horizontal, que se queda quieto.

## Suite

La suite entera, con las partes A, B, C y E juntas (v0.0.209 a v0.0.212, que van en un solo commit), en una copia del
árbol, `ogr_core 0.2.42`, Python 3.14 en Windows, con `--jobs 4` y `--jobs 5` porque el equipo tenía poca memoria libre:

- **Primera pasada: 3335 de 3340.** Un fallo era del programa: una retención dada a medias se tomaba por ninguna, sin
  decirlo. Los otros cuatro, de lo que faltaba poner al día: la página de ayuda de la ventana de consolidación, el caso
  099 en la ayuda, y los modelos de los tutoriales, escritos en la versión 35 del archivo (dos tests).
- **Segunda pasada, con eso corregido: 3338 de 3341.** Los tres que faltaron son de tiempos y habían pasado en la
  primera: el dibujo del caso 005 (1.01 s, con un límite de 1 s) y dos de cancelar un cálculo. Sus dos archivos,
  `test_gui_interpret_v0015.py` y `test_gui_compute_v0015.py`, repetidos solos, pasan enteros (19 y 12).
