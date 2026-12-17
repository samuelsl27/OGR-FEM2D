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

## A2: montar con un mapa, pasada al paso B

### Lo que se encontró

**Montar la tangente con un mapa no da los mismos bits que el montaje de hoy.** `coo_matrix.tocsr()`
de SciPy suma las entradas repetidas después de ordenar cada fila con `csr_sort_indices`. Ese orden
es un `std::sort` que compara solo la columna, y no es estable: el orden en que se suman los
repetidos de un mismo (fila, columna) no está definido y no se puede reproducir con un mapa. Medido
en la tangente del modelo del caso 017 con h = 0.5 (350 352 entradas, 75 848 distintas): sumando en
el orden de entrada, **diferencias de hasta 5e-15**, distintas en los últimos bits.

D2 decía «se adopta si da los mismos bits». **Se reportó antes de seguir** (regla 6), y la
propietaria eligió **pasarla al paso B**: el montaje con el mapa irá en Rust, junto con `faer`, donde
los bits cambian igualmente. El paso A queda en A1 y A3, sin cambiar un bit.

## Paso B (rama `dev/011-solver`): el solver de `faer` en la variante Rust

- **B1** (`rust/src/sparse.rs`):
  - `SparseLu` arma la parte libre con un mapa hecho una vez (D2, desde la A2) y suma los repetidos
    en su orden, así que con los mismos datos salen los mismos bits;
  - el análisis simbólico de `faer` se hace una vez por patrón, y la factorización LU numérica en
    cada iteración (D6);
  - un grado libre sin rigidez se cuenta antes de factorizar;
  - un pivote nulo, o una solución que no es finita, es un error;
  - `set_threads(n)` fija los hilos, uno por defecto.

  `faer` es MIT, con la versión fijada (`=0.24.4`).
- **B2**: la variante Rust da su solver (`RustVariant.linear_solver`). `solve_stage` lo usa para la
  tangente y para la rigidez elástica, y la referencia sigue con SuperLU.

### Lo que se encontró

**Ante una matriz singular, `faer` no para: devuelve infinitos y NaN.** SuperLU decía «Factor is
exactly singular», y el incremento se partía. Con `faer`, el NaN llegaba al Mohr-Coulomb de Rust, que
**se caía** (un `unwrap` de `partial_cmp` sobre NaN, `mohr_coulomb.rs:621`). Se vio en una prueba a
F = 2 que el SSR en varios procesos calcula por adelantado. Ahora una solución que no es finita se
trata como tangente singular: el incremento se parte, como antes. Que el Mohr-Coulomb de Rust se caiga
con NaN en lugar de dar un error es anterior a esta spec y queda anotado.

### La medida (B3, D4)

Con el equipo libre y válida (los demás programas al 5–6 %; la proporción CPU/reloj, 1.00):

| Prueba | `faer` (control) | SuperLU (control) | SuperLU / `faer` |
|---|---|---|---|
| 017 a, h = 0.25, 2940 T6 | 3.48 s (3.52) | 8.98 s (8.91) | **×2.56** |
| 018, h = 1, 4633 T6 | 5.54 s (5.14) | 13.55 s (12.77) | **×2.46** |

El umbral de D4 era ×1.5 con un hilo, y se supera.

### La identidad (D7) y los hilos (D8)

En el SSR de la zapata del caso 008 y del talud grueso de las identidades, con `faer` y con SuperLU:
- **las mismas pruebas, las mismas respuestas, el mismo factor y el mismo intervalo**;
- las pruebas que convergen, **las mismas iteraciones**, y los desplazamientos a 1e-7;
- las que no convergen pueden ir por otro camino de cortes hasta fallar: 177 iteraciones frente a 157
  en una de la zapata, y 108 frente a 105 en una del talud. D7 hablaba de ±1 en un incremento
  convergido, y eso se cumple.

**Los hilos no cambian ningún bit** (1, 2 y 8 dan las mismas filas), pero **van más lentos**: con 2
hilos, ×0.70 frente a 1; con 8, ×0.43, en esas mallas. Se queda **un hilo por proceso** (D8), y el
reparto sigue siendo el de los procesos del SSR.

### Tests

`tests/test_solver_faer_v0029.py`, 6 tests:
- resuelve lo que SuperLU, con la tangente simétrica y con una que no lo es (ψ = 0 < φ);
- los mismos bits con los mismos datos;
- un grado libre sin rigidez y un pivote nulo;
- la identidad de D7 en los dos SSR;
- los hilos.

Las 2 mutaciones en Rust (recompilado) se detectan: la comprobación de las filas quitada, y la
solución sin comprobar que es finita.

**Tres tests comparaban el motor de un trabajo con la referencia sin saberlo.**
`test_api_analysis_v0013` (dos) y `test_gui_compute_v0015` calculan en el proceso hijo con el motor
de Rust, el de por defecto, y lo comparaban bit a bit con `analysis.run` de la referencia. Pasaban
porque el modelo es elástico y las dos variantes compartían SuperLU. Ahora se comparan con
`analysis.run(…, RUST)`, el motor con el que corrió, que es lo que querían probar. Y la envoltura de
`test_brittle_variant_v0022`, que solo debe distinguirse de Rust en los estados, da también su
solver.

### El banco con `faer` (D7)

Los casos del banco, con la variante Rust y `faer`
(`spec/completed/011-rendimiento-bucle-global/banco_faer_2026-12-05.txt`), dan **los mismos errores
que con SuperLU**:

| Caso | Error en P_lim | Tolerancia | Segundos |
|---|---|---|---|
| 009 | dentro de su tolerancia, en sus variantes | 3 % | — |
| 013 | +1.884 % | 2 % | 41 |
| 014 | +1.182 % | 2 % | 287 |
| 015 | +1.287 % | 3 % | 1595 |
| 010 | +2.074 % | 3 % | 930, solo |

**El 010 se cayó la primera vez por memoria**: «memory allocation of 62060544 bytes failed», con el
banco en 5 procesos y la suite entera en 8 a la vez. Solo cumple, y su proceso se queda en 700–780 MB,
estable entre fases: no hay fuga. Es la memoria del equipo con todo a la vez. Queda anotado para el
SSR en muchos procesos de una malla fina: cada proceso tiene su factorización.

### La CI de la rama: la parada del SSR en macOS

La primera CI de la rama (todas las ruedas y congelados en verde, y los tests de Windows y Linux)
dio **un fallo en macOS, con Python 3.11 y 3.13**: `test_gui_ssr_progress_v0028.py`,
`TestTheStop.test_during_the_ssr`. El trabajo acababa `done` y no `cancelled`. En `main`, con
SuperLU, el mismo test pasaba allí.

**Era una carrera del test, no del programa.** El test pide la parada en cuanto oye la primera
prueba del SSR, pero su franja (29 T6, tolerancia 0,001) hacía la búsqueda entera, 11 pruebas, en
una décima de segundo medida aquí: con `faer`, en macOS, la búsqueda terminaba antes de que llegara
la parada. Ahora el test usa la franja con 150 nudos de contorno (384 T6) y tolerancia 0,0001: 15
pruebas de un tercio de segundo cada una, unos 5 s, y la parada llega con margen. El test no
cambia lo que comprueba.

## La fijación del núcleo, de v0.2.20 a v0.2.22

La v0.2.22 trae, en `ogr_core.processes`, `available_memory`, `peak_memory` y
`workers_for_memory`, que pidió este programa por la memoria del SSR en muchos procesos (spec 009,
parte D). Sus changelogs (v0.2.21 y v0.2.22) no piden nada obligatorio a FEM2D. Se suben
`pyproject.toml`, el `.venv`, `AGENTS.md` y las listas de `test_project_setup_v001`. Las funciones
nuevas se usan en la parte D de la spec 009, en su propio commit.

La fila de FEM2D en `docs/consumidores.md` de OGR-Core se corrige allí.
