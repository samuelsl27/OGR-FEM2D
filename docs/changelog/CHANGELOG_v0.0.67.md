# OGR FEM2D v0.0.67

**Spec 017, T16: el flujo en axisimetría con OGR Core 0.2.24, y el caso 039 (GW-15).** En `main`;
la fijación del núcleo sigue en v0.2.23 hasta que exista la etiqueta v0.2.24.

## Lo nuevo

- **El flujo en axisimetría** (D2): con un núcleo que la tiene (0.2.24 en adelante, lo detecta
  `model/flow.CORE_AXISYMMETRIC`), el solver recibe `axisymmetric=True`; con uno anterior, se niega
  como antes. Los caudales de este programa son **del anillo entero**: el de un vértice va al núcleo
  dividido por 2π; las reacciones, los aplicados y el caudal por una sección salen por 2π, la sección
  integrando (v·n) 2π r ds (`docs/motor/flujo.md`). Dicho con el resultado (regla 12).
- **Caso 039, VER-GW-15** (Thiem), medido con el árbol del núcleo (`0f679b1`): la altura media de la
  pared a +0.15 %, h(r) para r ≥ 0.5 m a 0.037 %, el caudal por r = 10 m a +0.64 % (tol. 0.5 % y 1 %),
  con T6 graduada (`comprobaciones/estudio_039.txt`). Sale de `PENDING`; su test lo mide con un
  núcleo con axisimetría y comprueba la negativa con el fijado.

## Lo que queda

- Subir la fijación a `ogr-core @ v0.2.24` en un commit propio cuando exista la etiqueta (con el OK
  de la propietaria) y correr la suite entera con ella: el runner no acepta el árbol 0.2.24, sin
  `.devN`, con `--dev-core`, así que los tests del 039 y del anillo se corrieron a mano contra él.

## Tests

- `test_cases_038_041_v0066`: el 039 con su malla (o la negativa). `test_flow_results_v0064`: un
  caudal del anillo entero vuelve en el balance. `test_flow_solve_v0063`: la negativa, solo con un
  núcleo sin axisimetría. Mutaciones, 4 de 4 (en `tasks.md`).
