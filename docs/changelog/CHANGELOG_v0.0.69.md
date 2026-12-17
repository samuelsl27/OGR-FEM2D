# OGR FEM2D v0.0.69

**Spec 018, parte A: el modelo del flujo transitorio, el transitorio del núcleo por fases y la
succión en la tensión efectiva.** En `main`; no toca el motor ni `rust/` (D1): el motor ya recibía
una presión por punto (010).

## Lo nuevo

- **El modelo** (`model/model.py`; D2–D5, D9): el **tiempo de cada fase** (`Stage.time`, s desde el
  comienzo del transitorio hasta el final de la fase); en `FlowSettings`, el **transitorio**
  (`transient`), el **campo inicial** (`initial`: el estacionario de la primera fase o una altura de
  presión uniforme, `initial_pressure_head`), los **pasos** de una fase (`time_steps`, 0: los
  automáticos del núcleo) y las **pasadas de Picard** de un paso (`step_iterations`, 30); en
  `Hydraulic`, la **retención de van Genuchten sin defecto** (`wc_sat`, `wc_res`, y `wc_alpha` y
  `wc_n` propios cuando la función k(ψ) no es la de van Genuchten) y **mv** (1/kPa); en `Material`,
  **χ** (`none`, `bishop`, `bolzon`, `gudehus`, `khalili`) y **se** de Khalili. Sus reglas, en las
  de siempre (`stage`, `flow`, `hydraulic`, `water`).
- **El archivo, versión 13**, que lee la 12 (estacionario, sin tiempos, retención, mv ni χ); la
  huella, con el transitorio solo cuando lo hay, mv con él, la retención con él o con un χ (un modelo
  sin ellos guarda la suya); `stages.set_stage_time` y la operación `stage_time`.
- **El transitorio** (`model/flow.py`, `docs/motor/flujo.md`): la fase k evoluciona de t(k−1) a
  t(k) con el `TransientSeepageSolver` del núcleo, sus condiciones y sus materiales, desde la altura
  al final de la anterior; la primera, desde el estacionario de sus condiciones (con tiempo 0, ES
  ese estacionario) o desde h = y + P0. **Ss = γw mv** en un único sitio (`core_properties`). Lo que
  se niega, con su motivo: una fase sin tiempo, tiempos que no crecen, una fase de tiempo 0 con la
  presión impuesta, un dominio que cambia, un material sin retención o sin mv.
- **La succión en el análisis** (`model/suction.py`, `model/water.py`; D8, D9): el motor recibe χ·p
  donde p < 0 en un material `fem` con χ (la σ′ = σ − χu de Bishop en su convenio), con la retención
  del núcleo; los puntos con succión tomada, contados.
- **Lo que decide el resultado** (`translate.flow_values`, regla 12): el transitorio, el campo
  inicial, los pasos, las pasadas, el tiempo de cada fase, la retención, mv y χ de cada material.

## Lo que se encontró (regla 6)

- **`TransientSeepageSolver._node_props` del núcleo da a cada nudo las propiedades del primer
  elemento** que lo contiene, no su media (su docstring dice «averaged»): en un nudo entre dos
  materiales el almacenamiento concentrado entero toma el Ss de uno solo. Reportado antes de medir
  (`spec/completed/018-…/pedido_ogr_core_018.md`); el caso 044 (dos capas) lo medirá.
- La comprobación de los tiempos de un transitorio iba en las reglas del modelo y bloqueaba añadir
  una fase a un modelo transitorio (`refuse_new_problems`): se hace al calcular, como la falta de la
  propiedad hidráulica de la 017.
- La identidad de la columna de Bishop sin χ («none») solo es exacta con una línea de la malla en el
  nivel freático: la presión máx(p, 0) tiene una esquina allí, que un T6 que la cruza no sigue.

## Lo medido

- La fase larga llega al estacionario a 1e-8; mv = 0 da el estacionario de cada fase a 1e-9; tres
  fases de 100 s son dos de 200 s con el mismo paso, a 1e-10; con un solo paso, el agua almacenada
  es la duración por el caudal neto del final a 1e-9 relativo; la difusión de un escalón frente a
  erfc, por debajo del 1 % de ΔH con la malla del test.
- La columna de Bishop (T6, 48 nudos en el contorno): σ′v frente a γ(1 − y) − χp, a 0.3 kPa con los
  cuatro χ (el 1 % del mayor σ′v) y a 1e-8 sin χ.

## Tests

- `tests/test_transient_model_v0069.py` (10): las reglas, el archivo, la 12, la huella, las
  ediciones.
- `tests/test_transient_flow_v0069.py` (13): las identidades, la primera fase, lo que se niega, los
  materiales de una fase, la regla 7.
- `tests/test_suction_v0069.py` (8): cada χ en un punto (regla 8), la presión del motor, la columna,
  χ = 1 saturado, las reglas, la regla 7.
- Mutaciones, 14 de 14 atrapadas: Sr por Se en Bolzon; el signo del exponente de Khalili; χ en el
  lado saturado; la succión en kPa en lugar de metros; la retención sin su α propio; Ss sin γw; la
  fase desde el campo inicial en vez de la anterior; la duración como el tiempo absoluto (la atrapó
  el test de las fases encadenadas, añadido por ella); los pasos sin pasar al núcleo; P0 como altura
  total; el tiempo sin escribir; mv en la huella sin transitorio; χ guardado al cambiar de método.
- La suite entera: 1885 de 1885 tras corregir los censos de la versión 13 del archivo y de los textos
  iguales en español (los cuatro χ por su autor y su fórmula, mv, el tiempo).
