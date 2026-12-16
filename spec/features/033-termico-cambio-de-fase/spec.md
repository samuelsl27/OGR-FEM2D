# Spec 033 — Térmico: cambio de fase y leyes de propiedades térmicas

> **Ampliada el 2026-12-16** (v0.0.160, D25–D29, «Incorpóralo aquí»): el original de Côté y Konrad
> (2005): su suelo helado completo, la k_s del cuarzo, Anderson y Tice; 086 rehecho y 087 nuevo, cumplen.
>
> **Cerrada por la propietaria el 2026-12-16** («Apruebo y cierra»): D1–D24 aprobadas; hecha en
> v0.0.156 a v0.0.159 (commit 76a2eef). Quedan dichos, sin hacer: el test de cancelación que compara
> con el reloj fuera del tramo en serie y el banco sin correr (CHANGELOG_v0.0.159).
>
> **Hecha el 2026-12-16** (v0.0.156 a v0.0.159): los
> casos 084 a 086 cumplen con los números del prototipo, escrito antes de medir (en 084 y 085 el error del
> programa es el del prototipo a sus cifras). Lo encontrado: la «compensación de entalpía» de la referencia
> tiene formulación publicada (Tubini et al. 2021); **esa fuente tiene el signo de Q del NCZ cambiado**
> (ecs. 22, 24–26) y otras cinco erratas; «Jame-Newman» es la capacidad por componentes del TM 5-852-6;
> Picard sobre k puede ciclar con Johansen no saturado (D4, ampliada); y tres discrepancias entre las
> fuentes de las conductividades (cuarzo, Lu, de Vries) que dejan fuera esas leyes hasta tener los
> originales (D23). Los números de los casos pasaron de 082–084 a 084–086 (081–083 eran de XFEM).
>
> **Revisada el 2026-12-16 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 033, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»; y, a mitad: «busca las fuentes o dame un listado con título y autor
> para conseguirlas» y «la documentación que consigas guárdala en la bibliografía»). Las seis dudas
> del borrador (2026-12-15, sacado de la 030 por su D1) pasan a decisiones (D1–D24) tomadas con el
> código de la v0.0.155 y **siete fuentes abiertas bajadas ese día** a
> `Referencias/Bibliografia/13_Termico_y_cambio_de_fase/` (anotadas en su `00_LEEME.md`, con lo que
> falta por conseguir). **Las decisiones van con este documento para su OK**; las de fondo, las
> primeras a revisar: **el método (D3, D4)**: la entalpía conservativa con el algoritmo NCZ de Tubini,
> Gruber y Rigon (2021), que es la formulación publicada de lo que la referencia llama «compensación
> de entalpía» y no documenta; **las curvas de agua no congelada (D6)**: lineal, exponencial y tabla;
> **la capacidad por componentes (D7)**, que es la «Jame-Newman» de la referencia leída en el manual
> del Ejército de EE. UU.; **las conductividades (D9)**: Johansen y Côté y Konrad, con la k de las
> partículas dada; **lo que queda fuera por falta de fuente (D23)**: Lu et al. (2007), de Vries, la k
> desde el cuarzo, Anderson y Tice; y **los casos 084 a 086 (D20)**. El cómo, en `plan.md`; las tareas,
> en `tasks.md`. Versiones (D22): **v0.0.156** (A, el motor), **v0.0.157** (B, el modelo, el archivo
> 31, los resultados y las operaciones), **v0.0.158** (C, la ventana) y **v0.0.159** (D, los casos y
> el cierre).

## Revisión del 2026-12-16

### Lo que hay hoy en el código (v0.0.155)

- **El calor de la 029** (`engine/reference/thermal.py`): estacionario y transitorio por el método θ
  (Z&T 18.13), con la capacidad consistente o concentrada (la diagonal escalada de la masa de la 028,
  Z&T 17.20), en T3, T6, Q4 y Q8 y en axisimetría. **La conductividad**, constante o en **tabla k₁(T)**
  iterada por Picard (029, D15), con su anisotropía (k₂/k₁ y ángulo). **La capacidad ρc, constante**
  por material. El balance de cada paso es una identidad de las filas del sistema (029, D19).
- **El modelo** (`model/thermal.py`): `ThermalProperty` (k₁ o tabla, k₂/k₁, ángulo, ρc, fuente,
  temperatura inicial propia, dilatación α de la 030) y `ThermalSettings` (activado, transitorio,
  inicial, θ, concentrada, pasos, crecimiento, tolerancia, pasadas). La traducción por fase, las
  condiciones (temperatura, flujo, flujo en un vértice, convección), las historias y los avisos.
- **Los resultados** (`results/thermal.py`): por fase, la temperatura de cada nudo, el gradiente, el
  flujo y el tensor k de cada elemento, el balance, las historias y, desde la 030, la deformación
  térmica.
- **El archivo** va por la **versión 30** (037).
- **Nada de agua ni de hielo en el calor**: la 029 dejó fuera el calor latente, el agua no congelada
  y las conductividades de estado (029, D26). El agua del terreno (017–019) no llega al calor.
- **El núcleo `ogr_core` v0.2.26 y OGR Slip2D** no tienen nada térmico. Nada que pedirles.

### Las fuentes

Bajadas el 2026-12-16 de copias abiertas, leídas **sobre la página** y anotadas en
`Bibliografia/00_LEEME.md` (§13), con sus erratas:

| Qué | Fuente | Dónde |
|---|---|---|
| **La entalpía del suelo**, h = C_T(T − T_ref) + ρ_w l_f θ_w(T), T_ref = 0 °C | Tubini, Gruber y Rigon (2021) | ecs. (6)–(8), pág. 2543 |
| **La condición de Roe**: la capacidad discreta da h(Tⁿ⁺¹) − h(Tⁿ); con ella, capacidad aparente y entalpía son lo mismo y el esquema conserva la energía | Ídem | ecs. (9)–(11), págs. 2543–2544 |
| **El esquema implícito conservativo**, con la no linealidad solo en la diagonal | Ídem | ecs. (12)–(16), págs. 2544–2546 |
| **El algoritmo NCZ** (Casulli y Zanolli 2010): C₁, C₂, la descomposición de Jordan, las iteraciones exterior e interior, el arranque T⁰ ≤ T* | Ídem | ecs. (17)–(26), pág. 2546 |
| **Picard sobre la conductividad, conservativo en cada pasada** | Ídem | ap. C, ec. (C5), pág. 2556 |
| **La solución de Neumann** (agua pura, un frente) y sus datos | Ídem | ap. E, ecs. (E1)–(E8), tabla E1, págs. 2557–2558 |
| **La solución de Lunardini** (tres zonas, agua no congelada lineal) y sus datos, con ψ y γ publicados | Ídem (como la describe McKenzie et al. 2007) | ap. F, ecs. (F1)–(F8), tablas F1 y 4, págs. 2558–2559 y 2550 |
| **La capacidad aparente** y **las curvas de congelación lineal y exponencial** | McKenzie, Voss y Siegel (2007) | ecs. (4)–(10), págs. 3–4 (copia de autor) |
| **La capacidad por componentes**, C = γ_d(c + w), con el agua 1.0 y el hielo 0.5, y el calor latente volumétrico L = 144 γ_d w | U.S. Army and Air Force (1988), TM 5-852-6 | §2-1 c, ecs. (2-1)–(2-2) (PDF 6); §2-3 b–f (PDF 7–8) |
| **Johansen**: k = k_dry + K_e(k_sat − k_dry); K_e grueso, fino y helado; k_dry natural y de roca triturada; k_sat por la media geométrica | Dai et al. (2019), revisión; Côté y Konrad (2004) | Dai ecs. (1)–(7), PDF 6–7; C&K ecs. (2)–(4) |
| **Côté y Konrad**: K_e = κS_r/(1 + (κ − 1)S_r) y k_dry = χ·10^(−ηn) | Dai et al. (2019); Côté y Konrad (2004); Boulanger-Martel et al. (2018) | Dai ecs. (12)–(13), PDF 9; C&K 2004 ecs. (8)–(9); B-M ecs. (1)–(4), con los rangos de κ |
| **k_sat helado con el agua no congelada**, k_s^(1−n) k_i^(n−θ_u) k_w^(θ_u) | Boulanger-Martel et al. (2018) | ec. (4), pág. 2 |

**Lo que se deduce de esas en el plan, con su comprobación independiente** (`comprobaciones/`):

- **Neumann para el deshielo** (THM-05), con las mismas ecuaciones cambiando los papeles del hielo y del
  agua, comprobada con diferencias finitas sobre la ecuación del calor y la condición de Stefan (la
  forma de Tubini tiene dos erratas, abajo);
- **Lunardini**, deducida de nuevo desde sus condiciones de continuidad y contrastada con los ψ y γ que
  publica la tabla F1 (el primer miembro de su F8 está mal compuesto);
- **la entalpía por nudo** de los elementos finitos: con la capacidad concentrada (la diagonal escalada
  de la 028), Hᵢ(T) = Σ_e m_ie h_e(T), positiva, exacta con temperatura uniforme y diagonal, la
  estructura que pide el NCZ (Tubini ec. 16);
- **las derivadas** de cada curva y de cada capacidad, para el NCZ;
- **el prototipo de una dimensión**, ajeno al programa, que da las tolerancias de los casos antes de
  medir.

**Hallazgos en la documentación** (regla 6):

- **La «compensación de entalpía» de la referencia** (T12 §1.4, «no documentada») **tiene formulación
  publicada**: la forma de entalpía con la condición de Roe (Tubini et al. 2021, ecs. 9–12), que hace
  el frente independiente del paso porque la energía se conserva en cada paso. Lo que la referencia
  dice de ella («el frente no depende del paso», THM-05 «con unos 3 pasos por etapa») es lo que esa
  formulación garantiza.
- **Tubini et al. (2021), erratas**: **sus ecs. (22) y (24)–(26) escriben A + Q donde su (21) da A − Q**: con A + Q el punto fijo no es la solución (sobra 2QT), y el NCZ no converge a Neumann (visto en el prototipo); (E5) escribe erf en B y (E8) erfc; (E7) lleva α_w donde va λ_w; el
  primer miembro de (F8) tiene (T_m − T_f) arriba y abajo; la tabla E1 da c_w y c_i en J m⁻³ °C⁻¹ (son
  J kg⁻¹ °C⁻¹); la tabla F1 llama T_f a la sólidus en su última fila.
- **«Jame-Newman» (T12, ec. 3.23) es la capacidad por componentes del TM 5-852-6** con pesos unitarios
  donde van densidades de masa (T00 §3.3 ya lo sospechaba). La duda 3 se resuelve sin la tesis de Jame.
- **Dos manuales comerciales escriben distinto los factores de forma de de Vries** (g_a = 0.035 + 0.298
  S_r en uno; 0.333 − 0.298(n − θ_w)/n en el otro); **Dai et al. (2019) dan la conductividad del cuarzo
  como 8.8 W/m K** donde T12 dice 7.7, y **el k_dry de Lu con +0.56n** donde T12 dice −0.56n. Sin los
  originales (Farouki 1981, Johansen 1977, Lu et al. 2007; por conseguir) no se programa ninguna de las
  tres (D23).
- **THM-06**: la curva de agua no congelada de su figura 6.3 llega a 1 con un contenido de agua de
  0.3772: es la normalizada (la fracción), no el contenido (la ficha lo sospechaba).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — : el alcance | **El calor latente** con la forma de entalpía conservativa; **el agua no congelada** con tres curvas; **la capacidad por componentes**; **las conductividades de Johansen y de Côté y Konrad**; el agua de cada material **dada** (porosidad, contenido de agua, densidad seca). Lo demás del borrador, a D23 | Son las piezas con fuente en la carpeta y caso que las pida |
| D2 | Las fuentes | **Las de la tabla**; lo demás, deducido en el plan y comprobado por separado | «No inventes» |
| D3 | 1. El método del cambio de fase | **La forma de entalpía** (Tubini ec. 1, con h de la ec. 8) **discretizada de forma conservativa** (su ec. 12): en cada paso, **H(Tⁿ⁺¹) − H(Tⁿ) + Δt[K(Tⁿ⁺¹)Tⁿ⁺¹ − fⁿ⁺¹] = 0**, Euler implícito; la conducción y los contornos, los de la 029. **La entalpía por nudo**, Hᵢ(T) = Σ_e m_ie h_e(T), con **m_ie la capacidad concentrada de la 028 con densidad 1** (la diagonal escalada, Z&T 17.20): positiva y diagonal, como pide la ec. 16. **No se imita la «compensación» de la referencia**: esta es la formulación publicada de lo mismo | Conserva la energía en cada paso sea cual sea Δt (la condición de Roe), que es lo que hace el frente independiente del paso. La capacidad aparente sin esa condición pierde energía (Tubini §2) |
| D4 | — : el solver | **NCZ** (Tubini §3.2, ecs. 17–26): por nudo, **T\*ᵢ el máximo de C_a,ᵢ** (buscado en una rejilla del intervalo de congelación de sus materiales), la descomposición de Jordan, la iteración exterior (linealiza h₂) y la interior (h₁), **arrancando de T⁰ = min(Tⁿ, T\*)**. **La conductividad que depende del estado, por Picard alrededor** (ap. C: cada pasada conserva la energía). **Tolerancia**, la de la 029 (°C), sobre el residuo de cada nudo dividido por su diagonal (el cambio de temperatura que ese residuo pediría); **pasadas**, las de la 029 en cada bucle. **Si el NCZ no converge, la fase se para y se dice** (029, D15); **si Picard sobre k no se asienta** (una ley cuya k salta al helarse en un suelo no saturado puede ciclar, visto en la parte A), **el paso se queda con la k de su última pasada y se dice**: cada pasada conserva la energía y su convergencia no hace falta para un paso conservativo (Tubini ap. C). La prueba de convergencia del NCZ es para volúmenes finitos (matriz de Stieltjes); con elementos cuadráticos no está garantizada: se dice si no converge | Converge con pasos grandes donde Newton cicla (Tubini Fig. 5); su prueba existe (Brugnano y Casulli 2008) |
| D5 | — : la entalpía | **h(T) = C_T(T)(T − T_ref) + ρ_w L θ_u(T)**, **T_ref = 0 °C** (Tubini ec. 8 y pág. 2543). Sin calor latente, h = C_T(T)(T − T_ref). Va con el resultado | La de la fuente; con C_T constante es la integral de la capacidad aparente |
| D6 | 2. Las curvas de agua no congelada | **La fracción no helada f(T) ∈ [r, 1]** del agua del material (la S_w de McKenzie), con θ_u = θ f y el hielo θ(1 − f) (en volumen de agua). Tres: **lineal** (McKenzie ecs. 6–8; Lunardini; la de Tubini E1 para el agua pura): 1 sobre T_f, r bajo T_s, recta entre; **exponencial** (McKenzie ecs. 9–10): (1 − r) exp[−((T − T_f)/w)²] + r bajo T_f; **tabla** (T, f), recta entre puntos y constante fuera (como las de la 029). **T_f = 0 °C por defecto** (el agua pura a 1 atm: Tubini), **r = 0 por defecto**; T_s, w y la tabla, sin defecto. Todos van con el resultado | Las tres con fuente; la exponencial es la «Konrad» de T12 (ec. 3.24) y su ζ, la w de McKenzie |
| D7 | 3. Jame-Newman | **La capacidad por componentes** (TM 5-852-6, ecs. 2-1 y 2-2; Tubini ec. 7 por masas): **C_T(T) = ρ_d c_s + ρ_w θ [c_w f(T) + c_i (1 − f(T))]**, con ρ_d la densidad seca (kg/m³) y c_s el calor específico de los sólidos (J/kg °C); el aire, despreciado (TM; Tubini ec. 7). **O la constante de la 029** (la misma ρc helada y sin helar). El borrador «constante helada y no helada» con un salto: fuera (sin fuente de cómo se pasa de una a otra) | Resuelve las dimensiones de T12 (ec. 3.23) con la fuente: densidades de masa, no pesos |
| D8 | — : el calor latente | **Por material, activado por defecto** cuando el material tiene agua (la física; un defecto que cambia el número, y se dice). **L = 333 700 J/kg por defecto** (Tubini, tabla E1; el TM da 144 Btu/lb = 334.9 kJ/kg y McKenzie 334 000) | Regla 12 |
| D9 | 4. Las conductividades de estado | **Las que pide un caso y tienen fuente**: **Johansen** (k = k_dry + K_e(k_sat − k_dry); sin helar, K_e = 0.7 log₁₀ S_r + 1 grueso para S_r > 0.05 y log₁₀ S_r + 1 fino para S_r > 0.1, **0 por debajo** (la fuente no la da ahí, y se dice); helado, K_e = S_r; k_dry natural (0.135ρ_d + 64.7)/(2700 − 0.947ρ_d) o de roca triturada 0.039 n^−2.2) y **Côté y Konrad** (K_e = κS_r/(1 + (κ − 1)S_r) con κ sin helar y helado; k_dry = χ·10^(−ηn)). **k_sat por la media geométrica**, k_s^(1−n) k_w^n sin helar y **k_s^(1−n) k_i^(n−θ_u) k_w^(θ_u)** helado. **k_s, dada** (la de las partículas, como THM-11). **S_r = θ/n**, el agua y el hielo juntos. **Helado es f < 1** (hay hielo). Las de la 029 (constante y tabla k(T)) siguen. k₂/k₁ y el ángulo, los de la 029 | Dos fuentes concordantes para cada pieza; Lu, de Vries y la k_s desde el cuarzo tienen fuentes en desacuerdo (D23) |
| D10 | 4. ¿La saturación sale del flujo? | **Se da**: por material, **la porosidad n, el contenido volumétrico de agua θ (≤ n) y la densidad seca ρ_d**, constantes en el cálculo. El agua del flujo en el calor, a la **034** (agua y calor), con la curva desde la retención (Dall'Amico et al. 2011, ya en la carpeta) | La 034 es la del acoplamiento con el agua |
| D11 | — : dónde | **Los materiales del terreno**. Los revestimientos siguen con sus propiedades constantes (029); la junta no aísla (029) | Sin caso ni fuente para lo demás |
| D12 | — : el estacionario | **Sin capacidad ni calor latente**; la conductividad que depende del estado, **por Picard** (como la tabla de la 029) | Lo que pide THM-11 |
| D13 | 5. Las constantes | **En los ajustes térmicos**, con su valor por defecto y su fuente, **a la vista con el resultado**: ρ_w = 1000 kg/m³, L = 333 700 J/kg, c_w = 4187 y c_i = 2108 J/kg °C (Tubini, tabla E1, corregida la unidad), k_w = 0.6 y k_i = 2.24 W/m °C (Côté y Konrad 2004, ec. 4: la familia de las leyes de D9). **Constantes**, no dependientes de la temperatura (la tabla de la referencia, de −100 a 100 °C, no tiene fuente aquí) | Regla 12; una sola fuente por constante |
| D14 | — : lo que se niega | **Un transitorio con algún material con agua pide θ = 1 y la capacidad concentrada** (D3): si no, no se calcula y se dice. θ > n, n fuera de (0, 1], T_s ≥ T_f, w ≤ 0, r fuera de [0, 1), una tabla que no crece o con f fuera de [0, 1], una ley sin sus parámetros, la capacidad por componentes sin ρ_d o c_s | Regla 7: θ y la concentrada no pueden ser ajustes que no hacen nada |
| D15 | — : los resultados | Por fase y por elemento, en su centro: **la fracción no helada f, el agua no congelada θ_u y el hielo θ_i** (en volumen de agua); la conductividad ya está (tensor de la 029). En el `.h5`, en el grupo `thermal`. En el catálogo, **«agua no congelada»** y **«fracción helada»**. **El frente** es la isoterma de T_f: se ve en las isolíneas de temperatura y en la fracción helada, y el balance dice el calor latente. Con el resultado: el método (entalpía, NCZ), T_ref, las curvas y T_f de cada material, las constantes, las pasadas | RF del borrador; regla 12 |
| D16 | — : el balance | **El calor almacenado es Σᵢ[Hᵢ(Tⁿ⁺¹) − Hᵢ(Tⁿ)]**, con su **parte latente** aparte; igual a lo que entra por los contornos y las fuentes **a la tolerancia** (la identidad de la 029 se mantiene con la entalpía) | RF del borrador |
| D17 | — : el archivo | **La versión 31**: `ThermalProperty` con el agua, la curva, el calor latente, la capacidad por componentes y la ley de conductividad; `ThermalSettings` con las constantes. Lee la 30. En la huella, solo con el térmico activado (029) | Como siempre |
| D18 | — : la ventana | **Propiedades térmicas** (menú Térmico) con un bloque «Agua y hielo» (agua, curva, calor latente, capacidad, ley de conductividad); **Ajustes térmicos** con las constantes; las magnitudes nuevas en Interpretar | Reglas 2 y 3 |
| D19 | — : las operaciones | Las de la 029 que fijan la propiedad y los ajustes aceptan los campos nuevos; la consulta da las magnitudes nuevas | Lo mismo que la ventana |
| D20 | — : los casos | **084 (VER-THM-05)**: el deshielo de la columna de agua contra Neumann a 10, 50 y 100 días; **085 (Lunardini)**: las tres sólidus de Tubini (−0.1, −1 y −4 °C), la temperatura a las 24 h y el frente, contra F1–F8; **086 (VER-THM-11)**: Côté y Konrad en un punto, sin helar y helado, con los datos de la ficha, contra la forma cerrada. **Las tolerancias de 084 y 085, de un prototipo de una dimensión ajeno al programa, escritas antes de medir** | Reglas 1 y 9 |
| D21 | — : identidades en la suite | Sin agua, los mismos bits; el balance con calor latente a la tolerancia; **con C_T constante y sin latente, lo mismo que la 029 concentrada con θ = 1**; el estacionario igual con y sin latente; las curvas y sus derivadas frente a diferencias finitas; las leyes de Johansen y Côté y Konrad en un punto frente a sus formas; **la congelación del agua pura de Tubini (tabla E1) con pasos de una hora**; el NCZ con Δt grande; la regla 7 en cada opción nueva | Reglas 1, 7 y 8 |
| D22 | Partes | **A, v0.0.156**, el motor (`engine/reference/freezing.py`, la entalpía y el NCZ en `thermal.py`, `docs/motor/termico.md`, las comprobaciones); **B, v0.0.157**, el modelo, el archivo 31, la traducción, el `.h5`, el catálogo, las operaciones y el informe; **C, v0.0.158**, la ventana; **D, v0.0.159**, los casos y el cierre | — |
| D23 | Fuera | **Lu et al. (2007)** (Dai y T12 discrepan en el signo de su k_dry y nadie da sus α y β), **de Vries** y Johansen para turbas (dos manuales comerciales en desacuerdo; ningún caso), **la k_s desde el cuarzo** (8.8 o 7.7), **Anderson y Tice** (sin la fuente; T12 duda del signo), **la curva desde la retención** y **la saturación desde el flujo** (034), **el levantamiento por helada y la α del hielo** (duda 6: sin fuente ni caso; la 030 sigue igual), el aumento de volumen del 9 % al helarse, la capacidad constante helada y sin helar con un salto, el calor latente de vaporización, las sales, la histéresis; **VER-THM-06** (comparación con una numérica de pago leída en figuras), **VER-THM-12** (pide Lu y el cuarzo), EJ-THM-01 y -02 (ejemplos) | Sin fuente o sin caso. Las fuentes por conseguir, en la §13 del `00_LEEME.md` de la bibliografía |
| D24 | — : núcleo y Rust | **Nada que pedir a OGR-Core; `rust/` no cambia** | El calor es de este programa (029, D3) |

**La duda 6** (el hielo y la deformación térmica de la 030) queda en D23: la α de cada material no
cambia con el hielo y no hay levantamiento por helada.

## Ampliación del 2026-12-16 (v0.0.160)

> **Pedida por la propietaria después del cierre** («Incorpóralo aquí»), cuando consiguió **Côté y Konrad
> (2005)** y **Kersten (1949)** (`Bibliografia/13_…`, anotados en el `00_LEEME.md`). El original de Côté y
> Konrad resuelve tres cosas que D23 dejaba fuera por falta de fuente o por fuentes en desacuerdo.

| # | Qué | Decisión | Por qué |
|---|---|---|---|
| D25 | El suelo helado de Côté y Konrad | **Su forma completa** (C&K 2005, ecs. 17–22, pág. 447): con hielo, **la porosidad helada n_f** (el 9 % de aumento de volumen del agua que se hiela: n_f = (n + 0.09(θ − θ_u))/(1 + 0.09(θ − θ_u)), ec. 19) y **la saturación helada S_rf** = (1.09θ − 0.09θ_u)/(n + 0.09(θ − θ_u)) (ec. 22); k_sat(f) = k_s^(1−n_f) k_i^(n_f−θ_u) k_w^θ_u (ec. 18) y K_e con S_rf y κ_f; k_dry con la n sin helar (ec. 28, con la n de la ec. 15). **Solo en la ley de Côté y Konrad**: Johansen sigue con n y S_r, como lo escriben Dai et al. y T12 (su k_sat helado no lleva el 9 %) | Es su modelo; el caso 086 helado no era su forma (hallazgo del 2026-12-16) |
| D26 | La k de las partículas desde el cuarzo | **La de Johansen** (C&K 2005, ec. 27, pág. 448): k_s = 7.7^q · 2.0^(1−q) si q > 0.2, 7.7^q · 3.0^(1−q) si q ≤ 0.2; **q, el contenido de cuarzo** (0 a 1), en las dos leyes, **o** k_s dada, una de las dos (regla 7) | Resuelve el 8.8 de Dai et al.: es 7.7 (cuarzo 7.69) |
| D27 | La curva de Anderson y Tice | **La de C&K 2005, ec. (23)** (pág. 447): ln w_u = 0.2618 + 0.5519 ln S_s − 1.449 ln(−T) S_s^(−0.264), w_u en % de peso, T en °C bajo 0, S_s la superficie específica (m²/g); θ_u = w_u ρ_d/(100 ρ_w) (ec. 24, ρ_w = 1000 kg/m³ como en su ec. 25), **f = min(1, θ_u/θ)**. **La líquidus es 0 °C** (la ecuación no tiene otra) y sin fracción residual: otro valor se niega (regla 7) | Con su signo, w_u baja al enfriar (la duda de T12) |
| D28 | Los casos | **086 rehecho** con D25 (su helado, ahora la forma completa de C&K: lo esperado, calculado de nuevo antes de medir); **087 (VER-THM-12, Johansen)**: la k de Johansen de los cuatro suelos de la ficha con su cuarzo, frente a la forma escrita aparte, al redondeo. Lu et al. (2007), fuera (sin fuente) | Reglas 1 y 8 |
| D29 | El archivo y la versión | **El archivo 32** (`quartz` y `surface` en `freezing`; lee la 31 sin ellos); **v0.0.160** | La 31 ya está publicada |

## Depende de

- **029** (conducción, contornos, tiempo, Picard) y **030** (la deformación térmica, que no cambia):
  cerradas. 028 (la masa concentrada que reparte la entalpía).
- El núcleo `ogr_core` v0.2.26, sin cambios. **Nada que pedir a OGR-Core.**

## Contexto y objetivo

El cambio de fase agua-hielo con su calor latente y su curva de agua no congelada (`TER-CAMBIO`), la
capacidad que depende del agua y del hielo (`OTRO`: Jame-Newman) y las conductividades del suelo helado
y sin helar (`TER-K`). Un frente de congelación o de deshielo avanza despacio porque el agua tiene que
ceder o tomar su calor latente, que en un suelo húmedo es decenas de veces su capacidad (TM 5-852-6,
§2-3 f). El problema numérico es conocido: la entalpía da un salto en el cambio de fase y los esquemas
de capacidad aparente pierden energía o no convergen con pasos grandes (Tubini et al. 2021, §2).

## Usuarios / actores

- **Ingeniero de obras en terreno helado** (congelación artificial, permafrost, cimentaciones en frío),
  que necesita el avance del frente con pasos de días.
- **Ingeniero que estima propiedades**, que quiere la conductividad del terreno desde su porosidad, su
  agua y la k de sus partículas, helado y sin helar.
- **La investigadora**, que comprueba el frente contra Neumann y Lunardini con la malla fijada.

## Historias de usuario

- H1: Como ingeniero quiero dar a cada material su agua y su curva de agua no congelada, y activar el
  calor latente, para ver avanzar un frente de congelación o de deshielo.
- H2: Como ingeniero quiero conductividades y capacidades que dependan del agua y del hielo, cada una con
  su fuente y sus constantes a la vista.
- H3: Como investigadora quiero comprobar el frente contra Neumann y Lunardini y la ley de Côté y Konrad
  contra su forma cerrada.

## Requisitos funcionales (EARS)

**El cambio de fase**

- RF-1: CUANDO un material tiene agua, EL SISTEMA calcula su fracción no helada con la curva elegida
  (lineal, exponencial o tabla) y, con el calor latente activado, lo incluye en la entalpía (D5, D6, D8).
- RF-2: CUANDO un transitorio tiene algún material con agua, EL SISTEMA lo resuelve con la entalpía
  conservativa y el NCZ (D3, D4), y SI θ ≠ 1 o la capacidad no es concentrada, ENTONCES no calcula y lo
  dice (D14).
- RF-3: EL SISTEMA ofrece la capacidad constante y la de componentes (D7), y las conductividades
  constante, en tabla, de Johansen y de Côté y Konrad (D9), cada ley probada en un punto contra su
  fuente antes de usarse en un modelo (regla 8).
- RF-4: EL SISTEMA resuelve el estacionario con la conductividad de estado por Picard (D12).

**Resultados**

- RF-5: EL SISTEMA da por fase y elemento la fracción no helada, el agua no congelada y el hielo, y el
  balance con su parte latente (D15, D16).
- RF-6: EL SISTEMA da con el resultado el método, T_ref, las curvas y sus T_f, las constantes y las
  pasadas, y si la fase no converge lo dice y para (D4, D13, D15).

**Motor y reglas transversales**

- RF-7: El motor recibe por elemento su agua, su curva, su capacidad y su ley, y las constantes; no sabe
  de unidades de usuario ni de diálogos (regla 11).
- RF-8: Cada opción nueva lleva su test que mueve el número (regla 7); sus textos pasan por `tr()` y sus
  campos están en diálogos de un menú (reglas 2 y 3; D18).
- RF-9: Un modelo sin agua da los mismos bits que antes, y la misma huella (D21).

## Validación numérica

Las tolerancias de 084 y 085, del prototipo de una dimensión (`comprobaciones/`), escritas antes de
medir; las de 086, el redondeo (es la ley en un punto). **No se mueven por ninguna medida.**

| Caso | Ficha | Referencia | Qué se compara |
|---|---|---|---|
| 084 | `VER-THM-05` | Neumann (Tubini ap. E, con sus erratas corregidas, para el deshielo) | Los perfiles de temperatura a 10, 50 y 100 días en los 3 m de arriba y la posición del frente |
| 085 | — (Tubini ap. F; McKenzie et al. 2007) | Lunardini (F1–F8, deducidas de nuevo; ψ y γ de la tabla F1) | Las temperaturas a las 24 h y el frente X(t) para las sólidus −0.1, −1 y −4 °C |
| 086 | `VER-THM-11` | Côté y Konrad (2005) por Dai et al. (2019) y Boulanger-Martel et al. (2018) | La conductividad de la arena de Fairbanks y de la arcilla de Healy frente a S_r, sin helar a 20 °C y helada a −5 °C, en los elementos de una columna |

**Identidades en la suite** (D21): sin agua, los mismos bits; el balance con calor latente; con C_T
constante y sin latente, la 029 concentrada con θ = 1; el estacionario igual con y sin latente; las
curvas y sus derivadas; Johansen y Côté y Konrad en un punto; la congelación del agua pura de Tubini con
pasos de una hora; el NCZ con un paso de un día; la regla 7 en cada opción.

## Requisitos no funcionales

- Sin agua en ningún material, el mismo código de la 029 (los mismos bits; D21).
- Nada se pide al núcleo; `rust/` no cambia; Slip2D no cambia.

## Casos límite

- Curva casi vertical (THM-05: sólido total a −0.001 °C): la lineal con T_s = −0.001.
- Temperatura exactamente en T_f; frente más fino que un elemento; paso que salta el frente: la entalpía
  conserva la energía igual (D3).
- Material seco (θ = 0) con calor latente: no hay latente; la ley de conductividad da k_dry.
- Un nudo entre dos materiales con curvas distintas: su C_a puede tener dos máximos y el NCZ perder su
  garantía (D4): si no converge, se dice.
- Una fase estacionaria entre transitorios: no hay (la 029 no la permite).

## Fuera de alcance

D23. El agua y el calor juntos (advección, convección natural, bloqueo de poros por hielo, la saturación
del flujo, la curva desde la retención) son la 034; los contornos especiales, la 035.

## Criterios de finalización

- [x] D1–D24 aprobadas por la propietaria (2026-12-16)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] Cada ley y cada curva, probada en un punto contra su fuente (regla 8)
- [x] Los casos 084–086 dentro de tolerancia, con su malla y su elemento fijados (regla 9)
- [x] Las identidades de la tabla, en verde y con dientes
- [x] Todo texto nuevo con traducción española y todo campo nuevo en un diálogo de un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-16)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la fracción no helada con las tres curvas y el calor latente en la entalpía | `freezing.Curve`, `Water.enthalpy`; `test_freezing_v0156::TestTheCurves`, `TestTheEnthalpy`; casos 084 y 085 |
| RF-2 | Hecho: el transitorio con agua en entalpía por NCZ; θ ≠ 1 o la consistente, negados con el material | `thermal._enthalpy_transient`, `_ncz`; `TestTheIdentities`, `TestNeumann`; `test_freezing_model_v0157::TestTheModel` |
| RF-3 | Hecho: la capacidad constante y por componentes; la conductividad constante, en tabla, Johansen y Côté y Konrad, cada una en un punto | `Water.capacity`, `Law`; `TestTheConductivities`, `test_the_capacity_by_components_is_that_of_the_tm`; caso 086 |
| RF-4 | Hecho: el estacionario con la ley, por Picard | `steady`; `test_the_steady_state_does_not_see_the_latent_heat`; caso 086 |
| RF-5 | Hecho: f, θ_u y θ_i por elemento, en el `.h5` y en el catálogo; el balance con su parte latente | `water_fields`, `results/thermal.py`; `test_freezing_model_v0157::TestTheResults`; `test_gui_freezing_v0158::TestTheInterpretation` |
| RF-6 | Hecho: el método, T_ref, las curvas, las constantes y las pasadas con el resultado; lo que no converge se dice | `freezing_notes`, `translate.thermal_values`, `report/info.py`; `TestTheResults`, `test_a_conductivity_that_jumps_keeps_the_energy` |
| RF-7 | Hecho: el motor recibe `Water` y `Constants` por elemento, sin unidades ni diálogos | `engine/reference/freezing.py`, `ThermalSystem.waters`; `TestTheTranslation` |
| RF-8 | Hecho: la regla 7 en cada campo del agua y en cada constante; los textos en español; los campos en Térmico > Propiedades térmicas y Ajustes térmicos | `TestRuleSeven` (motor y modelo); `test_gui_freezing_v0158` |
| RF-9 | Hecho: sin agua, los mismos bits y la misma huella | `test_without_water_the_same_bits`, `test_without_water_the_constants_do_not_move_it`; la suite entera |

Las referencias T00 y T12 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`). El borrador de alcance
(2026-12-15), con sus seis dudas, queda en el historial de este archivo.
