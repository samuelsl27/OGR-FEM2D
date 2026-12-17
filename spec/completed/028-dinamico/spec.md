# Spec 028 — Análisis dinámico en el tiempo

> **Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D28 aprobadas; hecha en
> v0.0.124 a v0.0.128, los casos 070 a 074 dentro de tolerancia. Quedan anotados, sin hacer: RF-5 en
> parte (ningún test dinámico con bulones ni juntas). La leyenda de la interpretación sin la
> procedencia de los estados de las specs 023 a 026 (regla 6), arreglada a petición suya en v0.0.129.
>
> **Revisada el 2026-12-15 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 028, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las dudas del borrador (2026-11-23) pasan a decisiones (D1–D28)
> tomadas con el código de la v0.0.123 y las fuentes que ya están en `Referencias/Bibliografia`.
> **Las decisiones van con este documento para su OK**; las de fondo, las primeras a revisar: **una
> sola spec por partes y lo que queda fuera (D1)**; **las fuentes (D2)**: Newmark, Rayleigh y las
> masas, de Zienkiewicz y Taylor (2000), y la impedancia, la reflexión y la cavidad esférica, de
> Jaeger, Cook y Zimmerman (2007), sin las originales; **la inercia como un grupo más del
> `solve_stage` (D4)**, con su Newton, sus cortes y sus leyes; **el contorno absorbente deducido y
> no copiado (D12)**; **la base flexible con su factor 2 a la vista (D14)**; **el campo libre
> elástico (D15)**; y **los casos propios 070–074 (D26)**. El cómo, en `plan.md`; las tareas, en
> `tasks.md`. Versiones (D27): **v0.0.124** (A, el motor), **v0.0.125** (B, los contornos),
> **v0.0.126** (C, el modelo, el archivo 25, los resultados y las operaciones), **v0.0.127** (D, la
> ventana) y **v0.0.128** (E, los casos y el cierre).

## Revisión del 2026-12-15

### Lo que hay hoy en el código (v0.0.123)

- **Nada dinámico**: ni masa, ni densidad, ni velocidad, ni función del tiempo. `engine/model.Stage`
  tiene `duration` (la consolidación de la 019) y `seismic` (las pseudoestáticas de la 020); el
  modelo, `Stage.time` (018) y `consolidation`.
- **La 019 dejó hecho el hueco**: `solver.solve_stage` admite grupos con estado propio, y el
  acoplamiento (`reference/coupling.py`) es uno que recibe **su paso de tiempo antes de cada
  incremento** (`dt` = su parte del factor de carga por la duración), con su tangente y su corte a la
  mitad. La inercia y el amortiguamiento son otro grupo del mismo tipo (D4): el Newton, el criterio,
  la partición, la caída frágil (008, D5 bis) y las estructuras (013–016) sirven sin tocarlos.
- **Las dependencias del borrador están cerradas**: 008–016 (leyes, SSR, agua, fases, vigas, bulones,
  juntas, infinitos), 018 y 019 (tiempo por fase), 021 (Q4 y Q8), 022–026 (leyes). Los cuadriláteros
  que pedía DYN-08 existen; los muelles discretos, no.
- **El motor compilado delega por ley, no por fase**: los grupos (vigas, juntas, acoplamiento) son
  de la referencia para las dos variantes. La masa también (D5): **no se toca `rust/`**.
- **El archivo** va por la versión 24; los menús, sin ninguno dinámico y sin `FUTURE`.

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| La ecuación semidiscreta y la masa consistente, M = ∫ NᵀρN dΩ | Zienkiewicz y Taylor (2000), vol. 1 | ecs. (17.13)–(17.15), pág. 471 |
| Las masas concentradas: escalado de la diagonal, positivas en T6 (3/57 y 16/57) | Ídem, §17.2.4 y Fig. 17.1 | ec. (17.20), págs. 474–475 |
| **Newmark** (GN22): u̇ y ü al final del paso, y el sistema en desplazamientos | Ídem, §18.3.3 | ecs. (18.62)–(18.69), págs. 515–516 |
| Estabilidad incondicional: θ₂ ≥ θ₁ ≥ ½, con γ = θ₁ y 2β = θ₂ | Ídem | ec. (18.52), pág. 512; Fig. 18.13, pág. 531 |
| Rayleigh, C = αM + βK, y su razón modal | Ídem | ecs. (17.16), (17.67)–(17.68), págs. 472 y 490 |
| Frecuencias naturales, (−ω²M + K) a = 0 | Ídem, §17.4 | ecs. (17.22)–(17.27), págs. 477–478 |
| La respuesta de un grado de libertad (el espectro) | Ídem | ecs. (17.64)–(17.65), págs. 489–490 |
| La forma débil de un contorno que radia, C̃ = ∫ Nᵀ(1/c)N dΓ (en el fluido) | Ídem, §19.2.2–19.2.4 | ecs. (19.14)–(19.20), (19.29), págs. 548–550 |
| La onda en 1D, u = f(x − ct) + g(x + ct); σ = ρc u̇; R = (Z₁ − Z₂)/(Z₁ + Z₂) | Jaeger, Cook y Zimmerman (2007), §11.2 | ecs. (11.3)–(11.25), págs. 322–327 |
| c_T = √(G/ρ), c_L = √((λ + 2G)/ρ) | Ídem, §11.4 | ecs. (11.55), (11.57)–(11.58), págs. 333–334 |
| **La cavidad esférica con presión súbita** | Ídem, §11.7 | ecs. (11.130)–(11.144), págs. 349–351 (leída sobre la página) |

**Ninguna de las que pedía el borrador hace falta**: Newmark (1959), Bathe (1982), Lysmer y
Kuhlemeyer (1969), Blake (1952) y Smith y Griffiths (2004) siguen sin estar, y lo que se tomaría de
ellas está en las dos de arriba o se deduce en el plan y se comprueba con una identidad. **No se han
buscado en la red.** Si la propietaria las consigue, se contrastan.

**Las erratas de T10, resueltas** (T00 §3.3) con Zienkiewicz y Taylor:

- ec. 1.4: el término de la masa va **con signo más y sin el Δt** delante de la aceleración (ec.
  18.68: −((1 − β₂)/β₂) ä_n, que es −(1/(2β) − 1) ä_n);
- ec. 2.15: el β₂ sin definir es **el de GN22, 2β**: el error local del paso frente a la aceleración
  lineal es (β − 1/6) Δt² (ä_{n+1} − ä_n) (deducido en el plan), que es su ½Δt²(β₂ − ⅓);
- el arranque de la iteración (ec. 1.14): no se usa; el Newton es el del programa.

**Hallazgos en la documentación** (regla 6):

- **La base flexible de T10 (ecs. 2.25–2.26), F = ρV·v, vale solo si v es el movimiento de
  afloramiento**: con la onda **incidente** hace falta el factor 2 (la superficie libre dobla la
  onda: JCZ, pág. 326). La documentación no dice cuál pide. Aquí se elige y se muestra (D14).
- **La Fig. 17.1 de Zienkiewicz y Taylor da 1/36 y 8/36 para el Q8 escalado**: es la diagonal
  integrada con 2 × 2. Con la masa exacta son 3/76 y 16/76. Se usa la exacta (D6).
- **La ficha de DYN-14** copia una expresión con corchetes sin cerrar: se usa la (11.144) de JCZ, que
  además avisa de una errata de signo en Graff (1975).
- **DYN-10 y DYN-11**: E en kPa y no en MPa (con γ = 20 kN/m³ sale su 62.64 m/s). **DYN-07**: su
  periodo no sale de sus datos. **DYN-08**: su ec. 8.3 lleva mal R y el factor P₀/K.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1. Partir la spec | **Una sola, en cinco partes** (D27). Entra: lineal y **no lineal** (sale del Newton que ya hay), muelles, amortiguadores y masas, funciones del tiempo, movimiento impuesto, absorbente, base flexible, campo libre, atado, historias, frecuencias naturales y espectro. Fuera, D28 | Las dependencias ya están cerradas: no queda motivo para partirla |
| D2 | Las fuentes | **Las dos de la tabla**; las originales, citadas por ellas y no leídas | «No inventes»: cada fórmula, leída sobre la página o deducida en el plan con su identidad |
| D3 | 2. El esquema | **Newmark implícito, γ = ½ y β = ¼ por defecto** (aceleración media), **editables** con 2β ≥ γ ≥ ½; fuera de ahí **se niega** (solo hay estabilidad condicional). Van con el resultado | (18.52); regla 12. Con γ > ½ amortigua las frecuencias altas |
| D4 | — : la inercia en el motor | **Un grupo del `solve_stage`** (`reference/dynamics.py`) con su paso, su estado (velocidad y aceleración) y su tangente, M/(βΔt²) + γC/(βΔt). Cada incremento de la fase es un paso; el Newton usa la tangente consistente; un paso que no converge **se parte en dos** | El mismo camino que la 019: las leyes, las juntas y las vigas sirven sin cambios. Sin fase dinámica, **los mismos bits** |
| D5 | ADR-0001: Rust | **La masa y el amortiguamiento, solo en la referencia**, para las dos variantes, como las vigas y el acoplamiento | Se forman una vez por fase; lo que se repite (los puntos y la factorización) ya es de Rust |
| D6 | 3. La masa | **Consistente por defecto**, integrada exacta (T3 y T6 con la regla de grado 5; Q4 y Q8 con 3 × 3); **concentrada** por escalado de la diagonal, como opción. **ρ = γ/g**, con el peso de cada punto en la fase (el saturado bajo el nivel) y **g = 9.81 m/s²** editable y a la vista. Los revestimientos, su masa y su inercia de giro repartidas en sus nudos; los bulones y las juntas, sin masa, dicho | «We would recommend the use of lumped matrices only as a convenient numerical device» (pág. 475) |
| D7 | 4. El paso de tiempo | **Fijo, el del usuario** (se ajusta para caber un número entero de veces en la fase, y se dice), con el corte a la mitad si no converge. **El error local del paso** (arriba), relativo al mayor desplazamiento, **se calcula y se muestra**; no cambia el paso. El control automático, fuera | Su fuente no está; el estimador sí se deduce |
| D8 | 5. Rayleigh | **Uno por modelo**: α y β dados, o dos frecuencias **en Hz** y una razón. K es **la elástica del principio de la fase** del terreno y de los revestimientos (no la de juntas, bulones ni muelles, que darían amortiguamientos enormes), constante en la fase. Con cero, ninguno | T10 no dice más; con la tangente plástica el amortiguamiento cambiaría con la rotura |
| D9 | 7. Las funciones del tiempo | **Dos formas**: **tabla** (t, valor), lineal entre puntos, que empieza en t = 0, y **armónica**, A sen(2πf(t − t₀) + φ) con su retraso y su número de ciclos (medio ciclo es un pulso). Pasado el final de la tabla: la fuerza y el desplazamiento **se quedan en su último valor**; la velocidad y la aceleración **valen cero**. El tiempo, **el del modelo**, desde la primera fase dinámica | Con las dos se dan todos los casos; lo que pasa al final cambia el número y se dice |
| D10 | El movimiento impuesto | **Aceleración**: el desplazamiento sale del propio Newmark. **Velocidad**: por trapecios, y la aceleración es su pendiente. **Desplazamiento**: la velocidad y la aceleración, por diferencias del paso. No se deriva con la recurrencia de Newmark, que con γ = ½ oscila sin amortiguarse ante un escalón (demostrado en el plan) | T10 §1.4 (4) integra por trapecios; lo demás, nuestro |
| D11 | 6. De estático a dinámico | **Las dos cosas**: la fase dinámica empieza con las tensiones de la anterior; lo que cambia en ella (peso, cargas, excavación) **actúa de golpe** en t = 0⁺; y un apoyo que se suelta **deja su reacción** como fuerza constante. Velocidad cero, la uniforme que se dé, o la del final de la fase dinámica anterior. La aceleración inicial, del equilibrio en t = 0 | DYN-01 (peso de golpe) y T10 §1.4 (1) (reacciones) |
| D12 | El contorno absorbente | **σ = −ρc_L u̇ₙ, τ = −ρc_T u̇ₜ**, deducido de la onda plana (JCZ 11.22 y 11.25) e integrado con las funciones de forma del lado (la forma de (19.29)). La impedancia, **la del elemento de cada lado**: dos materiales no se promedian, porque cada lado es de uno. Opcional, la del medio de detrás (c_L, c_T y γ) | Exacto solo con incidencia normal; se dice |
| D13 | Muelles, amortiguadores y masas | **En los vértices**, por dirección: kx, ky (kN/m por metro), cx, cy (kN·s/m por metro), m (t por metro) | DYN-08; 016 los dejó aquí |
| D14 | 9. La base flexible | El movimiento, **velocidad o aceleración**, entra como la tracción **Z·v si es de afloramiento, 2Z·v si es la onda incidente**, sobre un lado absorbente; el usuario dice cuál es, sin valor por defecto oculto (afloramiento, escrito en el diálogo y en el resultado) | Deducido de JCZ 11.13–11.19; el hallazgo de arriba |
| D15 | 9. El campo libre | Cada lateral vertical lleva **su columna**: los nudos del lado, en una dimensión, con sus materiales, resuelta con el mismo paso, **elástica**, con la base que tenga el modelo (fija, movida o flexible). Al modelo le llega t = σ′ n + Z(u̇′ − u̇). Acoplamiento en un sentido. **Con materiales plásticos, la columna sigue elástica y se dice** | Deducido; es la ec. 2.6 de T10. Se comprueba con la columna sola |
| D16 | 11. El contorno atado | **Entra**: los nudos de dos laterales a la misma cota son el mismo nudo (los alias de la 015). Si la malla no los empareja, **se niega diciendo cuáles** | Barato, y es la otra cara de la identidad del campo libre |
| D17 | 8. El acelerograma | **Nuestra función de tabla**: se lee con el lector del núcleo (`ogr_core.loads`, una columna a intervalo constante) o de dos columnas (t, valor), con su unidad (g, cm/s², m/s²; m/s, cm/s), **convertida una vez** a m y s. Si no empieza en cero, si un tiempo retrocede o si termina con velocidad residual, **se dice** | `SeismicRecord` es del bloque deslizante de Slip2D; nada que pedir al núcleo |
| D18 | Las fases | **La fase dinámica es una más** (`Stage.dynamic`), con su tiempo de final; puede haber varias seguidas: cada una guarda sus campos completos, y así se piden los instantes. Después de una dinámica no hay estática | El mismo modelo del programa de referencia; la 018 y la 019 ya tienen `time` |
| D19 | Lo que no se junta | **Se niega**, diciendo por qué: con consolidación o material no drenado, con contorno infinito, con una fase de SSR dinámica o posterior, y con flujo transitorio. El agua de la fase (presiones y peso saturado) sí; el camino regularizado de la 011 no se usa en ella | Cada par pediría su fuente y su caso |
| D20 | Los resultados | Por fase dinámica: la **velocidad** y la **aceleración** de cada nudo al final, y **los máximos** de cada componente en la fase, en valor absoluto; las **historias** de los puntos declarados, en todos los pasos: u, v, a, σ y ε (interpolados en su elemento); el paso, el esquema, el amortiguamiento y el error local | I05 §4; regla 12 |
| D21 | 10. Frecuencias y espectro | **Entran**: las n primeras frecuencias con su periodo, su forma y su masa participante (`scipy.sparse.linalg.eigsh`, ya instalado), y el **espectro de respuesta** de una historia de aceleración, con la solución exacta del oscilador entre muestras | Con ellas se eligen las dos frecuencias de Rayleigh; DYN-16 compara espectros |
| D22 | Las historias | **Puntos** (x, y) con nombre, y una **línea** que pone de 2 a 10 | I05 §4.1 |
| D23 | 14. El menú | **Dinámico**, entre Agua y Estadística: ajustes, funciones del tiempo, cargas dinámicas, contornos dinámicos, puntos de control, frecuencias naturales | Reglas 2 y 3 |
| D24 | El tamaño del elemento | **Un aviso, no un límite**: cuántos elementos caben en la onda de corte más corta de la mayor frecuencia de las funciones armónicas. La regla de la fuente no está: se da el número y no un umbral | Kuhlemeyer y Lysmer (1973), sin leer |
| D25 | El archivo | **La versión 25**: los ajustes, las funciones, las cargas, los contornos y los puntos; lee la 24. Todo entra en la huella solo si el modelo tiene una fase dinámica | Como siempre |
| D26 | 13. Los casos | **070** (DYN-01), **071** (DYN-02), **072** (DYN-08), **073** (DYN-10) y **074** (DYN-14), contra la solución cerrada y con los datos corregidos; sus tolerancias, **escritas antes de medir** con un prototipo de una dimensión ajeno al programa (`comprobaciones/ondas_1d.py`). **En la suite**: DYN-09, la viga de DYN-03, el estrato sobre base flexible, el campo libre y el atado | Reglas 1 y 9 |
| D27 | Partes | A a E, arriba | — |
| D28 | Fuera | Licuefacción (DYN-18) y amortiguamiento histerético (DYN-12); masa hidrodinámica; filtro y línea base del registro; control automático del paso; método explícito; grandes deformaciones; historias en los revestimientos; DYN-11 y DYN-15 (sin la solución de su fuente), DYN-13 (Miller 1978 no está), DYN-05, -06 y -07 (sin caso propio) y DYN-16 y -17 (solo otros programas) | Sin fuente, sin caso, o specs propias |

## Depende de

- 002 y 007 (motor, Newton y criterio), 008–016 (leyes, agua, fases y estructuras), 019 (el grupo con
  paso de tiempo), 021 (cuadriláteros): todas cerradas.
- El núcleo `ogr_core` v0.2.26, sin cambios: el lector de registros. **Nada que pedir a OGR-Core.**

## Contexto y objetivo

Hasta aquí todo es estático o cuasiestático. En dinámica cuentan la inercia y el amortiguamiento, y
la respuesta es una historia: vibraciones, ondas que viajan y se reflejan en los contornos, sismos.
Esta spec añade la fase dinámica a la secuencia de fases que ya existe.

## Usuarios / actores

- **Ingeniero geotécnico sísmico**: respuesta de un talud, una presa o un túnel a un sismo.
- **Ingeniero de cimentaciones de máquinas y de voladuras**: vibraciones y ondas.
- **Investigador y docente**, que contrastan con soluciones clásicas de ondas y osciladores.

## Historias de usuario

- H1: Como ingeniero quiero aplicar un acelerograma en la base de un modelo, con contornos que no
  reflejen las ondas, y ver la historia de la aceleración en coronación.
- H2: Como ingeniero quiero cargas y movimientos que varían en el tiempo (armónicas, pulsos,
  escalones, tablas) sobre los contornos dibujados.
- H3: Como ingeniero quiero fijar el amortiguamiento y ver con el resultado cada parámetro del
  esquema temporal y del amortiguamiento, porque cambian el número.
- H4: Como investigadora quiero comprobar el periodo de una columna o la respuesta de un oscilador
  contra su solución cerrada.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA resuelve el equilibrio dinámico en deformación plana y en axisimetría con Newmark
  implícito (D3), y muestra γ, β, el paso y el error local con el resultado.
- RF-2: EL SISTEMA forma la masa con ρ = γ/g del peso de la fase, consistente o concentrada (D6).
- RF-3: EL SISTEMA admite fases dinámicas con su duración, una tras otra, después de fases estáticas
  o desde el principio, con velocidad inicial uniforme (D11, D18).
- RF-4: EL SISTEMA integra con el paso del usuario; SI un paso no converge, ENTONCES lo parte, y si
  agota los cortes lo dice con el instante al que llegó (D7).
- RF-5: CON leyes plásticas, vigas, bulones o juntas, EL SISTEMA itera el equilibrio en cada paso con
  el Newton y el criterio de la 007 (D4).
- RF-6: EL SISTEMA aplica Rayleigh por coeficientes o por dos frecuencias y una razón (D8); con cero,
  no hay amortiguamiento oculto.
- RF-7: EL SISTEMA admite muelles, amortiguadores y masas en los vértices, por dirección (D13).
- RF-8: EL SISTEMA admite fuerzas en vértices y lados, y desplazamiento, velocidad y aceleración
  impuestos, en X, en Y o normales al contorno, con una función del tiempo (D9, D10).
- RF-9: EL SISTEMA lee un registro, convierte su unidad en un único sitio y avisa de lo que tenga de
  irregular (D17).
- RF-10: EL SISTEMA ofrece contornos absorbentes con la impedancia del elemento de cada lado, o del
  medio que se dé (D12).
- RF-11: EL SISTEMA ofrece la base flexible (D14), el campo libre (D15) y el contorno atado (D16).
- RF-12: EL SISTEMA guarda las historias de los puntos declarados en todos los pasos, y la velocidad,
  la aceleración y los máximos de cada fase (D20).
- RF-13: EL SISTEMA dibuja y exporta las historias y su espectro de respuesta (D21).
- RF-14: EL SISTEMA calcula las frecuencias naturales del modelo (D21).
- RF-15: El motor recibe elementos, pesos, coeficientes, funciones discretas y lados; no sabe de
  contornos dibujados, registros ni unidades de usuario (regla 11).
- RF-16: SI el modelo junta lo que D19 separa, ENTONCES se niega diciendo por qué.
- RF-17: Un modelo sin fases dinámicas da los mismos bits que antes, y la misma huella.
- RF-18: Cada parámetro nuevo lleva su test que mueve el número (regla 7); los textos pasan por
  `tr()` y las acciones están en el menú Dinámico (reglas 2 y 3).

## Validación numérica

Las tolerancias, de `comprobaciones/ondas_1d.txt`: el error que esa malla y ese paso ponen en una
dimensión, sin el programa, con margen. **No se mueven por ninguna medida.**

| Caso | Ficha | Referencia | Qué se compara y tolerancia |
|---|---|---|---|
| 070 | `VER-DYN-01` | La caída de la columna, de JCZ §11.2 | El periodo, 0.2 %; el mínimo, 0.5 %; la historia entera, 0.5 % del mínimo |
| 071 | `VER-DYN-02` | JCZ (11.11) con imágenes | La meseta, 0.5 %; el periodo, 0.5 %; la media cuadrática de la historia, 5 % (la velocidad salta) |
| 072 | `VER-DYN-08` | El oscilador, deducido y contrastado con un integrador ajeno | 0.5 % del mayor desplazamiento, en las tres variantes |
| 073 | `VER-DYN-10` | El frente que viaja y se refleja (JCZ 11.19) | La llegada, 1 %; los niveles entre frentes, 1 % de U |
| 074 | `VER-DYN-14` | JCZ (11.144) | 1.5 % en media cuadrática y 5 % en máximo, del pico de cada punto |

**Identidades en la suite**: la energía de la vibración libre, constante con γ = ½ y β = ¼; una carga
muy lenta da la estática; masa total exacta y T6 3/57–16/57; el coeficiente de reflexión (Z₁ − Z₂)/(Z₁
+ Z₂) con el medio de detrás; la razón de Rayleigh medida en un modo; DYN-09 (fuerza, aceleración y
desplazamiento, el mismo movimiento relativo); la viga biapoyada (frecuencias y DYN-03); el estrato
sobre base flexible, su amplificación armónica; el campo libre y el atado frente a la columna sola;
el orden 2 en el tiempo; sin fase dinámica, los mismos bits; la ley plástica con inercia despreciable
da la estática.

## Requisitos no funcionales

- **El coste**: en elástico y con paso fijo la matriz no cambia, y se factoriza una vez por fase; el
  tiempo por paso se mide y se anota.
- **El tamaño**: las historias, por punto y paso, 16 números; se mide con un registro de 25 s.

## Casos límite

- Paso grande frente al periodo; elementos grandes frente a la longitud de onda (D24).
- ν = 0 (DYN-01) y ν cercano a 0.5; material sin peso (sin masa: se niega si deja un grado de libertad
  sin masa ni rigidez); elemento casi rígido (DYN-08).
- Junta que abre o desliza durante el sismo; junta que llega a un contorno de campo libre (se niega).
- El eje en axisimetría: u_r = 0, como siempre; el lado del eje no puede ser absorbente.

## Fuera de alcance

D28. La licuefacción pide su ley y el no drenado en dinámico: una spec propia.

## Criterios de finalización

- [x] D1–D28 aprobadas por la propietaria (2026-12-15)
- [x] Todos los RF con su test en verde, y la regla 7 en cada parámetro nuevo (RF-5, en parte: abajo)
- [x] Los casos 070–074 dentro de tolerancia, con su malla y su paso fijados (regla 9)
- [x] Las identidades, en verde y con dientes
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-15)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: Newmark implícito en deformación plana y en axisimetría; γ, β, los pasos y su error en «lo que decide» y en la tabla de cómo se resolvió cada fase | `engine/reference/dynamics.py`, `solver.solve_stage`; `test_dynamics_v0124::TestTheStep`; caso 074 (axisimetría); `translate.dynamic_values`; Interpretar > Dinámico |
| RF-2 | Hecho: ρ = γ/g, consistente o concentrada, y la masa de un terreno cuyo peso no actúa | `TestTheMass`; `test_dynamic_model_v0126::test_the_mass_without_the_weight` |
| RF-3 | Hecho: fases dinámicas tras las estáticas o desde el principio, una tras otra con su reloj; la velocidad inicial; un apoyo liberado deja su reacción | `TestTheStage` (`test_two_stages_are_one`, `test_a_support_let_go_leaves_its_reaction`); `test_the_clock_of_several_stages`; caso 071 |
| RF-4 | Hecho: los pasos del usuario, los menos que caben; el que no converge se parte; sin cortes, dice hasta dónde llegó | `test_a_step_that_does_not_converge_is_halved`; `test_the_steps` |
| RF-5 | **En parte**: con una ley plástica (las dos variantes del motor, a 10⁻⁷) y con vigas, el Newton de la 007 en cada paso. Los bulones y las juntas pasan por el mismo camino (sus fuerzas internas entran como las de cualquier grupo), **pero ningún test dinámico los lleva**: queda para la propietaria si se añade | `test_both_variants_with_a_law`; `test_a_slow_load_is_the_static_one`; `test_the_beam_with_a_sudden_load` |
| RF-6 | Hecho: Rayleigh por coeficientes o por dos frecuencias (la razón medida en un modo); sin él, la energía de la vibración libre constante | `test_the_ratio_of_rayleigh_in_a_mode`, `test_the_energy_of_a_free_vibration`; caso 072 C |
| RF-7 | Hecho: muelles, amortiguadores y masas por dirección en los vértices | `TestTheNodes`; caso 072 B |
| RF-8 | Hecho: fuerzas en vértices, tracciones en lados, desplazamiento, velocidad y aceleración impuestos, la onda que entra; con una función del tiempo | `test_the_three_ways_of_moving_a_support`, `test_the_motions_and_the_loads`; casos 072 y 073 |
| RF-9 | Hecho: un registro de una o varias columnas, su unidad en un único sitio (`RECORD_UNITS`), lo irregular dicho | `TestTheRecords`; `time_function_import`; el diálogo de funciones |
| RF-10 | Hecho: la impedancia de cada lado o la de un medio dado; el coeficiente de reflexión | `TestTheWaveThatLeaves`; casos 073 B y 074 |
| RF-11 | Hecho: la base flexible, el campo libre y el atado | `TestTheWaveThatComesIn`, `TestTheFreeField`; `test_the_tied_laterals` |
| RF-12 | Hecho: las historias de cada paso y la velocidad, la aceleración y los máximos de cada fase, en `/stages/NNNN/dynamic` | `test_dynamic_results_v0126::TestTheFileOfResults`, `TestTheQuantities` |
| RF-13 | Hecho: las historias y el espectro, dibujados y exportados | `TestTheHistories`, `TestTheSpectrum`; `test_gui_dynamic_v0127::TestTheInterpretation` |
| RF-14 | Hecho: las frecuencias naturales, su periodo, la masa de cada modo y su amortiguamiento | `TestTheFrequencies`; `natural_frequencies`; el diálogo |
| RF-15 | Hecho: el motor recibe nudos, pesos, coeficientes, funciones y lados (`engine/dynamic.py`); la traducción, en `model/dynamic.py` | `test_engine_input_v002` (la regla `dynamic`) |
| RF-16 | Hecho: la consolidación, lo no drenado, el flujo transitorio y el contorno infinito, negados con su porqué | `TestItsRules::test_what_does_not_go_with_it`; `TestTheRules` |
| RF-17 | Hecho: toda rama nueva cuelga de una fase dinámica; la suite entera, con los casos 001–069 en sus números; la huella, sin cambio | `TestTheFingerprint::test_out_without_a_dynamic_stage`; la suite |
| RF-18 | Hecho: la regla 7 de cada ajuste; `tr()` y su español; el menú Dinámico | `TestEveryParameterMovesTheNumber`, `test_rule_7_of_each`; `test_gui_dynamic_v0127`; el censo de la ventana |

Las referencias T00 y T10 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); M26 e I05, de la carpeta B.
El borrador de alcance (2026-11-23), con sus catorce dudas, queda en el historial de este archivo.
