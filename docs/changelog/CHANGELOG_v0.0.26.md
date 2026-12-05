# OGR FEM2D v0.0.26

**Spec 009, parte A: el SSR en el motor.** En `main`, con la spec, el plan y las tareas aprobados por
la propietaria el 2026-12-05 (D1–D18).

## Antes de la parte A (2026-12-05)

- **T0**: la spec revisada contra el código de la v0.0.25 y las fuentes, con su plan y sus tareas.
  Las fuentes bajadas, en `Referencias/Bibliografia/07_Reduccion_de_resistencia/` (fuera del
  repositorio).
- **T0b**: los casos 016 a 021, escritos antes de medir y en `PENDING`.
- **La suite en paralelo** (`tests/_runner.py --jobs N`, como OGR Slip2D): 26 min en serie y
  14 min 20 s con `--jobs 8`. Los archivos que comparan con el reloj corren solos al final
  (`SERIAL_LANE`).
- **El banco en paralelo** (`validacion/banco.py --jobs N`): cada caso en su proceso. 013 y 014 dan
  lo de sus estudios en 540 s, frente a 615 s en serie.
- **D18**: las pruebas del SSR en varios procesos, con el resultado idéntico bit a bit al de un solo
  proceso, y el ajuste «Procesadores a usar» (por defecto el 50 %). El pool, pedido a OGR-Core.
- **D17**: la parte del solver de la spec 011, entre las partes C y D. El perfil de una fase plástica
  del caso 014 (2940 T6, motor Rust): la factorización de SuperLU, el 51 %; montar la matriz
  dispersa, el 17 %; la integración en Rust, el 3.5 %.

## T1: las reglas de reducción

`engine/reference/reduction.py`, `reduced(ley, F)`; la documentación, en `docs/motor/reduccion.md`.

- Mohr-Coulomb: c/F, arctan(tan φ/F) (Griffiths y Lane 1999, ecs. 4 y 5) y arctan(tan ψ/F)
  (Sysala et al. 2021, ec. 2.1, leída sobre la página: pág. 5 de la copia de arXiv). Los residuales,
  por el mismo F. Drucker-Prager: c, φ y ψ igual, y el ajuste rehecho. La elástica, ella misma.
  Hoek-Brown, rechazado con su motivo (D9). Con F = 1, la ley misma, bit a bit.

### Lo que se encontró

**El corte a tracción dividido por F < 1 quedaba por encima del vértice.** El vértice de
Mohr-Coulomb no se mueve con la reducción, porque (c/F) cot φ_F = c cot φ. D5 decía «σt/F siempre» y
daba por hecho que el corte seguía en su rango, pero eso solo es cierto con F ≥ 1. Con F < 1, que la
búsqueda prueba cuando el modelo es inestable sin reducir, σt/F crece. Por debajo de F =
σt/(c cot φ), la copia queda fuera del rango de la spec 008 (D3) y el motor la rechaza. El test de
validez lo vio en el barrido: con σt = 5, c = 10 y φ = 30°, falla ya con F = 0.1. **Se reportó antes
de corregirlo** (regla 6). La propietaria eligió **σt / max(F, 1)**: con F < 1 el corte se queda
como está, también el residual. D5 está corregido en la spec.

### Tests

`tests/test_reduction_rules_v0026.py`, 11 tests:
- cada regla contra su expresión, escrita en el test;
- el ajuste de Drucker-Prager frente a la ec. (6.124) de de Souza Neto et al., a mano;
- F = 1 es la ley misma;
- toda copia es una ley válida del motor entre F = 0.01 y 100;
- la elástica, Hoek-Brown y un factor que no vale.

Las 12 mutaciones a mano en `reduction.py` se detectan todas.

## T2: la búsqueda y el barrido

`engine/strength_reduction.py`: `Settings` (los valores de D1 por defecto, con su validación),
`search`, `sweep`, `run_mode`, `Result` y `Trial`. Son puras, sobre un oráculo que contesta tandas
de factores. **Con anchura W (D18) el resultado es el de la búsqueda en serie**: se adelanta el
árbol de decisiones y solo cuenta el camino. Sysala et al. (2021), lema 3.1, leído sobre la página
(pág. 6 de arXiv). Lo prueba para la ley asociada, y su observación 3.1 dice que el vértice no
depende de λ, que es lo que encontró la T1.

### Tests

`tests/test_ssr_search_v0026.py`, 17 tests:
- las secuencias de D1 escritas a mano (subir y bisecar; bajar por debajo de 1);
- la parada con ≤ la tolerancia;
- las cuatro razones de parar;
- el barrido y su crítico;
- cada ajuste mueve la secuencia (regla 7);
- con anchuras de 1 a 16 y 65 umbrales, lo mismo que en serie, ninguna tanda mayor que W y menos
  tandas con más procesos;
- los ajustes que no valen, rechazados por su nombre.

Las 7 mutaciones se detectan todas: el crítico como el menor que no converge, la parada con <, la
bajada con un paso fijo, el límite de pruebas sin mirar, una tanda mayor que W, una prueba fuera del
camino en la tabla, y el crítico del barrido después de un fallo.

## T3 y T4: una fase desde un estado dado, y sus tensiones de partida sobre la superficie reducida

- **T3**: `analysis.stage_from(modelo, i, antes, …)`. Resuelve la fase i otra vez desde el estado del
  final de la anterior: desplazamientos, tensiones y variables de estado, con las marcas frágiles. Se
  resuelve aunque sus datos sean los de la anterior, porque una prueba del SSR es esa fase con otras
  leyes (D4). Es el mismo código que `stages` (`_stages`, desde `first`, con `force`), y `stages` no
  cambia.
- **T4**: `solver.solve_stage(…, project_start=True)`. Las tensiones de partida pasan antes por las
  leyes con deformación nula (una actualización con du = 0), y eso devuelve a la superficie las que
  quedan fuera de ella (Ugai 1989, fig. 1). El desequilibrio resultante entra en la carga de la fase
  y se quita en sus escalones. Las variables de estado no se tocan.

### Lo que se midió

En la zapata flexible del caso 008 (malla gruesa, 532 T6), con 0.9 (2 + π) c dos veces y c/1.05 en la
segunda fase:
- **sin devolver las tensiones**, el primer incremento no se lleva con ningún tamaño (`reached` = 0);
- **devolviéndolas**, la fase converge en sus 20 escalones, con las tensiones dentro de la superficie
  reducida.

Con las leyes de la fase, devolverlas no cambia nada, bit a bit, también con residuales y sus marcas:
la prueba con F = 1 es la fase tal como se calculó.

### Tests

- `tests/test_stage_from_v0026.py`, 6 tests. Las 5 mutaciones se detectan: los datos comparados
  también con `force`, las tensiones, los estados o los desplazamientos de partida sin usar, y `first`
  sin mirar.
- `tests/test_ssr_start_v0026.py`, 4 tests. Las 2 mutaciones se detectan: la proyección sin hacer, y
  la carga medida desde las tensiones sin proyectar.

## T6b: la fijación del núcleo, de v0.2.13 a v0.2.20

OGR-Core etiquetó la v0.2.20 con `ogr_core.processes`, lo que se le pidió el 2026-12-05 (D18):
- `workers_for_share(percent)`;
- `stoppable_pool(n)` y `pool_scope().borrow(n)`;
- `wait_or_stop(pendientes, should_stop=…, drop=…)`;
- en el trabajador, `stop_requested()`.

**El límite que hay que saber:** el evento de parada es uno para todo el pool. Una prueba que ya
corre no se para sola: termina, o se para el pool entero. Una que aún está en cola se cancela con su
`Future`.

Los changelog de la v0.2.14 a la v0.2.19 no piden nada a FEM2D. El de la v0.2.14 (D449) avisa de que
las regiones de un modelo con dos contactos finos pueden cambiar, y que la suite lo diría.
- `pyproject.toml`, el `.venv` (`pip install --no-deps --force-reinstall`, la etiqueta) y AGENTS.md
  (Stack y la línea `shared:`), a la v0.2.20.
- La fila de FEM2D en `docs/consumidores.md` de OGR-Core se corrige allí.

## T5: la prueba y el SSR en el motor

`engine/strength_reduction.py` (la documentación, en `docs/motor/reduccion.md`):
- **`trial_model`**, el modelo de una prueba: los materiales marcados, reducidos; los elementos que
  dejan fuera las áreas, en una copia elástica de su material, añadida a la tabla (D11, D12).
- **`trial`**, una prueba: la fase desde el estado de la anterior, con `project_start`. Deja su fila
  (`Row`). Si no converge, quedan `reached`, `smallest`, por qué y sus incrementos, y no sus campos.
- **`run`**, el SSR:
  - las fases anteriores, una vez, si no se le da el estado;
  - la búsqueda o el barrido, con las pruebas como oráculo, en este proceso o en un pool de
    `ogr_core.processes` (D18);
  - el progreso, por prueba;
  - la parada, entre las pruebas y dentro de una, también en el pool;
  - `NothingToReduce`, si no hay nada que reducir.
- **Lo que viaja a cada proceso.** El plan decía «una vez por proceso». Va con cada tarea, que es lo
  que pide el `pool_scope` del núcleo. Medido: con 1702 T6, 0.4 MB y 2 ms, frente a segundos por
  prueba.

### Lo que se midió: la norma del criterio en una fase sin carga propia

Es la anomalía vigilada de D4. Se midió en la zapata flexible del caso 008 (532 T6, Tresca,
0.9 (2 + π) c), con el SSR de dos maneras:
- **A**, en la fase que aplica la presión desde cero;
- **B**, en una fase que repite la anterior, donde la carga es solo el desequilibrio de devolver las
  tensiones.

Las dos dan **F = 1.1171875 con el mismo intervalo, y las 9 pruebas, la misma respuesta**. En B, la
carga es el 5–19 % de ‖f_ext‖ con F > 1, que cuesta más iteraciones, pero no cambia ninguna decisión.
Con F ≤ 1 es el resto de la fase anterior (1.9e-8 de ‖f_ext‖):
- con F < 1 todo es elástico, y se resuelve en una iteración por escalón;
- con F = 1, los puntos plásticos lo persiguen hasta el suelo de redondeo: 234 iteraciones, 17
  escalones `floor`, 2.5 s frente a 0.2 s.

**No se propone otra norma.** La tabla, en `docs/motor/reduccion.md`.

### Tests

`tests/test_ssr_run_v0026.py`, 11 tests:
- F = 1 es la fase calculada, bit a bit, también la primera;
- el orden de las pruebas no cambia ninguna;
- la fila de una prueba que no converge;
- el modelo de una prueba, con sus marcas y lo que rechaza; las marcas mueven la prueba (regla 7);
- **con 1 y con 4 procesos, el mismo resultado bit a bit**, en procesos distintos (más de uno y como
  mucho 4), en menos tandas, y lo mismo con el barrido;
- con el progreso y con el estado dado, lo mismo; con otro estado, otra tabla;
- la parada entre pruebas, dentro de una y en el pool.

Las 6 mutaciones se detectan todas:
- la prueba sin `project_start`;
- la copia elástica con la ley plástica;
- un material no marcado, reducido;
- las respuestas del pool en el orden en que acaban;
- el estado dado, sin usar;
- la parada sin preguntar entre pruebas.

## T6: las identidades en el motor (cierra la parte A)

Las identidades se comprueban en dos modelos:
- **un talud grueso**, `tests/_slope.py`: la geometría de Griffiths y Lane (1999, fig. 2), H = 10 m a
  2:1 con 5 m bajo el pie, 130 T6, Mohr-Coulomb asociado, φ = 20° y c/γH = 0.05, con el peso desde
  cero en la fase del SSR;
- **la zapata flexible del caso 008** (532 T6, Tresca, 0.9 (2 + π) c).

Cada identidad compara dos búsquedas con tolerancia 0.01. Las dos acotan el F* de su problema
discreto, así que la identidad se cumple cuando los intervalos se solapan (con el factor k que toque).

| Identidad | Lo medido |
|---|---|
| Escala: c/k y tan φ/k dan F/k | Talud, k = 2: (0.7031, 0.7109) frente a (1.4141, 1.4219)/2. Zapata, c/2: (0.5547, 0.5625) frente a (1.1172, 1.125)/2 |
| Semejanza: γ, c y E por 3 dan el mismo F | El mismo intervalo |
| MC asociado = DP con el ajuste de deformación plana | El mismo intervalo, en el talud y en la zapata (φ = 0) |
| El peso en 1, 10 o 20 escalones da el mismo F | El mismo intervalo (222, 529 y 826 iteraciones) |
| Un material no marcado, elástico o fuera del área, en los extremos del talud, no mueve F | El mismo intervalo |
| Lo mismo en la cara del talud sube F | 1.633 (no marcado), 1.758 (elástico, y fuera del área) |
| Rust = la referencia | Las mismas pruebas y respuestas; los desplazamientos, a 1e-7 |

**Los extremos están fuera del mecanismo**, y no se da por supuesto: entre la prueba con F = 1 y la
crítica se mueven menos del 3.4 % que la cara. En la crítica plastifican 20 de sus 35 elementos, pero
no forman parte del mecanismo, y por eso reforzarlos no mueve F.

### El coste de un SSR

Con tolerancia 0.01, 8 pruebas en el camino:

| Modelo | Motor | Segundos |
|---|---|---|
| Talud, 130 T6 | Rust | 1.2 |
| Talud, 130 T6 | Referencia | 15.9 |
| Zapata, 532 T6 | Rust | 12.5 |

La zapata en varios procesos (D18), con el mismo F:

| Procesos | Pruebas calculadas | Tandas | Segundos |
|---|---|---|---|
| 1 | 8 | 8 | 12.5 |
| 4 | 13 | 4 | 9.9 |
| 8 | 19 | 3 | 8.3 |
| 16 | 31 | 2 | 7.8 |

La ganancia es menor que la de las tandas. Tres causas:
- arrancar el pool, que el `pool_scope` de `calculate` (T12) paga una vez por cálculo;
- en cada tanda se espera a la prueba más lenta, y las que no convergen tardan hasta 3 veces más;
- las pruebas adelantadas que se descartan.

Se mide otra vez en los casos (parte D), con el solver de la 011.

### Tests

`tests/test_ssr_identities_v0026.py`, 12 tests.

Las 3 mutaciones se detectan:
- un material no marcado, reducido igual;
- la copia elástica con la ley plástica: se ve porque la cara fuera del área tiene que ser la de un
  material elástico;
- cada prueba desde el estado de la anterior.
