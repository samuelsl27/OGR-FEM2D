# OGR FEM2D v0.0.16

**Fase 2, primera parte: el motor y STR-05** (spec 007, parte A). La tolerancia, el criterio de
colapso y los escalones del cálculo elastoplástico, fijados con la zapata de Prandtl (caso 008) y el
caso 002. Este archivo cuenta lo que fue entrando, tarea a tarea.

## La spec, el plan y las tareas (2026-11-28)

Revisados contra el código, el núcleo `v0.2.13`, las fuentes y la ficha STR-05, y aprobados con
D1–D14 (`spec/completed/007-convergencia-y-colapso/`, commit `ee437eb`). Lo que se encontró al
revisarla:

- **No hay regla con fuente para el número ni el reparto de los escalones** con carga impuesta: de
  Souza Neto et al. (2008), §5.4.1, dan los factores de carga como dato, y su regla de tamaño
  automático (ec. 5.3) es de la longitud de arco. La regla del programa de referencia (T05) y su
  reparto geométrico de razón 0.7 (P13) no tienen fuente. El número por defecto sale de un estudio
  (D3).
- **Ninguna fuente da una tolerancia por defecto** (de Souza Neto, Zienkiewicz y Taylor; Clausen
  2007, «usually around 1e-3»). Sale de un estudio escrito antes de medir (D1).
- **La carga de colapso con carga impuesta sí tiene definición con fuente** (de Souza Neto, §7.5.3):
  aquella por encima de la cual las iteraciones no convergen con un incremento suficientemente
  pequeño. Es el criterio de D2.
- **La búsqueda lineal global no está en las fuentes disponibles**: de Souza Neto remite a Crisfield
  (1991), que no está. Pedido a la propietaria, con Hill (1950) o Prandtl (1921) y Sloan y Randolph
  (1982).
- El Mohr-Coulomb del modelo sigue en la 008 (004, D9): STR-05 es un caso del motor, el 008.

## T1 — Tresca en un punto de Gauss (2026-11-28)

`tests/test_tresca_point_v0016.py` (RF-12, D14; regla 8). El Mohr-Coulomb del motor con φ = ψ = 0,
con el material del caso 008 (E = 250 MPa, ν = 0.2, c = 0.1 MPa), frente al retorno de Tresca de
de Souza Neto et al. (2008), §8.1.1, boxes 8.1–8.3 (págs. 275–278), escrito aparte en el test con
σ_y = 2c y sin endurecimiento (los Newton de las boxes 8.2 y 8.3 terminan en un paso: forma cerrada).
Sus tensiones principales salen de `numpy.linalg.eigh` del tensor 3 × 3, no del código probado.

- **Coinciden** en una nube de 4000 estados que cubre las cuatro regiones: la tensión a 1e-12 MPa,
  la región y los dos multiplicadores. Lo que dice la Remark 8.2 (pág. 300) se cumple.
- **Con φ = 0 el vértice no se pide nunca**, en 40 000 estados con incrementos diez veces mayores. El
  código rechaza el vértice con φ = 0 (lo que hace SUMC, pág. 313); Tresca no lo tiene, así que el
  Mohr-Coulomb de ahora sirve para el caso 008 sin cambios.
- **Corte simple en deformación plana** desde tensión nula: τxy = Gγ hasta τxy = c y después c, a
  1e-12, con σxx = σyy = σzz = 0.
- **La tangente consistente** es la derivada de la actualización en el plano y en las dos aristas
  (diferencias centrales, 1e-5 E).
- **Rust** da lo mismo que la referencia en la misma nube: 1e-10 en tensiones y tangentes.

Mutaciones (`{etiqueta: (archivo, texto, sustituto)}`, todas en
`ogr_fem2d/engine/reference/mohr_coulomb.py`), 9 cazadas y 1 equivalente:

| Etiqueta | Cambio | Resultado |
|---|---|---|
| `edge_choice` | la arista derecha con `< 0.0` | cazada |
| `plane_multiplier` | `dg = 0.5 * phi_trial / a` | cazada |
| `elastic_tolerance` | elástico hasta `1e-3 * scale` | cazada |
| `principal_angle` | `atan2(t_xy, …)` sin el 2 | cazada |
| `assembly_shear` | `(hi - lo) * s * s` | cazada |
| `edge_order_check` | el retorno al plano siempre válido | cazada |
| `tangent_plane` | `0.9 * d1[i] * ga[j] / a` | cazada |
| `tangent_left_edge` | el gradiente de la arista izquierda sin su tercera componente | cazada |
| `tangent_right_edge` | el de la derecha sin la segunda | cazada |
| `tangent_edge` | `-(1.0 + sf)` por `-(1.0 - sf)` | **equivalente** con φ = 0 (sen φ = 0); por eso las dos anteriores |

Las mutaciones de `rust/` no se hacen: piden recompilar, y la identidad con la referencia ya las
cubre (spec 001, T12).

**Hallazgo, sin tocar** (regla 6): en la primera vuelta de la suite con esta tarea fallaron dos tests
de Cancelar de la ventana de cálculo (`test_gui_compute_v0015.py`, `TestCancel` y
`TestCancelAnsweredLate`): esperan la parada entre fases, y la ventana dijo «parado durante una
fase», es decir, el proceso hijo no llegó al final de la primera fase dentro del plazo de 5 s de
D9 (spec 006) y se mató. Solos, y en la vuelta siguiente de la suite entera (862 de 862), pasan. Es
un test que depende del tiempo con el equipo cargado; nada de esta tarea toca ese camino. Queda
anotado por si vuelve; la cancelación entre iteraciones de la T3 (D10) le quita la dependencia del
plazo.

## T2 — El diagnóstico de la robustez (2026-11-28)

`spec/completed/007-convergencia-y-colapso/comprobaciones/diagnostico_robustez.py` (D5, 1; regla 6).
Mira el motor desde fuera, sin cambiar código: una variante que envuelve la de Rust y anota cada
actualización (las regiones de los puntos, el tamaño de la corrección, el punto que se rechaza y
su tensión de prueba). Los incrementos y la historia de una fase que falla se leen de las variables
de `solve_stage` en la traza. Los dos problemas que la spec 001 dejó sin converger, con ψ = 0°,
tolerancia 1e-10 y 25 iteraciones: el caso 002 con 16 × 64 (b = 100 m) y el anillo de 21 m con
16 × 48.

**Factor de carga alcanzado** (la excavación va de 0 a 1), con 5, 10, 20 y 40 escalones y 0, 4, 8 y
16 particiones. **Ninguna de las 32 combinaciones converge**:

| | 0 part. | 4 | 8 | 16 |
|---|---|---|---|---|
| 002, 5 escalones | 0.800 | 0.850 | 0.860 | 0.894 |
| 002, 10 | 0.800 | 0.856 | 0.860 | 0.895 |
| 002, 20 | 0.850 | 0.859 | 0.875 | 0.895 |
| 002, 40 | 0.850 | 0.859 | 0.860 | 0.891 |
| anillo, 5 | 0.800 | 0.950 | 0.959 | 0.961 |
| anillo, 10 | 0.900 | 0.956 | 0.960 | 0.961 |
| anillo, 20 | 0.950 | 0.959 | 0.960 | 0.960 |
| anillo, 40 | 0.950 | 0.959 | 0.961 | 0.961 |

Lo encontrado:

- **Es una barrera de nivel de carga, no de tamaño de incremento.** El 002 se para hacia 0.86–0.90 y
  el anillo hacia 0.96, sea cual sea el reparto. Con 40 escalones y 16 particiones, el último
  incremento del anillo que falla va de 0.961249 a 0.961255: 6e-6 de la fase. **La partición (D5, 2)
  no basta**, y tampoco más escalones (lo que dice Clausen 2007, apéndice B).
- **El mecanismo**: Newton no reduce el residuo, lo hace oscilar. En cada iteración, entre 30 y 170
  puntos cambian de región (plano, arista, elástico). Con una corrección a veces enorme: el residuo
  baja a 1e-3 o 1e-5 y en la iteración siguiente la corrección de desplazamiento llega a 0.02–0.65 m,
  frente a los 8 mm de la pared en la solución. Es la firma de una tangente casi singular. Un punto
  de la pared del hueco, siempre en los primeros elementos junto al eje x (a 0°–14°), recibe entonces
  una tensión de prueba de 10³ a 10⁴ MPa y pide el vértice, que con ψ = 0 no existe. Así terminan la
  mayoría de los incrementos que fallan. Los demás agotan las 25 iteraciones oscilando.
- **Es de ψ = 0.** Con ψ = 5° los dos convergen con 5 escalones y sin ninguna partición. Con ψ = 1° el
  anillo converge y el 002 da con una **tangente exactamente singular**: los puntos que llegan al
  vértice tienen D^ep = 0 (de Souza Neto et al., Remark 8.3; Clausen 2007, cap. 8, págs. 94–96: «a
  breakdown due to a singular global stiffness matrix»).
- **Anomalía del motor, sin corregir** (regla 6): esa factorización singular **se escapa** de
  `solve_stage` como el `RuntimeError` de SuperLU («Factor is exactly singular»). No se parte el
  incremento, y `calculate` no lo trata como una fase que falla sino como un error del programa (no
  está en `STAGE_FAILURES`). De Souza Neto et al. (2008), fig. 5.2, cuentan el pivote nulo entre los
  fallos que llevan a partir el incremento. Se propone tratarlo así en la T3: partir el incremento y,
  agotadas las particiones, una no convergencia con su motivo. Pendiente del OK de la propietaria.

**Consecuencia para la T9 (RF-8)**: con la estrategia de D5 (2), los dos casos no van a converger. Lo
que corrige una corrección desmesurada es acotarla, que es lo que hace una búsqueda lineal, y su
fuente (Crisfield 1991) no está. Se propone a la propietaria dejar RF-8 como hallazgo con este
diagnóstico, y la búsqueda lineal para cuando esté la fuente (D5, 3). No afecta a STR-05: con φ = 0
no hay vértice (T1).

**Decisiones de la propietaria al cerrar la T2** (2026-11-28):

- La anomalía de la tangente singular se corrige en la T3: cuenta como incremento que falla.
- **Crisfield (1991) conseguido**. Con él, la búsqueda lineal de su §9.2 entra en la T9, medida A/B.
- **D3 modificada**: Crisfield, ec. (9.40), da una regla con fuente para el tamaño automático del
  incremento con carga impuesta, Δλ_n = Δλ_o (I_d / I_o)^(1/2). La premisa de D3 («no hay regla con
  fuente») era falsa. Se programan los dos modos, iguales y automáticos (T4), y el estudio de la T7
  elige cuál va por defecto.
- Crisfield, §9.5.4, respalda D1: el criterio de desplazamiento no basta solo, y los de energía
  «should be used with great caution». Su §2.4 da β típica entre 0.001 y 0.01 para estructuras; aquí
  el valor sigue saliendo del estudio.

## T3 — El bucle de la fase: progreso, parada, incrementos, colapso y tangente singular (2026-11-28)

`engine/reference/solver.py`, `engine/analysis.py`, `results/calculate.py`; `tests/test_stage_loop_v0016.py`
(RF-3, RF-4, RF-7, RF-10; D2, D10, D12). Ningún número cambia: el caso 002 (ψ = 0° con 8 × 32 y
ψ = 30° con 16 × 64), el anillo grueso con particiones (referencia y Rust) y el de 16 × 48 dan lo
mismo, bit a bit, con el `solver.py` de `bee6617` y con el nuevo (comprobado con una copia temporal
del anterior, ya borrada).

- **El progreso por iteración** (D10): `solve_stage(…, progress=, should_stop=)`. `progress` oye
  cada iteración (`Iteration`: el incremento con sus factores, la iteración, el residuo relativo y las
  particiones hechas), en el orden de la historia. `should_stop` se pregunta antes de cada
  corrección y para la fase con `Cancelled`. `analysis.stages` y `analysis.run` los pasan, con el
  índice de la fase.
- **Los incrementos** (D2): cada uno probado es un `Increment` (factores, estado `converged`,
  `floor` o `cut`, motivo de la partición, correcciones hechas). Hasta ahora eran (inicio, fin,
  texto). `StageOutcome.increments` los lleva, **fuera de la comparación** de `StageOutcome` hasta
  que el `.h5` los guarde (T13): siete tests comparan una fase leída del archivo con la del motor, y
  fallaron en la primera vuelta de la suite por eso. `test_solver_v001` se adaptó al formato nuevo, con
  las mismas comprobaciones.
- **El factor alcanzado** (D2, de Souza Neto et al. 2008, §7.5.3): agotadas las particiones, el error
  que sale de la fase lleva `reached` (el factor convergido hasta entonces) y `smallest` (el
  incremento más pequeño probado). En el anillo de 16 × 48 con ψ = 0°, 5 escalones y 4 particiones:
  0.95 y 0.2/2⁴, lo que dio el diagnóstico de la T2.
- **El suelo de redondeo, marcado** (D12): el incremento que converge por `NO_LOAD` y no por la
  tolerancia queda `floor`. Con la carga de 1e-9 de las fuerzas en juego de la v0.0.2 es `floor`, y
  con una carga normal, `converged`.
- **La tangente singular** (la anomalía de la T2, corregida con el OK de la propietaria): un `splu`
  singular en una corrección es ahora `SingularTangentError`. Se parte el incremento como los demás
  fallos (`INCREMENT_FAILURES`; de Souza Neto et al., fig. 5.2) y `calculate` lo escribe como una
  fase que falla (`incomplete`), no como un error del programa. El caso 002 con 16 × 64 y ψ = 1°:
  sin particiones falla en 0.8 con su motivo; con 4, llega a 0.9 y vuelve a dar con una tangente
  singular. La factorización elástica del principio no cambia: una matriz elástica singular es un
  mecanismo del modelo, que `analysis` busca antes de resolver.

Mutaciones (`tests/test_stage_loop_v0016.py`), 13 de 13 cazadas:

| Etiqueta | Cambio |
|---|---|
| `progress_skipped` | sin avisar la iteración 0 |
| `progress_cuts` | las particiones siempre 0 en el aviso |
| `stop_late` | no preguntar antes de la primera corrección |
| `stop_ignored_stage` | `analysis` no pasa `should_stop` |
| `reached_wrong` | `reached` es el factor buscado, no el alcanzado |
| `smallest_wrong` | `smallest` es el mayor |
| `floor_never`, `floor_always` | la marca del suelo, nunca o siempre |
| `singular_not_caught` | cualquier `RuntimeError` del factorizador es una tangente singular |
| `singular_not_cut` | la tangente singular no parte el incremento |
| `calculate_not_stage` | `calculate` no la trata como fase que falla |
| `iterations_count` | una corrección de más en el incremento |
| `increments_lost` | `StageOutcome` sin los incrementos |

## T4 — Los tres modos de los escalones (2026-11-28)

`engine/reference/solver.py`, `engine/model.py`, `engine/analysis.py`; `tests/test_steps_v0016.py`
(RF-5, RF-6; D3 modificada). Además de `steps` escalones iguales, una fase admite:

- **`factors`**, la lista de factores de carga del final de cada incremento: creciente, en (0, 1] y
  terminada en 1 (de Souza Neto et al. 2008, §5.4.1: los factores son un dato);
- **`automatic`**, el tamaño automático de **Crisfield (1991), §9.5, ec. (9.40)**, leída sobre la
  página (pág. 287): Δλ_n = Δλ_o (I_d / I_o)^n, con Δλ_o el incremento anterior, I_o sus
  iteraciones, I_d las deseadas («I_d ≃ 3», no «≥ 3», como se había escrito en la spec y se corrigió)
  y n = 1/2 (Ramm, adoptado por el autor). El usuario da el primer incremento, un máximo y, si
  quiere, un mínimo. El mínimo acota lo que propone la regla, nunca una partición («too high a
  minimum increment size can interfere with the increment-cutting procedure»). El último incremento
  acaba en 1.

En los tres, un incremento que falla se parte como antes, y la fase sigue hasta el objetivo que
tenía. Solo cuando no queda objetivo propone el tamaño automático el siguiente. Con `factors` o
`automatic`, el `steps` del resultado es el número de incrementos que convergieron (regla 12). El
modelo del motor valida los dos y dice por qué rechaza uno.

En la excavación del anillo con Mohr-Coulomb (12 × 4), cada ajuste mueve el desplazamiento entre
1e-5 y 4e-4 m (u_r(a) ≈ 8 mm). La lista de factores y el automático por defecto de los tests dan lo
mismo a 1e-15 en ese caso, porque los dos acaban con un solo incremento plástico desde un estado
elástico: por eso la lista se compara con cuatro escalones iguales.

Mutaciones (`tests/test_steps_v0016.py`), 15. En la primera pasada sobrevivieron 3 y los tests se
reforzaron: los escalones contados sin las particiones (hacía falta un caso con particiones), una
lista con dos factores iguales y que `analysis` pase la lista (se miran los incrementos). Ahora las
15, cazadas:

| Etiqueta | Cambio |
|---|---|
| `exponent_one` | n = 1 en lugar de 1/2 |
| `no_largest`, `no_smallest` | sin el máximo o sin el mínimo |
| `auto_size_from_cut` | el tamaño anterior mal tomado tras el primero |
| `auto_not_to_one` | el último incremento puede pasar de 1 |
| `first_ignored` | el primero es el máximo |
| `factors_ignored` | la lista se convierte en escalones iguales |
| `steps_reported` | los escalones cuentan también las particiones |
| `check_increasing`, `check_last` | factores iguales admitidos; el último puede no ser 1 |
| `analysis_drops_factors` | `analysis` no pasa la lista |
| `validate_skips` | el modelo no valida la lista |

## T5 — El caso 008 escrito antes de medir, y dos hallazgos al resolverlo (2026-11-28)

El caso (`caso.md`, `esperado.json`) va en su commit, `c35a218`, antes de ninguna medida, con el
dominio y la malla a `null` y los protocolos de los estudios. `tests/_footing.py` construye las dos
variantes. En la primera resolución (el test de identidad referencia–Rust, con la malla más gruesa
del estudio: W = D = 30 m, h0 = 0.5 m) salieron dos cosas, que se reportan antes de tocar nada
(regla 6):

- **Anomalía del Mohr-Coulomb, en Python y en Rust: un retorno a la arista válido se rechaza por
  redondeo.** Una iteración lejos del equilibrio da en un punto una tensión de prueba de 1.9e4 MPa
  (σ₁ = 19 491, σ₃ = −19 486). El retorno a la arista derecha es válido: σ = (2.159, 1.959, 1.959).
  Pero sale con σ₂ − σ₃ = −3.3e-12 por la cancelación, y `_in_order` mide la tolerancia
  (`TOLERANCE` = 1e-12) contra las tensiones **devueltas**, del orden de 2 MPa, no contra las de
  prueba. Lo rechaza, pasa al vértice, y con φ = 0 (o ψ = 0) el vértice se rechaza. Con 1e-10 el
  mismo retorno se acepta. **Esto corrige lo que dijo la T1** («con φ = 0 el vértice no se pide
  nunca»): no se pide en estados razonables, pero sí en estados de prueba diez mil veces mayores que
  c, que la nube de la T1 no tenía. **Puede explicar parte del diagnóstico de la T2**: allí los puntos
  rechazados tenían tensiones de prueba de 10³ a 10⁴ MPa. La comprobación de fluencia del mismo
  retorno sí escala con la tensión de prueba (`scale` en `return_principal`).
- **Newton se rompe en la primera fase de la zapata rígida**, con los ajustes de los estudios (5
  escalones, tolerancia 1e-10, 8 particiones): no pasa del 9.4 % del asiento elástico δ_e, y la
  corrección de desplazamiento llega a 43 m. Es la misma firma que en la T2: una tangente casi
  singular que produce correcciones desmesuradas. Hipótesis, sin comprobar: en Tresca perfecto, un
  punto que retorna a una arista no tiene rigidez desviadora en el plano, y los elementos con todos
  sus puntos así dejan modos sin rigidez.

**Decisiones de la propietaria** (2026-11-28): corregir la anomalía en Python y en Rust, en una rama
corta (`dev/mc-tolerancia-orden`, porque toca `rust/`); después, extender el diagnóstico a STR-05 y
adelantar la búsqueda lineal (T9) antes de los estudios T6–T8.

### La corrección de la tolerancia del orden (rama `dev/mc-tolerancia-orden`)

`_in_order` (`mohr_coulomb.py`), `in_order` (`rust/src/mohr_coulomb.rs`) y el de la variante NumPy
(`poc/vectorized.py`) miden ahora la tolerancia contra la escala de la tensión de prueba (la misma
`scale` de la comprobación de fluencia), o contra la devuelta si es mayor. Lo que se comprobó:

- el estado de 1.9e4 MPa del caso 008 va a la arista derecha, con σ₂ = σ₃, σ₁ − σ₃ = 2c y la presión
  media de la prueba; una nube de 20 000 estados con incrementos de deformación de hasta 100
  (desviadores de hasta 1e4 MPa frente a c = 0.1 MPa) no pide nunca el vértice, y Rust da lo mismo
  que la referencia. Con el `mohr_coulomb.py` anterior, los dos tests fallan;
- **ningún número de los casos cambia**: el 002 con ψ = 0° y 8 × 32 y los anillos de 12 × 4 (ψ = 30°)
  y de 24 × 8 (ψ = 0°), bit a bit con la comprobación anterior puesta en su sitio por un momento;
- **el diagnóstico de la T2 no cambia**: en el 002 y en el anillo con ψ = 0 el vértice se pide de
  verdad (con φ = 30° existe y está en tracción). La corrección no los arregla;
- **en STR-05 el fallo cambia de forma**: el punto ya no se rechaza. Newton sigue hasta la iteración
  13 del mismo incremento (factor 0.094 del asiento elástico) y allí encuentra una **tangente
  singular**, que se parte como cualquier fallo (T3). Apoya la hipótesis de arriba: puntos en arista
  sin rigidez desviadora.

Las mutaciones de `rust/` no se hacen (piden recompilar); la identidad con la referencia en la nube
de estados enormes las cubre.

### La CI de la rama (run 46155954731): dos fallos de la T3, corregidos

Lanzada a mano sobre `dev/mc-tolerancia-orden` (`workflow_dispatch`). Los trabajos de construcción y
de congelado, en verde. Fallaron 5 de 9 de test, todos en `test_stage_loop_v0016` (T3), el caso 002
con 16 × 64 y ψ = 1°:

- **Linux 3.13 y Windows 3.11**: SuperLU no dijo «Factor is exactly singular» (lo de este equipo),
  sino «failed to factorize matrix at line 406/413 in dpanel_bmod.c». `factorise_tangent` solo
  reconocía el primer texto. Con la misma matriz, la referencia y Rust (que difieren en 1e-14) dan
  aquí un texto o el otro.
- **macOS, las tres versiones: segfault** dentro de `splu` (lo dijo `PYTHONFAULTHANDLER`; lo de la
  posición 677 era la salida retenida en el buffer). La matriz no tiene NaN ni infinitos, pero sí
  **819 filas exactamente nulas**: nudos cuyos puntos están todos en el vértice, con D^ep = 0
  (Remark 8.3). Con ellas SuperLU entra en su «abort» interno de `dpanel_bmod`, que en macOS revienta
  el proceso.

**Corrección** (`solver.factorise_tangent`): los grados de libertad sin ninguna rigidez se buscan
antes de factorizar, y la tangente no llega a SuperLU (`SingularTangentError`, «N degrees of freedom
with no stiffness»). Cualquier otro fallo de la factorización es un pivote nulo, con el texto de la
plataforma. La otra singularidad, la de la zapata (un mecanismo, sin filas nulas), la devuelve
SuperLU por su retorno normal. Un test nuevo la provoca, para que la CI diga si en macOS también es
segura. La mutación `singular_not_caught` de la T3 ya no aplica (no se mira el texto). Dos nuevas,
cazadas: `empty_rows_not_checked` (sobrevivía en este equipo, donde SuperLU también lanza; el test
exige ahora que el corte venga de la comprobación) y `superlu_error_escapes`.

## T5b — Por qué no converge la zapata (2026-11-28)

Malla gruesa del estudio (W = D = 30 m, h0 = 0.5 m, 532 T6), variante (a), asientos de 0.25 a 4 δ_e
(δ_e = 19.1 mm), tolerancia 1e-10, Rust.

- **Aquí sí es el tamaño del incremento**, al revés que en la T2. Con 80 escalones iguales por fase,
  las ocho fases convergen, con 5 a 8 iteraciones por incremento y P/((2 + π) c) = 0.250, 0.488,
  0.660, 0.740, 0.841, 0.906, 0.989 y 1.026 (en 4 δ_e; la meseta y el error de la malla son de la
  T6, no de aquí). Con 20 escalones, la fase de 3 δ_e no converge sin particiones. La primera fase
  (δ_e), con 5 escalones y 8 particiones, no pasaba del 9 % y con 50 y 16 converge.
- **Cómo falla un incremento grande**: el residuo baja a 2e-3 en dos iteraciones y se queda ahí
  oscilando (entre 1.5e-3 y 2.5e-3 hasta la iteración 25). Es la firma de puntos que cambian de
  región en cada iteración, la de la T8 de la spec 001. A veces, con particiones, el incremento
  acaba en una tangente exactamente singular: la de plasticidad perfecta tiene en una arista un
  valor propio nulo en el plano (medido en un punto: |λ|/E ≈ 1e-17 en las dos aristas de Tresca y
  en el plano y las aristas de Mohr-Coulomb con ψ = 0), y una zona plástica entera puede dejar la
  matriz global sin rigidez en algún modo.
- **Qué se sigue de esto**: la búsqueda lineal (T9) va contra la oscilación; el tamaño automático
  de Crisfield (T4) o más escalones, contra los incrementos grandes. Los dos entran en el estudio de
  valores por defecto de la T7. El primer intento del modo automático en la curva entera, (3, 0.05,
  0.25) con 16 particiones, pasó de 10 minutos y se paró (competía con la suite). Se mide de nuevo
  en la T7.
- El test de identidad del caso (`test_case008_prandtl_v0016`) usa fases pequeñas que convergen:
  dos rígidas hasta 0.2 δ_e (más allá de la primera plastificación, en el borde de la zapata) y una
  flexible a 0.7 (2 + π) c. Mutaciones del modelo, 7: zapata rugosa, borde derecho libre, carga más
  ancha que la faja, φ ≠ 0 y los signos de la presión y del asiento. Las 7, cazadas; los signos tras
  reforzar el test con δ_e > 0 y un asiento positivo.

**La segunda vuelta de la CI de la rama** (run 46158984216): Linux y Windows, en verde en el test
de la tangente sin filas nulas. En macOS ya no hay segfault, pero **SuperLU no detecta esa
singularidad**: factoriza, la corrección es basura (residuo 2.4e51) y el incremento no converge. La
fase falla igual, pero con otro error. El test exige ahora lo que vale en todas las plataformas
(un fallo del incremento, sin crash). Cuál de ellos sale depende de la plataforma: una matriz
singular puede no verse como tal, y es la no convergencia la que la para.

## T9 (adelantada) — La búsqueda lineal de Crisfield (2026-11-28)

`engine/reference/solver.py` (`LineSearch`, `search`, `LineSearchError`), `engine/model.py`,
`engine/analysis.py`; `tests/test_line_search_v0016.py` (RF-7, RF-8, D5). Crisfield (1991), §9.2,
págs. 254–265: la búsqueda «slack» sobre la dirección de Newton completo. Leídos el texto, la fig. 9.5
(el bucle LSLOOP, sobre la página), la subrutina SEARCH (págs. 259–261) y la LSLOOP de la pág. 293.

- **Lo que hace**: con s(η) = δp · g(η) y g = −r, si s₀ ≥ 0 la dirección va cuesta arriba y se
  abandona la búsqueda (η = 1). Si no, se acepta η cuando |s(η)/s₀| < β_ls. Si no se acepta, SEARCH
  interpola entre el η negativo más cercano al origen y el positivo anterior (al menos un 20 % del
  camino, no menos que η_min) o, sin negativos, extrapola (como mucho amp por el mayor η y nunca más
  de η_max). La búsqueda falla, «line-search trouble», si se agotan las búsquedas o se llega dos
  veces seguidas a la cota del paso. Entonces el incremento se parte, como en el libro con
  incrementos automáticos. Un punto que no se puede actualizar en un η de prueba hace fallar el
  incremento, como en η = 1: el libro no dice qué hacer ahí y no se inventa.
- **Los valores**, los de los ejemplos del libro (§9.9, págs. 316 y 322): β_ls = 0.8 («of the order
  of 0.8», pág. 256), amp = 5, η_max = 25, η_min = 0.01, 6 búsquedas (LSLOOP admite 8).
- **Una guarda propia**, anotada: con dos razones iguales no hay recta que extrapolar (el Fortran
  divide por cero) y se toma la cota.
- **Sin búsqueda, nada cambia**: el 002, los anillos y el anillo de 16 × 48 con particiones, bit a
  bit con el `solver.py` anterior. Con búsqueda, una fase elástica no busca nunca (la razón en η = 1
  es ~0).

**Lo que consigue**, con los valores del libro:

| Caso | Sin búsqueda | Con búsqueda |
|---|---|---|
| Anillo de 21 m, 16 × 48, ψ = 0° (T2) | no converge con ninguna de 32 combinaciones | **converge sin particiones** (10 búsquedas); u_r(a) a un **0.117 %** de la solución exacta del anillo finito, siguiendo la familia anidada (1.13 % con 24 × 8; spec 001: 70.7, 11.0) |
| Zapata del caso 008, malla gruesa, 5 escalones por fase y 8 particiones | no pasa de la primera fase | **las ocho fases hasta 4 δ_e** (355 iteraciones, 103 búsquedas, 6 s); 20 escalones sin particiones, también |
| Caso 002, 16 × 64, ψ = 0° (T2) | 0.86–0.90 | **sigue sin converger**: llega a 0.9 y la búsqueda alcanza dos veces la cota del paso |

El 002 de 16 × 64 queda como hallazgo de RF-8 (la T9 «en su sitio» lo cierra). El caso 002 sigue con
su malla de 8 × 32 para ψ = 0, que es la del caso.

Mutaciones, 13. En la primera pasada sobrevivieron 2: nadie probaba una dirección cuesta arriba (un
test nuevo, con una variante cuya tangente es la elástica cambiada de signo) y el motivo de la cota
alcanzada dos veces no se miraba. Para cazar la primera, las búsquedas se cuentan ahora también en los
incrementos partidos (regla 12). Las 13, cazadas: la prueba de aceptación sin valor absoluto, buscar
cuesta arriba, sin el 20 %, el negativo más lejano, sin amp, ignorar la cota dos veces, no contar
las búsquedas, no aplicar η, la búsqueda fallida sin partir, `analysis` y el modelo sin ella, y los
dos de la cuesta arriba y el recuento.

**La tercera vuelta de la CI de la rama** (run 46160455081, sobre `67081e4` con la T5b): **en verde en
Linux, Windows y macOS**, construcción, congelado y los nueve trabajos de test.

## T6 — Los estudios de dominio y de malla del caso 008 (2026-11-28)

`spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_zapata.py`; variante (a), zapata
rígida y lisa, asientos f·δ_e con f = 0.25 … 32, Rust. Con los ajustes de los estudios del
`esperado.json`, tras sus dos enmiendas.

**Las dos enmiendas de los ajustes de los estudios**, sin cambiar ningún criterio:

1. **La búsqueda lineal** (antes de medir): sin ella, esos ajustes no pasan de la primera fase (T5b,
   T9).
2. **20 escalones por fase en lugar de 5** (después de las primeras medidas, y por eso se anota
   aparte). Con 5 escalones, la malla gruesa llega a 32 δ_e, pero la de 0.25 no pasa de 8 δ_e, ni
   con 16 particiones (falla en 24 δ_e) ni con 40 iteraciones (en 16 δ_e). En las fases profundas,
   5 escalones son incrementos de hasta 1.6 δ_e. Con 20, la de 0.25 llega a 32 δ_e. Las tres mallas
   y los dos dominios se repitieron con 20 escalones.

**La familia de mallas** (W = D = 30 m, g = 1.5^(1/2^k)), P/((2 + π) c) en cada asiento:

| f (×δ_e) | h0 = 0.5 (532 T6) | h0 = 0.25 (1924 T6) | h0 = 0.125 (7696 T6) |
|---|---|---|---|
| 1 | 0.740 | 0.730 | 0.725 |
| 2 | 0.906 | 0.895 | 0.888 |
| 4 | 1.02599 | 1.01355 | 1.00659 |
| 8 | 1.02681 | 1.01383 | — |
| 16 | 1.02699 | 1.01388 | — |
| 24 | 1.02705 | 1.01390 | — |
| 32 | **1.02708** | **1.01390** | — |
| error de P_lim | +2.708 % | **+1.390 %** | — |
| meseta |P32 − P24|/P32 | 0.003 % | 0.000 % | — |

- **Malla del caso: h0 = 0.25 m, g = 1.5^(1/4)**, la primera que cumple el 2 % y la meseta. El error
  baja al refinar: a la mitad de un nivel al siguiente (2.71 → 1.39 %). Por encima de (2 + π) c,
  como debe dar un método en desplazamientos. De Souza Neto et al. dan menos del 1 % con 135 Q8.
- **Hallazgo de robustez (RF-8): la malla de 0.125 no llega al colapso**. Con 5 escalones falla en
  6 δ_e (NotConverged, residuo 2.6e-7 frente a 1e-10). Con 20, en 6 δ_e (2.4e-8). Con 40, en 4 δ_e,
  por la búsqueda lineal. Donde converge, el error sigue bajando: en 4 δ_e es 1.00659, frente a
  1.01355 y 1.02599. Queda para el cierre de la T9.

**El dominio** (h0 = 0.25 m): con W = D = 60 m (2904 T6), 20 escalones convergen hasta 16 δ_e
(1.01643) y fallan en 24 δ_e. Con 40 escalones llega a 32 δ_e: **P_lim = 1.01646**, un 0.25 % sobre
el de 30 m. Cambia menos de 0.005, así que **el caso usa 30 m** (el criterio dice P_lim, y por eso
se repitió con 40 escalones: en 16 δ_e la diferencia era la misma, 0.25 %).

El caso deja de estar pendiente. `test_validation_cases_v001` ya no lo tiene en `PENDING`: lee como
pendiente una malla con algún parámetro a `null`, porque las variantes del 008 no tienen malla
propia. `test_case008_prandtl_v0016` corre la variante (a) del caso: en 30 m y h0 = 0.25, con los
ajustes de los estudios, las 14 fases convergen, P sube en cada una, el error queda en (0, 2 %] y la
meseta en ≤ 0.5 %. Tarda unos 5 minutos. Otro test comprueba que `tests/_footing.STUDY` son los
ajustes del `esperado.json`.

## T7 (en curso) — El estudio de los valores por defecto (2026-11-28)

`spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_defectos.py` (parte `run`, una
corrida por proceso, y `compare`), con la malla del caso 008 que fijó la T6 (30 m, h0 = 0.25) y el
protocolo de su `esperado.json`. El resto de ajustes son los de los estudios (20 escalones, 8
particiones, 25 iteraciones, búsqueda lineal), también para el caso 002.

**Tolerancia.** (i): las fases de 0.4 a 0.95 de la variante (b) convergen y la de 1.05 no. (ii):
P_lim y u_r(a) del 002 a menos de 0.002 de los de 1e-10.

| Tolerancia | (a) | (b): fase 1.05, factor alcanzado | Δ P_lim | Δ u_r 002 ψ = 0 | Δ ψ = 30 | Iteraciones |
|---|---|---|---|---|---|---|
| 1e-3 | falla en 12 δ_e (búsqueda) | 0.540 | — | 9.5e-3 | 3.4e-5 | 1387 |
| 1e-4 | 14 fases, P_lim = 1.00114 | 0.539 | **1.26e-2** | 1.3e-6 | 1.5e-5 | 2612 |
| 1e-5 | 1.01386 | 0.539 | 4.6e-5 | 8.8e-7 | 1.4e-7 | 3291 |
| 1e-6 | 1.01390 | 0.539 | 6.5e-8 | 3.9e-8 | 4.2e-9 | 3526 |
| 1e-7 … 1e-9 | 1.01390 | 0.539 | < 1e-7 | < 4e-9 | < 5e-9 | — |
| 1e-10 (referencia) | 1.01390 | 0.539 | — | — | — | 4394 |

La mayor tolerancia que cumple es 1e-5, y **el valor por defecto sale 1e-7** (dividida por 100,
D1). El factor alcanzado en la fase de 1.05 es 0.539: la fase para en q ≈ 1.004 (2 + π) c, por
debajo del 1.0139 de la variante (a) en esa malla (lo trata la T8).

**Escalones** (tolerancia 1e-7). Criterio: los candidatos que convergen en (a), en las cuatro
primeras fases de (b) y en el 002, con P_lim y u_r(a) a menos de 0.005 de los de 40 iguales.

| Candidato | (a) | Δ P_lim | Δ u_r 002 ψ = 0 | Δ ψ = 30 | Iteraciones (a, b, 002) | Tiempo |
|---|---|---|---|---|---|---|
| 5 iguales | falla en 10 δ_e (NotConverged) | — | 6.6e-3 | 1.2e-3 | 872 | 111 s |
| 10 iguales | falla en 12 δ_e (búsqueda) | — | 7.6e-3 | 9.3e-4 | 1890 | 200 s |
| 20 iguales | 14 fases, 1.01390 | 1.4e-7 | **1.0e-2** | 3.3e-4 | 3690 (3220, 354, 116) | 333 s |
| 40 iguales (referencia) | 1.01390 | — | — | — | 6299 | 522 s |
| auto (3, 0.1, 0.5) | parado a los 35 min sin terminar | | | | | |
| auto (3, 0.05, 0.25) | parado a las 2 h 35 min sin terminar | | | | | |

**Hallazgo: ningún candidato cumple el protocolo.** El único que llega al colapso, 20 iguales, se
aparta un 1.0 % en u_r(a) del 002 con ψ = 0 (8 × 32), y el criterio pedía 0.5 %. La diferencia
frente a 40 no baja con los escalones (5: 0.66 %, 10: 0.76 %, 20: 1.0 %). u_r(a) varía a lo largo
del hueco (0.00820 a 0.00840 m, frente a 0.0083175 exacto) y todos los valores quedan dentro del 2 %
del caso. Los automáticos sin mínimo encogen el incremento en cada fase plástica (con I > I_d), y
por eso no acaban. No pueden tener menos iteraciones que 20 iguales. **Pendiente de decisión**: la
propietaria lo pasa a otra sesión. El código queda como está y los valores por defecto del motor no
cambian todavía (steps = 1, tolerancia 1e-8, 25 iteraciones, sin particiones, sin búsqueda).

Los números en bruto de las 12 corridas que terminaron (P, fases, u_r de cada nudo del hueco,
iteraciones), en `comprobaciones/estudio_defectos_t7.jsonl`. Se leen con `estudio_defectos.py
compare <archivo>`.

## T7 y RF-8 — El diagnóstico de los escalones y de la robustez (2026-11-29)

`spec/completed/007-convergencia-y-colapso/comprobaciones/diagnostico_escalones.py` (regla 6). Mira
el motor desde fuera, como el de la T2: no cambia código, casos, criterios ni valores por defecto.
Su salida, en `comprobaciones/diagnostico_escalones_t7.txt`. **Todo lo de abajo está pendiente de
decisión de la propietaria.**

### Por qué u_r(a) del 002 con ψ = 0 depende de los escalones

Caso 002, ψ = 0, malla 8 × 32, la excavación en n escalones iguales (tolerancia 1e-10; con 1e-7
cambia 3e-6 %). «Medida» es la del protocolo: la mayor diferencia de u_r en un nudo del hueco.

| Escalones | Media de u_r(a), error | Peor nudo, error | Medida frente a 40 | Medida frente a 320 | Puntos que descargan |
|---|---|---|---|---|---|
| 5 | −0.149 % | −1.10 % | 0.66 % | 0.70 % | 0 |
| 10 | −0.145 % | −1.20 % | 0.76 % | 0.55 % | 0 |
| 20 | −0.144 % | −1.45 % | 1.00 % | 0.26 % | 0 |
| 40 (la referencia del protocolo) | −0.113 % | +0.94 % | — | **0.92 %** | 9 |
| 80 | −0.048 % | +1.03 % | 0.47 % | 0.46 % | 19 |
| 160 | −0.023 % | −1.29 % | 0.85 % | 0.07 % | 21 |
| 320 | −0.020 % | −1.36 % | 0.92 % | — | 26 |
| 640, 1280, 2560 | +0.004, +0.005, +0.011 % | −1.32, −1.40, −1.36 % | 0.88–0.96 % | 0.07–0.09 % | 30–40 |

Lo encontrado:

- **No hay indicio de defecto.** La referencia en Python y Rust dan lo mismo (2e-17 m en u, 4e-13 MPa
  en las tensiones, con 5, 10 y 20 escalones). El retorno ya estaba probado contra su fuente (spec
  001 y T1), y cada incremento converge a 1e-10.
- **Cada incremento tiene una sola solución.** El último incremento de las corridas de 10, 20 y 40
  escalones, desde el mismo estado convergido, resuelto con Newton completo desde 48 iterados de
  partida (cero, los campos finales de las corridas con otros escalones, la solución con un 1 % de
  ruido): los que convergen (42, 44 y 32) van todos a la misma. La función constitutiva incremental
  no depende de la trayectoria dentro del incremento (de Souza Neto et al. 2008, ec. 4.60, pág. 95),
  así que dos soluciones serían dos raíces del mismo sistema. No las hay: **lo que cambia con los
  escalones es la trayectoria, no el solver**.
- **Lo que cambia es el reparto de u_r a lo largo del hueco, no su media.** La media va al valor
  exacto: −0.15 % con 5 escalones y −0.02 % con 320. El reparto (0.0082 a 0.0084 m, de −1.4 % a
  +1.1 %) es el error de esta malla, y lo tienen todas las dilatancias: con ψ = 5° el peor nudo está
  a −1.3 %, y con ψ = 30° en esta malla a −6.6 % (por eso su variante usa 16 × 64).
- **Con ψ = 0 ese reparto no se asienta al añadir escalones; con ψ ≥ 5° sí.** La medida de 20
  escalones frente a 320: 0.26 % (ψ = 0), 0.28 % (ψ = 2°), 0.07 % (ψ = 5°), 0.24 % (ψ = 30°). Pero con
  ψ = 30° baja a la mitad cada vez que se doblan los escalones (0.24, 0.13, 0.06, 0.02 %: el error de
  primer orden del Euler implícito), y con ψ = 0 va sin orden: 0.70, 0.55, 0.26, **0.92**, 0.46,
  0.07 %. Con 15, 25, 30, 50, 60 y 100 escalones da 0.33, 0.78, 0.73, 0.79, 0.16 y 0.38 %.
- **Lo que acompaña al desorden: puntos de la zona plástica que descargan en elástico.** En la
  solución exacta ningún punto descarga. Con ψ = 30° tampoco aquí (0 en todas las corridas). Con
  ψ = 5° descargan hasta 12 y con ψ = 2° hasta 15, y la medida se asienta igual. Con ψ = 0 descargan
  entre 9 y 40, a r = 1.11, 1.33 y 1.59 m, dentro de la zona plástica (R0 = 1.735 m), en unos
  sectores sí y en otros no, y cuáles depende de los escalones. Los estados finales de 20 y de 320
  escalones se distinguen por 6 puntos de 1536, plásticos en uno y elásticos en el otro. **No es el
  cambio de región del retorno**: los puntos en la arista σ_z = σ_θ son 56 en las corridas de 5 a
  320 escalones.
- **El último 5 % de la carga decide.** Con 19 escalones iguales hasta 0.95 y el resto en 2, 4, 8,
  16 y 32 partes, la medida frente a una sola parte es 0.12, 0.18, 0.22, 0.24, 0.25 % con ψ = 30°
  (se cierra por mitades, sin descargas) y 0.96, 0.37, 0.26, 0.25, 0.30 % con ψ = 0 (9 a 19
  descargas). Con ψ = 0, mover cada factor de carga de 20 escalones un 1 % de un escalón cambia el
  resultado un 0.95 % en 2 de 5 pruebas: aquellas en las que un incremento se parte (en la que se
  miró por dentro, el último, de 0.95 a 1). Con ψ = 2°, 5° y 30°, 0.003 % o menos.
- **La tangente lo anuncia.** Con ψ = 30° K_T es simétrica y definida positiva en todos los estados.
  Con ψ = 0 no es simétrica y su parte simétrica es indefinida desde el factor 0.75 (de 7 a 27
  valores propios negativos, hasta −76 veces el menor del elástico); con ψ = 5°, desde 0.85. No es
  singular (el valor singular menor baja de 0.98 a 0.47 del elástico), pero en el estado final de 20
  escalones con ψ = 0 tiene un valor propio de parte real negativa.
- **Lo dice la fuente.** Clausen (2007), apéndice B, §6.1, pág. 151 (PDF 165): «With the denser
  meshes the calculation with the non-associated material needs an increased number of load steps to
  avoid numerical instability. This problem is more outspoken with higher friction angles, if the
  dilation angle is kept as ψ = 0. This problem is related to the non-uniqueness of the solutions
  for a non-associated material and is therefore not related to the stress return in each Gauss
  point». Y en la pág. 82 (PDF 96), con Vermeer (1990): la carga de un material no asociado «is less
  certain because of the non-uniqueness of the solutions». De Souza Neto et al. (2008), §7.2.10,
  págs. 212–213: el retorno implícito es de primer orden y estable (Ortiz y Popov 1985, que
  incluyen el flujo no asociado), así que el integrador no es la causa. Sus mapas de isoerror del
  Mohr-Coulomb (§8.2.3, págs. 315–316) son solo del flujo asociado.

**Consecuencia para el protocolo.** El criterio de los escalones compara con 40 escalones iguales,
y esa referencia no está convergida en el 002 con ψ = 0: se aparta un 0.92 % del límite de
escalones finos (160 a 2560 coinciden entre sí al 0.1 %), más que los candidatos. Frente a ese
límite, 20 iguales queda a 0.26–0.31 %, 10 a 0.53–0.61 % y 5 a 0.68–0.77 %. Que 20 quede por debajo
de 0.5 % es en parte suerte (25 y 30 quedan a 0.78 y 0.73 %): **entre 5 y 100 escalones, este caso
se mueve hasta un 1 % sin orden, y no hay número de escalones que lo evite**. Todos los valores
quedan dentro del 2 % del caso (el peor, 1.45 %).

### Por qué el tamaño automático no termina

Variante (a) del caso 008, malla gruesa (30 m, h0 = 0.5 m), tolerancia 1e-7, 8 particiones,
búsqueda lineal:

| Escalones | Fases | Incrementos | Iteraciones | Tiempo |
|---|---|---|---|---|
| 20 iguales | 14 de 14 | 280 | 2550 | 29 s |
| ec. (9.40), (3, 0.1, 0.5), sin mínimo | 4 de 14 en 120 s | 1142 (3132 con la quinta fase a medias) | 3563 | parado |
| lo mismo con I_d = 6 | 13 de 14 en 120 s | 1269 | 7942 | parado |
| (3, 0.1, 0.5) con mínimo 0.05 | 14 de 14 | 263 | 2426 | 35 s |

- **No hay defecto en `solver.py`.** Los tamaños siguen la ec. (9.40) al pie de la letra: 0.1,
  0.0866 (tras 4 iteraciones), 0.0671 (tras 5), y así. `Automatic.next_size` y el bucle de `pending`
  hacen lo que dice Crisfield (1991), pág. 287.
- **La regla solo puede encoger.** Con I_d = 3, el incremento crece si el anterior tomó 2
  iteraciones o menos, se queda igual con 3 y encoge con 4 o más. Con Newton completo y tolerancia
  1e-7, un incremento plástico casi nunca baja de 3: de 3132 incrementos, 106 tomaron 2 iteraciones,
  2764 tomaron 3 y 261 tomaron 4 o más. El tamaño baja hasta 1.1e-5 de la fase (en la cuarta). La
  regla busca el tamaño con el que Newton converge en I_d iteraciones, y con esta tolerancia ese
  tamaño es de 1e-4 a 1e-5 de la fase.
- **En la meseta es peor**: un incremento de 0.05 toma allí de 12 a 17 iteraciones. Con I_d = 6, el
  tamaño encoge hasta que toma 6, y eso son de 115 a 448 incrementos por fase.
- **Le falta el mínimo**, que Crisfield deja a elección («a maximum and, possibly, a minimum
  increment size») y el protocolo excluyó («sin mínimo»). Con mínimo 0.05 termina, y es el mínimo el
  que manda: 19 incrementos por fase y casi las mismas iteraciones que 20 iguales.
- En la malla del caso, fuera del protocolo y solo como medida: (3, 0.1, 0.5) con mínimo 0.05 da
  P_lim = 1.013904 con 3544 iteraciones, frente a las 3690 de 20 iguales, y en el 002 con ψ = 0 se
  aparta un 0.57 % de 40 escalones. Tampoco cumple el 0.5 %.

### Los tres casos de RF-8

**Las dos zapatas no se rompen: agotan las iteraciones y las particiones en la meseta.** Con el
asiento impuesto más allá del colapso, en las fases que fallan los incrementos que convergen toman
de 14 a 25 iteraciones, y los demás pasan de 25. El residuo se queda entre 1e-3 y 1e-5 durante unas
15 iteraciones (la firma de la T5b) y después cae. Un incremento que no llega se parte, sus mitades convergen en 14 a 23 iteraciones, y
las particiones de la fase se acaban. La tangente en la meseta no es singular: en la malla gruesa,
su valor singular menor es el 2.4–3.8 % del elástico.

| Caso, 20 escalones | Ajustes | Resultado |
|---|---|---|
| 60 m, h0 = 0.25 | 1e-10, 8 particiones, 25 iteraciones | falla en 24 δ_e (llega a 0.45 de la fase) |
| | 1e-7, 8 particiones, 25 iteraciones | falla en 24 δ_e (0.50) |
| | 1e-7, 16 particiones | falla en 24 δ_e (0.95) |
| | 1e-7, 32 particiones | **converge**: P_lim = 1.016456 (17 y 16 particiones en las dos últimas fases) |
| | 1e-7, 8 particiones, **50 iteraciones** | **converge**: 1.016456 (8 y 7 particiones; 32 iteraciones como mucho) |
| 30 m, h0 = 0.125 | 1e-10, 8 particiones, 25 iteraciones | falla en 6 δ_e (residuo 2.4e-8 en la iteración 25) |
| | 1e-7, 8 particiones, 25 iteraciones | pasa 6 y 8 δ_e (1.006660, 1.006674), falla en 12 δ_e (0.50) |
| | 1e-7, 8 particiones, **50 iteraciones** | **converge**: P_lim = 1.006697 (8 y 7 particiones en las dos últimas fases; 40 iteraciones como mucho; 37 min) |

Con esa corrida, la familia de mallas del caso 008 queda completa: el error de P_lim es +2.71, +1.39
y **+0.67 %** con h0 = 0.5, 0.25 y 0.125, a la mitad en cada nivel, y la meseta de la fina es
0.0003 %. Las dos que convergen con 50 iteraciones gastan las 8 particiones en la fase de 24 δ_e:
pasan sin holgura.

El «residuo 2.4e-8 frente a 1e-10» de la T6 era eso: la iteración 22 ya estaba en 4.8e-8, y con
1e-7 ese incremento converge. **En la malla del caso el margen es nulo**: con 20 iguales y 1e-7, el
incremento que más tarda toma 25 iteraciones, justo el máximo (`estudio_defectos_t7.jsonl`,
`most`). El criterio de `iteraciones_max` se cumple, sin holgura.

**El 002 con 16 × 64 y ψ = 0 es otra cosa.** No converge con 1e-10, 1e-7 ni 1e-5 (se para entre
0.86 y 0.90 con 5, 20, 40 y 80 escalones). La barrera sube con la dilatancia: 0.90–0.91 con ψ = 1°,
0.95 con ψ = 2°. Con ψ = 5° converge con 5 y 20 escalones (peor nudo, −0.17 %) y **falla con 40**, en
0.98. Siguiendo el camino con escalones de 0.0125 y partiendo a mano, los estados convergidos tienen
una tangente sana (valor singular menor, 0.81–0.84 del elástico en 52 de 53; uno, en 0.8609, con
0.013): no se ve un punto límite. La casi singularidad aparece dentro de las iteraciones: en el
incremento de 0.85 a 0.8625, la iteración 3 tiene 292 puntos plásticos, residuo 8e-4 y una tangente
con valor singular **0.008** del elástico; la corrección siguiente manda un punto al vértice. Es el
mecanismo de la T2, medido. Partir no ayuda (con incrementos de 2e-5 de la fase sigue sin converger,
en 0.868), y la búsqueda lineal tampoco (llega dos veces a la cota del paso, T9).

**Lo que hay con fuente**, sin inventar:

- La búsqueda lineal (Crisfield 1991, §9.2): ya está, y no basta para el 002.
- La tangente consistente en aristas y vértice (de Souza Neto et al. 2008, §8.2.4, págs. 316–319):
  es la que hay, y la T1 la comprobó contra la derivada numérica. No ofrece otra.
- Clausen (2007), cap. 8, págs. 93–100 (PDF 107–114): añadir una rigidez pequeña en las direcciones
  singulares de la matriz constitutiva del vértice (ec. 8.8) y de las aristas (ec. 8.13). Cambia la
  matriz de la iteración, no el residuo ni la solución. Lo presenta para materiales **asociados** de
  fricción alta, con parámetros α y β que «seem to be problem dependent», y concluye que «requires
  further work before it is fully justified» (pág. 102). No se ha probado aquí.
- La longitud de arco (Crisfield 1991, cap. 9; de Souza Neto et al. 2008, §4.4): fuera por D5 (4).
  Lo medido no apunta a un punto límite.
- **Por conseguir**, las que cita Clausen para este problema: van Langen y Vermeer (1990),
  «Automatic step size correction for non-associated plasticity problems», *Int. J. Numer. Methods
  Eng.* 29, 579–598 (según Clausen, pág. 8, lo que hace eficiente un cálculo «even for a high degree
  of non-associativity»); de Borst (1988), «Bifurcations in finite-element models with a
  non-associated flow law», *Int. J. Numer. Anal. Methods Geomech.* 12(1), 99–116; Vermeer (1990),
  «The orientation of shear bands in biaxial tests», *Géotechnique* 40(2), 223–236.

### Lo que se propone (sin aplicar)

1. **Escalones por defecto: 20 iguales**, el único candidato que lleva la zapata al colapso. El
   1.0 % del 002 con ψ = 0 queda como hallazgo: el criterio no lo puede cumplir ningún candidato,
   porque su referencia no está convergida. Como alternativa, una enmienda razonada: en esa variante
   comparar la media de u_r(a) sobre el hueco (20 frente a 40 escalones: 0.03 %), que es lo que
   converge. El valor elegido es el mismo con las dos.
2. **El automático, no por defecto.** Sin mínimo no termina; con mínimo equivale a los escalones
   iguales de ese mínimo en las fases plásticas. Solo ahorraría en las fases elásticas, y probarlo
   como candidato pide una enmienda del protocolo.
3. **Iteraciones y particiones**: por el protocolo saldrían 25 y 4 (20 iguales no parte ningún
   incremento, así que el barrido de 4, 8 y 16 particiones daría lo mismo; no se ha corrido).
   Hallazgo: 25 está en el límite en el propio caso, y las dos zapatas de RF-8 convergen con 50 (y
   8 particiones). Subirlo a 50 es una enmienda, y la decide la propietaria.
4. **RF-8**: las dos zapatas convergen con tolerancia 1e-7, 50 iteraciones y 8 particiones; quedan
   explicadas. El 002 de 16 × 64 con ψ = 0, hallazgo aceptado si no se consigue van Langen y Vermeer
   (1990).

## T7 — Los valores por defecto del motor (2026-11-29)

**Decisiones de la propietaria** (2026-11-29), con el diagnóstico de arriba: **20 escalones
iguales**, con el 1.0 % del caso 002 con ψ = 0 como hallazgo; **50 iteraciones** en lugar de las 25
del criterio (enmienda); y el 002 de 16 × 64 con ψ = 0, **hallazgo aceptado** de RF-8.

`engine/model.py`, `Stage`:

| Ajuste | Antes | Ahora | De dónde |
|---|---|---|---|
| `tolerance` | 1e-8 | **1e-7** | el estudio: la mayor que cumple es 1e-5, dividida por 100 (D1) |
| `steps` | 1 | **20** iguales | el estudio y la decisión |
| `max_iterations` | 25 | **50** | la enmienda |
| `max_cuts` | 0 | **4** | el estudio: la menor del barrido |
| `line_search` | ninguna | la de Crisfield (1991), §9.2, con los valores de sus ejemplos | la de los ajustes de los estudios: sin ella la zapata no pasa de su primera fase |

`solver.solve_stage` no cambia: sus argumentos los da quien llama. Con la búsqueda lineal puesta por
defecto queda elegida la estrategia de RF-7 (la partición y la búsqueda).

**El barrido de particiones**, con los ajustes elegidos (1e-7, 20 iguales, 50 iteraciones): 4, 8 y
16 dan lo mismo por debajo de la carga límite, porque ningún incremento se parte (P_lim = 1.0139043,
3690 iteraciones, el 002 igual). La fase de 1.05 de la variante (b) no converge con ninguna, y llega
a 0.5375, 0.5393 y 0.5394 de la fase: q ≈ 1.0039 (2 + π) c, sea cual sea el presupuesto. Sale 4. Las
tres corridas, añadidas a `estudio_defectos_t7.jsonl` (`estudio_defectos.py run` admite ahora las
iteraciones máximas).

**El caso 008** (`esperado.json`, «valores_por_defecto»): cada ajuste lleva su `elegido` y de dónde
sale; los escalones, el hallazgo y la decisión; las iteraciones, la enmienda. **Ningún criterio
cambia** (comprobado campo a campo al escribirlo).

**Documentación**: `docs/motor/convergencia.md` (nuevo): el criterio, qué significa que una fase no
converja, los tres modos de los escalones, la búsqueda lineal, los valores por defecto con su
origen y lo que el estudio no pudo cerrar. `docs/motor/entrada.md`, al día.

**Los casos 001 a 007.** Los 001 a 004 dan sus ajustes y llaman a `solve_stage`, que no cambia: bit
a bit. Los 005 a 007 pasan por el modelo, que todavía no tiene ajustes propios y toma los del motor:
con 20 incrementos de una iteración su desplazamiento cambiaba 1.2e-13, 7.3e-13 y 2.6e-14 en
relativo (redondeo). Desde que un modelo elástico se traduce con un escalón (abajo), bit a bit.

**Tests** (`tests/test_solver_settings_v0016.py`, 9 nuevos):

- los valores por defecto de `Stage` son los `elegido` del `esperado.json` del caso 008, y una fase
  sin ajustes se resuelve con ellos;
- **cada ajuste mueve el número** (regla 7, RF-11), en la zapata rígida del caso 008 con la malla
  gruesa, llevada a 2 δ_e (P = 0.9057 (2 + π) c con los valores por defecto):

| Ajuste | Cambio | Lo que mueve |
|---|---|---|
| Tolerancia | 1e-2 | cada incremento se queda en su primera corrección: P = 0.9589, **+5.3 %** de (2 + π) c |
| | 1e-4 | −4.6e-4 |
| Escalones | 5 y 40 | −8.0e-4 y +2.0e-4 |
| Factores | (0.5, 1) | −1.0e-3 |
| Automático | (3, 0.1, 0.5, mínimo 0.05) | +7.5e-6 |
| Iteraciones | 3, sin particiones | no converge: se queda en 0 |
| Particiones | 0, 4 y 16 (con 3 iteraciones) | llega a 0, 0.025 y 0.0875 de la fase |
| Búsqueda lineal | sin ella | no converge (aquí, tangente singular en 0.025 de la fase) |

Tres tests fijaban el escalón único de antes y se pusieron al día: el del progreso de `calculate`
(ahora los 20 del motor) y dos del bucle de la fase, que cuentan con un solo incremento y ahora lo
piden (`steps=1`).

Mutaciones (`{etiqueta: (archivo, texto, sustituto)}`), 12 de 12 cazadas: los cinco valores por
defecto de `Stage` cambiados (20 por 10 escalones, 1e-7 por 1e-6, 50 por 25 iteraciones, 4 por 8
particiones, sin búsqueda lineal), y `analysis` pasando un valor fijo en lugar del de la fase
(escalones, tolerancia, iteraciones, particiones, búsqueda lineal, factores y tamaño automático).

**Hallazgo, sin corregir (regla 6): la suite tarda cuatro veces más.** De unos 13 minutos a 53.
Con 20 escalones, una fase elástica hace 20 actualizaciones en lugar de una, y los tests que
resuelven mallas grandes con la referencia en Python lo pagan entero:

| Test | Antes | Ahora |
|---|---|---|
| `test_results_progress_v0012`, caso 007 desde su archivo | menos de un minuto | unos 10 min |
| `test_validation_cases_v001`, caso 005 con la malla general | menos de un minuto | unos 9 min |
| `test_validation_queries_v0011`, caso 007 | menos de un minuto | unos 12 min |
| `test_validation_cases_v009`, casos 005 a 007 | menos de un minuto | unos 5 min |

**En el programa apenas se nota**: con Rust, los casos 005, 006 y 007 pasan de 12.1 a 14.3 s, de 8.3
a 9.4 s y de 5.4 a 6.0 s (del 10 al 20 % más), porque lo que domina es el ensamblaje, no las
actualizaciones.

### Un modelo elástico se traduce con un escalón (2026-11-29)

**Decisión de la propietaria**, sobre el hallazgo de arriba: un modelo cuyos materiales son todos
elásticos se resuelve con un escalón. En elasticidad los escalones no mueven el número (1, 5 y 20
escalones acaban en el mismo sitio a 1e-12, `test_solver_settings_v0016`), y los 20 del motor
costaban 20 actualizaciones de cada punto para nada.

- `model/translate.py`: `solver_steps(leyes)` da 1 si todas son elásticas y el valor por defecto del
  motor si alguna es plástica; `to_engine` lo pone en cada fase. El motor no cambia: quien le da
  las fases decide (regla 11). Hoy el modelo es solo elástico (spec 004, D9), así que todas sus fases
  van con un escalón; cuando la 008 traiga el Mohr-Coulomb, sus modelos tomarán los 20.
- **Se muestra con el resultado** (regla 12): `deciding_values` dice «solver: steps = 1» con el
  motivo «one: the model is elastic, and in elasticity the steps do not move the number (spec 007,
  T7)», con su traducción al español.
- **Los casos 005 a 007 vuelven a ser bit a bit**, y la suite baja de 53 a 24 minutos.
- Tests: dos nuevos en `test_solver_settings_v0016` (un modelo elástico se traduce con un escalón y
  lo dice; una ley plástica toma el valor del motor). El del progreso de `calculate` vuelve a su
  escalón único, y el modelo del caso 005 escrito a mano (`test_validation_cases_v009`) lo pide.
  Mutaciones, 4 de 4 cazadas: el escalón elástico a 20, siempre un escalón, la fase sin el escalón
  calculado, y el valor mostrado sacado del motor.

## T8 — La variante (b) del caso 008 con los valores por defecto (2026-11-29)

`spec/completed/007-convergencia-y-colapso/comprobaciones/estudio_flexible.py`; el test,
`test_case008_prandtl_v0016.py` (RF-2, D2). La zapata flexible con presión uniforme, en fases en
totales de 0.4, 0.8, 0.9, 0.95 y 1.05 (2 + π) c, con los valores por defecto del motor.

**El criterio del caso se cumple**: en la malla del caso, las cuatro primeras fases convergen y la de
1.05 no (`LineSearchError` agotadas las 4 particiones). El error dice hasta dónde llegó: 0.5375 de
la fase, **q = 1.00375 (2 + π) c**, con el incremento más pequeño en 3.1e-3 de la fase. Con 16
particiones, 1.00394 (incremento de 7.6e-7): con 4 la cota está a 2e-4 del colapso numérico.

**La meseta es de verdad.** La curva carga–asiento en la malla del caso, con fases de q creciente:
la pendiente del asiento en el eje, frente a la elástica, es 2.6 en 0.95, 20 en 1.00, 94 en 1.003 y
**1271 en 1.0035**; en 1.004 ya no hay equilibrio. Y la fase de 1.05 no converge **con ninguna
tolerancia**: ni con 1e-3 (el estudio de la T7) ni aceptando el residuo a 1e-2 (una mutación del
test). Donde no hay equilibrio, Newton no baja el residuo: es lo que D1 suponía, y ahora está medido.

**Por qué para por debajo de la variante (a)**: las dos convergen a (2 + π) c al refinar, y la
flexible lo hace desde más cerca. En las tres mallas anidadas del caso, con los valores por defecto:

| h0 | (b) flexible: q alcanzado, 16 particiones | (a) rígida: P(4 δ_e) | (a) rígida: P_lim (T6) |
|---|---|---|---|
| 0.5 m | 1.00887 (+0.89 %) | 1.02604 | 1.02708 (+2.71 %) |
| 0.25 m (el caso) | 1.00394 (+0.39 %) | 1.01359 | 1.01390 (+1.39 %) |
| 0.125 m | 1.00172 (+0.17 %) | 1.00659 | 1.00670 (+0.67 %) |

- Los dos errores bajan a menos de la mitad en cada nivel (0.44 y 0.44 en la flexible, 0.51 y 0.48
  en la rígida), y la diferencia entre ellas también (1.8, 1.0 y 0.5 %). Es la discretización, no
  dos cargas límite distintas. Que las dos tengan la misma, (2 + π) c, es lo que el caso supone
  (Prandtl para la presión uniforme, Hill para la zapata rígida y lisa); **sigue por comprobar en
  la fuente** (Prandtl 1921 o Hill 1950, no conseguidos). De Souza Neto et al. (2008) solo tratan la
  rígida (§7.5.4 y §8.4.3).
- **Por qué la flexible queda más baja en la misma malla** (razonamiento propio, no de una fuente):
  la zapata rígida obliga a que todos los nudos bajo ella bajen lo mismo; la flexible admite esos
  desplazamientos y otros. Con más campos admisibles, un método en desplazamientos da una carga de
  colapso igual o menor. Lo que se ve lo apoya: en la malla del caso, el último incremento que
  converge (de 1.003 a 1.0035) baja el eje 13.7 mm y el borde de la zapata nada (−0.1 mm); el
  mecanismo discreto de la flexible no es el de un bloque rígido.
- **No es la cota de `reached`**: es una cota inferior del colapso numérico, pero con 16 particiones
  se mueve 2e-4, y la diferencia con la rígida es de un 1 %.

**RF-2 queda cumplido** en el caso: con los valores por defecto, la carga por encima de la banda no
se da por convergida, y el error acota el colapso por debajo (q = 1.00375 (2 + π) c, a +0.4 % del
valor exacto).

**El test** (`TestTheCase.test_variant_b_with_the_defaults`, 35 s): las cuatro fases convergen con
los valores por defecto, la de 1.05 no, `reached` y `smallest` tienen sentido, la carga alcanzada
está entre 0.95 y 1.05 y el asiento en 0.95 pasa del doble del elástico. Mutaciones, 3 de 5
cazadas: la presión de la variante al 90 %, `smallest` como el mayor, y una fase que no falla nunca
agotadas las particiones (el cálculo no termina). Sobreviven dos, y es lo esperado: aceptar el
residuo a 1e-2 (la fase de 1.05 tampoco converge así, arriba) y quitar la búsqueda lineal (la
variante (b) converge hasta 0.95 sin ella; su efecto lo prueba `test_solver_settings_v0016`).

## T9 — RF-8 con los valores por defecto, medido (2026-11-29)

Con los valores por defecto de la T7 (1e-7, 20 escalones, 50 iteraciones, 4 particiones, búsqueda
lineal), Rust. **Anomalía** (regla 6): el anillo que la T9 había resuelto no converge con ellos.

| Caso | Con los valores por defecto | Lo que se sabía |
|---|---|---|
| Anillo de 21 m, 16 × 48, ψ = 0 | **no converge**: un punto pide el vértice en 0.9625 de la excavación | converge con la búsqueda lineal y 5 escalones (T9, 0.117 % de la solución exacta) |
| Caso 002, 16 × 64, ψ = 0 | no converge, 0.859 | hallazgo aceptado (2026-11-29) |
| Zapata del 008, 60 m | llega a 16 δ_e (P = 1.016435) y falla en 24 δ_e, a 0.7 de la fase | converge con 8 particiones y 50 iteraciones |
| Zapata del 008, h0 = 0.125 | llega a 16 δ_e (P = 1.006689) y falla en 24 δ_e, a 0.8 de la fase | lo mismo |

**El anillo depende del número de escalones, y al revés de lo esperable**: con la búsqueda lineal
converge con 5 y con 10 escalones (0.117 y 0.126 %), y no con 15, 20, 25, 30, 40 ni 80, con 0, 4 ni
16 particiones, con tolerancia 1e-10 y 25 iteraciones ni con 1e-7 y 50. Siempre se para entre 0.93 y
0.99, la barrera de la T2 (0.96). Con incrementos grandes el último salta la barrera y encuentra una
solución; con incrementos pequeños la trayectoria llega a un estado desde el que no la encuentra. Es
la misma familia que el 002 de 16 × 64: ψ = 0, malla densa, la dependencia de la trayectoria del
flujo no asociado (Clausen 2007, apéndice B). El test de la T9 lo resuelve con 5 escalones, y por
eso pasa.

**Las zapatas** se quedan sin particiones en la fase de 16 a 24 δ_e, con la meseta ya hecha: P(16
δ_e) se aparta un 0.002 % del P(32 δ_e) que dan con 8 particiones. Más allá del colapso, con el
asiento impuesto, cada incremento toma de 15 a 33 iteraciones y algunos fallan. El criterio de las
particiones del estudio era convergir **por debajo** de la carga límite, y 4 lo cumple.

**Pendiente de decisión de la propietaria.** Lo que propongo: el anillo de 16 × 48 con ψ = 0, hallazgo
aceptado como el 002 de 16 × 64 (las dos son la misma causa), con un test que lo documente; y las
zapatas, aceptadas tal como están, porque la meseta se alcanza en 16 δ_e. Subir las particiones a 8
por defecto las llevaría a 32 δ_e, pero sería una enmienda que solo sirve a un asiento impuesto muy
por encima del colapso.

## T10 — El coste A/B del bucle (2026-11-29)

`spec/completed/007-convergencia-y-colapso/comprobaciones/coste_ab.py`. A, el `solver.py` de la
v0.0.15 (`c719eae`, el último cambio antes de la spec 007), leído de git y cargado como módulo del
mismo paquete; B, el de ahora. Los dos con la variante de Rust, en el mismo proceso, alternados, con
los ajustes que la v0.0.15 podía usar (escalones iguales, sin búsqueda, sin progreso). El menor de 7
tiempos:

| Problema | A | B | B / A | Desplazamientos |
|---|---|---|---|---|
| 002, ψ = 0, 8 × 32, 5 escalones | 0.248 s | 0.252 s | 1.018 | bit a bit |
| 002, ψ = 30, 16 × 64, 5 escalones | 1.294 s | 1.291 s | 0.998 | bit a bit |
| Anillo de 21 m, ψ = 30, 12 × 4, 5 escalones, 3 particiones | 0.031 s | 0.030 s | 0.970 | bit a bit |
| Hueco del 002 en elasticidad, 16 × 64, 1 escalón | 0.662 s | 0.657 s | 0.993 | bit a bit |

**El bucle nuevo cuesta lo mismo** (dentro de ±3 %, el ruido de la medida) y da los mismos números.
Lo que sí cuesta más son los valores por defecto: 20 escalones y la búsqueda lineal en un cálculo
plástico. Lo mide el estudio de la T7: en la malla del caso 008, 3690 iteraciones y 1455 búsquedas,
unos 5 minutos con Rust.

**La ficha VER-STR-05** tiene su «Seguimiento» y su estado, «REPRODUCIDO en el motor»: el caso 008,
sus dos variantes, los estudios, y lo que no se trasladó del programa de referencia (con su
tolerancia, una fase por encima del colapso «convergía»; aquí no converge con ninguna).

## RF-8 — Por qué no converge con ψ = 0, y qué remedios hay (2026-11-29)

`spec/completed/007-convergencia-y-colapso/comprobaciones/diagnostico_no_asociado.py`, y su salida en
`diagnostico_no_asociado.txt`. A petición de la propietaria: la causa a fondo, la bibliografía e
internet. **No cambia ningún código del programa**: mira el motor desde fuera, y los remedios son
prototipos que solo viven en ese script. **Todo lo que se propone está pendiente de decisión.**

Los dos problemas: el anillo de 21 m con 16 × 48 y el caso 002 con 16 × 64, ψ = 0, φ = 30°.

### La causa, en tres niveles, medida

**1. El material: con ψ < φ y plasticidad perfecta, las ecuaciones dejan de ser elípticas.** El
tensor acústico Q(n) = Nᵀ D_ep N de la tangente del propio motor, en un punto plástico, para todas
las direcciones n del plano:

| ψ | mín det Q / elástico | Direcciones con det Q < 0 (desde σ₃) | h_crit / μ, ec. (11) |
|---|---|---|---|
| 30° (asociado) | 0.00000 | ninguna | 0 |
| 20° | −0.0030 | 55.0° a 60° | 0.0039 |
| 10° | −0.0145 | 50.0° a 60° | 0.0166 |
| 5° | −0.0248 | 47.5° a 60° | 0.0266 |
| 0° | −0.0391 | 45.0° a 60° | 0.0391 |

El abanico va de 45° + ψ/2 a 45° + φ/2 en los cinco casos: las inclinaciones de banda de corte de
Roscoe y de Coulomb. Es la condición de Sabet y de Borst (2019), ec. (10), det(n · D · n) = 0, y su
módulo crítico de endurecimiento, ec. (11) (de Mandel; también de Borst 1988, ec. 6): h_crit / μ =
(sin φ − sin ψ)² / (8 (1 − ν)). «For non-hardening plasticity h = 0, and consequently, h < h_crit,
implying that the governing equations are not elliptic». Con ψ = 0 el mínimo de det Q coincide con
−h_crit / μ hasta la quinta cifra (con los otros ψ no: no lo doy por identidad). **La tangente del
motor reproduce la teoría: no hay defecto, el problema de contorno está mal planteado.**

**2. La estructura: los estados convergidos son equilibrios inestables.** Los valores propios de
K_e⁻¹ K_T en estados convergidos del anillo, con 20 escalones:

| Malla, ψ | Factor de carga | Valores propios con parte real < 0 | Complejos | máx \|1 − μ\| | Negativos de la parte simétrica |
|---|---|---|---|---|---|
| 16 × 48, ψ = 0 | 0.80 | 0 | 184 | 0.981 | 28 |
| | 0.90 | **2** (−0.0008 ± 0.0141 i) | 218 | **1.0009** | 42 |
| | 0.95 | **8** | 292 | 1.0061 | 59 |
| | 0.9602 (donde se para) | **8** (−0.0102 ± 0.0087 i) | 406 | 1.0103 | 44 |
| 8 × 24, ψ = 0 | 1.00 | 0 (el menor, +0.0013 ± 0.0106 i) | 108 | 0.9988 | 25 |
| 16 × 48, ψ = 30° | 0.95 y 1.00 | 0 | **0** | 0.996, 0.998 | 0 |

Con el flujo asociado todos son reales y positivos. Con ψ = 0 aparecen pares complejos, y en la
malla fina cruzan a parte real negativa hacia 0.90; en la gruesa se quedan a 0.0013 del eje. Por eso
la gruesa converge y la fina no. Un valor propio μ multiplica su modo por (1 − μ) en una iteración
con la rigidez elástica: con |1 − μ| > 1 esa iteración **diverge** de la solución, y se ha medido
(abajo). De Borst (tesis, 1986, págs. 29–30) lo anticipa: con K no simétrica la condición de
estabilidad puede anularse «while all eigenvalues are still positive».

**3. El incremento: en la barrera es un problema de complementariedad, y Newton lo recorre en
círculo.** El anillo, con Newton completo y partiendo el incremento sin límite, se para en 0.9602203
tras 34 particiones, con 434 puntos plásticos. En el incremento que falla, de 9.5e-8 de la fase:

- los puntos plásticos van 436, 376, 413, 413, 387, 398… entre 325 y 436: en cada iteración unas
  decenas de puntos cambian entre cargar y descargar, y el residuo sube de 9.5e-8 a 2.0e-5;
- det K_T < 0 en 2 de los 25 iterados (en el 002, en 8 de 25). Un determinante negativo es un menor
  principal negativo de la matriz del problema en velocidades: no es una P-matriz, y entonces la
  solución no está garantizada ni es única (resultado clásico de complementariedad lineal; **no
  leído**, citado de memoria: Samelson, Thrall y Wesler 1958);
- **partir no puede ayudar**: el problema en velocidades es homogéneo, igual a cualquier escala del
  incremento. Es la «barrera de nivel de carga, no de tamaño» de la T2, explicada;
- **la solución existe**: con un retroceso sobre la norma del residuo, desde ese mismo estado
  convergen los incrementos de 1e-7, 1e-5 y 1e-3, con 2 o 3 puntos que descargan. Los de 1e-6, 1e-4,
  1e-2 y el resto hasta 1 se atascan. En el 002 se atascan todos. No es un remedio;
- la iteración con la rigidez elástica, desde ese estado, no converge en 5000 iteraciones con
  ningún tamaño (el residuo se queda en la mitad del inicial): lo que predice el espectro.

El 002, igual: con particiones sin límite llega a 0.9596 (95 particiones) y allí son 3 puntos, de
381, los que cambian en cada iteración.

**Por qué con 5 o 10 escalones converge y con 15 a 80 no.** Interpretación, apoyada en de Borst
(1986, §5.2.3, págs. 89–90): un incremento grande salta por encima de esos estados, a través de
iterados sin equilibrio, hasta otro equilibrio; uno pequeño aterriza en ellos. Lo medido lo apoya:
la barrera es un estado, no una carga.

### Lo que dicen las fuentes

Leídas el 2026-11-29 (texto completo, de repositorios abiertos; copiadas a
`Referencias/Bibliografia/Flujo_no_asociado_2026-11-29`):

- Sabet y de Borst (2019), *Int. J. Numer. Anal. Methods Geomech.* 43, 2170–2183, con triángulos de
  seis nudos, Mohr-Coulomb ideal y tangente consistente, como aquí: «loss of ellipticity in
  quasi-static analyses is the fundamental cause of the observed mesh dependence», y es ella, «rather
  than the non-symmetry of the tangential stiffness matrix», la que impide converger. En su otro
  artículo de 2019 (*Arch. Appl. Mech.* 89), la malla fina diverge «even for extremely small load
  steps».
- De Borst (1988), *Int. J. Numer. Anal. Methods Geomech.* 12, 99–116 (escaneado, leído sobre la
  página). Pág. 103: «we have to investigate all possible combinations of loading and unloading
  […] since for a non-associated flow rule it is not sufficient to investigate only the case that
  all plastic points remain on the loading branch due to loss of the variational structure of the
  field equations». Es el problema de complementariedad del nivel 3. Pág. 102: en el límite
  elíptico-hiperbólico quedan disponibles modos difusos «with an arbitrarily short wavelength», que
  es por lo que la malla fina es peor. Pág. 113: «for the triangles a lower bifurcation load was
  obtained for the finer mesh».
- Sheng, Sloan y Abbo (2002), *Int. J. Geomech.* 2, 471–502: «The line search, however, does not
  seem to improve the robustness of the Newton–Raphson scheme».
- Hageman, Sabet y de Borst (2021), *Int. J. Numer. Methods Eng.* 122, 777–795: sin viscosidad su
  cálculo «does not converge. Adding viscosity reduces the oscillations, and results in a quadratic
  convergence rate». Pero en cuasiestático la viscosidad «only weakly regularizes the problem and an
  ill-posed problem is retrieved in the rate-independent limit».
- Duretz, de Borst y Le Pourhiet (2019), *Geochem. Geophys. Geosyst.* 20, 5598–5616: con ψ = 0 y
  φ = 30°, sin viscosidad no obtienen resultado por encima de cierta resolución «even when reducing
  the strain increment»; con ella, convergencia hasta 801² nudos.
- Krabbenhoft, Karim, Lyamin y Sloan (2012), *Int. J. Numer. Methods Eng.* 90, 1089–1117: **solo el
  resumen**. Su esquema, leído en un texto de teoría de 2016 del mismo primer autor: cada incremento
  se resuelve como uno asociado con una cohesión aparente evaluada en la tensión del inicio. El mismo
  texto dice que con flujo no asociado «standard Newton-Raphson based procedures are likely to fail»
  y que la no unicidad «persists».
- Van Langen y Vermeer (1990): **solo el resumen** (rigidez inicial acelerada y tamaño de paso
  automático). Sloan, Sheng y Abbo (2000), *Int. J. Numer. Anal. Methods Geomech.* 24, 579–599, dan
  las aceleraciones con sus ecuaciones.

**Ninguna fuente dice que algún método haga único o convergente con la malla el problema con ψ = 0
independiente de la velocidad.** Todas atribuyen la no unicidad al modelo.

### Los remedios, probados aquí

| Remedio | Fuente | Anillo 16 × 48 | 002 16 × 64 | Qué pasa |
|---|---|---|---|---|
| Búsqueda lineal (la que hay) | Crisfield (1991) | no (0.9625) | no | lo dice Sheng et al. (2002) |
| Retroceso sobre la norma del residuo | — | no | no | se atasca en la mayoría de los tamaños |
| Primera corrección con la tangente del incremento anterior | Hageman et al. (2021), §3.3 | no: 0.9791 en vez de 0.9602 | no: 0.9017 en vez de 0.9596 | mueve la barrera (en el 002, hacia atrás), no la quita |
| Iteración con la rigidez elástica | Sloan et al. (2000) | no | no | diverge de la solución (\|1 − μ\| > 1) |
| Tolerancia más floja (1e-3 a 1e-5), con `solve_stage` y sus valores por defecto (medido aparte, no está en el script) | — | no (0.9625–0.967) | no (0.86–0.90) | falla por un punto que pide el vértice o por la búsqueda lineal, no por el residuo |
| Cohesión aparente explícita | Krabbenhoft et al. (2012) | **converge**, error −29.9 % con 20 escalones, −13.0 % con 80 | — | robusto, pero la superficie va retrasada un escalón; en la malla gruesa, −4.2 % con 320 |
| La misma, repetida hasta que no cambie | — | no: se para en 0.80 | — | en la malla gruesa converge (391 pasadas) al resultado de Newton |
| **Término viscoso y relajación a carga constante** | Hageman et al. (2021), Duretz et al. (2019); la relajación, **sin fuente leída** | **converge**: +0.110 % de media, 0.190 % el peor nudo | **converge**: +0.297 %, 0.392 % | abajo |

**El que funciona.** En el retorno, 0 = f − (η/Δt) Δγ (Hageman et al. 2021, ec. 17b; Duretz et al.
2019, ec. 15): el punto vuelve a un estado con f > 0. Con η/Δt ≥ 0.156 G (= 4 h_crit; medido con el
tensor acústico: det Q pasa a positivo entre 0.156 y 0.16 G) cada incremento vuelve a ser elíptico,
y Newton converge sin partir nada, con unas 2.5 iteraciones por escalón de media. Cargado así, el resultado va retrasado
(−12.9 % con 20 escalones). Después, incrementos **a carga constante** hasta que la sobretensión
desaparece: el estado final está sobre la superficie de fluencia verdadera y en equilibrio, es
decir, es una solución del problema sin viscosidad, alcanzada por un camino viscoso.

| Caso, ψ = 0 | Escalones | η/Δt | Relajación | Iteraciones | Residuo del modelo sin viscosidad | Error de u_r(a): media, peor nudo |
|---|---|---|---|---|---|---|
| Anillo 16 × 48 | 20 | 0.2 G | 34 pasos | 201 | 5.2e-7 | +0.110 %, 0.190 % |
| | 80 | 0.2 G | 36 | 351 | 4.5e-7 | +0.243 %, 0.374 % |
| | 20 | 0.5 G | 105 | 468 | 4.2e-7 | +0.075 %, 0.147 % |
| 002, 16 × 64 | 20 | 0.2 G | 71 | 346 | 5.0e-7 | +0.297 %, 0.392 % |
| | 80 | 0.2 G | 63 | 436 | 3.8e-7 | +0.977 %, 1.563 % |
| | 5 | 0.2 G | 70 | 312 | 3.9e-7 | +0.419 %, 0.646 % |
| Anillo 16 × 48 | 20 | 0.05 G (por debajo del umbral) | 13 | 124 | 3.9e-7 | +0.132 %, 0.254 % |

Lo que hay que saber de él antes de decidir:

- **Es un prototipo en la referencia en Python**, con el retorno sustituido desde el script. En las
  aristas del Mohr-Coulomb cada uno de los dos mecanismos lleva su término viscoso: **eso es mío, no
  de una fuente** (Hageman y Duretz usan Drucker-Prager). Programarlo pide su prueba en un punto de
  Gauss contra una fuente (regla 8).
- **La relajación a carga constante no tiene fuente leída.** Es la idea del algoritmo viscoplástico
  clásico (Zienkiewicz y Cormeau 1974), que no está en la bibliografía. Por conseguir.
- **No quita la no unicidad**, como avisan las fuentes: en el 002 fino el resultado sigue moviéndose
  con los escalones (+0.30 % con 20, +0.98 % con 80), dentro del 2 % del caso. En el 002 de
  8 × 32, la medida de la T7 frente a 40 escalones baja de 0.66, 0.76 y 1.00 % (5, 10 y 20
  escalones, con Newton) a 0.43, 0.33 y 0.14 %: por debajo del 0.5 % del protocolo.
- **Cuesta de 2.5 a 9 veces** las iteraciones de un cálculo que converge sin él (124 a 468 frente a
  unas 50). Con 0.05 G, por debajo del umbral de elipticidad, el anillo también converge, y es el
  más barato; no se ha probado en el 002.
- **Con flujo asociado no hace falta y no es neutro**: en el 002 con ψ = 30° y 8 × 32 el resultado
  por la vía viscosa se aparta del normal (peor nudo −5.7 % frente a −6.8 % con 20 escalones), y
  su medida frente a 40 escalones sube de 0.12 a 0.23 %. Si entra, que sea solo
  para ψ < φ, o como opción.
- η/Δt y el criterio de relajación serían ajustes nuevos que cambian el resultado: con su test
  (regla 7) y a la vista junto al resultado (regla 12).

### Las dos zapatas

No tienen que ver con esto: son Tresca asociado (det Q ≥ 0), y lo suyo es que agotan las particiones
en la meseta, con el asiento impuesto más allá del colapso (arriba, «T9»).

### Lo que se propone (sin aplicar)

1. **Cerrar la T9 con RF-8 como hallazgo aceptado, ahora con su causa**: el anillo de 16 × 48 y el
   002 de 16 × 64 con ψ = 0 no convergen porque el problema está mal planteado (pérdida de
   elipticidad), no por un defecto del motor ni por falta de ajustes. Un test que lo documente: la
   identidad del tensor acústico (el abanico de 45° + ψ/2 a 45° + φ/2 y h_crit) y que el anillo se
   para con los valores por defecto.
2. **Una spec propia para el remedio** (la regularización viscosa con relajación), antes de que el
   Mohr-Coulomb llegue al modelo del programa (spec 008): con sus fuentes conseguidas (Zienkiewicz y
   Cormeau 1974; el tratamiento de las aristas), la ley probada en un punto de Gauss, la rama `dev/`
   para `rust/`, y RF-8 como su caso de validación.
3. **Un aviso al usuario cuando ψ < φ**, en la línea de la regla 12: el resultado depende de la malla
   y de los escalones, y puede no converger. Es lo que dicen todas las fuentes, y ningún remedio lo
   quita.

## T9 y T10 — El cierre de la parte A (2026-11-29)

**Decisión de la propietaria**, con el diagnóstico de arriba delante: la T9 se cierra con RF-8 como
**hallazgo aceptado, con su causa**.

- El anillo de 16 × 48 y el caso 002 de 16 × 64, con ψ = 0, no convergen con los valores por defecto.
  La causa es del modelo: con ψ < φ y sin endurecimiento las ecuaciones pierden la elipticidad. No
  es un defecto del motor ni falta de ajustes.
- Las dos zapatas del caso 008 de RF-8 quedan como están: llegan a la meseta en 16 δ_e y agotan las
  4 particiones en la fase de 24 δ_e. Las particiones por defecto no cambian.
- El remedio medido (el término viscoso con relajación) no entra en esta spec: **pasa a la spec 011**,
  «Rendimiento del bucle global», que la propietaria amplía con la robustez del bucle con flujo no
  asociado. Su borrador queda ampliado (alcance, requisitos RF-9 a RF-15, fuentes por conseguir y
  dudas), sin aprobar y sin abrir.

**El test**, `tests/test_nonassociated_v0016.py`, 8 tests, 11 s:

- La tangente consistente del motor contra Vermeer y de Borst (1984), *HERON* 29(3), §8.2, págs.
  50–51, leído sobre la página. Con dos materiales (el de los casos, y E = 500, ν = 0.35, φ = 40°) y
  ψ = 20°, 10° y 0°:
  - ec. (8.9): sin endurecimiento, det Q = 0 en 45° + ψ/2 y en 45° + φ/2 (a 1e-8 del elástico),
    negativo entre los dos y positivo fuera;
  - ec. (8.7): el módulo crítico h_c = E (sin φ − sin ψ)² / (16 (1 − ν²)). A 0.999 h_c hay una
    dirección con det Q < 0 y a 1.001 h_c ninguna;
  - pág. 50: en h = h_c la banda está en cos 2θ = −(sin φ + sin ψ) / 2, a menos de 0.05°;
  - con ψ = φ, det Q no es negativo en ninguna dirección.
- El motor no tiene endurecimiento. La familia con módulo h se construye en el test con la tangente
  del motor, que es un cambio de rango uno de la elástica: D − (D − D_ep) a / (a + 4h), con
  a = n : D : N. El 4 sale de las definiciones, no de un ajuste: Vermeer y de Borst escriben f y g
  sobre el radio del círculo de Mohr (su ec. 6.11), la mitad de la Φ del motor, y su h es el de su
  ec. (8.1).
- El hallazgo: con los valores por defecto, el anillo de 16 × 48 y el 002 de 16 × 64 con ψ = 0 se
  paran (más allá de 0.90 y de 0.80 de la excavación), y el anillo con ψ = φ converge sin partir
  nada. Si un remedio posterior los hace converger, este es el test que hay que cambiar, a propósito.

Mutaciones, 4 de 5 cazadas: el flujo con φ en lugar de ψ; el denominador de las derivadas del plano
un 5 % mayor; la parte volumétrica del cambio de tensión al 90 %; y el factor alcanzado de una fase
que falla, siempre cero. Sobrevive el término de corte de la tangente puesto en elástico, y es lo
esperado: el test usa un incremento infinitesimal, donde los dos coinciden. Ese término lo prueba
`test_mohr_coulomb_tangent_v001` contra la derivada numérica.

**La T10 queda cerrada con ella**: el coste A/B y la ficha VER-STR-05 ya estaban. La parte A
(v0.0.16) está completa: la suite entera en verde (921 de 921 tests) y los casos 001 a 008 dentro de su
tolerancia. Queda la parte B (v0.0.17): los ajustes en el modelo, las operaciones y la interfaz.
