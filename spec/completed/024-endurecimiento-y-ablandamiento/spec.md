# Spec 024 — Endurecimiento y ablandamiento

> **Cerrada el 2026-12-14 por la propietaria** («ok, haz commit y súbelo»): D1–D24 aprobadas, con
> los hallazgos y «Los RF, uno a uno».
>
> **Hecha el 2026-12-13 (v0.0.102 a v0.0.105).** La ley de Vermeer y de Borst (1984) (la de la
> fuente y la tabla, con la dilatancia de Rowe) en el motor, el modelo (archivo 20), los
> resultados, el banco y la ventana; **el caso 066 cumple con 32 escalones por fila** (el peor,
> 0.61 % frente al 1 % escrito antes de medir; con 16, 1.23 %), y el punto del banco es el Euler
> implícito reducido de cada ensayo a 1e-12. **Hallazgos para su OK**: la errata o aproximación de
> la fuente en el ritmo de κ tras la (7.4) (D2); la lectura de la fuente confirmada con los picos de
> su fig. 7.3; la tabla que viaja con la ley y no en la fila (D24); `VER-CNS-01` fuera (D21); T3 y
> Q4 sin validar con la ley (D12); el banco no calcula en la probeta un ensayo con las dos
> direcciones en deformación (el de volumen constante: ningún grado de libertad libre; anterior a
> esta spec, dicho y sin cambiar). Lo que queda para su OK: D1–D24 y «Los RF, uno a uno».
>
> **Revisada el 2026-12-13 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 024 … hasta completar la spec»). Las dudas del borrador pasan a decisiones (D1–D24)
> tomadas con el código de la v0.0.101, el núcleo `ogr-core` v0.2.26 y las fuentes de
> `Referencias/Bibliografia` leídas para ello. **Las decisiones van con este documento para su OK**;
> las de fondo, las primeras a revisar: **la fuente y el modelo (D1)**: el libro de Pietruszczak
> (2010) en que se apoya el modelo del catálogo no está, y la ley se toma de **Vermeer y de Borst
> (1984)**, que trae entero un Mohr-Coulomb con endurecimiento por rozamiento y ablandamiento por
> cohesión y la dilatancia movilizada de Rowe; con ello **`VER-CNS-01` queda fuera** (D21: sus
> parámetros son de la otra formulación); la errata o aproximación de la (7.5) de la fuente (D2); la
> tabla, que no cabe en la tabla de materiales del motor (D3, D24); el estado inicial fuera de la
> superficie (D8); y el caso 066, contra la solución de la fuente en forma cerrada (D15). El cómo,
> en `plan.md`; las tareas, en `tasks.md`. Versiones (D19): **v0.0.102** (A, el motor),
> **v0.0.103** (B, el modelo, el archivo 20, los resultados y el banco), **v0.0.104** (C, la
> ventana) y **v0.0.105** (D, el caso 066 y el cierre). Lo que sigue a la revisión es el alcance
> revisado; donde el borrador no coincida, mandan las decisiones.

## Revisión del 2026-12-13

### Lo que hay hoy en el código (v0.0.101)

- **El contrato de ley** (`engine/reference/laws.py`, spec 008, D1): `integrate(stress, state,
  strain_increment)` → tensión, estado, modo y tangente consistente, con el estado por punto de
  ancho fijo por ley. Ocho leyes (tipos 0 a 7); **las de los tipos 4 a 7 solo en la referencia de
  Python** (`interface.PYTHON_ONLY`: la variante de Rust delega la fase entera en la referencia).
- **El Mohr-Coulomb perfecto** (`engine/reference/mohr_coulomb.py`, specs 001, 007, 008): el
  retorno de de Souza Neto et al. (2008, §8.2) en tensiones principales, **en forma cerrada para
  cada región** (el plano, las dos aristas, el vértice; Remark 8.1), la tangente de cada región
  (`principal_derivatives`) y su ensamblaje (App. A, `_tangent`), en deformación plana y en
  axisimetría. Con el corte a tracción de Clausen, la caída frágil a residual (`MC-RES`, D5 de la
  008) y el término viscoso de la 011. **Ningún endurecimiento.**
- **El estado inicial de una ley que lo necesita** se fija en el primer escalón del punto, desde la
  tensión del principio (Cam-Clay, 023, D7), con la superficie agrandada y marcada si la tensión
  queda fuera.
- **La tabla de materiales del motor** (`interface.MATERIAL_WIDTH` = 16 columnas por punto: el tipo,
  E, ν, doce parámetros y el término viscoso) es la que cruza a Rust (que comprueba el ancho, 16) y
  la que el archivo de resultados guarda por material para volver a construir las leyes
  (`results/store.laws`). **Una tabla de longitud variable no cabe en ella** (D24).
- **El banco de ensayos** (spec 022, `engine/laboratory.py`): el punto y la probeta, con el
  triaxial drenado, el biaxial en deformación plana y el triaxial a volumen constante; la probeta
  reanuda cada tramo (023).
- **Los modos** (spec 008, D11): SHEAR 1, TENSION 2, RESIDUAL 4, DRY 8 (Cam-Clay); la ventana
  dibuja los residuales y los del lado seco con su color.
- **Los resultados de una ley con estado** (023, D17): un tipo de magnitud propio (`cam_clay`) cuyo
  «tensor» sale del estado guardado de cada punto; el factor de resistencia por ley
  (`results/strength.py`).
- **El archivo** va por la versión 19.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

Ninguna ley con endurecimiento en el núcleo; las funciones tabuladas de equilibrio límite
(`CPhiFunction`, `ShearNormalFunction`) interpolan c y φ con la tensión normal, no con la
deformación plástica, y no sirven aquí. OGR Slip2D no tiene leyes tensión-deformación. **Nada que
pedir a OGR-Core** (D20).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **El parámetro de endurecimiento, la deformación plástica efectiva** ε̄ᵖ = ∫ √(⅔ ε̇ᵖᵀε̇ᵖ) dt, en principales √(⅔(ε̇₁ᵖ² + ε̇₂ᵖ² + ε̇₃ᵖ²)) | Vermeer y de Borst (1984), *HERON* 29(3), ecs. (6.3)–(6.4) | pág. 33 |
| **El endurecimiento por rozamiento**: sin φ* = 2 √(ε̄ᵖ εᶠ)/(ε̄ᵖ + εᶠ) sin φ si ε̄ᵖ < εᶠ, sin φ si no | ídem, ec. (6.8) (repetida en la pág. 38) | pág. 35 |
| **La función de fluencia**: f = τ* − σ* sin φ* − c*, con c* la **cohesión movilizada** («the term c cos φ* is simply replaced by c*»); tracción positiva, σ₁ la mayor compresión | ídem, ecs. (7.1), (6.11); de Borst (1986), ec. (4.24) | págs. 35, 37–38 |
| **El ablandamiento de la cohesión**: c* = c exp(−(ε̄ᵖ/εᶜ)²); «with c the cohesion of the intact material» | ídem, ec. (7.2); de Borst (1986), ec. (4.26) | pág. 38 |
| **El potencial** g = τ* − σ* sin ψ* y su flujo en un lado (7.4): ε̇₁ᵖ = −½λ(1 − sin ψ*), ε̇₂ᵖ = 0, ε̇₃ᵖ = ½λ(1 + sin ψ*); las aristas, «the corners», con dos procedimientos (cap. 4) | ídem, ecs. (7.3)–(7.4), (7.7) | págs. 39–42 |
| **La dilatancia movilizada de Rowe**: sin ψ* = (sin φ* − sin φcv)/(1 − sin φ* sin φcv), con sin φcv = (sin φ − sin ψ)/(1 − sin φ sin ψ) de los valores límite; «ψ* = 0° can be useful for φ* < φcv» en materiales sin huecos | ídem, ecs. (7.8)–(7.10); de Borst (1986), ecs. (4.33)–(4.35) | págs. 42–43 |
| **La integración a lo largo de una trayectoria de tensiones dada** (7.6a) y el módulo de endurecimiento (7.5) | ídem, ecs. (7.5)–(7.6) | págs. 40–41 |
| **Las curvas calculadas con el modelo**: triaxiales con E = 30 GPa, c = 10 MPa, φ = 30°, εᶠ = 2 %, εᶜ = 1 % y σ₃ = 0, −10, −20, −30, −40 MPa (sin ψ ni ν) | ídem, fig. 7.3; de Borst (1986), fig. 4.10 (σ₃ = −30) | pág. 39 |
| El ablandamiento como propiedad del material da resultados que dependen de la malla («not objective upon mesh refinement») | de Borst (1986), §4.4.2, págs. 67–69 | (spec 008) |
| El retorno de Mohr-Coulomb en tensiones principales, sus regiones y su tangente | de Souza Neto, Perić y Owen (2008), §8.2, Box 8.4, App. A | págs. 295–324, 736–738 |

**Errata o aproximación** (regla 6): la fuente escribe, tras la (7.4), ε̄̇ᵖ = λ √(⅓(1 + sin φ* sin
ψ*)), y la usa en (7.5b) y en la cuenta de la pág. 40 (√(1 + sin 35° sin 20°) = 1.094). Con el
flujo (7.4) en la definición (6.3) sale **λ √(⅓(1 + sin² ψ*))**; la pág. 33 advierte que lo que
sigue usa «a parameter which is either exactly or approximately equal to the effective strain». La
ley usa **la definición (6.3)**, integrada con la deformación plástica de cada escalón (D2); la
diferencia es de un 3–4 % en κ con ψ* = 20° y φ* = 35°, y nula con ψ* = φ*.

**Lo que se comprobó en la página** (`comprobaciones/figura_73.py`): los picos de la fig. 7.3
digitalizados (27.6, 39.4, 53.3, 69.6 y 85.9 MPa) salen de (7.1), (6.8) y (7.2) leídas así
(27.56, 39.32, 53.25, 68.73, 85.43) a 0.1–1.3 %; con c cos φ* en lugar de c* (la 6.11) los picos
serían otros. El pico de q en un triaxial con σ₃ fijo no depende de ψ ni de ν (q es función de κ
por la fluencia), y las mesetas finales (2σ₃ sin φ/(1 − sin φ) = 0, 20, 40, 60, 80) también salen.

**Lo que no está y se buscó** (2026-12-13): Pietruszczak (2010) (la base del modelo del catálogo,
T07c §1), Schanz y Vermeer (1996), Castro (1969), Kolymbas y Wu (1990), Alshibli y Sture (2000),
Widulinski et al. (2009), Vermeer (1978, 1984), Rowe (1962/1971): de pago o sin copia local. Yu
(2006, §6.6) trae un endurecimiento combinado de CASM, no este modelo; Davis y Selvadurai (2002) y
de Souza Neto et al. (2008), ningún endurecimiento por rozamiento.

### Las fichas releídas

- **`VER-CNS-01`** (siete series de triaxiales sobre cinco arenas): los parámetros de la tabla 1 son
  los de la formulación de Pietruszczak del programa de referencia (el parámetro A de su ley
  hiperbólica en tan φ, la deformación plástica *desviadora* y su potencial logarítmico de
  compactación-dilatancia, T07c ecs. 11.4–11.7), **ajustados por el manual a las curvas de
  laboratorio**, sin E ni ν (`[NO DOCUMENTADO]`), con tablas incompletas (D3: 14 filas visibles de
  más; D4: 12) y la duda 11 abierta. Con la ley de esta spec no se aplican: otra medida de la
  deformación, otra ley de un parámetro, otro potencial. Y aun con la misma ley, un ajuste a curvas
  de laboratorio no valida la integración (regla 1). **Queda PENDIENTE** (D21).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1. Fuente de la formulación | **La ley de Vermeer y de Borst (1984), §6–7** (la misma de de Borst 1986, §4.2): Mohr-Coulomb con **rozamiento y cohesión movilizados** que evolucionan con la **deformación plástica efectiva** κ (6.3), endurecimiento por rozamiento (6.8), ablandamiento por cohesión (7.2), potencial no asociado con la **dilatancia movilizada de Rowe** (7.9)–(7.10). Ley `strain_hardening`, **tipo 8**, clase `StrainHardening`, **solo en la referencia de Python** (`PYTHON_ONLY`: no se toca `rust/`; la identidad Python–Rust de RF-8 no se aplica). **El modelo del catálogo (Pietruszczak 2010: tan φ hiperbólica en la deformación desviadora, potencial logarítmico, casquete) no se hace**: sin el libro no hay fórmula comprobable, y el catálogo escribe sus ecuaciones con convenio dudoso (T07c §1.8). Si llega el libro, otra spec | La regla «no inventes»; la única fuente completa disponible |
| D2 | — : la ley | En tracción positiva, como la fuente: **f = τ* − σ* sin φ*(κ) − c*(κ)**, τ* = (σmáx − σmín)/2, σ* = −(σmáx + σmín)/2 (7.1); **g = τ* − σ* sin ψ*(κ)** (7.3); en las aristas, los dos lados con sus multiplicadores (el retorno de la 008, de Souza Neto Box 8.4, el «corner» de la fuente); **κ por la definición (6.3)**, Δκ = √(⅔ Σ Δεᵢᵖ²) con la deformación plástica del escalón, no por la expresión aproximada de la (7.5) (arriba) | La fuente; la definición frente a su aproximación, dicha |
| D3 | 3. Ley tabulada | **Dos leyes de endurecimiento, una por material**: (a) **la de la fuente**: sin φ* por (6.8) con φ y εᶠ (εᶠ = 0: φ* = φ siempre) y c* por (7.2) con la cohesión intacta c y εᶜ (sin εᶜ, c* = c constante); (b) **una tabla** (κ, φ, c) con φ en grados y **c la cohesión de Mohr-Coulomb** (c* = c cos φ, para que una tabla constante sea el Mohr-Coulomb de la 008), **lineal en κ entre filas y constante después de la última** (como la (6.8) después de εᶠ); la primera fila en κ = 0, κ estrictamente creciente (sin saltos verticales: D22), de 1 a 50 filas, 0 ≤ φ < 90, c ≥ 0. La interpolación lineal es una definición nuestra (la fuente dice «some function of the effective strain»), dicha en la documentación. Una tabla mal formada se rechaza con su frase (RF-7) | El borrador (H2); la fuente para la ley de un parámetro |
| D4 | — : la dilatancia | **Rowe** (7.9) con **φcv de (7.10)** con los valores **límite**: el φ de la ley de la fuente, o el de la **última fila** de la tabla (el último, el de deformaciones grandes), y **ψ la dilatancia límite** (dato del material, 0 ≤ ψ ≤ φ límite). Con una tabla de pico y caída hasta la última fila y ψ = 0, φcv es el rozamiento final: dilatancia nula al final. **Opción «sin contracción»**: ψ* = máx(ψ*, 0) (la fuente, pág. 43, para materiales sin huecos). **Los dos potenciales del catálogo no** (D1) | La fuente |
| D5 | 2. Qué mecanismos | **Solo el de corte.** Ni casquete ni corte a tracción: ningún caso los pide, y cada opción necesita su validación (regla 7). El Mohr-Coulomb con casquete (duda 8, T07a §5) tampoco | La opción (a) del borrador |
| D6 | 6. Ángulo de Lode | **No hace falta**: la fuente escribe la ley en tensiones principales (el hexágono de Mohr-Coulomb, con lados y aristas), y el retorno de la 008 es el mismo. El M(θ) del catálogo es ese Mohr-Coulomb escrito en invariantes | La fuente |
| D7 | — : el algoritmo | **Euler implícito en tensiones principales**: para un κ dado, el retorno es **el de Mohr-Coulomb perfecto de la 008 en forma cerrada** con c*(κ), φ*(κ) y ψ*(κ) (la región que toque: un lado, una arista o el vértice); **κ es la raíz de R(κ) = κ − κn − √⅔ ‖D⁻¹(σᵗʳ − σ(κ))‖**, una ecuación escalar que se resuelve con un método acotado (bisección con secante), desde κn: la dirección del flujo y el endurecimiento al **final** del escalón. **La tangente consistente** por la función implícita: la matriz de la región (008) más el término de κ, con las derivadas de c*, sin φ* y sin ψ* respecto a κ, analíticas (el test la compara con la derivada numérica), ensamblada como en la 008 (App. A). **El vértice** solo con c*, sin φ* y sin ψ* positivos (si no, `ReturnMappingError`, como en la 008). **Un ablandamiento más rápido que la elasticidad** (sin raíz) también es `ReturnMappingError`: el motor parte el escalón (spec 007) | El retorno validado de la 008; un esquema de primer orden que el caso 066 mide |
| D8 | — : el estado inicial | **κ₀, el menor κ ≥ 0 con el que la tensión inicial queda dentro o sobre la superficie**, fijado en el primer escalón que el punto integra con la ley (como Cam-Clay, 023, D7). Con una arena sin cohesión y φ*(0) = 0, la superficie inicial es el eje hidrostático: una tensión inicial con K₀ ≠ 1 está fuera, y sin esta regla el primer escalón la devolvería al eje con una deformación plástica sin carga. **Si κ₀ > 0, el punto queda marcado** y el resultado dice cuántos, por material; si ningún κ la admite (la tensión supera la resistencia máxima de la ley), el punto no se puede integrar (`ReturnMappingError`, con el elemento y la fase) | El precedente de la 023; una tensión inicial no puede producir deformación sin carga |
| D9 | RF-6: el ablandamiento | **Un bit nuevo del modo, `SOFTENING` (16)**, cuando el punto acaba un escalón plástico con la resistencia bajando con κ (∂f/∂κ > 0 en su tensión: la cohesión cae más deprisa de lo que sube el rozamiento, o una tabla que baja). La ventana lo dibuja con otro color, y **el resultado avisa una vez** de que la respuesta depende de la malla en un problema de contorno (de Borst 1986, §4.4.2), sin regularizarla | El borrador (RF-6); el precedente de DRY |
| D10 | — : signos | **La fuente ya está en tracción positiva** (σ₁ la mayor compresión, negativa): las fórmulas se usan tal cual, en la ordenación de la 008 (σ₁ ≥ σ₂ ≥ σ₃). Un test: un triaxial de compresión endurece, dilata con φ* > φcv y contrae con φ* < φcv | Regla 10 |
| D11 | — : elasticidad | **Lineal, E y ν** del material (la de la 008). Las otras elasticidades del catálogo, fuera | Lo que trae la fuente |
| D12 | — : el motor | Como Mohr-Coulomb: no `stress_dependent` (la elástica es constante). **`VALIDATED`: T6 y Q8, en deformación plana y en axisimetría** (el caso 066 en el punto, y la identidad del punto y la probeta con T6 y Q8 en los dos análisis, en la suite; el banco no corre con T3 y Q4 una ley que no está validada con ellos). T3 y Q4 fuera, como en la 023: sin un caso de contorno no hay prueba de su bloqueo con un flujo que pasa por volumen constante | Spec 008, D12; la 023 |
| D13 | 10. Reducción de resistencia | **Se niega con su regla** (`strain_hardening`): no hay fuente para decidir qué se reduce (φ límite, la tabla entera, la cohesión), y ningún caso la pide | Spec 009 no tiene regla para esta ley |
| D14 | 5. No drenado; con qué no va | **El triaxial no drenado, en el banco**, a volumen constante, **validado contra la solución de la fuente** (D15). **Se niega con su regla** (`strain_hardening`) hasta que un caso lo valide: el acoplamiento de la 019 (no drenado y consolidación), las variaciones con la profundidad y los valores por punto. **Con agua estática** (spec 010) **funciona**; los elementos infinitos también (toman la E y la ν del material, como con Mohr-Coulomb) | La 023; lo que se valida aquí |
| D15 | — : el caso | **066**, «triaxiales y biaxiales de endurecimiento y ablandamiento», **en el punto del banco**: (A) **los cinco triaxiales drenados de la fig. 7.3 de la fuente** (E = 30 GPa, c = 10 MPa, φ = 30°, εᶠ = 2 %, εᶜ = 1 %, σ₃ = 0 a 40 MPa; ψ = 10° y ν = 0.2, nuestros, porque la figura no los da) hasta εa = 3 %, con su pico y su ablandamiento; (B) un triaxial drenado con **una tabla** de pico y caída del rozamiento (una arena densa de ensayo, c = 0, φ desde 0°); (C) un **biaxial en deformación plana** (un lado de la superficie, no la arista); (D) un **triaxial a volumen constante**. En control de desplazamiento, 30 filas iguales de εa por ensayo. **La referencia**: la solución de las ecuaciones de la fuente **en forma cerrada en κ** (con σ₃ fijo la fluencia da q de κ; las deformaciones plásticas son integrales en κ del flujo por unidad de κ; la respuesta a una εa es la raíz en κ; «Eq. (7.6a) can be integrated when the stress path is given»), con cuadratura adaptativa (`tests/_strain_hardening_024.py`). **Tolerancia: 1 %** de su mayor valor absoluto en el ensayo, en q y εv (en el no drenado, q y p′), **en todas las filas**, escrita antes de medir el programa, con la estimación a priori del esquema (el mismo Euler implícito escrito en la forma reducida del ensayo, `comprobaciones/error_a_priori.py`: primer orden; un 20 % en εv con un escalón por fila en (B), el 1 % hacia 32). **Los escalones se fijan como la malla** (regla 9): el estudio con 1, 2, 4, …, 64 subescalones por fila elige el primero con el que cumplen los ocho. **Comparación** (no validación): los picos de la fig. 7.3 digitalizados (arriba) | Regla 1: las ecuaciones de la fuente resueltas sin el programa; regla 9 |
| D16 | — : el banco | **La ley en el punto y en la probeta**, con su estado inicial (D8); la identidad con T6 y Q8 en los dos análisis (a 1e-8; T3 y Q4, no: D12); los ensayos con nombre de la 022 valen. **Y la forma reducida del esquema** (la misma de la estimación a priori): el punto del banco la reproduce a 1e-9, que prueba que el retorno en tres dimensiones es el Euler implícito del ensayo | El banco de la 022 |
| D17 | RF-4, H3: resultados | **El estado por punto: κ, la marca de D8, φ* y c***. **Cuatro magnitudes** de un tipo nuevo (`strain_hardening`, del estado, solo con un material de esta ley): **κ**, **el rozamiento movilizado φ*** (grados), **la cohesión movilizada** como la de Mohr-Coulomb (c*/cos φ*) y **la dilatancia movilizada ψ*** (grados, de Rowe con el φcv del material). **El factor de resistencia**: el de Mohr-Coulomb con **la superficie última** (la que se alcanza «when all cohesion has vanished and when the frictional resistance has been mobilised fully», de Borst 1986, pág. 48): φ límite y c* límite (0 con ablandamiento, c sin él; con tabla, la última fila). **El informe**: la ley, sus parámetros o su tabla, la dilatancia (φcv), la integración en Python, los puntos marcados por material (D8) y los que acaban ablandando (D9) | RF-4, H3; regla 12 |
| D18 | — : el archivo | **La versión 20**: la ley `strain_hardening` con `sh_hardening` (`source` o `table`), `sh_phi`, `sh_psi`, `sh_c`, `sh_ef`, `sh_ec`, `sh_table` (lista de [κ, φ, c]) y `sh_dilatancy` (`rowe` o `no_contraction`), escritos solo si la ley es esa; lee la 19. Nombres propios (no los `phi`, `psi`, `cohesion` de Mohr-Coulomb): la c de esta ley es la de (7.1), no la de Mohr-Coulomb, y ψ no tiene el valor por defecto de la 008 | Como la 017 a la 019 |
| D19 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.102**, el motor (la ley, el tipo 8, `SOFTENING`, las reglas, el transporte de la tabla de D24) y sus tests en un punto; **B, v0.0.103**, el modelo, el archivo 20, la traducción, el informe, las operaciones, los resultados y el banco; **C, v0.0.104**, la ventana (Materiales con la tabla; el modo y las magnitudes en la interpretación); **D, v0.0.105**, el caso 066 y el cierre | Como la 021 a la 023 |
| D20 | — : el núcleo | **Nada que pedir a OGR-Core** | Arriba |
| D21 | 4, 5, 11. `VER-CNS-01` | **Fuera de esta spec; la ficha sigue PENDIENTE**, con el porqué (arriba) en su «Seguimiento». La duda 11 (el φ de Hostun densa) queda sin resolver: hace falta Schanz y Vermeer (1996) | Regla 1 |
| D22 | 7. Relación con `MC-RES` | **Cada ley con lo suyo**: la tabla no admite saltos verticales (κ estrictamente creciente) y no representa la caída instantánea de la 008 (`VER-STR-30`, `EJ-SEE-02`) | La propuesta del borrador |
| D23 | 8, 9. Casquete y frontera con la 026 | **Fuera**: el Mohr-Coulomb con casquete, hasta que un caso lo pida; los modelos de T07b §2 y §3, en la 026 (su fuente sigue siendo solo comercial) | El borrador |
| D24 | — : dónde va la tabla | **La tabla viaja con el objeto de la ley**: la fila de la tabla de materiales lleva la cabecera (la forma, φ y c límite, ψ, εᶠ, εᶜ, la opción de dilatancia, φcv y el número de filas) y **la geometría de la fase lleva, cuando alguna ley la necesita, los objetos de las leyes de sus puntos** (`interface.Geometry.laws`, opcional), que la referencia usa en lugar de reconstruirlas de las filas. Rust no la ve (la fase va entera a la referencia por `PYTHON_ONLY`). **El archivo de resultados guarda la cabecera**: lo que los resultados necesitan de la ley (el factor de resistencia con la superficie última, φcv para ψ*) está en ella o en el estado del punto (φ*, c*), y una ley reconstruida de su fila sin tabla no integra (lo dice si se le pide) | Ensanchar la tabla obliga a cambiar Rust (comprueba 16 columnas); la tabla cabe así sin tocarlo |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila de la 024 (fase 5) con lo hecho; `VER-CNS-01` sigue sin spec.
- **La ficha `VER-CNS-01`** (fuera del repositorio): su «Seguimiento» con D21.
- **La tabla de fuentes** de `Referencias/Bibliografia/00_LEEME.md`: Vermeer y de Borst (1984),
  §6–7 leído; de Borst (1986) §4.2 leído.

## Depende de

- Spec 008 (el contrato de ley, el retorno de Mohr-Coulomb y su tangente) y 007 (el control por
  desplazamiento y el corte del escalón).
- Spec 022: el banco de ensayos; spec 023: el estado inicial en el primer escalón y las magnitudes
  del estado.

## Contexto y objetivo

En arenas la plasticidad empieza con la carga: el rozamiento movilizado crece con la deformación
plástica hasta el de rotura; en un material cementado, además, la cohesión se pierde al fisurarse,
y la resistencia baja tras un pico que se va borrando con el confinamiento. La ley de Vermeer y de
Borst (1984) lo representa con un Mohr-Coulomb de rozamiento y cohesión movilizados, un parámetro de
endurecimiento (la deformación plástica efectiva) y la dilatancia de Rowe: contracción mientras el
rozamiento movilizado no llega al de volumen constante, dilatancia después.

**Qué ya cubre la 008 y no se repite aquí**: el Mohr-Coulomb con resistencia residual y el
frágil-plástico (`MC-RES`: caída a residual tras la primera plastificación). Aquí el ablandamiento
es **gradual**, gobernado por la deformación plástica, que es otra cosa (D22).

## Usuarios / actores

- **El ingeniero de suelos granulares**, que quiere rigidez y dilatancia realistas antes de la rotura.
- **El investigador**, que ajusta la ley a sus ensayos y la compara con el laboratorio en el banco.
- **Los casos de validación**; **la 026**, cuyos modelos de endurecimiento por corte son de la misma
  familia.

## Historias de usuario

- H1: Como ingeniero quiero dar el rozamiento y la dilatancia límite, la cohesión intacta y los
  parámetros de endurecimiento y ablandamiento, y obtener la curva de un triaxial drenado.
- H2: Como investigador quiero dar el rozamiento y la cohesión como tabla frente a la deformación
  plástica efectiva, con rama descendente, para reproducir el pico y el ablandamiento de una arena
  densa.
- H3: Como ingeniero quiero saber, con el resultado, qué puntos plastifican y cuáles ablandan, y qué
  valores movilizados tiene cada punto.

## Requisitos funcionales (EARS)

**La ley**

- RF-1: EL SISTEMA integra el Mohr-Coulomb de rozamiento y cohesión movilizados de la fuente (D2),
  con la ley de endurecimiento de la fuente o con una tabla (D3).
- RF-2: EL SISTEMA da la dilatancia movilizada de Rowe con el φcv de los valores límite, con la
  opción «sin contracción» (D4).
- RF-3: CUANDO la ley no endurece (una tabla de una fila, o εᶠ = 0 sin ablandamiento),
  EL SISTEMA da el Mohr-Coulomb perfecto de la 008 a redondeo (con la tabla, el de su φ y su c; con
  la ley de la fuente, el de c/cos φ).
- RF-4: EL SISTEMA guarda por punto κ, la marca de D8, φ* y c*, y da κ, φ*, la cohesión y la
  dilatancia movilizadas como magnitudes (D17).
- RF-5: CUANDO la tensión inicial de un punto queda fuera de su superficie en κ = 0, EL SISTEMA
  empieza con el κ₀ que la admite, marca el punto y lo dice (D8); SI ningún κ la admite,
  ENTONCES el punto no se puede integrar y el motor lo dice con el elemento y la fase.

**Ablandamiento y reglas transversales**

- RF-6: CUANDO un punto ablanda, EL SISTEMA lo marca (D9); el resultado avisa de que en un problema
  de contorno la respuesta depende de la malla, sin regularizarla en esta spec.
- RF-7: SI una tabla no empieza en κ = 0, no es estrictamente creciente, tiene más de 50 filas o
  valores fuera de rango, ENTONCES EL SISTEMA la rechaza con su frase; fuera de su último κ usa su
  última fila, y lo dice la documentación (D3).
- RF-8: La ley tiene su referencia en Python, su tangente comprobada contra la derivada numérica, su
  prueba en un punto de Gauss contra la fuente (regla 8: la solución en forma cerrada de D15) y un
  test de signo (regla 10). No tiene Rust (D1).
- RF-9: Cada opción (ley de la fuente o tabla, εᶜ, «sin contracción») lleva su test que mueve el
  número (regla 7); los textos pasan por `tr()` y las acciones están en un menú.
- RF-10: SI un modelo usa la ley con la reducción de resistencia, el acoplamiento con el agua de la
  019, una variación con la profundidad o valores por punto, ENTONCES EL SISTEMA lo rechaza con su
  regla (D13, D14).

## Validación numérica

| Caso | Referencia | Qué se compara |
|---|---|---|
| **066** (A) cinco triaxiales drenados, los de la fig. 7.3 | La solución de las ecuaciones de la fuente en forma cerrada en κ (D15) | q y εv frente a εa, 30 filas, 1 % |
| **066** (B) triaxial drenado con una tabla de pico y caída | ídem | ídem |
| **066** (C) biaxial en deformación plana | ídem, en un lado de la superficie | ídem |
| **066** (D) triaxial a volumen constante | ídem, con p de la deformación volumétrica plástica | q y p′ frente a εa |
| Fig. 7.3 de la fuente | Comparación (curvas calculadas por la fuente, sin ψ ni ν) | El pico de q de cada confinamiento |
| Límite sin endurecimiento | Identidad (RF-3) | Igual al Mohr-Coulomb de la 008 |
| El esquema del ensayo | Identidad (D16) | El punto del banco igual al Euler implícito reducido, a 1e-9 |
| Punto y probeta | Identidad (spec 022) | T6 y Q8 en los dos análisis, a 1e-8 |
| Regla 7 | — | Cada opción de RF-9 mueve el número |

## Requisitos no funcionales

- El motor recibe las tablas ya convertidas a sus unidades (regla 11); una tabla larga no debe hacer
  lenta la integración: la interpolación es una búsqueda en una lista de hasta 50 filas.

## Casos límite

- εᶠ = 0 (rozamiento pleno desde el principio); sin εᶜ (cohesión constante); tabla de una fila.
- Rozamiento inicial nulo y cohesión nula (la superficie inicial es el eje hidrostático: D8).
- Dilatancia límite igual al rozamiento límite (φcv = 0); la opción sin contracción.
- Pico y ablandamiento dentro de un escalón; descarga tras el pico (elástica, κ no cambia).
- El vértice con ψ* ≤ 0 (rechazado, como en la 008); un ablandamiento sin raíz (el escalón se parte).

## Fuera de alcance

- El modelo del catálogo de Pietruszczak (2010) y `VER-CNS-01` (D1, D21).
- El casquete, el corte a tracción y el Mohr-Coulomb con casquete (D5, D23).
- El Mohr-Coulomb residual y frágil-plástico (008); las leyes de junta con ablandamiento (015).
- La regularización del ablandamiento y la localización en bandas de corte.
- La reducción de resistencia con esta ley (D13); el acoplamiento con el agua (D14).
- Los modelos de endurecimiento de T07b §2 y §3 (026).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] La ley probada en un punto de Gauss contra su fuente y la identidad de RF-3
- [x] El caso 066 dentro de la tolerancia fijada antes de medir
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; la ficha `VER-CNS-01` con su «Seguimiento»

## Los RF, uno a uno (2026-12-13)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: el Mohr-Coulomb de rozamiento y cohesión movilizados con la ley de la fuente o una tabla, el retorno de D7 | `engine/reference/strain_hardening.py`; `test_strain_hardening_engine_v0102` |
| RF-2 | Hecho: Rowe con el φcv de los valores límite; sin contracción | ídem, `TestTheSign`; `TestRuleSeven` |
| RF-3 | Hecho: una tabla de una fila es el Mohr-Coulomb de la 008 a 1e-11; la ley de la fuente sin endurecer, el de c/cos φ | `TestTheLimitWithNoHardening` |
| RF-4 | Hecho: κ, la marca, φ* y c* por punto; cuatro magnitudes (κ, φ*, c, ψ*) | `results/quantities.py`; `test_strain_hardening_model_v0103::TestTheResults` |
| RF-5 | Hecho: κ₀ en el primer escalón, marcado y contado por material; imposible, rechazado | `TestTheInitialState`; el informe (`report/info.py`) |
| RF-6 | Hecho: el bit `SOFTENING`, su color y el aviso de la malla en el informe | `TestTheSign`; `test_gui_strain_hardening_v0104` |
| RF-7 | Hecho: la tabla mal formada, rechazada con su frase; constante tras la última fila | `TestTheRules`; `test_strain_hardening_model_v0103::TestTheRules` |
| RF-8 | Hecho, salvo la identidad con Rust (D1): la tangente contra diferencias, la forma cerrada de la fuente (066), el esquema reducido, el signo | `test_strain_hardening_engine_v0102`; `test_case_066_v0105` |
| RF-9 | Hecho: cada opción mueve el número; `tr()` y el menú de siempre | `TestRuleSeven`; `test_gui_strain_hardening_v0104` |
| RF-10 | Hecho: el SSR, el acoplamiento, las variaciones y los valores por punto, rechazados con su regla | `TestTheRules` de los dos archivos |

La referencia T00 y las T07 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`).
