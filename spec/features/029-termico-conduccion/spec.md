# Spec 029 — Conducción de calor

> **Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D26 aprobadas; hecha en
> v0.0.130 a v0.0.133, los casos 075 a 077 dentro de tolerancia. Quedan anotados, sin hacer: los
> avisos del motor térmico salen en inglés en las notas (sin traducir) y la ventana térmica no se ha
> revisado a mano, solo con los tests sin pantalla.
>
> **Hecha el 2026-12-15** (v0.0.130 a v0.0.133), **a falta del OK de la propietaria a D1–D26**: los
> casos 075 a 077 cumplen con los números que predijo el prototipo antes de medir. Lo encontrado: el
> centro de THM-01 es 200 °C exactos (no 200.11); la cota de la capacidad consistente es conservadora
> en una malla graduada (el aviso dice ahora el elemento). Fuera, D26.
>
> **Revisada el 2026-12-15 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 029, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las quince dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D26) tomadas con el código de la v0.0.129 y las fuentes que ya están en
> `Referencias/Bibliografia`. **Las decisiones van con este documento para su OK**; las de fondo, las
> primeras a revisar: **el solver térmico es de este programa, en su motor, y no del núcleo (D3)**,
> con los elementos que ya tiene (T3, T6, Q4, Q8, axisimetría); **las fuentes (D2)**: Zienkiewicz y
> Taylor (2000) para la formulación y el método θ, Jaeger, Cook y Zimmerman (2007) para la ecuación
> del calor y el semiespacio, y las demás soluciones **deducidas** de esa en el plan; **la capacidad
> consistente con θ = 1 por defecto (D11)**; **el convenio del flujo, positivo entrando (D13)**; **las
> funciones del tiempo y los puntos de control, los de la 028 (D8, D20)**; y **los casos 075–077
> (D23)**, escritos antes de medir. El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D25):
> **v0.0.130** (A, el motor), **v0.0.131** (B, el modelo, el archivo 26, los resultados y las
> operaciones), **v0.0.132** (C, la ventana) y **v0.0.133** (D, los casos y el cierre).

## Revisión del 2026-12-15

### Lo que hay hoy en el código (v0.0.129)

- **Nada térmico**: ni temperatura, ni conductividad, ni capacidad, ni condición térmica. Las
  palabras `thermal` y `heat` no aparecen en `ogr_fem2d/`.
- **El agua (017 y 018) es del núcleo**: `model/flow.py` arma el problema con
  `ogr_core.fem.seepage` sobre una malla de T3 (un T6 se parte en cuatro), en altura total, con la
  cara de rezume y k(ψ) de Richards. Sirve de patrón para **cómo** entra un campo escalar en el
  programa (condiciones por tramo y vértice con un valor por fase, ajustes, secciones, el grupo
  `flow` de cada fase en el `.h5`, el catálogo, el menú Agua), pero no como solver del calor: no
  tiene convección ni fuente, no admite T6, Q4 ni Q8, y su incógnita es la altura.
- **El motor ya tiene lo que pide un campo escalar** (`engine/reference/`): las funciones de forma y
  sus derivadas de T3, T6, Q4 y Q8, las reglas de integración (`quadrature.py`), la axisimetría, las
  funciones de los lados y la regla de Gauss-Legendre de 10 puntos (`loads.py`), y desde la 028 la
  **matriz de masa escalar exacta** (`dynamics.element_masses`, ∫ρ NᵀN dV, consistente o concentrada),
  que con ρc en lugar de ρ es la **matriz de capacidad**.
- **La 028 dejó hechas las funciones del tiempo** (`model.TimeFunction`, tabla y armónica, con su
  diálogo y la lectura de registros) **y los puntos de control** (`HistoryPoint`, con su diálogo y
  sus historias en el `.h5`). Las 018 y 019 dejaron **el tiempo de las fases** (`Stage.time`, el del
  final de la fase desde el comienzo).
- **La malla mapeada de la 021** hace la malla de 8 T3 de THM-01: una región de cuatro lados con dos
  divisiones por lado, cada celda cortada por su diagonal (duda 3, cerrada).
- **El núcleo `ogr_core`, v0.2.26** (las etiquetas v0.2.27 y v0.2.28 traen cosas de Slip2D), **no tiene
  nada térmico**. OGR Slip2D tampoco.
- **El archivo** va por la versión 25; los menús, sin ninguno térmico.

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| La ecuación cuasiarmónica, el flujo q = −k∇φ (Fourier), el tensor anisótropo y sus ejes principales | Zienkiewicz y Taylor (2000), vol. 1, §7.2 | ecs. (7.1)–(7.10), págs. 141–142 |
| Las condiciones de contorno: φ dado, y q_n = q̄ + αφ (flujo dado y transferencia), la forma débil y la discretización de Galerkin, H y f | Ídem, §7.2.3–7.3 | ecs. (7.7a)–(7.17), págs. 142–144 |
| El flujo de cada elemento, q = −k∇N a | Ídem | ec. (7.18), pág. 144 |
| La semidiscretización del calor transitorio, C ȧ + K a + f = 0, C_ij = ∫ c N_i N_j dΩ | Ídem, §17.2.1 | ecs. (17.1)–(17.10), págs. 469–470 |
| **El método θ**: (1/Δt) C (a₊ − a) + K (a + θ(a₊ − a)) + f̄ = 0, con f̄ = f + θ(f₊ − f) | Ídem, §18.2.1 | ecs. (18.13), (18.15), (18.16), págs. 496–497 |
| Estable sin condición con θ ≥ ½; Crank-Nicolson (θ = ½), de orden 2; con θ = ½ oscila ante una temperatura inicial que salta | Ídem, §18.2.4–18.2.5 | págs. 500–504 |
| La ecuación del calor, ∂ϑ/∂t = D_T ∇²ϑ, D_T = k_T/ρc_v | Jaeger, Cook y Zimmerman (2007), §7.8 | ecs. (7.134)–(7.138), págs. 200–201 |
| **El semiespacio con la temperatura de la superficie subida de golpe**: ϑ = ϑ₀ erfc[z/(4D_T t)^½] | Ídem | ec. (7.144), pág. 203 (de Carslaw y Jaeger 1959, pág. 60) |
| La capa: la serie y su forma con erfc (la analogía con la presión) | Ídem, §7.6 | ecs. (7.107)–(7.110), pág. 192 |
| Valores de k_T y ρc_v de rocas y fluidos | Ídem | tabla 7.3, pág. 203 |

**Lo que se deduce de esas en el plan, con su comprobación independiente** (`comprobaciones/`):

- **el flujo constante en el extremo** (THM-03): el flujo −k ∂T/∂x cumple la misma ecuación; con
  (7.144) para él, T = (q/k)(4αt)^½ ierfc[x/(4αt)^½]; es la ec. 3.1 de la ficha;
- **la superficie convectiva** (THM-04): w = T − (k/h) ∂T/∂x cumple la ecuación y vale T∞ en la
  superficie; con (7.144) para w y la integral de T − (k/h)T′ = w, la temperatura de la superficie es
  Ti + (T∞ − Ti)[1 − exp(H²αt) erfc(H(αt)^½)], H = h/k, la expresión que aporta la ficha;
- **la placa de THM-01**: la serie de Fourier, por separación de variables, y **el valor del centro,
  exacto por superposición**: (T_sup + 3T_lat)/4;
- **el cilindro hueco** en axisimetría, T = A ln r + B; **la placa con fuente**, la parábola
  Qx(L − x)/2k;
- **la cota del paso de la capacidad consistente**: en el elemento lineal de una dimensión, la
  matriz C/Δt + θK tiene sus términos fuera de la diagonal no positivos si Δt ≥ ρc e²/(6kθ): es la
  ec. 1.17 de T12 (Bergheau y Fortunier 2008, sin leer), que aquí se deduce.

**Ninguna de las que pedía el borrador hace falta para lo que entra**: Lewis, Nithiarasu y Seetharamu
(2004), Nithiarasu y Lewis (2012), Carslaw y Jaeger y Bergheau y Fortunier siguen sin estar. Lo que
se tomaría de ellas está en las dos de arriba o se deduce en el plan con su identidad. **No se han
buscado en la red.** Si la propietaria las consigue, se contrastan.

**Hallazgos en la documentación** (regla 6):

- **THM-01: la serie no da 200.11 °C en el centro, sino 200 exactos.** Por superposición, la suma de
  los cuatro problemas girados (un lado a 1 y los otros a 0) es la placa a 1 en todo su contorno, y
  por simetría cada uno da ¼ en el centro: T = 100 + (500 − 100)/4 = 200. La serie de la ficha, sumada,
  da 200.000 (con un término, 201.49; con los dos primeros, 199.96; con tres, 200.001;
  `comprobaciones/conduccion_1d.txt`). El 200.11 del manual no sale de la serie.
  Que la malla de 8 T3 dé también 200 no es casualidad: en una malla de triángulos rectángulos el
  elemento lineal es la estrella de cinco puntos (el lado opuesto a un ángulo recto no acopla sus
  nudos), cualquiera que sea la diagonal, y el nudo central es la media de los cuatro.
- **THM-01, la nota de la ficha sobre b₄ y c₁**: confirmada con la numeración de la figura 1.3.
- **THM-03, «1 W/m»**: el flujo es por unidad de superficie (W/m²: por metro de contorno y por metro
  fuera del plano); con k = ρc = 1 la solución de la ec. 3.1 es la de q = 1.
- **T12, ec. 1.10**: el factor {T_j} dentro del integrando es una errata de notación (la forma de ZT
  7.16 no lo lleva).
- **T12 §1.2.A''**: la cota del paso no es de estabilidad sino del principio del máximo discreto
  (oscilaciones espaciales); se deduce aquí (arriba) y **solo vale para la capacidad consistente**: con
  la concentrada no hay cota.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — : el alcance | **Una sola spec, en cuatro partes** (D25). Entra: conducción **estacionaria y transitoria**, en deformación plana y **axisimetría**, con T3, T6, Q4 y Q8; conductividad **isótropa o anisótropa**, **constante o en tabla k(T)**; capacidad volumétrica constante; **fuente interna** por material; temperatura, flujo, flujo en un vértice y **convección**, por fase y con función del tiempo; la temperatura inicial; el balance de energía; secciones de transferencia; historias en los puntos de control. Fuera, D26 | Todas las dependencias están cerradas; el cambio de fase y los acoplamientos son de la 030 |
| D2 | Las fuentes | **Las de la tabla**; las demás soluciones, deducidas en el plan y comprobadas por separado | «No inventes»: cada fórmula, leída en la página o deducida con su identidad |
| D3 | 1. Dónde vive el solver | **En el motor de este programa** (`engine/reference/thermal.py`), sobre sus elementos, con la referencia en Python **y sin variante en Rust**: el ensamblaje es vectorial (NumPy) y la solución, la dispersa de SciPy, como la masa de la 028 (D5). **Nada que pedir a OGR-Core**: su solver es el del agua (altura total, cara de rezume, solo T3), Slip2D no tiene térmico, y la 030 acopla la temperatura con el motor tensional de aquí | (a) sería un cambio grande en el núcleo para un solo consumidor; (b) rodearía el núcleo y no tendría convección ni T6; (c) da T6, Q4, Q8 y axisimetría con lo que ya hay |
| D4 | 2. La malla | **La de la fase**: los elementos activos de su malla, con **todos sus nudos** (un T6 es cuadrático también en el calor). Las copias de un nudo que parte una junta son **un nudo** del calor (la junta no aísla: el aislamiento es de la 030); los nudos propios de un revestimiento y los elementos infinitos no tienen temperatura. La temperatura de cada punto de integración del motor sale de la del elemento (para la 030) | Una malla, como el agua (017, D1); y sin partir el T6 |
| D5 | 3. La malla de 8 T3 | **La malla mapeada de la 021** con dos divisiones por lado: 9 nudos y 8 T3. La diagonal no importa (arriba) | Cerrada por la 021 |
| D6 | 4. La condición inicial | **Uniforme** (T₀ del modelo, **sin valor por defecto oculto**: el transitorio no se calcula sin ella), **por material** (la del material, si la da, manda) o **el estacionario** de las condiciones de la primera fase. Va con el resultado. La rejilla, el gradiente con la cota y la temperatura estática sin transferencia: fuera (ningún caso de esta spec; la estática es de la 030) | RF-7; THM-03 y THM-04 parten de un valor uniforme |
| D7 | 5. La temperatura que varía a lo largo de un contorno | **Fuera** | Solo la pide THM-02, que es una comparación |
| D8 | 6. Las funciones del tiempo | **Las del modelo, de la 028** (`Model.dynamics.functions`: tabla y armónica), con la regla de una fuerza al pasar su final (la tabla se queda en su último valor; la armónica, en cero). El valor de una condición en el instante t es **su valor de la fase por la función en t**; el tiempo, el del modelo (el de las fases, `Stage.time`, desde 0). Un estacionario toma la función en el tiempo de su fase. El diálogo de las funciones, también en el menú Térmico | Ya existen, con su diálogo, su lectura y sus tests; las piden también la 018 y la 019 |
| D9 | 7. La fuente interna | **Por material**, constante (W/m³), ∫N Q dV, en los elementos activos. Sin caso: **dos identidades** (la placa con fuente, exacta con elementos cuadráticos; y el balance) | Barato, y su número se mueve (regla 7) |
| D10 | 8. La conductividad | **Constante**: k₁ (W/m·°C), k₂/k₁ (1 por defecto) y el ángulo de k₁ desde x (0°), como el agua; o **en tabla k₁(T)**, lineal entre puntos y constante fuera (k₂/k₁ y el ángulo, los mismos). La tabla se evalúa en la temperatura de cada punto de integración y se itera (Picard). Johansen, Côté y Konrad, de Vries y lo helado: **a la 030** (dependen de la saturación o del hielo) | La opción (a) del borrador; la tabla es la «Custom» de M25 |
| D11 | 9. El esquema y la capacidad | **Método θ** (ZT 18.13), **θ = 1 por defecto** (Euler implícito, el de la referencia y el del núcleo), editable en [½, 1]; fuera se niega. **Capacidad consistente por defecto** (la forma de ZT 17.10 y de T12), **concentrada** como opción (la diagonal escalada de la 028). **Pasos por fase**: su número (≥ 1) y un **crecimiento** r ≥ 1 (cada paso, r veces el anterior; 1, iguales). La **cota de la capacidad consistente** (arriba), **se avisa**, no se cambia el paso. Todo va con el resultado | RF-8 y RF-9; un frente brusco al principio (THM-04) pide pasos que crecen |
| D12 | 10. Las unidades | **SI y fijas**, como el resto del programa (004, D5): m, s, °C (y °C para las diferencias), W, J. Conductividad W/(m·°C), capacidad volumétrica J/(m³·°C), coeficiente de convección W/(m²·°C), flujo W/m², flujo en un vértice W/m (el anillo entero en axisimetría, W), fuente W/m³. El solver no convierte nada | Una sola unidad por magnitud; las fichas se convierten al escribir el caso |
| D13 | 11. El convenio del flujo | **Un flujo impuesto es positivo si entra en el terreno**, como la infiltración (017, D5); el balance, **positivo lo que entra**. El vector flujo de calor q = −k∇T, en los ejes globales. ZT escribe el saliente (q_n = q̄ + αφ): la conversión, **en un único sitio** del motor (`thermal.py`) | Regla 10; agua y calor con el mismo convenio |
| D14 | 12. La convección en un nudo | **Fuera**: solo en tramos (h y T∞) | Su caso (EJ-THM-01) es de la 030 |
| D15 | — : la iteración de k(T) | **Picard**: K con k de la temperatura de la iteración anterior, hasta que el mayor cambio de temperatura sea menor que la **tolerancia (10⁻⁴ °C por defecto)** o se agoten las **iteraciones (50)**. **Sin tabla no itera** (una solución). Si no converge, la fase no se da por válida: se dice con su historia (RF-2) | Lo más sencillo que converge con tablas suaves; los dos números con el resultado |
| D16 | — : las fases | **El estacionario se resuelve en cada fase** con sus condiciones y sus elementos activos (017, D7); el **transitorio**, de una fase a la siguiente con su tiempo (Stage.time; la primera desde 0). En un transitorio **los elementos activos no cambian** de una fase a otra (como 018, D2): si cambian, se niega diciendo cuáles. Un contorno sin condición es **adiabático**, y se dice | Lo mismo que el agua |
| D17 | — : lo que no se junta | **Nada se niega**: el térmico de esta spec no toca la mecánica (la 030 lo acopla), y su tiempo es el de las fases, como el agua, la consolidación y el dinámico | Desacoplado |
| D18 | RF-6 | **Un estacionario sin temperatura impuesta ni convección no se calcula**, y se dice (singular). Un transitorio sin ellas, sí (el calor se conserva) | Casos límite |
| D19 | 15. Las secciones de transferencia | **Polilíneas del usuario**, como las secciones de descarga (017, D10–D11): el flujo q·n a través de cada tramo, **integrado con Gauss en cada trozo dentro de un elemento** (el flujo no es constante en un T6); en un lado común a dos elementos, la media. Normal a la izquierda del sentido del dibujo. Por metro (el anillo entero en axisimetría). **Y el balance**: lo que entra por las temperaturas impuestas (sus reacciones), por la convección, por los flujos y por las fuentes, y lo almacenado | La sección del núcleo es recta y en T3; esta, poligonal y de cualquier elemento |
| D20 | — : historias | **Los puntos de control del modelo (028, D22)** guardan en un transitorio la temperatura de cada paso (en un estacionario, la de cada fase). El diálogo, también en el menú Térmico | THM-04 (`POST-HIST`) |
| D21 | — : los resultados | Por fase, un grupo **`thermal`** en el `.h5`: la temperatura de cada nudo (NaN fuera del dominio), el gradiente y el flujo de cada elemento en su centro, cómo se resolvió (estacionario o transitorio, θ, capacidad, pasos, Δt, iteraciones de k(T)), el balance, las historias y los avisos. En el catálogo: **temperatura** (continua por nudos), **flujo de calor** en x, en y y su módulo, y **gradiente** (módulo). Una consulta en un punto interpola en su elemento | I05; regla 12 |
| D22 | 14. El menú | **Térmico**, entre Dinámico y Estadística: ajustes térmicos, propiedades térmicas, condiciones térmicas (herramienta y diálogo, como las del agua), borrar condición, funciones del tiempo, secciones de transferencia (añadir y borrar), puntos de control, calcular solo el térmico. En Interpretar, las magnitudes térmicas y el balance | Reglas 2 y 3 |
| D23 | 13. Los casos | **075 (THM-01)**: la malla de 8 T3, 200 °C a redondeo; una malla fina contra la serie. **076 (THM-03)**: el perfil en t = 1 contra la ierfc. **077 (THM-04)**: la historia de la superficie contra la forma cerrada. Sus tolerancias, **escritas antes de medir** con un prototipo de una dimensión ajeno al programa. **En la suite**: el perfil lineal (T3, T6, Q4, Q8; anisótropo y girado), la convección sin y con mucho h, el transitorio largo que tiende al estacionario, el balance, el cilindro hueco en axisimetría, la placa con fuente, la tabla constante, el orden de θ = 1 y θ = ½, (7.144) de JCZ, la cota de la capacidad consistente, y **el mismo problema resuelto como agua por el núcleo** | Reglas 1 y 9; THM-02 (solo otro programa) queda fuera |
| D24 | El archivo | **La versión 26**: los ajustes térmicos, las propiedades térmicas de los materiales, las condiciones y las secciones de transferencia; lee la 25. Todo entra en la huella **solo si el análisis térmico está activado** | Como siempre |
| D25 | Partes | **A, v0.0.130**, el motor (`engine/reference/thermal.py`, `docs/motor/termico.md`); **B, v0.0.131**, el modelo, el archivo 26, la traducción por fase, el `.h5`, el catálogo, las consultas, las operaciones y el informe; **C, v0.0.132**, la ventana; **D, v0.0.133**, los casos y el cierre | — |
| D26 | Fuera | Lo de la 030 (calor latente y agua no congelada, conductividades de Johansen, Côté y Konrad y de Vries, lo helado, advección, convección natural, hielo en los poros, deformación térmica, balance de energía superficial, termosifones, aislamiento de juntas); la temperatura estática sin transferencia; la radiación; la dispersividad; la convección en un nudo; la temperatura que varía a lo largo de un contorno; la rejilla y el gradiente iniciales; la capacidad en tabla; el dominio que cambia en un transitorio; THM-02 (solo otro programa) | Sin fuente, sin caso, o de la 030 |

## Depende de

- 002, 003, 004 (motor, malla, modelo), 005 y 006 (resultados, interfaz y cálculo), 017 y 018 (el
  patrón del agua y el tiempo de las fases), 021 (cuadriláteros y malla mapeada) y 028 (funciones del
  tiempo y puntos de control): todas cerradas.
- El núcleo `ogr_core` v0.2.26, sin cambios. **Nada que pedir a OGR-Core.**

## Contexto y objetivo

La temperatura es un campo nuevo: escalar, sin desplazamientos, con conducción estacionaria
(`TER-COND`) y transitoria (`TER-TRANS`). Matemáticamente es un problema de difusión, el mismo que el
flujo de agua, con otra capacidad y otras condiciones: temperatura, flujo, convección hacia un medio
(`TER-CONV`) y fuentes internas (`TER-FUENTE`); y con la condición inicial de temperatura y la
conductividad que depende de la temperatura (`TER-K`), aquí solo en lo que no exige acoplamiento.
T12 §1.7 propone escalonar el térmico; esta spec es el primer escalón. El cambio de fase, el agua, la
mecánica y los contornos especiales son la 030.

## Usuarios / actores

- **Ingeniero de cimentaciones, conducciones y obras en terreno helado**, que necesita el campo de
  temperaturas antes de cualquier acoplamiento.
- **La spec 030**, que pone encima el cambio de fase, la advección y la deformación térmica.
- **Investigadora y docente**, que contrastan con las soluciones clásicas de conducción.

## Historias de usuario

- H1: Como ingeniero quiero imponer temperaturas, flujos y convección sobre los contornos dibujados,
  por fase, y que sobrevivan a un nuevo mallado.
- H2: Como ingeniero quiero dar a cada material su conductividad (también anisótropa o en tabla con
  la temperatura) y su capacidad calorífica, y ver con el resultado cuáles tomé por defecto.
- H3: Como ingeniero quiero un transitorio por etapas desde una temperatura inicial dada y ver las
  isotermas, perfiles e historias.
- H4: Como investigadora quiero comprobar la placa, la barra semiinfinita y la superficie convectiva
  contra su solución cerrada, con la malla y el paso de tiempo fijados.

## Requisitos funcionales (EARS)

**Conducción**

- RF-1: EL SISTEMA resuelve la conducción estacionaria y la transitoria en deformación plana y en
  axisimetría, con T3, T6, Q4 y Q8, y conductividad isótropa o anisótropa por material (D3, D4, D10).
- RF-2: EL SISTEMA admite conductividad constante o dada por tabla frente a la temperatura; SI la
  iteración que eso exige no converge, ENTONCES lo dice con su historia y su tolerancia, y no da el
  campo como válido (D15).
- RF-3: EL SISTEMA admite una fuente interna de calor por material (D9).

**Contornos y condición inicial**

- RF-4: EL SISTEMA admite temperatura impuesta, flujo por tramo, flujo en un vértice y convección (un
  coeficiente y la temperatura del medio), con su valor por fase y, si se quiere, una función del
  tiempo (D8, D14); un contorno sin condición es adiabático, y eso se dice con el resultado (regla 12).
- RF-5: (D7) la temperatura que varía a lo largo de un contorno, **fuera**.
- RF-6: SI en un estacionario ninguna condición fija el nivel de temperatura (ni temperatura ni
  convección), ENTONCES EL SISTEMA no calcula y lo dice (D18).
- RF-7: EL SISTEMA parte de la condición inicial de D6 y la muestra con el resultado; la primera fase
  de un transitorio no se calcula sin ella.

**Tiempo**

- RF-8: EL SISTEMA integra el transitorio por fases con su tiempo y da con el resultado el esquema,
  los pasos usados en cada fase y el balance de energía de cada fase; los pasos, como la malla, los
  fija cada caso (reglas 9 y 12; D11).
- RF-9: CUANDO un paso es menor que la cota de la capacidad consistente, EL SISTEMA lo avisa; no lo
  cambia sin decirlo (D11).

**Resultados**

- RF-10: EL SISTEMA da la temperatura en los nudos y en cualquier punto, el gradiente y el flujo de
  calor por elemento, isotermas, perfiles por línea, historias en los puntos de control y el flujo
  integrado a través de una sección, y el balance (D19–D21).

**Motor y reglas transversales**

- RF-11: El solver térmico recibe nudos, elementos, conductividades, capacidades, fuentes y
  condiciones discretas por nudo y lado; no sabe de contornos, menús ni unidades de usuario (regla
  11; D3).
- RF-12: Un único convenio de signo del flujo de calor, documentado y convertido en un único sitio
  (regla 10; D13).
- RF-13: Cada opción nueva (θ, capacidad concentrada o consistente, pasos y crecimiento, tolerancia e
  iteraciones de k(T), temperatura inicial y su forma) lleva su test que mueve el número (regla 7) y
  su valor a la vista con el resultado (regla 12); los textos pasan por `tr()` y las acciones están
  en el menú Térmico (reglas 2 y 3; D22).
- RF-14: Un modelo sin análisis térmico da los mismos bits que antes, y la misma huella.

## Validación numérica

Las tolerancias, de `comprobaciones/conduccion_1d.txt` y `comprobaciones/placa.txt`: el error que esa
malla y ese paso ponen sin el programa, con margen. **No se mueven por ninguna medida.**

| Caso | Ficha | Referencia | Qué se compara |
|---|---|---|---|
| 075 | `VER-THM-01` | Superposición y la serie de Fourier (deducidas) | A: la malla de 8 T3, T del centro, 200 °C a 10⁻⁹; B: malla fina, T en puntos interiores frente a la serie |
| 076 | `VER-THM-03` | El flujo en el extremo, deducido de JCZ (7.144) | El perfil a lo largo de la barra en t = 1 |
| 077 | `VER-THM-04` | La superficie convectiva, deducida de JCZ (7.144) | La historia de la temperatura de la superficie durante un día |

**Identidades en la suite** (D23): perfil lineal a redondeo en T3, T6, Q4 y Q8, isótropo y anisótropo
girado; la convección con h = 0 es adiabática y con h muy grande tiende a la temperatura del medio; un
transitorio largo tiende al estacionario; el balance de energía de cada fase, a redondeo; el cilindro
hueco en axisimetría (T6, convergencia medida); la placa con fuente, exacta con T6 y Q8; una tabla
constante da lo mismo que la constante; el orden en el tiempo de θ = 1 (1) y θ = ½ (2); el semiespacio
de JCZ (7.144); la cota de la capacidad consistente (por debajo, una temperatura fuera del intervalo
de los datos; por encima o concentrada, no); el mismo problema estacionario resuelto como agua por el
solver del núcleo, a redondeo con T3.

## Requisitos no funcionales

- Unidades SI en un único sitio (D12); temperatura en °C (la 030 necesitará kelvin en un sitio).
- Un transitorio largo se puede cancelar (006): el cálculo del térmico va dentro del de las fases.
- Con k constante y paso fijo la matriz se factoriza una vez por fase y por paso distinto.
- Nada se pide al núcleo; Slip2D no cambia.

## Casos límite

- Estacionario solo con flujos (singular): se niega (D18); todo adiabático en transitorio: se calcula
  y el calor se conserva (balance).
- Paso de tiempo muy pequeño frente a la cota de RF-9 (aviso); una fase de duración nula en un
  transitorio: se niega (como 018, D19).
- Contraste fuerte de conductividades; anisotropía extrema (k₂/k₁ > 0); capacidad nula en un
  transitorio: se niega (la matriz de capacidad no puede ser singular en un nudo libre).
- Nudo en el eje en axisimetría: como los demás (r = 0 anula su peso); un contorno de temperatura y
  otro de convección en el mismo nudo: manda la temperatura.
- Región excavada en una fase: sale del dominio, y el contorno que deja es adiabático salvo que una
  condición diga otra cosa.

## Fuera de alcance

D26. El acoplamiento con la mecánica, con el agua y el cambio de fase son la spec 030.

## Criterios de finalización

- [x] D1–D26 aprobadas por la propietaria (2026-12-15)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva (RF-5, fuera: D7)
- [x] Los casos 075–077 dentro de tolerancia, con su malla, su elemento y sus pasos fijados
- [x] Las identidades de la tabla, en verde y con dientes
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-15)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: estacionario y transitorio, plano y axisimetría, T3, T6, Q4 y Q8, k isótropa y anisótropa | `engine/reference/thermal.py`; `test_thermal_v0130::TestTheMatrices` (el perfil lineal y el tensor girado a 10⁻¹², el cilindro hueco), `test_the_same_problem_as_water_in_the_core`; casos 075–077 |
| RF-2 | Hecho: k₁ en tabla con la temperatura, Picard; si no converge se dice con su historia y la fase se para | `TestTheTable`; `test_thermal_model_v0131::TestEverySettingMovesTheNumber` |
| RF-3 | Hecho: la fuente por material | `test_the_slab_with_a_source`, `test_a_section_that_closes_the_domain` |
| RF-4 | Hecho: temperatura, flujo en un tramo y en un vértice, convección, por fase y con función del tiempo; el contorno adiabático, dicho | `TestTheSteadyState`, `test_a_function_of_time`; `TestTheTranslation`; `translate.thermal_values` |
| RF-5 | Fuera (D7) | — |
| RF-6 | Hecho: el estacionario que nada fija se niega | `test_what_it_refuses` (motor y modelo) |
| RF-7 | Hecho: uniforme, por material o estacionaria, con el resultado; sin ella, el transitorio se niega | `test_the_initial_field_and_the_function`, `test_a_steady_start` |
| RF-8 | Hecho: el método θ, los pasos que crecen, el balance de cada fase a redondeo | `test_the_balance_with_everything`, `test_the_order_in_time`; casos 076 y 077 |
| RF-9 | Hecho: la cota de la capacidad consistente se avisa, con el elemento que la da | `test_the_bound_of_the_consistent_capacity`; caso 077 |
| RF-10 | Hecho: temperatura en nudos y en cualquier punto, gradiente y flujo, isotermas, perfiles por línea, historias, sección y balance | `results/thermal.py`; `TestTheResults`, `TestTheOperations` (`results_query` en un punto y en una polilínea); `test_gui_thermal_v0132::TestTheInterpretation` |
| RF-11 | Hecho: el motor recibe nudos, elementos, propiedades y condiciones por nudo y lado | `ThermalSystem`; `model/thermal.py` lo traduce |
| RF-12 | Hecho: el flujo impuesto, positivo si entra; la conversión, en `thermal.py` | `docs/motor/termico.md`; `test_the_flux_at_the_end_of_a_bar` |
| RF-13 | Hecho: la regla 7 de cada opción, sus valores con el resultado, `tr()` y su español, el menú Térmico | `TestEveryOptionMovesTheNumber`, `TestEverySettingMovesTheNumber`; `test_gui_thermal_v0132`; los censos de la ventana |
| RF-14 | Hecho: sin análisis térmico, ni grupo en el `.h5` ni valores que decidan, la misma huella | `test_out_without_a_thermal_analysis`, `test_without_a_thermal_analysis_nothing_is_written`; la suite entera |

Las referencias T00 y T12 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); M25 e I05, de la carpeta B.
El borrador de alcance (2026-11-23), con sus quince dudas, queda en el historial de este archivo.
