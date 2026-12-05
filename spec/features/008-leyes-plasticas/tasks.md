# Tareas — Spec 008, leyes de la fase 2

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada una:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py`);
- el commit (en la rama de la parte A o B, o en `main` en la parte C), sin push hasta que la
  propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas
(`{etiqueta: (archivo, texto, sustituto)}`), anotadas aquí. Cada ley se prueba en un punto de Gauss
antes de usarse en un modelo (regla 8). Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`.

## Antes de programar

- [x] T0. **Spec, plan y tareas aprobados**, con D1–D16. Va en un commit propio. A la propietaria,
  las fuentes que faltan (spec, «Fuentes por conseguir»). La rama de la parte A, elegida por ella
  (D2, D16).
  (2026-12-03: las fuentes de fuera de la carpeta, copiadas y registradas en
  `Referencias/Bibliografia/00_LEEME.md` con el OK de la propietaria; las que faltan, buscadas en la
  red: todas de pago salvo Hoek y Martin (2014), abierta pero sin descarga automática. Pedidas a la
  propietaria, con su cita y su DOI.)
  (Hecho el 2026-12-03: la propietaria consiguió Hoek y Brown (1980), Sharan (2003), Carranza-Torres
  (2004), Park y Kim (2006) y Hoek y Martin (2014), y aprobó D1–D16 tal como se propusieron («haz
  commit y empezamos»); la bibliografía, ordenada por temas con su índice al día. La rama de la parte
  A, la propuesta en D2: `dev/leyes-plasticas`.)

  *Hecho cuando:* la propietaria ha dado el OK y las decisiones están anotadas como aprobadas en
  `spec.md` y `plan.md`; `plan_de_desarrollo.md` («Spec 008») dice lo que sale (el modelo de usuario
  externo, D1; la conversión, D9).

## Parte A — v0.0.18: el contrato y el Mohr-Coulomb completo (rama `dev/…`)

- [x] T1. **v0.0.18**, el contrato y el estado en la referencia (D1, D2): `engine/reference/laws.py`,
  el MC de hoy pasado al contrato (`n_state = 0`), `solve_stage` con el estado del principio del
  escalón y su confirmación al converger, `analysis` pasándolo de fase en fase. Empieza
  `CHANGELOG_v0.0.18.md` y `docs/motor/leyes.md`.

  *Hecho cuando:* los casos 001 a 008, bit a bit, con la referencia; un estado de prueba (una ley de
  test que cuenta escalones) se confirma solo al converger y no en un incremento partido.
  (Hecho el 2026-12-04: 60 de 60 resultados bit a bit con `main` (`comprobaciones/huella_casos.py`);
  el estado pasa a la variante solo si una ley lo guarda, así que Rust y NumPy siguen igual hasta la
  T3; el estado y el modo, fuera de la comparación de `StageOutcome` hasta la T19.
  `tests/test_law_contract_v0018.py`, 12 tests; 7 mutaciones, 7 cazadas.)
- [x] T2. **El hallazgo de la 007** (D14, RF-12): «no cambia nada» por los datos de la fase.

  *Hecho cuando:* la fase repetida después de una plástica (el montaje de la T13 de la 007) no se
  resuelve y lo dice; una que cambia una carga, se resuelve; los casos, bit a bit.
  (Hecho el 2026-12-04: `analysis.same_data`, antes de resolver; los ajustes del cálculo no cuentan.
  `tests/test_unchanged_stage_v0018.py`, 5 tests; 5 mutaciones, 5 cazadas.)
- [x] T3. **La interfaz y Rust con el estado** (D2): `update(start, state, du)`,
  `integrate(start, state, strains)`, la tabla de ancho fijo y el modo, en `interface.py`,
  `compiled.py` y `rust/src/lib.rs`.

  *Hecho cuando:* Rust igual a la referencia en los casos 001 a 008 (bit a bit los que ya lo eran) y
  en la ley de test; el coste A/B en el 002 y el 008, en el mismo proceso, anotado.
  (Hecho el 2026-12-04: la tabla de 16 columnas; Rust lleva el estado y da el modo; la huella, 60 de
  60 bit a bit; el coste A/B, el mismo dentro del ruido (en dos procesos alternados: el `.pyd` de antes
  y el de ahora no caben en uno). `tests/test_rust_state_v0018.py`, 6 tests; 4 mutaciones, 4 cazadas.)
- [x] T4. **MC en axisimetría** (D12, RF-10): SUMC leído sobre la página (líneas 57 y 65); cuatro
  componentes en la referencia y en Rust; `plasticity_not_validated` deja pasar MC en axisimetría.

  *Hecho cuando:* triaxiales de compresión y de extensión en un punto llegan a la superficie de
  dSN (6.116); la tangente 4 × 4 frente a la derivada numérica; Rust igual; en deformación plana,
  bit a bit.
  (Hecho el 2026-12-04: la deformación plana es la axisimetría sin deformación circunferencial;
  `tests/test_mc_axisymmetric_v0018.py`, 7 tests; 5 mutaciones de la referencia, 5 cazadas; la
  huella de deformación plana, bit a bit.)
- [x] T5. **El corte a tracción** (D3): Clausen §5.5 leído sobre la página (las nueve regiones de la
  tabla 5.4 y la tangente de §5.5.2); `T` en el MC, referencia y Rust; el rango 0 ≤ T < c cot φ.

  *Hecho cuando:* cada región contra sus ecuaciones escritas en el test; ensayo de tracción uniforme
  hasta σ1 = T; con T ≥ c cot φ rechazado y sin T bit a bit; tangente; Rust igual.
  (Hecho el 2026-12-04: las regiones por sus multiplicadores (Kuhn-Tucker), únicas por fuerza bruta
  en 10 000 tanteos; las tangentes de Rankine, las ecs. (5.28) y (5.29). `tests/test_mc_tension_v0018.py`,
  10 tests; 6 mutaciones, 6 cazadas.)
- [x] T6. **El residual** (D5): c_r, φ_r, T_r, la marca en el estado, ψ ≤ φ_r; referencia y Rust.

  *Hecho cuando:* un ensayo de corte salta a residual en el incremento que viola el pico y se queda;
  residual igual a pico bit a bit con el perfecto; el rechazo de RF-7 con el parámetro; Rust igual.
  El residual se da por validado en la T9, con el caso.
  (Hecho el 2026-12-04: `n_state` = 1 solo con valores residuales; la caída por tracción lleva los tres
  valores. `tests/test_mc_residual_v0018.py`, 7 tests; 6 mutaciones, 6 cazadas.)
- [x] T7. **Los casos 009 y 010, escritos antes de medir** (D13), en un commit propio: `caso.md`,
  `esperado.json` con la tolerancia, el estudio de malla y la variante DP del 009 (para la parte B);
  el modelo en `tests/_footing.py` (corrida con φ > 0, circular en axisimetría).

  *Hecho cuando:* el commit está antes de la primera medida, y la malla más gruesa de cada caso se
  resuelve con la referencia y con Rust, iguales a 1e-10.
  (Hecho el 2026-12-04: el valor del 009, de Davis y Selvadurai (2002), ec. (5.33), con fuente directa;
  el 010, 20.1 c, por de Souza Neto et al.; tolerancias del 2 % y del 3 %.
  `tests/test_cases_009_010_v0018.py`, 3 tests.)
- [x] T8. **Los estudios de malla de los casos 009 y 010** con MC asociado (y ψ = 10° anotado, no
  como criterio).

  *Hecho cuando:* las curvas carga–asiento de tres mallas están en el changelog; la meseta, dentro de
  la tolerancia; o el hallazgo (plan, «Anomalías»), parado y reportado.
  (Hecho el 2026-12-04: el 009 con W = D = 30 m y h0 = 0.25 m, +1.471 %; el 010 con h0 = 0.125 m,
  +2.074 %; las curvas, en el changelog v0.0.18. Decisión de la propietaria: los dos se miden con su
  malla **en el banco**, `validacion/banco.py`, no en la suite (el 010 tarda 45 minutos);
  `tests/test_bench_v0020.py`, 13 tests. Hallazgo de robustez con flujo asociado, a la spec 011.)
- [x] T9. **STR-30** (D5, D13), con Park y Kim (2006): la solución leída sobre la página, el caso
  escrito antes de medir con parámetros que plastifiquen, el estudio de dominio y de malla, la ficha
  con su «Seguimiento» y la incoherencia encontrada.

  *Hecho cuando:* σr, σθ, ur y el radio plástico dentro de la tolerancia.
  (2026-12-04, **no hecho: hallazgo**. Ninguna malla del estudio cumple (83–107 % de q) y el error no
  baja. Investigado a petición de la propietaria (changelog v0.0.18, T9): la caída instantánea no
  fija una solución única; con la simetría axial impuesta (la franja en axisimetría) la ley y el
  solver dan la solución (1.79 % con 32 elementos, 0.52 % con 64), y en el cuarto de anillo se llega a
  otro equilibrio, con puntos intactos dentro de la zona rota. **Pendiente de la decisión de la
  propietaria**: (a) el caso como franja en axisimetría; (b) las marcas congeladas dentro de las
  iteraciones, en el motor; (c) el aviso de que el frágil depende de la malla en un modelo general.)
  (2026-12-04, v0.0.24, **la malla del caso 011 pasa a 128 elementos** por decisión de la
  propietaria, como la del 012: la de 32 cumplía por dónde caen sus bordes (1.07 a 6.13 % con otros
  crecimientos; con 128, 0.08 a 1.55 %). Con ella, tensiones a 0.516 % de q y el mismo frente con 1 a
  160 escalones; `tests/test_case_011_v0021.py`, 9 tests.)
  (**Hecho el 2026-12-04, v0.0.21**, con el «adelante» de la propietaria a las tres: (a) el caso 011
  es la franja en axisimetría, la de Sharan (2003, pág. 820), con 32 elementos: tensiones a 1.791 %
  de q y c entre las marcas; u(a), informativa, como preveía el caso; `tests/test_case_011_v0021.py`.
  (b) **D5 bis**: la ley lee la marca y el solver la escribe, fuera de las iteraciones, repitiendo el
  incremento; referencia y Rust; `tests/test_brittle_drop_v0021.py`; 10 mutaciones, 10 cazadas.
  (c) Los valores residuales salen junto al resultado diciendo que con ellos depende de la malla.
  Lo que dicen las fuentes y el porqué, en el changelog v0.0.21.)
- [x] T10. **Cierre de la parte A**: el barrido de las reglas 7 y 12 sobre lo nuevo; el coste A/B;
  `CHANGELOG_v0.0.18.md`; la CI de la rama en verde en las tres plataformas; la fusión en `main`.

  *Hecho cuando:* los casos 001 a 010 dentro de su tolerancia y la rama fusionada y borrada.
  (2026-12-04: los casos 001 a 011 dentro de su tolerancia (el 009 y el 010, en el banco). **El coste
  A/B, medido: hallazgo.** La llamada por iteración de Rust es un 12 % más lenta en el anillo del
  caso 002 y un 9 % en la zapata del 008 desde las T2 a T6; sin corregir, a la espera de saber de
  dónde sale (changelog v0.0.21). La CI de la rama, en verde en las tres plataformas.)
  (2026-12-04, v0.0.22: **el coste, buscado y recuperado a medias.** No eran las leyes, ni la tabla
  de 16 columnas, ni el estado: la mitad era la función del punto de `rust/src/lib.rs`, que servía a
  todo; partida (el camino elástico y de Mohr-Coulomb en deformación plana, solo), queda en +6 a +8 %
  en el anillo y +5 a +6 % en la zapata, con la huella de los casos 001 a 008 bit a bit con `main`. Lo
  que falta no se ha podido atribuir a ninguna operación: **el requisito sigue sin cumplirse, por la
  mitad** (changelog v0.0.22). Los casos 001 a 012, dentro de su tolerancia.)
  (**Cerrada el 2026-12-04**: la CI de `4e1ae05` en verde en las tres plataformas; la rama, fusionada
  en `main`, subida y borrada en GitHub y en local; el banco con ese motor, 2 de 2 (el 009 a +1.471 %,
  el 010 a +2.074 %, `comprobaciones/estudios_2026-12-04/banco_v0022_2026-12-04.txt`). El barrido de
  las reglas 7 y 12, en el changelog v0.0.22. **Queda dicho que el requisito del coste se cumple a
  medias**, a la espera de lo que decida la propietaria.)
  (2026-12-04: **la propietaria acepta el coste como queda** («Coste ok»), anotado en el requisito.)

## Parte B — v0.0.19: Drucker-Prager y Hoek-Brown generalizado (rama `dev/…`)

- [x] T11. **v0.0.19**, Drucker-Prager en la referencia (D7): dSN §6.4.4 y §8.3 leídos sobre la
  página (con las erratas de p. 327, Box 8.10 y p. 349); los tres ajustes; SUDP y CTDP.

  *Hecho cuando:* superficie lisa y vértice contra sus ecuaciones; cada ajuste contra (6.122)–(6.124);
  DP ajustado = MC en su meridiano; la tangente frente a la derivada numérica; ψ > φ rechazado.
  (Hecho el 2026-12-04: `engine/reference/drucker_prager.py`; las erratas de p. 327 y p. 349 en el
  changelog; `tests/test_drucker_prager_v0019.py`, 9 tests.)
- [x] T12. **Drucker-Prager en Rust**, y la variante DP del caso 009.

  *Hecho cuando:* Rust igual a la referencia; la zapata con el ajuste en deformación plana dentro de
  la tolerancia del caso; los tres ajustes dan tres cargas distintas (regla 7).
  (Rust hecho el 2026-12-04, igual bit a bit punto a punto y en un anillo. La variante del caso 009,
  el mismo día con la malla de la T8: el ajuste en deformación plana a +1.470 %, el cono exterior
  2.4227 N_c c y el interior 1.1724 N_c c; changelog v0.0.19. Se mide en el banco; en la suite, la
  identidad en la malla gruesa.)
- [x] T13. **GHB en la referencia** (D8): Clausen cap. 6 y apéndice E sobre la página; superficie,
  arista, vértice, potencial (6.13), residual.

  *Hecho cuando:* cada retorno contra sus ecuaciones con a = 0.5 y a ≠ 0.5, y con s = 0; el vértice
  en σt = s σci/mb; la tangente; GHB con a = 0.5 frente al clásico; mg > mb rechazado.
  (Hecho el 2026-12-04: `engine/reference/hoek_brown.py`; `tests/test_hoek_brown_v0019.py`, 10 tests.)
- [x] T14. **GHB en Rust.**

  *Hecho cuando:* Rust igual a la referencia en un punto y en un anillo grueso.
  (Hecho el 2026-12-04: `rust/src/hoek_brown.rs`, a 7e-15 de la referencia punto a punto; el
  anillo grueso, con y sin caída a residual, a 1e-10.)
- [x] T15. **STR-03** (D13), con Hoek y Brown (1980), ecs. (93)–(109), y Park y Kim (2006): como la
  T9; y la identidad de GHB con a ≥ 0.5 en un anillo, con Carranza-Torres (2004).
  (2026-12-04: el caso 012, escrito antes de medir; **no hecho: hallazgo**, el de la T9 (20–59 % de q,
  y la malla más fina no converge), más dos cosas propias: el residual casi sin resistencia en la
  pared desplaza el frente (2.2–2.4 m frente a 2.145 m incluso sin ablandamiento) y mg = mb_r da una
  dilatancia de hasta 80 en la pared; changelog v0.0.19. La ley no está en axisimetría (D12).
  **Pendiente de la decisión de la propietaria**, con la T9. La identidad de GHB, sin hacer.)
  (2026-12-04, v0.0.21: **la ley de Hoek-Brown, en axisimetría**, referencia y Rust (un modelo de
  usuario la sigue rechazando, D12). **La identidad de GHB, hecha**: el hueco con a = 0.55,
  perfectamente plástico y frágil (a 0.60), frente a Carranza-Torres (2004), ecs. (20) y (23)–(25),
  con la simetría axial impuesta: 1.3 % y 1.4 % de q con 32 elementos, 0.3 % y 0.4 % con 64;
  `tests/test_hoek_brown_hole_v0021.py`; 3 mutaciones, 3 cazadas. **El caso 012, con la franja:**
  19.3, 5.5, 1.37 y 2.03 % con 8 a 64 elementos; la de 32 cumple, pero el error no baja de 32 a 64, y
  por el criterio del estudio sigue siendo un hallazgo, sin malla; con 128 y 256, 0.39 y 0.40 %.
  **Queda una decisión de la propietaria**: ampliar la familia del estudio y fijar la malla de 128.)
  (**Hecho el 2026-12-04, v0.0.22**, con el «fija la malla en 128» de la propietaria: la familia,
  ampliada con 128 y 256 elementos; la malla del caso, la de 128 (0.389 % de q, c entre las marcas, lo
  mismo con 1 a 160 escalones); el caso sale de `PENDING`, que queda vacío. **Que el error no baje de
  32 a 64 queda como hallazgo, con su causa**: el frente del modelo es un borde de celda, entre 0.2
  celdas antes de c y una después según dónde caigan los bordes; con los bordes en otro sitio la de
  128 es la primera que cumple siempre (0.13 a 1.52 %; la de 64, 0.33 a 2.89 %). **Hoek-Brown en
  axisimetría, abierto a un modelo** (D12 enmendada). `tests/test_case_012_v0022.py`, 14 tests, y
  `tests/test_brittle_variant_v0022.py`, 2; 17 mutaciones, 17 cazadas al final. **Dos cosas más que se encontraron** (changelog v0.0.22): la malla de 32 del
  caso 011 cumple por dónde caen sus bordes (1.07 a 6.13 % con otros crecimientos; el caso no se ha
  tocado y queda a la decisión de la propietaria si pasa a 128); y con mallas muy finas (256
  elementos) rompe una celda de más y el frente cambia con los escalones, así que lo de «sea cual sea
  el número de escalones» de D5 bis era de más y está corregido.)
- [x] T16. **Cierre de la parte B**: reglas 7 y 12; el coste A/B (que las leyes nuevas no hagan más
  lento el MC); `CHANGELOG_v0.0.19.md`; la CI de la rama; la fusión.
  (2026-12-04: el coste A/B, medido: Drucker-Prager y Hoek-Brown no hacen más lento el Mohr-Coulomb
  (lo que hay de más viene de la parte A, T10). Queda el caso 012, a falta de la decisión de la
  propietaria sobre su malla.)
  (2026-12-04, v0.0.22: el caso 012, con su malla (T15). El coste: con Drucker-Prager y Hoek-Brown en
  la función del punto, el Mohr-Coulomb cuesta un 3 % más, dentro del ruido de la medida, ±1.5 %
  (T10; changelog v0.0.22).)
  (**Cerrada el 2026-12-04**, con la T10: la parte B iba en la misma rama, ya fusionada.)

## Parte C — v0.0.20: el modelo, los resultados y la interfaz (`main`)

- [x] T17. **v0.0.20**, el material con su ley en el modelo (D15): `Material.law` y sus parámetros,
  la versión 3 del archivo, la edición pura, la traducción (grados a radianes, GSI con el núcleo) y
  `deciding_values` (la tracción, el ajuste de DP, el residual, el aviso de ψ < φ, RF-13).

  *Hecho cuando:* un archivo de la versión 1 y de la 2 se abre como elástico; la huella cambia con
  cada parámetro; cada parámetro llega al motor; con un material plástico los ajustes del cálculo
  llegan enteros (007, T11).
  (Hecho el 2026-12-04: `model/model.py`, `ogr_file.py` (versión 3), `translate.py`;
  `tests/test_model_laws_v0020.py`.)
- [x] T18. **La operación `material_set`** con los argumentos de cada ley, y **la importación de
  Slip2D** con la resistencia (RF-15).

  *Hecho cuando:* argumento desconocido o fuera de rango, error con su nombre; un `.ogr` con MC, GHB
  y un criterio sin ley aquí se abre trayendo los dos primeros y diciendo el tercero; el catálogo al
  día.
  (Hecho el 2026-12-04: `api/ops/model.py`, `model/import_slip2d.py`; el Hoek-Brown clásico llega
  con a = 1/2; `tests/test_model_laws_v0020.py`, 15 tests con los de la T17.)
- [x] T19. **El estado y el modo en el `.h5`, el factor de resistencia y el estado de plastificación
  en las consultas** (D10, D11).

  *Hecho cuando:* el modo del `.h5` es el del motor; un `.h5` de la v0.0.17 se sigue leyendo; el
  factor da 1 en la superficie, > 1 dentro, y ningún número en tracción ni en hidrostático; su signo
  probado.
  (Hecho el 2026-12-04: `results/strength.py`, `store.py`, la operación `results_yielded`;
  `tests/test_results_laws_v0020.py`, 8 tests.)
  (2026-12-04, v0.0.23, encontrado al repasar los requisitos para el cierre: **RF-16 pedía también
  el informe, y no estaba**; y **el factor de resistencia de un punto se juzgaba con la marca de su
  elemento**, no con la suya (D10), con lo que un punto intacto de un elemento con puntos rotos
  salía por debajo de 1. Hechas las dos cosas: el informe dice la ley de cada material plástico,
  los puntos plastificados por fase y el menor factor de resistencia; en los puntos de integración
  el factor va con la marca del punto. `tests/test_report_laws_v0023.py`, 14 tests.)
- [x] T20. **La interfaz**: el diálogo de materiales por ley, la calculadora de GSI, las marcas de
  corte y tracción en la interpretación, el factor de resistencia en sus magnitudes, la ayuda.

  *Hecho cuando:* pasan los censos (todo texto por `tr()` y traducido; toda acción en un menú); el
  diálogo lee del modelo y aplica por su operación; los valores por defecto, a la vista.
  (Hecho el 2026-12-04: `gui/dialogs/materials.py`, Ver › Puntos plastificados, la ayuda;
  `tests/test_gui_laws_v0020.py`, 4 tests.)
  (2026-12-04, v0.0.23, encontrado al repasar los requisitos para el cierre: **con un material de
  Hoek-Brown o con valores residuales, la interpretación y el informe daban un error** desde la
  v0.0.20 (un valor de varios números entre lo que decide el resultado, que el informe no sabía
  escribir). Arreglado, y con su test: la interpretación se abre con esas leyes.)
- [x] T21. **Los casos 008 a 010 desde el modelo** (`modelo.ogrfem2d`) y **el cierre de la spec**:
  el barrido de las reglas 7 y 12; `CHANGELOG_v0.0.20.md`; la hoja de ruta al día.

  *Hecho cuando:* todos los criterios de finalización de `spec.md` están marcados.
  (2026-12-04, v0.0.22: **sin hacer; necesita el visto bueno de la propietaria.** El plan pedía los
  `modelo.ogrfem2d` «como los 005 a 007», que son casos nuevos con la malla general (spec 004, D4:
  la malla de un caso guardada en el modelo tiene que ser la del mallador, y cambiar la malla de un
  caso es cambiar el caso). Son tres casos nuevos (la zapata de Tresca, la de c–φ y la circular), cada
  uno con su protocolo escrito antes de medir y su estudio de carga de colapso, de los que tardan y
  van al banco.)
  (2026-12-05, v0.0.25, con el «T21, adelante» de la propietaria del día 4: **los casos 013, 014 y
  015, escritos antes de medir**, en un commit propio: `caso.md` y `esperado.json` con la tolerancia,
  el dominio, el material, los asientos y los ajustes de sus casos hermanos (008, 009 y 010), la malla
  a `null` y su estudio (h = 0.5, 0.25 y 0.125 m; tres ventanas anidadas con el reparto de tamaños de
  la malla hermana); el modelo, en `tests/_cases_model.py` (`model_footing`); los tres, en `PENDING`.
  `tests/test_cases_013_015_v0025.py`, 5 tests, sin resolver nada: el modelo es el caso, y llega al
  motor como la zapata rígida y lisa.)
  (**Hecho el 2026-12-05, v0.0.25.** El estudio, con los criterios como estaban: el 013 con h = 0.5 m
  (+1.884 % de (2 + π) c), el 014 con 0.25 m (+1.182 % de N_c c) y el 015 con 0.125 m (+1.287 % de
  20.1 c), cada uno la primera malla de su familia que cumple; los tres con su `modelo.ogrfem2d`, en
  el banco (`validacion/banco.py`, `run_model_footing`), y `PENDING` vacío otra vez. **Lo que se
  encontró**: la malla general da menos error que la estructurada de los casos hermanos con el mismo
  tamaño; en las zapatas en faja las mallas más finas no llegan a la última fase (un incremento no
  converge con la curva ya en su meseta, como en los casos 008 y 009: robustez, spec 011); y el 013
  cumple con poco margen. `tests/test_cases_013_015_v0025.py`, 12 tests; 14 mutaciones, 14 cazadas.
  El barrido de las reglas 7 y 12, en el changelog v0.0.22; el repaso de los requisitos, en el
  v0.0.23; la hoja de ruta y el plan de desarrollo, al día. **Todos los criterios de finalización de
  `spec.md`, marcados: queda que la propietaria cierre la spec.**)
  (**Spec cerrada el 2026-12-05 por la propietaria**, y subida ese día a petición suya: la CI de
  `9bd87f6`, en verde en las tres plataformas (run 47494514842). Lo que deja a otras va a sus
  borradores: la convergencia sobre la meseta de colapso con flujo asociado, al de la 011; el
  resultado frágil, que depende de la malla, al de la 009.)
