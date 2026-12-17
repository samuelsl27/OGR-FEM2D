# Spec 034 — Térmico: el agua y el calor

> **Cerrada por la propietaria el 2026-12-16** («las apruebo»): D1–D22 aprobadas.
>
> **Hecha el 2026-12-16** (v0.0.162 a v0.0.165): los casos
> 088 y 089 cumplen con las tolerancias escritas antes (el 089, con los números del prototipo a sus cinco
> cifras). Lo encontrado: la ficha de VER-THM-08 tiene el signo de la exponencial cambiado; VER-THM-08 es
> el caso de referencia 3 de Kurylyk et al. (2014), con todos los datos que la ficha no tenía; el límite
> de Péclet de la referencia no es el que decide si Galerkin oscila; la columna de T3 mapeada da unas
> tres veces el error del prototipo lineal (baja con h²); el plan pedía al frente de T = 0 menos de lo que
> el prototipo daba (corregido antes de escribir el caso).
>
> **Revisada el 2026-12-16 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 034, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»; y, a mitad: «la bibliografía que consultes descárgala y guárdala en
> bibliografía donde corresponda»). Las cuatro dudas del borrador (2026-12-15, sacado de la 030 por su
> D1) pasan a decisiones (D1–D22) tomadas con el código de la v0.0.161 y las fuentes de la carpeta,
> más **una bajada ese día**: Kurylyk, McKenzie, MacQuarrie y Voss (2014), guardada en
> `Referencias/Bibliografia/13_Termico_y_cambio_de_fase/` y anotada en su `00_LEEME.md`. **Las
> decisiones van con este documento para su OK**; las de fondo, las primeras a revisar: **el alcance
> (D1)**: la advección del calor por el flujo, y nada más del borrador; **el acoplamiento (D6)**: en una
> dirección, del flujo al calor; **el Péclet (D9)**: un aviso por elemento con el límite deducido, sin
> estabilización; **lo que queda fuera (D19)**: la convección natural, el bloqueo por hielo, la
> dispersividad, la curva desde la retención y el agua desde el flujo; y **los casos 088 y 089 (D15)**.
> El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D17): **v0.0.162** (A, el motor),
> **v0.0.163** (B, el modelo, el archivo 33, los resultados y las operaciones), **v0.0.164** (C, la
> ventana) y **v0.0.165** (D, los casos y el cierre).

## Revisión del 2026-12-16

### Lo que hay hoy en el código (v0.0.161)

- **El calor** (`engine/reference/thermal.py`, 029 y 033): estacionario y transitorio por el método θ
  con la capacidad consistente o concentrada, k constante, en tabla o por una ley; con agua que se
  hiela, la entalpía concentrada por Euler implícito y NCZ (033). **Solo conducción**: la matriz K es
  simétrica y el balance es la identidad de las filas (029, D19).
- **El flujo** (`model/flow.py`, 017 y 018): el del núcleo (`ogr_core.fem.seepage`), estacionario o
  transitorio, en triángulos lineales (el T6 partido en cuatro); **la velocidad de Darcy de cada
  triángulo** está en el resultado del núcleo (`SeepageResult.velocity`, constante en cada uno) y en el
  `.h5`. Con cuadriláteros el flujo se niega (021, D12). El flujo existe solo cuando algún material toma
  su presión de él (`pore_pressure = fem`).
- **El cálculo** (`results/calculate.py`): el flujo de todas las fases se resuelve antes (con el
  motor) y el calor después, fase a fase: **el calor no ve el flujo**.
- **Las constantes del agua** (033, D13) ya están en los ajustes térmicos: ρ_w = 1000 kg/m³ y c_w =
  4187 J/kg °C, con el resultado cuando hay agua que se hiela.
- **El archivo** va por la **versión 32** (033, ampliación).
- **El núcleo `ogr_core` v0.2.26**: el flujo no tiene término de flotabilidad ni una permeabilidad
  relativa por elemento que se pueda dar desde fuera; nada térmico. **OGR Slip2D**, sin cambios.

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **La ecuación de la energía con advección**: (C_T − ...)∂T/∂t + ε S_w ρ c_w **v**·∇T − ∇·(k∇T) = fuentes; ε S_w **v** es la velocidad de Darcy | McKenzie, Voss y Siegel (2007), en la carpeta | ec. (14), PDF 5; ecs. (1)–(5) |
| **El flujo advectivo es proporcional a la velocidad de Darcy, no a la del poro**; la ecuación de una dimensión k T'' − v c_w ρ_w T' = Cρ ∂T/∂t | Kurylyk et al. (2014), bajada el 2026-12-16 | §2.3, ec. (16), pág. 175 |
| **La forma de Galerkin del término convectivo** y que la matriz deja de ser simétrica; con términos convectivos grandes Galerkin no vale (remite a su vol. 3) | Zienkiewicz y Taylor (2000), vol. 1, en la carpeta | §3.3, ecs. (3.11), (3.36), (3.38a), págs. 41, 51–53 (PDF 57, 67–69) |
| **La solución estacionaria de una columna** (Bredehoeft y Papadopulos 1965) | Kurylyk et al. (2014), que la deducen de nuevo | ecs. (21)–(28), pág. 176 |
| **La solución de Lunardini (1998)**, el deshielo con conducción, advección y cambio de fase, deducida en detalle; su error crece con el número de Stefan; **el caso de referencia 3** (θ = 0.5, T_s = 1 °C, 100 m/año) con todos sus datos | Kurylyk et al. (2014) | ecs. (16)–(33), págs. 175–176; tablas 1 y A1, págs. 178 y 183; §4.3, págs. 181–182 |
| La permeabilidad relativa con hielo, lineal o por impedancia, kr = 10^(−ΩεS_i) ≥ 10⁻⁶ | McKenzie et al. (2007) | ecs. (11)–(12), PDF 5 (fuera, D19) |

**Lo que se deduce en el plan, con su comprobación independiente** (`comprobaciones/adveccion.py`):
la solución estacionaria comprobada por diferencias y contra la lectura de la ficha; **el límite del
Péclet de celda** (las ecuaciones de Galerkin de elementos lineales de una dimensión tienen raíz
r = (1 + P)/(1 − P), negativa con P > 1); Lunardini integrada de nuevo desde su ecuación diferencial; y
**el prototipo de una dimensión** (la entalpía y el NCZ de la 033 con la matriz de advección), que da
las tolerancias de 088 y 089 antes de medir.

**Hallazgos en la documentación** (regla 6):

- **La ficha de VER-THM-08 escribe X + (α/v_t)[exp(+v_t X/α) − 1]** (su ec. 8.1, copiada del manual de
  la referencia): **es exp(−v_t X/α)** (Kurylyk et al. 2014, ec. 33). Con el signo +, el límite de
  velocidad pequeña no es el de Stefan (su ec. 35) y el frente a los 20 días no sería el que la
  ficha lee (≈ 0.25 m); con −, sí.
- **VER-THM-08 es el caso de referencia 3 de Kurylyk et al. (2014)** (su «run 10»): la ficha no
  documentaba α, v_t ni S_T, y están en su tabla A1 (α = 5.743·10⁻⁷ m²/s, ρ_w c_w = 4.182·10⁶ J/m³ °C,
  L = 334 000 J/kg, S_T = 0.019). Sus capacidades helada y sin helar (2.163 y 3.201 MJ/m³ °C) son las
  de componentes con c_i = 2108 (033).
- **El límite de Péclet de la referencia** (T12 §1.2.B: «inestable con Pe > 1000», con Pe = u L/α y L
  una dimensión característica) **no es el que decide si Galerkin oscila**: lo decide el Péclet de
  cada elemento, P = ρ_w c_w |q| h/(2k), con el límite 1 (deducido, D9; Zienkiewicz y Taylor, pág. 53,
  lo dicen sin el número). Un dominio con Pe global de 1000 y elementos pequeños no oscila; uno con Pe
  global de 10 y elementos grandes, sí.
- **La dispersividad de T12** (ec. 1.38–1.39, la duda de dimensiones) **lleva ρ_w c_w** en la fuente
  original del programa de flujo que la usa: McKenzie et al. (2007), ec. (14), escriben el término
  dentro de la conducción con la capacidad del agua. Queda fuera igual (D19), sin caso.
- **El texto de VER-THM-07** dice que la convección forzada se activa solo en los modelos 2 y 3, y su
  modelo 1 la necesita (la ficha ya lo anotaba): los tres la llevan.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — : el alcance | **La advección del calor por el flujo** (la «convección forzada»), en el estacionario y en el transitorio, con agua que se hiela o sin ella, y **el aviso del Péclet de celda**. Lo demás del borrador, a D19 | Es lo que tiene fuente y casos que lo cierran (088, 089) |
| D2 | Las fuentes | **Las de la tabla**; lo demás, deducido en el plan y comprobado por separado | «No inventes» |
| D3 | — : la ecuación | **C ∂T/∂t + ρ_w c_w q·∇T = ∇·(k∇T) + Q** (McKenzie ec. 14 sin dispersión, con ε S_w v = q; Kurylyk ec. 16), **q la velocidad de Darcy** (m/s). Galerkin (Z&T ecs. 3.36–3.38a): **K_adv,ij = ∫ N_i ρ_w c_w q·∇N_j dV** (× 2πr en axisimetría), que se suma a la conducción. Z&T escriben +u·∇φ en A(φ) = 0: su u es −ρ_w c_w q; **este es el único sitio que convierte**. En la forma con entalpía (033) es lo mismo: A = Δt (K + K_adv) | La forma advectiva supone ∇·q = 0, que el flujo estacionario cumple (y el núcleo, dentro de cada triángulo) |
| D4 | — : ρ_w c_w | **Las constantes de la 033** (ajustes térmicos: ρ_w = 1000 kg/m³, c_w = 4187 J/kg °C por defecto); **con el resultado siempre que haya advección** (regla 12) | Una sola fuente por constante; THM-07 pide c_w = 4186 y THM-08 4182: se dan en el modelo |
| D5 | — : las velocidades | **Las del flujo del núcleo de la misma fase**: en cada punto de integración de un elemento, la del triángulo del flujo que lo contiene (T3: la suya; T6: la de uno de sus cuatro). **Con flujo transitorio, la del final de la fase** (la que da el núcleo), constante en toda la fase del calor; se dice con el resultado | El núcleo da la velocidad al final de cada fase; partir la fase acerca el calor al flujo |
| D6 | 1. El esquema de acoplamiento | **En una dirección, del flujo al calor, fase a fase**: primero el flujo de todas las fases (ya es así), después el calor de cada fase con la velocidad de su fase. Ni iterado ni monolítico | Mientras el flujo no dependa de la temperatura (sin flotabilidad ni bloqueo, D19) es exacto: no hay nada que iterar |
| D7 | — : el ajuste | **`advection`** en los ajustes térmicos, **desactivado por defecto** (la referencia también lo pide). Activado: **cada fase del calor necesita el flujo de esa fase** (algún material activo con `pore_pressure = fem`); si no, se niega nombrando la fase (regla 7). Un elemento del calor que el flujo no tiene, también | Un ajuste que no mueve el número no se acepta (regla 7) |
| D8 | — : los solvers | **El estacionario** resuelve (K + K_adv)T = f (Picard con tabla o ley, como la 029). **El transitorio sin hielo**, el método θ de la 029 con K + K_adv. **Con hielo**, el NCZ de la 033 con A = Δt (K + K_adv), **no simétrica**: la prueba del NCZ (matriz de Stieltjes) no la cubre; si no converge, la fase para y se dice (033, D4). El campo inicial estacionario de la primera fase lleva la advección de su flujo | El mismo código, con un término más |
| D9 | 1. ¿Estabilización? | **Sin estabilización** (ninguna fuente en la carpeta: Z&T remiten a su vol. 3); **un aviso por elemento** cuando **P = ρ_w c_w \|q\| h/(2 k_mín) > 1**, con h la extensión del elemento a lo largo de q y k_mín la menor de su tabla o 2 × 2 de su tensor: un límite **deducido** en una dimensión con elementos lineales (plan) y comprobado; con el elemento y su centro. **El mayor P, con el resultado** | La oscilación de Galerkin la decide P (hallazgo); el aviso no cambia el número |
| D10 | — : el balance | **Una partida más, «advección»**: el calor que trae el agua, −Δt 1ᵀK_adv T (positivo si entra), **la identidad de las filas sigue** (029, D19). Con flujo de divergencia nula es el calor que entra con el agua por el contorno, ∮ρ_w c_w T q·n | La conducción suma cero por columnas; la advección no, y su suma es ese calor |
| D11 | — : los resultados | Con el resultado: **la advección activada, ρ_w c_w, el mayor P y su elemento, y de dónde sale la velocidad** (D5). La velocidad ya está en el resultado del flujo (017); la temperatura y el flujo conductivo, los de la 029 | Regla 12 |
| D12 | — : el archivo | **La versión 33**: `advection` en los ajustes térmicos; lee la 32 sin él (falso). **En la huella**, solo cuando está activado, y con él ρ_w y c_w | Un modelo sin advección guarda su huella |
| D13 | — : la ventana | **Ajustes térmicos** (menú Térmico): la casilla «Advección por el flujo del agua (convección forzada)». Lo dicho con el resultado, en el informe | Reglas 2 y 3 |
| D14 | — : las operaciones | La de los ajustes térmicos acepta `advection` | Lo mismo que la ventana |
| D15 | — : los casos | **088 (VER-THM-07)**: la columna de 0.3 m con el flujo hacia abajo, hacia arriba y horizontal, **en estacionario contra Bredehoeft y Papadopulos** (Kurylyk ecs. 21–28) y **en transitorio a 150 días**; **089 (VER-THM-08, el caso de referencia 3 de Kurylyk)**: el frente de deshielo a 5, 10, 15 y 20 días **contra Lunardini** (Kurylyk ec. 33). **Las tolerancias, del prototipo, escritas antes de medir**; la de 089 suma el error de la propia solución aproximada (Kurylyk: 0.6 % frente a su numérico) | Reglas 1 y 9 |
| D16 | — : identidades en la suite | Sin advección, los mismos bits; **con q = 0, lo mismo que sin advección**; **con q perpendicular al gradiente, la conducción** (el modelo 3 de THM-07); un campo uniforme no cambia con cualquier q; el balance con advección, a la identidad; la matriz de advección de un elemento frente a su integral escrita aparte; la columna de T3 frente al prototipo; el aviso de P con dientes; la regla 7 en el ajuste | Reglas 1, 7 y 8 |
| D17 | Partes | **A, v0.0.162**, el motor (`thermal.py`: la matriz, los tres solvers, el balance, el aviso; `docs/motor/termico.md`; las comprobaciones); **B, v0.0.163**, el modelo, el archivo 33, la traducción con las velocidades, las notas, el informe y las operaciones; **C, v0.0.164**, la ventana; **D, v0.0.165**, los casos y el cierre | — |
| D18 | — : núcleo y Rust | **Nada que pedir a OGR-Core para esta spec; `rust/` no cambia.** Lo de D19 que toca el flujo sí lo necesitará (abajo) | El calor es de este programa (029, D3); la velocidad ya la da el núcleo |
| D19 | 2, 3, 4 y el resto: fuera | **La convección natural** (duda 2): un solo caso (THM-09), comparación cualitativa con parámetros ajustados para parecerse, la relación densidad-temperatura sin fuente (Frind 1982 es para solutos) y el flujo del núcleo sin flotabilidad. **El bloqueo por hielo** (duda 3): las fuentes ya están (McKenzie ecs. 11–12, permeabilidad relativa lineal o por impedancia; la succión de Clapeyron de T12 pide Kurylyk y Watanabe 2013), pero sus casos no cierran (EJ-THM-03 sin referencia; EJ-THM-04, el «muro helado» de McKenzie, numérico) y **necesita del núcleo una permeabilidad relativa por elemento dada desde fuera** y un acoplamiento en las dos direcciones: una spec propia con su petición a OGR-Core. **La dispersividad** (duda 4): ningún caso la pide. **La curva desde la retención** (Dall'Amico et al. 2011) **y el agua desde el flujo** (033, D10): ningún caso las mueve (en THM-07 el agua «del flujo» no cambia nada: capacidad y k constantes). EJ-THM-03, -04 y -05 (ejemplos) | Sin caso que cierre o sin el núcleo |
| D20 | — : lo que no cambia | Sin advección, el código de la 029 y la 033, **los mismos bits y la misma huella** | RF-9 de la 033 |
| D21 | — : axisimetría | **Va**: el flujo del núcleo la resuelve (017, D2) y K_adv lleva 2πr como la conducción | Sin coste; sin caso, la identidad de q = 0 y el balance la cubren |
| D22 | — : cuadriláteros | **No hay advección con Q4 u Q8**: el flujo ya se niega con ellos (021, D12) | — |

## Depende de

- **029** (el calor), **033** (el hielo y las constantes), **017 y 018** (el flujo y sus velocidades):
  cerradas. El núcleo `ogr_core` v0.2.26, sin cambios. **Nada que pedir a OGR-Core** para esta spec.

## Contexto y objetivo

El calor que lleva el agua que se mueve por el terreno (`TER-ADV`): una pared helada que el agua
rodea, el deshielo que el agua de infiltración acelera, el gradiente térmico que un flujo ascendente
o descendente deforma (Bredehoeft y Papadopulos 1965 lo usaron para medir la velocidad del agua desde
la temperatura). Con velocidades de metros al año la advección pesa tanto como la conducción (Kurylyk
et al. 2014, §2.4).

## Usuarios / actores

- **Ingeniero de congelación artificial**, que necesita saber si el agua que pasa frena el frente.
- **Hidrogeólogo**, que lee el perfil de temperatura de una columna con flujo.
- **La investigadora**, que comprueba la advección contra Bredehoeft y Papadopulos y contra Lunardini.

## Historias de usuario

- H1: Como ingeniero quiero que el flujo de agua del modelo transporte calor, con su velocidad de cada
  fase, y que el programa me diga dónde la malla es demasiado gruesa para esa velocidad.
- H2: Como investigadora quiero comprobar la advección contra soluciones cerradas.

## Requisitos funcionales (EARS)

- RF-1: CUANDO la advección está activada, EL SISTEMA transporta el calor con la velocidad de Darcy del
  flujo de cada fase, en el estacionario y en el transitorio, con agua que se hiela o sin ella (D3–D8).
- RF-2: SI una fase del calor no tiene flujo con la advección activada, ENTONCES EL SISTEMA no calcula
  y lo dice con la fase (D7).
- RF-3: SI el Péclet de celda de un elemento pasa de 1, ENTONCES EL SISTEMA lo avisa con el elemento y
  su centro, y da el mayor con el resultado (D9).
- RF-4: EL SISTEMA da en el balance el calor que trae el agua, y la identidad de las filas se mantiene
  (D10).
- RF-5: EL SISTEMA da con el resultado la advección, ρ_w c_w, el mayor Péclet y el origen de la
  velocidad (D11).
- RF-6: El motor recibe la velocidad de cada punto de integración y no sabe del flujo ni de su malla
  (regla 11).
- RF-7: El ajuste nuevo mueve el número (regla 7), su texto pasa por `tr()` y está en un diálogo de un
  menú (reglas 2 y 3).
- RF-8: Sin advección, los mismos bits y la misma huella (D20).

## Validación numérica

| Caso | Ficha | Referencia | Qué se compara |
|---|---|---|---|
| 088 | `VER-THM-07` | Bredehoeft y Papadopulos (1965) por Kurylyk et al. (2014), ecs. (21)–(28) | La temperatura en los nudos de la columna, con el flujo hacia abajo, hacia arriba y horizontal; en estacionario y a los 150 días |
| 089 | `VER-THM-08` | Lunardini (1998) por Kurylyk et al. (2014), ec. (33); su caso de referencia 3 | La profundidad del frente de deshielo a los 5, 10, 15 y 20 días |

Las tolerancias, del prototipo de una dimensión (`comprobaciones/adveccion.txt`), escritas antes de
medir. **No se mueven por ninguna medida.**

## Requisitos no funcionales

- Sin advección, el mismo código y los mismos bits (D20). Nada se pide al núcleo; `rust/` y Slip2D no
  cambian.

## Casos límite

- q = 0 (cabezas iguales): lo mismo que sin advección (D16).
- q perpendicular a ∇T: la conducción pura (THM-07, modelo 3).
- Péclet de celda > 1: el aviso; el resultado se da igual (D9).
- Flujo transitorio: la velocidad al final de la fase (D5).
- NCZ con la matriz no simétrica que no converge: la fase para y se dice (D8).

## Fuera de alcance

D19: la convección natural, el bloqueo por hielo, la dispersividad, la curva desde la retención y el
agua desde el flujo; los ejemplos EJ-THM-03 a -05. Los contornos especiales, la 035.

## Criterios de finalización

- [x] D1–D22 aprobadas por la propietaria (2026-12-16)
- [x] Todos los RF con su test en verde, y la regla 7 en el ajuste nuevo
- [x] La matriz de advección de un elemento, probada contra su integral (regla 8)
- [x] Los casos 088 y 089 dentro de tolerancia, con su malla y su elemento fijados (regla 9)
- [x] Las identidades de D16, en verde y con dientes
- [x] Todo texto nuevo con traducción española y todo campo nuevo en un diálogo de un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-16)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la advección en el estacionario, el método θ y el NCZ con hielo | `thermal.Assembly._advection`, `with_advection`; `test_advection_v0162` (las tres clases de solver); casos 088 y 089 |
| RF-2 | Hecho: sin flujo en una fase, negado con la fase, antes de escribir nada | `model/thermal._refuse_without_flow`, `check`; `test_advection_model_v0163::TestTheModel`; `test_gui_advection_v0164` |
| RF-3 | Hecho: el aviso con P > 1, con el mayor y su centro | `thermal.peclet`, `_say_peclet`; `TestThePeclet` |
| RF-4 | Hecho: la partida «advection» del balance, y la identidad de las filas | los tres solvers; `TestTheSteadyState`, `TestTheTransient`, `TestWithIce`; casos 088 y 089 |
| RF-5 | Hecho: en `notes`, en `deciding` y en el informe | `advection_notes`, `translate.thermal_values`, `report/info.py`; `TestTheResults` |
| RF-6 | Hecho: el motor recibe la velocidad por punto (`ThermalSystem.velocity`) | `integration_points`; `model/thermal._velocities`; `test_the_velocity_of_every_point_is_the_flow_s` |
| RF-7 | Hecho: el ajuste mueve el número; su texto en español; en Térmico > Ajustes térmicos | `test_the_advection_moves_the_number`, `test_the_velocity_moves_the_number`; `test_gui_advection_v0164` |
| RF-8 | Hecho: sin advección, los mismos bits y la misma huella | `test_no_velocity_and_zero_velocity_give_the_same_bits`, `TestTheFingerprint`; la suite entera |

Las referencias T00 y T12 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`). El borrador de alcance
(2026-12-15), con sus cuatro dudas, queda en el historial de este archivo.
