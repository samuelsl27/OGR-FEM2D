# OGR FEM2D v0.0.138

**La referencia resuelve una fase sin ningún grado de libertad libre.** La anomalía que encontró la
spec 030 (T2) y que se reportó sin corregir (regla 6); corregida con el OK de la propietaria
(2026-12-15). Sin tocar `rust/` ni el núcleo.

## Lo encontrado

- **Una fase con todos sus nudos coaccionados no la resolvía la variante de referencia**: al buscar los
  grados de libertad sin rigidez, `factorise_tangent` reducía una matriz de tamaño cero y fallaba
  («zero-size array to reduction operation»); Rust sí la resolvía. Antes de la spec 030 una fase así no
  tenía carga y no se resolvía; con la deformación térmica, un bloque coaccionado que se calienta o se
  enfría cambia sus tensiones sin que nada se mueva.

## Lo nuevo

- `solve_stage` (`factorise_tangent`): sin grados libres no hay filas que contar; SuperLU toma la
  matriz de tamaño cero tal cual y la resuelve, como Rust.

## Comprobado

- `tests/test_thermal_strain_v0134.py::TestTheApexes::test_a_whole_stage_with_no_free_dof`: el bloque
  coaccionado que se enfría hasta el vértice de Mohr-Coulomb (c cot φ), ahora en las dos variantes.
  Con la línea de antes, falla.
