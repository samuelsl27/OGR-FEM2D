# Spec 036 — Juntas con agua; XFEM con agua, consolidación y dinámico

> **Cerrada por la propietaria el 2026-12-16** («apruebo D1–D22 de la 036»): D1–D22 aprobadas.
>
> **Hecha el 2026-12-16** (v0.0.170 a v0.0.173): **los tres casos cumplen** con sus tolerancias
> escritas antes de medir: el 092 (la meseta
> con la tensión efectiva, conforme a 10⁻¹³ y XFEM a 2·10⁻⁹), el 093 (la onda de corte a través de una
> junta, conforme y XFEM, a 2.6·10⁻³ v₀ como mucho, lo que daba el prototipo) y el 094 (Terzaghi en dos
> capas con la junta XFEM impermeable, 0.19 % de q y 6.5·10⁻⁴ en U). Lo encontrado: **una anomalía**,
> reportada antes de corregirla (regla 6) y **corregida con su OK en la v0.0.173**: el análisis térmico
> separaba las copias de una junta XFEM, que así aislaba del todo (036-12); la «presión uniforme» solo deja quieto un bloque con el agua también fuera (es lo correcto);
> la identidad hidrostática pide ν = 0 con la base sobre rodillos. Lo que queda fuera, en
> `spec/pendientes.md` (036-02 y 036-06 a 036-11).
>
> **Revisada el 2026-12-16 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 036, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las cuatro dudas del borrador (2026-12-15, de la partición de la
> 031, D1) pasan a decisiones (D1–D22) tomadas con el código de la v0.0.169 y con **dos fuentes que ya
> estaban en la carpeta**: de Borst (2017), la clasificación de las interfaces poromecánicas (hasta hoy
> «sin leer»), y la tesis de Wells (2001), cap. 5. **Las decisiones van con este documento para su
> OK**; las de fondo, las primeras a revisar: **la presión del agua dentro de una junta (D2)** es una
> sola, la del terreno a sus dos lados (de Borst 2017, §3.1), para **las juntas conformes de la 015 y las
> XFEM a la vez**: deja de ser un error y la junta trabaja en efectivas; **con consolidación (D4)**, la
> junta XFEM es impermeable como la conforme de la 019 (D13), por la base de copias; **con dinámico
> (D6)**, la masa de un elemento cortado es la de sus partes (Wells 2001, ec. 5.23, en la base de
> copias); **los drenes salen** a una spec del agua (D9); y **los casos 092 a 094 (D15)** tienen
> solución externa: el plano de debilidad con presión de poro, la onda de corte a través de una junta y
> la columna de Terzaghi partida por una junta impermeable. Versiones (D21): **v0.0.170** (A, el motor),
> **v0.0.171** (B, el modelo, la traducción y lo que se dice), **v0.0.172** (C, los casos y el cierre).

## Revisión del 2026-12-16

### Lo que hay hoy en el código (v0.0.169)

- **Ninguna junta admite agua.** El motor niega cualquier elemento junta en una fase con presiones
  (`joint_water`: «la presión del agua dentro de la junta es de la fase 4», 015, D7). La razón es la
  buena: el terreno lleva la fuerza de su presión de poro, ∫Bᵀm p dV (010, D1), y en las caras de la
  junta esa fuerza queda sin nada que la equilibre. **Las juntas sí admiten la consolidación** (019,
  D13): una junta entre elementos acoplados es impermeable (cada cara con su presión) y una con ley
  plástica junto a un elemento acoplado se niega (`joint_coupled`), siempre que la fase no lleve además
  presiones del agua de la 010; y **el dinámico** (028, D4: «las leyes, las juntas y las vigas sirven
  sin cambios»), aunque ningún test dinámico lleva juntas (028-01).
- **Las juntas XFEM (031)** se niegan con agua, con dinámico, con consolidación y con deformación
  térmica (`_xfem_stage_problems`, «out of spec 031 (D1; the draft 036)»). La base de copias (031, D2)
  hace que un elemento cortado sea un conjunto de puntos normales, así que Rust no cambia; pero **lo que
  se monta en Python por elemento supone el número fijo de puntos de su regla**: el peso por punto de la
  fase (`stage_load`), la fuerza del agua (`pore_force`), la fuerza de la excavación con agua, el
  equilibrio inicial (`initial_balance`), la densidad y los módulos del dinámico (`dynamic.densities`,
  `wave_moduli`, el registrador), la masa (por la conectividad del elemento entero), el acoplamiento
  (Q, H y S por elemento entero, la presión en sus esquinas) y, en el modelo, las presiones por punto
  (`water.py`, `cracks.py`, `flow.point_pressures`: `g // per`).
- **El flujo (017, 018)** se resuelve en el núcleo sobre la malla sin copias: las copias de un nudo que
  parte una junta conforme son un nudo del flujo («la junta no corta el agua», 017, D17). Las copias de
  una junta XFEM no se unen todavía (`flow.canonical_nodes` solo mira `mesh.copies`, las de la 015).
- **Los drenes** (`DREN`) no existen en ninguna spec.
- **No se le pide nada al núcleo**: el flujo sigue siendo suyo y la malla que recibe es la de siempre.

### Las fuentes

| Fuente | Dónde | Qué da |
|---|---|---|
| **de Borst (2017)**, «A classification of poromechanical interface elements», J. Model. Mech. Mater. 1(1) | `08_Juntas_e_interfaces/`, versión aceptada (White Rose); pág. = PDF − 1 | **La junta en un medio saturado**: σ⁺·n = t_d − p n (ec. 31); la forma débil con ∫⟦η⟧·(t_d − p n) dΓ (ec. 32) y **la fuerza interna ∫B_dᵀ(t_d − p n) dΓ con una sola presión, continua a través de la junta** (§3.1, ecs. 39, 47–48), en la que t_d es la tracción de la ley (efectiva); **con dos presiones (doble nudo de presión), la junta no lleva presión: ∫B_dᵀ t_d dΓ** (§3.2, ec. 70), «an anomaly», y la hipótesis más simple para la presión dentro, la media lineal de p⁻ y p⁺ (pág. 13); **en el XFEM, la presión partida a los dos lados por una función de Heaviside** da la presión discontinua (pág. 2, refs. [10, 12]); con una presión independiente dentro de la junta, la fractura hidráulica (§3.3, fuera) |
| **Wells (2001)**, tesis, cap. 5 | `12_XFEM_y_discontinuidades/`, pág. = PDF − 12 | **La masa consistente con el enriquecimiento**, ec. (5.23): ∫ρNᵀN sobre Ω y sobre Ω⁺ en los bloques de (a, b); las ecuaciones del movimiento (5.18), (5.21). En la base de copias (031, D2) es ∫ρNᵀN sobre cada parte con sus copias (el mismo cambio de base) |
| Jaeger, Cook y Zimmerman (2007) | la carpeta 04 | El plano de débil (3.28), con la tensión efectiva: el caso 092. La onda plana y su impedancia σ = ρcv (11.9), (11.22), (11.25): el caso 093 |
| Zienkiewicz y Taylor (2000) | la carpeta 01 | El agua del terreno (4.44)–(4.46) (la 010) y Biot (§19.3) con el T6/C3 (la 019); la masa (17.15) y su diagonal escalada (17.20) (la 028) |
| Las de la 031 (Belytschko et al. 2001, Daux et al. 2000, Moës et al. 1999) | la carpeta 12 | La base de copias, las partes y sus subtriángulos |

**No conseguidas, y no hacen falta** con estas decisiones: Khoei, Vahab, Haghighat y Moallemi (2014),
el medio poroso enriquecido (de Borst 2017 da las dos formulaciones que se usan y nombra la del XFEM); y
las fuentes de los drenes (Barron 1948, Hansbo 1981), que salen con ellos (D9).

### Las fichas releídas

- **VER-XFM-11 a -15** comparan el mismo modelo con juntas XFEM y con juntas convencionales de la
  referencia; **ninguna da la geometría completa** (cotas, buzamientos, espaciados, permeabilidades y
  propiedades de las juntas: «[NO DOCUMENTADO]»), así que no se pueden reproducir (D16), como las 01–10
  en la 031 (D22).
- **XFM-12** lleva su junta con «Pressure from Groundwater Analysis: No» (la junta sin la presión del
  agua): aquí la junta siempre la lleva (D2); se anota como diferencia.
- **XFM-13** pide los drenes (`DREN`): fuera (D9).
- **XFM-15** tiene una incoherencia (el texto da 2.5 MPa a la variante sin deslizamiento y la figura
  la rotula «c = 0.0 MPa») y no da ni la frecuencia ni las rigideces; su física (una junta que desliza
  limita lo que pasa a la cabeza) es la del caso 093, con su solución.

### Lo que recoge de `spec/pendientes.md`

036-00 a 036-04 (el bloque entero), **015-xx «fase 4» en lo que es la presión en la junta** (D2),
031-03 (XFEM con agua, consolidación y dinámico) y, en parte, **028-01** (el dinámico con juntas: el
caso 093 lo lleva). Deja abiertos 036-02 (los drenes, D9), 036-05 y los de la 031 que no son del agua.

### Decisiones

dB17 es de Borst (2017); W01, Wells (2001); JCZ, Jaeger, Cook y Zimmerman (2007); Z&T, Zienkiewicz y
Taylor (2000).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | El alcance | **Entra**: la presión del agua dentro de las juntas, conformes y XFEM, en las fases con agua (010, 017, 018, 020) y en el SSR (D2, D3); las juntas XFEM en las fases con agua sin acoplar (D5), acopladas (019; D4) y dinámicas (028; D6). **Fuera**: los drenes (D9); el flujo a lo largo de la junta y una presión propia dentro de ella (dB17 §3.3, la fractura hidráulica); la junta «seca» (D3); la junta plástica junto a un elemento acoplado (019, D13, sigue negada); XFEM con deformación térmica, axisimetría, cuadriláteros, bulones, infinitos, probabilístico y propagación (lo de la 031, sin cambios); contornos que absorben, de campo libre o con entrada sísmica sobre el lado de un elemento cortado (D6) | Lo que tiene su fuente en la carpeta y un caso con solución; lo demás pide fuentes o el núcleo |
| D2 | Duda 1: la presión en la junta | **Una sola presión, continua: la del terreno** (dB17 §3.1). La fuerza de la junta pasa a ser ∫B_dᵀ(t_d − p n) dΓ (dB17 ec. 48), con t_d **la tracción de su ley, en efectivas**, y −p n, la del agua. La presión de cada punto de la junta, **la media de la de sus dos caras**, cada una **el campo de su elemento en ese punto** con las presiones por punto de la fase (constante en el T3; el plano por sus tres puntos en el T6; en una parte de un elemento cortado, la media o el plano de los puntos de la parte, como su tensión en la 031, D8): con el campo continuo, la presión del terreno; donde el agua cambia de un material a otro, la media de los dos lados (dB17 pág. 13: «a linear interpolation between p⁻ and p⁺ being the simplest possible hypothesis»); una junta con una sola cara de terreno (la de un revestimiento, 016), la de esa cara. **En el motor, como carga de la fase en totales** (la de la 010 para los elementos), integrada con la regla de Newton-Cotes de la junta (015, D2; 031, D6): el número lo calcula el motor con lo que recibe (regla 11). **Las tracciones de la junta son efectivas** (como sus tensiones iniciales ya lo eran: la media de σ′·n de sus caras, 015, D5) y se dice. Con una presión uniforme el terreno con la junta no se mueve (la identidad del parche) | Es el principio de las tensiones efectivas en la junta, con la presión que tiene la roca a sus lados; la única con fuente que no añade grados ni datos |
| D3 | — : la junta «seca» | **No se ofrece** (la junta con su ley en totales, sin agua, como la «Pressure from Groundwater: No» de la referencia, XFM-12): no tiene fuente en la carpeta, y su estado inicial pediría convertir las tensiones efectivas en totales solo para ella | Regla 1; se anota (pendiente) |
| D4 | Consolidación (019) con XFEM | **La junta XFEM es impermeable, como la conforme** (019, D13): la presión del exceso va en las esquinas de cada parte, con sus copias, así que es discontinua a través de la junta (dB17 §3.2 y pág. 2: en el XFEM, la presión partida por la Heaviside). La junta no lleva el exceso (dB17 ec. 70) y **una junta XFEM con ley plástica junto a un elemento acoplado se niega** (`joint_coupled`, extendida a los tramos). Q, H y S de un elemento cortado, **parte a parte con los puntos de la parte** (3 por subtriángulo: exactos para Q y S, de grado 2, y para H, constante). El exceso en los puntos y en los nudos intermedios, de las esquinas de su parte. La presión del agua de la fase (la 010 bajo el exceso), en la junta como D2 | La misma regla para las dos clases; la base de copias la da sin código nuevo de presión |
| D5 | Agua sin acoplar (010, 017, 018, 020) con XFEM | **Las presiones y los pesos de cada punto de un elemento cortado, en su sitio**, como los de cualquier punto (031, D12): el nivel freático, las piezométricas, la constante, r_u, las grietas de tracción y el flujo. **El flujo** sigue en la malla sin copias: **las copias XFEM son un nudo del flujo** (017, D17: la junta no corta el agua) y la altura en un punto, lineal en el triángulo del flujo que lo tiene. El SSR con agua y XFEM, el de siempre (031, D15) | Lo de la 010 y la 017 sin cambiar su regla; el núcleo no se toca |
| D6 | Duda 3: dinámico (028) con XFEM | **La masa de un elemento cortado, la de sus partes**: ∫_parte ρNᵀN dV con las copias de la parte (W01 ec. 5.23 en la base de copias), integrada con **la regla de la masa de la 028 (la quíntica) llevada a cada subtriángulo** (exacta con lados rectos, como D6 de la 028); **concentrada**, la diagonal escalada por parte (Z&T ec. 17.20 con cada parte como un elemento). La densidad de un elemento con pesos por punto, su media por los pesos de sus puntos. **El paso crítico no aplica**: la 028 solo admite Newmark incondicionalmente estable (Z&T ec. 18.52), así que una astilla no limita el paso. El amortiguamiento de Rayleigh con la rigidez elástica del principio de la fase, que ya integra los puntos de los cortados. **Un contorno que absorbe, de campo libre o con entrada sobre el lado de un elemento cortado: error** (su reparto por partes no tiene caso; pendiente) | La fuente está y el cambio de base es exacto; lo de los contornos pediría su propio caso |
| D7 | Lo que se sigue negando con XFEM | La deformación térmica (030), con su mensaje («out of spec 036»); lo demás de la 031, D1 | Sin fuente ni caso en esta spec |
| D8 | El dinámico con juntas conformes | **Ya funcionaba** (028, D4); esta spec le pone su caso (093, con la junta conforme y la XFEM) | 028-01 |
| D9 | Duda 2: los drenes | **Fuera, a una spec del agua**: no son XFEM; piden un contorno interior que la malla siga, condiciones en el flujo transitorio del núcleo y en el acoplado, y su fuente (Barron 1948; Hansbo 1981, no están). Queda 036-02 | No inventar |
| D10 | El motor | Lo de A1–A6 del plan: la fuerza del agua de las juntas (D2) en `stage_load`; `pore_force`, el peso por punto, la excavación con agua, `initial_balance` y la fuerza del exceso congelado, con los puntos de los cortados; el acoplamiento por partes (D4); la masa, la densidad, los módulos y el registrador por partes y por puntos (D6); las negativas que quedan (D7, D6). **Rust no cambia**: todo esto es Python, el mismo para las dos variantes (Rust = referencia) | La frontera del ADR-0001, como la 031 |
| D11 | El modelo | Las presiones por punto con el elemento de cada punto (no `g // per`); las copias XFEM, un nudo del flujo; ni dato ni ajuste nuevo, así que **el archivo no cambia de versión** (34) | Lo mínimo |
| D12 | Regla 12: lo que se dice | Con juntas y agua en alguna fase, la nota de los valores que deciden: «la presión del agua en las juntas: la del terreno a sus dos lados, su media donde difiere (de Borst 2017, §3.1); sus tracciones, efectivas»; con juntas XFEM en una fase acoplada, «impermeables, como las conformes». En el informe, lo mismo | No es una opción, pero cambia el número |
| D13 | Los resultados | **Sin datos nuevos en el `.h5`**: σn de la junta es efectiva (como la tensión del terreno, 010) y lo dicen la tabla, el gráfico y la ayuda. Guardar p en cada punto de junta, pendiente | Lo mínimo; la presión del terreno ya se ve |
| D14 | La ventana | **Sin controles nuevos**: la ayuda (el tema de las juntas) dice lo que se admite y que σn de la junta es efectiva; la tabla de la junta, sin cambios (la nota de D12 lo dice con el resultado) | No hay opción nueva (regla 3 sin acción nueva) |
| D15 | Duda 4: validación | **092** (JCZ 3.28 con la tensión efectiva): la columna del 031/082 (STR-27: roca elástica, junta Mohr-Coulomb c = 0, φ = 30°, σ₃ en los lados, desplazamiento arriba) con **una presión de poro constante p** en la roca y la junta; la meseta, **σ₁ − σ₃ = 2μ(σ₃ − p)/[(1 − μ cot β) sin 2β]**, con la junta conforme y con la XFEM, y la tolerancia de su caso (0.5 %). **093** (la onda plana, JCZ 11.9–11.25, y la junta de rigidez finita, deducida): la columna de corte de la 028 (073) con una junta horizontal a media altura y la cabeza absorbente, la base con una velocidad en rampa: **(a)** junta elástica, la velocidad transmitida v_t(t) = v₀(1 − e^{−2k_s t/Z}) convolucionada con la rampa; **(b)** junta Mohr-Coulomb φ = 0 con c < Z v₀, **v_t = c/Z**; **(c)** c > Z v₀, v_t = v₀; conforme y XFEM; tolerancias del prototipo de una dimensión, escritas antes de medir. **094** (Terzaghi, la de la 019): la columna del 048 con **una junta XFEM horizontal impermeable** a una altura que no es la mitad, drenada arriba y abajo: dos capas de Terzaghi con su camino de drenaje, y el cierre de la junta q/k_n en el instante; con la junta conforme por los lados, lo mismo. **Identidades** (suite): la presión uniforme no mueve una columna con junta (T3, T6, oblicua, en X), conforme y XFEM; con una presión hidrostática (T6), σ′n de la junta horizontal = la σ′_v del terreno; la junta XFEM por los lados = la conforme con agua, acoplada y dinámica; la masa de un elemento cortado suma ρA y la de una junta no instalada es la del elemento sin cortar; Rust = referencia. Tolerancias escritas antes de medir (T1) | Cada pieza contra algo externo; lo que la carpeta da |
| D16 | Los VER-XFM | Sus fichas 11–15 reciben su «Seguimiento»: qué hace hoy el programa, qué no se puede reproducir y por qué, y la diferencia de XFM-12 (D3) | Regla 1 |
| D17 | Rendimiento | La fuerza del agua de las juntas se calcula **una vez por fase** (como la de los elementos); el acoplamiento y la masa por partes, una vez por fase. Sin umbral nuevo | Como la 031 (D19) |
| D18 | Casos límite | Los de abajo, uno a uno | — |
| D19 | Regla 7 | No hay opción nueva; **la presión de la junta mueve el número** (con y sin agua; y, en el 092, con p = 0 la meseta es la del 031) | — |
| D20 | La ayuda | El tema de las juntas y los del agua, la consolidación y el dinámico, con lo que se admite y lo que no | Regla 2 |
| D21 | Partes y versiones | **Tres partes en `main`** (no tocan `rust/`): **A, v0.0.170**, el motor (D2, D4, D6, D7, D10) con sus identidades; **B, v0.0.171**, el modelo, la traducción, las notas, el informe, la ventana y la ayuda (D5, D11–D14, D20); **C, v0.0.172**, los casos 092 a 094, `docs/motor/`, las fichas y el cierre | La ventana no tiene controles nuevos: va con B |
| D22 | Lo que queda fuera | A `spec/pendientes.md`: los drenes, la junta seca, el flujo y la presión propia en la junta, la presión media con juntas plásticas acopladas, los contornos dinámicos sobre un cortado, XFEM con deformación térmica, p en el `.h5` | El registro |

### Consecuencias en el resto del proyecto

- `docs/motor/juntas.md`, `docs/motor/xfem.md`, `docs/motor/agua.md`, `docs/motor/entrada.md` (las
  reglas `joint_water` y `xfem`), `docs/motor/consolidacion.md` y `docs/motor/dinamico.md`.
- `spec/pendientes.md`: lo resuelto y lo nuevo (D22); `plan_de_desarrollo.md`, la fila de la 036.
- Las fichas VER-XFM-11 a -15 y VER-DYN de la 073, en su «Seguimiento».

## Depende de

- **Spec 031** (la junta XFEM y la base de copias) y **015** (la junta, su ley y su regla de
  integración).
- **Specs 010, 017–020** (el agua, el flujo, la consolidación, el SSR) y **028** (dinámico).

## Contexto y objetivo

Un macizo con juntas casi siempre tiene agua, y la junta es donde la presión del agua pesa más en la
resistencia: el rozamiento depende de la tensión normal efectiva. Hasta hoy el programa no dejaba poner
agua en un modelo con juntas, y las juntas XFEM no admitían agua, consolidación ni dinámico. Esta spec
pone la presión del agua dentro de las juntas (de Borst 2017) y extiende la junta XFEM a esas fases sin
cambiar su cinemática (la base de copias de la 031).

## Usuarios / actores

- **Ingeniero de rocas y de taludes**, con juntas y agua, con su SSR, y con sismo.
- **El motor**, con la fuerza del agua en las juntas y los elementos cortados en todas las fases.

## Historias de usuario

- H1: Como ingeniero quiero un talud con juntas (conformes o XFEM) y agua, con su SSR, y que la junta
  deslice con la tensión efectiva.
- H2: Como ingeniero quiero la respuesta sísmica de un macizo con juntas XFEM.
- H3: Como ingeniero quiero la consolidación de un terreno cortado por juntas XFEM.

## Requisitos funcionales (EARS)

**El agua en la junta**

- RF-1: MIENTRAS una fase tenga presiones del agua, EL SISTEMA pone en cada junta activa la presión del
  terreno a sus dos lados (su media donde difiere) y su ley trabaja en efectivas (D2), en conformes y
  XFEM.
- RF-2: EL SISTEMA dice, con el resultado, que la presión de la junta es la del terreno y que sus
  tracciones son efectivas (D12, D13).

**XFEM**

- RF-3: EL SISTEMA calcula con juntas XFEM las fases con agua sin acoplar, con el flujo del núcleo
  (las copias, un nudo del flujo) y el SSR (D5).
- RF-4: EL SISTEMA calcula con juntas XFEM las fases acopladas, con la junta impermeable (D4); SI una
  junta XFEM con ley plástica toca un elemento acoplado, ENTONCES lo niega diciendo por qué.
- RF-5: EL SISTEMA calcula con juntas XFEM las fases dinámicas, con la masa de las partes (D6); SI un
  contorno que absorbe, de campo libre o con entrada cae sobre el lado de un elemento cortado, ENTONCES
  lo niega.
- RF-6: SI una junta XFEM coincide con una deformación térmica, ENTONCES EL SISTEMA lo niega (D7).

**Motor y reglas transversales**

- RF-7: El motor calcula la presión de las juntas con lo que recibe (regla 11); Rust = referencia.
- RF-8: Los textos nuevos pasan por `tr()` con su traducción española (regla 2); no hay acción nueva.

## Validación numérica

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| **092**, plano de debilidad con presión de poro | Jaeger (1960) en JCZ §3.5, ec. (3.28), con la tensión efectiva | La meseta de la reacción, conforme y XFEM, con la tolerancia del 031 (0.5 %) |
| **093**, onda de corte a través de una junta | La onda plana, JCZ (11.9)–(11.25); la junta de rigidez finita y la que desliza, deducidas | La velocidad de la cabeza en la ventana antes de los reflejos, conforme y XFEM |
| **094**, Terzaghi con una junta XFEM impermeable | Terzaghi, la del caso 048 (019) | El exceso en las dos capas y el asiento, más el cierre q/k_n |
| Presión uniforme con junta | — (identidad) | Sin desplazamiento; σ′n de la junta, la de sin agua |
| Presión hidrostática con T6 | — (identidad) | σ′n de la junta horizontal = σ′_v del terreno |
| XFEM por los lados | — (identidad) | = la junta conforme con agua, acoplada y dinámica |
| Masa de los cortados | — (identidad) | Suma ρA; sin la junta instalada, la del elemento entero |
| Referencia y Rust | — (identidad) | Los mismos resultados hasta el redondeo |

## Requisitos no funcionales

- `rust/` y el núcleo sin cambios; el archivo, en la versión 34.
- La presión de la junta, una vez por fase (D17). Sin dependencias nuevas.

## Casos límite

| Caso | Qué hace (decisión) |
|---|---|
| Junta entre dos materiales con agua distinta (uno seco) | D2: la media de las dos caras |
| Junta con una cara de revestimiento (016) | D2: la presión de la cara de terreno |
| Junta no instalada en una fase con agua | Sus copias son un nudo: su fuerza se anula sola; no se calcula |
| Junta cuya cara se excava | La junta sale (015, D7) y con ella su presión |
| Presión que cambia entre fases | Carga de la fase en totales (010) |
| Junta conforme o XFEM en un SSR con agua | La misma presión en cada prueba (la del agua no se reduce) |
| Junta XFEM plástica junto a un acoplado | Error (D4) |
| Junta XFEM con deformación térmica | Error (D7) |
| Contorno dinámico sobre un cortado | Error (D6) |
| Astilla en dinámico | Su masa, pequeña; el paso no la nota (D6) |
| Elemento cortado acoplado con T3 | Error de la 019 (el acoplamiento pide T6) |

## Fuera de alcance

- Los drenes (`DREN`, XFM-13): a una spec del agua (D9).
- El flujo a lo largo de la junta (ley cúbica) y una presión propia dentro de ella (dB17 §3.3; la
  fractura hidráulica); la junta «seca» (D3); la presión media con juntas plásticas acopladas.
- XFEM con deformación térmica, axisimetría, cuadriláteros, bulones, infinitos, probabilístico,
  propagación y revestimiento cortado (031).
- Los contornos dinámicos sobre un elemento cortado (D6).
- Guardar la presión de cada punto de junta en el `.h5` (D13).

Todo esto, al cerrar, a `spec/pendientes.md` (D22).

## Criterios de finalización

- [x] Decisiones aprobadas por la propietaria (2026-12-16)
- [x] Todos los RF con su test en verde
- [x] 092 a 094 dentro de sus tolerancias; la malla de cada uno, la de su caso de partida (031/082, 073,
      048) o la del prototipo que fija la tolerancia (093)
- [x] Las identidades, en verde y con dientes; referencia y Rust idénticas
- [x] Todo texto nuevo con traducción española
- [x] Lo que queda fuera, anotado en `spec/pendientes.md`; lo resuelto de allí, marcado
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

El borrador de alcance (2026-12-15), con sus cuatro dudas, queda en el historial de este archivo.

## Los RF, uno a uno (2026-12-16)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la presión del terreno en cada junta (conforme y XFEM), en efectivas; `joint_water` fuera | `analysis.joint_water_force`; `test_joint_water_v0170::TestTheUniformPressure`, `TestTheHydrostaticWater`; caso 092 |
| RF-2 | Hecho: la nota de los valores que deciden y del informe; la ayuda | `translate.joint_values`; `test_xfem_water_model_v0171::TestWhatIsSaid` |
| RF-3 | Hecho: XFEM con agua sin acoplar, con el flujo del núcleo (las copias, un nudo del flujo) y el SSR (el de siempre) | `test_xfem_water_model_v0171::TestTheFlow`, `TestTheWaterTable`; `TestAlongTheSides::test_with_water…` (sin test propio del SSR con XFEM y agua: 031-11) |
| RF-4 | Hecho: XFEM acoplado, impermeable; la plástica junto a un acoplado, negada | `TestAlongTheSides::test_in_a_consolidation…`, `TestNotInstalled`, `TestTheRules`; caso 094 |
| RF-5 | Hecho: XFEM dinámico con la masa de las partes; los contornos sobre un cortado, negados | `TestTheMassOfTheParts`, `TestNotInstalled::test_in_a_dynamic…`, `TestTheRules`; caso 093 |
| RF-6 | Hecho: la deformación térmica con XFEM, negada | `test_xfem_v0139::TestTheRules::test_a_thermal_strain_is_refused_and_water_is_not` |
| RF-7 | Hecho: el motor calcula la presión de la junta con lo que recibe; Rust = referencia | `TestRust`; casos 092–094 con Rust |
| RF-8 | Hecho: los textos nuevos con su español; ninguna acción nueva | `test_help_v0145`, `test_gui_files_v0014` |
