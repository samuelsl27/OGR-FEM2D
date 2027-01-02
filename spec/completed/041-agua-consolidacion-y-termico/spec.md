# Spec 041 — Agua, consolidación y térmico

> **Hecha el 2027-01-02** (v0.0.209 a v0.0.212, una versión por parte). D1–D19 quedan para la revisión de la
> propietaria. Lo que deja abierto: [041-02](../../pendientes.md#p-041-02) y [041-03](../../pendientes.md#p-041-03).
>
> **Abierta y adaptada el 2027-01-01** sobre la v0.0.208, por encargo de la propietaria («evalúa el código existente
> y adapta la spec en función del estado actual del código, así como de la bibliografía y la documentación existente.
> Redacta el plan, las tareas y empieza con las tareas hasta completar la spec»). Las decisiones D1–D19 y las dudas
> se han tomado en la sesión, sin su OK una a una, **y quedan para su revisión**: lo que cambió respecto al borrador
> está en «Revisión del 2027-01-01», que manda sobre lo de abajo donde no coincidan.
>
> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**, de
> `spec/analisis-reproduccion-2026-12-29.md`:
> N5 en D17, N6 en D19, lo que bloquea al traductor en el agua (N12) en su apartado; núcleo, ruta y versiones al día.
>
> Recoge **11 entradas** de `spec/pendientes.md`:
> - las 10 de su tabla en `spec/plan-de-cierre.md`, §1: [010-11](../../pendientes.md#p-010-11),
>   [018-04](../../pendientes.md#p-018-04), [019-03](../../pendientes.md#p-019-03),
>   [019-07](../../pendientes.md#p-019-07), [019-10](../../pendientes.md#p-019-10),
>   [019-12](../../pendientes.md#p-019-12), [020-03](../../pendientes.md#p-020-03),
>   [029-03](../../pendientes.md#p-029-03), [034-04](../../pendientes.md#p-034-04) y
>   [034-05](../../pendientes.md#p-034-05);
> - una de la reproducción de los ejemplos del programa de referencia
>   (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio; su `00_NECESIDADES.md`):
>   [REP-29](../../pendientes.md#p-rep-29), el caudal de un pozo axisimétrico (GW-15).
>
> La reproducción pone además bajo 034-04 y 034-05 su hallazgo **I-60** (la retención que se exige en un
> transitorio saturado, GW-17). **No es lo mismo** (abajo, «Lo que hay hoy»): va a «Dudas abiertas» como entrada
> posible, sin id. Allí van también, para que decida la propietaria, dos entradas cerradas sin hacer que un caso
> de la reproducción sí pide: [018-08](../../pendientes.md#p-018-08) (empezar un transitorio desde un nivel
> freático, EJ-UNS-01) y [029-04](../../pendientes.md#p-029-04) (convección en un nudo con perímetro,
> EJ-THM-01). Una spec cerrada no se reabre: si las quiere, entran en esta como entradas nuevas (parte E).

## Revisión del 2027-01-01

Contrastado con el código de la v0.0.208 y el núcleo v0.2.42, leyéndolo y midiendo (T1, `comprobaciones/`).

### Lo que ya no es como decía el borrador

- **REP-29 (D4, RF-4) está hecha** en la 040 (v0.0.202), con las líneas del calor. Aquí solo se comprueba.
- **El archivo ya está en la versión 35** (la 038): esta spec lo pasa a la **36**.
- **Las versiones van de la v0.0.209 en adelante.**
- **El núcleo es la v0.2.42.** `water_level_at` sigue con sus dos modos, y trae uno más (la altura sobre el contorno
  de la grieta, v0.2.31) que nadie ha pedido aquí: queda fuera. El almacenamiento por elemento sigue igual.
- **La 038 dejó un solo sitio que niega un cálculo** (`results/calculate.py`, `start_problems` y `start_warnings`).
  Lo que esta spec niega pasa por las reglas del modelo o por lo que `prepare` ya recorre.

### Lo que salió de medir y de leer (T1)

| Qué | Lo que se encontró |
|---|---|
| D2, los casos | **Ningún caso de validación se mueve.** El 022 tiene 166 lados de embalse y el nivel no corta ninguno. El 023 no tiene agua embalsada. El 047 carga el embalse como carga distribuida, no con un nivel freático. El borrador daba por seguro que el 047 se movía (`embalse.py`) |
| D2, el fallo | Era peor que una aproximación lineal: un lado cuyo **punto medio** quedaba seco no cargaba nada, aunque su extremo bajo estuviera mojado |
| D6 | **Hay una definición limpia.** El exceso es parte del estado con que empieza la fase, como las tensiones. Con la carga q = pₑ₀ en la misma fase está en equilibrio desde el principio, y sale **lo mismo que tras el instante no drenado**: 1e-13 en el exceso y 4e-16 en el desplazamiento (`exceso.py d6`) |
| D8 | Z&T (19.77) es la continuidad de la presión **total**: el término S ∂pₛ/∂t falta de verdad. Sellada la columna y subiendo pₛ en Δ, la presión total no cambia: pₑ = −Δ. Con el término sale −5 exacto; sin él, −3,25. Drenada, frente a la serie de Terzaghi integrada, 0,4 % con 100 pasos (`exceso.py d8`) |
| D8, los casos | Ningún caso ni test tiene a la vez Kw finito y una pₛ que cambia |
| D10 | Dall'Amico et al. (2011), ecs. 17 y 19, están en su **§4**, no en el §2: ψ en metros y negativa, T en kelvin, y la presión del hielo nula. ψ_w0 ≤ 0: por debajo del nivel freático, T* = T_m |
| D10, el coste | La entalpía agrupa los elementos por material. Con un θ por elemento habría una clase por elemento, y el cálculo sería inviable: el motor recibe el θ por elemento y lo opera en vector |
| D17 | El núcleo usa θ de la retención solo con succión; saturado, Ss |

### Las decisiones que cambian

- **D1**: cuatro partes, una versión cada una: A (v0.0.209), B (v0.0.210), C (v0.0.211) y E con el cierre
  (v0.0.212). E va entera: I-60, 018-08 y la comparación de EJ-THM-01.
- **D2**: el `EdgeLoad` lleva γw y la superficie libre sobre el lado como poligonal (x, nivel), no un número. Un
  nivel freático que se quiebra sobre el lado (el caso normal: horizontal en el embalse, y baja al entrar en el
  talud) también es exacto. El lado recto y mojado entero sigue como hoy, bit a bit: su presión ya era lineal.
- **D3**: la superficie nombrada tiene que ser de la clase del modo, y no hace falta que ningún material la use.
  Quitarla o cambiarla de clase con una grieta que la nombra lo ve la regla del modelo.
- **D5**: los materiales con E o ν variables con la profundidad **se niegan**: el núcleo admite un almacenamiento por
  elemento, pero sus propiedades van aquí por material, y todo lo que lee el resultado las busca así. Queda anotado.
  Leyes admitidas: las de E y ν constantes (elástica, Mohr-Coulomb, Drucker-Prager, Hoek-Brown y su generalizada, y
  la curva potencial). «De la elasticidad» y un mv dado, a la vez, se niegan (regla 7).
- **D6**: se hace. Es un exceso **añadido** al que traiga la fase, uniforme, en kPa, en los elementos acoplados de una
  fase de consolidación. Si no está en equilibrio con las cargas, lo que falta entra a lo largo de la fase, como
  ellas; se dice con el resultado.
- **D7**: t₀ es el comienzo de la primera consolidación de la serie. Es el mismo estado que «el final del último
  instante», y vale también con D6 y cuando no hay instante. Una fase que no es de consolidación corta la serie.
- **D8**: el término entra también en un **instante** no drenado: es el mismo balance sin flujo. En la primera fase no
  hay cambio de pₛ (la suya es la del estado inicial), ni en un elemento que entra.
- **D10**: un solo camino para las dos entradas. θ por elemento es la media de sus subtriángulos del flujo (conserva el
  agua), y ψ_w0 sale de invertir la retención en ese θ, dado o del flujo. g = γw/ρw, con los dos datos del modelo.
  La curva es la de la retención del **mismo material** (018, D3).
- **D11**: CON-07 es el caso **099**. No se mide otra vez el 022, el 023 ni el 047: no cambian, y un test lo fija (sus
  lados no llevan la superficie).
- **D13**: versión 36.
- **D17**: sin retención, al núcleo se le da un agua de poros de saturación constante; el agua almacenada que sale es
  entonces solo la elástica, y se dice. Con succión en un nudo de ese material al final de una fase, **el cálculo se
  niega** y pide la retención: seguir daría un campo que depende de un dato que no está.
- **D18**: el nivel lo nombra `initial_surface`, y tiene que ser un nivel freático.
- **D19**: sin cambio; T24 es una comparación.

### Las dudas, resueltas en la sesión

1. D1–D16: como arriba.
2. I-60 entra (D17).
3. φ_b (018-05) sigue cerrada, como recomendaba el borrador.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178, con el
núcleo v0.2.26. Desde la v0.0.181, FEM2D y OGR Slip2D fijan los dos `ogr-core` **v0.2.36**; entre medias solo han
entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo). Lo que dependa del
núcleo (`water_level_at`, el almacenamiento por elemento) queda **a revisar al abrir**, y el resto se vuelve a
mirar entonces.

**El agua en el modelo**

- **El embalse** (010, D4): `model/water.py`, `_ponded`. Es una carga normal γw (nivel − y) en los lados del
  contorno activo que dan al agua, como `EdgeLoad` del motor (`engine/model.py`), **lineal entre los dos extremos
  del lado**. Un lado que el nivel corta lleva la presión de sus extremos, con 0 en el extremo seco: es la
  aproximación que 010-11 quiere quitar. `engine/reference/loads.edge_forces` integra con 10 puntos de
  Gauss-Legendre una tracción **lineal en el parámetro s del lado**, no en y; en un lado curvo de un T6 no es la
  presión hidrostática exacta ni siquiera mojado entero. Los lados cortados por una junta XFEM pasan por
  `_cut_edge_forces` (`engine/analysis.py`). Las cargas se integran en Python para las dos variantes: no toca
  `rust/`.
  - Casos con embalse: 022 (talud sumergido), 023 (Arai y Tagyo, ej. 3) y 047 (presa con desembalse). Tests:
    `test_water_identities_v0031.py`, `test_water_pressure_v0032.py`, `test_water_field_v0032.py`.
- **El agua de la grieta** (020, D3): `model/cracks.py`, `properties()`, con los cinco modos de `CRACK_WATERS`
  (`model/model.py`: seca, llena, en porcentaje, bajo una cota, a una profundidad).
  - El `TensionCrackProperties.water_level_at` del núcleo (leído en la v0.2.26; hoy se fija la v0.2.36: a
    revisar al abrir) **ya tiene** `USE_WATER_TABLE` y `USE_PIEZOMETRIC`, con un `water_table` y un diccionario
    `piezos` de objetos con `.polyline`. `properties()` no se los pasa. (Los dos modos siguen en
    `ogr_core/geometry/tension_crack.py` de la v0.2.36 instalada, leído el 2026-12-29; la llamada, a revisar.)
  - Si la superficie no cubre la x de la grieta, el núcleo devuelve el fondo de la grieta: **seca, sin decirlo**.
    Eso choca con la 010, D11 (una superficie que no cubre impide el cálculo).
  - Al abrir un `.ogr` de Slip2D esos dos modos «no vienen, y se dice» (020, D20).
- **El caudal en axisimetría** (REP-29): **los números ya son del anillo entero** (017, D2: `model/flow.py`,
  `RING`; `results/flow.as_stored`, por 2π; el caso 039, GW-15, cumple el caudal al 1 %). Lo que está mal es el
  rótulo:
  - `gui/dialogs/flow.py`, `flow_run_text`: «m³/s per metre» en el balance y en cada sección, y «Flow at a vertex
    (m³/s per metre)» en el diálogo de condiciones;
  - `api/ops/flow.py`: `"units": {"flux": "m3/s per metre"}`;
  - `model/report_messages.py`: `fem.report.flow_stage.value`, `flow_transient.value` («m3 per metre») y
    `flow_section`.
  - Solo «lo que decide el resultado» lo dice bien (`fem.deciding.flow_ring`: «of the whole ring»). En el calor,
    `gui/dialogs/thermal.py` lo dice en una nota aparte, pero la línea de cada sección sigue con «W per metre».

**La consolidación**

- **El almacenamiento del transitorio** (018, D4): `model.Hydraulic.mv` (1/kPa, sin defecto) y Ss = γw mv en un
  único sitio, `model/flow.core_properties`. Nada lo deriva de la elasticidad (018-04, 019-03).
- **El acoplamiento** (019): `engine/reference/coupling.py`, `SystemCoupling`, con la incógnita en el exceso
  sobre la presión de la fase, pₑ = p − pₛ, y `storage` = 1/M = n/Kw (0 con agua incompresible, el defecto).
  - **El término S ∂pₛ/∂t no está** (019, D2; 019-12): exacto con S = 0, no con Kw dado.
  - **El exceso empieza nulo** en la primera fase y pasa de fase a fase por nudo y por punto
    (`docs/motor/consolidacion.md`). No hay exceso impuesto (019-07).
  - **U no es un resultado** (019, D11; 019-10): solo lo calcula el caso 048, por los asientos (U = s/s∞).
- **El exceso inicial del transitorio desacoplado ya existe**: `FlowSettings.initial = "pressure_head"` (018,
  D5), la altura de presión uniforme con la que se monta GW-17 (caso 043). 019-07 queda solo para la consolidación
  acoplada.
- `spec/completed/019-…/comprobaciones/terzaghi.py` tiene `oedometric`, `cv`, `excess` y `degree` (la serie de
  Terzaghi y U), comprobadas con diferencias finitas.

**El térmico** (solver propio, 029, D3: `engine/reference/thermal.py` y `model/thermal.py`)

- **Una temperatura impuesta tiene un valor por fase**, igual en todo su tramo o vértice
  (`model.ThermalCondition.values`; `model/thermal.stage_conditions` da a cada nudo el mismo `th.Fixed`). Una
  función del tiempo la multiplica (`engine/reference/thermal._at`). 029-03 pide que varíe a lo largo del tramo.
- **El agua que se hiela** (033, D10): `model.FreezingWater` con la porosidad, **un θ constante** y ρ_d. Sus
  curvas, en `engine/reference/freezing.py`: lineal, exponencial, tabla y Anderson-Tice. Ninguna sale de la
  retención (034-04).
- **El θ del flujo ya está**: `results/flow.as_stored` guarda `water_content` y `saturation` por triángulo del
  flujo y fase. `results/calculate.py` pasa los flujos al calor (`thermal.stages(m, flows=flows)`), pero solo para
  la velocidad (034, D6). Nada pide al núcleo (034-05).
- **La convección** va solo en tramos (`th.Convection` sobre lados); en un vértice solo hay flujo de calor
  (`th.NodalFlux`, W por metro).

**Lo que la reproducción pide y no es de una entrada abierta**

- **I-60 no es 034-04 ni 034-05.** Es la regla de la 018, D3: todo material de un transitorio necesita su
  retención (`model/flow._refuse_materials`), aunque el suelo no llegue a desaturarse. 034-04 y 034-05 son del
  agua que se hiela.
- **018-08 se cerró como «núcleo (no lo tiene)»**, pero empezar desde un nivel freático no lo necesita.
  `model/flow._transient_flows` ya da al núcleo un `initial_head` por nudo (`solve_transient(...,
  initial_head=…)`) para la altura de presión uniforme. Un nivel freático es otra lista: h = y_nf(x) en cada nudo.
  Lo que no tiene el núcleo es el campo **por material**.
- **029-04**: EJ-THM-01 se puede montar hoy con los tubos como huecos pequeños, con la convección en su contorno.
  La reproducción usó una cortina continua. I-85 (una condición no cubre un contorno cerrado entero) lo hace
  pesado: dos condiciones por tubo.

### Lo que bloquea al traductor en el agua

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* El traductor de modelos de la reproducción
(`_scripts/fea_a_fem2d.py`, fuera del repositorio; el recuento, en `_scripts/fea_a_fem2d_avisos.md`) deja sin
traducir cuatro grupos que tocan al agua (N12 del análisis). Leído el código de `ogr_fem2d` (v0.0.182), sin
calcular nada, esto es lo que es hueco de FEM2D y lo que es solo del traductor:

- **Retención obligatoria en el transitorio**: 26 modelos, y el traductor los bloquea. **Hueco de FEM2D**: es I-60.
  `model/flow.py:441-445` (`_refuse_materials`, 018, D3) pide la retención de todo material de un transitorio. Lo
  trata D17.
- **Condiciones de filtración que cambian en fases posteriores**: 26 modelos, bloqueados. **Hueco solo del
  traductor.**
  - FEM2D las tiene: `FlowCondition` lleva `active` y `values` por fase (`model/model.py:813-826`).
  - Cada fase del transitorio monta las suyas con `stage_conditions(ctx, fm, k)` (`model/flow.py:492-495`), y el
    permanente igual (línea 559).
  - Lo que FEM2D no tiene es la condición que cambia **dentro** de una fase: la «altura total en el tiempo» del
    programa de referencia, 22 modelos, también bloqueados. Es 018-09: el núcleo sigue con un solo `bcs` por
    `TransientStage` (punto 4 del pedido a OGR-Core; spec 048). Fuera de esta spec.
- **Agua embalsada** (los bloques `pondedwaterload` y `pondedinitialstress` del motor de referencia): 25 modelos.
  El traductor no los bloquea: los traduce sin esa agua. **Hueco solo del traductor.**
  - FEM2D la tiene desde la 010 (D4): `model/water.py:40-47` y `_ponded` (línea 361), llamada en la línea 281.
  - La embalsa el nivel freático de la fase: solo un nivel freático embalsa (`WaterSurface`,
    `model/model.py:726-731`).
  - Con filtración por elementos finitos, una altura total sobre el terreno no carga si ningún nivel freático la
    embalsa, y el resultado lo dice (017, D12; `_unponded_heads`, `model/translate.py:674`). El traductor tendría
    que dar ese nivel.
  - D2 cambia cómo se integra esa carga, no si existe.
- **Resistencia no saturada φ_b**: 20 modelos. El traductor no los bloquea: los traduce sin φ_b y lo avisa como
  aproximado. **Hueco de FEM2D**, y cerrado sin hacer por la propietaria el 2026-12-17 (018-05).
  - La resistencia no saturada de FEM2D es la χ de Bishop y sus variantes (`CHI_METHODS`,
    `model/model.py:305-309`; el campo `chi`, línea 502).
  - Solo vale con la presión del flujo (`model/model.py:2744`).
  - Al abrir un `.ogr` de Slip2D, φ_b «no viene, y se dice» (`model/import_slip2d.py:424-425`).
  - No entra en esta spec salvo que ella lo pida: el dato nuevo es solo el recuento.

Los ejemplos que da el recuento para los tres primeros grupos son modelos de VER-SLP-120 (desembalse rápido, la
spec 048), y de VER-SLP-111 en el agua embalsada. Agrupar los 50 modelos sin traducir por la función de FEM2D que
los bloquea es REP-38, de la 052.

### Las fuentes

Ya en `Bibliografia`, y leídas por las specs que se citan:

- **Zienkiewicz y Taylor (2000)**, §19.3, ecs. (19.68)–(19.90) (spec 019): Biot, la continuidad con 1/M y el
  esquema θ. El término S ∂pₛ/∂t sale de escribir la continuidad con p = pₛ + pₑ: **por comprobar en T1** sobre
  la ec. (19.77).
- **de Borst (2017)**, ecs. (30) y (33)–(36): α y M de Biot (019, D7).
- **Terzaghi**, a través de la deducción de `019-…/comprobaciones/terzaghi.py`: p/q = Σ (2/M) sin(Mz/H) e^(−M² Tv),
  U = 1 − Σ (2/M²) e^(−M² Tv) y cv = k Eoed/γw (019, «Las fuentes»). Terzaghi (1923) no está.
- **Dall'Amico, Endrizzi, Gruber y Rigon (2011)**, en `13_Termico_y_cambio_de_fase`, leído su §2: T* = T_m +
  g T_m ψ_w0/L_f (ec. 17) y ψ(T) = ψ_w0 + L_f (T − T*)/(g T*) (ec. 19), con van Genuchten. **Por releer en T1** las
  unidades de ψ y de T (kelvin) y los signos.
- **van Genuchten (1980)**, θ(ψ), a través de la 018, D3. El original no está en la carpeta.
- **Hoek (2023)**, V = ½ γw z_w² en la grieta (020, D3).
- **Lo que no está**: Thiem (GW-15 se dedujo en la 017); Biot (1941), Lewis y Schrefler (1998); Yan et al. (2019)
  de EJ-THM-01 (029-04, cerrado sin fuente). No se buscan: no están en las listas A ni B del plan de cierre (§4).

### Decisiones

**Alcance**

- **D1. Las 11 entradas, en cuatro partes**, más una quinta si la propietaria mete las dudas:
  - **A, el agua en el modelo**: 010-11 (D2), 020-03 (D3) y REP-29 (D4).
  - **B, la consolidación**: 018-04 con 019-03 (D5), 019-07 (D6), 019-10 (D7) y 019-12 (D8).
  - **C, el térmico**: 029-03 (D9), y 034-04 con 034-05 (D10).
  - **D, los casos y el cierre** (D11).
  - **E, solo si entran**: I-60 (D17), 018-08 (D18) y 029-04 (D19).
  - De 019-07 se hace solo el exceso inicial. La cavitación y el caudal del exceso se cierran sin hacer al
    cerrarla, como dijo el plan («no la cavitación ni el caudal sin caso»). 019-11 sigue cerrada: su parte del
    almacenamiento es D5.
  - *Alternativa*: partirla en dos specs, el agua y la consolidación por un lado y el térmico por otro. Es la
    mayor de las specs medianas del plan.

**El agua en el modelo (parte A)**

- **D2. El embalse, exacto en el lado que el nivel corta** (010-11).
  - La tracción de un lado de embalse pasa a ser **γw max(0, nivel − y(s)) en cada punto de integración**, con
    y(s) la del propio lado. El tramo mojado se integra solo: se busca el s₀ donde y(s₀) = nivel (en un T6 curvo,
    la raíz de un polinomio de grado 2) y se aplica Gauss en [0, s₀] o en [s₀, 1]. Así la integral es exacta,
    también en un lado curvo mojado entero.
  - En el motor, `EdgeLoad` gana un campo opcional con el nivel y γw, una «presión hidrostática». El motor sigue
    sin saber de superficies (regla 11): recibe un número. `edge_forces` y `_cut_edge_forces` lo integran.
  - **Regla 9**: mueve los números de los casos con embalse cuyo nivel corta un lado. El 047 seguro (es una
    comparación, sin tolerancia); el 023 quizá; el 022 no debería, porque su nivel queda por encima de todo el
    talud. T1 lo mide antes de tocar nada. La malla de los casos no cambia; si uno sale de su tolerancia, se
    para y se reporta (regla 6).
  - *Alternativa*: dejar la aproximación, que la malla afina, y cerrar 010-11.
- **D3. El agua de la grieta por nivel freático o piezométrica** (020-03).
  - Dos modos más en `CRACK_WATERS`, «del nivel freático» y «de la piezométrica», y **la grieta nombra la
    superficie**: aquí no hay «la primera de su clase» (010, D11).
  - Es la misma superficie en todas las fases. *Alternativa*: una por fase, como los materiales (010, D3).
  - `properties()` construye el `water_table` o el `piezos` del núcleo con los vértices de esa superficie.
  - **Si la superficie no cubre la x de un punto de la zona, el cálculo se niega con el motivo**, antes de
    llamar al núcleo, que daría la grieta seca sin decirlo.
  - Al abrir un `.ogr` de Slip2D, esos dos modos pasan a venir, con su superficie. La 020, D20, cambia en eso.
- **D4. «Del anillo entero» en cada caudal en axisimetría** (REP-29).
  - El balance, las secciones, el caudal en un vértice y el agua almacenada lo dicen en la ventana, en el
    informe y en las unidades de la API: «m³/s (anillo entero)» y «m³ (anillo entero)» en axisimetría, «por metro»
    en deformación plana. Los números no cambian.
  - Lo mismo en las líneas del calor, que hoy lo dicen solo en una nota aparte.
  - Regla 2: los textos nuevos, con su traducción.

**La consolidación (parte B)**

- **D5. El almacenamiento desde la elasticidad: la consolidación desacoplada** (018-04, 019-03).
  - La propiedad hidráulica elige su mv: **dado** (hoy, sin defecto) o **de la elasticidad del material**,
    mv = 1/Eoed con Eoed = E(1 − ν)/((1 + ν)(1 − 2ν)) (la de `terzaghi.oedometric`).
  - Con Kw y n del material (019, D7), **Ss = γw (mv + n/Kw)**. En una dimensión es la continuidad de Biot con la
    tensión total constante, así que el desacoplado coincide con el acoplado. *Alternativa*: Ss = γw mv, como hoy.
  - **E y ν, los de la ley**: elástica, Mohr-Coulomb, Drucker-Prager y Hoek-Brown. Una ley sin E constante
    (Duncan-Chang, Cam-Clay, Hardening Soil y las demás de la 022 a la 026) **se niega con su motivo**.
  - Con E variable con la profundidad (020, D13), un mv por elemento: el núcleo tiene el almacenamiento por
    elemento desde la v0.2.26 (hoy se fija la v0.2.36: a revisar al abrir). T1 comprueba que la llamada lo
    admite; si no, se niega.
  - **Regla 12**: con el resultado, «mv de la elasticidad: 1/Eoed con E y ν del material de la fase».
  - En dos dimensiones el desacoplado no es el acoplado (no tiene el efecto de Mandel y Cryer). Se dice en la
    ayuda; CON-08 sería una comparación con el 049, no una validación.
- **D6. Un exceso inicial impuesto en una fase de consolidación** (019-07).
  - Un exceso uniforme dado (kPa) al empezar una fase que dura, en los elementos acoplados.
  - **El problema**: un exceso solo no está en equilibrio. Con agua incompresible y sin carga que lo lleve, el
    instante no puede cambiar ni el volumen ni la tensión efectiva. En Terzaghi, el exceso inicial q viene con la
    carga q.
  - **T1 deduce, con la columna de Terzaghi, qué tiene que acompañar al exceso para que la fase empiece en
    equilibrio.** Si hay una definición limpia, se hace y se valida contra Terzaghi con p₀ uniforme (debe dar lo
    mismo que la carga instantánea del 048).
  - **Si no la hay, recomiendo cerrar 019-07 entera**: el exceso inicial del desacoplado ya existe (018, D5, caso
    043), y con D5 queda completo.
- **D7. U como resultado** (019-10).
  - **U(t) = 1 − ∫pₑ(t) dV / ∫pₑ(t₀) dV** sobre los elementos acoplados, con la pₑ lineal de sus esquinas y la
    regla del elemento (exacta).
  - **t₀** es el final del último instante no drenado antes de la consolidación o, si no lo hay, el comienzo de la
    primera fase de consolidación de la serie. Se dice con el resultado (regla 12).
  - Con ∫pₑ(t₀) = 0 no hay U, y se dice. Con excesos de los dos signos U puede salir de [0, 1]: también se dice.
  - Es por disipación, sin asiento de referencia. Lo que la 019, D11, decía que faltaba era una definición, y
    esta no necesita asiento.
  - Va a la interpretación (por fase), a la historia y al informe.
- **D8. El término S ∂pₛ/∂t** (019-12).
  - Cuando la presión de la fase cambia de pₛ,ₖ₋₁ a pₛ,ₖ en una fase de consolidación, el cambio es **lineal en
    el tiempo dentro de la fase**, como las cargas (019, D5). En las filas de p de cada paso entra S Δpₛ del paso.
  - Con S = 0 (agua incompresible, el defecto) no cambia nada, bit a bit.
  - T1 comprueba en Z&T (19.77) el término, y lee en `engine/analysis.py` cómo entra hoy el cambio de pₛ entre
    fases.
  - **Regla 7**: un test con Kw finito y pₛ que cambia mueve el número.

**El térmico (parte C)**

- **D9. Una temperatura que varía a lo largo de un tramo** (029-03).
  - Una temperatura impuesta en un tramo admite **dos valores por fase, al principio y al final del tramo**, y en
    medio, lineal con la longitud recorrida sobre la cadena de segmentos. La función del tiempo multiplica los
    dos. Con un valor, como hoy.
  - Solo la temperatura. *Alternativa*: también la temperatura del medio de una convección y el flujo de calor.
  - En un nudo compartido por dos tramos con valores distintos, la regla de hoy (un vértice manda; si no, el
    `ModelError` de las dos temperaturas).
  - THM-02 queda como comparación (029, D26).
- **D10. El agua que se hiela, desde el flujo y desde la retención** (034-05 y 034-04, en una tanda).
  - **034-05**: el contenido θ de un material que se hiela puede ser **«el del flujo»**. Es el θ de su retención
    a la altura de presión del flujo de la fase, por triángulo del flujo, llevado a los puntos del calor. En un
    transitorio, el del final de la fase, como la velocidad (034-08): se dice con el resultado. Hace falta un
    material con flujo y retención; si no lo tiene, se niega.
  - **034-04**: una curva más, **«desde la retención»** (Dall'Amico et al. 2011, ecs. 17 y 19). Por debajo de
    T*, θ_w(T) = θ(ψ(T)) con la van Genuchten del material.
    - ψ_w0 sale del flujo si θ es «el del flujo». Si θ se da, sale de invertir la retención.
    - La temperatura, en kelvin en la ecuación, convertida en un solo sitio.
  - No se pide nada al núcleo.
  - Ningún caso lo mueve hoy (034, D19). La validación es la identidad analítica (abajo) y el test de la regla 7.

**Los casos y el cierre (parte D)**

- **D11. Los casos** (números al abrirla):
  - **CON-07**, la consolidación desacoplada en una dimensión, contra Terzaghi, exacta (D5);
  - **U del 048** frente a la serie de Terzaghi (D7), como una comprobación más del caso, con su malla y su
    tolerancia escrita antes de medir;
  - el 022, el 023 y el 047 medidos otra vez con D2. Sus tolerancias no cambian;
  - las identidades de abajo, en la suite.
  - CON-08 (desacoplado en dos dimensiones), **solo como comparación** con el 049. *Recomiendo* no montarlo.

**La interfaz, el archivo y la forma**

- **D12. Lo que se ve** (reglas 2, 3 y 12):
  - el origen de mv, en el diálogo de la propiedad hidráulica y en el informe;
  - U, en la interpretación, la historia de un punto y el informe;
  - los dos valores de la temperatura, en el diálogo de condiciones térmicas;
  - los dos modos nuevos del agua de la grieta, con su superficie, en su diálogo;
  - «del flujo» y «desde la retención», en el diálogo del agua que se hiela;
  - el exceso inicial (si D6 sigue), en el de fases;
  - «anillo entero», donde diga D4. Todo en los menús de hoy.
- **D13. El archivo pasa de la versión 34 a la 35**, que lee la 34.
  - Los campos nuevos: el origen de mv, la superficie de la grieta, el valor final de una temperatura, θ del flujo
    y la curva desde la retención, y el exceso inicial si D6 sigue.
  - La huella, las ediciones y las operaciones de la API y el MCP, con ellos.
- **D14. Nada que pedir a OGR-Core; `rust/` no cambia.** `water_level_at` ya tiene los dos modos. El almacenamiento
  por elemento llegó en la v0.2.26 (FEM2D fija hoy la v0.2.36: a revisar al abrir). θ por triángulo ya se
  guarda. Las cargas, el acoplamiento y el calor están en Python para las dos variantes.
- **D15. Versiones**: una por parte, **A**, **B**, **C** y **D**, y **E** si entra algo de las dudas.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Regla nueva: **las versiones se numeran
    al abrir la spec, a partir de la que tenga `main` ese día** (hoy, v0.0.182). A es la v0.0.N, B la v0.0.N+1, C
    la v0.0.N+2, D la v0.0.N+3 y E, si entra, la v0.0.N+4.
- **D16. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D. La cavitación y el caudal del exceso (019-07) se
  cierran; 019-11 sigue cerrada.

**Solo si la propietaria mete las dudas (parte E)**

- **D17. I-60: la retención no se exige mientras el material siga saturado.**
  - Un material sin retención entra en un transitorio. Al núcleo se le da θr = θs: un material que no suelta agua
    por succión. No es un valor por defecto: es lo que significa «sin retención».
  - Si al final de una fase algún punto de ese material tiene succión, el cálculo lo dice y pide la retención.
  - La ley «simple» y la retención en tabla siguen fuera (018, D6).
  - *Alternativa*: mantener la 018, D3, y cerrar I-60.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* **GW-17, caso 1 (N5)**, de
    `VER-GW-17…/comparacion.md`:
    - El modelo distribuido del programa de referencia lleva **k = 4,9·10⁻⁵ m/s**, no el 10⁻⁵ del manual.
    - Sus resultados cuadran con Cv ≈ 4,995·10⁻⁴ m²/s y no con el 1,019·10⁻⁴ del manual. Ese Cv es una
      deducción de la reproducción: sale de esa k y de la pendiente 0,01 1/kPa de su curva de contenido de agua.
    - FEM2D (caso 043) se montó con los datos del manual y cumple Terzaghi con un error de 0,34 % de P o menos.
      La referencia, frente a Terzaghi con su propio Cv, da hasta un 2,27 % de P.
    - **Con el programa de referencia solo se compara a igual factor de tiempo**, nunca a igual t.
    - El caso 2 (drena solo por arriba) sí usa la k del manual, y FEM2D no lo tiene montado.
    - Para D17 no cambia nada: el test de T22 compara el 043 consigo mismo, con retención y sin ella. Revisar qué
      datos del manual no casan con los del modelo distribuido es REP-37, de la 052.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* **El traductor (N12)**: los 26 modelos
    transitorios que no traduce por I-60 son los que da arriba «Lo que bloquea al traductor en el agua».
    - D17 sola los destraba solo si sus materiales siguen saturados. Si alguno se desatura, el aviso de D17 pide
      la retención, y la ley «simple» y la tabla que usa el programa de referencia siguen fuera (018, D6).
    - Los ejemplos del recuento son desembalses (VER-SLP-120), donde el nivel baja. Cuántos de los 26 quedan
      saturados no se sabe, y no se supone: lo dirá REP-38 (052).
- **D18. 018-08: el transitorio desde un nivel freático.** *Decidido el 2026-12-29 por encargo de la propietaria.* Entra (D-C del análisis, §7).
  - `FLOW_INITIALS` gana `"water_table"`: h = y_nf(x) en cada nudo, la carga hidrostática bajo el nivel y la
    succión hidrostática encima. Va al núcleo como `initial_head`, como la altura uniforme.
  - El nivel lo nombra el modelo. Si no cubre la x de un nudo, se niega.
  - El campo **por material** sigue fuera (es del núcleo y ningún caso lo pide).
- **D19. 029-04: recomiendo que siga cerrada.** *Decidido el 2026-12-29 por encargo de la propietaria.* Sigue cerrada, y EJ-THM-01 se mide
  con los 47 tubos dibujados como huecos con convección en su contorno (T24), como comparación (D-C del análisis,
  §7). La convección en un nudo no se hace.
  - La convección en un nudo, h P (T∞ − T), es un sumidero puntual. La temperatura del nudo no es la de la pared
    del tubo y depende del tamaño de la malla (por comprobar en T1). No hay fuente aquí para corregirlo.
  - Los tubos de EJ-THM-01 se pueden dibujar hoy como huecos con la convección en su contorno: eso es lo fiel.
    Lo que lo hace pesado es I-85, de la spec 040.
  - *Alternativa*: hacerla, con la dependencia de la malla dicha con el resultado y EJ-THM-01 como comparación.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* 029-04 la cerró la propietaria. **Lo
    nuevo es el dato medido (N6)**, para que ella decida (D-C del análisis). Espesor helado (T ≤ −2 °C) en la clave
    del túnel a los 30, 80 y 130 días, de `EJ-THM-01…/comparacion.md`:

    | | 30 días | 80 días | 130 días |
    |---|---:|---:|---:|
    | El programa de referencia (calculado, tubos separados) | 0,83 m | 2,03 m | 3,06 m |
    | FEM2D, cortina continua | 0,95 m | 2,36 m | 3,37 m |
    | Publicado (Yan et al. 2019, simulación; el manual da lo mismo) | 0,7 m | 2,0 m | 3,0 m |
    | En obra (Yan et al. 2019) | — | — | 2,6–4,1 m |

    - El montaje de FEM2D es una aproximación: los 47 tubos son un anillo con convección y h repartida (19,46
      W/m²/°C), y una sola capacidad calorífica (la no congelada, 2,09·10⁶; la referencia usa 2,8·10⁶ congelado).
    - En la clave, FEM2D da un 10–16 % más que la referencia calculada. Es lo que se espera de una cortina
      continua: no hay suelo caliente entre los tubos que retrase la unión de los cilindros helados.
    - **En el lateral (y = 1 m) la diferencia es mayor**: la referencia da 0,59 / 1,52 / 2,59 m y FEM2D 1,39 /
      2,35 / 3,41 m. **No se ha investigado**; en la referencia los tubos están separados.
    - El dato no dice si la convección en un nudo cerraría esa diferencia. Para saberlo habría que hacerla o dibujar
      los tubos como huecos (arriba). Todo es comparación, nunca valor esperado (AGENTS.md).
    - Yan et al. (2019) no está en `Bibliografia` (abajo, «Las fuentes»): sus cifras vienen de la comparación de la
      reproducción.

## Contexto y objetivo

Quedan huecos pequeños en el agua y el calor que los casos ya rozan:
- el embalse se integra aproximado donde el nivel corta un lado;
- el agua de una grieta no puede seguir el nivel freático;
- el caudal axisimétrico se rotula «por metro», aunque es del anillo;
- la consolidación no tiene el desacoplado, ni U, ni un exceso inicial, ni el término del agua de la fase;
- una temperatura no puede variar a lo largo de un tramo;
- el agua que se hiela no sale del flujo.

Ninguno pide al núcleo. Varios tienen una referencia exacta (Terzaghi en una dimensión, un campo lineal, la
integral de una presión triangular).

## Usuarios / actores

El ingeniero de presas, terraplenes y taludes con agua; el que calcula asientos en el tiempo; el de terreno
helado; el agente vía MCP, que lee las unidades de la API.

## Historias de usuario

- H1: Como ingeniero quiero que el empuje del embalse no dependa de dónde cae el nivel sobre un lado.
- H2: Como ingeniero quiero que el agua de la grieta siga el nivel freático de mi modelo.
- H3: Como ingeniero quiero leer el caudal de un pozo axisimétrico con su unidad correcta.
- H4: Como ingeniero quiero una consolidación desacoplada con mv de mi material, y el grado U por fase.
- H5: Como ingeniero quiero imponer una temperatura que varíe a lo largo de un contorno.
- H6: Como ingeniero de terreno helado quiero que el agua que se hiela sea la que da el flujo.

## Requisitos funcionales (EARS)

- RF-1: CUANDO el nivel del embalse corta un lado, EL SISTEMA integra la presión γw (nivel − y) solo en el tramo
  mojado, exacta (D2).
- RF-2: CUANDO una grieta toma su agua del nivel freático o de una piezométrica, EL SISTEMA usa la superficie que
  la grieta nombra (D3).
- RF-3: SI esa superficie no cubre la x de un punto de la zona, ENTONCES EL SISTEMA no calcula y dice por qué (D3).
- RF-4: MIENTRAS el modelo sea axisimétrico, EL SISTEMA dice «anillo entero» en cada caudal y volumen de agua, en
  la ventana, el informe y la API (D4).
- RF-5: CUANDO la propiedad hidráulica toma mv de la elasticidad, EL SISTEMA usa Ss = γw (1/Eoed + n/Kw) con E y ν
  del material de la fase, y lo dice con el resultado (D5).
- RF-6: SI el material no tiene E constante, ENTONCES EL SISTEMA niega ese mv con su motivo (D5).
- RF-7: CUANDO una fase de consolidación lleva un exceso inicial, EL SISTEMA empieza con él (D6, si sigue).
- RF-8: EL SISTEMA da U por fase de consolidación, con su t₀ dicho (D7).
- RF-9: MIENTRAS el agua sea compresible y la presión de la fase cambie en una consolidación, EL SISTEMA incluye
  S ∂pₛ/∂t (D8).
- RF-10: CUANDO una temperatura impuesta tiene dos valores, EL SISTEMA la interpola linealmente a lo largo del
  tramo (D9).
- RF-11: CUANDO el contenido de un material que se hiela es «el del flujo», EL SISTEMA toma θ del flujo de la fase
  (D10).
- RF-12: CUANDO un material usa la curva «desde la retención», EL SISTEMA da θ_w(T) con las ecs. 17 y 19 de
  Dall'Amico et al. (2011) (D10).
- RF-13: Cada opción nueva lleva el test que mueve el número (regla 7), y cada texto, su traducción (regla 2).

## Validación numérica

- **El embalse** (D2): la integral exacta de una presión triangular sobre un lado cortado a media altura,
  resultante ½ γw d² y su punto de aplicación, frente a las fuerzas de los nudos. Y la identidad de la 010, D16 (2),
  «sumergido = seco con γ′», con el nivel cortando lados, ahora sin error de malla.
- **La grieta** (D3): con un nivel freático horizontal a la cota y_w, lo mismo que el modo «bajo una cota» y_w, bit a
  bit. Con uno inclinado, p = γw (y_nf(x) − y) punto a punto. La comparación con Slip2D que pedía el plan es eso, una
  comparación.
- **El desacoplado** (D5): **CON-07 contra Terzaghi**, exacto en una dimensión (`terzaghi.py`); y la identidad «el
  desacoplado en 1D = el acoplado del 048» con los mismos E, ν, k, n y Kw.
- **El exceso inicial** (D6): Terzaghi con p₀ uniforme, igual a la carga instantánea del 048.
- **U** (D7): U = 1 − Σ (2/M²) e^(−M² Tv) de Terzaghi en el 048. En una dimensión, U por disipación coincide con U
  por asientos.
- **S ∂pₛ/∂t** (D8): una identidad de la conservación de la masa, por deducir en T1. Por ejemplo, una muestra
  confinada casi impermeable con Kw finito: la presión total no cambia cuando cambia pₛ, y sin el término sí.
- **La temperatura lineal** (D9): un rectángulo con T = a + bx + cy impuesta en su contorno da ese campo en todos
  los nudos (la prueba de la parcela del calor). THM-02, comparación.
- **El agua que se hiela** (D10): la identidad con las ecs. 17 y 19, punto a punto. Con ψ_w0 = 0, T* = T_m. En
  T = T*, θ_w = θ(ψ_w0). Una columna saturada con θ «del flujo» da lo mismo, bit a bit, que con θ = θs dado.
- Los casos de la reproducción (EJ-UNS-01, EJ-THM-01) son comparaciones, nunca validaciones (AGENTS.md).

## Requisitos no funcionales

- Las dos variantes del motor siguen dando el mismo número (spec 001).
- Un modelo que no use nada nuevo da los mismos bits que hoy, salvo los casos de embalse de D2.
- Un archivo de la versión 34 se abre igual.

## Casos límite

- El nivel justo en un extremo del lado, o tangente a un lado curvo: s₀ en el extremo; sin tramo mojado nulo.
- Una grieta cuya superficie no llega: se niega (D3).
- Axisimetría con un caudal en un vértice del eje (r = 0): como hoy.
- mv de la elasticidad con ν → 0.5: Eoed → ∞, mv → 0. Se niega ν = 0.5 (ya lo niega la ley).
- U con ∫pₑ(t₀) = 0, o con excesos de los dos signos (D7).
- Una temperatura con dos valores en un tramo de un solo segmento: lineal en él.
- θ «del flujo» en un material sin flujo en esa fase: se niega.

## Fuera de alcance

- La cavitación y el caudal impuesto del exceso (019-07): se cierran sin hacer.
- α ≠ 1 y Ks (019-04), la permeabilidad intrínseca (019-11): cerradas.
- El campo inicial del flujo por material (018-08, la parte del núcleo).
- Las condiciones que cambian dentro de una fase (018-09): pedido a OGR-Core; spec 048.
- Las unidades de tiempo del proyecto (018-15): spec 040.
- La convección en un nudo (029-04), salvo que entre (D19).
- La validación que no ve lo que el cálculo rechaza (REP-04): spec 038.

## Criterios de finalización

- [x] Todos los RF con su test en verde
- [x] CON-07 (caso 099) y U dentro de tolerancia; el 022, el 023 y el 047 no cambian con D2 (D11)
- [x] Todo texto nuevo con traducción española
- [x] Lo que queda fuera, anotado en `spec/pendientes.md`; las 11 entradas, marcadas (019-07 y lo que no se haga,
      cerrado con su porqué)
- [x] Toda acción nueva en un menú
- [x] La carpeta, en `spec/completed/` con las rutas que la citan, por el encargo de la propietaria

## Dudas abiertas

Ninguna: resueltas en «Revisión del 2027-01-01». Las del borrador, como estaban:

- [NECESITA ACLARACIÓN] **D1–D16**, para su OK. Las de fondo: D2 (mueve casos), D5 (Ss con n/Kw) y D6 (el
  exceso inicial, o cerrarlo).
- [NECESITA ACLARACIÓN] **I-60** (GW-17): ¿entra como entrada nueva con D17? La reproducción la puso bajo 034-04 y
  034-05, que son otra cosa. *Recomiendo*: sí. Es pequeña y quita una retención inventada en cada transitorio
  saturado.
- *Decidido el 2026-12-29 por encargo de la propietaria.* ~~**018-08** (EJ-UNS-01)~~: entra con D18. Era: cerrada «mientras ningún caso lo pida». Ahora un caso lo pide,
  aunque allí el nivel drena en los cinco años y el efecto final es pequeño. ¿Entra con D18? *Recomiendo*: sí. No
  pide al núcleo, como decía su cierre, y es una opción más del campo inicial.
- *Decidido el 2026-12-29 por encargo de la propietaria.* ~~**029-04** (EJ-THM-01)~~: sigue cerrada; los tubos, como huecos (D19, T24). Era: cerrada sin fuente. ¿Entra con D19? *Recomiendo*: no; dibujar los
  tubos como huecos, y aligerar I-85 en la 040.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Con el dato de N6 (D19): la cortina
    continua da en la clave un 10–16 % más que la referencia, y en el lateral bastante más, sin investigar. La
    recomendación no cambia; lo que cambia es que la diferencia ya está medida.
- [NECESITA ACLARACIÓN] *Completado con la reproducción terminada (2026-12-29, sin aprobar).* **φ_b (018-05)**,
  cerrada sin hacer por la propietaria el 2026-12-17. El traductor la deja fuera en 20 modelos (arriba, «Lo que
  bloquea al traductor en el agua»). ¿Sigue cerrada? *Recomiendo*: sí. El recuento es el único dato nuevo, y la
  048 ya deja fuera el caso 3 de SLP-120 por lo mismo.
