# Entrada del motor

> Spec 002, RF-1 y RF-2. Código: `ogr_fem2d/engine/model.py`; tests:
> `tests/test_engine_input_v002.py`. Es lo que el modelo (spec 004) tiene que entregar al motor.

El motor recibe **datos discretos** (regla 11 de `AGENTS.md`): nudos, elementos, materiales,
tensiones iniciales y fases. No sabe de contornos, menús ni unidades de usuario: todos los números
llegan en **un único sistema coherente de unidades** que elige quien llama (por ejemplo m, kN, kPa y
kN/m³), y la conversión desde las unidades del usuario se hace en un solo sitio, fuera del motor.

## Convenios

| Qué | Convenio | De dónde |
|---|---|---|
| Signo de las tensiones | **tracción positiva** | spec 001, D1 |
| Vector de tensiones | (σxx, σyy, σzz, τxy) | spec 001 |
| Axisimetría | x es el radio r, y es el eje z; σzz es la circunferencial σθθ; el eje es x = 0 y el modelo está en x ≥ 0 | spec 002, plan, «Convenio» |
| Gravedad | según −y, con el peso específico de cada material | — |
| Cargas y desplazamientos impuestos | **en totales**: el estado al final de la fase, no lo que añade | spec 001, D2 |
| Fuerzas en axisimetría | las del **anillo entero** (2π r por la fuerza por unidad de longitud de circunferencia) | spec 002, D2; Zienkiewicz y Taylor (2000), §5.2.6 |
| Orden de los nudos de un elemento | esquinas en sentido **antihorario**; en el T6, después los nudos de los lados: el lado k va de la esquina k a la k + 1 (módulo 3) y su nudo intermedio es el k + 3. En los cuadriláteros (spec 021, D2), cuatro esquinas antihorarias y, en el Q8, el nudo del lado k (de la esquina k a la k + 1, módulo 4) en el lugar 4 + k | Zienkiewicz y Taylor (2000), §4.2.1; §8.6, fig. 8.10 |

## El modelo: `EngineModel`

| Campo | Qué es |
|---|---|
| `analysis` | `"plane_strain"` (deformación plana) o `"axisymmetric"` |
| `nodes` | coordenadas (x, y) de cada nudo; el índice de la lista es el número del nudo |
| `elements` | nudos de cada elemento: **todos** de 3 nudos, **todos** de 6, **todos** de 4 o **todos** de 8 (un tipo por modelo; los cuadriláteros, spec 021) |
| `materials` | `Material(law, unit_weight)`: la ley (`Elastic`, `MohrCoulomb`, `DruckerPrager`, `HoekBrown`, `PowerCurve` o, desde la spec 022, `Anisotropic` y `DuncanChang`, desde la 023 `ModifiedCamClay`, desde la 024 `StrainHardening` (cuya tabla viaja con la ley, `interface.Geometry.laws`) y desde la 025 `JointedRock` (una matriz elástica, Mohr-Coulomb o Hoek-Brown con sus familias de planos, que viajan igual), con el contrato de `docs/motor/leyes.md`) y el peso específico (0 = sin peso propio). **Los valores por punto** (spec 020, D12): `point_values`, para cada parámetro que varía (`young`; `cohesion` en Mohr-Coulomb y Drucker-Prager; `tension` y `residual_tension` en Mohr-Coulomb; `d` en la curva potencial), un valor por punto de integración del modelo, en el orden de `initial_stresses`, o `None` donde vale el del material; la ley de un punto es la del material con sus valores (`law_at`), y llega a las tres variantes por la tabla de materiales por punto. E variable no va en un elemento acoplado a su agua (D14). Su agua (spec 019, `consolidacion.md`): `permeability`, el tensor de conductividad (k_xx, k_yy, k_xy), longitud/tiempo (`None`: no es poroso); `storage`, 1/M = n/Kw (0: agua incompresible); `undrained`, si su exceso crece en un instante. Su masa en una fase dinámica (spec 028): la de su peso, o la de `inertia`, el peso específico que da masa sin cargar |
| `water_unit_weight` | γw (spec 019, D10): la conductividad entre γw es la movilidad del exceso; 9.81 por defecto |
| `element_material` | índice del material de cada elemento |
| `stages` | la secuencia de fases (al menos una) |
| `sections`, `beams` | los revestimientos (spec 013, `vigas.md`): las secciones (`Section`: componentes `Component` con E, ν, espesor o A e I, resistencias y peso; la formulación, `euler_bernoulli` o `timoshenko`; las capas) y las vigas (`Beam`: sus nudos, dos o, en Timoshenko, tres; el índice del giro de cada nudo; su sección). Los giros son 0, 1, …; dos vigas con el mismo índice comparten el giro. Un modelo puede tener vigas y ningún triángulo |
| `bolt_sections`, `bolts` | los bulones (spec 014, `bulones.md`), **por metro** fuera del plano (D6): las secciones (`BoltSection`: EA; la capacidad a tracción y la residual, `None` elástica y residual `None` igual a la capacidad; la rigidez k y la resistencia q_max de su interfaz; el pretensado T0 y si en su fase de instalación es una fuerza constante) y los bulones (`Bolt`: sus puntos de la cabeza a la cola, sobre la recta y en orden; por punto, el índice de su grado propio o `None` si está **atado** a la roca, y entonces los elementos candidatos que lo contienen; por barra, los elementos de su interfaz (vacío: sin ella) y si lleva el pretensado; su sección). Los grados propios son 0, 1, … de todo el modelo |
| `joint_laws`, `joints` | las juntas (spec 015, `juntas.md`): las leyes (`JointLaw`: kn y ks; el criterio, elástica, Mohr-Coulomb o Barton-Bandis, con sus parámetros en radianes; la residual; φmáx; el factor de reducción y si el SSR la reduce) y los elementos junta (`Joint`: los nudos de su cara ⁻ y de su cara ⁺, coincidentes y en el mismo orden, dos o, con T6, tres; los elementos de las dos caras; su ley; la fase desde la que actúa su resistencia). La cara ⁺ es la de la izquierda de su primer nudo al segundo. Spec 016 (`interfaz.md`): `liner`, la cara de un revestimiento («minus», «plus» o ninguna), cuyo elemento puede ser `None` (un revestimiento entre dos juntas); `scale`, el factor de sus fuerzas y su rigidez (1 por defecto; el fuste de un pilote); un lado de seis nudos puede ser curvo (el intermedio fuera del centro, dentro de su mitad central) |
| `infinites`, `infinite_pole` | los elementos infinitos del contorno exterior (spec 016, `infinitos.md`): por lado, sus nudos (dos, o tres con T6; el dominio a la izquierda del primero al segundo) y su triángulo; el polo, uno por modelo |
| `link_laws`, `links` | los enlaces axiales (spec 016, `interfaz.md`): las leyes (`LinkLaw`: k; el lado de holgura, tracción, compresión o ninguno; el tope del otro y su residual) y los enlaces (`Link`: sus dos nudos, su dirección unitaria de a a b, su longitud, 1 si coinciden, y su ley) |
| `cut_elements`, `xfem_segments`, `xfem_separated`, `n_xfem_joints` | las juntas XFEM (spec 031, `xfem.md`): los elementos cortados (`CutElement`: el elemento, sus puntos `CutPoint`, cada uno con los k nudos de su parte, sus coordenadas de área en el elemento y su peso en su regla, que suman 1, y sus partes con sus triángulos en (ξ, η), para las cargas); los tramos de junta (`XfemSegment`: la junta, el elemento y los nudos de la parte de su derecha y de su izquierda, sus extremos, las coordenadas de sus puntos en cada elemento, su ley y la fase desde la que actúa su resistencia); las parejas de copias que separa cada junta (un nudo mientras no está instalada); el número de juntas. Las copias son nudos más, en el sitio de su nudo |
| `initial_stresses` | un tensor por punto de integración, elemento a elemento y en el orden de la regla del elemento; `None` es cero. Con agua son **efectivas**, como todas las tensiones del motor, que no les suma nada: el campo total del usuario lo convierte el preproceso (spec 010, `agua.md`). Los campos constante y gravitatorio se calculan fuera del motor, con `initial_stress.constant_field` y `initial_stress.gravitational_field`, que reciben compresión positiva (spec 002, D3 y su enmienda) |

**Puntos de integración por elemento** (spec 002, D1; Zienkiewicz y Taylor 2000, tabla 9.2). Un
elemento cortado por juntas XFEM (spec 031, D12) tiene los de sus subtriángulos, así que **los
datos por punto van en el orden de `EngineModel.points_of(e)`**, elemento a elemento:

| Elemento | Deformación plana | Axisimetría |
|---|---|---|
| T3 | 1 (centroide) | 1 (centroide) |
| T6 | 3 (centro de los lados) | 7 (interiores, ninguno sobre el eje) |
| Q4 | 4 (Gauss 2 × 2, tabla 9.1) | 4 (los mismos, interiores) |
| Q8 | 4 (Gauss 2 × 2, **reducida**: la de las fuentes de plasticidad, spec 021, D3); 9 (Gauss 3 × 3) con `full_integration` (spec 038, D15) | 4; 9 |

Los cuadriláteros (spec 021): el Q4 de la ec. (8.22) y el serendípito Q8 de la ec. (8.23) de
Zienkiewicz y Taylor (2000), isoparamétricos (`engine/reference/element_q4.py`, `element_q8.py`), con
el elemento general de `triangle.py` (que, pese al nombre, recibe la forma). La variante de Rust no
cambia: lee k de la anchura de `nodes` y recibe dN/dx, dN/dy, el peso y N/r de cada punto. **Un Q8
solo con el mínimo de apoyos es singular** con 2 × 2 (fig. 9.14, fig. 10.5: 13 incógnitas y 12
relaciones); dos ya no. Con `EngineModel.full_integration` (3 × 3) uno solo tampoco lo es: sus únicos modos
sin energía son los tres de sólido rígido. Es de todo el modelo, solo de Q8, y las tensiones iniciales y las
tablas por punto llevan entonces nueve valores por elemento.

## Cada fase: `Stage`

| Campo | Qué es |
|---|---|
| `active` | si cada elemento existe en la fase; quitar un elemento es excavarlo (RF-8) |
| `restraints` | `Restraint(node, x, y)`: desplazamiento nulo en x, en y o en los dos |
| `imposed` | `ImposedDisplacement(node, component, value)`: desplazamiento **total** de un grado de libertad (0 = x, 1 = y) |
| `nodal_loads` | `NodalLoad(node, fx, fy)`: fuerza **total** en un nudo |
| `point_loads` | `PointLoad(element, x, y, fx, fy)`: fuerza **total** en un punto de un elemento; el motor la reparte con las funciones de forma, fᵢ = Nᵢ(x, y)·(fx, fy) |
| `edge_loads` | `EdgeLoad(element, side, start, end, normal)`: tracción **total** por unidad de longitud a lo largo del lado `side`, lineal de su primera esquina a la segunda (uniforme: `start == end`; triangular: una de las dos nula). En ejes globales (x, y) o, con `normal=True`, como (normal, tangencial): normal positiva hacia fuera del elemento, que es tirar (tracción positiva); tangencial positiva de la primera esquina a la segunda. En axisimetría, por unidad de longitud del meridiano; el anillo lo pone el motor. `water` (spec 041, D2), opcional: (γw, ((x, nivel), …)), la presión hidrostática de una superficie libre, que se suma y se integra exacta aunque corte el lado (`agua.md`) |
| `steps`, `tolerance`, `max_iterations`, `max_cuts` | escalones, tolerancia del residuo relativo, iteraciones por escalón y particiones permitidas en la fase. **Cambian el resultado** y van con él (regla 12). Por defecto 20, 1e-7, 50 y 4, del estudio de la spec 007 (`convergencia.md`) |
| `factors`, `automatic`, `line_search` | en lugar de `steps`, la lista de factores de carga o el tamaño automático; y la búsqueda lineal, que va puesta por defecto (`convergencia.md`) |
| `pore_pressures` | el agua de la fase (spec 010, D1): una presión intersticial p por punto de integración, en el orden de `initial_stresses`, **positiva en compresión**; `None`, sin agua. Las leyes trabajan en tensiones efectivas, σ = σ′ − p m (`agua.md`). Los valores de los puntos de elementos inactivos no se usan |
| `unit_weights` | un peso específico por punto de integración en esta fase, en lugar del de los materiales (spec 010, D5: el saturado bajo un nivel freático); `None`, el de cada material |
| `element_material` | el material de cada elemento en esta fase (spec 012, D3), índices de `materials`; `None`, el de `EngineModel.element_material`. Un elemento activo que cambia de material conserva su tensión, sus variables internas vuelven a cero y sus puntos se devuelven a la superficie nueva (`fases.md`) |
| `beams_active`, `rotation_restraints`, `beam_loads` | las vigas instaladas en la fase (`None`: todas; spec 013, D9), los giros impedidos (índices) y las cargas repartidas sobre una viga (`BeamLoad`: (q_x, q_y) por unidad de longitud, **totales**, lineales del primer nudo al último, en ejes globales; D10). El peso de las vigas instaladas lo pone el motor (D8) |
| `bolts_active`, `bolt_loads` | los bulones instalados en la fase (`None`: todos; spec 014, D8) y las fuerzas sobre sus puntos propios (`BoltLoad`: según la dirección del bulón, de la cabeza a la cola; un arranque es negativa; **totales**; D9) |
| `joints_active` | los elementos junta instalados en la fase (`None`: todos; spec 015, D7); uno instalado está en la fase si los elementos de sus dos caras están activos (con la cara de un revestimiento, el de la otra, spec 016). Antes de instalarse, sus caras son un nudo |
| `xfem_active` | las juntas XFEM instaladas en la fase (`None`: todas; spec 031, D9); un tramo está en la fase si su junta está instalada y los elementos de sus dos lados activos. Antes de instalarse, las copias que separa son un nudo |
| `links_active` | los enlaces instalados en la fase (`None`: todos; spec 016, D6) |
| `held` | la fracción de la **fuerza de excavación** de cada elemento que sigue retenida al final de la fase, en totales, de 0 a 1 (spec 012, D1); `None`, ninguna: la fuerza se libera entera al quitar el elemento (`fases.md`) |
| `seismic` | los coeficientes pseudoestáticos de la fase (spec 020, D5–D7), **totales** como las cargas: (kh, kv), x a la derecha e y arriba. La fuerza de masa de cada punto del terreno es γ (kh, kv − 1), con el γ que la fase le da (el del material o `unit_weights`); no la llevan las cargas, las vigas, los bulones ni las juntas. Por defecto (0, 0): el peso de siempre, bit a bit |
| `dynamic`, `tied` | lo que hace dinámica la fase (spec 028, `dinamico.md`): `dynamic.Dynamic` con su duración, el esquema de Newmark, Rayleigh, la masa (consistente o concentrada, con su gravedad), las fuerzas y los movimientos con su función del tiempo, los contornos absorbentes, las ondas que entran, los campos libres, los muelles, amortiguadores y masas de los nudos, la velocidad inicial y los puntos con historia; los `steps` de la fase son sus pasos de tiempo. `tied`, los pares de nudos que se mueven igual en ella. Una fase estática no va después de una dinámica |
| `initial_excess` | el exceso uniforme con que empieza una fase de consolidación (spec 041, D6; 0), sumado al de cada elemento acoplado: parte del estado inicial, como las tensiones |
| `duration`, `drained`, `theta` | el agua de la fase (spec 019, `consolidacion.md`): cuánto dura (0, un instante; más, una consolidación, con las cargas lineales en el tiempo dentro de ella); los nudos donde el exceso es nulo; θ del esquema en el tiempo, de 1/2 a 1 (1 por defecto) |

## Reglas de validación

`validate()` comprueba todo lo que se puede comprobar antes de calcular y lanza `InputError` con
**todos** los problemas a la vez. Cada problema (`Problem`) dice la regla que incumple, el sitio
(fase, elemento, nudo o material) y por qué.

| Regla | Qué rechaza | Por qué |
|---|---|---|
| `analysis` | un tipo de análisis que no es ninguno de los dos | — |
| `nodes` | menos de tres nudos, o coordenadas que no son dos números finitos | — |
| `node_left_of_axis` | en axisimetría, un nudo con x < 0 | el eje es x = 0; a la izquierda, el radio sería negativo |
| `unused_node` | un nudo que no está en ningún elemento | no tendría rigidez: la matriz sería singular |
| `element_kind` | elementos que no son todos de 3, todos de 6, todos de 4 o todos de 8 nudos | un tipo por modelo (spec 002, plan; spec 021, D4) |
| `element_node` | un elemento con un nudo que no existe | — |
| `repeated_node` | un elemento que repite un nudo | — |
| `degenerate_element` | esquinas con área nula o en sentido horario (área por debajo de 10⁻¹⁰ veces el cuadrado del lado mayor); en un cuadrilátero, cualquiera de los cuatro triángulos de tres esquinas seguidas (no convexo) | el jacobiano sería nulo o negativo; en el Q4, det J es lineal en ξ y en η y su mínimo está en una esquina, donde vale la mitad del área de ese triángulo (spec 021, D7). La posición de los nudos intermedios del T6 y del Q8 la comprueba el elemento (det J > 0 en cada punto) y la malla |
| `element_material` | un índice de material que no existe, o un número de índices distinto del de elementos | — |
| `material` | E ≤ 0, ν fuera de (−1, 0.5), peso negativo; en Mohr-Coulomb, c < 0 o fuera de 0 ≤ ψ ≤ φ < 90°; un corte a tracción fuera de 0 ≤ σt < c cot φ; unos valores residuales incompletos, por encima del pico, con ψ > φ_r o con un σt_r sin corte o fuera de su rango; en Drucker-Prager, c < 0, fuera de 0 ≤ ψ ≤ φ < 90° o un ajuste desconocido; en Hoek-Brown, σci ≤ 0, mb ≤ 0, s fuera de [0, 1], a fuera de [0.5, 1), mg fuera de [0, mb], o unos residuales incompletos, por encima del pico o con mg > mb_r | los límites de la ley (de Souza Neto et al. 2008, §6.4.4 y §8.2; Clausen 2007, cap. 6; Hoek, Carranza-Torres y Corkum 2002; spec 008, D3, D5–D8, RF-7) |
| `plasticity_not_validated` | una ley plástica con un elemento y un análisis que ningún caso valida (`model.VALIDATED`): Mohr-Coulomb, Drucker-Prager o Hoek-Brown con T3; Drucker-Prager y la curva potencial en axisimetría; con cuadriláteros, lo que ningún caso valida: Mohr-Coulomb vale con Q4 y Q8 en deformación plana (casos 058 y 059) y con Q8 en axisimetría (caso 060), y Drucker-Prager, Hoek-Brown y la curva potencial no (spec 021, D6); Cam-Clay modificado y el endurecimiento y ablandamiento, solo con T6 y Q8, en los dos análisis (spec 023, D16; spec 024, D12); la roca diaclasada, solo con T6 y Q8 en deformación plana y con lo que admita su matriz (Hoek-Brown, T6; spec 025, D16); Hardening Soil, solo con T6 y Q8, en los dos análisis (spec 026, D14) | no está validado (spec 002, D6). Con T6, el Mohr-Coulomb vale en axisimetría desde la spec 008 (D12, con la zapata circular, caso 010) y el Hoek-Brown desde la v0.0.22 (D12 enmendada, con el hueco frágil del caso 012) |
| `initial_stresses` | un número de tensiones distinto del de puntos de integración, o una que no son cuatro números finitos | — |
| `no_stage` | ninguna fase | — |
| `active` | un número de indicadores distinto del de elementos | — |
| `no_active_element` | una fase sin ningún elemento activo | — |
| `node` | una restricción, desplazamiento o carga en un nudo que no existe | — |
| `inactive_node` | un desplazamiento impuesto o una carga en un nudo sin elementos activos en la fase | se perderían: el nudo sale del sistema. Una **restricción** en ese nudo se acepta: no sujeta nada, y el contorno de una zona excavada después conserva sus restricciones |
| `restrained_and_imposed` | un grado de libertad restringido e impuesto a la vez | dos condiciones para el mismo valor |
| `imposed_twice` | un grado de libertad impuesto dos veces | — |
| `component` | una componente que no es 0 (x) ni 1 (y) | — |
| `load_on_axis` | en axisimetría, una fuerza radial en un nudo del eje (x = 0 exacto) | allí u_r = 0 por simetría y el motor lo impone siempre (spec 002, D1 bis): la fuerza iría a la reacción |
| `imposed_on_axis` | en axisimetría, un desplazamiento radial no nulo en un nudo del eje | lo mismo |
| `element` | una carga en un elemento que no existe | — |
| `inactive_element` | una carga en un elemento no activo en la fase | — |
| `side` | un lado que no es 0, 1 ni 2 (0 a 3 en un cuadrilátero) | — |
| `finite` | un valor de carga o de desplazamiento que no es finito | — |
| `stage_settings` | escalones < 1, iteraciones < 1, particiones < 0 o tolerancia ≤ 0 | — |
| `pore_pressures` | un número de presiones distinto del de puntos de integración, o una que no es finita | — |
| `unit_weights` | un número de pesos distinto del de puntos de integración, o uno que no es finito o es negativo | — |
| `stage_material` | un número de índices de material distinto del de elementos, o uno que no existe | — |
| `section` | una sección sin componentes, con una formulación desconocida, capas < 1, E ≤ 0, ν fuera de (−1, 0.5), espesor y A/I a la vez o ninguno, valores ≤ 0, una sola de las dos resistencias, un componente plástico sin espesor o un peso negativo | spec 013, D5, D6 |
| `beam` | una viga con una sección o un nudo que no existe, nudos repetidos, un número de nudos que su formulación no admite (dos; tres en Timoshenko), sin longitud o con el nudo intermedio fuera de la mitad central | D1; Z&T §9.2 |
| `rotation` | una viga sin un índice de giro por nudo, o índices de giro sin viga (los giros son 0, 1, …) | D3 |
| `beam_axisymmetric` | vigas en axisimetría | la lámina de revolución queda fuera (D12) |
| `beams_active` | un número de indicadores distinto del de vigas | — |
| `rotation_restraint` | un giro impedido que no existe | — |
| `beam_load` | una carga sobre una viga que no existe o que no está instalada en la fase | se perdería |
| `bolt_section` | una sección de bulón con EA ≤ 0, una capacidad ≤ 0, una residual sin capacidad o fuera de [0, capacidad], k < 0, q_max ≤ 0, un pretensado negativo o mayor que la capacidad | spec 014, D3–D5 |
| `bolt` | un bulón con una sección que no existe, menos de dos puntos, puntos fuera de la recta de la cabeza a la cola o desordenados, sin longitud; una lista por punto o por barra de otra longitud; un grado propio repetido o índices sin punto; un punto atado sin candidatos o fuera de ellos; una barra con interfaz cuya sección no tiene k, o cuyo punto medio no está en sus elementos; bulones sin elementos; bulones con cuadriláteros (spec 021, D12) | D2 |
| `bolt_axisymmetric` | bulones en axisimetría | serían anillos (D12) |
| `bolts_active` | un número de indicadores distinto del de bulones | — |
| `bolt_host` | un bulón instalado con un punto atado o una interfaz sin ningún candidato activo en la fase | D8: se retira antes |
| `bolt_load` | una fuerza sobre un bulón que no existe, no instalado, o sobre un punto que no es propio (sobre uno atado es una carga puntual en la roca) | se perdería |
| `joint_law` | una ley de junta con kn o ks negativos o no finitos, un criterio desconocido; en Mohr-Coulomb, c < 0, fuera de 0 ≤ ψ ≤ φ < 90°, σt fuera de [0, c/tan φ], una residual incompleta o por encima del pico; en Barton-Bandis, JRC fuera de [0, 20], JCS ≤ 0, fuera de 0 ≤ φr < φmáx ≤ 70° o ψ fuera de [0, φr] | spec 015, D6; Lourenço (1996); Barton y Choubey (1977) |
| `joint` | un elemento junta con una ley que no existe, una fase de «desliza desde» negativa, un número de nudos por cara distinto del de un lado de sus triángulos, nudos que no existen, caras que no coinciden nudo a nudo, sin longitud, el nudo intermedio fuera del centro, o elementos que no existen o no tienen los nudos de su cara; juntas con cuadriláteros (spec 021, D12) | D2, D3 |
| `joint_axisymmetric` | juntas en axisimetría | D14 |
| `joints_active` | un número de indicadores distinto del de elementos junta | — |
| `xfem` | juntas XFEM con axisimetría, cuadriláteros, infinitos, bulones, un revestimiento o un enlace en un nudo con copias, o deformación térmica; un contorno que absorbe, de campo libre, una entrada o una fuerza dinámica sobre el lado de un elemento cortado; un elemento cortado, un tramo o una pareja de copias mal formados (nudos, elementos, leyes o juntas que no existen; pesos que no suman 1) | fuera de las specs 031 (D1) y 036 (D6, D7). El agua, la consolidación y el dinámico, sí desde la 036 |
| `joint_face` | un elemento junta en la fase con la cara de un revestimiento cuyos nudos no son de vigas instaladas | spec 016, D9 |
| `infinite` | sin polo, un lado con un número de nudos distinto del de un lado de sus triángulos, nudos o triángulo que no existen, un triángulo sin esos nudos, o un lado que no ve el polo por dentro; infinitos con cuadriláteros (spec 021, D12) | spec 016, D1, D2 |
| `infinite_axisymmetric` | elementos infinitos en axisimetría | spec 016 |
| `infinite_inactive` | el triángulo de un elemento infinito no activo en una fase | el contorno exterior está en todas (D2) |
| `link_law` | k no positiva, un lado de holgura desconocido, un tope sin lado de holgura o no positivo, una residual sin tope o fuera de [0, tope] | spec 016, D6 |
| `link` | una ley que no existe, nudos que no existen, una dirección que no es unitaria, una longitud no positiva, o, con los nudos separados, una dirección o una longitud que no son las de a a b | D6 |
| `links_active` | un número de indicadores distinto del de enlaces | — |
| `link_node` | un enlace instalado con un nudo fuera de la fase | — |
| `held` | un número de fracciones distinto del de elementos; una no finita o fuera de [0, 1]; una positiva en un elemento activo; una que sube de una fase a la siguiente mientras el elemento sigue fuera; un elemento que vuelve con fuerza retenida en la fase anterior | — |
| `coupling` | una permeabilidad que no es un tensor semidefinido positivo de tres números finitos; un 1/M negativo o no finito; una duración negativa; θ fuera de [1/2, 1]; un nudo drenante que no existe; una fase que dura sin ningún elemento activo poroso o no drenado; γw ≤ 0 | spec 019, D4–D8 |
| `coupling_element` | elementos acoplados de tres nudos | el T3 con presión lineal falla la prueba de la parcela (Z&T §12.3; spec 019, D3) |
| `joint_coupled` | una junta de ley plástica junto a un elemento acoplado | su resistencia actuaría sobre la tensión total (spec 019, D13) |
| `anisotropic` | un elemento infinito sobre un elemento de material anisótropo; un elemento de material anisótropo acoplado a su agua | los infinitos toman E y ν isótropos (spec 016) y el acoplamiento no tiene fuente con una rigidez anisótropa aquí (spec 022, D8) |
| `duncan_chang` | un elemento infinito sobre un elemento de Duncan-Chang; un elemento de Duncan-Chang acoplado a su agua; parámetros que varían de punto a punto | los infinitos toman un E y un ν constantes; la fuente hace el no drenado en totales, con los parámetros de un ensayo sin drenaje; sin fuente para la variación (spec 022, D29) |
| `cam_clay` | un elemento infinito sobre un elemento de Cam-Clay modificado; un elemento de Cam-Clay acoplado a su agua; parámetros que varían de punto a punto | los infinitos toman un E y un ν constantes; la ley solo está validada drenada; sus parámetros no son E ni c (spec 023, D14) |
| `strain_hardening` | un elemento de la ley de endurecimiento y ablandamiento acoplado a su agua; parámetros que varían de punto a punto | la ley solo está validada drenada y con sus parámetros por material (spec 024, D14) |
| `jointed_rock` | una roca diaclasada en axisimetría, en un elemento acoplado a su agua o con parámetros que varían de punto a punto | una familia de planos inclinados no es axisimétrica (spec 025, D14); la ley solo está validada drenada y con sus parámetros por material (D15) |
| `hardening_soil` | un material de Hardening Soil en un elemento acoplado a su agua o con parámetros que varían de punto a punto | la ley solo está validada drenada y con sus parámetros por material (spec 026, D15) |

## Lo que hace el motor con ella

`analysis.run` (`ogr_fem2d/engine/analysis.py`) valida la entrada y resuelve las fases en orden.
Por fase devuelve los desplazamientos y las tensiones **totales**, las **reacciones** por nudo
(R = f_int − f_ext en cada componente restringida o impuesta), la historia de convergencia y los
ajustes que cambian el resultado. `analysis.stages` es lo mismo fase a fase (un generador, spec
005, D7): quien lo recorre se queda con las fases resueltas aunque una posterior falle, cuyo error sale
después de ellas; `run` es su lista. Además:

- en axisimetría sujeta u_r = 0 en todos los nudos con x = 0 aunque no se pida, y devuelve la
  lista (`axis_held`; spec 002, D1 bis);
- antes de resolver comprueba que las restricciones paran los movimientos de sólido rígido (en
  deformación plana, las dos traslaciones y el giro; en axisimetría, la traslación axial) y, si
  no, dice cuál queda libre (`InsufficientRestraintError`);
- una fase cuyo desequilibrio es redondeo (menos de 1e-12 de la mayor fuerza en juego) no se
  resuelve: su estado es el de la anterior, y el resultado lo dice (`solved = False`);
- cada fase se resuelve sobre sus elementos **activos**: quitar elementos es excavar, y la carga
  es el desequilibrio que dejan las tensiones de los que quedan (Z&T ec. 2.13b). Los nudos que se
  quedan sin elementos salen del sistema, conservan su desplazamiento y se listan
  (`removed_nodes`); las tensiones de los elementos inactivos son `None`. Un elemento que entra
  en una fase (relleno o vuelta) empieza sin tensión, y un nudo que entra, con desplazamiento
  cero (spec 012, D2; hasta la spec 012 se rechazaba); la fracción retenida de la fuerza de
  excavación y el material de cada fase, en `fases.md`;
- las **vigas** (spec 013, `vigas.md`): los grados de la fase son 2 por nudo y uno por giro de sus
  vigas instaladas; una viga que entra lo hace sin esfuerzos y sus giros desde cero; una que sale
  deja su fuerza como carga. Cada fase da los giros (`rotations`), las vigas instaladas, el estado de
  sus puntos, sus esfuerzos (`beam_forces`: N, V y M en los extremos y en los puntos, si
  plastificaron y el reparto por componente) y el momento de los giros impedidos
  (`rotation_reactions`);
- los **bulones** (spec 014, `bulones.md`): después de los giros, un grado por punto propio de
  sus bulones instalados; un punto atado y una interfaz toman el primer candidato activo. Un
  bulón que entra lo hace con sus barras a cero o a su pretensado, y sus grados desde cero; con
  pretensado de fuerza constante, sus barras tesadas son esa fuerza, sin rigidez, en su fase de
  instalación; uno que sale deja su fuerza como carga. Una barra que pasa su capacidad con una
  residual menor se marca y el escalón se repite (la caída de la spec 008). Cada fase da los
  bulones instalados, el estado de sus barras, sus fuerzas por metro (`bolt_forces`: el axil de
  cada barra, si está en su límite, si está marcada y si era una fuerza constante; τ, δ y si
  desliza en cada punto de su interfaz; el desplazamiento según el bulón de cada punto) y los
  desplazamientos de los grados propios (`bolt_displacements`);
- las **juntas** (spec 015, `juntas.md`): las copias de un nudo que separa una junta sin instalar son un nudo en la fase (la menor lleva sus grados); un elemento junta instalado está en la fase si sus dos elementos están activos; entra en equilibrio (la media de σ·n de sus dos elementos en cada par) y sale dejando su fuerza como carga; un par que llega a su pico con residual se marca y el escalón se repite. Cada fase da el estado de sus pares (`joint_states`) y sus valores (`joint_values`: σn, τ, δn, δs, el deslizamiento plástico, el modo y la marca). Las juntas unen las piezas;
- la **interfaz estructural** y los **enlaces** (spec 016, `interfaz.md`): una junta con la cara de un revestimiento entra con la tracción de su otro elemento, con la media de los dos o sin ninguna, según el elemento del revestimiento (sin él, activo o no); los enlaces entran en cero, llevan su estado de fase a fase y unen sus nudos en las piezas; cada fase da su estado (`link_states`) y sus valores (`link_values`: N, ε, εp, el modo y la marca);
- los **elementos infinitos** (spec 016, `infinitos.md`): empiezan con R₀ = f_ext − f_int del estado inicial en sus grados, actúan con su rigidez desde ahí y sujetan la pieza que tocan; cada fase da sus fuerzas (`infinite_states`) y, si la carga tiene una resultante que ninguna sujeción toma, en qué dirección (`unbounded`);
- una fase con desplazamientos impuestos que deforman el modelo sin mover ningún grado libre (todos los nudos de un bloque movidos igual sobre una junta) **se resuelve**: la escala del residuo es entonces la fuerza que piden; un movimiento de sólido rígido sigue sin cambiar nada (spec 015, T3; decidido por la propietaria el 2026-12-08);
- las restricciones se comprueban **pieza a pieza**: cada grupo de elementos activos unidos por
  sus nudos (y por los bulones, que unen los nudos de los elementos a los que se atan) tiene que estar
  sujeto por sus propios grados (spec 012, D7); el error lleva los
  elementos de la pieza suelta.

**Lo que solo se ve al calcular** lo informa el solver, no `validate()`: una matriz de rigidez
singular (restricciones insuficientes), un punto de integración con det J ≤ 0 en un T6 de nudos
intermedios mal colocados, y una carga puntual fuera de su elemento o, en axisimetría, una fuerza
puntual radial sobre el eje (`LoadError`, con la fase y el elemento).

## Cómo se convierten las cargas

Todas pasan a **fuerzas nodales consistentes** (`ogr_fem2d/engine/reference/loads.py`):

| Carga | Fuerzas nodales | Fuente |
|---|---|---|
| Nodal | tal cual | Zienkiewicz y Taylor (2000), ec. (2.14) |
| Peso propio | ∫Nᵀb dV con b = (0, −γ), por la regla del elemento; en axisimetría, sobre el anillo | ecs. (2.13b) y (5.19) |
| Repartida sobre un lado | ∫Nᵀt ds, con t lineal de la primera esquina a la segunda, por Gauss-Legendre de 10 puntos; en axisimetría, con 2π r | ec. (2.15) y tabla 9.1 |
| Puntual | Nₐ(x, y)·P, con (x, y) llevado a coordenadas de área invirtiendo la transformación del elemento | trabajo virtual de la ec. (2.10) (derivación propia) |

En un lado recto, o con carga normal en un lado curvo, la integral es exacta. Con la carga en
componentes globales sobre un lado curvo del T6 es una aproximación: 2·10⁻¹¹ en un lado que abarca
90° de circunferencia, redondeo a partir de 22.5°.
