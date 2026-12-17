# v0.0.175 — La junta XFEM no instalada se compara con la malla sin ella en relativo (el rojo de Linux)

Fecha: 2026-12-17.

## Qué hay

- `tests/test_joint_water_v0170.py::TestNotInstalled::test_in_a_consolidation_it_is_the_mesh_without_it`:
  los desplazamientos de las dos mallas se comparan en relativo, `max|Δu| < 1e-10 · max|u|`, como su
  hermano del dinámico (`test_in_a_dynamic_stage_it_is_the_mesh_without_it`). Antes, `atol=1e-12` en
  absoluto. La comparación del exceso de presión (`atol=1e-6` sobre p ≈ 50) no cambia. El motor no cambia.

## Qué se encontró

- **El aviso.** La sesión de OGR Core: en su CI (Linux, Python 3.12), con este programa en eabb0a9, el test
  fallaba en la comparación de desplazamientos (2967 de 2968). Era la primera vez que corría en Linux.
- **Las dos mallas no son el mismo sistema**: la de la junta no instalada conserva las copias de los nudos
  (166 nudos) y la otra no las tiene (121). Las dos se factorizan con `splu` de SciPy; con otro tamaño cambian
  el reordenamiento y los pivotes, y el redondeo es otro. No pueden coincidir bit a bit, y no hay nada que
  arreglar en el motor.
- **Medido aquí (Windows)**, con Rust y con la referencia (dan lo mismo: el sistema lo resuelve SciPy en los
  dos): etapa no drenada, máx. |Δu| = 8.9e-13 con máx. |u| = 6.25e-2 (1.4e-11 relativo); consolidación,
  1.6e-13 (2.3e-12). El límite de 1e-12 se cumplía en Windows con un 11 % de margen; en Linux el redondeo
  cae del otro lado. La etapa no drenada es la peor condicionada.
- Con el límite nuevo, el margen en Windows es de unas 7 veces, y el test conserva los dientes: con las
  copias sin atar, la diferencia sería del orden del propio desplazamiento.

## Suite

La suite entera con el registro (`--jobs 8`): **2968/2968**, sin fugas ni tramos muertos. Sin banco: la
versión no toca leyes ni el solver.
