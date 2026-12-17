# Plan de implementación — Spec 009, reducción de resistencia al corte (SSR)

> **Aprobado por la propietaria (2026-12-05)**, con D1–D17 de `spec.md`.
> Cuatro partes (D17), **todas en `main`**: una ley reducida es otra fila de la tabla de materiales y
> no toca `rust/`. **A, v0.0.26**, el SSR en el motor; **B, v0.0.27**, el modelo, el archivo, las
> operaciones, el `.h5` y el cálculo; **C, v0.0.28**, la interfaz; **D, v0.0.30** (la v0.0.29 fue la parte del
> solver de la spec 011, D17), los casos medidos y el cierre. Si una tarea acaba necesitando cambiar Rust, se para y se propone la rama
> corta `dev/…` (AGENTS.md).

## Enfoque

0. **T0, antes de programar.** El OK de D1–D17; las fuentes bajadas, ordenadas en la bibliografía;
   las que faltan, pedidas a la propietaria. Después, **los seis casos escritos antes de medir**
   (`caso.md` y `esperado.json`, la malla a `null`, en `PENDING`), en un commit propio: no
   necesitan código.
1. **Parte A, v0.0.26: el SSR en el motor.** Primero lo que no cambia ningún número: las reglas de
   reducción (D5, D6, D8, D10) como funciones puras, cada una contra su fuente; la búsqueda (D1, D2)
   como función pura sobre un oráculo «converge sí o no», probada con oráculos de mentira. Después
   la prueba en el motor (D4): resolver otra vez la fase del SSR desde el estado guardado, con las
   leyes reducidas y las tensiones de partida devueltas a la superficie reducida. Por último las
   identidades en modelos pequeños, con la referencia y con Rust. **Aquí se mide lo que D4 deja
   abierto** (la norma del criterio en una fase que no cambia nada) antes de seguir.
2. **Parte B, v0.0.27: el modelo, los resultados y las operaciones.** La casilla, los ajustes y las
   áreas en el modelo y en el archivo (versión 4); su validación; la traducción (las leyes
   reducidas, la máscara de las áreas, lo que decide el resultado); las operaciones; el grupo
   `/ssr` del `.h5`; el SSR dentro de `calculate`, con su progreso y su parada; el informe. Los
   constructores de los modelos de los casos.
3. **Parte C, v0.0.28: la interfaz.** El diálogo del SSR, la casilla en el de materiales, la
   herramienta de las áreas, el progreso por prueba, el selector de prueba, los vectores de
   desplazamiento y la curva. La lista por componente de `spec/constitution/guia-de-interfaz.md`.
4. **Parte D, v0.0.30: los casos y el cierre.** Los estudios de malla, los casos en el banco, las
   medidas de ψ = 0 que pide D7, el coste para la 011, las fichas, la 010 y el plan de desarrollo
   al día.

El bucle de pruebas vive en Python, sobre `solve_stage` (Rust sigue haciendo el trabajo por punto,
una llamada por iteración); el bucle en Rust es de la 011.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/laws.py` (`replace`), `mohr_coulomb.py`, `drucker_prager.py`, `hoek_brown.py` | La copia de una ley con otros parámetros; DP calcula η, ξ y η̄ de c, φ, ψ y su ajuste | Las leyes reducidas (D5, D6, D8, D10), sin tocar el motor |
| `engine/reference/solver.py` (`solve_stage`, `INCREMENT_FAILURES`, `reached`, `smallest`), `engine/analysis.py` (`stages`, `same_data`) | El criterio de colapso de la 007; el estado de fase en fase; el estado frágil | Cada prueba (D3, D4) |
| `interface.Prepared.update(start, du, states)` con du = 0 | La integración de todos los puntos con un incremento nulo | Devolver las tensiones de partida a la superficie reducida (D4) |
| `results/store.py`, `results/calculate.py`, `results/queries.py`, `results/recovery.py` | El `.h5` por fases, la escritura atómica, el progreso, la recuperación | El grupo `/ssr` y los campos de cada prueba (D14) |
| `results/quantities.py` (`gamma_max`, `u`) | La deformación de corte máxima y el desplazamiento | El dibujo por defecto de una prueba y la curva |
| `ogr_ui.xy_chart` (OGR-GUI `v0.2.0`) | El gráfico x–y de la suite | La curva F–desplazamiento (RF-11); si no basta, se pide a OGR-GUI |
| `model/edit.py`, `model/ogr_file.py`, `api/ops/*`, `api/registry.py` | La edición pura, el archivo, las operaciones que también salen por la línea de órdenes y el MCP | `Material.ssr`, `SsrSettings`, `SsrArea` (D15) |
| `tests/_cases_model.py` (`model_footing`), las mallas y los dominios de los casos 013 y 014 | La zapata desde el modelo con su familia de mallas | Los casos 016 y 017, con presión en lugar de asiento |
| `validacion/banco.py` | El banco de los casos que tardan | Los casos del SSR |
| Shapely (ya dependencia) | Intersección de polígonos | Qué elementos quedan enteros fuera (o dentro) de un área (D12) |
| Los casos 001 y 004 de OGR Slip2D, su `.ogr` y su servidor MCP | La geometría de ACADS 1(a) y de Arai y Tagyo ej. 1; el FS de equilibrio límite en el mismo modelo | Los casos 020 y 021 y su comparación independiente |

## Archivos que se tocan

**Parte A (v0.0.26)**

| Archivo | Qué | RF / D |
|---|---|---|
| `engine/reference/reduction.py` (nuevo) | `reduced(law, factor)`: la regla de cada ley, con su fuente en el docstring; Hoek-Brown, `NotReducible` con su motivo | RF-6, RF-7, D5, D6, D8, D9, D10 |
| `engine/strength_reduction.py` (nuevo) | `Settings` (modo, estimación, paso, tolerancia, factor final, límites, pruebas); `search(converges, settings)` y `sweep(…)` puras; `Trial` y `Result`; `run(model, stage, reduce, elastic, settings, variant, progress, should_stop)` | RF-1 a RF-5, D1, D2, D4 |
| `engine/reference/solver.py` | `solve_stage(…, project_start=False)`: con él, las tensiones de partida pasan antes por la ley (du = 0) y la carga de la fase se mide desde ellas | D4 |
| `engine/analysis.py` | Resolver **una** fase desde un estado dado, aunque sus datos sean los de la anterior, para las pruebas; las fases normales, igual (bit a bit) | D4 |
| `docs/motor/reduccion.md` (nuevo), `docs/motor/convergencia.md` | El algoritmo, las reglas y su fuente, el estado de partida, los límites; lo que se midió de la norma del criterio | RF-13 |
| `tests/test_reduction_rules_v0026.py`, `test_ssr_search_v0026.py`, `test_ssr_trial_v0026.py`, `test_ssr_identities_v0026.py` (nuevos) | Reglas, búsqueda, prueba, identidades; Rust igual a la referencia | RF-1 a RF-7 |

**Parte B (v0.0.27)**

| Archivo | Qué | RF / D |
|---|---|---|
| `model/model.py` | `Material.ssr`; `SsrSettings`; `SsrArea`; `Model.ssr`, `Model.ssr_areas`; reglas nuevas (`ssr`, `ssr_area`) en `RULES`, con su frase en `gui/problems.py` | RF-12, D11, D12, D15 |
| `model/ogr_file.py`, `docs/modelo/formato.md` | Versión 4, que lee la 3 (sin SSR, todo marcado) | D15 |
| `model/edit.py`, `model/fingerprint.py` | Las ediciones puras; la huella con el SSR | D15 |
| `model/translate.py`, `model/report_messages.py` | La máscara de reducción por material y la de las áreas por elemento; `deciding_values` del SSR (ajustes, reglas, reducidos y no, áreas, avisos de D7 y D10) | RF-6, RF-8, RF-9, regla 12 |
| `api/ops/analysis.py`, `api/ops/model.py`, `docs/operaciones/catalogo.md` | `ssr_configure`, `ssr_area_set`, `ssr_area_delete`; `material_set` con `ssr`; `analysis_run` con el SSR | RF-12 |
| `results/store.py`, `docs/resultados/formato.md` | El grupo `/ssr`: atributos, tabla de pruebas, campos de cada prueba convergida (como una fase, con su recuperación); un `.h5` sin él se lee como antes | RF-10, D14 |
| `results/calculate.py`, `results/queries.py`, `results/table.py`, `api/ops/results.py` | El SSR después de las fases; el progreso por prueba; las consultas y la tabla de una prueba; `results_summary` con el factor | RF-10, RF-13 |
| `report/info.py`, `gui/i18n/es_report.py` | El factor, el intervalo, la tabla de pruebas y lo que lo decide | regla 12 |
| `tests/_cases_model.py` | Los constructores de los modelos de los casos 016 a 021 | D16 |

**Parte C (v0.0.28)**

| Archivo | Qué | RF / D |
|---|---|---|
| `gui/dialogs/ssr_settings.py` (nuevo), `gui/dialogs/materials.py` | Análisis › Reducción de resistencia…; la casilla «Aplicar el SSR» por material | RF-12 |
| `gui/canvas/tools.py`, `gui/canvas/marks.py`, `gui/menus.py` | Dibujar, editar y borrar áreas de búsqueda o de exclusión; su menú | RF-9, regla 3 |
| `gui/compute_window.py` | El progreso por prueba (factor, converge o no, intervalo) | RF-13 |
| `gui/interpret/window.py`, `results/drawing.py` | El selector de prueba; los vectores de desplazamiento; el dibujo de las áreas con el resultado | RF-9, RF-11, D14 |
| `gui/interpret/ssr_curve.py` (nuevo) | La curva F–desplazamiento máximo, convergidas y no, el crítico marcado | RF-11 |
| `gui/i18n/*`, `gui/help/` | Textos y ayuda | regla 2 |

**Parte D (v0.0.30)**

| Archivo | Qué | RF / D |
|---|---|---|
| `validacion/casos/016-…` a `021-…` | `modelo.ogrfem2d`, la malla del estudio en `esperado.json` | D16 |
| `validacion/banco.py` | `run_model_ssr` | D16 |
| `spec/completed/009-…/comprobaciones/` | Los estudios de malla, las medidas de D7, el coste | D7, D16 |
| `spec/completed/010-…/spec.md`, `spec/constitution/plan_de_desarrollo.md`, `roadmap.md` | `TI-GRAV` a la 010; SLP-12; lo que salió distinto | D13 |

## Decisiones de diseño

- **Las reglas, puras (D5, D6, D8, D10).** `reduced(law, F)` devuelve `law.replace(…)`:
  Mohr-Coulomb, c/F, arctan(tan φ/F), arctan(tan ψ/F), σt/F, y lo mismo en los residuales;
  Drucker-Prager, c, φ y ψ igual y la ley recalcula su ajuste (sus η, ξ y η̄ son propiedades de c,
  φ, ψ y `fit`); la elástica, ella misma; Hoek-Brown, `NotReducible`. Con F = 1 la ley es la misma,
  bit a bit. Cada copia pasa por la validación del motor (`engine/model.py`): con estas reglas
  ψ_F ≤ φ_F, ψ_F ≤ φ_r,F y σt_F < c_F cot φ_F se cumplen solas, y un test lo comprueba.
- **La búsqueda, sobre un oráculo (D1, D2).** `search(converges, settings)` solo pregunta
  «¿converge con F?» y devuelve el factor, el intervalo, la razón de parar (`found`, `upper_bound`,
  `none_converged`, `trials_exhausted`) y las pruebas en orden. Los factores salen de las sumas y las
  mitades de D1 sin redondear (el programa de referencia redondea a 0.01; aquí no hace falta), y la
  misma secuencia de respuestas da la misma secuencia de factores. El barrido (D2) es otra función
  con la misma salida.
- **Varios procesos (D18).** `search(converges_many, settings, width=W)`: el oráculo recibe una
  tanda de factores y devuelve sus respuestas. La búsqueda recorre su propio árbol de decisión: con
  el estado actual (los dos extremos conocidos y la fase, acotar o bisecar), enumera las pruebas de
  los siguientes niveles hasta llenar W, las pide juntas y avanza por el camino de las respuestas;
  las que quedaron fuera del camino se descartan. La tabla son las del camino, en el orden de la
  serie: con W = 1 es la búsqueda de siempre, y el resultado no depende de W. `run` hace el oráculo
  con un pool del núcleo (cada prueba, su proceso; el estado de partida y la entrada del motor, una
  vez por proceso). El ajuste es `Settings.cpu_percent = 50` del modelo, fuera de la huella.
- **La prueba en el motor (D4).** `strength_reduction.run` resuelve las fases anteriores a la del
  SSR una vez (en el programa, ya las resolvió `calculate`, que le pasa el estado), y para cada F:
  copia la entrada del motor con una lista de materiales ampliada (por cada material, su copia
  reducida si está marcado; por cada material con elementos fuera del área, su copia elástica) y
  `element_material` reasignado; y resuelve **esa fase** desde el estado guardado, con
  `project_start=True`, aunque sus datos sean los de la anterior. `project_start` llama a
  `prepared.update(start, 0, states)`: la tensión de cada punto vuelve a su superficie reducida
  (Ugai 1989), y la carga de la fase se mide desde esas tensiones, así que el desequilibrio entra
  por escalones. Las marcas frágiles no las toca (las pone el solver al converger, 008 D5 bis). Una
  prueba que no converge deja su fila (`reached`, `smallest`, sus incrementos), no sus campos.
- **La norma del criterio en una prueba.** El criterio de la 007 divide por la norma de la carga de
  la fase. En una prueba con el peso desde cero (los taludes de esta spec) es el peso, como en el
  cálculo normal. En una fase que no cambia nada (un campo constante y nada más), la carga es solo
  el desequilibrio de devolver las tensiones: la tolerancia relativa a él es muy estricta, y con un
  F cercano al que no plastifica nada, puede ser redondeo (`NoLoadError`: la prueba converge sin
  resolver nada, que es lo correcto). **Se mide en la T5 antes de decidir nada** (regla 6); si hace
  falta otra norma, se propone con la medida.
- **La fase del SSR.** Por defecto la última; puede ser otra, y las posteriores se calculan como
  siempre (sin reducir). `calculate` resuelve todas las fases, las escribe, y después hace el SSR
  con el estado del final de la fase anterior a la suya, que guarda en memoria al pasar. **Si la
  fase del SSR (o una posterior) no converge sin reducir, el SSR se hace igual** (F < 1: solo
  necesita el estado del final de la anterior; caso 016, variante b); si no converge una anterior,
  no hay estado del que partir, y se dice.
- **El `.h5` (D14).** `/ssr`, opcional y sin cambiar `format_version`: atributos (fase, modo,
  ajustes, factor, intervalo, razón de parar), la tabla de pruebas (factor, converge, `reached`,
  `smallest`, desplazamiento máximo, iteraciones, incrementos, segundos) y `/ssr/trials/NNNN` con
  los campos de cada prueba convergida, en el mismo formato que `/stages/NNNN` (desplazamientos,
  tensiones, estado, modo, recuperados). La huella del modelo cubre el SSR (D15): un SSR con otros
  ajustes deja el resultado obsoleto.
- **El desplazamiento de una prueba** es el de la fase del SSR desde su principio
  (`solve_stage` empieza en cero); la curva usa su máximo en todo el modelo.
- **Las áreas (D12).** Un polígono cerrado con su clase, guardado aparte de los contornos, que no
  pasa al mallador. En `translate`: un elemento está **entero fuera** si su triángulo (con sus lados
  curvos aproximados por sus seis nudos en T6) no corta el interior del polígono, y **entero dentro**
  si está contenido en él. La máscara se calcula sobre la malla guardada y va con el resultado
  (cuántos elementos pasan a elásticos).
- **El modelo (D15).** `Material.ssr: bool = True`; `SsrSettings(active=False, stage=None, mode,
  initial=1.0, step=0.5, tolerance=0.01, final=2.0, f_min=0.01, f_max=100.0, max_trials=40)`, con
  `stage=None` la última; `SsrArea(id, kind, vertices)`. Los valores por defecto se escriben en el
  archivo (regla 12). La versión 3 se lee con el SSR inactivo y todo marcado. «Procesadores a usar»
  (D18), un entero de 1 a 100 con los ajustes del cálculo, por defecto 50, guardado y fuera de la
  huella.

## Formulación

| Qué | Fuente | Dónde | Estado |
|---|---|---|---|
| Definición del factor, c/F y arctan(tan φ/F) | Griffiths y Lane (1999), ecs. (4)–(5) | pág. 390 (PDF 4; página = PDF + 386) | **Leído** (2026-12-05) |
| La misma reducción | Matsui y San (1992), ec. (2); Ugai (1989), ec. (4) | pág. 60; pág. 190 | **Leído** por la búsqueda sobre la imagen (escaneado; Ugai en japonés) |
| Rotura de cada prueba: no convergencia | G&L, pág. 391; dSN §7.5.3, pág. 251 (el de la 007) | — | **Leído** |
| Cada prueba, un análisis independiente; el peso de una vez; el factor no cambia con la forma de cargarlo | G&L, págs. 390 y 392, fig. 3 | — | **Leído** |
| El factor como máximo λ con solución; monotonía | Sysala et al. (2021), §3, lema 3.1 | arXiv 2101.01005 | Leído por la búsqueda; **se lee sobre la página en la T2** |
| Dilatancia, arctan(tan ψ/F); la alternativa ψ fijo hasta φ_F | Sysala et al. (2021), ecs. (2.1) y (2.2) | pág. 5 | Ídem, **T1** |
| Subida y bisección | Farnsworth (2015), pág. 14; Dawson et al. (1999), a través de la documentación de Itasca | — | Farnsworth, **leído** por la búsqueda; Dawson, **no conseguido** |
| Devolver a la superficie reducida una tensión que queda fuera | Ugai (1989), fig. 1 | pág. 190 | Leído por la búsqueda (japonés); **se mira la figura en la T4** |
| Ajuste de Drucker-Prager en deformación plana | Drucker y Prager (1952), ec. (10); dSN (6.122)–(6.124), (6.162)–(6.166) | DP 1952, p. 159; dSN págs. 166–169, 177 | **Leído** (spec 008) |
| Reducción de la tracción | — | — | **Sin fuente** (D5): decisión propia, dicha con el resultado |
| Reducción del residual | — | — | **Sin fuente** (D10): decisión propia, con aviso |
| Hoek-Brown en el SSR | Hammah et al. (2005), ecs. (6)–(9); Benz et al. (2008) | — | Hammah, **leído**; Benz, **no conseguido** (D9) |
| Carga límite de Prandtl, φ = 0: (2 + π) c | dSN §7.5.4, ec. (7.178); Davis y Selvadurai (2002), ec. (5.33) | dSN págs. 252–255 | **Leído** (caso 013); Davis y Selvadurai, **en la T7** |
| N_c(φ) de Prandtl para la ecuación de F del caso 017 | dSN (8.150) da 14.8 con φ = 20°; la expresión en φ, Davis y Selvadurai (2002), cap. 5 | — | **Por leer sobre la página en la T7**, antes de escribir el `esperado.json` |
| Taylor (1937), 1.47 (arcilla, D = 2, cu/γH = 0.25) | G&L, figs. 7 y 10 | págs. 395–396 | **Leído** (de segunda mano: Taylor no está) |
| Bishop y Morgenstern (1960), 1.380 (2:1, φ = 20°, c/γH = 0.05, D = 1) | G&L, tabla 2 y fig. 4 | pág. 392 | **Leído** (de segunda mano) |
| ACADS 1(a): árbitro 1.00, media 0.991 | Giam y Donald (1989), a través del caso 001 de OGR Slip2D | — | Leído por Slip2D; **se relee su `caso.md` en la T7** |
| Arai y Tagyo (1985) ej. 1: Bishop 1.451 | El caso 004 de OGR Slip2D | — | Ídem |

**Convenio**: el del motor (tracción positiva). Las reglas solo tocan parámetros (c, φ, ψ, σt), que
no tienen signo; F es adimensional y el motor lo recibe dentro de las leyes, no como un número
aparte.

## Casos

Lo que dicen las fichas y lo que hay que fijar antes de medir (la ficha no es fuente):

| Caso | Geometría y material | Lo que la ficha no da y se fija aquí | Malla y estudio |
|---|---|---|---|
| 016 (SLP-21) | La zapata del 013 (medio dominio de 30 × 30, b = 3) con **presión** uniforme en lugar del asiento; c = 0.1 MPa, φ = ψ = 0, sin peso. Dos variantes: q = q_c y q = 1.25 q_c | E y ν, los del 013; la presión en una fase | La familia del 013 (h = 0.5, 0.25, 0.125) y otra con otro crecimiento; la identidad F · q = q_lim con la carga límite por escalones de la misma malla |
| 017 | La del 014, φ = ψ = 20°, con q = q_lim/1.5 (y q_lim/1.25) | Ídem | La familia del 014 |
| 018 (G&L ej. 3) | 2:1, H, D = 2 (base a 2H bajo la cresta), cresta y pie de 2H, cu/γH = 0.25, φu = 0 | E = 1e5 kPa y ν = 0.3 (los «nominales» de G&L, pág. 390); contornos: rodillos verticales en los lados y base fija (G&L, ej. 1) | Dos familias; el factor con tres mallas |
| 019 (G&L ej. 1) | 2:1, D = 1 (el pie en la base, sin cimiento), coronación de 1.2H y talud de 2H en horizontal (fig. 1; corregido en la T0b: no hay «pie de 2H»), φ = 20°, c/γH = 0.05, **ψ = 20°** | Ídem | Ídem. **ψ = 0 medido aparte** (D7) |
| 020 (SLP-01) | ACADS 1(a), del `.ogr` del caso 001 de Slip2D: c = 3 kPa, φ = 19.6°, γ = 20 | E, ν, ψ (asociado), las restricciones (los lados restringidos en x y la base fija, como G&L; superficie libre) | Ídem; Slip2D en el mismo modelo |
| 021 (SLP-10) | Arai y Tagyo ej. 1, del `.ogr` del caso 004 de Slip2D: c = 41.65 kPa, φ = 15°, γ = 18.82, sin agua | Ídem | Ídem |

Las tolerancias se escriben en cada `caso.md` antes de medir, con su porqué (spec, «Validación
numérica»). En todos, la tolerancia de la búsqueda es 0.002 y **el intervalo final entero** tiene
que caer dentro de la tolerancia del caso. Con los mismos modelos se miden, sin criterio, las
iteraciones (50 y 200) y las particiones (4 y 8), para ver cuánto mueven F.

## Anomalías que se vigilan (regla 6)

- Que la primera prueba (F = 1) de una fase con carga no sea **bit a bit** la fase calculada sin
  SSR: debe serlo (las leyes con F = 1 son las mismas y no hay nada que devolver).
- Que devolver las tensiones de partida mueva algo en un estado que ya estaba dentro de la superficie
  reducida: no debe.
- Que una prueba no converja por robustez sobre la meseta (lo de las zapatas finas de 013 y 014)
  y no por colapso: se ve en la curva (sin salto de desplazamiento) y en `reached`; se reporta antes
  de tocar nada.
- Que el intervalo final de un caso no sea monótono (una prueba converge por encima de otra que no):
  contradiría la monotonía (Sysala et al. 2021, lema 3.1) y sería un fallo del criterio, no de la
  búsqueda.
- Que F cambie con las iteraciones o las particiones más que la tolerancia de su caso.
- Que una ley reducida no pase la validación del motor (no debe, con las reglas de D5, D6, D8, D10).
- Que el coste de un SSR fino deje los casos fuera del banco (más de una hora): se mide y se
  reporta a la 011.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Reglas: c/F, arctan(tan φ/F), arctan(tan ψ/F), σt/F y los residuales, contra las expresiones escritas en el test; F = 1 bit a bit; la copia reducida pasa la validación; DP reajustado igual a reajustar a mano con (6.124); Hoek-Brown rechazado con su motivo | D5, D6, D8, D9, D10 |
| A | Búsqueda con oráculos de mentira (un umbral F*): sube, baja, biseca, para con la tolerancia, da el mayor convergido y el intervalo; F* > f_max, cota inferior; F* < f_min, sin factor; las pruebas agotadas; el barrido; cada ajuste mueve la secuencia | D1, D2, RF-4, regla 7 |
| A | La prueba: F = 1 igual a la fase normal; el orden de las pruebas no cambia ninguna; una tensión fuera de la superficie reducida vuelve a ella; una fase sin cambios se resuelve en la prueba; las marcas frágiles de partida siguen; una prueba que no converge no deja campos | D4, RF-5 |
| A | Identidades en una zapata de Tresca gruesa: escala (c/k → F/k), semejanza, MC asociado = DP en deformación plana, material no marcado y elástico, área que contiene el mecanismo; Rust igual a la referencia | RF-6, D8, D11, D12 |
| B | El archivo: la versión 3 se lee sin SSR; la 4 guarda y lee la casilla, los ajustes y las áreas; la huella cambia con cada uno | D15 |
| B | Las operaciones: argumento desconocido o fuera de rango, error con su nombre; un paso de deshacer; el censo de operaciones | RF-12 |
| B | La validación: Hoek-Brown marcado, áreas mezcladas, fase que no existe, ningún material que reducir, cada uno con su regla y su frase | RF-7, D9, D12 |
| B | La máscara de las áreas: un elemento cortado sigue plástico; uno entero fuera pasa a elástico; la exclusión, al revés | D12 |
| B | El `.h5`: `/ssr` escrito y leído; un `.h5` de la v0.0.25 se lee como antes; un SSR cancelado deja las fases | D14 |
| B | `calculate` con SSR: la misma tabla bit a bit con progreso y sin él; los avisos en `deciding_values` (censo) | RF-13, regla 12 |
| C | Los censos de traducción y de menús; el diálogo lee del modelo y aplica por su operación; el selector de prueba dibuja la que toca; la curva lleva todas las pruebas | RF-11, reglas 2 y 3 |
| D | Los casos 016 a 021 en el banco; en la suite, que el banco los corre con su función y que una malla gruesa no cumple | D16 |

Cada test lleva su cabecera (qué invariante protege) y tiene dientes: una mutación sistemática por
invariante (`{etiqueta: (archivo, texto, sustituto)}`), anotada en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| Con ψ < φ el SSR da un factor bajo por robustez (007, RF-8) | Los casos de cierre son asociados (D7); ψ = 0 se mide en 019 y en el talud de Tschuchnigg y se reporta a la 011 |
| Sobre la meseta, una prueba no converge con mallas finas (013, 014) | La curva y `reached` lo enseñan; la malla de cada caso se elige con su estudio, y el hallazgo va a la 011 |
| La norma del criterio en una fase sin carga propia (D4) | Se mide en la T5 antes de seguir |
| El coste: seis a quince pruebas por SSR | Los casos en el banco; la suite con mallas gruesas; el coste anotado para la 011 |
| El SSR frente al equilibrio límite (019 a 021) no tiene por qué coincidir | La tolerancia, justificada en cada `caso.md` antes de medir; Slip2D al lado como comparación |
| El triángulo de seis nudos frente a los cuadriláteros de G&L | Estudio de malla con dos familias (memoria «barrer los bordes de la malla»); los cuadriláteros son de la 021 |
| Un formato nuevo del `.ogrfem2d` (versión 4) | La 3 se sigue leyendo; los modelos de los casos 005 a 015 se leen y se reescriben en el censo de la suite |
