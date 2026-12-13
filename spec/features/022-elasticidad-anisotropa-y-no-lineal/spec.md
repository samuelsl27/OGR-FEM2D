# Spec 022 — Elasticidad anisótropa y no lineal (Duncan-Chang) y ensayos de laboratorio

> **Cerrada el 2026-12-13 por la propietaria**, con D1–D33 aprobadas, «Los RF, uno a uno» y los
> hallazgos aceptados: los de A–E (la deformación impuesta en todos los nudos de la probeta, las
> dos erratas de Jaeger, Cook y Zimmerman, la notación de ν) y las zapatas 063 y 064 con
> Duncan-Chang fuera de su tolerancia (063, +49 % a 1.5 t/ft²; 064 se hunde entre 5 y 10 psi),
> que siguen pendientes en la suite con su motivo y sin malla fijada; las tolerancias no cambian.
>
> **Partes A a E hechas el 2026-12-12 (v0.0.88 a v0.0.92)**, pendientes de cerrar por la
> propietaria; **la parte F (Duncan-Chang) espera su fuente** (D1). El caso 061 (`VER-STR-08`)
> cumple con la malla mapeada de 14 400 Q8 (n = 40, la primera de la familia escrita que cumple
> con los dos ángulos): σθ 0.336 % (α = 0) y 0.682 % (α = 30°), u 0.038 y 0.032 %, con 1 % y
> 0.5 % de tolerancia escritas antes de medir. El banco de ensayos da la misma curva en el punto y
> en la probeta a 1e-12 o menos. **Hallazgos para su OK** (CHANGELOG_v0.0.88 a v0.0.92): en la
> probeta, la deformación impuesta en todos los nudos (con solo la cara, el primer tanteo del motor
> no es homogéneo y Mohr-Coulomb con ψ = 0 falla en su vértice); dos erratas de Jaeger, Cook y
> Zimmerman (2007), §5.10, sin uso; la ficha no dice la notación de ν (con la del programa de
> referencia, ux sería un 9 % mayor). Lo que queda para su OK: D1–D21, «Los RF, uno a uno» y la
> parte F.
>
> **Parte F abierta el 2026-12-13 y hecha (v0.0.93–v0.0.97)**: F1–F3 (la ley, el modelo, la ventana, el caso 062); las zapatas se pararon con el Newton (CHANGELOG_v0.0.95) y, con el escalón de la fuente que decidió la propietaria (D33, v0.0.96), llegan al final, pero 063 y 064 quedan como **hallazgos**, para ella (CHANGELOG_v0.0.96 y v0.0.97): la propietaria dejó en `Bibliografia/Por_ordenar` Duncan y
> Chang (1970) y Duncan et al. (1980), y decidió (pregunta directa, 2026-12-13) lo que las fuentes
> no dicen: el módulo de rotura en rotura y sin confinamiento, las dos formas del coeficiente de
> Poisson y los tres casos de la fuente. Decisiones D22–D33, abajo («Revisión del 2026-12-13»);
> versiones v0.0.93 a v0.0.97 (D32).
>
> **Revisada el 2026-12-12 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 022 … hasta completar la spec»). Las dudas del borrador pasan a decisiones (D1–D21)
> tomadas con el código de la v0.0.87, el núcleo `ogr-core` v0.2.26 y las fuentes de
> `Referencias/Bibliografia` leídas para ello. **Las decisiones van con este documento para su OK**;
> las de fondo, las primeras a revisar: el orden y Duncan-Chang a la espera de su fuente (D1, por
> decisión suya del 2026-12-12), la notación de ν (D3), los ejes del material y el ángulo (D5), la
> anisotropía como ley elástica sola y solo en la referencia de Python (D8, D9), el banco de ensayos
> en dos niveles (D12–D15) y el caso 061 con su solución comprobada como identidad (D19). El cómo, en
> `plan.md`; las tareas, en `tasks.md`. Versiones (D20): **v0.0.88** (A, el motor), **v0.0.89** (B,
> el modelo, el archivo 17, los resultados y el informe), **v0.0.90** (C, el banco de ensayos sin
> Qt), **v0.0.91** (D, la ventana), **v0.0.92** (E, el caso 061 y el cierre de A–D) y, cuando haya
> fuente, **F** (Duncan-Chang, con su versión). Lo que sigue a la revisión es el alcance revisado;
> donde el borrador no coincida, mandan las decisiones.

## Revisión del 2026-12-13: la parte F con sus fuentes

**Las fuentes** (las dejó en `Por_ordenar` y están en `Referencias/Bibliografia/09_Suelos_elasticidad_no_lineal`, escaneadas; leídas sobre la página):

| Qué | Fuente | Dónde |
|---|---|---|
| La hipérbola de Kondner, σ1 − σ3 = ε/(1/Ei + ε Rf/(σ1 − σ3)f), y Rf < 1 | Duncan y Chang (1970), ecs. (1)–(4) | págs. 1630–1631 |
| Ei = K pa (σ3/pa)^n (Janbu), con pa la presión atmosférica en las unidades de Ei y σ3 | ídem, ec. (5); Duncan et al. (1980), ec. (3) | pág. 1631; pág. 8 |
| (σ1 − σ3)f = (2c cos φ + 2σ3 sin φ)/(1 − sin φ), «failure … with no change in the value of σ3» | ídem, ec. (6); Duncan et al. (1980), ec. (5) | pág. 1632; pág. 11 |
| **El módulo tangente** Et = (1 − Rf S)² Ei con S = (σ1 − σ3)/(σ1 − σ3)f, ec. (12) con todo junto; en función solo de las tensiones, para estados iniciales arbitrarios | ídem, ecs. (7)–(12) | págs. 1634–1636 |
| **Descarga y recarga**: Eur = Kur pa (σ3/pa)^n, lineal y elástica, con el mismo n | ídem, ec. (13) y pág. 1641; Duncan et al. (1980), ec. (7) | págs. 1639–1641; pág. 13 |
| **El criterio**: «unloading-reloading modulus … for any stage in a test for which the stress difference was smaller than the maximum value to which the specimen had previously been subjected» | ídem | págs. 1644–1645 |
| **El esquema**: lineal en cada incremento, con el módulo «calculated using Eq. 12 … [from] the average values of σ1 and σ3 during the increment»; en los elementos finitos, las medias estimadas extrapolando (pág. 1646) | ídem, ec. (15) (la ley de Hooke incremental isótropa) | págs. 1642–1643, 1646 |
| **Un ν constante**; en sus cálculos de las figs. 15 y 16, ν = 0.3 | ídem | págs. 1642, 1644 |
| **La rotura**: más allá de la resistencia, «a nearly horizontal straight line corresponding to a very small positive modulus value»; en la zapata, 10 psf, «arbitrarily» | ídem | págs. 1643, 1648 |
| La deformación plana con el mismo módulo (σ2 entra en las tensiones principales) | ídem | pág. 1636 |
| Los tres casos: triaxiales con descarga (figs. 15 y 16), la zapata modelo en arena (figs. 17 y 18) y la zapata circular en arcilla (figs. 4 y 19); los parámetros de la arena de sílice (tabla 1) | ídem | págs. 1642–1650 |
| **El módulo volumétrico** B = Kb pa (σ3/pa)^m, independiente del nivel de tensión; la rigidez E–B en deformación plana | Duncan et al. (1980), ecs. (1), (8)–(10) | págs. 4, 13–17 |
| **Sus límites**: B = Et/3 si (10) da menos (νt ≥ 0) y B = 17 Et si da más (νt ≤ 0.49), con νt = 1/2 − Et/(6B) | ídem | pág. 18 |
| La sustepping de la elasticidad no lineal (Euler modificado), que no se usa (D25) | Potts y Zdravković (1999, vol. 1), ap. IX.1.6; la hipérbola y su crítica del ν constante, §5.7.4 | págs. 286, 124–125 |

**Los casos de la fuente**. Las fichas `VER-STR-29`, `-14` y `-15` son, sin decirlo, las figs. 15–16,
18 y 19 de Duncan y Chang (1970): el confinamiento de 294.3 kPa son sus 3 kg/cm²; la tabla de la
arena, su tabla 1 (con ν = 0.32 donde ellos usan 0.3); la zapata en arena de «Tomlinson», su
zapata modelo de 2.44 in en la arena del Chattahoochee (K = 300, n = 0.55, Rf = 0.83, φ = 35.5°, γ =
91 lb/ft³, ν = 0.35), y la de arcilla, su zapata de 8 ft (K = 47, n = 0, Rf = 0.9, c = 0.5 t/ft², φ =
0, γ = 110 lb/ft³, ν = 0.48), con su malla de la fig. 4 (125 elementos, 149 nudos, 26 ft más allá del
borde y 40 ft de fondo). **pa es 1 atm**: con K = 47, su Ei = 50 t/ft² da pa = 1.06 t/ft².

**Lo que las fuentes no dicen**, decidido por la propietaria (2026-12-13): qué hacer en rotura (D26)
y con σ3 ≤ 0 (D27), y si entra el módulo volumétrico (D24). **Lo que no se trae**: el ángulo de
rozamiento variable con σ3 (φ0 y Δφ de Duncan et al. 1980, págs. 30–31; D11).

## Revisión del 2026-12-12

### Lo que hay hoy en el código (v0.0.87)

- **Las leyes** (`engine/reference/`): la elástica isótropa (`elastic.py`, tipo 0), Mohr-Coulomb,
  Drucker-Prager, Hoek-Brown y la curva potencial (tipos 1 a 4), todas con el contrato común de
  `laws.py` (`integrate(stress, state, strain_increment)` → tensión, estado, modo y tangente
  consistente, 3 × 3 en deformación plana y 4 × 4 en axisimetría; spec 008, D1). **Toda ley lleva
  E y ν isótropos** (`young`, `poisson`), y el motor los lee fuera de la ley: la rigidez elástica
  de la primera corrección (`solver.elastic_matrix`) y su clave de caché (`_elastic_of`), los
  elementos infinitos (`analysis.py`), el SSR (las zonas elásticas de los tanteos,
  `strength_reduction.py`), la validación (`engine/model._law_problems`). Los sitios que preguntan
  «¿es elástica?» lo hacen con `isinstance(law, Elastic)` (`translate.all_elastic`,
  `reduction.py`, `results/strength.py`).
- **La tabla de materiales** (`interface.py`): 16 columnas, el tipo, E, ν, los parámetros y el
  término viscoso. **Rust conoce los tipos 0 a 3**; ante una fila de tipo 4 (la curva potencial),
  `compiled.RustVariant.prepare` integra la fase entera con la referencia (spec 020, D10).
- **El material del usuario** (`model/model.py`, `Material`): `E`, `nu` y `law` en `LAWS`, con los
  parámetros de cada ley en `LAW_PARAMETERS`; `plastic` es `law != ELASTIC_LAW`. El archivo va por
  la **versión 16**.
- **Los resultados** (`results/quantities.py`): magnitudes en el convenio del usuario (compresión
  positiva), con la conversión en `model/conventions.py` (regla 10); `NEEDS_LAW` para las que
  necesitan la ley del punto (el factor de resistencia). La gráfica XY de `ogr_ui.xy_chart` (sin
  bloquear) ya la usan los bulones, las juntas y los revestimientos.
- **Cuadriláteros** (spec 021): Q4 y Q8 con 2 × 2, la malla mapeada y la radial con Q8. **Un Q8 solo
  con 2 × 2 tiene un modo de energía nula** (021, D3); los estados homogéneos los da exactos
  cualquier elemento que pase la prueba de la parcela (Zienkiewicz y Taylor, §10.3), en deformación
  plana y en axisimetría (`test_quadrilaterals_v0083`).
- **No hay** elasticidad anisótropa, ni elasticidad no lineal, ni un banco de ensayos: los ensayos
  de las specs 008 a 020 se escribieron a mano en cada test (`tests/_cases_*.py`).

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

- `hydraulic/permeability_models.py`: la permeabilidad anisótropa con `k2_k1` y `k1_angle_deg`, **el
  ángulo de K1 desde x, en grados y antihorario**. El ángulo de los ejes del material de esta spec
  usa el mismo convenio (D5).
- `geometry/anisotropic_surface.py` orienta criterios de equilibrio límite punto a punto: aquí no
  hace falta (D5, el ángulo es uno por material). **Nada que pedir a OGR-Core** (D21).
- OGR Slip2D no tiene elasticidad (es equilibrio límite).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| La ley de Hooke anisótropa en la notación de Voigt, con la deformación de corte ingenieril; la simetría de la rigidez (21 constantes) | Jaeger, Cook y Zimmerman (2007), §5.10, ecs. (5.170)–(5.173) | págs. 137–139 (PDF 150–152) |
| **La ortótropa** en ejes de simetría: rigidez (5.176)–(5.180), compliancias (5.181)–(5.184) y en módulos de ingeniero (5.185)–(5.188), «Amadei, 1983, p. 11»: εxx = τxx/Ex − νyx τyy/Ey − νzx τzz/Ez…, y **la reciprocidad νxy/Ex = νyx/Ey** | ídem, ecs. (5.176)–(5.188) | págs. 140–142 (PDF 153–155) |
| **La admisibilidad**: energía de deformación definida positiva; en la ortótropa E, G > 0, νij νji < 1 y la condición del determinante (5.191), de Amadei et al. (1987); en la transversalmente isótropa (5.200)–(5.201), de Pickering (1970) | ídem, ecs. (5.189)–(5.191) y (5.200)–(5.201) | págs. 142–143 (PDF 155–156) |
| **La transversalmente isótropa**: cinco constantes, el plano de isotropía con E = 2G(1 + ν) | ídem, ecs. (5.192)–(5.199) | págs. 142–143 (PDF 155–156) |
| La rotación de un tensor de segundo orden, τ′ = L τ Lᵀ | ídem, ec. (2.30); y el texto tras (5.180): «Hooke’s law will take this form … only if the coordinate system is aligned» | pág. 141 (PDF 154) |
| La unicidad de la solución elástica (con la que la del hueco anisótropo se comprueba como identidad, D19) | ídem, §5.9 | págs. 135–137 (PDF 148–150) |
| Invariantes del ensayo: la tensión media (2.153), J2 (2.163), el desviador σ1 − σ3 del triaxial (cap. 6, pág. 151), la deformación volumétrica (2.231) | ídem | págs. 40, 41, 151, 53 |
| q = √(3 J2) | de Souza Neto, Perić y Owen (2008), ec. (6.111) | pág. 163 |
| El triaxial: σ1 > σ2 = σ3, la presión de confinamiento y el desviador; la compresión uniaxial | Jaeger, Cook y Zimmerman (2007), §6.3–6.4 | págs. 148–152 |
| La resistencia de Mohr-Coulomb en el triaxial (lo que el banco reproduce con la ley de la 008): σ1 = 2 So cos φ/(1 − sin φ) + σ3 (1 + sin φ)/(1 − sin φ) | Jaeger, Cook y Zimmerman (2007), §4.5, ecs. (4.9)–(4.10) | págs. 91–92 (PDF 104–105) |
| La deformación equivalente de von Mises, √(2/3) ‖ε‖ (de la plástica, isócora) | de Souza Neto, Perić y Owen (2008), ec. (6.167) | pág. 179 (PDF 204) |

**Lo que no está y se buscó** (2026-12-12): Duncan y Chang (1970), ASCE JSMFD 96(SM5), de pago, sin
copia abierta; Duncan et al. (1980), UCB/GT/80-01, catalogado en el NISEE de Berkeley con la ficha
rota; Amadei (1983), Lekhnitskii (1963 y 1968), Christensen (1979) y Tomlinson (2001), sin copia.
Ninguna de las fuentes locales (Zienkiewicz y Taylor, de Souza Neto et al., Clausen, Davis y
Selvadurai, Yu, Crisfield) trata Duncan-Chang. **Erratas vistas en la página**: en Jaeger, Cook y
Zimmerman (2007), la (5.191) repite νyz νzy donde va νzx νxz (sus dos últimos términos son iguales por la reciprocidad: 2 νyx νzy νxz, bien); la (5.182) escribe
s12 = (c12 c23 − c12 c33)/D, donde por la inversa de una 3 × 3 va (c13 c23 − c12 c33)/D. Ninguna de
las dos se usa: la admisibilidad se comprueba con la matriz (D7) y la compliancia se arma de los
módulos de ingeniero (5.185)–(5.188).

### Las fichas releídas

- **`VER-STR-08`**: túnel de radio 1 m, campo hidrostático de 10 MPa; transversalmente isótropo con
  los estratos horizontales (θ = 0), Ex = 40 000, Ey = 20 000 MPa, νxy = 0.2, νxz = 0.25, Gxy =
  4000 MPa; malla radial de 840 Q8 y contorno fijo a 21 m. La solución transcrita (Lekhnitskii por
  Amadei) usa **a12 = −νxy/Ex** y no lleva νxz. **La reproducción P16b** comprobó que el programa de
  referencia lee su «v12» como el coeficiente que se divide por E2 (el ν21 de la notación de la
  ficha); y que, en deformación plana, la compliancia que entra es a11′ = (1 − ν1z²)/E1: la reducida
  de la deformación plana, por la que entra νxz. **El contorno fijo a 21 m** aparta la solución del
  medio infinito: en el isótropo (P01) u_r −0.68 %, lo que da (a/b)²(1 + 1/(1 − 2ν)) = 3/441.
- **`VER-STR-29`**: triaxiales drenados de Duncan y Chang (1970) sobre arena densa y suelta (K, Kur,
  n, Rf, c, φ, ν en la tabla); el confinamiento, 294.3 kPa, no está en la ficha sino en el manual de
  teoría (T07c §2.6); un solo Q8 en axisimetría. La comparación es con las curvas de la fuente, que
  no tenemos (D1). **`VER-STR-14` y `-15`**: zapatas con Duncan-Chang y Tomlinson (2001), referencia
  débil (unidades mezcladas, sin presión de referencia); van con la parte F.
- **`ENSAYO-LAB`** y **`POST-TRAY`** en el índice: 5 y 4 casos (STR-13 y STR-29, CNS-01, DYN-12 y
  JNT-22/23); los de las juntas son de la 025.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — : Duncan-Chang sin fuente | **Por decisión de la propietaria (2026-12-12)**: primero la elasticidad anisótropa, el banco de ensayos y las trayectorias (partes A a E); **Duncan-Chang es la parte F, a la espera de que ella deje Duncan y Chang (1970)** (y si puede Duncan et al. 1980) en `Bibliografia/Por ordenar`. Si al llegar a ella la fuente no está, la parte F queda planificada y sin programar, y la spec no se cierra con ella sin su OK. Las dudas 5, 6, 8 y 9 del borrador (Duncan-Chang) se deciden con la fuente. **La fuente llegó el 2026-12-13**: la parte F, D22–D32 | AGENTS.md: «No inventes, sobre todo fórmulas»; el criterio de carga y descarga y el esquema de integración no están en ninguna fuente local, y el manual del programa de referencia no es fuente |
| D2 | — : qué elasticidad | **La ortótropa** de Jaeger, Cook y Zimmerman (2007), ecs. (5.185)–(5.188), en ejes del material 1, 2, 3, **y la transversalmente isótropa como un caso suyo** (D4). Una ley elástica lineal, sin estado | §5.10; las dos que piden el borrador y la ficha |
| D3 | 1. Definición de ν12 | **La notación de la fuente**: **νij = −εj/εi en un ensayo uniaxial en la dirección i**, con la reciprocidad **νij/Ei = νji/Ej** (Jaeger, Cook y Zimmerman 2007, (5.185)–(5.188) y el texto tras (5.191), de Amadei 1983). Así la compliancia es Sii = 1/Ei y Sij = −νij/Ei = −νji/Ej. Es la de la solución de la ficha de `VER-STR-08` (a12 = −νxy/Ex). **No** la del programa de referencia (P16b: su «v12» es nuestro ν21). El diálogo lo dice en palabras («ν12: contracción en 2 / extensión en 1 al cargar en 1») y un ensayo uniaxial de un elemento lo comprueba (RF-2) | La fuente y la ficha coinciden; el otro programa no es fuente |
| D4 | 2. Erratas del catálogo (T07a §3.8) | **Resueltas con la fuente**: en 2D solo actúan las constantes normales y G12 (las deformaciones de corte fuera del plano son nulas: G13 y G23 no mueven el número, regla 7, y no se piden). **Transversalmente isótropa**: plano de isotropía 1–3 (contiene el eje 1 y el de fuera del plano), eje de simetría 2; **cinco constantes, E1, E2, ν12, ν13, G12**, y por la simetría E3 = E1 y ν32 = ν12, de donde ν23 = ν12 E2/E1 (reciprocidad). **Ortótropa**: **siete, E1, E2, E3, ν12, ν13, ν23, G12** | §5.10; regla 7 |
| D5 | 3. Orientación en 2D | **Ejes 1 y 2 en el plano del análisis, el 3 siempre fuera de él** (z en deformación plana, θ en axisimetría). **Un ángulo α por material, de x al eje 1, antihorario, en grados** (el convenio de `k1_angle_deg` del núcleo). La rotación alrededor del eje 3 no acopla los cortes de fuera del plano, así que **vale cualquier α en los dos análisis**: en axisimetría, con α = 0 y la transversalmente isótropa, es el suelo con el eje de simetría vertical (anisotropía cruzada); con otro α, un material de ejes inclinados en cada plano meridiano. Sin superficie anisótropa punto a punto (ningún caso la pide) | La rotación de (2.30) alrededor de un eje principal; la ficha (estratos con el rumbo fuera del plano) |
| D6 | 4. Deformación plana | **ε33 = 0**: de la compliancia S (en ejes globales, sobre σx, σy, σz, τxy) sale **σz = −(S31 σx + S32 σy + S34 τxy)/S33** y la compliancia reducida **bij = Sij − Si3 S3j / S33**, cuya inversa es la D de 3 × 3. Es lo que P16b midió en el programa de referencia (a11′ = (1 − ν1z²)/E1) y lo que entra en la solución del hueco (D19); por ella actúan E3, ν13 y ν23. En axisimetría, D = S⁻¹ de 4 × 4 sobre (r, z, θ, rz), sin reducir. Con constantes isótropas es la ec. (4.15) de Zienkiewicz y Taylor (σz = ν(σx + σy)), el límite que el test comprueba | Álgebra de la ley de Hooke con ε33 = 0 (deducida y comprobada en los tests) |
| D7 | RF-3: admisibilidad | **E1, E2, E3, G12 > 0 y la parte normal de la compliancia (3 × 3) definida positiva**, comprobada por sus menores principales: **1 − ν12 ν21 > 0, 1 − ν13 ν31 > 0, 1 − ν23 ν32 > 0** (5.190) y **det > 0** (la (5.191) sin su errata). La transversalmente isótropa, además −1 < ν13 < 1 (5.200). El mensaje dice el material y la condición que falla; nada se corrige en silencio | Jaeger, Cook y Zimmerman (2007), (5.189)–(5.191), (5.200)–(5.201) |
| D8 | — : la anisotropía y la plasticidad | **Una ley elástica de su propio tipo** (`anisotropic`, tipo 5 de la tabla), **sin plasticidad** (como el programa de referencia, P16: «Material Type queda en Elastic»). Un material anisótropo es elástico a todos los efectos: un escalón por fase si todos lo son, nunca se reduce en el SSR, sin factor de resistencia. **Se niega**: con elementos infinitos (piden E y ν isótropos, spec 016), con E variable con la profundidad (020, D13) y con el no drenado y la consolidación (019: el acoplamiento no tiene fuente con una rigidez anisótropa aquí). Lo que no pregunta por E y ν (fases, cargas, agua, juntas, bulones, revestimientos) funciona igual | Ningún caso pide plasticidad anisótropa (la resistencia anisótropa es la 025) |
| D9 | RF-13: Python y Rust | **Solo en la referencia de Python**, como la curva potencial (spec 020, D10): ante una fila de tipo 5, la variante de Rust integra la fase con la referencia, y el diálogo lo dice («más lento»). **No se toca `rust/`** (sería una rama `dev/…` que ella elige). La elasticidad isótropa no cambia un bit ni se hace más lenta (RNF) | AGENTS.md; el precedente de la 020 |
| D10 | RF-4: ejes del material | **Las tensiones y deformaciones en ejes del material** (σ11, σ22, τ12 y ε11, ε22, γ12) como magnitudes de los resultados que necesitan la ley del punto (`NEEDS_LAW`): en un material isótropo o sin ángulo, los ejes globales. **La rotación, en un único sitio** (`engine/reference/anisotropic.py`), que usan la ley y los resultados | Regla 10 por analogía: un solo sitio |
| D11 | 7. Otras elasticidades no lineales | **Fuera**, a la spec que las pida (ningún caso del índice): las de T07a §3 (potencial en p, degradación del corte) y las viscoelásticas | Sin caso ni fuente |
| D12 | 10. Dónde vive el banco | **Aquí**, en tres capas: el motor (`engine/laboratory.py`: el punto y el modelo de un elemento, sin unidades), el modelo (`model/laboratory.py`: el ensayo del usuario, en kPa y compresión positiva, con la conversión del sitio único) y la ventana. **El corte directo de las juntas (015, RF-7) queda para la 025**. El ensayo **no se guarda en el proyecto** (no cambia el archivo): se define en el diálogo, se calcula y se exporta (tabla) | Primera spec que lo necesita; sin un caso que pida guardarlo |
| D13 | — : qué ensayos | **Estados homogéneos** en **axisimetría** (la probeta del triaxial: r, z, θ con σθ = σr) **y en deformación plana** (biaxial: x, y con εz = 0). Un ensayo es **una tensión inicial isótropa σ0 y una serie de tramos**; en cada tramo, **cada una de las dos direcciones (lateral y axial) controlada por su tensión o por su deformación**, en totales (regla 10), con su número de escalones. Los ensayos con nombre son tramos ya hechos: **triaxial drenado de compresión y de extensión** (lateral σ = σ0, axial ε), **a volumen constante** (εlat = −εax/2 en axisimetría, −εax en deformación plana; los dos controlados por deformación), **edométrico** (εlat = 0, axial σ o ε), **uniaxial** (lateral σ = 0) y **una trayectoria en p–q** (las dos tensiones de (p, q)). Descarga y recarga, con más tramos | El borrador (RF-9); lo que el motor sabe imponer |
| D14 | — : los dos niveles | **El punto**: la ley sola, con un Newton sobre las componentes controladas por tensión con la tangente consistente de la ley (Box 4.2 de de Souza Neto et al. con el estado del principio del escalón), hasta 1e-12 relativo, con el predictor elástico como primer tanteo (como la primera corrección del motor). **El elemento**: una probeta de 1 × 1 m, apoyada en el eje (o en x = 0) y en la base, con la presión en la cara lateral y en la de arriba o, en una dirección controlada por deformación, **su campo homogéneo impuesto en todos los nudos no sujetos en ella** (enmienda de la implementación, CHANGELOG_v0.0.90: con solo la cara, el primer tanteo del motor no es homogéneo y Mohr-Coulomb con ψ = 0 falla en su vértice), calculada por `engine.analysis` como cualquier modelo, **con el tipo de elemento que se elija (T3, T6, Q4 o Q8)**: dos triángulos por la diagonal, o un cuadrilátero; **el Q8 con 2 × 2 en una malla de 2 × 2 celdas** (uno solo tiene su modo de energía nula, 021, D3) | La duda 11: con cualquier elemento que pase la parcela el estado sale exacto, y el test lo comprueba con los cuatro. El elemento no mueve el número (es la identidad): lo que se prueba es el elemento, y su efecto se ve en la diferencia que da el banco (regla 7) |
| D15 | RF-10: la identidad | **Las dos curvas, iguales a 1e-8 relativo** (el elemento con la tolerancia de convergencia apretada a 1e-10 en el banco) con la elástica isótropa, la anisótropa y Mohr-Coulomb (con su plasticidad). Si no, el ensayo **lo dice** con la mayor diferencia y no da las curvas por buenas | RF-10 |
| D16 | RF-11: magnitudes | En cada escalón, en **compresión positiva y acortamiento positivo** (la conversión de `model/conventions.py`): σlat, σax, σz o σθ; εlat, εax, εz o εθ; **p = (σ1 + σ2 + σ3)/3** (JCZ 2.153), **q = √(3 J2)** (de Souza Neto 6.111), **el desviador σax − σlat** con su signo (JCZ, cap. 6), **εv = ε1 + ε2 + ε3** (JCZ 2.231), **εq = √(2/3 e:e)** con e el desviador de la deformación tensorial (en el triaxial, 2/3 |εax − εlat|: la forma de la deformación equivalente de von Mises de de Souza Neto et al., ec. 6.167, aplicada al desviador de la total, que no es isócora) y **σ1/σ3** (vacío si σ3 ≤ 0). Sin el exceso de presión: el banco es drenado (el no drenado es de la 019 y no se trae aquí). La tabla se exporta en CSV | El borrador, con las definiciones de las fuentes |
| D17 | — : la ventana | **Materiales**: la ley «Elástica anisótropa» con su tipo (transversalmente isótropa u ortótropa), sus constantes y el ángulo, con la definición de cada ν en palabras y el «más lento» de D9. **Análisis > Ensayo de laboratorio…**: el material del proyecto, el análisis, σ0, los tramos (con los ensayos con nombre para rellenarlos), el nivel (punto, elemento o los dos), el elemento, Calcular, las curvas (q–εax, εv–εax, p–q, σ1/σ3–εax, con `ogr_ui.xy_chart`) y Exportar | Reglas 2, 3 y 12 |
| D18 | 11. Elemento de los ensayos | Contestada por D14: **la spec 021 no hacía falta para la fase 5** (el estado homogéneo es exacto con T3 y T6), y con el Q8 de las fichas la probeta lleva 2 × 2 celdas | La prueba de la parcela |
| D19 | Validación | **061, `VER-STR-08`**: el hueco de radio 1 m en el cuadrado de 100 m de los casos 005 y 057, malla mapeada de Q8 (la de 057), transversalmente isótropo con las constantes de la ficha **en la notación de D3** y α = 0; σθ en los puntos de Gauss del primer anillo y ux, uy en los nudos de la pared, frente a la solución de Lekhnitskii transcrita en la ficha **con las compliancias reducidas de D6**. **La ficha no es fuente**: la solución se **comprueba como identidad** en `comprobaciones/lekhnitskii.py` (cumple el equilibrio y la compatibilidad, deja libre el borde del hueco, tiende al campo lejano y sus desplazamientos dan las deformaciones de Hooke; por la unicidad de §5.9, es la solución), y con α ≠ 0 se compara girada. Tolerancias, antes de medir (T0b): **1 % en σθ y 0.5 % en ux, uy** (las de 057 y 005: 0.5 %; σθ a 1 % porque varía con el ángulo). **Identidades en la suite**: el ensayo uniaxial de un elemento (RF-2, ν12 y ν21); el límite isótropo; el giro (α y α + 180° iguales; material y carga girados lo mismo); la reciprocidad; el banco: el punto y el elemento iguales (D15), el triaxial elástico con pendiente E y el de Mohr-Coulomb con la resistencia (4.10) de JCZ. `VER-STR-29`, `-14` y `-15`, con la parte F | Regla 1: identidad comprobada y unicidad; la ficha solo da las constantes |
| D20 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.88**, el motor (la ley, la rotación, la admisibilidad, la delegación de Rust, lo que pregunta por E y ν); **B, v0.0.89**, el modelo (el material, sus reglas), el archivo 17, la traducción, el informe, las operaciones y las magnitudes en ejes del material; **C, v0.0.90**, el banco sin Qt (motor, modelo, operación); **D, v0.0.91**, la ventana (materiales y ensayo); **E, v0.0.92**, el caso 061 y el cierre de A–D; **F**, Duncan-Chang cuando haya fuente | Como la 017 a la 021 |
| D21 | — : el núcleo | **Nada que pedir a OGR-Core**: ni las leyes ni el banco son del núcleo; el ángulo sigue el convenio de su permeabilidad (D5) | RF-8 del proyecto |
| D22 | — : la ley | **Duncan y Chang (1970)**: Ei = K pa (σ3/pa)^n, (σ1 − σ3)f de Mohr-Coulomb, Et = (1 − Rf S)² Ei en carga primaria y Eur = Kur pa (σ3/pa)^n en descarga y recarga; incremental e isótropa en cada incremento (su ec. 15). **σ1 y σ3 son la mayor y la menor de las TRES tensiones principales en compresión positiva** (en deformación plana entra σz; en axisimetría, σθ; la fuente, pág. 1636), convertidas en la ley desde la tracción positiva del motor (regla 10). Una ley de su tipo (`duncan_chang`, **tipo 6**), parámetros K, Kur, n, Rf, c, φ, pa, la forma de ν y E_f | La fuente (tabla de arriba) |
| D23 | 5. Carga y descarga | **El criterio de la fuente**: Eur si σ1 − σ3 queda por debajo del máximo que el punto ha tenido antes (págs. 1644–1645). **La variable de historia es ese máximo**, qmax (un estado por punto), referida al mayor de qmax y del desviador al empezar el escalón: **la tensión inicial cuenta como «previously subjected»**. En un escalón, **descarga si con Eur el desviador al final del escalón queda por debajo de qmax**; si no, carga primaria, y **un escalón que cruza qmax en recarga se parte donde lo alcanza** (Eur antes y carga primaria después; T15: sin partirlo, el error es de primer orden). Al acabar, qmax = max(qmax, q final). El mismo n en las dos ramas (pág. 1641; Duncan et al. 1980, pág. 13) | La fuente; la tensión inicial, por su pág. 1636 («any arbitrary initial stress conditions») |
| D24 | 6. Poisson | **Por material, una de dos** (decisión de la propietaria, 2026-12-13): **ν constante** (Duncan y Chang 1970, págs. 1642 y 1644; su ec. 15) **o el módulo volumétrico** B = Kb pa (σ3/pa)^m (Duncan et al. 1980, ec. 10), **con sus límites E/3 ≤ B ≤ 17 E** (pág. 18) y la rigidez de su ec. (1), la isótropa con K = B y G = 3BE/(9B − E). La fuente escribe los límites con Et; **se aplican al módulo que actúa (Et, Eur o E_f)**, porque su fin es 0 ≤ νt ≤ 0.49. B es el mismo en carga y en descarga (no depende del nivel de tensión, pág. 13) | Las dos fuentes; la extensión de los límites, dicha aquí |
| D25 | 8. Esquema | **El de la fuente, resuelto exacto**: el módulo con las tensiones medias del escalón (pág. 1642): la ley resuelve **σfin = σini + D(½(σini + σfin)) Δε** (un Newton local; si no converge, punto fijo; si tampoco, el punto no se puede actualizar y el motor corta el escalón, spec 007). Es la regla del punto medio: de segundo orden, y la hipérbola exacta en el límite (T15). **Los dos saltos del módulo de la fuente se parten donde se alcanzan** (Eur → Et en qmax; (1 − Rf)² Ei → E_f en S = 1), por falsa posición sobre la fracción del incremento, y un escalón cuya media no se encuentra se parte por mitades. La fuente estimaba las medias extrapolando (pág. 1646); aquí no hace falta. **La tangente consistente**, por la función implícita de esa ecuación (derivadas analíticas, comprobadas con diferencias en los tests). Lo que dice el resultado (regla 12): el esquema y el número de escalones. **No se hace** la sustepping de Potts y Zdravković (ap. IX.1.6). **En el cálculo, el escalón de D33**; este, en el punto | La fuente; Potts y Zdravković como la alternativa conocida |
| D26 | RF-11: la rotura | **El módulo de rotura de la fuente** (decisión de la propietaria, 2026-12-13): con S ≥ 1 (o (σ1 − σ3)f ≤ 0), **E = E_f, un parámetro del material sin valor por defecto**, > 0; **sin plasticidad**: la tensión puede pasar de la envolvente lo que E_f deje, y lo dice el modo del punto (`SHEAR`) y su recuento con el resultado | La fuente, págs. 1643 y 1648 |
| D27 | RF-14: σ3 ≤ 0 | **Como la rotura** (decisión de la propietaria, 2026-12-13): **E = E_f** en las dos ramas y el modo `TENSION`. **Ningún módulo baja de E_f**: E = max(Et o Eur, E_f). En la forma E–B, el B de (10) con σ3 ≤ 0 vale 0 y los límites lo llevan a E/3 (continuo con σ3 → 0⁺ si m > 0) | Las fuentes no lo dicen; con c = 0 coincide con su definición ((σ1 − σ3)f = 0) |
| D28 | 9. Presión de referencia | **pa, un parámetro del material con 1 atm = 101.325 kPa por defecto, mostrado con el resultado y en el informe** (regla 12). La fuente: la presión atmosférica en las unidades de σ3 (Duncan et al. 1980, pág. 8); su fig. 19 la confirma (K = 47 → Ei = 50 t/ft²) | La fuente |
| D29 | RF-11: con qué no va | **Se niega con su regla (`duncan_chang`)**: el SSR (ni la fuente ni la spec 009 tienen regla para reducir esta ley), el no drenado de la 019 (la fuente hace el no drenado en totales, con los parámetros de un ensayo UU, pág. 1636: es un material más), la consolidación, los elementos infinitos y las variaciones con la profundidad. **Parámetros**: K, Kur, pa, E_f > 0; n ≥ 0 (con n < 0, Ei → ∞ al bajar σ3); 0 < Rf < 1 (pág. 1631); c ≥ 0, 0 ≤ φ < 90°, y c > 0 o φ > 0; ν constante en [0, 0.5); Kb > 0 y m finito | La fuente; lo demás, para no hacer nada en silencio (regla 7) |
| D30 | RF-13: Python, Rust y el motor | **Solo en la referencia de Python** (tipo 6 en `PYTHON_ONLY`), como D9. **La primera corrección de cada escalón** usa la tangente de la variante con incremento nulo, no la rigidez de E y ν (la ley no tiene un E fijo); el resto del motor no cambia. Los resultados: la ley en la tabla del archivo, qmax en el estado del punto, los modos | D9; spec 007 |
| D31 | Validación de F | **Identidades en el banco** (regla 8): a σ3 constante y con escalones cada vez más pequeños, **la hipérbola (4)** (segundo orden, y el límite a 1e-6); la rama de descarga con pendiente Eur; ν y B de un tramo isótropo y de uno a volumen constante; el punto y la probeta iguales (D15); los límites de B. **Tres casos de la fuente, como `comparacion`** (con sus curvas calculadas leídas de la figura, con la tolerancia de la lectura escrita antes de medir): **062, `VER-STR-29`**, los triaxiales con descarga de las figs. 15 (densa) y 16 (suelta) con ν = 0.3; **063, `VER-STR-15`**, la zapata circular en arcilla de la fig. 19 (axisimetría); **064, `VER-STR-14`**, la zapata modelo en arena de la fig. 18 (deformación plana), con el K0 y la geometría del pozo que la fuente no da, dichos en la ficha | Regla 1: la curva calculada por la fuente es su resultado, no el de un programa de referencia |
| D32 | Partes y versiones de F | **F1, v0.0.93**, el motor (la ley, la primera corrección, sus reglas); **F2, v0.0.94**, el modelo, el archivo 18, la traducción, el informe, las operaciones, el banco y la ventana; **F3, v0.0.95**, el caso 062; **F4, v0.0.96**, el caso 063; **F5, v0.0.97**, el caso 064 y el cierre | Como A–E |
| D33 | El escalón del cálculo (por lo encontrado en la v0.0.95) | **El escalón de elementos finitos de la fuente** (decisión de la propietaria del 2026-12-13, tras la evaluación de las tres salidas, CHANGELOG_v0.0.96): en el cálculo, la ley es **lineal en cada escalón** («the soil is assumed to behave linearly under each increment of load», pág. 1642), con el módulo de las tensiones medias **estimadas extrapolando** el cambio de tensión del escalón anterior del punto (pág. 1646): σm = σ0 + Δσprev/2 (en el primer escalón del punto, σ0), y **la rama decidida en σm** (carga primaria si su q alcanza qref; si no, descarga y recarga). Cada escalón queda en equilibrio con su primera corrección, y los saltos de la ley (la rama en la carga neutra, E_f en S = 1), con los que el Newton sobre la actualización exacta de D25 no pasaba de 5 psi en 064, caen entre escalones. **El estado**: qmax y Δσ (cinco valores). La extrapolación es por escalones (los incrementos iguales de la fuente): un escalón partido por el motor, o el primero de una fase, extrapola el escalón anterior entero. **El orden**: segundo en carga primaria; primero en una recarga que pasa qmax (el escalón que la cruza va entero con Eur). **D25 queda para el punto**: el banco con `exact` y el caso 062 (los caminos de tensión de la fuente, «divided into small increments», pág. 1643); por defecto, el punto del banco integra con el escalón del cálculo (la identidad punto–probeta, D15). **Medido y rechazado**: el Newton completo, con la rama fija por escalón y el modificado (la matriz del inicio del escalón, Potts y Zdravković 1999, cap. 9): ninguno pasa de 5 psi en 064; el Euler del inicio del escalón: de primer orden y no es el de la fuente. **No se hace** (sin fuente para esta ley): mantener el módulo volumétrico en rotura. Lo que dice el resultado: el esquema y el número de escalones (regla 12) | La fuente; Potts y Zdravković (1999), cap. 9 (la deriva del método tangente: aquí se mide con los escalones) |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila de la 022 (fase 5) dice el orden y lo que espera fuente.
- **Las specs 023, 024 y 026**: validan sus leyes con el banco de la parte C; la 023 (Cam-Clay) con
  `VER-STR-13`, un triaxial de un Q8 en axisimetría (con el banco, 2 × 2 Q8 o T6).
- **La 025** (resistencia anisótropa): puede apoyarse en la anisotropía elástica de esta (D8 la deja
  sin plasticidad) y trae el corte directo de juntas al banco (D12).
- **OGR-Core**: nada.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-12: lo encontrado, en «Revisión del 2026-12-12».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada.
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir».
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1–D21).

## Depende de

- Spec 002 (motor elástico, deformación plana y axisimetría, desplazamientos impuestos), 007
  (escalones y Newton), 008 (el contrato de ley y Mohr-Coulomb), 005 (magnitudes), 006 (diálogos,
  menús, gráficos), 020 (la delegación de Rust, D10) y 021 (los cuadriláteros y la malla mapeada del
  caso 061).

## Contexto y objetivo

El motor solo tiene elasticidad isótropa. Dos familias de la fase 5 cambian la rigidez sin
plasticidad propia: la **anisótropa** (`ELAS-ANISO`: transversalmente isótropa, cinco constantes, y
ortótropa, siete en 2D, en ejes del material), que pide `VER-STR-08`, y la **no lineal hiperbólica de
Duncan y Chang (1970)** (`DC`), que piden `VER-STR-14`, `-15` y `-29` y que espera su fuente (D1). La
anisotropía es además la rigidez de modelos posteriores (hinchamiento, T07b §8; T07c §4).

Esta spec trae también lo que validan todas las leyes de la fase: la **simulación de ensayos de
laboratorio** (`ENSAYO-LAB`) y las **trayectorias de tensión y curvas en un punto** (`POST-TRAY`).
La regla 8 exige probar cada ley en un punto de Gauss contra su fuente: este es ese banco de
pruebas, en la referencia en Python y en el modelo de un elemento.

## Usuarios / actores

- **El ingeniero de rocas**, con macizos estratificados o esquistosos; **el ingeniero de suelos**,
  con suelos de anisotropía cruzada (y, con la parte F, de rigidez dependiente de la tensión).
- **El investigador y el docente**, que simulan un ensayo y comparan con el laboratorio.
- **Las specs 023 a 026**, que validan sus leyes con el mismo banco; **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero dar las constantes de un material transversalmente isótropo u ortótropo
  y el ángulo de sus ejes, y saber sin ambigüedad qué significa cada coeficiente de Poisson.
- H2: Como ingeniero quiero ver las tensiones en los ejes del material.
- H3: Como investigador quiero simular un ensayo triaxial, edométrico, uniaxial o a volumen
  constante (carga, descarga y recarga; con control de tensión o de deformación) y obtener sus
  curvas y su trayectoria p–q.
- H4: Como desarrollador quiero que el ensayo en un punto y el ensayo con un elemento den lo mismo.
- H5 (parte F): Como ingeniero quiero un Duncan-Chang con descarga-recarga y rotura de
  Mohr-Coulomb, y ver con el resultado la presión de referencia y el esquema de integración.

## Requisitos funcionales (EARS)

**Elasticidad anisótropa (`ELAS-ANISO`)**

- RF-1: EL SISTEMA admite elasticidad transversalmente isótropa (E1, E2, ν12, ν13, G12) y ortótropa
  (E1, E2, E3, ν12, ν13, ν23, G12) en ejes del material, con un ángulo α de x al eje 1, en
  deformación plana (con ε33 = 0) y en axisimetría (D2, D4, D5, D6).
- RF-2: EL SISTEMA define cada coeficiente de Poisson por el ensayo que lo mide (νij = −εj/εi bajo
  σi, D3) y lo dice en el diálogo y en la documentación; un ensayo uniaxial de un elemento lo
  comprueba (regla 7).
- RF-3: SI las constantes no dan una compliancia definida positiva (D7), ENTONCES EL SISTEMA lo
  rechaza con el material y la condición, sin corregirlo.
- RF-4: EL SISTEMA da las tensiones y deformaciones en ejes globales y en ejes del material, con el
  giro hecho en un único sitio (D10).
- RF-5: SI un material anisótropo se usa con elementos infinitos, E variable con la profundidad, el
  no drenado o la consolidación, ENTONCES EL SISTEMA lo niega con su regla (D8).

**Ensayos de laboratorio (`ENSAYO-LAB`) y trayectorias (`POST-TRAY`)**

- RF-6: EL SISTEMA simula ensayos de estado homogéneo en axisimetría y en deformación plana, con una
  tensión inicial isótropa y tramos con cada dirección controlada por su tensión o su deformación,
  en totales (D13), en dos niveles: un punto de Gauss sin malla y una probeta de uno o pocos
  elementos calculada por el motor normal (D14).
- RF-7: CUANDO las dos simulaciones usan la misma ley y los mismos tramos, EL SISTEMA da el mismo
  resultado a 1e-8; si no, lo dice con la mayor diferencia (D15).
- RF-8: EL SISTEMA da por tramo y escalón las magnitudes de D16 en compresión positiva, con la
  conversión del sitio único de la regla 10, y las exporta a tabla.
- RF-9: Toda acción nueva (el material anisótropo, definir el ensayo, lanzarlo, ver sus curvas,
  exportarlas) está en un menú y todo texto pasa por `tr()` (reglas 2 y 3).

**Cada ley**

- RF-10: Cada ley tiene su referencia en Python (D9: Rust delega en ella), su prueba en un punto de
  Gauss contra su fuente (regla 8) y un test de signo en tracción positiva (regla 10).

**Duncan-Chang (`DC`), parte F, a la espera de la fuente (D1)**

- RF-11: EL SISTEMA integra la ley hiperbólica de Duncan y Chang (1970) con su módulo tangente de
  carga, su módulo de descarga-recarga, ν constante o el módulo volumétrico de Duncan et al. (1980)
  y el módulo de rotura de la fuente (D22, D24, D26).
- RF-12: EL SISTEMA decide carga o descarga-recarga con el criterio de la fuente, guarda en cada
  punto la variable de historia que lo decide y la da con el resultado (D23).
- RF-13: EL SISTEMA muestra con el resultado la presión de referencia, el esquema de integración del
  módulo dentro del escalón y el número de escalones (regla 12; D25, D28).
- RF-14: SI la tensión que gobierna el módulo deja de ser de compresión, o el módulo se anula,
  ENTONCES EL SISTEMA usa el módulo de rotura y lo dice; no devuelve un módulo nulo ni negativo
  (D27).

## Validación numérica

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| 061 (`VER-STR-08`) | Lekhnitskii por Amadei (1983), la solución de la ficha comprobada como identidad (D19); la ley, Jaeger, Cook y Zimmerman (2007), §5.10 | σθ en los puntos de Gauss del primer anillo (1 %) y ux, uy en los nudos de la pared (0.5 %), con la malla mapeada de Q8 |
| Ensayo uniaxial de un elemento (P16b) | La ley de Hooke de la fuente (5.185)–(5.188) | En axisimetría, cargando solo en el eje 1 (α = 90°, el eje 1 en z) y sin apoyo lateral, εr/εz = −ν12 y εθ/εz = −ν13; en deformación plana, el cociente de la reducida (D6). Fija qué es ν12 (RF-2) |
| Límite isótropo | Identidad | La anisótropa con constantes isótropas, igual a la elástica de la 002 a redondeo |
| Giro de los ejes | Identidad | α y α + 180° iguales; material y carga girados lo mismo dan lo mismo en ejes del material |
| El banco | Identidad (RF-7) y JCZ §4.5, §6.3–6.4 | Las mismas curvas en los dos niveles con la elástica, la anisótropa y Mohr-Coulomb; la pendiente E del triaxial elástico; la resistencia de Mohr-Coulomb (4.10) en el triaxial |
| Regla 7 | — | Cada constante, el ángulo y el tipo mueven el número; en el banco, cada control y el elemento |
| El punto Duncan-Chang (parte F) | Duncan y Chang (1970), ecs. (4), (12), (13); Duncan et al. (1980), ec. (10) y pág. 18 | La hipérbola (4) a σ3 constante, al converger los escalones (segundo orden); la pendiente Eur de la descarga; ν y B; el punto y la probeta iguales (D31) |
| 062 (`VER-STR-29`), comparación | Duncan y Chang (1970), figs. 15 y 16, sus curvas calculadas | εa en los vértices de las trayectorias con descarga, leídas de la figura |
| 063 (`VER-STR-15`), comparación | Duncan y Chang (1970), fig. 19 | El asiento frente a la presión de la zapata circular en arcilla, leído de la figura |
| 064 (`VER-STR-14`), comparación | Duncan y Chang (1970), fig. 18 | El asiento frente a la presión de la zapata modelo en arena, leído de la figura |

## Fuentes por conseguir

- ~~Duncan y Chang (1970) y Duncan et al. (1980)~~: conseguidos (2026-12-13, ahora en `09_Suelos_elasticidad_no_lineal`).
- Tomlinson (2001), *Foundation Design and Construction*, 7.ª ed., para `VER-STR-14` y `-15`.
- Amadei (1983) completaría D19 (la solución del hueco), que se comprueba como identidad sin él.

## Requisitos no funcionales

- La elasticidad isótropa da los mismos bits y no se hace más lenta (Rust sigue integrándola; la
  suite entera lo comprueba).
- El motor recibe las constantes y el ángulo en su sistema (radianes, unidades consistentes), sin
  unidades de usuario (regla 11).
- Sin dependencias nuevas; sin tocar `rust/` ni OGR-Core.

## Casos límite

- Constantes casi isótropas; un ν que lleva la compliancia al borde de lo admisible (det → 0); E1
  muy distinto de E2.
- Ángulos de 90° (ejes intercambiados), negativos y mayores de 180°.
- Ensayo a volumen constante con ν cercano a 0.5; edométrico con la rigidez lateral muy alta; un
  tramo de tensión que la ley no puede alcanzar (Mohr-Coulomb más allá de su resistencia): el punto
  no converge y lo dice con el tramo y el escalón.
- Un Q8 solo en la probeta: no (D14).

## Fuera de alcance

- Las otras elasticidades no lineales y las viscoelásticas (D11).
- La plasticidad anisótropa y la resistencia anisótropa (025), el hinchamiento (026), la
  permeabilidad anisótropa (017, del núcleo).
- La orientación punto a punto (superficie anisótropa).
- El ensayo no drenado con presión intersticial y el corte directo de juntas en el banco (019 y 025).
- Guardar los ensayos en el proyecto (D12).

## Criterios de finalización

- [x] Decisiones D1–D33 aprobadas por la propietaria (2026-12-13)
- [x] Todos los RF de A–E con su test en verde, y la regla 7 en cada opción nueva
- [x] La ley anisótropa probada en un punto de Gauss contra su fuente
- [x] El caso 061 dentro de la tolerancia fijada antes de medir, con su malla
- [x] El banco con su identidad de RF-7 en verde y con dientes
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»
- [x] Parte F: Duncan-Chang con su prueba en un punto contra la fuente y los casos 062 a 064
  (062 dentro; 063 y 064, hallazgos aceptados por la propietaria el 2026-12-13: CHANGELOG_v0.0.96
  y v0.0.97)

## Los RF, uno a uno (2026-12-12)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la ortótropa y la transversalmente isótropa, el ángulo, deformación plana con ε33 = 0 y axisimetría | `engine/reference/anisotropic.py`; `test_anisotropic_engine_v0088` |
| RF-2 | Hecho: νij = −εj/εi bajo σi, en el diálogo, en la documentación y en el informe; el uniaxial (en un punto y en el banco) lo comprueba | `anisotropic.py`, `gui/dialogs/materials.py`; `test_anisotropic_engine_v0088`, `test_laboratory_v0090` |
| RF-3 | Hecho: cada condición de (5.189)–(5.191), con el material y la condición | `anisotropic_problems`, `model._anisotropic_problems`; los dos tests |
| RF-4 | Hecho: σ11, σ22, τ12, ε11, ε22, γ12 en los resultados; el giro, en `anisotropic.py` | `results/quantities.py`; `test_anisotropic_model_v0089` |
| RF-5 | Hecho: la regla `anisotropic` del motor y del modelo | `engine/model.py`, `model/model.py`; `test_engine_input_v002`, `test_anisotropic_model_v0089` |
| RF-6 | Hecho: el punto y la probeta (T3, T6, Q4, Q8), los dos análisis, tramos con control de tensión o de deformación | `engine/laboratory.py`, `model/laboratory.py`; `test_laboratory_v0090` |
| RF-7 | Hecho: la identidad a 1e-8, dicha con el resultado | `laboratory.compare`; `test_laboratory_v0090` |
| RF-8 | Hecho: p, q, el desviador, εv, εq, σ1/σ3, en compresión positiva; el CSV | `model/laboratory.py`; `test_laboratory_v0090` |
| RF-9 | Hecho: Propiedades > Definir materiales y Análisis > Ensayo de laboratorio…, traducidos | `gui/dialogs/materials.py`, `gui/dialogs/laboratory.py`; `test_gui_anisotropic_v0091` |
| RF-10 | Hecho para la anisótropa: la referencia (Rust delega), su prueba en un punto contra la fuente, los signos en tracción positiva | `test_anisotropic_engine_v0088` |
| RF-11 | Hecho: Et, Eur, ν constante o B, E_f (D22–D27) | `engine/reference/duncan_chang.py`; `test_duncan_chang_engine_v0093` |
| RF-12 | Hecho: el criterio de la fuente con qmax en el estado del punto (D23), que el factor de resistencia no lee como marca | `duncan_chang.py`, `results/queries.py`; `test_duncan_chang_engine_v0093`, `test_duncan_chang_model_v0094` |
| RF-13 | Hecho: pa, la forma de ν, el esquema del escalón (el de la fuente en el cálculo, D33) y su dependencia del número de escalones con el resultado y en el informe | `model/translate.py`, `report/info.py`; `test_duncan_chang_model_v0094`, `test_duncan_chang_step_v0096` |
| RF-14 | Hecho: E_f con σ3 ≤ 0 y en rotura, nunca por debajo (D26, D27) | `duncan_chang.py`; `test_duncan_chang_engine_v0093` |
| Casos de F | 062 dentro de su tolerancia (v0.0.95); **063 y 064, hallazgos** con el escalón de D33 (v0.0.96, v0.0.97): ninguna malla de su familia cumple el criterio; 063, convergido a 1.5 t/ft², +49 % de la fuente; 064 se hunde entre 5 y 10 psi. Sin malla fijada, pendientes en la suite con su motivo | `test_case_062_v0095`, `test_duncan_chang_step_v0096`, `test_validation_cases_v001` (PENDING); `comprobaciones/estudio_063_064.txt` |

## Dudas abiertas

Las del borrador, resueltas en las decisiones: la 1 en D3, la 2 en D4, la 3 en D5, la 4 en D6, la 7
en D11, la 10 en D12 y la 11 en D14 y D18. Las de Duncan-Chang, con la fuente (2026-12-13): la 5 en D23, la 6 en D24, la 8 en D25 y la 9 en D28.

Las referencias P16 y P16b son de la carpeta A del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`, `reproducciones/`); T00, T07a y T07c,
de la carpeta C (`C_teoria/`).
