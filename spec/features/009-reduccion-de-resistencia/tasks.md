# Tareas — Spec 009, reducción de resistencia al corte (SSR)

> **Aprobadas por la propietaria (2026-12-05)**, con D1–D17 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada una:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas
(`{etiqueta: (archivo, texto, sustituto)}`), anotadas aquí. Las tareas de interfaz cierran además
con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar
`rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas aprobados**, con D1–D17, en un commit propio. Las fuentes bajadas el
  2026-12-05 (`Referencias/Bibliografia/Por ordenar/`, 13 archivos), identificadas, movidas a
  `07_Reduccion_de_resistencia/` y anotadas en `00_LEEME.md`, con el OK de la propietaria. A la
  propietaria, las que faltan (spec, «Fuentes por conseguir»), con su cita y su DOI.

  *Hecho cuando:* la propietaria ha dado el OK y las decisiones están anotadas como aprobadas en
  `spec.md` y `plan.md`; `plan_de_desarrollo.md` («Spec 009») dice lo que sale y lo que se mueve
  (SLP-12 y `TI-GRAV` a la 010; Hoek-Brown fuera, D9).

  *Hecho (2026-12-05)*: OK de la propietaria; las 13 fuentes, en
  `Bibliografia/07_Reduccion_de_resistencia/` con su ficha en `00_LEEME.md` («07» y «Por conseguir
  (spec 009)»); `plan_de_desarrollo.md` al día.
- [x] T0b. **Los seis casos escritos antes de medir** (D16): `caso.md` y `esperado.json` de 016 a
  021, con la fuente, el valor esperado y cómo se calcula, la tolerancia y su porqué, las
  comparaciones (el intervalo final entero dentro), el dominio, el material, los ajustes del
  cálculo y del SSR (tolerancia de búsqueda 0.002), la malla a `null` y el estudio por hacer
  (dos familias). En `PENDING`. Antes, sobre la página: la expresión de N_c(φ) (Davis y Selvadurai
  2002, cap. 5) para la F del 017; las figuras 7 y 10 y la tabla 2 de G&L para 018 y 019; los
  `caso.md` de los casos 001 y 004 de Slip2D para 020 y 021.

  *Hecho cuando:* los seis casos están en un commit propio, antes de cualquier medida, y el test de
  los casos los reconoce como pendientes.

  *Hecho (2026-12-05)*: `validacion/casos/016` a `021`, en `PENDING` de
  `tests/test_validation_cases_v001.py` (mutaciones: quitar uno de `PENDING` o fijarle la malla,
  2 de 2 detectadas). Sobre la página: las figs. 1, 6 y 7 de G&L renderizadas (el ej. 1 no tiene
  pie: D = 1; el ej. 3 no dice sus contornos, y se toman los del ej. 1); la N_c del 017, la del
  caso 014 (Davis y Selvadurai, ecs. 5.32–5.35), y su F por bisección (1.219548 y 1.112243); los
  `caso.md` de los casos 001 y 004 de Slip2D. Decidido al escribirlos: los taludes, con los ajustes
  del cálculo de defecto del modelo (el resultado del usuario) y su sensibilidad medida sin
  criterio; malla uniforme en dos familias intercaladas; 018 con su estudio de dominio (Taylor es
  para plataformas sin fin); en 016, la identidad F_a q_a = F_b q_b (0.5 %) en lugar de la carga
  límite por escalones, que va a la suite (T6). No dicen `"se_corre_en": "banco"` hasta tener
  malla y runner (`test_bench_v0020` exige que el banco corra todo caso que lo diga).

## Parte A — v0.0.26: el SSR en el motor

- [x] T1. **Las reglas de reducción** (D5, D6, D8, D9, D10): `engine/reference/reduction.py`.
  Antes, Sysala et al. (2021), ecs. (2.1) y (2.2), sobre la página. Empieza
  `CHANGELOG_v0.0.26.md` y `docs/motor/reduccion.md`.

  *Hecho cuando:* cada regla contra su expresión escrita en el test (MC pico y residual, tracción,
  dilatancia, DP reajustado frente a (6.124) a mano); F = 1, la misma ley bit a bit; toda copia
  reducida pasa la validación del motor en un barrido de F de 0.01 a 100; Hoek-Brown, rechazado con
  su motivo. Mutaciones: cada regla con otra (c sin dividir, φ dividido en vez de tan φ, ψ sin
  reducir, σt sin reducir, residual sin reducir, DP con η dividido).

  *Hecho (2026-12-05, v0.0.26)*: `reduced(ley, F)`, `docs/motor/reduccion.md`; 11 tests, 12
  mutaciones detectadas. Sysala ec. (2.1), sobre la página (pág. 5 de arXiv). **Hallado**: con
  F < 1, σt/F quedaba por encima del vértice, que no se mueve ((c/F) cot φ_F = c cot φ), y el motor
  rechazaba la copia; reportado antes de corregir, y la propietaria eligió σt / max(F, 1) (D5,
  corregido). DP con η dividido no se puede escribir como mutación (η es una propiedad de φ): el
  test compara η, ξ y η̄ con (6.124) a mano y con η/F.
- [x] T2. **La búsqueda y el barrido** (D1, D2): `search` y `sweep` puras en
  `engine/strength_reduction.py`, con `Settings` y sus valores por defecto. Antes, el lema 3.1 de
  Sysala et al. (2021) sobre la página.

  *Hecho cuando:* con oráculos de umbral F* conocido: sube de 0.5 en 0.5, baja a la mitad, biseca
  hasta ≤ tolerancia, da el mayor que converge y el intervalo; F* > f_max (cota inferior), F* <
  f_min (sin factor), pruebas agotadas (el intervalo alcanzado), cada una con su razón; el barrido
  da todas sus pruebas; la misma secuencia de respuestas, la misma de factores; cada uno de los
  siete ajustes mueve la secuencia (regla 7). **Con anchura W (D18)**: la búsqueda pide las pruebas
  por tandas de como mucho W, adelantando su árbol; para W de 1 a 16 y oráculos de umbral al azar, el
  camino, el factor, el intervalo y la razón son los de W = 1, y las rondas bajan con W. Mutaciones:
  el crítico como el menor que no converge, la parada con < en vez de ≤, la bajada con un paso fijo,
  el límite de pruebas sin mirar, una tanda mayor que W, una prueba adelantada que entra en la tabla.

  *Hecho (2026-12-05, v0.0.26)*: `engine/strength_reduction.py`; 17 tests, 7 mutaciones
  detectadas. El lema 3.1 de Sysala, sobre la página (pág. 6), demostrado para la ley asociada.
- [x] T3. **Resolver una fase desde un estado dado** (D4): en `analysis`, una fase sola desde las
  tensiones, desplazamientos y estado guardados, aunque sus datos sean los de la anterior.

  *Hecho cuando:* una fase resuelta así es bit a bit la de `analysis.stages` (casos 002 y 008, con
  la referencia y con Rust); una fase sin cambios se resuelve si se pide; las fases normales, bit
  a bit como antes (huella de los casos 001 a 015).
- [x] T4. **Las tensiones de partida, a la superficie reducida** (D4): `solve_stage(…,
  project_start=True)`. Antes, la figura 1 de Ugai (1989).

  *Hecho cuando:* un punto fuera de la superficie reducida vuelve a ella (f = 0 a 1e-10 de la
  escala); uno dentro no cambia (bit a bit); la carga de la fase se mide desde las tensiones
  devueltas; con todo dentro, la fase es bit a bit la de sin proyectar; las marcas frágiles no
  cambian. Mutaciones: proyectar sin medir la carga desde ahí; proyectar con la ley sin reducir.
  *T3 y T4 hechas (2026-12-05, v0.0.26)*: `analysis.stage_from` y `solve_stage(…, project_start)`;
  sin devolver las tensiones, la prueba con c/1.05 sobre 0.9 (2 + π) c no arranca (`reached` = 0), y
  devolviéndolas converge en sus 20 escalones. Mutaciones: 5 de 5 y 2 de 2.
- [x] T5. **La prueba y el SSR en el motor** (D4, RF-1 a RF-5): `strength_reduction.run`, con la
  lista de materiales ampliada (reducidos, copias elásticas) y la tabla de pruebas. **Y la medida
  de la norma del criterio** en una fase sin carga propia (un campo constante en una zapata de
  Tresca con su presión ya aplicada en una fase anterior).

  *Hecho cuando:* F = 1 de una fase con carga es bit a bit la fase normal; el orden de las pruebas
  no cambia ninguna; **con 1 y con 4 procesos (D18), el mismo resultado bit a bit** y los procesos
  que se dicen (con el pool del núcleo si ya está; si no, la parte A lo deja para la B y lo dice); una prueba que no converge deja `reached` y `smallest` y no deja campos; las
  pruebas se paran entre una y otra y dentro de una (`should_stop`); el progreso no cambia ningún
  número. La medida de la norma, en el changelog, con lo que se propone si hace falta otra (regla 6:
  se reporta antes de cambiar nada).

  *Hecho (2026-12-05)*: `trial_model`, `trial` y `run`, con el pool de `ogr_core.processes`. La
  norma, medida en la zapata del caso 008: con la presión en la fase del SSR o repetida, el mismo F
  y las mismas 9 respuestas; solo cuesta más la prueba con F = 1. No se propone otra.
- [x] T6. **Las identidades en el motor** (RF-6, D8, D11, D12): en una zapata de Tresca gruesa sin
  peso y en un talud grueso con peso desde cero, en la suite.

  *Hecho cuando:* escala (c/k y tan φ/k dan F/k, dentro de la tolerancia de la búsqueda);
  semejanza; MC asociado = DP con el ajuste de deformación plana; un material no marcado o elástico
  fuera del mecanismo no mueve F y dentro lo sube; un área que contiene el mecanismo no mueve F; el
  peso en 1 o en 20 escalones da el mismo F; Rust igual a la referencia (la misma tabla de pruebas).
  Mutaciones: un material no marcado reducido igual; la copia elástica con la ley plástica; el
  estado de partida de la prueba anterior en vez del guardado. Cierra la parte A: changelog con lo
  medido y el coste de un SSR en esos modelos.

  *Hecho (2026-12-05)*: en un talud grueso (`tests/_slope.py`) y en la zapata del caso 008, todas
  las identidades se cumplen; la parte A, cerrada en `CHANGELOG_v0.0.26.md`.

## Parte B — v0.0.27: el modelo, los resultados y las operaciones

- [x] T6b. **La fijación del núcleo con el pool** (D18): cuando OGR-Core etiquete el conjunto de
  procesos, `pyproject.toml`, el `.venv` y lo que pidan los changelog de v0.2.14 en adelante, en
  un commit propio; la fila de `docs/consumidores.md`, a la propietaria. Si no ha llegado al
  empezar la T12, se para y se dice.

  *Hecho cuando:* la cabecera de la suite nombra la versión nueva y la suite entera está en verde.

  *Hecho (2026-12-05)*: a la v0.2.20; los changelog de la v0.2.14 a la v0.2.19 no piden nada a FEM2D.
  La sesión de OGR-Core corrió la regla 8 con esta suite sobre `7e29fc2`: 1188 de 1188.
- [x] T7. **El SSR en el modelo y en el archivo** (D11, D12, D15): `Material.ssr`, `SsrSettings`,
  `SsrArea`; formato versión 4; la huella; `docs/modelo/formato.md`. Empieza
  `CHANGELOG_v0.0.27.md`.

  *Hecho cuando:* la versión 3 se lee con el SSR inactivo y todo marcado; la 4 guarda y lee todo;
  la huella cambia con cada campo, **salvo «Procesadores a usar» (D18), que se guarda (por defecto
  50) y no la cambia**; los modelos de los casos 005 a 015 se leen y se reescriben
  iguales salvo la versión (censo de la suite).

  *Hecho (2026-12-05)*: versión 4; los archivos de antes, con el SSR inactivo, todo marcado y el
  50 %. Hallazgo: con la huella nueva, los resultados de antes quedan obsoletos (como en la
  versión 2).
- [x] T8. **La validación** (RF-7, D9, D12): reglas `ssr` y `ssr_area` con su frase en
  `gui/problems.py` y su traducción.

  *Hecho cuando:* Hoek-Brown marcado, áreas de las dos clases a la vez, una fase que no existe, un
  área que no es un polígono simple y ningún material que reducir dan cada uno su problema; el
  censo de reglas (`test_gui_files_v0014`) pasa.

  *Hecho (2026-12-05)*: `ssr` y `ssr_area` en el modelo; lo que no se puede reducir, `ssr_material`,
  como un material sin E (lo pide el cálculo, no el documento: si no, no se podía mallar).
- [x] T9. **La traducción** (RF-6, RF-8, RF-9): la máscara de reducción por material, la de las
  áreas por elemento sobre la malla guardada, y `deciding_values` del SSR (ajustes, reglas,
  reducidos y no, elementos que pasan a elásticos, avisos de ψ < φ y de los residuales).

  *Hecho cuando:* un elemento cortado por el área sigue plástico, uno entero fuera pasa a elástico,
  la exclusión al revés (en T6 y con lados curvos); cada valor del SSR que decide el resultado sale
  en `deciding_values` con su porqué; los censos de avisos pasan.

  *Hecho (2026-12-05)*: `area_mask`, `ssr_input` y `ssr_values`; el lado curvo cuenta.
- [x] T10. **Las operaciones** (RF-12): `ssr_configure`, `ssr_area_set`, `ssr_area_delete`,
  `material_set` con `ssr`; `docs/operaciones/catalogo.md`; también por la línea de órdenes y el
  MCP.

  *Hecho cuando:* cada argumento desconocido o fuera de rango da su error con su nombre; cada
  edición es un paso de deshacer; el censo de operaciones (`test_api_model_v0013`) pasa.

  *Hecho (2026-12-05)*: `ssr_configure`, `ssr_area_set`, `ssr_area_delete`; `material_set` con
  `ssr` y `analysis_configure` con `cpu_percent`.
- [x] T11. **El `.h5` con `/ssr`** (D14): `results/store.py`, `docs/resultados/formato.md`.

  *Hecho cuando:* la tabla de pruebas y los campos de cada prueba convergida se escriben y se leen;
  un `.h5` de la v0.0.25 se lee como antes y lo dice; la recuperación de una prueba es la de una
  fase.

  *Hecho (2026-12-05)*: `/ssr` y `/ssr/trials/NNNN`; `Results.trial(j)` lee una prueba como una fase.
- [x] T12. **El SSR en `calculate`** (RF-10, RF-13): después de las fases, desde el estado guardado
  de la anterior a la del SSR; progreso por prueba; parada; estado del resultado; consultas, tabla
  y `results_summary` de una prueba; **las pruebas en los procesos que diga el ajuste (D18)**, con
  el pool del núcleo, y la parada que llega a todos.

  *Hecho cuando:* un modelo con SSR escribe su `/ssr`; uno cuya fase del SSR no converge sin
  reducir (F < 1) hace el SSR igual, y uno con una fase anterior sin converger dice que no puede;
  la tabla, bit a bit con progreso y sin él;
  un SSR cancelado deja las fases escritas y lo dice; las consultas de una prueba dan lo de sus
  campos; los censos de avisos del cálculo pasan.

  *Hecho (2026-12-05)*: el SSR después de las fases, con F < 1 si su fase no converge; `trial` en
  las operaciones de resultados.
- [x] T13. **El informe** (regla 12): `report/info.py` con el factor, el intervalo, la razón de
  parar, la tabla de pruebas y lo que lo decide; sus textos en español.

  *Hecho cuando:* el informe de un modelo con SSR lo lleva todo, y el de uno sin SSR no cambia.

  *Hecho (2026-12-05)*: la sección del SSR; dos valores mal formados (de la T9 y de la T13),
  encontrados por su test y corregidos.
- [x] T14. **Los modelos de los casos** (D16): sus constructores en `tests/_cases_model.py`, sin
  medir.

  *Hecho cuando:* cada constructor da el problema de su `caso.md` (geometría, material, contornos,
  cargas, ajustes), comprobado sin resolver nada; mutaciones del constructor, como en la v0.0.25.
  Cierra la parte B.

  *Hecho (2026-12-05)*: `model_ssr_footing` y `model_slope`; las presiones y los F de las variantes,
  comprobados otra vez contra sus fórmulas.

## Parte C — v0.0.28: la interfaz

- [x] T15. **El diálogo del SSR y la casilla por material** (RF-12): Análisis › Reducción de
  resistencia…; «Aplicar el SSR» en el diálogo de materiales. Empieza `CHANGELOG_v0.0.28.md`.

  *Hecho cuando:* el diálogo lee del modelo y aplica por su operación; cada ajuste con su defecto a
  la vista; **«Procesadores a usar» en Análisis › Ajustes del cálculo, con «En este equipo: n de
  N» por la regla del núcleo (D18)**; los censos de traducción y de menús pasan; la lista de la guía
  de interfaz, repasada.

  *Hecho (2026-12-05)*: `gui/dialogs/ssr_settings.py`, la casilla en Definir materiales y los
  procesadores en Ajustes del cálculo.
- [x] T16. **Las áreas en el lienzo** (RF-9): dibujar, editar y borrar áreas de búsqueda o de
  exclusión, desde un menú.

  *Hecho cuando:* un área dibujada llega al modelo por su operación y se deshace; la clase se ve en
  el dibujo; los censos pasan.

  *Hecho (2026-12-05)*: dibujar, mover un vértice y borrar, desde Análisis; una clase por modelo.
- [x] T17. **El progreso por prueba** (RF-13): en la ventana de cálculo, el factor de cada prueba,
  si converge y el intervalo.

  *Hecho cuando:* lo que se ve es lo que dice el progreso del cálculo, y parar funciona entre
  pruebas y dentro de una.

  *Hecho (2026-12-05)*: el registro, la última prueba con el intervalo y el resumen; el progreso
  lleva todas las pruebas, y ninguna se pierde entre dos lecturas.
- [x] T18. **La interpretación de una prueba** (RF-11, D14): el selector de prueba (por defecto la
  del crítico), `gamma_max` por defecto, los vectores de desplazamiento y las áreas con el
  resultado.

  *Hecho cuando:* cada prueba convergida se dibuja con sus campos; los vectores salen de sus
  desplazamientos con su escala dicha; un resultado sin SSR se ve como antes.

  *Hecho (2026-12-05)*: el selector «Prueba», la crítica por defecto con `gamma_max`, los vectores
  (también para las fases) y las áreas con el resultado.
- [x] T19. **La curva** (RF-11): F frente al desplazamiento máximo, las convergidas y las que no, el
  crítico marcado; desde un menú. Con `ogr_ui.xy_chart`; si no basta, se pide a OGR-GUI.

  *Hecho cuando:* la curva lleva todas las pruebas de la tabla; la ayuda y las traducciones, al día.
  Cierra la parte C.

  *Hecho (2026-12-05)*: con `ogr_ui.xy_chart`, que basta; las que no convergen, como líneas a su
  factor; la página de ayuda del SSR.

## Entre C y D: la parte del solver de la spec 011

Decisión de la propietaria del 2026-12-05 (D17): los casos se miden con el solver que va a quedar.
Se abre la 011 (su spec, revisada, y su plan), se hace su parte del solver con su rama corta si
toca `rust/`, y se vuelve aquí.

## Parte D — v0.0.30: los casos y el cierre

La v0.0.29 fue la parte del solver de la 011 (`faer`, fusionada en `main` el 2026-12-06 con la CI en
verde en los tres sistemas). La parte D empieza en la v0.0.30.

- [x] T19b. **La memoria del SSR en muchos procesos** (hallazgo del estudio del 017 con 16
  procesos: el pool se rompió). Decisiones de la propietaria del 2026-12-05 («limitar y
  recuperar») y del 2026-12-06 (un hilo de BLAS en los procesos del pool).

  *Hecho (2026-12-06)*: los procesos se recortan a los que caben en la memoria con el pico medido
  (núcleo v0.2.22), un pool roto sigue en la mitad de procesos, y los procesos arrancan con un hilo
  de BLAS (de 2,39 a 0,92 GiB de pico por proceso en el 017 fino; las mismas pruebas).
  `CHANGELOG_v0.0.30.md`.

- [x] T20. **Los casos 016 y 017** (sin peso): el estudio de malla con las dos familias, la malla
  del caso, su `modelo.ogrfem2d` y el banco. Sigue en `CHANGELOG_v0.0.30.md`.

  *Hecho cuando:* la malla de cada caso es la primera que cumple con el intervalo entero dentro de
  su tolerancia en las dos familias; la identidad F · q = q_lim del 016 con su malla; si no cumple
  ninguna, hallazgo y no se afloja la tolerancia.

  *Hecho (2026-12-06)*: los dos, familia A con h = 0,5 (811 T6); todas las mallas de los dos
  estudios cumplen y el error baja; la identidad, exacta. Un archivo por variante y `run_ssr_case`
  en el banco; fuera de `PENDING`. `CHANGELOG_v0.0.30.md`.
- [x] T21. **Los casos 018 y 019** (taludes con peso, asociados), y **las medidas de D7**: 019 y el
  talud de Tschuchnigg con ψ = 0, y F con 50 y 200 iteraciones y con 4 y 8 particiones.

  *Hecho cuando:* los dos casos cumplen con su malla (o el hallazgo, dicho); las medidas, en el
  changelog, con lo que significan para la 011.

  *Hecho (2026-12-06)*: con la malla más fina de A (decisión de la propietaria: la más gruesa que
  cumplía aún no tenía F estable), 018 a −1,28 % y 019 a +0,77 %; el 018 se queda con su dominio
  (+0,27 % con 4H); 200 iteraciones y 8 particiones no mueven F. **Hallazgo de D7**: con ψ = 0 el
  019 da 0,98 y 0,96 (H/20 y H/40) frente a 1,35, y Tschuchnigg 1,58, 1,50 y 1,14 con la malla;
  para la 011. `CHANGELOG_v0.0.30.md`.
- [x] T22. **Los casos 020 y 021** (SLP-01 y SLP-10), con OGR Slip2D en el mismo modelo.

  *Hecho cuando:* los dos cumplen con su malla; el factor de Slip2D, anotado como comparación
  independiente.

  *Hecho (2026-12-06)*: 020 a −0,47 % y 021 a −3,08 % (tolerancias 5 y 6,5 %), con H/20; Slip2D
  0.1.546 da 0,9885 y 0,9880, y 1,4123 y 1,4092 (Bishop y Spencer): el SSR, a −0,2 a −0,4 % de
  ellos. El banco, 6 de 6; `PENDING`, vacía.
- [x] T23. **El cierre**: el barrido de las reglas 7 y 12 (cada ajuste nuevo mueve el número y va
  con el resultado); los RF uno a uno; las fichas (SLP-01, 10, 12, 21, 47 y 87) con su
  «Seguimiento»; la 010 con `TI-GRAV` y SLP-12; el plan de desarrollo y la hoja de ruta al día; el
  coste de los casos, para la 011.

  *Hecho cuando:* los criterios de finalización de `spec.md`, marcados, y la spec, en manos de la
  propietaria para cerrarla.

  *Hecho (2026-12-06)*: los RF uno a uno y el barrido de las reglas 7 y 12, en
  `CHANGELOG_v0.0.30.md`; las seis fichas con su «Seguimiento»; la 010 con lo que le pasa la 009;
  el plan de desarrollo, la hoja de ruta y `docs/motor/reduccion.md`, al día; el coste de los casos,
  en la 011. **En manos de la propietaria para cerrarla.**
  (**Spec cerrada el 2026-12-06 por la propietaria**, tras la CI de `3fa79ab` en verde en las tres
  plataformas, run 47652145592.)
