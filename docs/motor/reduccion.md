# La reducción de resistencia al corte (SSR) en el motor

Cómo reduce el motor la resistencia de cada ley para el SSR (spec 009). El código, en
`ogr_fem2d/engine/reference/reduction.py`. La búsqueda del factor, la prueba y los resultados se
añaden aquí con sus tareas (spec 009, T2 a T6).

## Las reglas (spec 009, D5, D6, D8, D9, D10)

`reduced(ley, F)` devuelve **la misma ley con otros parámetros** (`replace`): una ley reducida es una
fila más de la tabla de materiales, y el motor no sabe que está reducida (regla 11). F es un número
finito mayor que 0. **Con F = 1 devuelve la ley misma, bit a bit**: arctan(tan x) no es x en el
último bit, y la prueba con F = 1 tiene que ser la fase calculada sin reducir.

| Ley | Qué se reduce | Fuente |
|---|---|---|
| Mohr-Coulomb | c/F; φ_F = arctan(tan φ/F) | Griffiths y Lane (1999), *Géotechnique* 49(3), ecs. (4) y (5), pág. 390 |
| | ψ_F = arctan(tan ψ/F): con ψ = φ sigue asociado y con ψ = 0 sigue en 0; ψ_F ≤ φ_F siempre | Sysala et al. (2021), *IJNAMG* 45, ec. (2.1) (pág. 5 de la copia de arXiv) |
| | El corte a tracción, **σt / max(F, 1)** | Sin fuente (D5): es una resistencia del material. Con F < 1 se queda como está (abajo) |
| | Los valores residuales (c_r, φ_r, σt_r), por el mismo F y con las mismas reglas | Sin fuente (D10): el resultado lo dice |
| Drucker-Prager | c, φ y ψ como Mohr-Coulomb, y **el ajuste se rehace** con los ángulos reducidos (η, ξ y η̄ son propiedades de φ, ψ y el ajuste: de Souza Neto et al. 2008, ecs. 6.122–6.124) | D8: el ajuste en deformación plana no es lineal en φ, así que dividir η y ξ no es reducir c y φ |
| Elástica | Nada: devuelve la ley misma | — |
| Hoek-Brown | **Se rechaza** (`NotReducible`), con su motivo | D9: sin Benz et al. (2008), no hay reducción exacta del criterio |
| La curva potencial | **a/F**; b, d y r iguales: τ_F(σn) = τ(σn)/F exacto, y el vértice (σn = −d) no se mueve | Spec 020, D11; Griffiths y Lane (1999): la resistencia dividida por F |
| Cualquiera con valores por punto | La ley de **cada punto** reducida por su regla, y sus valores leídos de vuelta (`strength_reduction._reduced_values`); una copia elástica de un elemento fuera de las áreas guarda la E de cada punto | Spec 020, D12 |

### Por qué el corte a tracción no se divide por F < 1

El vértice de Mohr-Coulomb no se mueve con la reducción: (c/F) · cot φ_F = (c/F) · F/tan φ = c · cot φ.
Con F ≥ 1, σt/F ≤ σt < c cot φ, así que el corte sigue en su rango de la spec 008 (D3: 0 ≤ σt <
c cot φ). Con F < 1 (un modelo inestable sin reducir, en el que la búsqueda sube la resistencia),
σt/F crece y, por debajo de F = σt/(c cot φ), queda por encima del vértice, donde la 008 lo rechaza.
**Decisión de la propietaria del 2026-12-05, hallada en la T1**: por debajo de 1 el corte se queda
como está. Lo mismo para el residual, que sigue por debajo del de pico y de su vértice.

### Toda copia es una ley válida

Con estas reglas, ψ_F ≤ φ_F, ψ_F ≤ φ_r,F y σt_F < c_F cot φ_F se cumplen solas. Un test pasa la
validación del motor (`engine/model.py`) a cada copia en un barrido de F de 0.01 a 100, con corte,
con residuales y con ψ = φ (`tests/test_reduction_rules_v0026.py`).

## La búsqueda del factor y el barrido (spec 009, D1, D2, D18)

`engine/strength_reduction.py`: `search(oráculo, ajustes, anchura)` y `sweep(…)`, **puras**. El
oráculo recibe una tanda de factores y dice de cada uno si su prueba converge (y lo que se guarde de
ella). No saben nada del motor: la prueba de verdad es la T5.

**La búsqueda (D1).** La primera prueba, en la estimación (1.0). Mientras convergen, se sube el paso
(0.5); mientras no, se baja a la mitad. Después se biseca entre el mayor factor que converge y el
menor que no, hasta que distan como mucho la tolerancia (0.01, absoluta). **El factor crítico es el
mayor que converge**, y el resultado da además el intervalo. Los factores son las sumas y las mitades
mismas, sin redondear. F va entre f_min y f_max (0.01 y 100), con 40 pruebas como mucho. Para por
una de cuatro razones (RF-4):

| Razón | Qué quiere decir | Factor |
|---|---|---|
| `found` | El intervalo es como mucho la tolerancia | El mayor que converge |
| `upper_bound` | Todas convergen hasta f_max | f_max, como cota inferior |
| `none_converged` | Ninguna converge hasta f_min | Ninguno |
| `trials_exhausted` | Se acabaron las pruebas | El mayor que converge, con el intervalo alcanzado |

La bisección se apoya en que el problema es monótono en F: un factor con solución la tiene en todo
factor menor. Es el lema 3.1 de Sysala et al. (2021, pág. 6 de la copia de arXiv), demostrado para la
ley asociada. Con ψ < φ no hay demostración (D7). El algoritmo es el de Farnsworth (2015, pág. 14).

**El barrido (D2).** Todos los factores de la estimación al final, de paso en paso, cada uno
calculado desde la estimación y no sumando. El crítico es el mayor que converge antes del primero
que no converge.

**Varios procesos (D18).** Con una anchura W > 1, la búsqueda pide en una tanda las pruebas
siguientes de su árbol de decisiones: las dos respuestas posibles de la prueba que toca, y las de
esas, nivel a nivel, hasta W. Después recorre el camino que dicen las respuestas. **Solo cuentan las
pruebas del camino de la búsqueda en serie**, así que las pruebas, el factor, el intervalo y la razón
no dependen de W. Las de fuera del camino se descartan y se cuentan (`computed`, `discarded`). El
barrido pide todos sus factores, W a la vez. Con la tolerancia de los casos (0.002), una búsqueda
de 10 tandas en serie (F* = 1.37) baja a 4 o menos con W = 15.

## La prueba: una fase desde el estado de la anterior (spec 009, D4)

`analysis.stage_from(modelo, i, antes, variante, …, project_start=True)` resuelve la fase del SSR
desde el estado del final de la anterior: desplazamientos, tensiones y variables de estado, con las
marcas frágiles. La resuelve aunque sus datos sean los de la anterior. Con `project_start`, las
tensiones de partida pasan antes por las leyes (las reducidas) con deformación nula, y las que quedan
fuera de la superficie vuelven a ella (Ugai 1989, fig. 1). El desequilibrio que eso deja forma parte
de la carga de la fase y se quita en sus escalones: sin ello, una prueba con c reducido no arranca.
Con las leyes de la fase no cambia nada, bit a bit.

## La prueba y el SSR en el motor (spec 009, T5)

`strength_reduction.py`:

- **`trial_model(modelo, F, reduce, elastic)`**, el modelo de una prueba. Los materiales que marca
  `reduce` (uno por material; None, todos) se reducen por F. Los elementos que marca `elastic` (uno
  por elemento; None, ninguno; lo que dejan fuera las áreas, D12) pasan a una copia elástica de su
  material, con su E, su ν y su peso, añadida al final de la tabla. Solo se reducen los materiales
  que usa algún elemento que no es elástico. Uno que no se puede reducir (Hoek-Brown, D9) lo
  rechaza. Con F = 1 y ningún elemento elástico, son las mismas leyes.
- **`trial(modelo, fase, antes, F, …)`**, una prueba: esa fase del modelo de la prueba, desde `antes`,
  con `project_start` (D4). Su fila (`Row`):
  - el factor y si converge;
  - si converge: si se resolvió (no se resuelve si no cambia nada, `NoLoadError`) y el mayor
    desplazamiento de un nudo durante la prueba;
  - si no converge: `reached` (0 si falló su primer incremento), `smallest` y por qué: el texto del motor
    (`failure`), su clase (`cause`) y el sitio (`place`; y `element`, si fue un punto);
  - siempre: las iteraciones y los incrementos.

  La fila es la misma con cualquier proceso, orden o progreso. Aparte quedan los campos (si
  converge), los segundos y el proceso que la calculó. La prueba es una función del modelo, del
  estado y de F, y nada más: el orden en que se calculan las pruebas no cambia ninguna.
- **`run(modelo, fase, ajustes, reduce, elastic, variante, antes, workers, progress, should_stop)`**,
  el SSR:
  - `fase` es por defecto la última;
  - con `antes` = None, las fases anteriores se calculan aquí una vez;
  - con `workers` = 1, las pruebas se calculan en este proceso;
  - con más, en un pool de `ogr_core.processes` (el del `pool_scope` abierto en el hilo, o uno
    propio), y el resultado es el mismo bit a bit (D18).

  Antes de la primera prueba, `run` rechaza lo que no se puede reducir. Si ningún elemento ni
  ninguna junta tiene resistencia que reducir (`NothingToReduce`), el modelo es estable con cualquier
  factor y no hay SSR que hacer. `reducible` cuenta los elementos, los elementos junta y, desde la
  v0.0.192, los tramos de las juntas XFEM: basta con que se reduzca una junta.
- **El progreso y la parada.** `progress` oye cada prueba calculada al acabar, también las
  descartadas. `should_stop` se pregunta entre las pruebas y, en este proceso, antes de cada
  corrección. En el pool, la parada levanta el evento del pool, que las pruebas en curso leen antes
  de cada corrección (`stop_requested`). Una parada sale de `run` con `solver.Cancelled`.
- **Lo que viaja a cada proceso.** Cada tarea lleva consigo el modelo y el estado de partida (el
  `pool_scope` no guarda nada). Medido: con 1702 T6 son 0.4 MB, y empaquetarlos cuesta 2 ms, frente a
  segundos por prueba.

### La norma del criterio en una prueba (medida en la T5)

En una prueba, la carga de la fase, por la que se divide el residuo, es ‖f_final − f_inicial‖ con
las tensiones de partida ya devueltas. Si la fase del SSR no trae carga propia (repite la anterior),
esa carga es solo el desequilibrio de devolverlas. Se midió en la zapata flexible del caso 008
(malla gruesa, 532 T6, Tresca, q = 0.9 (2 + π) c, motor Rust, tolerancia de la búsqueda 0.005), de
dos maneras:

| | A: la presión desde cero en la fase del SSR | B: la fase del SSR repite la presión de la anterior |
|---|---|---|
| F | 1.1171875 | 1.1171875 |
| Intervalo | (1.1172, 1.1211) | (1.1172, 1.1211) |
| Pruebas | las 9 con la misma respuesta | las 9 con la misma respuesta |
| La carga, frente a ‖f_ext‖ | 1 | de 4.6e-2 a 0.19 con F > 1; 1.9e-8 con F ≤ 1 |
| Segundos | 11.6 | 16.2 |

Con Tresca la carga límite es única, así que las dos deben dar el mismo F, y lo dan.

Con F > 1, la carga de B es entre el 5 % y el 19 % de la de A: el criterio es de 5 a 20 veces más
estricto, y cuesta más iteraciones (de 100 a 256, frente a 59–218), pero no cambia ninguna decisión.

- **Por debajo de F = 1**, nada sale de la superficie, y la carga es lo que dejó sin equilibrar la
  fase anterior al converger (1.9e-8 de ‖f_ext‖). Todo es elástico: 20 iteraciones, una por escalón.
- **Con F = 1**, los puntos plásticos persiguen ese resto hasta el suelo de redondeo: 234
  iteraciones, 17 de los 20 escalones `floor`, 2.5 s frente a 0.2 s.
- **Justo por encima de 1** (F = 1.0001 a 1.03), la carga es de 1e-4 a 2.5e-2 y converge normal.

**No se propone otra norma**: no mueve el factor. Su coste se nota solo en la prueba con F = 1, que
es la primera de la búsqueda por defecto.

### Por qué no converge una prueba, y qué se avisa (spec 038, v0.0.186)

`cause` es la clase del fallo (`CAUSES`):

| Causa | Qué pasó | El sitio |
|---|---|---|
| `iterations` | se agotaron las iteraciones permitidas | el nudo con el mayor desequilibrio |
| `point` | un punto no se pudo actualizar | el punto, y su elemento |
| `tangent` | la matriz tangente es singular | — |
| `line_search` | falló la búsqueda lineal | — |
| `regularized` | falló también el camino regularizado | — |

Junto al factor se avisa de cuatro cosas (regla 12), en la ventana del cálculo, en el informe y en la API:

- **`by_the_cap`**: la prueba que cierra el intervalo agotó las iteraciones. Griffiths y Lane (1999, pág. 390)
  definen la rotura así, con un tope que pone el usuario (el suyo, 1000), y la acompañan de un aumento brusco de
  los desplazamientos: el tope decide. El factor puede ser el del tope y no el del terreno. En la banda flexible
  del test, con 6 iteraciones F = 1,297 y con 50, F = 1,3125.
- **`local`**: todas las pruebas que no convergen, dos como mínimo, se paran en un punto del mismo elemento. Puede
  ser un fallo local y no un mecanismo. Ninguna de las fuentes leídas da un criterio para separarlos, así que el
  programa dice el sitio y no juzga.
- **`material_changes`**: la fase del SSR cambia la ley de algún elemento. Las pruebas parten del final de la fase
  anterior, y el factor mide también ese cambio.
- **`fixed_surface`** (spec 042, D3): una restricción sujeta algún tramo de la superficie del terreno en la fase del
  SSR. El factor es el de un terreno que ahí no se puede mover. Se dice qué tramos y en qué componente. En el talud de
  Griffiths y Lane (1999) con el contorno entero fijo, el factor sale mayor que con los laterales y la base.

Tampoco se juzga si el residuo bajaba o no cuando se agotaron las iteraciones: de Souza Neto et al. (2008, §5.4)
hablan de iteraciones «diverging» sin dar un umbral, y en Crisfield (1991, cap. 9) no se ha encontrado ninguno.

## Las identidades (spec 009, T6)

`tests/test_ssr_identities_v0026.py`, en un talud grueso con el peso desde cero y en la zapata del
caso 008:
- escala;
- semejanza;
- Mohr-Coulomb asociado = Drucker-Prager con el ajuste de deformación plana;
- el peso en 1 o 20 escalones;
- los materiales no marcados o elásticos, y las áreas, fuera y dentro del mecanismo;
- Rust = la referencia;
- cada prueba desde el estado guardado.

Lo medido y el coste de un SSR, en `docs/changelog/CHANGELOG_v0.0.26.md`.

## Los procesos y la memoria (spec 009, parte D; v0.0.30)

`run` reparte las pruebas en un conjunto de procesos de `ogr_core.processes` (`_Pool`). Las pruebas
son las mismas con cualquier número de procesos (D18), así que nada de lo que sigue cambia un
número, solo el tiempo:

- **Tantos procesos como quepan.** Cada prueba dice el pico de memoria de su proceso
  (`TrialRun.memory`, `peak_memory`). Tras cada tanda, el conjunto se recorta, si hace falta, a los
  procesos que caben en la memoria libre de antes de abrirlo, con el mayor pico visto y la reserva
  del 20 % del núcleo (`workers_for_memory`). Nunca crece, y sin memoria libre conocida no se
  recorta.
- **Un conjunto roto no acaba el cálculo.** Si un proceso muere (`BrokenProcessPool`), la tanda se
  calcula otra vez con la mitad de procesos, hasta uno.
- **Un hilo de BLAS por proceso** (`BLAS_THREADS`): las tres variables a 1 en el entorno mientras
  vive el conjunto, que sus procesos heredan al arrancar. Con los hilos por defecto, cada proceso
  reservaba un búfer por hilo de la máquina: 2.39 GiB de pico en el caso 017 fino frente a 0.92 GiB
  con uno.
- `Reduction` dice con cuántos procesos terminó, cuántos se pidieron, cuántas veces se recortó o se
  rompió y el mayor pico.

### Los estudios con guiones (v0.0.81)

Lo de arriba vale para **un** cálculo. Un guion que lanza varios a la vez tiene dos límites, medidos
en la spec 020:

- **La memoria, entre estudios, no la reparte nadie.** Cada cálculo mira la memoria libre de antes de
  abrir su conjunto y no sabe de los demás. Con varios estudios a la vez, la factorización LU de
  `faer` de una malla de 25 787 T6 (el 053 b con H/20) se quedó sin memoria. Las mallas de ese tamaño,
  de una en una.
- **El conjunto de procesos necesita un archivo.** En Windows cada proceso nuevo vuelve a importar el
  módulo principal, y un guion que llega por la entrada estándar (`python - <<…`) no se puede volver
  a importar: el cálculo se queda parado. El estudio va en un archivo `.py`, con lo que lanza detrás
  de `if __name__ == "__main__":`.

## Los casos (spec 009, parte D)

Los seis casos del SSR se miden en el banco (`validacion/banco.py`, `run_ssr_case`) con el modelo de
su archivo, traducido como en el programa. Se compara el intervalo final entero con la tolerancia,
la razón (`found`) y, en el 016, la identidad F·q. Las mallas salen de sus estudios con dos
familias. En las zapatas (016 y 017) es la más gruesa que cumple, h = 0.5 m, donde F ya es estable.
En los taludes es la más fina de A, H/20 (decisión de la propietaria del 2026-12-06): F todavía
bajaba al refinar, y la malla gruesa acercaba F a las referencias de equilibrio límite. Lo medido y
las tablas, en `docs/changelog/CHANGELOG_v0.0.30.md`.

**Con ψ < φ el SSR no daba un factor (D7, medido en la T21).** En el caso 019, con ψ = 0 y no ψ = φ,
la búsqueda daba [0.979, 0.980] con H/20 y [0.961, 0.963] con H/40, frente a 1.35 de Griffiths y
Lane con ψ = 0. El talud de Tschuchnigg (Sysala et al. 2021, §8.2) daba 1.58, 1.50 y 1.14 con h =
2, 1 y 0.5 m, frente a 1.27–1.35 «sin determinar» en su tabla 1. Las pruebas dejaban de converger
sin estar en colapso, y el número dependía de la malla.

**Desde la v0.0.39, una prueba que no converge con ψ < φ se intenta otra vez por el camino
regularizado** (spec 011, D21; `convergencia.md`, «El camino regularizado»), con los ajustes de su
fase. La proyección de cada prueba sigue sin viscosidad. Una prueba que converge por el camino
normal es la misma bit a bit, así que el factor no baja; y ninguna converge por encima del factor
asociado de la misma malla (Radenkovic; Yu 2006, §4.5.5). Medido (`CHANGELOG_v0.0.39.md`):

| Modelo, ψ = 0 | Antes | Con el camino | Asociado, misma malla |
|---|---|---|---|
| 019, H/20 (4500 T6) | [0.979, 0.980] | **[1.359, 1.361]**, +0.69 % frente a 1.35 | [1.391, 1.393] |
| 019, H/40 (17 867 T6) | [0.961, 0.963] | **[1.350, 1.352]**, −0.03 % frente a 1.35 | sin medir |
| Tschuchnigg, h = 2 m | [1.576, 1.578] | [1.576, 1.578] | [1.664, 1.666] |
| Tschuchnigg, h = 1 m | [1.500, 1.502] | [1.500, 1.502] | [1.584, 1.586] |
| Tschuchnigg, h = 0.5 m | [1.137, 1.139] | [1.246, 1.248] | [1.553, 1.555] |

En el 019 el camino da el factor de Griffiths y Lane. En el talud de Tschuchnigg (φ = 45°, c = 6
kPa) el camino se para donde un punto pide el retorno al vértice con viscosidad, o a más superficies
que sin ella, que no tienen fuente (spec 011, D16): el factor sigue dependiendo de la malla. Por eso
el aviso junto al factor (`fem.deciding.ssr_dilatancy`) sigue, el resultado dice cuántas pruebas
fueron por el camino y cuáles, y los casos de validación siguen asociados.

**Cuesta**: cada prueba que no converge agota sus 1000 incrementos de relajación antes de darse por
fallida. La búsqueda del 019 con ψ = 0 tarda 22 veces más con H/20 (915 s) y 24 con H/40 (2 h 20
min), con 16 procesos.
