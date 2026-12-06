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
