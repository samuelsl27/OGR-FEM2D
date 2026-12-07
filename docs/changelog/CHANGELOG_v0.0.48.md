# OGR FEM2D v0.0.48

**Spec 013, parte D: los casos 025 (STR-07) y 026 (STR-16), dos hallazgos decididos por la
propietaria y el cierre.** En `main`.

## Los casos

- **Caso 026, cinco vigas clásicas** (`tests/test_case_026_v0048.py`): la estática de cada viga
  (`comprobaciones/vigas_clasicas.py`), sin terreno. Rectas con 10 vigas: Euler-Bernoulli exacta
  (9.9·10⁻¹³ del mayor valor), Timoshenko a 6·10⁻⁵. Los dos arcos con 12 vigas: Timoshenko (curvas,
  de tres nudos) a 0.14 %; Euler-Bernoulli (cuerdas) a 0.83 % en N y V de los vértices, 0.29 % en M
  y 0.72 % en las reacciones. Rust = referencia.
- **Caso 025, túnel revestido** (`tests/test_case_025_v0048.py`): la malla de su estudio, 32 × 16
  (crecimiento 1.3^½): N a −0.42 % de la ec. (2.4a) de Schwartz y Einstein (1980) en cada nudo, y en
  la clave tracciona la cara exterior (fibra exterior −57.8 MPa, interior −88.1 MPa). M, informativo.
  Rust = referencia.
- Los dos salen de `PENDING`.

## Lo que se encontró (regla 6) y lo que decidió la propietaria (2026-12-07)

- **El momento del caso 025 no se acerca a la fuente**: −23.4 %, −15.0 %, −13.1 % y −12.6 % de max|M|
  con la familia anidada de 16 × 8 a 128 × 64, frente al 2 % escrito antes de medir. El programa de
  referencia dio −12.7 % (P03) y su manual dice 12.18 %. M es la diferencia pequeña
  1 − 2a₂* + 2b₂* = 0.030; la relación del anillo de la fuente, ec. (A.24b), usa la curvatura
  (u″ + u)/R² sin la parte de la extensión (hipótesis, sin comprobar). **Decidido**: el caso valida
  N y la cara traccionada, y M queda como comparación informativa (`esperado.json`, con lo medido).
- **N y V del arco de Euler-Bernoulli del caso 026**, leídos en los ejes de cada cuerda, convergían
  con h (V: 33.8 % con 12 vigas, 1.06 % con 384; con 768 el residuo se estanca en 1.7·10⁻⁸): en un
  vértice, cada cuerda está girada medio ángulo respecto al arco. **Decidido (D17)**: en un nudo
  entre dos vigas de un revestimiento, N y V se leen en los ejes de la bisectriz de sus tangentes
  (`results/liners.at_vertices`): la fuerza sobre la sección es el mismo vector desde las dos, y sus
  componentes en la bisectriz son las de la sección de la poligonal; converge con h² (0.83 %, 0.21 %,
  0.052 %, 0.013 % con 12 a 96). En una recta no cambia nada; el motor y el `.h5` guardan los ejes de
  cada viga; las consultas, la tabla, los diagramas y el informe dan la lectura de la bisectriz. En
  los arranques del arco, sin vecina, el caso compara la reacción del apoyo.

## Tests

- `tests/test_case_025_v0048.py` (2), `tests/test_case_026_v0048.py` (3).
- `tests/test_liners_model_v0046.py`: las filas de los revestimientos son las de la bisectriz; en un
  arco sin fuerzas en los nudos, las dos vigas leen la misma sección en cada vértice (y en los ejes de
  cada cuerda, no); en una recta, nada cambia.

## El cierre

**Cerrada por la propietaria el 2026-12-07.** Los RF uno a uno y los criterios, en la spec, con D1–D17 aprobadas; `docs/motor/vigas.md`; el plan
de desarrollo y la hoja de ruta; las fichas VER-STR-07 y VER-STR-16 con su «Seguimiento».
