# Spec 023 — Cam-Clay modificado

> **Cerrada el 2026-12-13 por la propietaria** («ok a D7, D15 y D16 … si no falta nada dala por
> terminada»): D1–D22 aprobadas, con los hallazgos.
>
> **Hecha el 2026-12-13 (v0.0.98 a v0.0.101).** La ley
> (Potts y Zdravković 1999, con el retorno de Borja de elasticidad variable) en el motor, el modelo
> (archivo 19), los resultados, el banco y la ventana; **el caso 065 (`VER-STR-13`) cumple con 16
> subescalones por fila** (el peor, 0.97 % frente al 1 % escrito antes de medir; con 8, 1.96 %).
> **Hallazgos para su OK**: la tabla 13.1 del manual lleva λ y κ cambiados (D4; la duda 9 de S06
> cerrada); la (IX.83) de la fuente con una errata sin uso; el margen corto de 16 (primer orden);
> T3 y Q4 sin validar con la ley (D16). Lo que queda para su OK: D1–D22 y «Los RF, uno a uno».
>
> **Revisada el 2026-12-13 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 023 … hasta completar la spec»). Las dudas del borrador pasan a decisiones (D1–D22)
> tomadas con el código de la v0.0.97, el núcleo `ogr-core` v0.2.26 y las fuentes de
> `Referencias/Bibliografia` leídas para ello. **Las decisiones van con este documento para su OK**;
> las de fondo, las primeras a revisar: la duda 9 de S06 resuelta con la fuente (**el manual del
> programa de referencia lleva λ y κ cambiados en su tabla 13.1**; N es el volumen específico a
> 1 kPa, D4), el algoritmo (D9), el estado inicial fuera de la superficie (D7), los elementos con
> los que la ley queda validada (D16) y el caso 065 con sus escalones (D15). El cómo, en `plan.md`;
> las tareas, en `tasks.md`. Versiones (D20): **v0.0.98** (A, el motor), **v0.0.99** (B, el
> modelo, el archivo 19, los resultados y el banco), **v0.0.100** (C, la ventana) y **v0.0.101**
> (D, el caso 065 y el cierre). Lo que sigue a la revisión es el alcance revisado; donde el borrador
> no coincida, mandan las decisiones.

## Revisión del 2026-12-13

### Lo que hay hoy en el código (v0.0.97)

- **El contrato de ley** (`engine/reference/laws.py`, spec 008, D1): `integrate(stress, state,
  strain_increment)` → tensión, estado, modo y tangente consistente (3 × 3 en deformación plana,
  4 × 4 en axisimetría), con el estado por punto de ancho fijo por ley. Siete leyes (tipos 0 a 6);
  **las de los tipos 4 a 6 solo en la referencia de Python** (`interface.PYTHON_ONLY`: la variante
  de Rust delega la fase en la referencia, spec 020, D10; 022, D9 y D30).
- **Una ley cuya rigidez depende de la tensión** (Duncan-Chang, spec 022, D30) se declara con
  `stress_dependent`: el solver factoriza la tangente de cada corrección y la primera usa la
  tangente de la variante con incremento nulo, no una matriz de E y ν. Cam-Clay entra igual.
- **El estado inicial**: las tensiones iniciales por punto (`engine/initial_stress.py`, el campo de
  tensiones y la gravedad, spec 002 y 004). Un punto arranca con su estado a cero; **una ley que
  necesite un estado inicial que dependa de la tensión no tiene dónde ponerlo** más que en su
  primer escalón (D7).
- **El banco de ensayos** (spec 022, D12–D15, `engine/laboratory.py`): el punto y la probeta de un
  elemento, con la identidad de los dos a 1e-8; ensayos con nombre, entre ellos **el triaxial a
  volumen constante** (εr = −εa/2 en axisimetría). **La probeta volvía a calcular todas las fases
  anteriores en cada tramo** (coste cuadrático en tramos): con los 30 tramos de un ensayo de la
  ficha, intratable (T2 lo arregla con la reanudación de `analysis`, los mismos números).
- **Las reglas de leyes sin SSR, sin infinitos, sin acoplamiento y sin valores por punto**: las de
  Duncan-Chang (`duncan_chang`), en el motor (`engine/model.py`) y en el modelo (`model/model.py`).
  `VALIDATED` (spec 008, D12) dice con qué elementos y análisis está validada cada ley plástica.
- **Los resultados**: magnitudes de tensión y deformación en el convenio del usuario
  (`results/quantities.py`) y las que necesitan la ley del punto (`NEEDS_LAW`); **ninguna lee el
  estado de un punto** salvo la marca frágil. El modo de cada punto se guarda y la ventana dibuja
  los puntos plastificados (y los residuales con otro color).
- **El archivo** va por la versión 18; el material tiene un campo por parámetro de cada ley.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

**Ninguna ley de estado crítico** en el núcleo ni en OGR Slip2D (equilibrio límite; su `SHANSEP`
usa el OCR como dato, sin regla de flujo). **Nada que pedir a OGR-Core** (D21).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| La línea de consolidación virgen y las de hinchamiento, **v + λ ln p′ = v1** y v + κ ln p′ = vs, con **v1 «specific volume at unit pressure on the virgin consolidation line»** | Potts y Zdravković (1999), vol. 1, ec. (7.35) y tablas 9.3 y IX.4 | págs. 161, 263, 301 |
| La superficie de Cam-Clay modificado (J/(p′MJ))² − (p0′/p′ − 1) = 0, una elipse; asociada | ídem, ecs. (7.37), (VII.9), (IX.53) | págs. 161, 187, 291 |
| El endurecimiento **dp0′/p0′ = v dεv^p/(λ − κ)** | ídem, ecs. (7.38), (VII.12) | págs. 162, 188 |
| La elástica volumétrica **dεv^e = κ dp′/(v p′)**, K = v p′/κ; «K proportional to p′ and v (= 1 + e), although the change in the latter variable is usually small and is sometimes neglected» | ídem, ecs. (7.39)–(7.40), (VII.13), §7.10.3 | págs. 162, 172, 188 |
| **G constante o ν constante**, G = 3(1 − 2ν) v p′ / (2(1 + ν) κ); el ν constante no es conservativo (Zytinski et al. 1978); G = g p0′ como tercera opción | ídem, ecs. (7.51), (VII.20); §7.10.3 | págs. 172–173, 189–190 |
| Los lados húmedo y seco: a la izquierda del estado crítico, dilatancia y ablandamiento, y la superficie actúa de rotura | ídem, §7.9.1, fig. 7.18 | págs. 164–165 |
| **La generalización de Roscoe y Burland (1968)**: q → J, un círculo en el plano desviador (MJ constante) | ídem, §7.9.2 | pág. 167 |
| **La solución cerrada del triaxial drenado** (G = g p0′, ν constante y G constante; v constante en las integrales) **y del no drenado** | ídem, ap. VII.2, ecs. (VII.14)–(VII.36) | págs. 186–195 |
| **El algoritmo de retorno de Borja y Lee (1990)** (las deformaciones plásticas con la dirección del final del escalón; los módulos del principio) y **el de elasticidad variable de Borja (1991)**, con la volumétrica elástica integrada (IX.83) y el endurecimiento exponencial (IX.78) | ídem, ap. IX.2.4 y IX.3 | págs. 290–300 |
| Sus errores con escalones grandes en el triaxial drenado y no drenado (figs. IX.8–IX.11); la sustepping de Sloan (1987), que no se usa (D9) | ídem, ap. IX.3, ap. IX.1 | págs. 258–259, 296–300 |
| **El triaxial drenado de la §9.7.2**: v1 = 1.788, **λ = 0.066, κ = 0.0077**, MJ = 0.693 (M = 1.2), G/p0′ = 100, normalmente consolidado a 200 kPa; la solución «analytical» a εa = 20 %: **q = 390.1 kPa y εv = 5.18 %** | ídem, §9.7.2, tabla 9.3, tabla IX.1 | págs. 263, 290 |
| La implementación de Cam-Clay modificado con elasticidad lineal y el retorno en (Δγ, α) con su tangente consistente | de Souza Neto, Perić y Owen (2008), §10.1, ecs. (10.1)–(10.29) | págs. 403–409 |

**Erratas vistas en la página**: en Potts y Zdravković, la (IX.83) escribe εv^e = (κ/λ) ln(p′f/p′i)
donde va κ/v (la integral de la VII.13; la VII.16 lo trae bien). Ninguna otra en lo usado.

**Lo que no está y se buscó** (2026-12-13): Peric (2006), Borja y Lee (1990), Borja (1991), Wood
(1990), Roscoe y Burland (1968), Roscoe y Schofield (1963): de pago, sin copia local. **No hacen
falta**: Potts y Zdravković traen la ley, la solución cerrada del triaxial (la de Peric, con v
constante en el escalón) y el algoritmo de Borja. Cam-Clay original (duda 3): solo su superficie
(7.36), sin un caso que lo pida.

### Las fichas releídas, y la duda 9 de S06

- **`VER-STR-13`**: el triaxial drenado de un Q8 en axisimetría con N = 1.788, M = 1.2, λ = 0.077,
  κ = 0.0066, G = 20 000 kPa o ν = 0.3; tres ejemplos (normalmente consolidado a 200 kPa;
  p′ = 100 con p0 = 200 y con p0 = 500), 31 y 35 filas; la solución «AN» del manual (Peric 2006, en
  una hoja de cálculo) y las dos de su programa (control de carga y de desplazamiento). La
  reproducción **P14** encontró que la «AN» del manual solo sale con un volumen inicial v0 ≈ 1.684,
  que no sale de sus datos (S06, duda 9).
- **Lo que se encontró** (2026-12-13, `comprobaciones/tabla_del_manual.py`): **la tabla 13.1 del
  manual lleva λ y κ cambiados de sitio**. Sus columnas analíticas son las de la solución cerrada
  de Potts y Zdravković (ap. VII.2), paso a paso con v del principio de cada fila, **con λ = 0.066 y
  κ = 0.0077** (los de su tabla 9.3, con los mismos v1 = 1.788 y M = 1.2 y G/p0′ = 100, que a
  200 kPa son los 20 000 kPa de la ficha) **y N a 1 kPa** (v0 = 1.788 − 0.066 ln 200 = 1.438): las
  cinco tablas, a 0.26–0.43 % en εa y a 0.06–0.6 % en εv (lo que queda es la actualización de v de
  la hoja, que no se publica); con los λ y κ impresos, a un 25–34 %. Las filas de q son las de la
  fuente: q = qcs i/31 (ejemplo 1) y, en los sobreconsolidados, cuatro escalones hasta la
  superficie inicial y 30 de (qcs − qy)/31 hacia el estado crítico, con qcs donde la trayectoria
  corta q = M p′ (a 0.005 kPa de las impresas). **La duda 9 queda cerrada: N es el volumen
  específico de la línea virgen a p′ = 1 kPa**, la definición de la fuente; el «v0 ≈ 1.684» de
  P14 era el efecto de los λ y κ cambiados (las deformaciones de la AN son las de λ − κ y κ menores).
  La reproducción P14 se hizo con los impresos: sus números son de otro material.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 3. Qué modelos; Python y Rust | **Cam-Clay modificado** (`cam_clay`, **tipo 7**), solo; Cam-Clay original fuera (ningún caso lo pide; su (8.5) del catálogo es de otro programa). **Solo en la referencia de Python** (`PYTHON_ONLY`), como las leyes de las specs 020 y 022: no se toca `rust/`; la identidad Python–Rust de RF-7 no se aplica (la ley no está en Rust) | AGENTS.md (una rama `dev/…` la elige ella); los precedentes |
| D2 | — : la ley | La de Potts y Zdravković (1999), **escrita en q** (q = √3 J, M = √3 MJ): **f = q²/M² + p′(p′ − pc) ≤ 0**, asociada; **pc,n+1 = pc,n exp(v Δεv^p/(λ − κ))** (IX.78, de la 7.38); **p′n+1 = p′n exp(v Δεv^e/κ)** (de la VII.16); el corte con **G constante** o con **ν constante**, G = α K, α = 3(1 − 2ν)/(2(1 + ν)) (7.51). G = g p0′ (su tercera opción) **fuera**: ningún caso la pide | La fuente; las dos opciones del borrador y de la ficha |
| D3 | 1. Definición de N; unidades | **N, el volumen específico de la línea virgen isótropa a p′ = p_ref**, con **p_ref un parámetro del material, 1 kPa por defecto** (la definición de la fuente, «at unit pressure», en kPa), **dicho con el resultado y en el informe** (regla 12). El modelo está siempre en kPa (spec 004, D5): el motor recibe p_ref en sus unidades desde la traducción (regla 11), y el mismo ensayo con las tensiones y p_ref en MPa da las mismas deformaciones (un test). Γ no se pide (Γ = N − (λ − κ) ln 2, en la documentación) | La fuente; un solo sitio para la presión de N |
| D4 | S06, duda 9 | **Cerrada** (arriba): **la tabla 13.1 del manual lleva λ y κ cambiados**; su «AN» es la solución cerrada de la fuente con λ = 0.066, κ = 0.0077 y N a 1 kPa. Se anota en S06 y en la ficha; **el caso 065 usa los valores con los que el manual calculó** (λ = 0.066, κ = 0.0077), y lo dice | Regla 6 (se reporta); regla 1 (lo que coincide tiene su razón: la solución de la fuente con los parámetros de la fuente) |
| D5 | 5. Volumen específico | **Un estado por punto**: al empezar, **v0 = N − λ ln(pc0/p_ref) + κ ln(pc0/p′0)** (el punto de la línea de hinchamiento que pasa por pc0 en la virgen, fig. VII.1); **constante dentro del escalón** (la fuente, «over the limits of the integrals the specific volume is constant», pág. 189, y Borja); al final del escalón, **v = vn exp(−Δεv)**, la definición de la deformación volumétrica (dεv = −dv/v) integrada. El manual hacía Δv = −vn Δεv (lineal): la diferencia es de segundo orden en el escalón | La fuente; una actualización que sea una identidad, no un esquema |
| D6 | 6. Lode y deformación plana | **M constante**: el círculo en el plano desviador (la generalización de Roscoe y Burland, la de Borja y Lee), **también en deformación plana**, sin ajustarlo a Mohr-Coulomb. La documentación lo dice con el aviso de la fuente (la resistencia movilizada en deformación plana depende de la forma en el plano desviador, §7.9.2 y §7.12) | Lo que traen la fuente y el algoritmo; Peric (2006, tres invariantes) no está |
| D7 | 7. Estado inicial fuera de la superficie; OCR | **La superficie inicial con el OCR o con la presión de preconsolidación**, una de las dos por material: **OCR = pc0/p′0** en cada punto (la definición de la tabla IX.4 de la fuente y del manual del programa de referencia), o pc0 dado. El estado se fija **en el primer escalón que el punto integra con la ley**, desde la tensión del principio de ese escalón (la inicial, o la de la fase en que el material entra). **Si la tensión queda fuera de la superficie** (con un K0 ≠ 1 y OCR pequeño), **la superficie se agranda hasta pasar por ella** (pc0 = p′0 + q0²/(M² p′0)) **y el punto queda marcado**: el resultado dice, por material, cuántos puntos (RF-6). Con p′0 ≤ 0, el punto no se puede integrar y el motor lo dice con el elemento y la fase (RF-5) | La opción (b) del borrador: la del programa de referencia, pero dicha |
| D8 | 8. Signos | **Dentro de la ley, los invariantes de la fuente en compresión positiva** (p′ = −tr σ/3, εv = −tr ε), convertidos en un sitio (el módulo de la ley, documentado); el desviador sigue en tracción positiva. Un test: una compresión isótropa endurece (pc sube, v baja por la línea virgen con pendiente λ) y una descarga es elástica con pendiente κ | Regla 10 |
| D9 | 4. Algoritmo | **El retorno implícito de Borja y Lee (1990) en su forma de elasticidad variable (Borja 1991)**, como lo escribe la fuente (ap. IX.2.4 y IX.3): la dirección del flujo al **final** del escalón; **la elástica volumétrica y el endurecimiento integrados exactos** con v congelado (IX.78, IX.83 corregida); **el corte**: con G constante, s = sn + 2G Δe^e; con ν constante, **el G secante, Ḡ = α Δp′/Δεv^e** (lo que da la ley hipoelástica si la deformación elástica del escalón es proporcional; → α v p′/κ sin deformación volumétrica elástica). **Un Newton local en (Δεv^p, Δγ)** con su jacobiano analítico desde el tanteo elástico, con la corrección partida a la mitad mientras no baje el residuo; **la tangente consistente** por la función implícita (nuestra derivación; el test la compara con la derivada numérica). **El aviso de la fuente**: el retorno se equivoca con escalones grandes (figs. IX.10–IX.11); es de primer orden en el triaxial drenado, y el caso fija sus escalones (D15). No se hace la sustepping de Sloan (sin tangente consistente) | La fuente; el Newton completo del motor pide la tangente (spec 001, D7) |
| D10 | — : el motor | Como Duncan-Chang (022, D30): **`stress_dependent`**: la primera corrección con la tangente de la variante con incremento nulo (la elástica en la p′ del punto) y cada corrección factorizada. `young` no existe (NaN): nada lo lee para esta ley (D14) | El precedente |
| D11 | RF-8: dominio | **Con p′ ≤ 0 al empezar un escalón, o v ≤ 1 al acabarlo, el punto no se puede integrar** (`ReturnMappingError`, con el elemento y la fase en el mensaje del motor; el motor corta el escalón como con cualquier otra ley, spec 007). Dentro del escalón p′ y pc son positivos por construcción (exponenciales). Un retorno que no converge, igual | No seguir con una rigidez nula o negativa |
| D12 | RF-9: el lado seco | **Un bit nuevo del modo, `DRY` (8)**, cuando el punto plastifica con p′ < pc/2 (a la izquierda del estado crítico de su superficie: ablandamiento). La ventana lo dibuja con otro color, y **el resultado avisa una vez** de que el ablandamiento hace la respuesta dependiente de la malla en un problema de contorno, sin regularizarla | La fuente (§7.9.1); el aviso del manual (T07b §1.1) |
| D13 | 9. SSR | **Se niega con su regla** (`cam_clay`): no hay c ni φ que reducir, y reducir M no tiene fuente aquí | La spec 009 no tiene regla para esta ley |
| D14 | 10. No drenado; con qué no va | **El triaxial no drenado, en el banco**, a volumen constante (εr = −εa/2), **validado contra la solución cerrada de la fuente** (VII.29–VII.30: la trayectoria de tensiones efectivas, exacta con cualquier escalón, porque con Δεv = 0 la relación entre p′ y pc es la de la fuente). **Se niega con su regla (`cam_clay`)**, hasta que un caso lo valide: el acoplamiento de la 019 (no drenado y consolidación), los elementos infinitos (piden E y ν), las variaciones con la profundidad y los valores por punto. **Con agua estática** (spec 010, tensiones efectivas) **funciona**: la ley ve la tensión efectiva | La fuente para el no drenado; «aquí solo se valida drenada» (el borrador) |
| D15 | 2. El caso | **065, `VER-STR-13`**: los cinco ensayos de la ficha (ejemplos 1 y 2 con G y con ν constantes, el 3 con ν), **en control de carga y de desplazamiento** (el 3 solo de desplazamiento: ablandamiento), con las filas de la fuente (31 y 35, D4), λ = 0.066 y κ = 0.0077. **La referencia**: la solución cerrada de la fuente (ap. VII.2, en q; las fracciones parciales de la VII.28 son nuestras y el test las compara con la cuadratura) aplicada en **1000 subescalones por fila con v de D5**: la solución de las ecuaciones de la ley con v variable (su convergencia, comprobada). **La tolerancia, 1 %** en q, εa y εv en todas las filas (εv relativa a su mayor valor absoluto, porque en el ejemplo 3 pasa por cero), **escrita antes de medir el programa en la probeta**, con la estimación a priori del error del retorno (primer orden: un 18 % en εa con un escalón por fila en control de carga, el 1 % hacia 16; `comprobaciones/error_a_priori.py`). **Los escalones se fijan como la malla** (regla 9): el estudio con 1, 2, 4, 8, 16 y 32 subescalones por fila elige el primero que cumple en las nueve variantes. **Dónde se mide**: el punto del banco, con la identidad con la probeta de Q8 (la de la ficha) en la suite en dos variantes con un escalón por fila y, en el estudio, en todas con los del caso. **Comparaciones** (no validación): las columnas «AN» del manual (D4) y las de su programa; y la solución de la fuente de la §9.7.2 (q = 390.1 kPa, εv = 5.18 % a εa = 20 %, con G = g p0′), contra nuestra referencia (no hay G = g p0′ en la ley, D2) | Regla 1: la solución cerrada de la fuente; regla 9 |
| D16 | — : con qué elementos | **`VALIDATED`: T6 y Q8, en deformación plana y en axisimetría.** El caso 065 es un estado homogéneo (Q8 en axisimetría), y **la identidad del punto y la probeta** con T6 y Q8 en los dos análisis (a 1e-8, en la suite) da la misma prueba para los otros tres. **T3 y Q4 fuera**: el flujo del estado crítico es isócoro, y sin un caso de contorno no hay prueba de cómo se comportan (el bloqueo). **Para revisión de la propietaria**: no hay un caso de contorno con esta ley en el índice | Spec 008, D12; regla 8 |
| D17 | RF-4, H2: resultados | **El estado por punto** (pc, v, εv^p y la marca de D7) **y cinco magnitudes nuevas** de un tipo nuevo (`cam_clay`, del estado, solo con un material de Cam-Clay): **la presión de preconsolidación pc**, **el volumen específico v**, **el OCR = pc/p′**, **2p′/pc** (> 1 lado húmedo, < 1 lado seco, = 1 el estado crítico de su superficie) y **εv^p** (compresión positiva); en los nudos por la misma recuperación que las tensiones. **El factor de resistencia**: M p′/q (la línea de estado crítico como resistencia, §7.9.1). **El informe**: N con su p_ref, la definición del OCR, los puntos agrandados por material (D7), los que acaban del lado seco (D12) y la integración en Python | RF-4, H2; regla 12 |
| D18 | — : el banco | **Cam-Clay en el punto y en la probeta** (D15 de la 022), con su estado inicial desde σ0 (D7); la identidad con T3, T6, Q4 y Q8 en los dos análisis; los ensayos con nombre de la 022 valen (el triaxial drenado y el de volumen constante) | El banco de la 022 |
| D19 | — : el archivo | **La versión 19**: el material con `cam_clay` y sus campos (M, λ, κ, N, p_ref, la forma del corte, G, el OCR o pc0), escritos solo si la ley es esa; lee la 18 | Como la 017 y la 018 |
| D20 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.98**, el motor (la ley, el tipo 7, `stress_dependent`, las reglas, la reanudación de la probeta) y sus tests en un punto; **B, v0.0.99**, el modelo, el archivo 19, la traducción, el informe, las operaciones, los resultados y el banco; **C, v0.0.100**, la ventana (Materiales, el modo `DRY`, las magnitudes); **D, v0.0.101**, el caso 065 y el cierre | Como la 021 y la 022 |
| D21 | — : el núcleo | **Nada que pedir a OGR-Core** | Arriba |
| D22 | 11. Casquete común con la 024 y la 026 | **Cada ley el suyo**, por ahora: las funciones de la elástica volumétrica y del endurecimiento quedan en el módulo de la ley, para que la 024 y la 026 las usen si les sirven; la pieza común se decide allí | Sin un segundo uso no hay forma que compartir |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila de la 023 (fase 5) con lo hecho.
- **S06 y la ficha `VER-STR-13`** (fuera del repositorio): la duda 9 cerrada (D4).
- **Las specs 024 y 026**: el banco con Cam-Clay y las funciones de D22.

## Depende de

- Spec 008 (el contrato de ley), 007 (escalones, Newton) y 022 (el banco, `stress_dependent`).
- Spec 002 y 004: la tensión inicial por punto y el modelo en kPa (D3).
- Spec 010 (tensiones efectivas). La 019 (acoplamiento), negada con esta ley (D14).

## Contexto y objetivo

Los modelos de estado crítico describen la arcilla con una superficie de fluencia cuyo tamaño, la
presión de preconsolidación, crece al compactar y decrece al dilatar, y con una rigidez volumétrica
que depende de la tensión y del volumen específico. Cam-Clay modificado es el más usado (Potts y
Zdravković 1999, §7.9) y el que cierra la fase 5 con `VER-STR-13`. Es la base del casquete de los
modelos de suelo blando (026) y comparte la ley de endurecimiento con la 024.

## Usuarios / actores

- **El ingeniero de suelos blandos**, que trabaja con λ, κ, M y el OCR; **el docente**, para quien el
  triaxial de Cam-Clay es un ejemplo clásico.
- **Las specs 024 y 026**; **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero dar λ, κ, M, N y la preconsolidación (o el OCR) y saber sin ambigüedad a
  qué presión está definido N (D3).
- H2: Como ingeniero quiero ver en cada punto la presión de preconsolidación, el volumen específico
  y si el suelo está del lado húmedo o del seco (D17).
- H3: Como docente quiero reproducir los tres triaxiales drenados clásicos y compararlos con la
  solución cerrada (065, el banco).

## Requisitos funcionales (EARS)

**Ley**

- RF-1: EL SISTEMA integra Cam-Clay modificado (D2) con su línea virgen, sus líneas de
  hinchamiento, M, endurecimiento y ablandamiento por εv^p, K = v p′/κ y el corte con G constante o
  con ν constante (uno de los dos), por el retorno de D9.
- RF-2: (Cam-Clay original) **fuera** (D1).
- RF-3: EL SISTEMA define N a p′ = p_ref, un parámetro de 1 kPa por defecto, lo muestra con el
  resultado y da lo mismo en kPa y en MPa con p_ref convertido (D3).
- RF-4: EL SISTEMA guarda por punto pc, v, εv^p y la marca de D7, con su estado inicial de D5 y D7,
  y los da como resultado (D17).

**Estado inicial**

- RF-5: CUANDO un material tiene esta ley, EL SISTEMA fija la superficie inicial con el OCR (= pc0/p′0)
  o con pc0 en el primer escalón del punto, y con p′0 ≤ 0 lo dice con el elemento y la fase (D7, D11).
- RF-6: SI el estado inicial queda fuera de la superficie, ENTONCES EL SISTEMA la agranda hasta él,
  marca el punto y lo dice por material con el número de puntos (D7).

**Cada ley y su uso**

- RF-7: La ley tiene su referencia en Python (y solo ahí, D1), su tangente consistente comprobada
  contra la derivada numérica, su prueba en un punto de Gauss contra la solución cerrada (regla 8,
  065 y el no drenado de D14) y un test de signo (D8).
- RF-8: SI p′ deja de ser de compresión o v sale de su dominio, ENTONCES EL SISTEMA lo dice con el
  elemento y la fase (D11).
- RF-9: CUANDO un punto plastifica del lado seco, EL SISTEMA lo marca (`DRY`) y el resultado avisa
  de la dependencia de la malla (D12).
- RF-10: SI se pide reducción de resistencia con esta ley, ENTONCES EL SISTEMA la rechaza con un
  mensaje (D13); igual con el acoplamiento, los infinitos y los valores por punto (D14).
- RF-11: Cada opción (G o ν constante, OCR o pc0, p_ref) lleva su test que mueve el número (regla 7);
  los textos pasan por `tr()` y las acciones están en un menú.

## Validación numérica

| Caso | Fuente | Qué se compara |
|---|---|---|
| **065, `VER-STR-13`** (D15) | Potts y Zdravković (1999), ap. VII.2, en 1000 subescalones por fila | q, εa y εv en cada fila de los nueve ensayos, 1 %, con los subescalones de su estudio |
| Compresión isótropa y descarga | La ley (7.35), (7.38)–(7.40) | v sigue la línea virgen con pendiente λ y la de hinchamiento con κ |
| Estado crítico | §7.9.1 | Con un corte grande, q/p′ → M sin cambio de volumen (los tres ejemplos) |
| Triaxial no drenado | ap. VII.2.2, (VII.29)–(VII.30) | La trayectoria de tensiones efectivas, a 1e-9 con cualquier escalón (D14) |
| El punto y la probeta | Identidad (022, D15) | Las mismas curvas a 1e-8 con T3, T6, Q4, Q8 en los dos análisis |
| Unidades | Identidad (D3) | El mismo ensayo en kPa y en MPa |
| Tangente | Identidad | La derivada numérica, en las ramas elástica, húmeda y seca, con G y con ν |
| Regla 7 | — | G o ν, OCR o pc0, p_ref mueven el número |
| Comparaciones | El manual (D4) y la §9.7.2 de la fuente | Las columnas «AN» y las del programa; 390.1 kPa y 5.18 % |

## Requisitos no funcionales

- El motor recibe N, p_ref y G en unidades coherentes (regla 11); la conversión, en la traducción.
- Las demás leyes no cambian un bit ni se hacen más lentas: el estado de Cam-Clay solo ensancha la
  tabla de estados de los modelos que la usan.

## Casos límite

- Estado inicial sobre la superficie (OCR = 1), dentro, fuera (D7); tensión inicial no isótropa.
- κ ≥ λ, M ≤ 0, N ≤ 1, p_ref ≤ 0: rechazados con su frase.
- p′ que se acerca a cero o pasa a tracción (D11).
- Un escalón que cruza el estado crítico; pico y ablandamiento en el ejemplo 3 (control de
  desplazamiento).
- Descarga desde el lado seco; recarga hasta volver a la superficie.

## Fuera de alcance

- Cam-Clay original; G = g p0′; M dependiente de Lode (D1, D2, D6).
- El acoplamiento de la 019 con esta ley (D14), la regularización del ablandamiento y la
  localización.
- Los modelos de suelo blando (026) y los casquetes de la 024.

## Criterios de finalización

- [x] Decisiones D1–D22 aprobadas por la propietaria; la duda 9 de S06, cerrada con la fuente y
      anotada en S06 y en la ficha
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] La ley probada en un punto de Gauss contra la solución cerrada (drenada y no drenada)
- [x] 065 dentro de la tolerancia fijada antes de medir, con sus escalones (16 por fila)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; ficha con su «Seguimiento»

## Los RF, uno a uno (2026-12-13)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la ley de D2 con el retorno de D9, G o ν constante | `engine/reference/cam_clay.py`; `test_cam_clay_engine_v0098` |
| RF-2 | Fuera (D1) | — |
| RF-3 | Hecho: N a p_ref (1 kPa por defecto, dicho); kPa y MPa iguales | `test_cam_clay_engine_v0098::TestTheUnits`; `test_cam_clay_model_v0099` (el «decidiendo») |
| RF-4 | Hecho: pc, v, εv^p y la marca por punto; cinco magnitudes | `results/quantities.py`; `test_cam_clay_model_v0099::TestTheResults` |
| RF-5 | Hecho: OCR = pc0/p′0 o pc0, en el primer escalón del punto; p′0 ≤ 0 rechazado | `test_cam_clay_engine_v0098::TestTheInitialState` |
| RF-6 | Hecho: agrandada hasta la tensión, marcada y contada por material | ídem; el informe (`report/info.py`) |
| RF-7 | Hecho, salvo la identidad con Rust (D1): la tangente contra diferencias, la solución cerrada drenada (065) y no drenada, el signo | `test_cam_clay_engine_v0098`; `test_case_065_v0101` |
| RF-8 | Hecho: p′ ≤ 0 o v ≤ 1, el punto no se integra y el motor lo dice | `test_cam_clay_engine_v0098::TestTheInitialState` |
| RF-9 | Hecho: el bit `DRY`, su color y el aviso en el informe | `test_cam_clay_engine_v0098`; `test_gui_cam_clay_v0100` |
| RF-10 | Hecho: el SSR, el acoplamiento, los infinitos y los valores por punto, rechazados con su regla | `test_cam_clay_engine_v0098::TestTheRules`; `test_cam_clay_model_v0099::TestTheRules` |
| RF-11 | Hecho: cada parámetro y opción mueve el número; `tr()` y menús | `TestRuleSeven`; `test_gui_cam_clay_v0100` |

## Dudas abiertas

Ninguna: las once del borrador pasan a D1–D22. Para la revisión de la propietaria, sobre todo D7
(agrandar la superficie y decirlo), D15 (el caso con los λ y κ con los que calculó el manual) y D16
(los elementos).
