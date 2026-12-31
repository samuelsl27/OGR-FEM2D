# Spec 010 — Presiones intersticiales hidrostáticas

> **Cerrada el 2026-12-06 por la propietaria**, con las tareas T0 a T17 hechas (v0.0.31 a v0.0.34) y
> la suite entera en verde en local (1445 tests, `f9bf925`); la cierra sin esperar a la CI de ese
> commit (run 47701709381). Lo que se decidió con ella durante la spec, fuera de D1–D17: el motor
> recibe tensiones iniciales efectivas (T3, tras la anomalía del esqueleto en tracción); la
> asignación de materiales al terminar de dibujar una superficie, en el mismo paso
> (`water_surface_set` con `materials`, T11). Lo que deja: la robustez con ψ < φ a la 011; los
> geosintéticos a la 016 (D14). Lo medido, en `tasks.md` (T14 a T17) y en
> `docs/changelog/CHANGELOG_v0.0.34.md`.
>
> **Revisada el 2026-12-06 y aprobada por la propietaria el mismo día, con D1–D17** (sección
> «Revisión del 2026-12-06», más abajo), y con ella la petición a OGR-Core de D2
> (`pedido_ogr_core_agua.md`). Decidido también ese día: **la 010 va antes que la robustez de la 011
> con ψ < φ**, y sus casos son asociados. El cómo, en `plan.md`; las tareas, en `tasks.md`.
> Versiones (D17): **v0.0.31** (A, el motor), **v0.0.32** (B, el modelo y el preproceso),
> **v0.0.33** (C, la interfaz) y **v0.0.34** (D, los casos y el cierre). Lo que sigue a esa sección
> es el borrador de alcance de siempre; donde no coincida, mandan las decisiones (RF-7, los
> geosintéticos, sale por D14).
>
> **Borrador de alcance (2026-11-23), sin aprobar.** Fase 2 del plan de desarrollo
> (`spec/constitution/plan_de_desarrollo.md`, «Spec 010 — Presiones intersticiales
> hidrostáticas», adelantada de la fase 4 por la decisión P3). Solo el **qué** y el **porqué**, sin
> fórmulas ni decisiones tomadas. **Antes de abrirla hay que reevaluarla** (sección siguiente);
> después, plan y tareas con el OK de la propietaria.

## Antes de abrirla: reevaluar esta spec

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

*(Todos hechos el 2026-12-06: lo encontrado, en «Revisión del 2026-12-06».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador:
      `ogr_core/hydraulic/pore_pressure.py` (`pore_pressure_at`: sin agua, nivel freático, línea
      piezométrica, Ru, constante, y Hu con su modo automático; devuelve kPa);
      `ogr_core/hydraulic/water_surfaces.py` (qué superficie de agua vale en cada sitio: la del
      material para u, cualquier nivel freático para el peso saturado);
      `ogr_core/hydraulic/water_pressure_grid.py` (rejilla de altura total, de presión o de
      presión intersticial, con dos interpoladores, TPS e IDW); `ogr_core/interpolation.py`
      (IDW, TPS, TIN y lineal por cota, con el TPS local como método secundario);
      `ogr_core/hydraulic/ponded_water.py` (agua embalsada: solo la crean el nivel freático y la
      línea de desembalse); `ogr_core/materials/material.py` (`unit_weight`, `sat_unit_weight`,
      `use_sat_unit_weight`, `water_surface_id`, `hu`, `auto_hu`); `ogr_core/loads/overburden.py`.
      En Slip2D, `ogr_slip2d/slicer.py` (`_apply_ponded_water`, `_base_pore_pressure`) hace lo
      mismo en las rebanadas. Para el refuerzo, `ogr_core/support/support.py` (el geosintético de
      equilibrio límite: resistencia y arranque, no rigidez).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.
- [x] **Lo que le pasa la 009** (su cierre, 2026-12-06; su `spec.md`, D13 y D16, y el changelog de
      la v0.0.30):
      - **SLP-12** (Arai y Tagyo, ej. 3, con agua): su pareja seca, SLP-10, es el caso 021 de la 009,
        con la malla de su estudio (uniforme, H/20) y OGR Slip2D anotado al lado; el modelo con agua
        puede salir del mismo constructor (`tests/_cases_model.py`, `model_slope`) y medirse con el
        mismo runner del banco (`validacion/banco.py`, `run_ssr_case`).
      - **`TI-GRAV`** (D13 de la 009): los taludes de la 009 cargan el peso desde cero en la fase del
        SSR; aquí entra la tensión inicial por gravedad con el nivel freático, y la **identidad «peso
        como tensión inicial = peso desde cero»** con flujo asociado (Griffiths y Lane 1999, pág.
        390), que se escribe aquí.
      - Las presiones, **fijas durante las pruebas del SSR** (RF-3): cada prueba resuelve la fase
        desde el estado de la anterior (009, D4).
      - **Con ψ < φ el SSR no da un factor** (009, D7, medido en la T21): el caso 019 con ψ = 0 da
        0.98 y 0.96 con la malla frente a 1.35, y el talud de Tschuchnigg 1.58, 1.50 y 1.14. Los
        casos que cierren esta spec, asociados, o la regularización de la 011 antes.
      - El coste: un talud de H/20 (de 4 500 a 18 426 T6) tarda de 1 a 5 minutos en el banco con 16
        procesos.

## Revisión del 2026-12-06

### Lo que hay hoy en el código (v0.0.30) y lo que cambió desde el borrador

- **Ningún rastro del agua en el cálculo.** El menú *Agua* existe con una sola entrada deshabilitada
  («Pore pressures come in phase 2 (spec 010)», 006, D4). El material tiene un solo peso
  (`Material.unit_weight`), sin peso saturado ni nada del agua. La apertura de un `.ogr` de OGR
  Slip2D no trae el agua: dice que no trae «the pore pressure settings of the materials», la rejilla
  y la filtración, y cuenta los niveles freáticos y las líneas piezométricas entre los contornos de
  otro tipo.
- **El motor no conoce la presión intersticial** (`engine/model.py`): sus tensiones son totales y las
  leyes las integran tal cual. Las fuerzas de masa se montan en Python (`reference/loads.py`,
  `analysis.py`); Rust solo integra las leyes y las fuerzas internas de unas tensiones dadas
  (`rust/src/lib.rs`, `internal_forces` y `update`). **El agua no necesita tocar `rust/`** (D1).
- **La tensión inicial**: campo constante o gravitatorio con **superficie y estratos horizontales**,
  cada estrato con su γ, K y Kz, independientes de los materiales (`engine/initial_stress.py`,
  `model/field.py`; 004, D14). La 004 ya dejó dicho que «K y Kz por material» solo tiene sentido con
  la superficie real. `TI-GRAV` no está: llega aquí desde la 009 (su D13).
- **Las unidades**: el modelo guarda siempre m, kN, kPa y kN/m³ (004, D5), y el núcleo devuelve kPa.
  El requisito no funcional del borrador («el modelo FEM puede ir en MPa») **no aplica**: no hay
  conversión que hacer.
- **El SSR** (009) ya resuelve cada prueba desde el estado de la fase anterior con la carga de la
  fase (D4): unas presiones que formen parte de la fase quedan fijas en todas las pruebas sin
  hacer nada más (RF-3).
- **El `.h5`** se organiza por fases con grupos opcionales que no cambian `format_version`
  (`/failed`, `/ssr`): la presión de cada punto cabe igual. El catálogo de magnitudes
  (`results/quantities.py`) solo tiene tensiones, sin efectivas.
- **El archivo** va por la versión 4 (009, D15).
- **Textos que han quedado viejos** (regla 6, anotados y sin tocar): el aviso de la apertura de
  Slip2D (`fem.import.default_field`, `model/import_messages.py`) y `docs/modelo/formato.md` dicen
  que el gravitatorio con la superficie real es de la spec 009. Desde la D13 de la 009 es de esta.

### El núcleo (`ogr_core` v0.2.22, sin cambios de agua en su `main`) y OGR Slip2D

- **El hallazgo que decide el plan: las funciones del agua del núcleo piden un proyecto de Slip2D.**
  `pore_pressure_at(project, point, material, …)`, `ponded_water_level_at(project, x)`,
  `water_table_y_at(project, x)` y la columna de Ru (`loads.overburden._column_weight(project, …)`)
  leen un `ogr_core.project.Project` y un `ogr_core.materials.Material`. El modelo de este programa
  es otro (sus dataclasses congeladas), así que **no puede llamarlas tal cual**. Sin proyecto, y por
  eso utilizables ya: `interp_y_on_polyline`, `WaterPressureGrid` (dos interpoladores, `tps` e
  `idw`, tres tipos de valor y el corte de la succión) y `ogr_core.interpolation`. Privadas:
  `_auto_hu_at` y `_column_weight`.
- **Las reglas que el núcleo fija y que aquí hay que usar, no copiar**: qué superficie da u (la del
  material) y cuál el peso saturado (cualquier nivel freático); u = γw·Hu·h con h la distancia
  vertical y u ≥ 0; Hu propio, por defecto o automático (cos² α del tramo de la superficie); la
  rejilla manda sobre todos los materiales salvo los de Ru y constante, y un nivel freático la recorta
  por arriba (una línea piezométrica no); **solo el nivel freático crea agua embalsada**, con el
  nivel más alto sobre cada x; Ru = u/σv con σv la columna de suelo (saturada bajo el nivel si se
  pide) más el agua embalsada; γw del proyecto, 9.81 por defecto; una superficie que no cubre la x
  de un punto no da u = 0: el cálculo no se hace.
- **OGR Slip2D** (0.1.547, `bc56180`, sin tocar): hace lo mismo en las rebanadas
  (`slicer._apply_ponded_water`, `_base_pore_pressure`). **Su caso 005 es SLP-12** (Arai y Tagyo,
  ej. 3: Bishop 1.138 publicado, 1.1199 suyo, tolerancia 2.5 %), con su `modelo.ogr`: la pareja con
  agua de su caso 004, que es el 021 de aquí.
- **Lo que no hay en ningún sitio**: Chugh ni Chugh modificado (el defecto del programa de
  referencia, D01); los «siete interpoladores» del plan son los dos de la rejilla más los cuatro de
  `interpolation.py`, que son de la función discreta de resistencia (el plan ya lo anotaba).

### Las fuentes, leídas y comprobadas

| Fuente | Dónde | Qué da |
|---|---|---|
| **Zienkiewicz y Taylor (2000)**, vol. 1, §4.4.3, ecs. (4.44)–(4.47), págs. 103–106 | `Bibliografia/01_…` | σ′ = σ + m p con tracción positiva y m = (1, 1, 0)ᵀ; la ley en efectivas (4.45); **la presión entra como la fuerza ∫ Bᵀ m p dV** (4.46), o con p interpolada (4.47) |
| **Davis y Selvadurai (2002)**, §1.10, ecs. (1.24)–(1.25), págs. 20–21; ec. (2.29), pág. 38 | `Bibliografia/01_…` | El principio de Terzaghi (1925) a través de ellos: σ = σ′ + u, σ′ = σ − u I (compresión positiva). **K0 = σ′xx/σ′yy, en efectivas**, y ν/(1 − ν) si el suelo es elástico |
| **Griffiths y Lane (1999)**, págs. 397–400 | `Bibliografia/07_…` | u = γw por la distancia vertical bajo la superficie libre, «conservative»; **u restada en los puntos de Gauss** y el peso con γ total; **el embalse como tensión normal** sobre la cara (fig. 13). Ej. 5 (el talud del caso 019 con un nivel horizontal a L bajo la coronación): L/H = 0 da 1.85 de Morgenstern (1963) y L/H = 1 da 1.4 de Bishop y Morgenstern (1960); **con el talud sumergido el factor no depende de la altura de agua sobre la coronación** (pág. 399). Ej. 6 (presa de dos taludes): equilibrio límite 1.90 con superficie libre y 2.42 sin ella |
| **Duncan, Wright y Brandon (2014)**, 2.ª ed. (la que tiene Slip2D; la ficha cita la 1.ª, de 2005) | `Slip2D/referencias/Documentacion_Guia/` | **Fig. 6.28 y tabla 6.4, págs. 109–110: el talud sumergido de SLP-35**, 2.5:1, H = 30 ft, c′ = 100 psf, φ′ = 20°, γ = 128 pcf, **Spencer F = 1.60 con 30 y con 60 ft de agua** sobre la coronación. Ec. (7.14), pág. 126: **ru = u/γz, de Bishop y Morgenstern (1960)**. **Ec. (7.15): con filtración paralela al talud, u = γw hw cos² β, que es el Hu automático** (fuente que el núcleo no tenía). γw = 62.4 pcf en sus ejemplos (pág. 155) |
| **USACE (2003)**, EM 1110-2-1902, fig. 4-2, pág. 4-4 | `Slip2D/referencias/Documentacion_Guia/` | El caso de SLP-104: F = 2.71 de Bishop **en un círculo dado** (centro (−102, 163), R = 173), calculado a mano en una hoja de cálculo. No es el mínimo |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Arai y Tagyo (1985), cuyo 1.138
llega, como el 1.451 del 021, a través del caso 005 de Slip2D; Spencer (1969) y Baker (1980) de
SLP-14; Giam y Donald (1989) de SLP-07; Morgenstern (1963); Bishop y Morgenstern (1960) en
original; Shepard (1968), Harder y Desmarais (1972) y Duchon (1976), que cita el núcleo; Borges y
Cardoso (2002) y Leshchinsky y Han (2004), que se van con los geosintéticos (D14). Chugh: sin fuente
localizada.

### Las fichas releídas (su «Seguimiento»: solo SLP-12 tiene algo, de la 009)

- **SLP-12** (Arai y Tagyo, ej. 3): **cierra** (D15). Geometría y nivel con coordenadas; el nivel va
  por la cara desde el pie hasta (30, 23), así que no hay agua embalsada; γ único. Es el caso 005 de
  Slip2D.
- **SLP-35** (talud sumergido): **cierra** (D15), con la fuente leída. **Anomalías** (regla 6): la
  ficha cita la fig. 6.27, pág. 88, de 2005; en la copia de 2014 es la fig. 6.28 y la tabla 6.4,
  págs. 109–110, con los mismos números. La figura del libro **no tiene cimiento**; los 15 ft bajo el
  pie de la ficha son del modelo del programa de referencia.
- **SLP-14** (Ru = 0.5): sus dos referencias difieren un 7 % (Spencer 1969: 1.08; Baker 1980: 1.02) y
  no tenemos ninguna. **Se mide sin criterio**, con Slip2D al lado.
- **SLP-07** (ACADS 5, rejilla de alturas totales): **los valores de la rejilla no están
  documentados** en la ficha ni en el manual. No se puede construir sin Giam y Donald (1989).
- **SLP-104** (USACE fig. 4-2): **la ficha no coincide con la fuente** (regla 6). El terraplén tiene
  φ′ = 25°, no 35°, y la cohesión va en psf, no en kN/m², en la tabla de la fig. 4-2 del USACE (la
  ficha copió la tabla del programa de referencia). Además, 2.71 es Bishop en un círculo dado,
  calculado a mano y redondeado: no es un factor crítico. **No sirve como validación.**
- **SLP-48** (muro con geosintéticos): sin agua; se va con los geosintéticos (D14).

### Decisiones (propuestas y aprobadas por la propietaria el 2026-12-06)

Z&T es Zienkiewicz y Taylor (2000); D&S, Davis y Selvadurai (2002); G&L, Griffiths y Lane (1999);
DWB, Duncan, Wright y Brandon (2014).

| # | Duda | Propuesta | Por qué |
|---|---|---|---|
| D1 | Duda 14 y RF-2: dónde entra la presión en el motor y con qué signo | **σ = σ′ − p m**, con tracción positiva (regla 10), **p positiva en compresión** (la u del núcleo) y m = (1, 1, 1, 0) para (σxx, σyy, σzz, τxy). **El motor guarda y entrega tensiones efectivas**; las leyes solo ven σ′. Cada fase recibe **una p por punto de integración** (RF-9), y la fuerza de la presión, −f_int(−p m), es parte de la carga total de la fase: se calcula una vez por fase con la misma rutina de fuerzas internas aplicada a la tensión −p m, en las dos variantes. Un cambio de p entre fases es carga de esa fase (totales, spec 001, D2). El peso, con γ total (G&L, pág. 397). Con p = 0, todo igual que hoy, bit a bit. **No toca `rust/`** | Z&T, ecs. (4.44)–(4.46): la ley en efectivas y la presión como fuerza ∫ Bᵀ m p dV. Es lo que hace G&L (pág. 397) y lo que dice Terzaghi (D&S, ec. 1.25). Usar la rutina de fuerzas internas con −p m es esa misma integral, sin otra nueva, y en axisimetría lleva la componente circunferencial. El convenio se fija aquí y no se copia del manual (duda 14) |
| D2 | Qué se usa del núcleo y qué se le pide | **Pedir a la sesión de OGR-Core una capa del agua sin proyecto**: las reglas de arriba (u de una superficie con Hu y Hu automático, la precedencia de la rejilla y el recorte, qué superficies embalsan y a qué nivel, Ru con un σv que da quien llama, el corte de la succión, «superficie que no cubre»), con datos explícitos. Su `pore_pressure_at(project, …)` pasaría a llamarla, con los mismos bits, y Slip2D no se movería. Aquí se usan, sin pedir nada, `WaterPressureGrid`, `interpolation` e `interp_y_on_polyline`. **La columna de suelo sobre un punto la calcula este programa** con sus regiones (tiene arcos), para Ru y para `TI-GRAV` (D6). Se pide al aprobar esto; si no ha llegado cuando la parte B lo necesite, se para y se dice. *Alternativa*: construir en cada cálculo un `Project` del núcleo con el agua y los materiales de este modelo. No pide nada, pero ata este programa al modelo de datos de Slip2D, y la columna de Ru necesitaría además sus regiones | AGENTS.md, «Un núcleo y varios programas»: lo genérico se pide y no se copia. Las reglas del agua son de la suite (P07: el mismo significado en los dos programas), y hoy solo se alcanzan a través de un proyecto de Slip2D |
| D3 | RF-1, RF-4: el agua en el modelo | **Superficies de agua** (`WaterSurface`: id, clase `water_table` o `piezometric`, vértices), polilíneas que **no entran en la malla**, como las áreas del SSR (009, D12). **Por material**: el método (ninguno, nivel freático, línea piezométrica, Ru, constante o rejilla), la superficie, Hu o Hu automático, ru, u constante, «usar la rejilla», γsat y «usar γsat». **Por fase**: la superficie de cada material (como «Stage Piezo Lines» de P07); por defecto, la misma en todas. **En el modelo**: γw (9.81, a la vista) y una rejilla con sus puntos, su tipo y su interpolador. **Formato versión 5**, que lee la 4; la huella cambia con todo ello. Operaciones para todo, desde la ventana, la línea de órdenes y el MCP. **La apertura de un `.ogr` trae el agua** (superficies, propiedades hidráulicas, rejilla) y dice lo que no trae (filtración, desembalse, B-bar) | Es lo de H1, H2 y RF-4 con el vocabulario del núcleo, para que el agua de un `.ogr` signifique lo mismo aquí (ADR-0004, P07) |
| D4 | Duda: agua embalsada; con línea piezométrica | **El embalse es una presión normal γw·(nivel − y)** sobre los tramos del contorno externo que quedan bajo el nivel, como cargas de lado normales, calculadas en el preproceso de cada fase (regla 11). **Solo el nivel freático embalsa** (la regla del núcleo, que se mantiene), con el nivel más alto sobre cada x | G&L, pág. 397 y fig. 13. Una línea piezométrica es una presión medida en el terreno, no una lámina libre (`ponded_water.py`): sobre el terreno da u > 0 en la superficie, que es un acuífero confinado, y no una carga |
| D5 | RF-6 y duda: el peso por encima y por debajo del nivel; el defecto | **γsat bajo cualquier nivel freático solo si el material lo pide** («usar γsat», apagado por defecto, como el núcleo y G&L ej. 5, con un solo γ total), y se dice con el resultado (regla 12). Como el nivel corta elementos y puede cambiar por fase, **el motor recibe por fase un peso específico por punto de integración** (opcional; sin él, el del material) | El criterio 2 del núcleo (`water_surfaces.py`). El defecto lo fija el núcleo y no cambia nada de lo que ya calcula este programa. Un peso por elemento pondría mal el peso en los elementos que corta el nivel |
| D6 | Duda: la tensión inicial con agua; `TI-GRAV` (009, D13) | **Un campo gravitatorio nuevo con la superficie real**: σv = el peso de la columna sobre el punto (las regiones de material que corta la vertical hasta el contorno externo, con γ o γsat según el nivel de la primera fase, más el agua embalsada), **u de la primera fase, σ′v = σv − u, σ′h = K σ′v y σ′z = Kz σ′v, con K y Kz por material**. Se guarda en efectivas, convertido en un solo sitio (`initial_stress.py`). Bajo un talud no está en equilibrio: el desequilibrio lo resuelve la primera fase con «campo y peso», como hoy. Una fase que cambia el nivel no rehace la tensión inicial: el cambio de p y de peso es su carga (D1). El campo de estratos horizontales sigue | K en efectivas: D&S, ec. (2.29). σv como peso de la columna: JCZ (2007), ec. (13.1), con superficie horizontal. Con superficie inclinada **no hay fuente** (004, D14): se valida con las dos identidades de D16, la elástica exacta y la del SSR de G&L (pág. 390) |
| D7 | Ru | **u = ru·σv**, con σv la columna de D6 (γ total, γsat bajo el nivel si se pide) **más el agua embalsada**, como el núcleo | ru = u/γz de Bishop y Morgenstern (1960), a través de DWB, ec. (7.14). Es el significado que da Slip2D (su D249) y el que importa al abrir un `.ogr`. El campo de Ru no es hidrostático; se toma como un dato dado |
| D8 | Hu y Hu automático | **u = γw·Hu·h**, h la distancia vertical a la superficie; Hu propio (por defecto 1) o **automático, cos² α**, del núcleo. Con el resultado se dice qué Hu se usó y que el automático vale para la filtración paralela a la superficie | DWB, ec. (7.15): con filtración paralela al talud, u = γw hw cos² β. **Es la fuente que faltaba** para el Hu automático, con su límite. G&L (pág. 397) usan Hu = 1 |
| D9 | Duda: el interpolador de la rejilla | **Los dos del núcleo, TPS (por defecto, el del núcleo) e IDW**, sin pedir más: **ni Chugh ni Chugh modificado** (sin fuente y no están en el núcleo). El interpolador va con el resultado | El TPS reproduce un campo plano exactamente, y eso se puede comprobar (identidad 5 de D16). Ningún caso que cierre esta spec usa la rejilla (SLP-07 no tiene sus valores) |
| D10 | Duda: la presión negativa sobre el nivel | **u ≥ 0 siempre en esta spec**: la succión de una rejilla se corta (la opción del núcleo, `allow_suction`, se rechaza con su motivo, también al abrir un `.ogr`) y se dice cuántos puntos se cortaron | Sin la tensión efectiva no saturada (`UNSAT-MEC`, fase 4), una succión subiría la resistencia con χ = 1, y eso no tiene fuente. El núcleo ya corta la de las superficies |
| D11 | Casos límite: superficie que no llega; material sin superficie | Un punto de un material cuya superficie no cubre su x **impide el cálculo, con el motivo** (como el núcleo y Slip2D). **Aquí no hay «la primera de su clase»**: un material con método de superficie y sin superficie asignada no es válido; al abrir un `.ogr`, la que resolvería el núcleo se escribe explícita y se dice | El núcleo llama a esa vuelta «una comodidad heredada» que hace depender el resultado del orden (`water_surfaces.py`). Dar u = 0 donde la línea no llega sería un talud seco en silencio, del lado inseguro |
| D12 | RF-2, P07: los resultados | El `.h5` gana **la presión de cada punto por fase**, opcional, sin cambiar `format_version`; sin ella, p = 0. El catálogo gana **u y las versiones total y efectiva** de cada tensión, con la conversión σ = σ′ − p m en un único sitio, y compresión positiva para el usuario (regla 10). En el informe y en «lo que decide el resultado»: γw, el método y la superficie de cada material, Hu, el interpolador, γsat, el agua embalsada y los cortes de succión (regla 12) | Lo de P07 (σ′1, σ′3, σ′z, media y Von Mises efectivas, presión). Un archivo viejo, sin presión, sigue siendo legible y correcto |
| D13 | RF-3: el SSR | **Las presiones se calculan una vez por fase, antes de las pruebas**, y viajan con el modelo de cada prueba. La reducción actúa sobre c′ y φ′. **El factor, el mismo con 1 o con W procesos** (D18 de la 009) | Con D1 y la D4 de la 009, mantenerlas fijas no pide nada nuevo. G&L (pág. 397) |
| D14 | Duda 13: los geosintéticos | **Fuera: a la spec 016** (interfaz estructural), que ya lista SLP-24 y el geosintético que desliza, con el elemento de tracción de la 013. SLP-48 se va con ellos | Necesitan un elemento de tracción y su interfaz (P22), de la fase 3. SLP-24 no da la rigidez y Leshchinsky y Han (2004) no está. Ninguno es agua |
| D15 | Los casos que la cierran | **022, SLP-35, el talud sumergido** (DWB, tabla 6.4): **Spencer 1.60** con 30 y con 60 ft de agua, dos variantes. **Asociado** (ψ = φ = 20°). SI, convertido exactamente (pie = 0.3048 m); γw = 62.4 pcf, el del libro. Cimiento de 15 ft bajo el pie, el de la ficha, y su sensibilidad medida con uno más hondo (como el dominio del 018: si mueve F más de un 0.5 %, se dice). **Tolerancia: 3 %** en el intervalo entero, como 018 y 019 (equilibrio límite publicado con todos los datos), y **las dos variantes con el mismo intervalo**. **023, SLP-12** (Arai y Tagyo, ej. 3), comparación con **Bishop 1.138**, el modelo del caso 005 de Slip2D y el del 021 con el nivel freático. **Asociado** (ψ = φ = 15°), el peso desde cero en la fase del SSR como el 021. **Tolerancia: 5.5 %**, el 2.5 % del caso 005 de Slip2D más el 3 % de 018 y 019. Los dos: `caso.md` y `esperado.json` **escritos antes de medir** en un commit propio; estudio de malla con dos familias (A con H/5, H/10 y H/20; B intercalada) y la malla **la más fina de A**, como decidió la propietaria para la 009; en el banco (`run_ssr_case`), con el F de Slip2D al lado como «F_slip2d», sin criterio | Son los dos con referencia publicada y todos los datos. SLP-35 es además la identidad del talud sumergido con un valor publicado. SLP-12 es la pareja con agua del 021, y su cociente con él aísla el efecto del agua |
| D16 | Las identidades (en la suite, con mallas pequeñas) | 1) **Columna hidrostática**: u exacta en cada punto, σ′v = σv − u, reacciones iguales al peso total; con el peso desde cero y elástico, σ′h = ν/(1 − ν) σ′v. 2) **Sumergido = seco con γ′**: con γsat, el embalse y u hidrostática, las mismas efectivas y el mismo F que el talud seco con γsat − γw (deformación plana). 3) **La altura de agua sobre la coronación no cambia σ′ ni F** (G&L, pág. 399; DWB, tabla 6.4). 4) **Nivel freático por debajo del modelo = seco, bit a bit**, y en el ej. 5 de G&L, L/H = 1 = el caso 019. 5) **Rejilla plana con TPS = nivel freático horizontal** en cada punto. 6) **Línea piezométrica = nivel freático** bajo el terreno, y sobre él no embalsa. 7) **`TI-GRAV`**: con superficie horizontal, elástico y K = ν/(1 − ν), la primera fase no mueve nada; **en el SSR asociado, el peso como tensión inicial da el mismo F que desde cero**, dentro de la tolerancia de la búsqueda (G&L, pág. 390; se vigila como anomalía). 8) **Presiones fijas en el SSR**, calculadas una vez, y el mismo resultado con 1 y con W procesos. 9) **Rust = la referencia**, con presiones. 10) **Ru** con estratos horizontales: u = ru·γ·z. **Regla 7**: γw, Hu, Hu automático, γsat, interpolador, ru, u constante y la superficie de cada fase mueven el número | 1), 2) y 3) son exactos salvo redondeo: con p lineal y el T6, la integral de la presión es exacta con la regla de los tres puntos. Las tolerancias, en el plan antes de medir. **Medido igual y sin criterio**: la curva F–L/H del ej. 5 de G&L sobre el talud del 019 (G&L no dan γ/γw, así que el 1.85 de Morgenstern no se puede usar como referencia); SLP-14 con Slip2D al lado |
| D17 | Partes y versiones | **Cuatro partes, todas en `main`** (no tocan `rust/`): **A, v0.0.31**, el motor (D1, el peso por punto de D5, las efectivas y la presión en su resultado), con las identidades del motor (1 a 4 y 9); **B, v0.0.32**, el modelo, el preproceso con la capa del núcleo (D2), `TI-GRAV`, Ru, Hu, la rejilla, el embalse, el archivo, las operaciones, la apertura de Slip2D, el `.h5` y el informe; **C, v0.0.33**, la interfaz: el menú *Agua*, los diálogos de superficies, propiedades hidráulicas, ajustes y rejilla, su dibujo y la interpretación (σ, σ′ y u); **D, v0.0.34**, los casos 022 y 023, el banco, las medidas sin criterio y el cierre. **Después, la robustez de la 011** (decidido) | Como en la 008 y la 009: primero lo que no cambia ningún número, y cada parte cerrada y en verde. La A no necesita el núcleo (los tests le dan p directamente); la B sí, y por eso la petición sale ahora |

### Consecuencias en el resto del proyecto

- **OGR-Core**: la petición de D2, con este hallazgo, a su sesión; se sube la fijación a su etiqueta
  en un commit propio.
- **Spec 016**: recibe los geosintéticos (D14), con SLP-24 y SLP-48.
- **Spec 011**: su robustez con ψ < φ, justo después de esta. Los casos 022 y 023 son asociados, y su
  RF-12 (con flujo asociado, los mismos bits) hace que no haya que medirlos otra vez.
- `plan_de_desarrollo.md`, «Spec 010»: los geosintéticos fuera; dos interpoladores; `TI-GRAV`; los
  casos 022 y 023.
- Los textos viejos sobre `TI-GRAV` (arriba), cuando se toquen en la parte B.
- Fichas (fuera del repositorio), en su «Seguimiento»: SLP-35 (la edición y la figura), SLP-104 (φ′ y
  unidades distintos de la fuente; el 2.71 no es crítico), SLP-07 (sin la rejilla), SLP-14 (las dos
  referencias), SLP-12 y SLP-48.

## Depende de

- Spec 009: el SSR con presiones fijas, que es donde se usan casi todos estos casos.
- Spec 008: las leyes trabajan en tensiones efectivas.
- Spec `004-modelo-y-proyecto`: líneas de agua, asignación por material y por fase, rejillas,
  método y peso específico del agua en los ajustes del proyecto, con sus defectos a la vista.
- Spec `005-resultados`: tensiones efectivas y presión intersticial como magnitudes (P07).
- Spec `006-interfaz-y-calculo`: diálogos de propiedades hidráulicas y de agua, menú *Agua*.

## Contexto y objetivo

La decisión P3 adelantó a la fase 2 las presiones hidrostáticas porque muchos casos de SSR las piden
y no son flujo: nivel freático o línea piezométrica (`NF`, 42 casos), agua embalsada (`AGUA-EXT`,
19), Ru (`RU`, 9), rejilla (`PP-REJ`, 5) y peso distinto sobre y bajo el nivel (`PESO-SAT`, 4).
El núcleo ya calcula la presión intersticial en un punto con esos métodos, con el mismo significado
que en OGR Slip2D (P07). Lo nuevo en elementos finitos es dónde entra: la presión de cada punto de
integración da la tensión efectiva con la que trabaja la ley, el agua embalsada es una carga sobre
el contorno, y el peso bajo el nivel cambia la tensión inicial y la fuerza de masa.

El plan pone aquí también los **geosintéticos** (`GEOSINT`, 12 casos, duda 13 de S06). En elementos
finitos son un elemento de tracción con su interfaz con el suelo (P22), que es material de la fase 3.

## Usuarios / actores

- **Ingeniero de taludes y presas**, que define el agua como en equilibrio límite.
- **El SSR de la 009**, que recibe las presiones fijas.
- **OGR Slip2D**, a través del núcleo, que ya usa las mismas definiciones.

## Historias de usuario

- H1: Como ingeniero quiero dibujar un nivel freático o una línea piezométrica y asignarlos a cada
  material, para calcular en tensiones efectivas como lo haría en equilibrio límite.
- H2: Como ingeniero quiero definir el agua por Ru, por Hu o por una rejilla medida, para usar los
  datos que tengo.
- H3: Como ingeniero quiero que el agua por encima del terreno actúe como carga, para estudiar un
  talud sumergido o un embalse.
- H4: Como ingeniero quiero ver con el resultado qué método, qué peso del agua y qué interpolador se
  usaron, porque cambian el factor (regla 12).

## Requisitos funcionales (EARS)

**Presión intersticial**

- RF-1: EL SISTEMA calcula la presión intersticial en cada punto de integración con el método del
  material: ninguno, nivel freático, línea piezométrica (con Hu constante o automático), Ru, rejilla
  (altura total, altura de presión o presión) o constante, reutilizando el núcleo.
- RF-2: EL SISTEMA calcula la tensión efectiva de cada punto y la ley la usa; guarda las dos, total y
  efectiva, y la presión, con la conversión de signo en un único sitio (regla 10).
- RF-3: MIENTRAS dura un SSR, EL SISTEMA mantiene fijas las presiones (009, RF-7).
- RF-4: EL SISTEMA admite líneas de agua distintas por fase (P07).

**Agua embalsada y peso**

- RF-5: CUANDO hay agua por encima del contorno, EL SISTEMA aplica su presión hidrostática como
  carga sobre ese contorno, con la regla del núcleo sobre qué superficies la crean.
- RF-6: EL SISTEMA usa el peso saturado bajo el nivel freático y el natural por encima, en la fuerza
  de masa y en la tensión inicial gravitatoria, que se calcula en tensiones efectivas.

**Geosintéticos** — *fuera de esta spec, a la 016 (D14)*

- ~~RF-7~~: EL SISTEMA modela un refuerzo que solo trabaja a tracción, con su rigidez axial, su
  resistencia y su contacto con el suelo, sin ningún valor por defecto oculto (P22: la rigidez por
  defecto del programa de referencia casi anula el refuerzo).

**Reglas transversales**

- RF-8: Cada método y cada opción (peso del agua, Hu automático, interpolador, presión negativa,
  peso saturado) tiene su test que mueve el número (regla 7) y su valor a la vista con el resultado.
- RF-9: El motor recibe presiones por punto, no líneas de agua (regla 11): las calcula el preproceso.

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| Columna con nivel freático horizontal | Identidad hidrostática | Presión en cada punto; total menos presión igual a efectiva; reacciones |
| Talud totalmente sumergido | Identidad: con agua embalsada y peso saturado, el mismo factor que el talud seco con peso sumergido | Factor crítico de las dos formulaciones |
| Rejilla plana frente a nivel freático horizontal | Identidad: el TPS reproduce un campo plano exactamente (núcleo) | Presión en los puntos |
| `VER-SLP-12`, Arai y Tagyo (1985), ej. 3 | Arai y Tagyo (1985), Bishop | Factor crítico frente a un FS de equilibrio límite publicado |
| `VER-SLP-14`, Ru = 0.5 | Spencer (1969) y Baker (1980) | Ídem |
| `VER-SLP-07`, rejilla de alturas, ACADS 5 | Giam y Donald (1989) | Ídem, con agua embalsada |
| `VER-SLP-35`, talud sumergido | Duncan y Wright (2005), FS publicado | Factor crítico |
| `VER-SLP-104`, peso saturado y agua embalsada | US Army Corps of Engineers (2003) | Factor crítico |
| `VER-SLP-48`, muro de tres niveles con geosintético | Leshchinsky y Han (2004), valor de árbitro | Factor crítico (si RF-7 se queda) |

Se proponen como los que la cierran **SLP-12** (el del plan) y **SLP-35**, más las identidades.
Como en la 009, las referencias publicadas son factores de equilibrio límite; el de OGR Slip2D en el
mismo modelo es una comparación independiente. Cálculo propio sobre la tabla maestra: esta spec
añade unos 29 casos a los de la 009 sin geosintéticos, y unos 10 más con ellos.

## Fuentes por conseguir

- El principio de tensión efectiva de Terzaghi, citado sin datos en T11 §2; por comprobar.
- Bishop y Morgenstern (1960), por comprobar, como origen del coeficiente Ru.
- Hu automático: el núcleo lo toma de la documentación del programa de referencia, sin fuente
  científica. Hay que encontrarla o tratarlo como decisión propia.
- Interpoladores: el núcleo cita Shepard (1968), Harder y Desmarais (1972), Duchon (1976) y Franke
  (1985). El de Chugh y el de Chugh modificado (el defecto del programa de referencia, D01) no están
  en el núcleo ni tienen fuente localizada.
- Borges y Cardoso (2002) para SLP-24 (duda 13) y Leshchinsky y Han (2004) para SLP-48.

## Requisitos no funcionales

- Las presiones se calculan una vez por fase y punto, no en cada iteración.
- Unidades: el núcleo devuelve kPa; el modelo FEM puede ir en MPa (STR). La conversión, en un sitio.

## Casos límite

- Punto por encima del nivel freático (presión nula o negativa: corte de succión).
- Línea piezométrica por encima del terreno, que en el núcleo no crea agua embalsada.
- Línea de agua que no cubre todo el ancho del modelo; dos líneas para dos acuíferos.
- Rejilla con puntos fuera de su envolvente (método secundario del núcleo).
- Material sin línea asignada en un modelo que tiene una (regla del núcleo: no se usa).

## Fuera de alcance

- Flujo FEM estacionario o transitorio, cara de filtración y presiones del flujo en el SSR (fase 4,
  specs 017 y 018); no drenado y consolidación (spec 019).
- Desembalse rápido y exceso de presión por carga (están en el núcleo para equilibrio límite).
- Tensión efectiva no saturada (`UNSAT-MEC`, fase 4).

## Criterios de finalización

> Marcados el 2026-12-31 (spec 039, 010-14) con la evidencia que ya había: la spec no se reabre.

- [x] Todos los RF con su test en verde: uno a uno en `CHANGELOG_v0.0.34.md`, T17 (el RF-7 salió a la 016, D14)
- [x] Las identidades exactas y los casos que la cierran dentro de tolerancia, con su malla:
      `test_water_identities_v0031.py`; 022 (−0.39 % y −0.27 %, frente a 3 %) y 023 (−1.66 % y −1.49 %, frente a 5.5 %)
- [x] Los métodos que vienen del núcleo, usados desde el núcleo y no copiados: `ogr_core.hydraulic.water_rules` (D2)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú: `test_gui_water_v0033.py`
- [x] Changelog registrando qué se encontró: v0.0.31 a v0.0.34

## Dudas abiertas

- [NECESITA ACLARACIÓN] **Duda 13 de S06 y sitio de los geosintéticos.** La rigidez axial del
  refuerzo cambia el factor (P22) y la ficha de SLP-24 no la da. Además el refuerzo necesita un
  elemento de tracción y su interfaz, que son de la fase 3 (specs 013, 015 y 016). Opciones: (a)
  dejarlos aquí con un elemento de tracción mínimo adherido sin interfaz; (b) moverlos a la fase 3;
  (c) una spec propia tras la 016. SLP-24 no vale como validación hasta tener los datos.
- [NECESITA ACLARACIÓN] **Interpolador por defecto de la rejilla**: el del programa de referencia
  (Chugh modificado) no está en el núcleo; el plan habla de «siete interpoladores de `ogr-core`» y el
  núcleo tiene dos en la rejilla y cuatro en `interpolation.py`. ¿Cuál por defecto y se piden más?
- [NECESITA ACLARACIÓN] **Agua embalsada con línea piezométrica**: el núcleo no la crea, por decisión
  documentada; ¿se mantiene en elementos finitos?
- [NECESITA ACLARACIÓN] **Tensión inicial con agua**: ¿el K se aplica a la tensión efectiva? ¿Qué
  pasa en una fase que cambia el nivel?
- [NECESITA ACLARACIÓN] **Presión negativa sobre el nivel**: ¿se anula o se mantiene? El núcleo lo
  deja elegir en la rejilla.
- [NECESITA ACLARACIÓN] **Peso saturado por defecto**: el núcleo no lo usa salvo que se pida
  (`use_sat_unit_weight`); ¿qué hace el FEM y cómo se muestra?
- [NECESITA ACLARACIÓN] **Duda 14 de S06**: el manual del no drenado escribe la tensión efectiva con
  la presión positiva en compresión sin declararlo (T11 §2.8); el convenio se fija aquí, no se copia.
