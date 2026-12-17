# Spec 019 — No drenado y consolidación acoplada

> **Cerrada el 2026-12-11 por la propietaria**, que aprobó D1–D20 (con D8 enmendada en las partes A y
> B), CON-03 fuera de los que la cierran y los «RF, uno a uno».
>
> **Hecha el 2026-12-11 (v0.0.74 a v0.0.77)**, pendiente de cerrar por la propietaria. Los casos 048
> (CON-01, Terzaghi: p a 0.67 % de q como mucho, U a 0.0042), 049 (CON-02, Mandel: 0.44 %), 050
> (CON-04: el no drenado sobre la curva de Hill a 4.5·10⁻⁶ y su colapso entre 1.19 y 1.21, frente a
> 1.2006; el drenado, elástico exacto y su colapso entre 1.01 y 1.04, frente a 1.0174; las rampas
> rápida y lenta, a menos del 1 % de los dos límites) y 051 (CON-05: la zapata no drenada converge en
> 4.75 y falla en 4.9, frente a 4.83) en la suite. Lo encontrado (CHANGELOG_v0.0.74 a v0.0.77): el
> drenaje de un contorno, al empezar la fase y no a lo largo de ella (D8 enmendada); un instante no
> drena nada; la errata de de Souza Neto et al. (2008) en la ecuación de Hill (Y = 2k); una placa
> demasiado rígida deja el residuo en el redondeo (049); la horquilla de un colapso depende también de
> las fases (051). **Lo que queda para su OK**: D1–D20 (las de fondo, D3, D7, D8 y D17), CON-03
> fuera de los que la cierran, y los «RF, uno a uno» de abajo.
>
> **Revisada el 2026-12-11.** Las dudas del borrador pasan a decisiones (D1–D20) tomadas con el
> código de la v0.0.73, el núcleo `ogr-core` v0.2.26 y las fuentes de `Referencias/Bibliografia`
> leídas para ello. La propietaria pidió el 2026-12-11 seguir con la spec hasta completarla; **las
> decisiones van con este documento para su OK**, y las de fondo (el elemento, D3; el agua
> incompresible por defecto, D7; los contornos drenantes de las condiciones del flujo, D8; los casos,
> D17) se señalan como las primeras a revisar. El cómo, en `plan.md`; las tareas, en `tasks.md`.
> Versiones (D20): **v0.0.74** (A, el motor), **v0.0.75** (B, el modelo, el archivo, la
> traducción, los resultados, las operaciones y el informe), **v0.0.76** (C, la ventana) y
> **v0.0.77** (D, los casos 048 a 051 y el cierre). Lo que sigue a la revisión es el borrador de
> alcance; donde no coincida, mandan las decisiones.

## Revisión del 2026-12-11

### Lo que hay hoy en el código (v0.0.73)

- **El motor** (`engine/`): T3 y T6, deformación plana y axisimetría, las cuatro leyes en tensiones
  efectivas (008; **el Mohr-Coulomb con T6 vale en axisimetría desde la 008**, D12: la duda de la
  002 que citaba el borrador ya no está), fases con excavación, relleno y material por fase (012),
  vigas (013), bulones (014), juntas (015), infinitos y enlaces (016). Cada fase la resuelve
  `solver.solve_stage` con Newton completo, escalones iguales, factores o automáticos, particiones y
  búsqueda lineal (007), y el camino regularizado (011). Los grados de libertad que no son de los
  nudos (giros, bulones) entran como **estructuras** del sistema (`_Structures`: su patrón, sus
  fuerzas, su rigidez y su estado por escalón). **No hay** grados de presión, ni tiempo en el motor,
  ni rigidez del fluido.
- **El agua** (010, 017, 018): una presión p por punto de integración y fase, compresión positiva,
  σ = σ′ − p m en un único sitio; su fuerza, ∫Bᵀ m p, es carga de la fase. Viene de los niveles
  freáticos (010), del flujo estacionario (017) o del transitorio (018), que **no está acoplado**:
  las presiones son un dato del análisis tensional.
- **El tiempo** (018, D2): `Stage.time` (s, el final de la fase) solo lo lee el flujo transitorio;
  los tiempos se comprueban al calcular, no como regla del modelo.
- **La permeabilidad** (017): `Hydraulic.ks` (m/s), K2/K1 y el ángulo de K1, por material. **Las
  condiciones del flujo** (017, D5): altura total, altura de presión, presión nula, caudal,
  infiltración y cara de rezume, por tramo o vértice y por fase.
- El archivo va por la **versión 13**.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

- `ogr_core.hydraulic.excess_pore_pressure` es el B̄ de Skempton (1954) **de equilibrio límite**
  (modelo vertical sin reparto): otra teoría. No hay consolidación acoplada, ni u–p, ni rigidez del
  fluido en el núcleo ni en Slip2D. **Todo esto es motor** (regla 11, ADR-0001): se escribe aquí y
  no se pide nada a OGR-Core.

### Las fuentes

Ninguna fuente nueva en la carpeta; las que la tratan estaban ya y se han leído para esta revisión:

| Qué | Fuente | Dónde |
|---|---|---|
| Biot u–p: equilibrio, continuidad, Q, H, S, la forma simétrica, el esquema temporal, la estabilidad con θ ≥ 1/2 y el límite no drenado | Zienkiewicz y Taylor (2000), vol. 1, §19.3, ecs. (19.68)–(19.90) | págs. 558–562 (PDF 574–578) |
| El elemento: T6 de desplazamiento con presión lineal continua (T6/C3) pasa la prueba de la parcela del conjunto y la condición de Babuška-Brezzi; el T3/C3 falla; con todos los desplazamientos del contorno impuestos la presión queda indeterminada en una constante | Zienkiewicz y Taylor (2000), §12.3, Fig. 12.2 | págs. 308–315 (PDF 324–331) |
| El coeficiente de Biot y el módulo de Biot en la tensión total y en la continuidad; la continuidad multiplicada por −1 para conservar la simetría | de Borst (2017), ecs. (30) y (33)–(36) | PDF 8–9 |
| El cilindro de pared gruesa de Tresca en deformación plana (Hill 1950): la curva presión–desplazamiento y la carga de colapso | de Souza Neto, Perić y Owen (2008), §7.5.1, ecs. (7.155)–(7.162) | págs. 244–247 (PDF 269–272) |
| El mismo cilindro con b/a = 2: plastificación inicial 0.75 c y colapso 1.38 c | Yu (2006), §14.3.6 | pág. 478 (PDF 497) |
| La carga de Prandtl, (2 + π) c | de Souza Neto et al. (2008), ec. (7.178), como el caso 008 | págs. 252–255 |

**No están** Biot (1941), Lewis y Schrefler (1998), Zienkiewicz et al. (1990), Terzaghi (1923),
Mandel (1953), Booker (1974), Small (1977), Skempton (1954) ni Yu (1992). Como en la 017 y la 018,
**las soluciones de los casos se deducen aquí** de las ecuaciones de Biot, cada una en su script de
`comprobaciones/` y comprobada de forma independiente con diferencias finitas finas:

| Caso | Solución | Dónde |
|---|---|---|
| CON-01 | **Terzaghi**: con carga instantánea, edómetro, agua y granos incompresibles, el exceso inicial es q y obedece ∂p/∂t = cv ∂²p/∂z², cv = k Eoed/γw; la serie p/q = Σ (2/M) sin(M z/H) e^(−M² Tv) y U = 1 − Σ (2/M²) e^(−M² Tv), M = π(2m+1)/2 | `terzaghi.py` |
| CON-02 | **Mandel**: con las hipótesis de Mandel (εz uniforme, σx = 0) las ecuaciones de Biot se reducen a ∂p/∂t = c ∂²p/∂x² − 2G dεz/dt con εz del equilibrio vertical; p(x, 0⁺) = q/2 y la serie p/q = Σ 2 sin αi/(αi − sin αi cos αi) (cos(αi x/a) − cos αi) e^(−αi² c t/a²), tan αi = 2(1 − ν)/(1 − 2ν) αi, c = k (λ + 2G)/γw | `mandel.py` |
| CON-04 | **Hill** (por de Souza Neto et al. 2008) para el no drenado: con ψ = 0 y ν′ = 0 el Mohr-Coulomb efectivo no drenado es un Tresca con cu = c′ cos φ′ y ν_u = 1/2 (deducido aquí); **el colapso drenado**, del equilibrio de la zona plástica de Mohr-Coulomb | `cilindro.py` |
| CON-05 | **Prandtl** con cu = c′ cos φ′ (la misma deducción, en deformación plana con cualquier ν′) | `cilindro.py` (la deducción) |

### Las fichas releídas

- **CON-01**: H = 10 m, E = 200 kPa, ν = 0.3, k = 0.01 m/s, cv = 0.2744 m²/s (con γw = 9.81); la
  carga en rampa hasta Tv0 = 1e-4; isócronas en Tv = 1e-4, 1e-3, 1e-2, 1e-1 y 1; U frente a Tv. q0,
  la anchura, la porosidad y los módulos del agua no se documentan.
- **CON-02**: a = 1.25 m, espesor 1 m, E = 200, ν = 0.3, k = 1e-4 m/s, cv = 0.002744 m²/s; placa
  rígida y lisa (en la referencia, un revestimiento muy rígido con una junta de ks = 0); p en el
  centro frente al tiempo y perfiles en Tv = 1e-4…1. La solución que imprime el manual, en el
  espacio de Laplace y sin D(ξ): no sirve; se deduce aquí.
- **CON-03**: la de Booker (1974), una doble transformada que el manual imprime con erratas.
- **CON-04**: a = 2, b = 4 m, axisimetría, franja de 0.1 m, E′ = 200, ν′ = 0, c′ = 1, φ′ = 30°,
  ψ = 0, k = 0.01; drenado (ω = 0.01) y no drenado (ω = 10 000 o contornos no drenados).
- **CON-05**: capa de 8 × 16 m, E′ = 200, ν′ = 0.3, c′ = 1, φ′ = 20°, ψ = 0, k = 0.01; la
  semianchura B de la zapata, sin documentar; colapso q/cu = 5.14 (q/c′ = 4.83).
- **STR-32**: siete enfoques de la referencia comparados entre sí, sin referencia externa.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — | **El acoplamiento es del motor, en Python, como una estructura más del sistema** (`engine/reference/coupling.py`, junto a las juntas y los enlaces): sus grados de presión van después de los giros y los bulones, con su patrón, sus fuerzas, su rigidez y su estado por escalón. Así funciona con todas las leyes, las fases, la excavación y los soportes sin tocarlos. **No se toca `rust/`**: Q, H y S se montan en Python, las mismas para las dos variantes; la de Rust sigue integrando los puntos. La resolución lineal de una fase acoplada es la de SuperLU (pivota; el sistema es un punto de silla); la LU de `faer` sigue en las fases sin acoplar | Lo genérico del flujo es del núcleo, pero esto es elemento finito acoplado; el oráculo es el mismo código para las dos variantes, y la identidad Rust–referencia se prueba en los casos |
| D2 | Duda 6 (erratas) | **Biot como Zienkiewicz y Taylor (2000), §19.3**: ∫Bᵀσ′ dV − Q p = f y Qᵀ u̇ + S ṗ + H p = 0, con **Q = ∫Bᵀ m Np dV, H = ∫∇Npᵀ (k/γw) ∇Np dV, S = ∫Np (1/M) Npᵀ dV** (ecs. 19.73–19.80), α = 1 (ec. 19.68). La incógnita es **el exceso** sobre la presión de la fase (010, 017): p = pₛ + pₑ; pₛ satisface por sí sola el flujo estacionario (Darcy es lineal), así que la ecuación del exceso no lleva el término del peso: **las erratas de T09 (el término del peso, los bloques de su ec. 12) no se usan**. El término S ∂pₛ/∂t (el agua de la fase que cambia dentro de una fase de consolidación) se omite: exacto con S = 0, el defecto (D7) | La fuente leída; la descomposición evita el término dudoso del manual |
| D3 | Duda 2: el elemento | **T6 de desplazamiento con presión lineal continua en las esquinas (T6/C3)**: pasa la prueba de la parcela del conjunto y Babuška-Brezzi (Z&T §12.3, pág. 311), y el límite no drenado del acoplado pide lo mismo (§19.3.4, págs. 561–562). **El T3 se niega** en una fase acoplada (el T3/C3 falla, Fig. 12.2). La regla de integración, la del elemento (3 puntos; 7 en axisimetría), exacta para Q, H y S con lados rectos. La presión de un nudo intermedio, para mostrarla, la media de sus esquinas | Sin bloqueo con agua incompresible, sin estabilización inventada |
| D4 | Duda 5: el esquema | **Esquema θ en el término del flujo**: Qᵀ Δu + S Δp + Δt H (pₙ + θ Δp) = 0, el equilibrio en tₙ₊₁. θ en [1/2, 1] (estabilidad incondicional, ec. 19.89), **1 por defecto (Euler implícito)**, con el resultado. Los pasos de una fase de consolidación son sus escalones (iguales, factores como fracciones del tiempo de la fase o automáticos); una partición parte el paso de tiempo. **El escalón único de un modelo elástico (`ELASTIC_STEPS`) no vale en una fase de consolidación**: allí los escalones son el paso de tiempo (regla 9) | La fuente; θ = 1 no oscila en el primer paso corto (el de CON-01) |
| D5 | Dudas 1 y 7: el tiempo y C-TIEMPO | **`Stage.consolidation`**: una fase de consolidación dura desde el tiempo de la anterior (0 la primera) hasta el suyo (`Stage.time`, de la 018), más que cero. Una fase estática es instantánea: su tiempo, vacío o el de la anterior. **Las cargas y los desplazamientos impuestos de una fase son totales al final de ella y lineales en el tiempo dentro de ella** (spec 001, D2, extendida): una rampa es una fase de consolidación; una carga instantánea, una fase estática. Los tiempos se comprueban al calcular (como la 018). **El transitorio de la 018 y la consolidación en un mismo modelo se niegan**: el flujo acoplado es la consolidación | Sin función del tiempo nueva: CON-01, -04 y -05 son rampas o escalones |
| D6 | Duda 3: no drenado sin consolidación | **Un único mecanismo**: en una fase de consolidación se acoplan los elementos activos **cuyo material tiene permeabilidad o es no drenado** (uno no drenado sin permeabilidad, con k = 0) (los demás, una placa o un relleno seco, no son porosos: sin exceso, y el contacto es impermeable); en una fase estática se acoplan los de los materiales **no drenados** (`Material.drainage`) con Δt = 0: H se anula y la respuesta es la no drenada (Z&T, ec. 19.90). **El no drenado sin consolidación es un paso acoplado de tiempo nulo**, con la identidad: una fase estática no drenada = una de consolidación con k = 0. El exceso de un elemento que no se acopla en una fase se queda como estaba (congelado) y es parte de su presión | Sin el atajo de sumar Kw/n a la rigidez (la vía de T11 §2, que bloquea con agua incompresible) |
| D7 | Duda 4: el agua | **1/M = n/Kw** (α = 1, granos incompresibles; Z&T ec. 19.68 y de Borst 2017, ec. 33). Por material, **Kw** (`fluid_bulk`, kPa) y **n** (`porosity`); **sin Kw, agua incompresible** (el defecto: la hipótesis de las soluciones de Terzaghi, Mandel y Hill), con el resultado (regla 12). n hace falta solo con Kw. **α ≠ 1 y Ks, fuera**: ningún caso lo pide y el término (α − n)/Ks no tiene fuente en la carpeta. Los 2·10⁶ de T11 y los 2.2·10⁶ de STR-32 no son defecto: los da el usuario | El defecto que no cambia una solución analítica; nada con cita incompleta |
| D8 | — : los contornos | **Drenan** (exceso nulo) los nudos de las condiciones del flujo de la fase (017) de **altura** (total, de presión o presión nula) o de **cara de rezume**; el resto del contorno es impermeable (la condición natural). Las de caudal son del flujo estacionario: para el exceso, impermeables. **Un instante no drena nada** (no hay flujo en un tiempo nulo; *añadido en la parte B*: con el contorno drenante en el instante no drenado, la presión oscilaba junto a él, hasta 1.5 q). Un nudo que pasa a drenar con exceso **lo pierde al empezar la fase**, en su primer escalón (*enmendada el 2026-12-11, parte A*: escrita «a lo largo de la fase, lineal en el tiempo como las cargas», dejaba un gradiente estacionario y estropeaba las primeras isócronas de Terzaghi; CHANGELOG_v0.0.74). Sin ninguna, todo impermeable, y el resultado lo dice | Lo físico: donde la presión está fijada, el exceso se disipa; sin un objeto nuevo en el modelo |
| D9 | Duda 8: el convenio | **Tracción positiva, p positiva en compresión, σ = σ′ − p m** (010, regla 10), y el exceso con el mismo convenio. El del manual no se usa | Uno solo |
| D10 | Duda 10: la permeabilidad | **La conductividad k (m/s) de la 017** (`Hydraulic.ks`, K2/K1 y el ángulo: el tensor anisótropo), que el motor recibe tal cual y divide por γw del modelo en un único sitio. La permeabilidad intrínseca con la viscosidad, fuera. k(ψ), no: el suelo de una fase acoplada está saturado | Lo que ya pide el usuario |
| D11 | RF-2, RF-9: los resultados | Por fase: **el exceso** por nudo y por punto; **la presión total** (la de la fase más el exceso) por punto, que es la `pore_pressure` de los resultados, y con ella las tensiones totales; el tiempo de la fase y su duración; θ, los pasos y el Δt. **El grado de consolidación U no es un resultado**: depende de un asiento de referencia; lo calculan los casos | Lo que piden H1 a H3 sin inventar una definición |
| D12 | — : el solver | En una fase acoplada **no hay búsqueda lineal** (las filas del agua son lineales y la corrección entera las cumple; con η < 1 quedarían sin cumplir, en otras unidades que el residuo) **ni camino regularizado** (su relajación con la carga quieta sería un instante no drenado). El residuo se mide contra la carga de la fase o, en una fase de pura disipación, contra la fuerza del exceso al empezar, ‖Q p₀‖. Una fase de consolidación **nunca se salta** por tener los datos de la anterior. Todo eso, con el resultado (regla 12) | Lo que el esquema necesita, sin cambiar las fases sin agua |
| D13 | — : los soportes | Vigas, bulones, juntas, infinitos y enlaces funcionan en una fase acoplada (el acoplamiento es otra estructura). **Una junta entre elementos acoplados es impermeable** (cada cara tiene su presión, como las dobles de de Borst 2017, §3); **una junta con ley plástica junto a un elemento acoplado se niega** (su resistencia actuaría sobre la tensión total; como `joint_water`, spec 015, D7) | La placa de Mandel (CON-02) es una junta elástica de ks = 0 |
| D14 | — : el SSR | **No sobre una fase acoplada** (el SSR no drenado, fuera); sobre una fase estática posterior, con el exceso congelado, sí | Sin validación del SSR no drenado |
| D15 | — : archivo, operaciones y apertura | El `.ogrfem2d` pasa a la **versión 14** (lee la 13): `Material.drainage`, `porosity`, `fluid_bulk`; `Stage.consolidation`; `SolverSettings.theta`. La huella, las ediciones y las operaciones de siempre con los campos nuevos. **La apertura de Slip2D no trae nada nuevo**: su exceso es de equilibrio límite; los materiales llegan drenados | Reglas 2, 3 y 12 |
| D16 | — : la ventana | El drenaje, n y Kw en el diálogo del agua del material; la consolidación en el de las fases; θ en los ajustes del cálculo; **el exceso de presión** en la interpretación; todo en el informe. Acciones en los menús de siempre | Reglas 2 y 3 |
| D17 | Validación | **048, CON-01** (Terzaghi: isócronas y U, con carga instantánea no drenada y fases de consolidación); **049, CON-02** (Mandel: p en el centro y perfiles, la placa como una región rígida sobre una junta elástica de ks = 0); **050, CON-04** (cilindro grueso en axisimetría: el no drenado contra Hill, curva y colapso 2 cu ln(b/a); el drenado, su tramo elástico y el colapso de Mohr-Coulomb); **051, CON-05** (zapata no drenada: el colapso contra (2 + π) c′ cos φ′, con la banda de ±5 % de la variante (b) del caso 008). **Identidades** en la suite: la columna edométrica con Kw (p = q/(1 + n Eoed/Kw)); el largo plazo = el drenado; consolidación con k = 0 = estática no drenada; la rampa rápida ≈ no drenada y la lenta ≈ drenada (CON-04); un modelo sin acoplamiento da los mismos bits; Rust = referencia. **Regla 7**: drenaje, n, Kw, consolidación, el tiempo, θ, k y los contornos drenantes mueven el número. Tolerancias escritas antes de medir (T0b). **CON-03 (Booker), fuera de los que la cierran**: su solución, una doble transformada que no está en la carpeta, queda por deducir | Cada pieza contra algo externo; lo analítico disponible |
| D18 | Fuera de alcance | Lo del borrador y además: α ≠ 1 y Ks (D7); la consolidación no saturada (CON-10, EJ-UNS-01) y la **desacoplada** (CON-07, CON-08, los modelos 2a y 3a de STR-32; la D10 de la 018 la mandaba aquí: sin un caso con referencia, sigue fuera); el SSR no drenado (D14); el transitorio de la 018 con consolidación (D5); la cavitación (el exceso no se corta); un exceso inicial impuesto; un caudal impuesto del exceso; cargas que no son lineales dentro de una fase; drenes y fluencia; U como resultado (D11); CON-06 (numérica), STR-32 (sin referencia) | Ningún caso de esta spec las pide, o no tienen fuente |
| D19 | Casos límite | Un primer paso muy corto: con θ = 1 no oscila. Agua incompresible con todos los desplazamientos del contorno impuestos y nada drenado: la presión queda indeterminada en una constante (Z&T §12.3) y el solver dice que la matriz es singular. k = 0 en consolidación: el no drenado. ν′ cerca de 0.5: el T6/C3 no bloquea. Un material no drenado en una fase de consolidación: se acopla siempre, con su permeabilidad o, sin ella, con k = 0 (sigue no drenado) | Lo que dicen las fuentes y D6 |
| D20 | Partes y versiones | **Cuatro partes en `main`** (no se toca `rust/`): **A, v0.0.74**, el motor (`coupling.py`, `solve_stage`, `analysis.py`, la entrada) con sus identidades y la regla 7 del motor; **B, v0.0.75**, el modelo, el archivo 14, la traducción, los resultados, las operaciones y el informe; **C, v0.0.76**, la ventana; **D, v0.0.77**, los casos 048 a 051 y el cierre | Como la 017 y la 018 |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fase 4 se cierra con CON-01 (el plan) y suma CON-02, CON-04 y
  CON-05; CON-03 queda por deducir.
- **La 018** (su D10): el almacenamiento derivado de la elasticidad no entra (D18).
- **OGR-Core**: nada.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-11: lo encontrado, en «Revisión del 2026-12-11».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - Aquí, `ogr_fem2d/engine/`: motor de desplazamientos (T3 y T6, deformación plana y
        axisimetría, Mohr-Coulomb con T6 en deformación plana), referencia en Python en
        `engine/reference/solver.py`, entrada en `docs/motor/entrada.md` (fases en totales). **No
        hay** grados de libertad de presión, ni tiempo, ni rigidez del fluido. La spec 002 (RF-11,
        D6) rechaza Mohr-Coulomb en axisimetría y con T3.
      - Núcleo: el flujo transitorio y las propiedades hidráulicas (017 y 018).
        `ogr_core/hydraulic/excess_pore_pressure.py` es el exceso por carga **de equilibrio
        límite** (B̄ de Skempton 1954, modelo vertical sin reparto, según su propio texto):
        otra teoría, no un no drenado de elementos finitos. `hydraulic/drawdown_levels.py` y
        `materials/drawdown_envelopes.py` (desembalse rápido de equilibrio límite), lo mismo.
      - **Lo que no hay en ninguna parte**: consolidación acoplada, no drenado con rigidez del
        fluido, coeficiente de Biot, elemento mixto desplazamiento–presión. Es motor (regla 11,
        ADR-0001): se escribiría aquí, con su oráculo en Python, salvo lo que resulte genérico.
      - Teoría: T09 (consolidación de Biot, tal como la resume el manual); T11 §2 (no drenado en
        tensiones efectivas); T00 §3.3 (erratas: término de peso y bloque de la ec. 12 de T09;
        dimensiones de Ku y Kf en T11 §2).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 002 (motor) y spec 007 (convergencia y escalones), con el **tiempo** como nueva dimensión.
- Spec 008: leyes en tensiones efectivas; Mohr-Coulomb en axisimetría (CON-04) lo rechaza hoy la 002.
- Spec 012: fases de construcción (CON-03, CON-05, STR-32 encadenan carga y consolidación).
- Specs 017 y 018: permeabilidad, condiciones de presión y de caudal, estado inicial; el
  almacenamiento desacoplado, según su duda 6.
- Specs `010-presiones-hidrostaticas` (convenio de la presión y tensión efectiva),
  `004-modelo-y-proyecto` (drenado o no drenado por material y por fase; tiempo de fase) y
  `005-resultados` (historias en el tiempo y perfiles).

## Contexto y objetivo

Hasta aquí la presión del agua es un dato del análisis tensional: hidrostática (010) o de un flujo
(017, 018). En un suelo poco permeable cargado deprisa la presión la genera la propia deformación
(**no drenado**, `UNDR`, 5 casos), y después se disipa con el tiempo mientras el suelo asienta
(**consolidación acoplada**, `CONS`, 12 casos; 10 de ellos del área de consolidación). Las dos
cosas acoplan el motor tensional con el flujo. El plan cierra la fase con CON-01, la columna
unidimensional de Terzaghi. **CON-01 es de consolidación, no de dinámico**: el orden de desbloqueo
del índice la pone en el paso de `DIN` solo porque exige `C-TIEMPO` (una carga en rampa), que llega
en ese paso; no necesita integración dinámica.

## Usuarios / actores

- **Ingeniero de cimentaciones y terraplenes sobre arcillas**, que necesita asientos en el tiempo y
  el estado no drenado al final de la construcción.
- **El investigador**, que contrasta con soluciones clásicas de consolidación.

## Historias de usuario

- H1: Como ingeniero quiero declarar un material no drenado con parámetros efectivos y obtener el
  exceso de presión que genera una carga rápida.
- H2: Como ingeniero quiero aplicar una carga, dejar consolidar y ver el asiento y la presión frente
  al tiempo, y el grado de consolidación.
- H3: Como ingeniero quiero ver con el resultado cada parámetro del agua y del esquema temporal
  tomado por defecto (Kw, Ks, α, θ, pasos), porque cambian el número.

## Requisitos funcionales (EARS)

**No drenado**

- RF-1: EL SISTEMA admite materiales drenados y no drenados, y en consolidación el estado por fase;
  un material no drenado genera exceso de presión con su deformación volumétrica, con parámetros
  efectivos de rigidez y resistencia.
- RF-2: EL SISTEMA guarda en cada punto de integración la presión total y el exceso, y la tensión
  efectiva y la total, con la conversión de signo en un único sitio (regla 10).
- RF-3: EL SISTEMA no tiene valores ocultos del agua: módulo del fluido, módulo del grano,
  porosidad y coeficiente de Biot (automático, dado o desactivado) se muestran con el resultado
  (regla 12).
- RF-4: SI un material casi incompresible hace que el elemento bloquee, ENTONCES EL SISTEMA lo
  evita con la formulación que se decida con fuente (duda 2) o, si no, lo detecta y lo dice.

**Consolidación acoplada**

- RF-5: EL SISTEMA resuelve el equilibrio y la continuidad del agua acoplados, con desplazamientos
  y presión como incógnitas, por fases con su tiempo.
- RF-6: EL SISTEMA admite contornos drenantes e impermeables, presiones y caudales impuestos (017,
  018), y cargas que varían con el tiempo dentro de una fase (`C-TIEMPO`), que entran al motor en
  totales (spec 001, D2; duda 7).
- RF-7: EL SISTEMA integra en el tiempo con el esquema y el parámetro que se decidan (duda 5), los
  muestra con el resultado y deja que cada caso fije su paso, como fija su malla (regla 9).
- RF-8: EL SISTEMA parte de un estado inicial en equilibrio: tensiones de campo y presiones
  hidrostáticas o de un flujo, con exceso inicial nulo o impuesto.
- RF-9: EL SISTEMA da por instante asientos, exceso de presión, tensiones efectivas y grado de
  consolidación, en historias de puntos y en perfiles (`POST-HIST`, `POST-LINEA`).
- RF-10: CON una ley plástica de la 008, EL SISTEMA consolida en tensiones efectivas (CON-04, -05,
  -06).

**Motor y reglas transversales**

- RF-11: El motor recibe nudos, elementos, propiedades mecánicas e hidráulicas, condiciones de
  desplazamiento y de presión, cargas en totales y tiempos; no sabe de contornos ni de unidades de
  usuario (regla 11).
- RF-12: Cada elemento y cada término nuevo tiene su implementación de referencia en Python, que es
  el oráculo de Rust (ADR-0001), y el no drenado se prueba en un punto de Gauss contra su fuente
  antes de usarse en un modelo (regla 8).
- RF-13: Cada parámetro nuevo (Kw, Ks, α, n, θ, paso de tiempo) lleva su test que mueve el número
  (regla 7); los textos pasan por `tr()` y las acciones están en un menú (reglas 2 y 3).

*Con las decisiones*: RF-3 sin Ks ni α (D7); RF-4 por el T6/C3 (D3); RF-6 con los contornos de D8 y
las cargas lineales en la fase (D5), sin caudal impuesto del exceso (D18); RF-8 con exceso inicial
nulo (D18); RF-9 sin U como resultado (D11); RF-12, la referencia en Python es el único código de los
términos nuevos (D1), y el no drenado se prueba en la columna edométrica contra su identidad (D17).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-CON-01`, columna unidimensional | Terzaghi (1923; reimpreso en 1960, según la ficha) | U frente a Tv (malla uniforme) e isócronas de presión en cinco Tv (malla graduada) |
| `VER-CON-02`, capa entre placas rígidas | Mandel (1953) | Presión y asiento frente al tiempo |
| `VER-CON-03`, faja flexible sobre capa finita | Booker (1974) | Asiento frente a Tv |
| `VER-CON-04`, cilindro grueso, axisimétrico | Yu (1992); Small (1977); Hill (1950) | Presión frente a desplazamiento, drenado y no drenado; colapso no drenado |
| `VER-CON-05`, faja no drenada | Small (1977, tesis; numérica según la ficha); Prandtl (1924) | Curva carga–asiento; carga de colapso |
| `VER-CON-06`, faja con flujo asociado y no asociado | Manoharan y Dasgupta (1995), numérica; Prandtl (1924) | Curvas carga–asiento |
| `VER-CON-10`, experimento de Liakopoulos | Lewis y Schrefler (1998), §5.7 (experimental y numérica) | Presión y saturación en la columna (necesita la 018) |
| `VER-CON-07`, `-08`; `VER-STR-32` | Sin referencia: comparación interna entre enfoques | Acoplado frente a desacoplado; no es validación |
| Ensayo no drenado en un punto | B de Skempton (fuente por comprobar) | Exceso de presión frente a carga isótropa |
| Fin de la consolidación, en elástico | Identidad | Desplazamientos del análisis drenado con la misma carga |
| Carga instantánea | Identidad (por comprobar en la fuente) | Respuesta igual a la del análisis no drenado |
| Regla 7 | — | Cada parámetro de RF-13 mueve el número |

Se proponen como los que la cierran **CON-01** (del plan), **CON-02** y **CON-03** (analíticas), y
CON-05 para el no drenado con plasticidad. El único no drenado con referencia analítica es CON-04,
que pide Mohr-Coulomb en axisimetría.

*Con las decisiones (D17)*: cierran CON-01, CON-02, CON-04 y CON-05; CON-03 queda por deducir; el
ensayo en un punto es la columna edométrica con Kw (una identidad de las ecuaciones, sin Skempton).

## Fuentes por conseguir

- Ninguna de consolidación ni de no drenado en `Referencias/Bibliografia`.
- Formulación: Biot (1941), que el plan nombra y **T09 no cita**; Lewis (1998), que T09 da con un
  solo autor, y Lewis y Schrefler (1998), que da la ficha de CON-10 (T00 §5 duda si es la misma
  obra); Zienkiewicz et al. (1990), escrito con erratas en el manual. Las erratas de T00 §3.3 solo
  se resuelven con ellas.
- No drenado: Terzaghi (tensión efectiva, en la 010) y Skempton (B), que T11 §2 nombra sin
  referencia; el núcleo cita Skempton (1954) para otra cosa. Los «elementos especiales» que la
  referencia activa con el no drenado no están descritos (T11 §2.4): hace falta una fuente para el
  elemento mixto o para el tratamiento de la incompresibilidad. Zienkiewicz y Taylor (2000), vol. 1,
  está en la carpeta; no se comprobó si lo trata.
- Las de los casos: Terzaghi (1923), Mandel (1953), Booker (1974), Yu (1992), Small (1977), Hill
  (1950), Prandtl (1924), Manoharan y Dasgupta (1995).

*Lo encontrado (2026-12-11)*: Zienkiewicz y Taylor (2000) sí lo trata (§12.3 y §19.3, arriba), y de
Borst (2017), en la carpeta de juntas, da α y M; Hill (1950) está a través de de Souza Neto et al.
(2008). Siguen sin conseguirse las demás; no hacen falta para D1–D20.

## Requisitos no funcionales

- El sistema acoplado deja de ser simétrico con no saturado (T09); la 011 ya prevé tangentes no
  simétricas (su RF-4).
- Unidades de tiempo y de permeabilidad (conductividad en m/s o permeabilidad intrínseca con la
  viscosidad, T09 §1.3) convertidas en un único sitio.

## Casos límite

- Primer paso de tiempo muy corto frente al tamaño de los elementos (la rampa de CON-01 dura
  Tv = 0.0001).
- Permeabilidad nula (no drenado puro) o muy alta (drenado puro) en el mismo modelo.
- Material no drenado en una fase drenada; contorno drenante en una región excavada.
- Coeficiente de Biot igual a 1, o cercano a la porosidad; ν' cercano a 0.5.
- Carga retirada antes de terminar la consolidación (descarga).

## Fuera de alcance

- Dinámico y licuefacción (`DIN`, `LICUEF`: VER-DYN-18, fase 7); los modelos de suelo avanzados de
  EJ-EXC-01 (fase 5).
- Consolidación no saturada (CON-10, EJ-UNS-01), salvo que la duda 9 la traiga.
- SSR con consolidación acoplada (EJ-UNS-01; la referencia lo ofrece, M24 §20).
- Drenes de mecha (`DREN`, VER-XFM-13, XFEM); fluencia secundaria.

Y lo de D18.

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D20, el 2026-12-11)
- [x] Todos los RF con su test en verde, y la regla 7 en cada parámetro nuevo («Los RF, uno a uno»)
- [x] El no drenado, probado en un punto contra su fuente (regla 8): la columna edométrica, una
      identidad de las ecuaciones, exacta (D17)
- [x] Referencia en Python y Rust con su identidad (ADR-0001): el acoplamiento es el mismo código
      para las dos (D1); Rust = referencia en una fase acoplada con Mohr-Coulomb
- [x] Los casos que la cierran dentro de tolerancia, con su malla y su paso fijados
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-11)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: drenado o no drenado por material; en una consolidación, todo material poroso (D6) | `engine/model.coupled_elements`; casos 048 a 051 |
| RF-2 | Hecho: la presión total y el exceso por punto (y el exceso por nudo); tensiones efectivas y totales con la conversión de la 010 | `analysis.water_outcome`; `results/store.py`; `test_consolidation_model_v0075` |
| RF-3 | Hecho como D7: n y Kw (sin Kw, agua incompresible, dicho con el resultado); sin Ks ni α | `translate.consolidation_values` |
| RF-4 | Hecho con el T6/C3 (D3): sin bloqueo con agua incompresible (los casos 049 a 051 son incompresibles); el T3, negado | `coupling.py`; `test_coupling_engine_v0074` |
| RF-5 | Hecho: u y p como incógnitas, por fases con su tiempo | `solve_stage`, `analysis.py` |
| RF-6 | Hecho como D5 y D8: drenantes las condiciones de altura y de rezume; impermeable el resto; cargas lineales en la fase; sin caudal impuesto del exceso (D18) | `translate.drained_nodes`; caso 050 (rampas) |
| RF-7 | Hecho: θ (1 por defecto) con el resultado; los pasos, los escalones de la fase, fijados por cada caso | casos 048 a 050 |
| RF-8 | Hecho: el estado inicial de siempre (010, 017) con exceso inicial nulo; el impuesto, fuera (D18) | — |
| RF-9 | Hecho sin U como resultado (D11): el asiento y el exceso por fase; la historia y los perfiles, las consultas de siempre | caso 048 (U de los asientos) |
| RF-10 | Hecho: Mohr-Coulomb en tensiones efectivas acoplado (no drenado y consolidación) | casos 050 y 051 |
| RF-11 | Hecho: el motor recibe la conductividad, 1/M, el drenaje, la duración, los nudos drenantes y θ | `docs/motor/entrada.md` |
| RF-12 | Hecho como D1: el acoplamiento, en Python para las dos variantes (sin oráculo que comparar, el mismo código); Rust = referencia en una fase acoplada; el no drenado en un punto, la columna edométrica (exacta) | `test_coupling_engine_v0074` |
| RF-13 | Hecho: la regla 7 de θ, 1/M, k, la duración, los drenantes, el drenaje y la consolidación; textos traducidos; acciones en los menús | `test_coupling_engine_v0074`, `test_consolidation_model_v0075`, `test_gui_consolidation_v0076` |

## Dudas abiertas

*(Convertidas en D1–D20 el 2026-12-11; se dejan como estaban.)*

- [NECESITA ACLARACIÓN] **1. CON-01 y `C-TIEMPO`.** El plan no asigna las cargas en el tiempo a
  ninguna spec anterior a la fase 7. Opciones: (a) aquí, limitadas a lo que piden CON-01, -04, -05 y
  -06 (rampa y velocidad de carga); (b) una spec propia antes de esta. La ficha no da q0, el peso del
  agua, la porosidad, los módulos del fluido y del grano ni el ancho de la columna: ¿se fijan como
  datos propios del caso, sabiendo que la referencia está adimensionalizada?
- [NECESITA ACLARACIÓN] **2. El elemento.** Opciones vistas: (a) mixto, con la presión en un orden
  menor que el desplazamiento; (b) el mismo orden con estabilización; (c) para el no drenado sin
  consolidación, sumar la rigidez del fluido a la del esqueleto (la vía de T11 §2), con el riesgo de
  bloqueo. Ninguna sin fuente leída.
- [NECESITA ACLARACIÓN] **3. No drenado sin consolidación** (material no drenado en un análisis
  estático, STR-32) **y no drenado como límite** de una consolidación con carga rápida (CON-04, -05):
  ¿los dos?, ¿con qué identidad entre ellos?
- [NECESITA ACLARACIÓN] **4. Valores por defecto del agua.** La referencia fija Ks en 69 GPa
  (atribuido a «Terzaghi et al.», cita incompleta) y Kw en 2·10⁶ kN/m² (T11 §2); la ficha de STR-32
  da 2.20·10⁶ kPa. ¿Qué defectos, con qué fuente, y cómo se muestran?
- [NECESITA ACLARACIÓN] **5. Esquema temporal**: el manual usa un esquema θ sin dar su valor (T09
  §1.4); ¿cuál, expuesto o fijo, y con qué control del paso (la referencia: automático o fijo)?
- [NECESITA ACLARACIÓN] **6. Erratas de la fuente secundaria** (T00 §3.3): el término de peso de T09
  (escrito con n − 1), los signos de los bloques de su ec. 12 y su término independiente; las
  dimensiones de Ku y la de Kf en T11 §2. Se resuelven leyendo las fuentes, no el manual.
- [NECESITA ACLARACIÓN] **7. S06, duda 12, con tiempo**: las cargas entran en totales al final de la
  fase (spec 001, D2), pero una rampa o una velocidad de carga (CON-01, CON-04) define la carga
  dentro de la fase. ¿Totales en cada instante?
- [NECESITA ACLARACIÓN] **8. Convenio de signos** (regla 10; S06 duda 14): T11 §2.8 escribe la
  tensión efectiva con la presión positiva en compresión sin declararlo. Se usa la conversión que
  fije la 010, no la del manual.
- [NECESITA ACLARACIÓN] **9. Consolidación desacoplada y no saturada.** La desacoplada (CON-07, -08,
  modelos 2a y 3a de STR-32) puede ir en la 018 (su duda 6); la no saturada (CON-10, EJ-UNS-01) hace
  el sistema no simétrico y no lineal (T09). ¿Aquí, o en una spec posterior?
- [NECESITA ACLARACIÓN] **10. Conductividad o permeabilidad intrínseca**: T09 usa la intrínseca con
  la viscosidad; T11 y el núcleo, la conductividad en m/s. ¿Qué pide el usuario y dónde se
  convierte?

Las referencias T00, T09 y T11 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); M24, de la carpeta B
(`modelo/M24_agua_subterranea.md`).
