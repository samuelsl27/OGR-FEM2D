# OGR FEM2D v0.0.75

**Spec 019, parte B (T5 a T8): el acoplamiento del agua en el modelo, el archivo, la traducción, los
resultados, las operaciones y el informe.** Hecha en el mismo commit que la parte C (v0.0.76).

## Lo nuevo

- **El modelo**: `Material.drainage` (`drained` por defecto o `undrained`), `porosity` y
  `fluid_bulk` (Kw, kPa; sin él, agua incompresible); `Stage.consolidation`; `SolverSettings.theta`
  (1 por defecto). La regla `consolidation`: el drenaje conocido, Kw con n, n sin Kw no hace nada
  (regla 7), n en (0, 1], Kw > 0, θ en [1/2, 1].
- **El archivo, versión 14** (lee la 13: drenado, sin consolidación, θ = 1); la huella, con todo ello
  solo cuando el modelo se acopla (uno sin acoplar conserva la suya); `docs/modelo/formato.md`.
- **La traducción** (`translate`): `consolidates`, `permeability` (el tensor de K1, K2/K1 y su
  ángulo), `pore_water` (1/M = n/Kw), `stage_durations` (una consolidación dura desde el tiempo de
  la anterior hasta el suyo; un instante, con su tiempo vacío o el de la anterior; el transitorio de
  la 018 con una consolidación, negado) y `drained_nodes` (las condiciones del flujo de altura o de
  cara de rezume). Los escalones de una consolidación son los de los ajustes aunque todo sea
  elástico. El SSR de una fase acoplada, negado (D14). Sin acoplamiento, el motor no recibe nada de
  ello. Lo que decide el resultado (regla 12): θ, las duraciones, los pasos, dónde drena, la solución
  sin búsqueda lineal ni camino regularizado, y el drenaje, el agua y la permeabilidad de cada
  material.
- **Los resultados**: `excess_nodes`, `excess_pressure`, `coupled`, `duration` y `theta` por fase
  (`Results.excess`, `Results.consolidation`); `pore_pressure` es la total con exceso; la magnitud
  `excess_pore_pressure`; `docs/resultados/formato.md`.
- **Las operaciones**: `drainage_set`, `stage_consolidation` y `theta` en `analysis_configure`;
  `docs/operaciones/catalogo.md` regenerado.
- **El informe**: la sección «Consolidación» (por fase, si es una consolidación y su tiempo; con
  resultados, su duración, θ, los elementos acoplados y el mayor exceso).

## Lo encontrado

- **Un instante no drena nada**: con el contorno drenante también en la fase no drenada (su
  condición del flujo activa en todas las fases), la presión oscilaba junto a él, hasta 1.5 q en la
  columna (la condición de presión nula en un paso sin tiempo y con agua incompresible). El agua no
  fluye en un tiempo nulo: la traducción da los nudos drenantes solo a una fase que dura (D8, al
  día).
- La condición por defecto del contorno exterior (fijo en x e y) sujeta también la cara cargada de
  una columna: hay que liberarla (`free`), como en los modelos de la 008. Anotado en
  `tests/_consolidation.py`.

## Tests

- `tests/test_consolidation_model_v0075.py` (12): las reglas, el archivo 14 y el 13, la huella, la
  traducción (duraciones, drenantes, escalones, el tensor, 1/M, las negativas, nada sin acoplar), los
  resultados (el exceso, la presión total, la magnitud; nada sin acoplar), las operaciones (un paso
  cada una, deshacer) y el informe.
- `tests/test_engine_input_v002.py`: los casos de las reglas `coupling`, `coupling_element` y
  `joint_coupled` (el censo de las reglas del motor).
