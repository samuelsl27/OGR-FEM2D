# OGR FEM2D v0.0.29

**Spec 011, la parte del solver**, entre las partes C y D de la spec 009 (su D17). En `main` el paso
A, con D1–D12 aprobadas por la propietaria el 2026-12-05.

## A1: la medida de partida

`poc/medida_solver.py` mide con el método de la spec 001 (`poc/benchmark.py`):
- un hilo para las librerías de NumPy;
- la carga de los demás programas, antes y después;
- cada variante, una detrás de otra en el mismo proceso, y la ronda entera otra vez como control;
- la proporción CPU/reloj de cada bloque.

Las pruebas son las de D5, con el motor Rust: el modelo del caso 017 (a) con h = 0.25 a F = 1.1, y el
del caso 018 con h = 1 a F = 1.2. El resultado se escribe en `poc/resultados/solver_<fecha>.txt`.

| Prueba | Elementos | Iteraciones | Segundos (control) |
|---|---|---|---|
| 017 a, h = 0.25 | 2940 | 95 | 8.20 (8.16) |
| 018, h = 1 | 4633 | 90 | 12.11 (12.08) |

Válida: los demás programas, el 5–6 % de 32 núcleos; la proporción CPU/reloj, 1.00.

El perfil de la prueba del 018, como el del 017 de la revisión de la spec:

| Qué | Segundos de 14.6 (con cProfile) |
|---|---|
| Factorizar con SuperLU | 6.4 |
| La rigidez elástica, en Python | 3.3 |
| Montar la tangente: COO → CSR, ordenar, CSC | ~2.0 |
| Integrar en Rust | 0.45 |

## A3: la rigidez elástica, una vez

`solver._elastic_of` guarda la rigidez elástica y su factorización de una fase, para la siguiente
que se resuelva con la misma geometría, los mismos E y ν y los mismos grados de libertad libres.
Así lo hacen las pruebas del SSR, porque reducir no cambia E ni ν. Es la misma aritmética, así que
salen los mismos bits. Se guardan las dos últimas.

**Solo dentro de un ámbito** (`solver.elastic_kept`), que abre la búsqueda en un proceso, y en cada
trabajador del pool, uno propio. La primera versión lo guardaba en un diccionario del módulo, y la
suite lo vio como una fuga entre tests (regla 5). Fuera de un ámbito no se guarda nada.

| Prueba | Antes | Con A3 | Antes / con A3 |
|---|---|---|---|
| 017 a, h = 0.25 | 8.17 s (8.04) | 7.36 s (7.26) | ×1.11 |
| 018, h = 1 | 12.73 s (12.22) | 11.08 s (10.97) | ×1.13 |

Es la ganancia de cada prueba que encuentra guardada la de una anterior: todas menos la primera de
un SSR.

### Tests

`tests/test_solver_elastic_kept_v0029.py`, 4 tests:
- los mismos bits con la rigidez guardada o hecha;
- con otros E o ν, otros grados libres u otra geometría, la suya;
- solo se guardan las dos últimas.

Más un test de que fuera de un ámbito no se guarda nada y de que la búsqueda abre uno para sus
pruebas.

Las 3 mutaciones se detectan: la clave sin E ni ν, la clave sin los grados libres, y guardar sin
límite.
