# Spec 035 — Térmico: contornos especiales

> **Cerrada por la propietaria el 2026-12-16** («Las apruebo»): D1–D30 aprobadas.
>
> **Hecha el 2026-12-16** (v0.0.166 a v0.0.169): los casos 090
> y 091 cumplen con las tolerancias escritas antes (090 al redondeo en el estacionario y a 0.017 °C de
> 0.0256 en el transitorio; 091 a menos de 10⁻⁶ °C de la raíz). Lo encontrado: la corrección de
> estabilidad de la referencia (T12, ec. 2.19) es la inversa de la de su fuente en la estable; su G_sc
> por día va con el factor de la de por minuto; su L_a es por m³; la columna de T3 mapeada da unas 3.6
> veces el error del prototipo de una dimensión en el transitorio (como en la 034); una junta de borde a
> borde con los extremos cerrados no parte nudos en una malla de un elemento de ancho. Lo que queda, en
> `spec/pendientes.md` (035-06 a 035-13).
>
> **Revisada el 2026-12-16 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 035, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las cinco dudas del borrador (2026-12-15, sacado de la 030 por su
> D1) pasan a decisiones (D1–D30) tomadas con el código de la v0.0.165 y las fuentes de la carpeta, más
> **cuatro bajadas ese día** (pedido suyo de las specs 033 y 034: lo consultado se guarda en
> `Referencias/Bibliografia/13_Termico_y_cambio_de_fase/` y se anota en su `00_LEEME.md`): Saito y
> Šimůnek (2009), Saito, Šimůnek y Mohanty (2006), el capítulo 3 del FAO-56 (Allen et al. 1998, en
> HTML: la FAO no lo da en PDF) y Zarling, Hansen y Kozisek (1990). **Las decisiones van con este
> documento para su OK**; las de fondo, las primeras a revisar: **el alcance (D1)**: entra todo el
> borrador menos la nieve y el método de Haynes y Zarling; **el balance superficial (D15–D22)**: el de
> Saito y Šimůnek, no el de la referencia; **el termosifón (D13)**: una convección con regla de
> activación, sin el método de Haynes y Zarling; **la junta (D3–D6)**: una conductancia de contacto en
> la propiedad de la junta; **la estática (D10)**: un modo del análisis térmico, con la rejilla; y
> **los casos 090 y 091 (D26)**. El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D28):
> **v0.0.166** (A, el motor), **v0.0.167** (B, el modelo, el archivo 34, los resultados y las
> operaciones), **v0.0.168** (C, la ventana) y **v0.0.169** (D, los casos y el cierre).

## Revisión del 2026-12-16

### Lo que hay hoy en el código (v0.0.165)

- **El calor** (`engine/reference/thermal.py`, 029, 033, 034): estacionario, método θ y entalpía con
  NCZ; condiciones de **temperatura** (por tramo o vértice), **flujo** (tramo o vértice) y
  **convección** (tramo, h constante y temperatura del medio por fase, por una función del tiempo de la
  028). Sin radiación, sin h variable, sin reglas de activación. Picard solo por k(T).
- **Las juntas** (015): parten los nudos en copias; **en el calor las copias son un nudo** (029, D4;
  `flow.canonical_nodes`): la junta no aísla. Las juntas XFEM (031) no parten la malla; las de una
  interfaz o un pilote (016) tienen la cara del revestimiento, que no tiene temperatura.
- **La condición inicial** (029, D6): uniforme (la del modelo o la de cada material) o el
  estacionario de la primera fase. Sin rejilla ni gradiente.
- **El núcleo `ogr_core` v0.2.26** ya trae `ogr_core.interpolation.ScatteredField`: inverso de la
  distancia (Shepard 1968), TIN, spline de placa delgada y **lineal con la cota** (el «gradiente con la
  cota» de 029-05), con su método secundario. **Nada que pedir al núcleo.**
- **El archivo** va por la **versión 33** (034).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **El factor n**: la razón del índice de helada (o de deshielo) de la superficie al del aire, grados-día bajo (o sobre) 32 °F; «una correlación mensual o estacional»; la tabla 2-4 de valores medios | TM 5-852-6 (1988), en la carpeta | §2-4 c–d, PDF 13–16 |
| **El balance energético superficial**: Rn − H − LE − G = 0 (Rn y G hacia abajo, H y LE hacia arriba); Rn = (1 − α)S_t + ε_s ε_a σT_a⁴ − ε_s σT_s⁴; H = C_a(T_s − T_a)/r_a; la resistencia aerodinámica con d, z_H, z_m (suelo desnudo: d = 0, z_H = z_m = 0.001 m); la corrección de estabilidad por el número de Richardson de Koivusalo et al. (2001), r_a = r_aa ψ | Saito y Šimůnek (2009), bajado | ecs. (1), (8), (14)–(15), (30), (39)–(41), (49); págs. 547–549 |
| **El calor latente de vaporización** L_w = 2.501·10⁶ − 2369.2 T (J/kg, T en °C) | Saito, Šimůnek y Mohanty (2006), bajado | pág. 786 (PDF 3), junto a la ec. [22] |
| **La radiación extraterrestre y la de Ångström**: R_a (ec. 21), d_r (23), δ (24), ω_s (25), N (34), R_s = (a_s + b_s n/N)R_a (35) con a_s = 0.25 y b_s = 0.50 sin calibrar; G_sc = 0.0820 MJ/m²/min; sus ejemplos 8, 9 y 10 | Allen et al. (1998), FAO-56, cap. 3, bajado (HTML) | ecs. 21–25, 34–35; ejemplos 8–10 |
| **La convección y la conducción en un contacto**: q_n = q̄ + αφ, la forma de Newton | Zienkiewicz y Taylor (2000), vol. 1, en la carpeta | ec. (7.7b), pág. 142 |
| El termosifón: un aparato que lleva el calor en un solo sentido, del terreno al aire frío; la conductancia frente al viento de los ensayos de Haynes y Zarling (1988), **solo en una gráfica** | Zarling, Hansen y Kozisek (1990), bajado | Fig. 2 (fuera: D14) |

**Lo que se deduce en el plan, con su comprobación** (`comprobaciones/`): la columna de dos capas con
una junta de conductancia (resistencias en serie); que el factor n conserva el índice de cada estación
a cualquier cuadratura; la columna estacionaria con el balance superficial (una ecuación de cuarto
grado en T_s, resuelta aparte); y los ejemplos 8–10 del FAO-56 con las fórmulas escritas de nuevo.

**Hallazgos en la documentación** (regla 6):

- **T12, ec. 2.19 (la estabilidad)**: la referencia escribe Ψ = (1 + 10Ri)⁻¹ con Ri > 0 y suma Ψ
  **dentro de los logaritmos** de r_a (su ec. 2.16). Su fuente, Saito y Šimůnek (2009), usa la
  corrección de Koivusalo **multiplicando** la resistencia neutra (su ec. 40) y con **ψ = 1 + 10Ri**
  en la estable (su ec. 41): con el (1 + 10Ri)⁻¹ de T12 la resistencia **bajaría** en una atmósfera
  estable, al revés de lo físico. La ψ de los logaritmos es otra, la de Monin-Obukhov (sus ecs.
  35–37). Aquí, la de Saito y Šimůnek.
- **T12, ec. 2.8 (la constante solar)**: la referencia da G_sc = 118 MJ/m²/día con el factor
  (24)(60)/π de la ec. 21 del FAO-56, que es para G_sc **por minuto** (0.0820 MJ/m²/min = 118.08
  MJ/m²/día): con los dos juntos R_a saldría 1440 veces mayor. **T12, ec. 2.11**: escribe tan⁻¹δ; el
  FAO-56 (ec. 25) tiene tan δ.
- **T12, ec. 2.6 (la onda larga de Hwang 1976)**: con G = 1, el valor de la referencia, el término es
  nulo (T12 ya lo anotaba); la fuente de Saito y Šimůnek separa la que baja del cielo, ε_s ε_a σT_a⁴, de
  la que emite el suelo, ε_s σT_s⁴. Hwang (1976) sigue sin conseguirse (Canadian Geotechnical Journal
  13, de pago).
- **T12, ec. 2.20**: L_a = 2.45·10³ MJ/kg es 1000 veces el calor latente de vaporización (2.45 MJ/kg a
  20 °C con la fórmula de Saito et al. 2006); multiplicado por ρ_w = 1000 kg/m³ sí son 2.45·10³ MJ por
  m³ de agua evaporada: la referencia da la evaporación en volumen.
- **El FAO-56 en HTML** (el agente que lo bajó y la comprobación): en el ejemplo 8, d_r lleva «rad»
  (no tiene unidades); en el ejemplo 11, la latitud −22.70° (antes 22.90°) y los términos de
  Stefan-Boltzmann 38.8 y 35.8 que la ecuación usa como 38.7 y 35.7. La FAO avisa de que el HTML es un
  escaneo corregido a mano.
- **El factor n de TM 5-852-6 es estacional**, no instantáneo: impuesto en cada instante conserva el
  índice de cada estación (la comprobación), no la temperatura de cada día. Se dice con el resultado.
- **VER-THM-13 y -14** comparan con otro programa con datos que solo están en gráficas (el viento, la
  h frente al viento, el clima del año): siguen siendo comparaciones no reproducibles; **VER-THM-10**,
  contra Hwang (1976), numérico, en un punto que la ficha no documenta, con el clima solo en gráficas
  y la nieve: no se puede montar.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — : el alcance | **Entran**: la junta que aísla (duda 3), la temperatura estática y la rejilla de temperaturas (duda 4 y 029-05), el factor n (duda 5), la convección con h variable y el termosifón con su regla (duda 2, sin el método de Haynes y Zarling) y el balance superficial (duda 1, sin la nieve). **Fuera** (D29): la nieve, el método de Haynes y Zarling, la vegetación por su altura, la resistencia del suelo a la evaporación y los casos VER-THM-10, -13, -14 y EJ-THM-07 y -08 | Lo que tiene fuente entra, aunque solo lo cierren identidades; lo que no, fuera |
| D2 | — : las fuentes | **Las de la tabla**; lo demás, deducido en el plan y comprobado aparte | «No inventes» |
| D3 | 3. La junta: dónde | **Aquí**, en la **propiedad de la junta** (`JointProperty`): `insulation` = «none» (como hoy: las copias son un nudo), «perfect» (las copias son nudos del calor distintos, sin nada entre ellos: no cruza calor) o «conductance» (las copias, unidas por un contacto de conductancia h_j, W/m²/°C, **sin valor por defecto**) | La referencia lo pone en la junta; la propiedad la comparten las juntas de una red |
| D4 | — : el contacto | q = h_j (T⁻ − T⁺) a través de la junta, la ley de Newton con la otra cara como medio (Z&T ec. 7.7b): **K_j = h_j [[M, −M], [−M, M]]**, M = ∫NᵀN dS sobre la cara (× 2πr en axisimetría), parte de la conducción. Sus columnas suman cero: el balance sigue siendo una identidad (029, D19) | Fuente y deducción en el plan |
| D5 | — : qué nudos | Las copias de un nudo se **unen** a través de las juntas que no aíslan en la fase y quedan **separadas** a través de las que aíslan (unión de conjuntos sobre los pares de caras de los elementos de junta; el representante, el menor: sin juntas que aíslen, los mismos nudos que hoy y los mismos bits) | Un nudo partido por dos juntas, una que aísla y otra no |
| D6 | — : las fases | La junta aísla en las fases en que está **instalada**. En un transitorio, una junta que aísla y **cambia de instalada a no** entre fases se niega, como el dominio que cambia (029, D16). **Las de una interfaz o un pilote y las XFEM no aíslan**: una propiedad que aísla puesta en una de ellas se niega (regla 7) | El calor de un transitorio pasa de una fase a otra con los mismos nudos |
| D7 | 4. La rejilla | **Rejillas de temperatura** del modelo (`TemperatureGrid`: puntos (x, y, T) y el método de `ScatteredField` del núcleo: `inverse_distance`, `tin`, `thin_plate_spline`, `linear_by_elevation`; **sin defecto oculto**: el método se da). La propiedad térmica de un material puede tomar su temperatura de una rejilla (`ThermalProperty.grid`), en lugar de su temperatura propia | El núcleo ya la tiene; 029-05 la pedía |
| D8 | 4. El campo inicial | El campo **uniforme** de la 029 pasa a ser el **dado**: cada elemento, la de la rejilla de su material en sus nudos, o la temperatura propia del material, o la del modelo; un nudo entre dos, la media (como hoy). Con el método secundario del núcleo (fuera del TIN, o el spline que no se resuelve) se dice | Un solo campo dado para el inicial y la estática |
| D9 | 5. El factor n | En una **temperatura impuesta**, `n_freezing` y `n_thawing` (1 por defecto: sin cambio): el valor por su función es la temperatura del aire T_a, y el nudo toma **n_t T_a si T_a > 0 °C y n_f T_a si no** (TM 5-852-6, §2-4: índices respecto a 32 °F, 0 °C). **La temperatura de referencia es 0 °C, fija** (la T_f de T12, ec. 2.1, no tiene fuente: fuera). Con n ≠ 1, se dice con el resultado que el factor es estacional (hallazgo) | Una fuente en la carpeta; el factor conserva el índice de cada estación (comprobación) |
| D10 | 4. La estática | **Un modo del análisis térmico** (`ThermalSettings.static`): no se resuelve el calor; **cada fase toma el campo dado** (D8) con los materiales de la fase (012, D3), y de ahí los resultados y la deformación térmica de la 030. **Ni transitorio, ni condiciones activas, ni advección** con él: se niega (regla 7) | La referencia lo tiene como método («sin transferencia de calor»); la deformación térmica de la 030 lo usa cuando cambian los materiales |
| D11 | — : el resultado de la estática | Con el resultado: «estática», el origen de cada material (su rejilla con su método, su temperatura, la del modelo) | Regla 12 |
| D12 | — : h variable | La **convección** puede llevar una **función del tiempo de h** (`h_function`): h(t) = h × función(t). En el método θ, h al principio y al final del paso (como el medio) | VER-THM-13 y -14 la piden (h del viento, el viento del tiempo); el usuario compone h(t) |
| D13 | 2. El termosifón | **Una condición propia en un tramo**: la convección al aire (su temperatura por fase × función, h × función) **que solo trabaja mientras el aire está a T_máx o más frío y el terreno** (la media de sus lados, ponderada con ∫N dS) **está más caliente que el aire en ΔT o más**: un termosifón lleva el calor en un solo sentido (Zarling et al. 1990). **La regla se decide al principio de cada paso** con la temperatura de entonces (explícita), y vale para todo el paso; **solo en un transitorio** (en un estacionario depende de su propia solución: se niega). T_máx y ΔT **sin defecto**. Con el resultado, los pasos en que trabajó y el calor que sacó | El método manual de la referencia; la regla al principio del paso, la más sencilla que no itera, dicha |
| D14 | 2. Haynes y Zarling | **Fuera**: sus tablas (T12, tablas 2.1–2.2, con los títulos cruzados) solo están en el artículo de 1988, de pago; Zarling et al. (1990) las dan en una gráfica; la k_eq = C/longitud de la referencia (T12, ec. 2.4) no dice cómo entra. El usuario da h(t) | «No inventes» |
| D15 | 1. El balance superficial: la ecuación | **La de Saito y Šimůnek (2009)**, ec. (1), con G el calor que entra en el terreno (positivo hacia abajo, como el flujo de la 029, D13): **G = (1 − α)S + ε_s ε_a σT_a⁴ − ε_s σT_s⁴ − C_a(T_s − T_a)/r_a − ρ_w L_w(T_s) E** (ecs. 8, 15, 49; LE con la evaporación E dada, m/s de agua, y L_w de Saito et al. 2006). σ = 5.67·10⁻⁸ W/m²/K⁴ (Saito y Šimůnek, ec. 14) | Fuente completa; la de la referencia tiene erratas y su fuente no está |
| D16 | — : el kelvin | **En un único sitio**: el motor convierte T + 273.15 para la radiación y el número de Richardson (RNF del borrador) | Regla 10 |
| D17 | — : S, la radiación solar | **Medida** (valor × función, W/m²) o **calculada** (FAO-56): R_a de la latitud y el día del año (ecs. 21–25), con J = J₀ + t/86 400 (J₀, el día del año en t = 0) y **R_s = (a_s + b_s n/N)R_a** (ec. 35) con n/N la fracción de insolación (valor × función), **a_s = 0.25 y b_s = 0.50 por defecto** (los del FAO-56 sin calibrar, con el resultado); la media del día (MJ/m²/día a W/m²). **Por encima de 55° de latitud se avisa** (el FAO-56 lo advierte); con noche o día polares, ω_s se acota a [0, π] | Ejemplos 8–10 del FAO-56 como prueba externa |
| D18 | — : la resistencia | **r_aa = [ln((z_ref − d + z_H)/z_H)][ln((z_ref − d + z_m)/z_m)]/(u k²)**, k = 0.41 (ec. 30); **d = 0, z_H = z_m = 0.001 m por defecto** (suelo desnudo, Saito y Šimůnek con Oke 1978; con el resultado); **z_ref sin defecto** (la altura de la medida). **Estabilidad**: «richardson» por defecto (ecs. 39–41: r_a = r_aa ψ, ψ = (1 − 10Ri)⁻¹ con Ri < 0, 1 + 10Ri con Ri > 0; la que prefieren los autores) o «neutral» (ψ = 1). Con viento nulo no hay calor sensible (r_a infinita) y se dice | La fuente; Monin-Obukhov iterado, fuera (los autores prefieren Ri) |
| D19 | — : los datos | Cada dato del clima es **un valor × una función del tiempo** de la 028: el aire (°C), el viento (m/s), S o n/N, el albedo α, la evaporación E (m/s). **ε_s, ε_a, C_a (J/m³/°C) y z_ref, sin defecto**; **E = 0 por defecto** (sin evaporación, con el resultado). Las emisividades por fórmula (Saito y Šimůnek, ecs. 16–26: nueve para ε_a) y C_a de la densidad y el calor del aire: fuera, se dan | Sin defecto oculto (029, D10) |
| D20 | — : el solver | G no es lineal en T_s (T_s⁴, ψ de T_s, L_w de T_s): **Picard** con la tolerancia y las pasadas de la 029: en cada pasada, el lado lleva una convección h = ε_s σ T̄_K³ + C_a/r_a(T̄) y un flujo fijo, con T̄ la media de su lado en la pasada anterior. En el método θ, el final del paso iterado y el principio con su temperatura; en la entalpía, dentro del Picard de la 033 | Converge con T⁴ (el h de la radiación es el secante); lo que no converge, para y se dice (029, D15) |
| D21 | — : el balance | **Una partida más, «surface»**: el calor que entra por el balance superficial; la identidad de las filas sigue | 029, D19 |
| D22 | — : el estacionario | El balance superficial **va en el estacionario** (en el instante de la fase); el termosifón no (D13) | El estacionario de una columna con radiación es el caso 091 |
| D23 | — : el modelo | **Climas** del modelo (`Climate`, con su id, como las funciones del tiempo); las condiciones nuevas: `thermosyphon` (tramo; su valor por fase, la temperatura del aire) y `surface_balance` (tramo; su clima; sus valores, 0); la convección y el termosifón, con `h_function`; la temperatura, con `n_freezing` y `n_thawing` | Lo que hay que guardar |
| D24 | — : el archivo | **La versión 34**: lee la 33 sin nada de esto (las juntas no aíslan, ni rejillas, ni climas, ni estática). **En la huella**, solo lo que se use | Un modelo de antes guarda su huella |
| D25 | — : la ventana | **Térmico**: «Rejillas de temperatura…», «Climas…»; en **Ajustes térmicos**, la estática; en **Propiedades térmicas**, la rejilla del material; en **Añadir condición térmica**, el termosifón, el balance superficial, los factores n y la función de h; en **Propiedades de las juntas**, el aislamiento. Todo con `tr()` y su español | Reglas 2 y 3 |
| D26 | — : los casos | **090**: la columna de dos capas con una junta de conductancia, en estacionario contra las resistencias en serie (exacto en los nudos con elementos lineales) y en transitorio contra el prototipo; con aislamiento perfecto, cada capa a la temperatura de su extremo. **091**: la columna estacionaria con el balance superficial (radiación, calor sensible con Richardson y S calculada del FAO-56) contra la raíz de la ecuación de cuarto grado resuelta aparte. **Las tolerancias, escritas antes de medir** | Reglas 1 y 9 |
| D27 | — : identidades en la suite | Sin nada nuevo, **los mismos bits**; la junta con «none» = sin junta; con h_j = 0, = «perfect»; con h_j muy grande, → sin junta; el factor n = 1, los mismos bits; h_function constante 1 = sin ella; el termosifón siempre activo = una convección; el balance superficial con solo la convección (ε_s = 0, α = 1, E = 0, neutral) = una convección de h = C_a/r_aa; los ejemplos 8–10 del FAO-56; la rejilla lineal con la cota y la plana con TPS, exactas; la estática con dos materiales por fase da su deformación térmica; el balance a la identidad con todo; cada ajuste nuevo mueve el número (regla 7) | Reglas 1, 7 y 8 |
| D28 | Partes | **A, v0.0.166**, el motor (contacto, factor n, h variable, termosifón, balance superficial; `docs/motor/termico.md`; las comprobaciones); **B, v0.0.167**, el modelo, las juntas, las rejillas, la estática, los climas, el archivo 34, la traducción, las notas, el informe y las operaciones; **C, v0.0.168**, la ventana; **D, v0.0.169**, los casos y el cierre | — |
| D29 | Fuera | **La nieve** (T12, ec. 2.21–2.22: Q_snow = −k_snow(T_g − T_snow)/h_snow, sin fuente; la nieve como capa con su balance encima no está en Saito y Šimůnek); **el método de Haynes y Zarling** (D14); **la vegetación por su altura** (d = 2/3 h y z = 0.1 h de T12, sin fuente: se dan d, z_H y z_m); **la evaporación calculada** (Saito y Šimůnek, ecs. 27–29 y 42–48: pide el agua y el vapor en el suelo); **las emisividades por fórmula**; **Monin-Obukhov** (ecs. 32–38); **la T_f del factor n**; **VER-THM-10, -13, -14, EJ-THM-07 y -08** (datos solo en gráficas, la nieve, o sin referencia). Al registro de pendientes | Sin fuente, sin caso o sin datos |
| D30 | — : núcleo y Rust | **Nada que pedir a OGR-Core; `rust/` no cambia.** La rejilla usa `ogr_core.interpolation.ScatteredField` tal como está | El calor es de este programa (029, D3) |

## Depende de

- **029** (contornos, tiempo, funciones de la 028), **033** (el agua que se hiela), **015** (las
  juntas), **030** (la deformación térmica de la estática): cerradas. El núcleo `ogr_core` v0.2.26, sin
  cambios.

## Contexto y objetivo

Los contornos que hacen falta para el terreno helado de verdad: el clima en la superficie (el balance
energético), el termosifón que enfría un pilote o una losa, la junta que corta el calor, el factor n de
las normas del permafrost y un campo de temperatura dado sin resolver el calor.

## Usuarios / actores

- **Ingeniero de cimentaciones en permafrost**, que impone el clima de un año o un termosifón.
- **Ingeniero de túneles o de roca**, que da una temperatura medida (rejilla) para la deformación térmica.
- **La investigadora**, que comprueba cada término contra su fuente.

## Historias de usuario

- H1: Como ingeniero quiero imponer en la superficie el clima de un año o un termosifón, y ver con el
  resultado cada constante y parámetro que el programa tomó por defecto.
- H2: Como ingeniero quiero que una junta corte o frene el calor.
- H3: Como ingeniero quiero dar la temperatura por una rejilla, como campo inicial o sin resolver el calor.

## Requisitos funcionales (EARS)

- RF-1: CUANDO una junta aísla, EL SISTEMA separa sus copias en el calor y, con conductancia, las une
  por el contacto (D3–D6).
- RF-2: EL SISTEMA da la temperatura de un material por una rejilla con el método del núcleo, como campo
  inicial o estático (D7, D8, D10).
- RF-3: CUANDO una temperatura lleva factores n, EL SISTEMA impone n T_a según el signo de T_a (D9).
- RF-4: EL SISTEMA aplica una convección con h variable y un termosifón con su regla (D12, D13).
- RF-5: EL SISTEMA aplica el balance superficial de Saito y Šimůnek con S medida o calculada (D15–D22).
- RF-6: EL SISTEMA da con el resultado cada valor por defecto y lo que hizo cada termosifón (regla 12).
- RF-7: El motor recibe contactos, factores, funciones y climas; no sabe de juntas, rejillas ni menús
  (regla 11).
- RF-8: Cada ajuste nuevo mueve el número (regla 7), su texto pasa por `tr()` y está en un diálogo de
  un menú (reglas 2 y 3).
- RF-9: Sin nada nuevo, los mismos bits y la misma huella (D27).

## Validación numérica

| Caso | Referencia | Qué se compara |
|---|---|---|
| 090 | Resistencias en serie (Fourier y el contacto de Newton, deducido) y el prototipo de una dimensión | Las temperaturas de los nudos y el flujo, con conductancia y con aislamiento perfecto; en estacionario y en transitorio |
| 091 | El balance de Saito y Šimůnek en una columna estacionaria (la ecuación de cuarto grado, resuelta aparte) y R_a del FAO-56 | La temperatura de la superficie y el flujo G |

Las tolerancias, de las comprobaciones, escritas antes de medir. **No se mueven por ninguna medida.**

## Requisitos no funcionales

- Sin nada nuevo, el mismo código y los mismos bits. Nada se pide al núcleo; `rust/` y Slip2D no cambian.
- El kelvin, en un único sitio (D16).

## Casos límite

- Junta con h_j = 0 (= perfecta); h_j enorme (→ sin junta); dos juntas en cruz, una que aísla.
- Termosifón que se apaga por su regla; aire más caliente que T_máx.
- Viento nulo (sin calor sensible); latitud por encima de 55°; noche polar (R_a = 0).
- Rejilla de un punto (uniforme); punto fuera del TIN (el método secundario, dicho).

## Fuera de alcance

D29: la nieve, Haynes y Zarling, la vegetación por su altura, la evaporación calculada, las emisividades
por fórmula, Monin-Obukhov, la T_f del factor n; VER-THM-10, -13, -14, EJ-THM-07 y -08. Todo al registro
de pendientes (`spec/pendientes.md`).

## Criterios de finalización

- [x] D1–D30 aprobadas por la propietaria (2026-12-16)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo
- [x] El contacto, el factor n y el balance superficial, probados contra su fuente o su deducción (regla 8)
- [x] Los casos 090 y 091 dentro de tolerancia, con su malla y su elemento fijados (regla 9)
- [x] Las identidades de D27, en verde y con dientes
- [x] Todo texto nuevo con traducción española y todo campo nuevo en un diálogo de un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»; el registro de pendientes al día

## Los RF, uno a uno (2026-12-16)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: las copias separadas por las juntas que aíslan; el contacto con conductancia | `thermal.Contact`, `Assembly._contacts`; `model/thermal.heat_nodes`, `contacts`; `test_boundaries_v0166::TestTheJoint`, `test_boundaries_model_v0167::TestTheJoint`; caso 090 |
| RF-2 | Hecho: la rejilla de un material como campo inicial o estático | `TemperatureGrid`, `ThermalProperty.grid`, `ThermalSettings.static`; `_initial`, `_static_stage`; `TestTheGrid`, `TestTheStatic` |
| RF-3 | Hecho: n_t T_a o n_f T_a según el signo | `Fixed.n_*`, `_imposed`; `TestTheNFactor`, `test_the_n_factors_through_the_model` |
| RF-4 | Hecho: h × su función; el termosifón por su regla al principio de cada paso | `Convection.h_function`, `device`, `Thermosyphon`, `working`; `TestAnHThatChanges`, `TestTheThermosyphon`, `test_the_thermosyphon_through_the_model` |
| RF-5 | Hecho: el balance de Saito y Šimůnek con S medida o del FAO-56, por Picard en los tres solvers | `engine/reference/climate.py`, `SurfaceSide`, `surface_at`; `TestTheFAO56`, `TestTheBalanceAtAPoint`, `TestTheBalanceInTheSolvers`; caso 091 |
| RF-6 | Hecho: en `notes` (`insulation`, `n_factors`, `thermosyphons`, `surface_balance`, `given`), en `deciding` y en el informe | `special_notes`, `translate._special_values`, `report/info.py` |
| RF-7 | Hecho: el motor recibe contactos, factores, funciones, reglas y climas | `ThermalSystem.contacts`, `thermosyphons`, `surfaces`, `climates` |
| RF-8 | Hecho: cada ajuste mueve el número; los textos con su español; en Térmico y en Juntas | `test_the_conductance_moves_the_number`, `test_every_datum_moves_the_number`; `test_gui_boundaries_v0168` |
| RF-9 | Hecho: sin nada nuevo, los mismos bits (los tests térmicos de antes sin cambios) y la misma huella | `test_one_gives_the_same_bits`, `test_without_insulation_the_nodes_of_before`, `test_the_fingerprint`; la suite entera |

Las referencias T12 y M25 son del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`). El borrador de alcance (2026-12-15),
con sus cinco dudas, queda en el historial de este archivo.
