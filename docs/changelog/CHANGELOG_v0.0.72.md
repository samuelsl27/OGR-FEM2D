# OGR FEM2D v0.0.72

**Spec 018, parte D: los casos 042 a 047 y el cierre.** En `main`.

## Lo nuevo

- **Los casos** (`tests/_cases_018.py`, `tests/test_cases_042_046_v0072.py`; D17), cada uno con su
  malla y su paso fijados por su estudio (`spec/completed/018-…/comprobaciones/estudios_042_046.txt`)
  y medido contra su solución en `comprobaciones/` (tolerancias del 1 %, escritas antes de medir):

  | Caso | Ficha | Solución | Malla y paso | Medido |
  |---|---|---|---|---|
  | 042 | GW-14 | Gardner (1958) | T3, 0.025 m | 0.0005 % y 0.0009 % |
  | 043 | GW-17 | Terzaghi (1923) | T3, 0.025 m, 50 pasos | 0.28 % y 0.25 % |
  | 044 | GW-18 | dos capas, autofunciones deducidas aquí | T3 graduada, 50 pasos | 0.22, 0.20 y 0.40 % |
  | 045 | GW-23 | Ferris (erfc) | T3 graduada, 40 pasos | 0.30 % |
  | 046 | CON-09 | Bishop (1959) con cuatro χ | T6, 0.1 m | 8e-14 a 0.098 % |

- **El caso 047** (SLP-67, comparación): la presa de Huang y Jia (2009) en sus cuatro estados (seca,
  estacionaria, 90 h y 1500 h tras un desembalse instantáneo) con la permeabilidad, la retención y mv
  elegidas aquí y dichas (ks = 1e-5 m/s, van Genuchten α = 1 1/m y n = 2, θs = 0.35, θr = 0.05,
  mv = 1e-4 1/kPa); el embalse como carga normal mientras está. Su SSR se mide fuera de la suite
  (`comprobaciones/ssr_047.txt`, T6 de 4 m, unos 10 min por estado): seca **2.48** (Huang y Jia 2.43
  y 2.50), estacionaria **1.73** (1.70 y 1.78), 90 h **1.80** aguas abajo y **2.01** aguas arriba (1.92
  y 2.08; 2.03), 1500 h **2.23** y **2.61** (2.38 y 2.42; 2.80). Los estados sin transitorio, dentro
  del intervalo de las referencias; los transitorios, un 6-14 % por debajo con el mismo sentido (la
  permeabilidad y la retención no se publican). En la suite, `tests/test_case_047_v0072.py`: los
  cuatro modelos y el flujo estacionario en la malla del caso.
- La spec, el plan de desarrollo, la hoja de ruta, las fichas con su «Seguimiento» y el pedido a
  OGR-Core con la medida.

## Lo que se encontró (regla 6)

- **El hallazgo de `_node_props`, medido** (`comprobaciones/nodeprops_044.txt`): sustituyendo solo esa
  función por la media por área del nudo, el caso 044 con una malla gruesa (0.05 m) pasa de 0.96 % a
  0.35 % (B sobre A) y de 0.21 % a 0.03 % al final (A sobre B). Baja con la malla; con la del caso
  cumple. Para OGR-Core, cuando la propietaria lo decida.
- **El modelo del 044 empezó con γw = 9.81** (el del modelo por defecto) en lugar del 1 del caso: los
  perfiles salían un 50-90 % fuera. Corregido en el modelo del caso antes de fijar su malla; el caso
  dice γw = 1.
- **En el 043 y el 045 el error lo pone el escalón inicial** (Euler implícito lo suaviza en los
  primeros pasos): doblar los pasos lo parte en dos, y la malla pesa menos; con pocos pasos, refinar
  la malla lo empeora (los dos errores se compensaban).
- **El 045 da el mismo error en sus dos casos**: el segundo es el primero más 5 ft (lineal).

## Tests

- `tests/test_cases_042_046_v0072.py` (5): cada caso con la malla de su `esperado.json`, dentro de su
  tolerancia (unos 90 s en total).
- `tests/test_validation_cases_v001.py`: 042 a 046 dejan de estar pendientes; el 047 sigue (su malla,
  con su SSR).
