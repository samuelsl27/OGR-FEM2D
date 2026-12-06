# OGR FEM2D v0.0.30

**Spec 009, parte D (comienzo): la memoria del SSR en muchos procesos.** Los estudios de malla de los
casos de zapata con SSR (016 y 017) llevaron la reducción a mallas de 11 488 T6, y allí 16 procesos
se quedaron sin memoria. Esta versión hace que el SSR quepa en la memoria del equipo y que un pool
roto no acabe el cálculo. Usa lo que trae el núcleo v0.2.22 (`available_memory`, `peak_memory` y
`workers_for_memory`), fijado en la v0.0.29.

## Lo que se encontró

- **El 017 con 16 procesos rompió el pool** (`BrokenProcessPool`, variante b, h = 0,125, 11 488 T6,
  `comprobaciones/estudios_2026-12-05/017_estudio_16_procesos_roto.txt`). La variante a, con los
  mismos 16 procesos, terminó en 335 s: rompió la que llegó al límite. Medido después, cada proceso
  llegaba a **2,39 GiB de pico**; 16 son 38 GiB, más de lo que tiene el equipo.
- **La mayor parte de ese pico eran búferes de BLAS que no se usan** (lo encontró OGR-Core al
  preparar la v0.2.22). NumPy y SciPy traen cada uno su OpenBLAS, y cada uno reserva un búfer por
  hilo de la máquina, 32 aquí. En Windows esa memoria se compromete aunque no se escriba, y es el
  compromiso lo que hace fallar una reserva. Con un solo hilo de BLAS por proceso, el pico del
  mismo SSR baja a **0,92 GiB**.
- **El número de procesos guardado en `/ssr` pasa a ser el de los procesos con los que terminó**,
  que puede ser menor que el pedido. `test_ssr_calculate_v0027` (`test_two_the_same`) comparaba
  ese número con `workers_for_share(100)` y falló en la suite entera, con 8 tramos a la vez y poca
  memoria libre: el pool se había recortado. Ahora el test fija la memoria libre (que no recorte) y
  sigue comprobando que el ajuste de procesos mueve el número.

## Qué cambia

En `ogr_fem2d/engine/strength_reduction.py` (decisiones de la propietaria del 2026-12-05,
«limitar y recuperar», y del 2026-12-06, un hilo de BLAS):

- **Tantos procesos como quepan.** Cada prueba calculada en el pool dice el pico de memoria de su
  proceso (`TrialRun.memory`, `ogr_core.processes.peak_memory`). Después de cada tanda, el pool se
  recorta, si hace falta, a los procesos que caben en la memoria libre **antes de abrirlo** (los
  suyos ya no cuentan como libres una vez vivos) con el mayor pico dicho y la reserva del 20 % del
  núcleo (`workers_for_memory`). Nunca crece, y si la memoria libre no se conoce, no se recorta.
- **Un pool roto no acaba el cálculo.** Si un proceso muere de todos modos, la tanda se calcula
  otra vez en la mitad de procesos, hasta uno; con uno, el error sigue.
- **Un hilo de BLAS en cada proceso del pool** (`BLAS_THREADS`: `OPENBLAS_NUM_THREADS`,
  `OMP_NUM_THREADS` y `MKL_NUM_THREADS` a 1). Tiene que estar antes de que el proceso importe NumPy,
  así que se pone en el entorno de este proceso mientras vive el pool (`one_blas_thread`), los
  procesos lo heredan al arrancar, y después el entorno vuelve a estar como estaba.
- `Reduction` dice los procesos con los que terminó (`workers`), los pedidos (`asked`), cuántas
  veces se recortó por memoria (`cut`), cuántas se rompió (`broken`) y el mayor pico (`memory`).

**Ninguno cambia una prueba** (D18: la búsqueda pide las mismas tandas con cualquier número de
procesos); solo cambia el tiempo.

### La medida (017, familia A, h = 0,125, 11 488 T6, 16 procesos pedidos)

| Hilos de BLAS | Variante | Procesos | Pico por proceso | Segundos | Factor e intervalo |
|---|---|---|---|---|---|
| por defecto (32) | a | 10 (recortado una vez) | 2,39 GiB | 299 | 1,21875, [1,21875, 1,2207] |
| por defecto (32) | b | 10 (recortado una vez) | 2,38 GiB | 296 | 1,11133, [1,11133, 1,11328] |
| 1 | a | 16 | 0,91 GiB | 275 | el mismo |
| 1 | b | 16 | 0,93 GiB | 268 | el mismo |

Las pruebas, sus iteraciones y el intervalo son los mismos en las cuatro corridas
(`comprobaciones/estudios_2026-12-05/017_memoria_blas_*.json`). Con un hilo, el SSR tarda un
8–10 % menos y caben los 16 procesos. Los dos dentro del 2 % de la solución de referencia del caso.

### Tests

- `test_ssr_run_v0026.py`:
  - `TestABrokenPool`: con un pool falso que muere, la tanda va a la mitad de procesos con las mismas
    pruebas; uno que muere solo acaba el cálculo.
  - `TestTheMemory`: el recorte a los que caben (4 GiB libres a 1 GiB por proceso son 3); la memoria
    libre y el pico mueven el número (regla 7); lo que no se conoce no se recorta; se guarda el mayor
    pico; recortado y luego roto; un pool de verdad dice el pico de cada proceso, y con la memoria
    libre a 1 byte acaba en un proceso con las mismas pruebas.
  - `TestOneBlasThread`: los procesos del pool arrancan con las tres variables a 1 y el entorno
    vuelve a estar como estaba; con los hilos por defecto las pruebas son las mismas y, en Windows con
    8 hilos o más, el pico es al menos 100 MiB mayor.
- Mutaciones (a mano): sin recortar tras la tanda; recortando sin conocer la memoria libre; el
  trabajador sin su pico; el pico de la última tanda en lugar del mayor; sin el hilo único. Cada una
  hace fallar un test.

## T20: los casos 016 y 017, con su malla y en el banco

**Los estudios de malla** (`comprobaciones/estudios_2026-12-05/016_estudio.*` y `017_estudio.*`):
familia A con h = 0,5, 0,25 y 0,125 m (811, 2940 y 11 488 T6) y familia B con h = 0,5 y 0,25 m (2323
y 9133 T6), con las dos variantes de cada caso. **Todas cumplen el 2 % con el intervalo entero, y
todas paran por `found`.** El error baja al refinar.

| Caso | Variante | A, h = 0,5 | A, h = 0,25 | A, h = 0,125 | B, h = 0,5 | B, h = 0,25 |
|---|---|---|---|---|---|---|
| 016 | a (F = 1) | +0,586 / +0,781 % | +0,195 / +0,391 % | 0,000 / +0,195 % | igual que A | igual que A |
| 016 | b (F = 0,8) | +0,586 / +0,830 % | +0,098 / +0,342 % | +0,098 / +0,342 % | igual que A | igual que A |
| 017 | a (F = 1,2195) | +0,575 / +0,735 % | +0,095 / +0,255 % | −0,065 / +0,095 % | +0,415 / +0,575 % | igual que A |
| 017 | b (F = 1,1122) | +0,445 / +0,620 % | +0,093 / +0,269 % | −0,082 / +0,093 % | +0,269 / +0,445 % | igual que A |

(errores de las dos cotas del intervalo final). **La malla de los dos casos es la familia A con
h = 0,5**, la primera que cumple según el criterio que el caso traía escrito antes de medir. La B
con el mismo h se separa de ella como mucho un 0,16 %. La identidad F q del 016 se cumple exacta en
esa malla: 0,517172 MPa en las dos variantes.

**En el banco.** Cada variante tiene su archivo (`modelo_a.ogrfem2d` y `modelo_b.ogrfem2d`, el
«archivo» de la variante en `esperado.json`), y el banco las mide con `run_ssr_case`. Este traduce
el modelo como el programa (`translate.ssr_input`: la fase, los ajustes, los materiales, las áreas
y los procesos que da su porcentaje del procesador), corre la búsqueda con Rust y compara:

- el intervalo entero con la tolerancia;
- la razón por la que paró;
- en el 016, la identidad F q entre las variantes.

Salen de `PENDING` de la suite.

```
016-prandtl-presion-tresca-ssr
  CUMPLE  a: F: [1.00586, 1.00781] frente a 1: errores +0.586 %, +0.781 % (tolerancia 2 %)
  CUMPLE  a: razon: found (se pide found)
  CUMPLE  b: F: [0.804688, 0.806641] frente a 0.8: errores +0.586 %, +0.830 % (tolerancia 2 %)
  CUMPLE  b: razon: found (se pide found)
  CUMPLE  F q: a: 0.517172, b: 0.517172: separacion 0.000 % (hasta 0.5 %)
  31 s
017-prandtl-presion-c-phi-ssr
  CUMPLE  a: F: [1.22656, 1.22852] frente a 1.21955: errores +0.575 %, +0.735 % (tolerancia 2 %)
  CUMPLE  a: razon: found (se pide found)
  CUMPLE  b: F: [1.11719, 1.11914] frente a 1.11224: errores +0.445 %, +0.620 % (tolerancia 2 %)
  CUMPLE  b: razon: found (se pide found)
  29 s
```

### Lo que se encontró

- **Los estudios de los taludes 018, 019 y 020 dicen «hilos BLAS por defecto», pero sus procesos
  tenían uno.** El guion leía la variable del entorno del proceso principal, que el programa ya no
  toca: el hilo único se pone solo mientras vive el pool. Se corrigió el guion y la etiqueta de esos
  tres estudios; el del 021 ya salió bien.

### Tests

- `test_cases_016_017_v0030.py`:
  - la malla es la del estudio: en la tabla del propio estudio, es la más gruesa de A que cumple en
    las dos variantes; el error baja; la B queda a menos de media tolerancia; la identidad se cumple;
  - cada archivo es el modelo de su variante, con los mismos bytes al leerlo y escribirlo, y el
    mismo modelo al construirlo otra vez;
  - el veredicto del banco sigue a los números (regla 7): el intervalo, cada cota, la razón y la
    identidad;
  - el banco corre la búsqueda del caso en una malla gruesa.
- `test_bench_v0020`, `test_ssr_cases_model_v0027` y `test_validation_cases_v001`: los dos casos en
  el banco, el constructor sin malla probado con el caso como se escribió, y `PENDING` sin ellos.
- Mutaciones (en `banco.py`): solo la cota inferior; sin la razón; la identidad con las cotas
  superiores; la identidad sin su tolerancia. Cada una hace fallar un test.

## T21 y T22: los taludes 018 a 021, con su malla y en el banco

**Los estudios de malla** (`comprobaciones/estudios_2026-12-05/018_estudio.*` a `021_estudio.*`):
malla uniforme, familia A con H/5, H/10 y H/20 y familia B intercalada. Todas paran por `found`, y
F baja al refinar en las dos familias.

| Caso | Referencia (tolerancia) | A, H/5 | A, H/10 | A, H/20 | B, la más cercana a H/20 |
|---|---|---|---|---|---|
| 018 | 1,47 Taylor (3 %) | 1,46094 | 1,45508 | **1,45117** (−1,28 / −1,15 %) | 1,45117 |
| 019 | 1,38 Bishop y Morgenstern (3 %) | 1,43945, **no cumple** | 1,40625 | **1,39062** (+0,77 / +0,91 %) | 1,39648 |
| 020 | 0,991 ACADS 1(a) (5 %) | 1,01562 | 0,99414 | **0,98633** (−0,47 / −0,27 %) | 0,99023 |
| 021 | 1,451 Arai y Tagyo (6,5 %) | 1,43945 | 1,41406 | **1,40625** (−3,08 / −2,95 %) | 1,41016 |

**Lo que se encontró y decidió la propietaria (2026-12-06).** El criterio escrito antes de medir
elegía la malla más gruesa de A que cumplía: H/5 en 018, 020 y 021, y H/10 en 019. Pero en esas
mallas F todavía bajaba al refinar (hasta un 2,9 % en el 020). En 018 y 021, además, la malla gruesa
acercaba F a la referencia, que es de equilibrio límite: con H/5 el 021 quedaba a −0,8 % de 1,451 y
con H/20 a −3,1 %, así que acertaba en parte por el error de la malla (regla 1). **La malla de cada
talud es la más fina de A (H/20)**, y cada caso lo anota en `estudios.malla.decision`. La B más
cercana se separa de ella como mucho un 0,42 %.

**Las medidas sin criterio** (`estudio_variantes.py`):

- **Sensibilidad** (los cuatro, con su malla): 200 iteraciones en lugar de 50, y 8 particiones en
  lugar de 4, **dan el mismo intervalo, bit a bit en el factor**. En estos taludes asociados los
  ajustes del programa no mueven F.
- **El dominio del 018**: con coronación y pie de 4H (30 733 T6), [1,45508, 1,45703]. F sube un
  0,27 %, menos del 0,5 % que fijaba el caso, así que el caso se queda con el dominio de la fig. 6.
- **Hallazgo de D7, para la 011: con ψ = 0, el SSR no da un factor.**
  - **019 con ψ = 0** (ψ = φ = 20° en el caso): [0,97852, 0,98047] con H/20 y [0,96094, 0,96289]
    con H/40, frente a 1,35 de Griffiths y Lane con ψ = 0 y 1,39 asociado. Ya F = 1 no converge
    (LineSearchError a 0,975 de la fase con H/20; NotConvergedError a 0,85 con H/40), y F baja con la
    malla.
  - **El talud de Tschuchnigg** (45°, φ = 45°, c = 6 kPa; geometría de Sysala et al. 2021, §8.2 y
    fig. 1, con las cotas verticales leídas de las etiquetas de la figura):
    - asociado: 1,66406, 1,58398 y 1,55273 con h = 2, 1 y 0,5 m. Baja hacia el 1,51–1,52 de su
      tabla 1, obtenido con elementos de 15 nudos;
    - con ψ = 0: 1,57617, 1,5 y **1,13672**. Su tabla da 1,27–1,35 «sin determinar» con el método
      habitual, y 1,21–1,27 con una malla muy fina.

  Es lo que avisaba D7: con ψ < φ una prueba deja de converger sin estar en colapso. El «factor»
  depende de la malla y queda por debajo de los publicados. Con la malla fina cae más que en las
  fuentes, porque el motor no converge con ψ < φ en mallas finas (007, RF-8). **Para la 011:** la
  regularización del flujo no asociado, o el enfoque de Davis de las fuentes, es lo que haría falta
  para dar un número con ψ < φ. Hasta entonces, los casos que cierran la 009 son asociados, como
  decidió D7.

**Con OGR Slip2D** (T22, comparación sin criterio): una copia limpia de su `HEAD`, la 0.1.546
(`d8506cf`), con los `modelo.ogr` de sus casos 001 y 004. Su geometría y su material son los mismos
que los del 020 y el 021. Se usó su búsqueda y su línea de comandos (`ogr_cli compute`), porque el
servidor MCP necesita su ventana.

| Caso | Bishop | Spencer | FEM2D, factor crítico | Diferencia |
|---|---|---|---|---|
| 020 | 0,9885 | 0,9880 | 0,98633 | −0,22 % y −0,17 % |
| 021 | 1,4123 | 1,4092 | 1,40625 | −0,43 % y −0,21 % |

En el 021, Slip2D encuentra un círculo más crítico que el publicado (1,451), y el SSR coincide con
él, no con la publicación. Las dos cifras van en el «F_slip2d» de cada caso con la versión que las
dio, y el banco las dice sin juzgarlas.

**En el banco**, los seis casos del SSR (`banco.py 016 017 018 019 020 021`, 16 procesos):

| Caso | Intervalo | Errores | Tolerancia | Segundos |
|---|---|---|---|---|
| 016 a / b | [1,00586, 1,00781] / [0,804688, 0,806641] | +0,59 a +0,83 % | 2 % | 20 |
| 017 a / b | [1,22656, 1,22852] / [1,11719, 1,11914] | +0,45 a +0,74 % | 2 % | 19 |
| 018 | [1,45117, 1,45312] | −1,281 / −1,148 % | 3 % | 312 |
| 019 | [1,39062, 1,39258] | +0,770 / +0,911 % | 3 % | 54 |
| 020 | [0,986328, 0,988281] | −0,471 / −0,274 % | 5 % | 243 |
| 021 | [1,40625, 1,4082] | −3,084 / −2,949 % | 6,5 % | 126 |

`banco: 6 de 6 casos cumplen`. **`PENDING` de la suite queda vacía**: todos los casos de validación
tienen su malla.

### Tests

- `test_cases_018_021_v0030.py`:
  - la malla es la más fina de A del estudio, cumple y para por `found`; F no sube al refinar en
    ninguna familia; la B más cercana queda a menos de media tolerancia;
  - el 018 se queda con su dominio;
  - cada archivo es su modelo, con los mismos bytes;
  - el banco usa su runner y sus comprobaciones en una malla gruesa;
  - Slip2D se dice y no se juzga, solo en 020 y 021.
- Mutación: la diferencia con Slip2D desde la cota superior. Hace fallar un test.

## T23: el cierre de la spec 009

**Los RF, uno a uno** (todos en verde en la suite entera):

| RF | Qué | Tests |
|---|---|---|
| RF-1 | La búsqueda con las resistencias reducidas | `test_ssr_search_v0026` (`TestTheSearch`), `test_ssr_run_v0026`, `test_reduction_rules_v0026`, `test_ssr_identities_v0026`; los casos 016 a 021 en el banco |
| RF-2 | Búsqueda y barrido; F < 1 | `test_ssr_search_v0026` (`test_down_below_one`, `TestTheSweep`); `test_ssr_calculate_v0027` (`test_the_ssrs_own_stage_below_one`); caso 016 b |
| RF-3 | El criterio de la 007; el resultado dice criterio, ajustes y tolerancia | `test_ssr_run_v0026` (`TestTheTrial`), `test_ssr_translate_v0027` (`TestWhatDecides`), `test_ssr_report_v0027` |
| RF-4 | Las cuatro razones de parar, dichas | `test_ssr_search_v0026` (`test_every_trial_converges_up_to_f_max`, `test_no_trial_converges_down_to_f_min`, `test_the_trials_run_out`), `test_ssr_report_v0027` |
| RF-5 | El mismo estado de partida; el orden no cuenta | `test_ssr_identities_v0026` (`TestEveryTrialFromTheStateKept`), `test_ssr_search_v0026` (`TestSeveralProcesses`), `test_ssr_start_v0026` |
| RF-6 | Qué se reduce y cómo, listado | `test_reduction_rules_v0026`, `test_ssr_translate_v0027` (`TestWhatTheEngineIsGiven`), `test_ssr_report_v0027` |
| RF-7 | Hoek-Brown marcado, rechazado con su motivo | `test_ssr_validation_v0027` (`test_hoek_brown_marked`), `test_reduction_rules_v0026` |
| RF-8 | El aviso con ψ < φ o residual | `test_ssr_translate_v0027` (`test_the_sweep_and_the_warnings`) |
| RF-9 | Las áreas: copia elástica solo en las pruebas, dicho y dibujado | `test_ssr_translate_v0027` (`TestTheAreas`), `test_ssr_identities_v0026` (`TestMarksAndAreas`), `test_ssr_validation_v0027`, `test_gui_ssr_areas_v0028` |
| RF-10 | El `/ssr` del `.h5` con su huella | `test_ssr_results_v0027`, `test_ssr_calculate_v0027` (`TestTheSsrWritten`) |
| RF-11 | `gamma_max`, vectores y curva | `test_gui_ssr_interpret_v0028` |
| RF-12 | Modelo, archivo, huella y operaciones en todos los sitios | `test_ssr_model_v0027`, `test_ssr_ops_v0027` (`TestEverywhere`), `test_gui_ssr_v0028` |
| RF-13 | Referencia en Python, motor sin interfaz, parada y progreso | `test_ssr_identities_v0026` (`TestRustAndTheReference`), `test_ssr_calculate_v0027` (`TestTheStop`), `test_gui_ssr_progress_v0028` |

**El barrido de las reglas 7 y 12.**

- **Regla 7, cada ajuste nuevo mueve el número:**
  - estimación, paso, tolerancia, pruebas, f_min, f_max, modo y factor final:
    `test_ssr_search_v0026`, `TestEverySettingMovesIt`;
  - la marca del material y las áreas: `TestMarksAndAreas`;
  - la fase: `test_an_earlier_stage`;
  - «Procesadores a usar» mueve los procesos y no el número, que es lo que dice D18:
    `test_two_the_same`.
  - Lo de esta versión (el recorte por memoria y el hilo de BLAS) no es un ajuste; sus tests
    demuestran que cambia los procesos y el pico, y no las pruebas.
- **Regla 12, los ajustes con el resultado:** los ajustes, el criterio, las reglas y los avisos van
  en la sección de lo que decide el resultado (`translate.ssr_values`), en el informe y en la
  ventana.

**Las fichas** (fuera del repositorio, `../Referencias/Ejemplos/Casos_por_problema/VER-SLP/`), con su
«Seguimiento»:

- SLP-01 → caso 020; SLP-10 → caso 021; SLP-21 y SLP-87 → caso 016;
- SLP-12 pasa a la 010;
- SLP-47 no se usa: su anomalía (8–9 % por debajo de Taylor) no se reproduce en el 018 (−1,3 %).

**La spec 010** anota en su «Antes de abrirla» lo que le pasa la 009: SLP-12, `TI-GRAV` con su
identidad, las presiones fijas durante el SSR, el hallazgo con ψ < φ y el coste de los taludes.

**Al día:**

- el plan de desarrollo, en la fila y la sección de la 009 y de la 011;
- la hoja de ruta;
- `docs/motor/reduccion.md`, con los procesos y la memoria, los casos y el hallazgo con ψ < φ.

**El coste de los casos, para la 011** (banco, 16 procesos, Rust con `faer`):

| Caso | Segundos |
|---|---|
| 016 | 20 |
| 017 | 19 |
| 018 (18 426 T6) | 312 |
| 019 | 54 |
| 020 | 243 |
| 021 | 126 |

Los criterios de finalización de `spec.md` están marcados. **La spec queda en manos de la
propietaria para cerrarla.**
