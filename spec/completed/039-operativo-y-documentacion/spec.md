# Spec 039 — Operativo y documentación

> **Hecha el 2026-12-31** (v0.0.197 y v0.0.198); D1–D17 quedan para la revisión de la propietaria.
>
> **Revisada y abierta el 2026-12-31** (v0.0.196) por encargo de la propietaria: «vamos a continuar con el desarrollo
> de la spec 039, evalúa el código existente y adapta la spec en función del estado actual del código, así como de la
> bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las tareas hasta completar la
> spec. […] al completarla mueve la spec, el plan y las task a "Completadas"».
>
> El borrador es del 2026-12-17 (completado el 2026-12-29; está en el historial de git). **Las decisiones D1–D17 se
> toman aquí sin una aprobación una a una, porque el encargo es completar la spec, y quedan para su revisión.** Las que
> cambian respecto al borrador:
> - **D14**: el aviso no compara el E mínimo con lo que E crece en el elemento (`r`), sino **los E de la ley en las
>   esquinas del elemento** (`c`). Medido: la idea del borrador no ve los elementos T3 ni los cuadriláteros. Umbral, 0.1.
> - **D10**: en `main`, sin rama corta (AGENTS.md: la rama, solo cuando ella la elige).
> - **D9**: no se toca `core.autocrlf`.
> - **D13**: la tabla se prepara; **en las fichas y en su índice no se escribe nada sin su OK**.
>
> Recoge 14 entradas de `spec/pendientes.md`: [006-09](../../pendientes.md#p-006-09),
> [008-09](../../pendientes.md#p-008-09), [010-14](../../pendientes.md#p-010-14), [011-14](../../pendientes.md#p-011-14),
> [017-01](../../pendientes.md#p-017-01), [017-18](../../pendientes.md#p-017-18), [020-15](../../pendientes.md#p-020-15),
> [022-02](../../pendientes.md#p-022-02), [032-05](../../pendientes.md#p-032-05), [033-01](../../pendientes.md#p-033-01),
> [037-09](../../pendientes.md#p-037-09), [INF-01](../../pendientes.md#p-inf-01), [INF-02](../../pendientes.md#p-inf-02) e
> [INF-04](../../pendientes.md#p-inf-04). Y, de la reproducción de los ejemplos del programa de referencia, **el aviso de
> E0 ≈ 0 con E variable** (hallazgo I-40, caso STR-25), que no tiene identificador REP.
>
> Ocho de las catorce (017-18, 033-01, 037-09, 032-05, INF-01, INF-02, 011-14 y 022-02) tenían ya el «sí» de la
> propietaria a su recomendación (`spec/plan-de-cierre.md`, §2.b).

## Lo que hay hoy (v0.0.196, mirado el 2026-12-31)

**Los tests que comparan con el reloj**

- El umbral del primer dibujo del caso 005 ya está en 1.5 s (`5f456f5`, 2026-12-30): **D2, hecha**.
- `test_api_analysis_v0013.py` ya va en el tramo en serie (`35147a1`): **D3, hecha**. Falta
  `test_gui_ssr_progress_v0028.py` (D4).
- `test_gui_bridge_v0015.py::TestBusy::test_an_edit_while_calculating` sigue con el túnel de tres fases, que puede
  acabar antes de que llegue la edición (D5).

**La CI y el entorno**

- **La CI está en verde en los tres sistemas**, con los tutoriales: corrida `wheels` 52934388739 (`fe75c3b`, v0.0.195,
  2026-12-31), Python 3.11 a 3.13 y los congelados. Leída con el OK del plan de cierre (§2.b, 032-05).
- **INF-02 está hecho** desde el 2026-12-14: `wheels.yml` llama a `platform.yml` una vez por sistema.
- **El benchmark** (`poc/benchmark.py`) guarda los hilos del entorno al llamar a `main()`, no los que había al cargar
  NumPy.
- **CRLF**: 146 archivos rastreados en la copia de trabajo, ninguno `.py`. En el índice están en LF.
- **El `~gr_slip2d-0.1.204.dist-info`** era del equipo anterior: en este PC no existe.
- **El congelado de los casos** en la misma corrida: Linux 527 MB, Windows 257 MB, macOS 118 MB; en local, 120 MB. El
  registro de PyInstaller dice por qué: en la CI corren los *hooks* de Matplotlib, que arrastra PIL, y su
  `qt_compat`, que elige PySide6. `poc/freeze/casos.py` no importa ninguno. El programa: Linux 642, Windows 329 y macOS
  373 MB.

**La documentación**

- Criterios `[ ]` en specs cerradas: 010 (5), 017 (6), 031 (6), 032 (1) y 037 (1; es 037-01, de la spec 040).
- E0 ≈ 0 está en el texto del diálogo «Variation with Depth», no en la ayuda.
- 63 fichas de `Referencias/Ejemplos/Casos_por_problema` tienen «Resultados comparados»; las 274 filas de su
  `00_INDICE.md` están en PENDIENTE. A STR-14 y STR-15 les falta el cierre de la 022 (v0.0.97).

**E variable casi nulo** (I-40)

- E se evalúa en cada punto de integración (`model/variations.py`, `point_values`) y solo se rechaza E ≤ 0. E > 0 y casi
  nulo pasa sin decir nada: el campo de la superficie oscila de nudo a nudo.
- La función única de reglas del arranque ya existe (`results/calculate.py`, `start_problems`; spec 038, D24): la
  validación y el arranque dicen lo mismo. No tiene avisos que no bloqueen.

## Las fuentes

- **Gibson (1967)** no está en la carpeta de bibliografía. El caso 052 usa la serie deducida de la capa
  (`spec/completed/020-complementos-ssr/comprobaciones/gibson.py`), que es la referencia externa de la medida de D14.
- **El umbral de D14 no tiene fuente publicada**: se fija midiendo, y se dice.
- Lo demás es operativo y no tiene fórmulas.

## Decisiones

**A. Los tests que comparan con el reloj**

- **D1. Las 14 entradas y el aviso, en cuatro partes**: A, el reloj; B, la CI y el entorno; C, la documentación; D, el
  aviso.
- **D2. El primer dibujo del caso 005, a 1.5 s.** Hecha el 2026-12-30.
- **D3. `test_api_analysis_v0013.py` al tramo en serie.** Hecha el 2026-12-30.
- **D4. `test_gui_ssr_progress_v0028.py` al tramo en serie**, entero: el runner no lo admite por test.
- **D5. `test_an_edit_while_calculating`, sin depender del reloj**: un cálculo que no acaba solo mientras dura el test
  (una reducción de resistencia con tolerancia fina), que el test espera a ver en `running` y cancela al final. Sin
  ganchos de prueba en el programa.

**B. La CI y el entorno**

- **D6. 032-05 se cierra** con la corrida 52934388739.
- **D7. INF-02 se cierra** sin hacer nada.
- **D8. El benchmark dice con cuántos hilos cargó NumPy.** Antes de importar NumPy, el módulo apunta los tres valores
  del entorno y si NumPy ya estaba cargado. El registro los guarda (`machine.threads_at_numpy_load`,
  `machine.numpy_loaded_before`); si no son todos «1», o NumPy ya estaba, el veredicto da un motivo y la medida no es
  válida. Sin dependencias nuevas.
- **D9. Los 146 archivos con CRLF, a LF**, una vez, en la copia de trabajo. No cambia ningún contenido del repositorio.
  No se toca la configuración de git: es de la propietaria.
- **D10. El congelado de los casos lleva exclusiones** (lo que arrastra Matplotlib y todo lo que `casos.py` no importa) y
  **la comprobación de cada congelado imprime sus carpetas más grandes**, en local y en la CI. El tamaño del programa
  es de la 051. La cifra de Linux solo se sabe cuando se suba.

**C. La documentación**

- **D11. Los criterios de la 010, la 017, la 031 y la 032** se marcan con su evidencia al lado. Uno que no se cumplió se
  queda en `[ ]` con su nota. La spec cerrada no se reabre: es documental.
- **D12. 020-15**: E0 ≈ 0 en el tema «Elastic materials, elements and mesh» de la ayuda, con su traducción; la memoria de
  la LU con varios estudios y el pool desde la entrada estándar, en `docs/motor/reduccion.md`.
- **D13. El estado de las fichas**: `comprobaciones/estado_fichas.md`, con una propuesta por ficha y su porqué, y las dos
  líneas de cierre para STR-14 y STR-15.
  - **VALIDADO**: un caso con referencia externa que cumple.
  - **CON DIFERENCIAS**: una comparación con otro programa, o un hallazgo aceptado.
  - **EN CURSO**: un caso parado o sin malla fijada.
  - Con varios casos, el estado más bajo, con la nota.

**D. El aviso de E casi nulo**

- **D14. E variable: el mínimo, junto al resultado, y un aviso por debajo de un umbral.**
  - **Siempre** (regla 12): para cada material con E variable, «lo que decide el resultado» dice el menor E en un punto
    de integración y dónde está. Necesita la malla: sin una malla vigente, la línea no sale.
  - **La medida del aviso**: `c`, el menor E de la ley en una esquina de un elemento entre el mayor de ese mismo
    elemento, en el peor elemento del material. Con `c < 0.1` se avisa.
  - **Por qué las esquinas**: los puntos de integración del T6 están en el centro de los lados y ven la superficie, pero
    el T3 tiene uno solo (su cociente siempre es 1) y los del Q4 y el Q8 quedan dentro (nunca bajan de 0.268), y los
    tres yerran también, hasta un 69 %, sin oscilar.
  - **Lo medido** (`comprobaciones/umbral_e0.py`, `umbral_e0.txt`: 171 corridas de la capa del caso 052, con T3, T6, Q4 y
    Q8, dos clases de malla, tres tamaños, ν = 0.3 y 0.495 y E0 de 10⁻⁴ a 100 kPa), sobre el error que la misma malla
    tiene con E0 = 100 kPa:
    - con c ≥ 0.1, el error añadido nunca pasa del 4.8 %;
    - todos los casos con más de un 5 % añadido tienen c ≤ 0.091; el peor, un 25 % en el asiento y una oscilación del
      177 %;
    - **hay falsos avisos**: con c < 0.1 el error añadido baja en algún caso hasta el 0.45 %. El aviso dice que la malla
      puede no resolverlo, no que el resultado esté mal.
  - Se aplica sobre los elementos activos en alguna fase. El corte (*cut-off*) y las tasas negativas entran solos:
    se usa el valor de la ley.
  - **El aviso no impide calcular**: `project_validate` y `analysis_run` lo dan en una clave nueva, `warnings`, con la
    misma función; `ready` no cambia. La ventana del cálculo lo dice al empezar, con su traducción.

**La forma**

- **D15. Dos versiones**: v0.0.197 (A y B) y v0.0.198 (C y D).
- **D16. No se toca** OGR-Core, OGR-GUI ni Slip2D, ni `rust/`.
- **D17. Todo en `main`**, en commits directos y sin push hasta que ella lo pida.

## Usuarios e historias

- H1: Como quien mantiene el programa quiero que un fallo de la suite sea del programa y no del equipo.
- H2: Como quien mide el rendimiento quiero que el registro del benchmark diga con cuántos hilos midió.
- H3: Como propietaria quiero una propuesta del estado de cada ficha, con su porqué, para aprobarla.
- H4: Como ingeniero quiero que el programa me avise si mi E variable es casi nulo donde la malla no lo resuelve, antes
  de leer un campo que oscila.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA corre en el tramo en serie `test_api_analysis_v0013.py` y `test_gui_ssr_progress_v0028.py`.
- RF-2: EL SISTEMA da por bueno el primer dibujo del caso 005 hasta 1.5 s, por `SLOWER` en la CI.
- RF-3: CUANDO un agente edita mientras se calcula, el test comprueba el rechazo con el trabajo en marcha, sin depender
  de lo que tarde.
- RF-4: CUANDO el benchmark mide, EL SISTEMA guarda los hilos con que cargó NumPy y si ya estaba cargado; SI no son uno,
  o ya lo estaba, ENTONCES la medida no es válida y lo dice.
- RF-5: EL SISTEMA congela `ogr-fem2d-casos` sin lo que no importa, y dice las carpetas más grandes de cada congelado.
- RF-6: MIENTRAS un material tenga E variable y el modelo una malla vigente, EL SISTEMA dice junto al resultado el menor
  E en un punto de integración y dónde está.
- RF-7: SI el cociente `c` de un material baja de 0.1, ENTONCES EL SISTEMA lo avisa al validar y al empezar el cálculo,
  con el material y el sitio, y calcula igual.
- RF-8: EL SISTEMA dice en la ayuda qué pasa con E ≈ 0 en la superficie.

## Validación numérica

Ningún número del programa cambia. La medida de D14 se hace contra la serie de Gibson de la capa. El test de la regla 7
usa el modelo del caso 052 con E0 = 10⁻⁴ (avisa) y 29.9 kPa (no avisa).

## Casos límite

- Malla vieja o ninguna: ni línea ni aviso; el arranque ya lo rechaza por eso.
- E ≤ 0 en un punto: sigue siendo un error (020, D13), y no hay aviso además.
- E ≤ 0 solo en una esquina, sin punto de integración: `c ≤ 0`, y avisa.
- Una región excavada desde la primera fase: no cuenta.
- El test del SSR vuelve a fallar en serie: se reporta, no se toca aquí.

## Fuera de alcance

- El tamaño del programa instalado: spec 051.
- El repaso de la guía de interfaz (037-01) y las unidades de la variación (REP-10): spec 040.
- Correr el banco (032-07): spec 043.
- Un aviso parecido para c variable: no se ha medido, y c = 0 en la superficie es un dato corriente.

## Criterios de finalización

- [x] Todos los RF con su test en verde (la tabla de abajo)
- [x] La suite entera dos veces seguidas con `--jobs 8` sin fallos de reloj: la de la v0.0.197 y la de la v0.0.198
- [x] Todo texto nuevo con traducción española
- [x] La tabla de las fichas, preparada para su OK; aprobada y copiada el 2026-12-31
- [x] Lo que queda fuera, anotado en `spec/pendientes.md`; las 14 entradas, resueltas
- [x] La carpeta, en `spec/completed/`, con las rutas que la citan

## Los RF, uno a uno

| RF | Qué lo comprueba |
|---|---|
| RF-1 | la cabecera `SERIAL_LANE` de los dos archivos; la suite dice cuáles corren en el tramo en serie |
| RF-2 | `test_gui_interpret_v0015.py` (hecho antes de abrirla, `5f456f5`) |
| RF-3 | `test_gui_bridge_v0015.py`, `TestBusy`: 20 de 20 con la suite corriendo a la vez |
| RF-4 | `test_benchmark_v001.py`, `TestWhatNumpyLoadedWith` |
| RF-5 | `test_freeze_v0197.py`, y el congelado hecho y corrido en local; la cifra de Linux, leída el 2027-01-01: de 527 a 232 MB (039-01) |
| RF-6 | `test_young_warning_v0198.py`, `TestTheProfile` y `TestItIsSaid` |
| RF-7 | `test_young_warning_v0198.py`, `TestItIsSaid` y `TestTheWindow` |
| RF-8 | `test_help_v0145.py` (cada texto de la ayuda, con su traducción) |
