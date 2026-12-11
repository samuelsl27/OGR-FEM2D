# OGR FEM2D v0.0.74

**Spec 019, parte A (T1 a T4): el acoplamiento del agua en el motor.** La consolidación de Biot y su
límite sin tiempo, el no drenado, sobre el T6 con la presión lineal continua en las esquinas
(`docs/motor/consolidacion.md`). Sin tocar `rust/`: el acoplamiento se monta en Python, el mismo para
las dos variantes (D1).

## Lo nuevo

- **`engine/reference/coupling.py`**: las matrices de elemento Q, H y S del T6/C3 (Zienkiewicz y
  Taylor 2000, §19.3, ecs. 19.76 y 19.80; §12.3 para el elemento) en deformación plana y en
  axisimetría, y el acoplamiento como un grupo más de las estructuras del sistema (como las juntas y
  los enlaces): su patrón, sus fuerzas, su rigidez y su estado (el exceso de cada grado de presión).
- **`solve_stage`**: la duración de la fase (`duration`); el paso de tiempo de cada escalón, fijado
  antes de su primera iteración; con un paso mayor que cero la tangente se factoriza en cada
  iteración; SuperLU en una fase acoplada (pivota: el instante es un punto de silla); la escala de
  una fase que solo disipa, ‖Q p₀‖; `imposed_at_start`, incrementos impuestos enteros en el primer
  escalón.
- **La entrada** (`engine/model.py`): `Material.permeability`, `storage`, `undrained`;
  `Stage.duration`, `drained`, `theta`; `EngineModel.water_unit_weight`; las reglas `coupling`,
  `coupling_element` y `joint_coupled`.
- **`analysis.py`**: los elementos acoplados de cada fase (`coupled_elements`, D6), sus grados de
  presión después de los de los bulones, los drenantes, el exceso que pasa de fase en fase (por nudo
  y por punto), el congelado de los elementos que no se acoplan, y el resultado (`excess_nodes`,
  `excess_points`, `coupled`, `duration`, `theta`; `pore_pressures` es la total con exceso). Una
  fase acoplada va sin búsqueda lineal ni camino regularizado (D12); una que dura no se salta por
  tener los datos de la anterior.

## Lo encontrado

- **El drenaje de un contorno, a lo largo de la fase, no**: la D8 escrita decía que un nudo que pasa a
  drenar pierde su exceso lineal en el tiempo, como las cargas. Medido en la columna edométrica: deja
  un gradiente estacionario (0.36 % de q tras una fase de 5·10⁴ s, la velocidad a la que baja el
  contorno por H²/2cv) y estropea las primeras isócronas de Terzaghi (22 % de q en Tv = 1e-4 frente a
  1.3 % drenando al empezar). **Corregido antes de cerrar la parte**: lo pierde en el primer escalón
  (`imposed_at_start`), como pide la solución de Terzaghi; la D8 y el plan, al día.
- **de Souza Neto et al. (2008), pág. 245**: escriben Y = σy/√3 en la ec. (7.155) de Hill, pero su
  propia ec. (7.159) y la primera plastificación de Lamé necesitan Y = 2σy/√3 = 2k; Yu (2006, pág.
  478) da los mismos 0.75 k y 1.38 k. Anotado en `comprobaciones/cilindro.py` y en el caso 050.
- **La serie de Mandel** se escribió primero con un factor 2 en cada término (de memoria): la
  comprobación dio p(x, 0⁺) = q en lugar del q/2 de las ecuaciones reducidas, y las diferencias finitas
  lo zanjaron (`comprobaciones/mandel.py`).
- `_rotation_reactions` tomaba cualquier grado restringido más allá de las traslaciones por un giro:
  con los grados de presión drenantes, un índice fuera de los giros. Ahora solo los giros.

## Medido

- La columna edométrica de CON-01 con 40 T6 graduados y 40 pasos por fase: el exceso en el eje a
  1.3 %, 0.49 %, 0.21 %, 0.28 % y 0.67 % de q en Tv = 1e-4 … 1 (el último, el paso uniforme de la fase
  de 0.1 a 1: lo fija el estudio del caso 048).
- Rust, 0.2 s; la referencia, 1.1 s (20 T6, 50 pasos).

## Tests

- `tests/test_coupling_engine_v0074.py` (17): las matrices de elemento; la columna edométrica (q y
  q/(1 + n Eoed/Kw), en deformación plana y en axisimetría, exactas); Terzaghi al refinar; el largo
  plazo = el drenado; k = 0 = el instante; el exceso congelado; el drenaje al empezar; Rust = la
  referencia con Mohr-Coulomb; la regla 7 (θ, 1/M, k, la duración, el drenaje, el no drenado); las
  negativas; un material poroso sin acoplar da los mismos bits.
- Mutaciones: anotadas en `tasks.md` (T4).
