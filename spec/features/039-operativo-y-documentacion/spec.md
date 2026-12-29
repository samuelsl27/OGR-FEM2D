# Spec 039 — Operativo y documentación

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. **Completado con la reproducción terminada (2026-12-29, sin
> aprobar)**, solo en lo caducado (§4 de `spec/analisis-reproduccion-2026-12-29.md`): la ruta de la reproducción, lo
> que cambió entre la v0.0.178 y hoy (D9) y la regla de versiones (D15). Lo nuevo de la reproducción terminada (las
> fases copiadas por el programa de referencia, el uso de la comparación) es de la 043 y la 052, no de esta.
>
> Es la segunda de las specs nuevas del plan de cierre (`spec/plan-de-cierre.md`, §1) y va justo después de la
> 038. Pequeña: tests que comparan con el reloj, la CI, el entorno y la documentación, y un aviso. Recoge 14
> entradas de `spec/pendientes.md`:
> [006-09](../../pendientes.md#p-006-09), [008-09](../../pendientes.md#p-008-09),
> [010-14](../../pendientes.md#p-010-14), [011-14](../../pendientes.md#p-011-14),
> [017-01](../../pendientes.md#p-017-01), [017-18](../../pendientes.md#p-017-18),
> [020-15](../../pendientes.md#p-020-15), [022-02](../../pendientes.md#p-022-02),
> [032-05](../../pendientes.md#p-032-05), [033-01](../../pendientes.md#p-033-01),
> [037-09](../../pendientes.md#p-037-09), [INF-01](../../pendientes.md#p-inf-01),
> [INF-02](../../pendientes.md#p-inf-02) e [INF-04](../../pendientes.md#p-inf-04).
>
> Además, de la reproducción de los ejemplos del programa de referencia
> (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio; `00_NECESIDADES.md`, §3, última fila):
> **el aviso de E0 ≈ 0 con E variable** (hallazgo I-40 de `_interfaz/hallazgos_fem2d.md`, caso STR-25). No tiene
> identificador REP; va con 020-15.
>
> Ocho de las catorce (017-18, 033-01, 037-09, 032-05, INF-01, INF-02, 011-14 y 022-02) ya tienen el «sí» de la
> propietaria a su recomendación (plan de cierre, §2.b). Las decisiones de abajo dicen el cómo y lo que el código
> de hoy cambia de esas recomendaciones.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*: entre la v0.0.178 y hoy solo han entrado la
v0.0.180 (sin institución en «Acerca de», los instaladores, los READMEs y las cabeceras de todos los archivos, también
las de los flujos de la CI) y la v0.0.181 (núcleo v0.2.36). Mirado el 2026-12-29:
- el tramo en serie lo llevan los mismos seis archivos de abajo;
- `origin/main` va por la v0.0.181 (no por la v0.0.175): las dos versiones se subieron;
- los archivos rastreados con CRLF en la copia de trabajo son **146, ninguno `.py`** (eran 277, 125 `.py`). Que los
  `.py` se fueran con la reescritura de las cabeceras de la v0.0.180 es probable, sin comprobar (D9).

Lo demás de este apartado, **a revisar al abrir**.

**Los tests que comparan con el reloj**

- El tramo en serie (`SERIAL_LANE = True`) es **por archivo**: el runner del núcleo lo lee del módulo
  (`ogr_core/testing/runner.py`). Hoy lo llevan `test_gui_canvas_v0014`, `test_gui_compute_v0015`,
  `test_gui_interpret_v0015`, `test_gui_solver_v0017`, `test_results_all_nodes_v0015` y
  `test_results_recovery_v0015`.
- **El primer dibujo del caso 005** (`test_gui_interpret_v0015.py::TestD15::test_case_005`):
  - ya va en serie, ya toma **el mejor de tres** dibujos (decisión del 2026-11-27) y ya multiplica los umbrales
    por 5 en la CI (`SLOWER`);
  - el umbral es `first <= 1.0 * SLOWER`; mide 1.03–1.39 s en este equipo (017-18) y 1.18 s en la 037 (037-09);
  - **es el mismo test que la parte (b) de 008-09** («el primer dibujo del caso 005»).
- **`test_gui_bridge_v0015.py::TestBusy::test_an_edit_while_calculating`** (008-09, b): lanza el cálculo de un
  túnel de tres fases y pide a un agente una edición, que tiene que salir rechazada (`Busy`). Si el trabajo acaba
  antes de que llegue la edición, no hay rechazo y el test falla. El modo de fallo de la CI **no está anotado**
  (CHANGELOG_v0.0.25 solo dice «alguna vez»).
- **`test_api_analysis_v0013.py::TestCancel::test_the_default_grace_stops_between_stages`** (033-01): cancela con
  la gracia por defecto (`worker.CANCEL_GRACE_S = 5.0`) y exige que el trabajo pare entre dos fases sin matarlo. Con
  el equipo cargado una fase pasa de 5 s y el árbol se mata. Los otros dos tests de `TestCancel` también dependen
  del reloj (cuántas fases llegan a escribirse). El archivo, 26.6 s en la última corrida.
- **`test_gui_ssr_progress_v0028.py::TestTheStop::test_during_the_ssr`** (037-09): espera hasta 120 s a que la
  ventana oiga un ensayo del SSR. El último fallo: el trabajo acabó (`done`) sin que la ventana oyera ningún
  progreso de ensayo. El archivo, 15.5 s.
  - El bucle sale también cuando el trabajo deja `queued`/`running`, y entonces compara solo **el último**
    progreso guardado: si el SSR termina entre dos vueltas largas del bucle, el ensayo no se ve. Es una hipótesis
    de esta revisión, sin medir.
  - Los 16 procesos huérfanos de la 037 eran de otro programa (un Python 3.12). Si siguen, es cosa del equipo.

**La CI y el entorno**

- **INF-02 ya está hecho.** Desde el 2026-12-14 (rama `dev/ci-plataformas`, ampliación de la 027) `wheels.yml`
  llama a `platform.yml` una vez por sistema, y cada uno construye y prueba lo suyo: lo dice su cabecera. Además
  `platform.yml` y `release.yml` tienen `fail-fast: false`. La entrada solo falta cerrarla.
- **El tutorial 01 en Linux y macOS** (032-05): la v0.0.161 ya compara las notas de calidad de la malla a 10⁻¹²
  (`tutorials.differences`, `test_tutorials_v0146`), y está subida (`origin/main` va por la v0.0.175). **Nadie ha
  mirado la CI desde entonces** (regla del 2026-12-16: solo si ella lo pide).
- **El benchmark** (INF-01): `poc/benchmark.py` pone un hilo en `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` y
  `MKL_NUM_THREADS` solo al ejecutarse como guion, y su JSON guarda en `machine.threads` el entorno **al llamar a
  `main()`**, no el que había al cargar NumPy. Lo caza la cuota de CPU (> 1.05), pero el registro no lo dice.
  `threadpoolctl` no está en el `.venv`.
- **Los restos del entorno** (INF-04):
  - el `~gr_slip2d-0.1.204.dist-info` era del equipo anterior: el Python del sistema de este PC (3.15.2) no tiene
    ninguna carpeta así. Esa mitad ya no aplica;
  - los archivos rastreados con CRLF en la copia de trabajo **son ahora 277** (eran 35; 125 son `.py`). La causa
    probable, sin medir: lo que se escribe en Windows en modo texto (CHANGELOG_v0.0.14). En el índice están en LF
    (`.gitattributes`, `eol=lf`) y `git status` sale limpio: no llegan al repositorio.
- **El congelado sin interfaz** (006-09) es `ogr-fem2d-casos`, el de la prueba de concepto
  (`poc/freeze/build.py`, `build()`), que la CI construye y corre (`platform.yml`, trabajo `freeze`). No lleva
  ninguna exclusión, y en la CI se congela sobre la rueda instalada con todas sus dependencias (PySide6,
  Matplotlib…). El del programa (`packaging/ogr-fem2d.spec`) sí lleva su lista `EXCLUDES`. Tamaños de la
  CI (CHANGELOG_v0.0.15): Linux 519 MB el de los casos y 602 MB el del programa, frente a 120 MB en local.

**La documentación**

- **Criterios sin marcar en specs cerradas**: 010 (5) y 017 (6), las de las dos entradas. **También** 031 (6) y
  032 (1), cuyo OK llegó el 2026-12-17 (031-01, 031-02, 032-01, ya resueltas), y 037 (1), que es
  [037-01](../../pendientes.md#p-037-01) (spec 040).
- **020-15**: dos de sus cinco puntos ya están resueltos (v0.0.82).
  - El de E0 ≈ 0 **no está en la ayuda**: está en el texto del diálogo «Variation with Depth»
    (`gui/dialogs/complements.py`, `VariationsDialog`). El tema de la ayuda «Elastic materials, elements and mesh»
    (`gui/help/topic_data.py`) solo dice que E puede crecer con la profundidad.
  - La memoria de la LU de `faer` con varios estudios a la vez y el pool de procesos desde la entrada estándar en
    Windows (CHANGELOG_v0.0.81) son de quien corre estudios con guiones, no del usuario de la ventana.
- **Las fichas** (`Referencias/Ejemplos/Casos_por_problema`, fuera del repositorio):
  - **62 fichas** tienen marcado «Resultados comparados»; 011-14 hablaba de 14, las de la 011;
  - las 274 filas de `00_INDICE.md` siguen en PENDIENTE (los dos «VALIDADO» y «CON DIFERENCIAS» que salen al
    buscar son de su leyenda);
  - **022-02 está casi hecho**: VER-STR-14, -15 y -29 ya tienen su «Seguimiento», escrito con la v0.0.95. A
    STR-14 y STR-15 les falta lo del cierre de la 022 (v0.0.97): 064 queda como hallazgo y 063/064, aceptados.
  - El registro de lo medido por caso (`validacion/registro.py`, spec 032) da el veredicto de cada caso de una
    versión: sirve para proponer el estado de cada ficha.

**El aviso de E0 ≈ 0** (I-40, STR-25)

- E variable se evalúa **en cada punto de integración** (spec 020, D12): `model/variations.py`, `point_values`.
  Hoy solo se rechaza E ≤ 0 en un punto (error con el punto, 020 D13). E > 0 pero casi nulo pasa sin decir nada.
- Lo que decide el resultado (`translate.deciding_values`, regla 12) ya lista cada variación con su referencia,
  cota, tasa y corte, pero no el E que resulta en los puntos.
- La reproducción de STR-25, con los datos de la ficha (E0 = 0.0001 kPa, 299 kPa/m, ν = 0.495), da un asiento que
  **oscila de nudo a nudo** en la superficie (−28 a −159 mm), y la leyenda queda inservible. A 0.3 m de profundidad
  coincide a la décima de mm. Con E0 = 1 kPa la superficie sale suave.
- El caso 052 ya lo esquiva con E0 = 29.9 kPa (= α · 0.1 m) y explica por qué: con E0 → 0 la capa da un término en
  ln(1/E0) que ninguna malla resuelve (020, D18; `spec/completed/020-complementos-ssr/comprobaciones/gibson.py`).
- `project_validate` (`api/ops/project.py`) devuelve `problems` y `ready`, sin avisos que no bloqueen. La 038
  (REP-04) va a unir las reglas de la validación con las del arranque del cálculo.

### Las fuentes

- **Gibson (1967)**: no está en la carpeta («No están», 020). El caso 052 usa la deducción propia de
  `gibson.py`, y basta para este aviso, que no cambia ningún número.
- El resto de la spec es operativo y no tiene fórmulas.
- **El umbral del aviso de E0 no tiene fuente**: se fija midiendo (D14).
- **Cómo elige Windows Installer el idioma** es de la 051, no de aquí.

### Decisiones

**Alcance**

- **D1. Las 14 entradas y el aviso, en cuatro grupos.**
  - **A, los tests que comparan con el reloj**: 017-18 y 008-09 (b) (el mismo test), 008-09 (a), 033-01 y
    037-09 (D2–D5).
  - **B, la CI y el entorno**: 032-05, INF-02, INF-01, INF-04 y 006-09 (D6–D10).
  - **C, la documentación**: 010-14, 017-01, 020-15, 011-14 y 022-02 (D11–D13).
  - **D, el aviso de E0 ≈ 0** (D14).
  - De 008-09 no se hace nada más: el margen del 013 y el coste de Rust ya están aceptados, y la 038 (D13) cambia el
    coste del ensamblaje. Se cierra diciéndolo.

**A. Los tests que comparan con el reloj**

- **D2. El primer dibujo del caso 005: umbral a 1.5 s** (017-18 y 008-09 b, ya aprobado en §2.b).
  - Solo el del primer dibujo (`first`). Los demás de `TestD15` no cambian.
  - Sigue multiplicado por `SLOWER` en la CI, y el comentario dice por qué 1.5: lo medido en las versiones 0.0.65,
    0.0.66 y 0.0.153.
  - *Alternativa*: dejar 1 s y que el test solo imprima la medida. Así no guarda nada.
- **D3. `test_api_analysis_v0013.py` entero al tramo en serie** (033-01, ya aprobado).
  - Los tres tests de `TestCancel` dependen del reloj, y `SERIAL_LANE` es por archivo. Añade unos 27 s al final de
    `--jobs 8`.
  - *Alternativa*: sacar `TestCancel` a un archivo propio con `SERIAL_LANE` y dejar el resto en paralelo.
- **D4. `test_gui_ssr_progress_v0028.py` entero al tramo en serie** (037-09, ya aprobado). Unos 15 s más.
  - Si vuelve a fallar en serie, se mira la hipótesis de arriba: que el test solo vea el último progreso. Se
    reporta antes de tocarlo (regla 6).
  - Los procesos huérfanos: T1 mira si siguen en el equipo. Si siguen, se le dice a la propietaria, que decide si
    se cierran: no son de este programa.
- **D5. `test_an_edit_while_calculating`, sin depender del reloj** (008-09, b).
  - El test tiene que comprobar el rechazo mientras el cálculo está en marcha. Para eso, el cálculo no debe poder
    acabar solo antes: un modelo que tarde más (por ejemplo, el SSR con tolerancia fina que ya usa el 037-09), que
    el test cancela al final, en lugar de esperarlo.
  - Antes de tocarlo, el test espera a que el trabajo esté en `running`.
  - *Alternativa*: pasar también `test_gui_bridge_v0015.py` (56 s) al tramo en serie.

**B. La CI y el entorno**

- **D6. El tutorial 01 en Linux y macOS** (032-05, ya aprobado): T1 lee con `gh` la última corrida de `wheels` en
  `main`.
  - Si está en verde desde la v0.0.161, la entrada se cierra con el número de la corrida.
  - Si sigue en rojo y lo que cambia son las notas de la malla, se ajusta su tolerancia. Si es otra cosa, se
    reporta (regla 6).
  - **Mirar la CI es una excepción** a la regla del 2026-12-16, y por eso pide el OK.
- **D7. INF-02 se cierra sin hacer nada**: ya está hecho, desde el 2026-12-14 (arriba).
- **D8. El benchmark dice con cuántos hilos cargó NumPy** (INF-01, ya aprobado).
  - Al importarse, el módulo apunta, antes de importar NumPy, los tres valores del entorno y si NumPy ya estaba
    cargado (`"numpy" in sys.modules`). El registro los guarda (`machine.threads_at_numpy_load`,
    `machine.numpy_loaded_before`).
  - Si no son todos «1», o NumPy ya estaba cargado, el veredicto da un motivo más y la medida no es válida. El
    `.txt` y la salida lo dicen (regla 12).
  - Sin dependencias nuevas.
  - *Alternativa*: `threadpoolctl` (BSD-3-Clause) para leer los hilos reales de cada biblioteca. Pide instalarlo.
- **D9. Los restos del entorno** (INF-04):
  - la mitad del `dist-info` se cierra: no existe en este PC;
  - los 277 archivos con CRLF (146 el 2026-12-29, arriba; se cuentan otra vez al abrir) se reescriben en LF una
    vez, con un guion que los toma de `git ls-files --eol`.
    Después, `git status` sigue limpio y `git ls-files --eol` no da ningún `w/crlf`. No es un comando de git que
    cambie nada: el índice ya está en LF.
  - No se añade ningún test: volverán a salir, y no llegan al repositorio.
  - *Alternativa*: además, `core.autocrlf=false` en la configuración local de este repositorio. Es un cambio de
    configuración y pide el OK.
- **D10. El congelado de los casos, más pequeño** (006-09).
  - Primero se mide: un paso en el trabajo `freeze` de `platform.yml` lista las carpetas más grandes de los dos
    congelados.
  - Después se le da a `build()` de `poc/freeze/build.py` una lista de exclusiones como la de
    `packaging/ogr-fem2d.spec`, con PySide6, Matplotlib y lo que la medida enseñe. Antes se comprueba que
    `poc/freeze/casos.py` no los importa.
  - El tamaño de los dos, antes y después, va al changelog.
  - **El tamaño del programa** (602 MB en Linux) es de la 051: aquí solo se mide.
  - Necesita la CI, así que la cifra llega cuando la propietaria pida el push. Ver D17.

**C. La documentación**

- **D11. Los criterios sin marcar de las specs cerradas** (010-14 y 017-01).
  - Cada `[ ]` pasa a `[x]` con su evidencia al lado: el RF o el changelog (CHANGELOG_v0.0.34, T17; v0.0.66).
  - Uno que no se cumplió se queda en `[ ]`, con «(no cumplido: …)» y la entrada de `pendientes.md` que lo recoge.
  - **También los de la 031 (6) y la 032 (1)**, cuyo OK llegó el 2026-12-17. El de la 037 es 037-01 (spec 040), y no
    se toca.
  - Es documental: la spec cerrada no se reabre ni cambia de carpeta.
  - *Alternativa*: solo la 010 y la 017, como dicen las entradas.
- **D12. Lo que queda de 020-15**:
  - **E0 ≈ 0, en la ayuda**: una línea en los valores por defecto del tema «Elastic materials, elements and mesh»
    que remite al aviso de D14, con su traducción (regla 2);
  - **la memoria de la LU con varios estudios y el pool desde la entrada estándar**, en `docs/motor/reduccion.md`
    (los estudios del 053 eran del SSR), en una sección para quien corre estudios con guiones;
  - y la entrada se cierra.
- **D13. El estado de las fichas** (011-14 y 022-02, ya aprobados como «preparar una propuesta»).
  - **Las 62 fichas con resultados comparados**, no solo las 14 de la 011.
  - La sesión prepara en `comprobaciones/estado_fichas.md` una tabla: la ficha, sus casos del repositorio, lo que
    dice el registro de la versión y el estado propuesto, con su porqué.
  - El criterio propuesto:
    - **VALIDADO**: un caso con referencia externa que cumple;
    - **CON DIFERENCIAS**: una comparación, o un hallazgo aceptado;
    - **EN CURSO**: un caso parado o sin malla fijada (063 y 064).
  - En la misma tabla, las dos líneas del cierre de la 022 para STR-14 y STR-15 (022-02).
  - **Con el OK de la propietaria a la tabla, la sesión escribe el estado en `00_INDICE.md` y en cada ficha.**
  - *Alternativa*: la propietaria copia ella la tabla a las fichas.

**D. El aviso de E0 ≈ 0**

- **D14. E variable: el mínimo, junto al resultado, y un aviso por debajo de un umbral.**
  - **Siempre** (regla 12): para cada material con E variable, «lo que decide el resultado» dice el E mínimo en un
    punto de integración y dónde está.
  - **El aviso**: se compara el E mínimo de un punto con lo que E crece en el alto de su elemento (la tasa por el
    tamaño del elemento). Es la medida del caso 052, que tomó E0 = α · 0.1 m. Si el cociente baja de un umbral, la
    validación y el arranque del cálculo lo avisan, con el material y el punto. **El aviso no impide calcular.**
    - Con la regla de los puntos en el centro de los lados, los puntos de la superficie ven E0 (020, D12).
    - En la reproducción de STR-25 (0.08 m en la superficie) el cociente sería del orden de 4·10⁻⁶ con E0 = 0.0001
      kPa, de 0.04 con 1 kPa y de 1.25 con 29.9 kPa. Son estimas de esta revisión, sin medir.
  - **El umbral no tiene fuente.** T1 lo mide con el modelo del caso 052 y E0 = 0.0001, 1 y 29.9 kPa: cuánto
    oscila la superficie (nudos de lado frente a nudos de esquina) contra el cociente. Se fija y se escribe con su
    medida antes de programar.
  - **Depende de la 038 (REP-04)**, que une las reglas de la validación y del arranque. El aviso entra en esa
    función, como primer aviso que no bloquea. Si la 038 no lo deja así, D14 se queda en la línea de lo que decide
    el resultado y en el aviso al empezar el cálculo.
  - **Regla 7**: un test enseña que el caso 052 con 0.0001 kPa da el aviso y con 29.9 no.
  - *Alternativa*: solo la línea del E mínimo, sin umbral ni aviso.

**La forma**

- **D15. Dos versiones**, v0.0.N y v0.0.N+1 (*Completado con la reproducción terminada (2026-12-29, sin
  aprobar)*: se numeran al abrir la spec, a partir de la que tenga `main` ese día; el 2026-12-29, la v0.0.182):
  - la primera, A y B;
  - la segunda, C y D.
  - Si D14 espera a la 038, D va en una tercera.
- **D16. Lo que no se toca**: OGR-Core, OGR-GUI y Slip2D. Nada de la spec les pide algo.
- **D17. Dónde.**
  - Todo en `main`, salvo D10, que cambia `platform.yml`.
  - Para D10, **recomiendo una rama corta `dev/039-congelado`**, el caso típico de AGENTS.md: la suite de Windows no
    dice nada del congelado de Linux. Se fusiona con la CI en verde.
  - *Alternativa*: D10 también en `main`, mirando su CI tras el push.

## Contexto y objetivo

La suite tiene tres tests que fallan cuando el equipo está cargado, y uno que falla siempre por unas centésimas. Cada
vez que salen hay que mirar si es el programa o la máquina. Además:
- la CI tiene una pregunta sin contestar desde la v0.0.161;
- el benchmark no dice con cuántos hilos midió;
- el congelado de la CI pesa cuatro veces más que en local;
- y quedan criterios, fichas y notas sin escribir.

Nada de esto cambia un número. El aviso de E0 ≈ 0 es la única pieza que se ve: hoy un modelo con E casi nulo en la
superficie calcula sin decir nada y da un campo que oscila.

## Usuarios / actores

Quien mantiene el programa y corre la suite; la propietaria, que decide el estado de las fichas; el ingeniero que
usa E variable con la profundidad; el agente vía MCP, que lee la validación.

## Historias de usuario

- H1: Como quien mantiene el programa quiero que un fallo de la suite sea del programa y no del equipo.
- H2: Como quien mide el rendimiento quiero que el registro del benchmark diga con cuántos hilos midió.
- H3: Como propietaria quiero ver en el índice de las fichas qué caso está validado y cuál tiene diferencias.
- H4: Como ingeniero quiero que el programa me avise si mi E variable es casi nulo en la superficie, antes de leer
  un campo que oscila.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA corre en el tramo en serie `test_api_analysis_v0013.py` y `test_gui_ssr_progress_v0028.py`
  (D3, D4).
- RF-2: EL SISTEMA da por bueno el primer dibujo del caso 005 hasta 1.5 s, por `SLOWER` en la CI (D2).
- RF-3: CUANDO un agente edita mientras se calcula, el test comprueba el rechazo con el trabajo en marcha, sin
  depender de lo que tarde (D5).
- RF-4: CUANDO el benchmark mide, EL SISTEMA guarda en su registro los hilos con que cargó NumPy y si ya estaba
  cargado; SI no son uno, ENTONCES el veredicto lo dice y la medida no es válida (D8).
- RF-5: EL SISTEMA congela `ogr-fem2d-casos` sin lo que no importa, y la CI dice el tamaño de cada congelado (D10).
- RF-6: MIENTRAS un material tenga E variable, EL SISTEMA dice junto al resultado el E mínimo en un punto de
  integración y dónde está (D14).
- RF-7: SI el E mínimo de un material baja del umbral de D14, ENTONCES EL SISTEMA lo avisa al validar y al empezar
  el cálculo, con el material y el punto, y calcula igual (D14).
- RF-8: EL SISTEMA dice en la ayuda de los materiales elásticos qué pasa con E ≈ 0 en la superficie (D12).

## Validación numérica

- **Casi todo, no aplica**: ningún número cambia.
- **El aviso de E0** (D14) tampoco cambia ningún número. Su umbral se mide sobre el caso 052, cuya referencia externa
  es la serie de Gibson de la capa (`gibson.py`). El test de la regla 7 usa ese caso con dos E0.
- **El benchmark** (D8): un test con dientes. Llamado desde Python con NumPy ya cargado, el veredicto da el motivo
  nuevo; como guion, no.
- **Las fichas** (D13): el estado se propone con lo que mide el registro de la versión contra la referencia de cada
  caso. No hay número nuevo.

## Requisitos no funcionales

- `--jobs 8` tarda unos 42 s más por el tramo en serie (D3, D4). Se dice en el changelog.
- Ningún test cambia de umbral salvo el de D2.

## Casos límite

- El test del SSR sigue fallando en serie: se reporta (D4).
- La CI del tutorial 01 sigue en rojo por otra cosa: se reporta (D6).
- Un criterio de una spec cerrada no se cumplió: se queda en `[ ]` con su nota (D11).
- Una ficha con varios casos y veredictos distintos: el estado más bajo, con la nota (D13).
- E variable que cruza la superficie con el corte (cut-off): el mínimo es el del corte, y no avisa si no baja del
  umbral (D14).

## Fuera de alcance

- El tamaño del programa instalado: spec 051.
- El repaso de la guía de interfaz (037-01): spec 040.
- Las unidades de la variación con la profundidad (REP-10): spec 040.
- Unir las reglas de la validación y del cálculo (REP-04): spec 038.
- Correr el banco (032-07): spec 043.

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] La suite entera dos veces seguidas con `--jobs 8` sin fallos de reloj
- [ ] Todo texto nuevo con traducción española
- [ ] La tabla de las fichas, aprobada y copiada
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; las 14 entradas, marcadas
- [ ] Toda acción nueva en un menú (no hay ninguna prevista)
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D6: ¿se mira la CI esta vez?
- [NECESITA ACLARACIÓN] D9: ¿también `core.autocrlf=false` en este repositorio?
- [NECESITA ACLARACIÓN] D13: ¿escribe la sesión el estado en las fichas, con su OK a la tabla, o lo copia ella?
- [NECESITA ACLARACIÓN] D17: ¿rama corta para el congelado, o `main`?
