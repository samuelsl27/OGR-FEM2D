# OGR FEM2D v0.0.64

**Spec 017, parte B: el flujo en los resultados, sus preguntas, sus operaciones, el informe y la
apertura de OGR Slip2D.** En `main`; no toca el motor ni `rust/`.

## Lo nuevo

- **El `.h5` guarda el flujo de cada fase** (`/stages/NNNN/flow`, opcional; el formato no cambia de
  versión; `docs/resultados/formato.md`): la altura en cada nudo, los triángulos del flujo, la
  velocidad, el gradiente, kr y la permeabilidad por triángulo, la cara de rezume, los caudales en los
  nudos de altura dada y los aplicados, si convergió, sus pasadas, la fase en que se resolvió y sus
  notas (condiciones ignoradas, succión cortada, alturas sobre el terreno sin nivel que embalse, avisos
  del solver).
- **Las preguntas al flujo** (`results/flow.py`): las magnitudes (altura total, altura de presión y
  presión del flujo en los nudos; velocidad de descarga en x, en y y su módulo, gradiente y
  permeabilidad por triángulo), **el caudal por una sección** (una polilínea cortada por los
  triángulos, exacto, positivo a su izquierda; un tramo sobre un lado compartido, la media de los
  dos), **el balance** (entradas y salidas por las alturas y por los caudales aplicados), **las
  líneas de flujo** (desde unos puntos o repartidas a través del flujo) y **la superficie libre**
  (p = 0). `drawing.field` y `results_field` dibujan las magnitudes del flujo sobre sus triángulos.
- **Las operaciones**: `flow_results` (el resumen de una fase, con el caudal de cada sección de
  descarga del modelo), `flow_section`, `flow_lines` y `flow_run` (el flujo de cada fase sin el
  análisis tensional, sin escribir nada).
- **El informe** tiene una sección *Flujo*: las condiciones y, con resultados, por fase lo que dijo
  el flujo, el balance y el caudal de cada sección (regla 12).
- **D12, el aviso del agua embalsada**: una altura total sobre un tramo del terreno (el contorno
  exterior con la normal hacia arriba) por encima de su cota, donde ningún nivel freático embalsa a
  esa altura, se dice con el resultado; en un lado del modelo no (es presión en el terreno).
- **La apertura de OGR Slip2D** (D14): el método `fem` de los materiales y, si alguno lo usa, la
  propiedad hidráulica de todos (Ks, K2/K1, el ángulo de K1 y k(ψ)); el *Simple* llega constante,
  dicho; sus condiciones de filtración, que van por los nudos de su malla, no, dicho.

## Lo que se encontró (regla 6)

- **Las líneas de corriente del núcleo dependen de la escala de la velocidad**: con las velocidades de
  un suelo real (3e-6 m/s) la línea de un campo uniforme se apartaba 1.38 m de su recta; con
  velocidades de orden 1, exacta. La causa, en `ogr_core.fem.streamlines`: `_exit` compara el
  parámetro del rayo, que es un tiempo, con `eps = 1e-12 × tamaño`, una longitud. Reportado a OGR-Core
  en `pedido_ogr_core_flujo.md` (no se toca el núcleo). Mientras tanto, este programa le pasa las
  velocidades divididas por la mayor: las líneas de un campo son las mismas para el campo por
  cualquier constante.
- **El aviso de D12 tal como se escribió («sobre un tramo del contorno exterior») saltaba en los lados
  del modelo** (una altura en el lado aguas arriba de una presa es una presión en el terreno, no agua
  sobre él). Se precisa: solo los tramos con la normal exterior hacia arriba (el terreno).
- **D13, «calcular solo el flujo», precisada**: escribir un `.h5` sin análisis tensional rompería lo
  que todos los lectores dan por hecho de una fase (sus desplazamientos y tensiones). `flow_run`
  resuelve el flujo de cada fase y da su resumen sin escribir nada; los campos del flujo se dibujan
  desde los resultados del cálculo, que siempre resuelve el flujo antes. Para el OK de la propietaria.

## Tests

- `tests/test_flow_results_v0064.py` (11): el archivo; la sección (exacta, con signo, por un lado
  compartido); el balance con y sin infiltración; las líneas rectas de un campo uniforme y la
  superficie libre; el campo; las operaciones; el informe; D12; la apertura de Slip2D.
- Mutaciones, 6 de 6 (en `tasks.md`).
