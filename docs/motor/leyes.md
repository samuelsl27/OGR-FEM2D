# Las leyes constitutivas del motor

El contrato común de ley constitutiva (spec 008, D1 y RF-8), lo que lleva cada ley y cómo se añade
una. El código, en `ogr_fem2d/engine/reference/laws.py` (el contrato) y un módulo por ley en
`ogr_fem2d/engine/reference/`; su variante compilada, en `rust/src/`.

## El contrato

Una ley es un objeto inmutable (un `dataclass` congelado) con sus parámetros. Toda ley da:

| Qué | Para qué |
|---|---|
| `young`, `poisson` | La rigidez elástica: la del primer tanteo de cada escalón y la matriz elástica del solver |
| `n_state` | Cuántas variables de estado guarda en cada punto de integración: un número fijo por ley (0 en la elástica y en el Mohr-Coulomb perfecto) |
| `integrate(stress, state, strain_increment)` | La función constitutiva incremental de un punto (de Souza Neto et al. 2008, ec. 4.60): desde la tensión y el estado del **principio del escalón** y el incremento de deformación de todo el escalón, la tensión y el estado del final, el **modo** de rotura y la **tangente consistente** de esa actualización (ec. 4.81). Devuelve un `LawUpdate` |
| `replace(**cambios)` | Una copia con otros parámetros, de la misma ley (para el SSR de la spec 009; qué parámetros y con qué regla reduce cada ley es de esa spec) |

**Convenio** (regla 10): tracción positiva. Una tensión es (σxx, σyy, σzz, τxy) y el incremento de
deformación (Δεxx, Δεyy, Δγxy) en deformación plana, con una tangente de 3 × 3; en axisimetría, cuatro
componentes (r, z, θ, rz) y una tangente de 4 × 4. Los parámetros llegan en unidades coherentes y los
ángulos en radianes: las unidades del usuario y los grados se quedan en el modelo (regla 11).

**La tangente es obligatoria** (D1): el solver es un Newton completo (spec 001, D7, que descartó la
rigidez inicial). La derivada numérica solo se usa en los tests, para comprobarla.

**El modo** (D11) es un conjunto de bits, ampliable:

| Bit | Nombre | Qué dice |
|---|---|---|
| 0 | — | Elástico |
| 1 | `SHEAR` | Volvió a una superficie de corte |
| 2 | `TENSION` | Volvió a una superficie de tracción |
| 4 | `RESIDUAL` | El punto está en su resistencia residual |
| 8 | `DRY` | Volvió del lado seco de una ley de estado crítico, donde ablanda (spec 023, D12) |
| 16 | `SOFTENING` | Acabó el escalón plastificando con la resistencia de una ley de endurecimiento bajando con su parámetro (∂f/∂κ > 0; spec 024, D9) |
| 32 | `JOINT` | Una familia de planos de una roca diaclasada desliza o se abre en el escalón (spec 025, D12) |
| 64 | `CAP` | El punto vuelve al casquete de una ley con endurecimiento volumétrico (Hardening Soil, spec 026, D12) |
| 128 | `FAILURE` | Una ley con endurecimiento llega a su rotura de Mohr-Coulomb (Hardening Soil, spec 026, D12) |

## El estado en el bucle (D2)

El solver integra en cada iteración desde la tensión y el estado **del principio del escalón** (Box
4.2 de de Souza Neto et al.), y solo el escalón que converge se queda con el estado que dio: una
iteración, un incremento partido o una fase que no converge no dejan marca. El estado del final de
cada fase es el del principio de la siguiente (`analysis.py`).

### La caída frágil: la marca la pone el solver (D5 bis)

Una ley frágil (`brittle`: Mohr-Coulomb o Hoek-Brown con valores residuales) guarda una variable, la
**marca** del punto que ha roto. **La ley la lee y nunca la escribe**: sin marcar es su resistencia de
pico, perfectamente plástica; marcada, la residual, integrada desde la tensión con la que empezó el
incremento. El solver hace lo demás (`solver.py`, «The brittle drop»):

1. Resuelve el incremento con las marcas **fijas**: un problema perfectamente plástico, sin
   ablandamiento dentro de las iteraciones.
2. Al converger, los puntos sin marcar que acaban **en fluencia** han llegado a su pico: los marca,
   **todos a la vez**, y resuelve otra vez **el mismo incremento** desde su principio.
3. Repite hasta que ningún punto sin marcar fluye. Solo entonces se queda con el incremento: todo punto
   sin marcar está dentro de su superficie de pico y todo punto marcado ha caído a la residual.

`StageResult.repeats` cuenta los incrementos repetidos de la fase.

**Una marca por mecanismo** (spec 025, D10). Una ley con `marks_mechanisms` (la roca diaclasada: su
matriz y cada familia de planos) guarda **una marca por mecanismo** que lo tenga (la matriz si su ley
tiene residual, cada familia si su propiedad de junta lo tiene) y las lee igual, sin escribirlas;
su `reached(inicio, final)` dice, con el estado del principio del incremento y el del final de uno
convergido, qué mecanismos llegaron a su pico sin marcar (el estado del principio con esas marcas, o
`None`). El solver las pone y repite el incremento como en los pasos 2 y 3.

**Por qué fuera de las iteraciones.** Con una caída instantánea el incremento tiene muchos estados de
equilibrio que la ley admite (cualquier conjunto de puntos rotos cuyos vecinos sigan dentro del pico).
Con la marca decidida dentro de las iteraciones se llegaba a uno u otro según el camino de las
iteraciones, que no es un camino de equilibrio (de Borst 1986, nota de la pág. 27): en el hueco frágil
con la simetría axial impuesta el frente acababa entre un 0.5 % y un 5 % más allá de la solución
cerrada, según la malla y los escalones (changelog v0.0.18, T9). Con las marcas fijas, y donde romper
un punto nunca descarga a otro (las coronas de un hueco, que cargan en paralelo), las marcas suben
hacia las menos que la ley admite.

**Con la precisión de una celda** (lo que se midió en la v0.0.22, con los casos 011 y 012; changelog
v0.0.22). El frente del modelo es un borde de celda: dentro de una celda el desplazamiento es
cuadrático y sus puntos no pueden quedar a los dos lados del salto de tensión, así que la celda del
frente rompe entera o no rompe. Queda entre 0.2 celdas antes del frente de la solución y una después,
según dónde caigan los bordes, y las tensiones de fuera lo siguen (su error es unas tres cuartas
partes del error relativo del frente). **Refinar no lo arregla del todo, y no siempre da lo mismo con
otro número de escalones.** Junto al salto, los primeros puntos de la celda siguiente ven una tensión
algo mayor que la exacta (un 2 % del salto en el caso 011, sea cual sea el tamaño de la celda), y el
margen del lado elástico bajo el pico crece con la distancia al frente: con celdas pequeñas no hay
margen, y si una repetición del incremento deja una celda a medio romper, sus últimos puntos y los
primeros de la siguiente llegan al pico a la vez y rompe una celda más. Con las mallas de los casos
011 y 012 el frente es el mismo con 1 a 160 escalones; con 256 elementos rompe una celda o dos de
más en 8 de 40 mallas en el caso 011 y en 4 de 40 en el 012, y el frente cambia con los escalones en 3
y en 6. Es otro de los equilibrios que la ley admite, una celda más allá.

**Lo que no arregla: en dos dimensiones el resultado frágil depende de la malla.** Un material que
pierde resistencia al romper no tiene solución única, y el resultado no es objetivo al refinar la
malla: la deformación se concentra en los elementos que rompen primero y los demás se descargan (de
Borst 1986, §4.4.2, págs. 67–69, y §6.1, págs. 98–101; Sabet y de Borst 2019; Cai et al. 2007, pág.
264). Alrededor de un hueco, los puntos de una misma corona comparten la fuerza circunferencial en
serie: los primeros que rompen descargan a sus vecinos, que quedan intactos dentro de la zona rota
(esto último es lo que se midió aquí; ninguna fuente lo describe para el hueco). Las soluciones
cerradas del hueco frágil suponen la simetría axial (Hoek y Brown 1980, pág. 249: «in the interests of
simplicity, it is assumed that the strength reduces suddenly»), y quien las ha comprobado con
elementos finitos lo ha hecho con un modelo en axisimetría de un elemento de espesor (Sharan 2003,
pág. 820). Así se monta el caso 011; y el programa avisa, junto al resultado, de que un modelo con una
ley frágil depende de la malla (regla 12).

Cada punto lleva tantas variables como la ley del modelo que más guarde (`laws.state_width`); cada ley
lee sus primeras `n_state` y deja las demás como estaban. A la variante (`interface.py`) se le pasa el
estado como tercer argumento de `update` **solo si alguna ley del modelo guarda alguna**; un modelo
sin estado se resuelve exactamente como antes (comprobado bit a bit en la T1 de la spec 008,
`spec/completed/008-leyes-plasticas/comprobaciones/huella_casos.py`). Una variante que no devuelve el
estado para una ley que lo guarda se rechaza por su nombre.

## Las leyes

| Ley | Módulo | Estado | Fuente | Desde |
|---|---|---|---|---|
| Elástica isótropa | `elastic.py` | 0 | Zienkiewicz y Taylor (2000), ecs. (4.15)–(4.16) y (5.12) | spec 001 |
| Mohr-Coulomb perfecto, deformación plana | `mohr_coulomb.py` | 0 | de Souza Neto et al. (2008), §8.2 | spec 001 |
| — en axisimetría | `mohr_coulomb.py` | 0 | de Souza Neto et al. (2008), SUMC (p. 311, líneas 57–65) | spec 008, T4 |
| — el vértice con cualquier ψ, y la rigidez que toma allí la iteración, D_Koiter/α con α = 1500 (`convergencia.md`) | `mohr_coulomb.py` (`apex_stiffness`), `rust/src/mohr_coulomb.rs` | 0 | Clausen (2007), §5.1.3 y ecs. (8.5), (8.6) y (8.8); de Souza Neto et al. (2008), ecs. (8.81)–(8.83) | spec 038, v0.0.184 |
| — con corte a tracción (`tension`) | `mohr_coulomb.py` | 0 | Clausen (2007), §5.5, ecs. (5.25)–(5.29), tabla 5.4 | spec 008, T5 |
| — frágil, con residual (`residual_cohesion`, `residual_phi`, `residual_tension`) | `mohr_coulomb.py` | 1: la marca de rotura, que escribe el solver | Sin fuente del algoritmo (D5 y D5 bis); lo valida el hueco frágil de Park y Kim (2006) con la simetría axial impuesta, el caso 011 | spec 008, T6 y T9 |
| Drucker-Prager perfecto, deformación plana, con tres ajustes a Mohr-Coulomb (`fit`) | `drucker_prager.py` | 0 | de Souza Neto et al. (2008), ecs. (6.121)–(6.124), (6.162)–(6.165), §8.3 y SUDP | spec 008, T11 |
| Hoek-Brown generalizado, deformación plana, con potencial (`mg`) | `hoek_brown.py` | 0 | Clausen (2007), cap. 6 | spec 008, T13 |
| — en axisimetría (abierta a un modelo desde la v0.0.22, con el caso 012; D12 enmendada) | `hoek_brown.py` | 0 | El retorno de deformación plana con la dirección circunferencial en el lugar de zz, como SUMC (de Souza Neto et al. 2008, p. 311); lo validan el hueco frágil de Hoek y Brown (1980), caso 012, y el de Carranza-Torres (2004), los dos con la simetría axial impuesta | spec 008, T15 |
| — frágil, con residual (`residual_mb`, `residual_s`, `residual_a`) | `hoek_brown.py` | 1: la marca de rotura, que escribe el solver | La regla del Mohr-Coulomb (D5 y D5 bis) | spec 008, T13 |
| — con corte a tracción (`tension`, spec 042, D31): los planos σi = σt añadidos al criterio, con flujo asociado; 0 ≤ σt ≤ s σci/mb, y con el vértice es la de arriba bit a bit. En σ1 = σt el kg del potencial es fijo y todos los retornos son lineales. Con residual, el menor de σt y el vértice residual. **Solo en la referencia** (tipo 11) | `hoek_brown_tension.py` | 0 o 1, como la de arriba | Hoek y Martin (2014), pág. 291 y fig. 10 (σci/abs(σt) = 8.62 + 0.7 mi, la ayuda de la ventana); los planos, los de Clausen (2007), ec. (5.25); las regiones, nuestras, comprobadas contra la proyección en la energía por un minimizador que no las conoce | spec 042, T30 |
| La curva potencial, τ = a (σn + d)^b como envolvente de Mohr, con el potencial de Mohr-Coulomb instantáneo ψ = r φ, deformación plana (spec 020, D8–D11). **Solo en la referencia**: la variante de Rust, ante una fila de tipo 4, integra la fase con la referencia (D10) | `power_curve.py` | 0 | Mohr (1900) por Jaeger, Cook y Zimmerman (2007), §4.6, ec. (4.25); la geometría del círculo tangente, deducida en `spec/completed/020-complementos-ssr/comprobaciones/curva_potencial.py`; los retornos, los de Hoek-Brown (Clausen 2007, §6.3–6.4) con F = R − D(s). Con b = 1 es Mohr-Coulomb (la identidad del test) | spec 020, T3 |
| Elástica anisótropa: ortótropa (E1, E2, E3, ν12, ν13, ν23, G12) y transversalmente isótropa (`Anisotropic.transverse`: E3 = E1, ν23 = ν12 E2/E1) en ejes del material, el 3 fuera del plano, girados α de x al eje 1 (spec 022, D2–D7). νij = −εj/εi bajo σi. En deformación plana, la compliancia reducida de ε33 = 0; en axisimetría, la 4 × 4 entera. **Solo en la referencia**: la variante de Rust, ante una fila de tipo 5, integra la fase con la referencia (D9) | `anisotropic.py` | 0 | Jaeger, Cook y Zimmerman (2007), §5.10, ecs. (5.185)–(5.188); la admisibilidad, (5.189)–(5.191) (la (5.191) con una errata: repite νyz νzy); el giro, la ec. (2.30) escrita sobre los vectores (S_g = Tᵀ S_m T, deducido); con constantes isótropas es la elástica (la identidad del test) | spec 022, T1 |
| **Duncan-Chang**, hiperbólica (spec 022, parte F, D22–D30 y D33): Et = (1 − Rf S)² K pa (σ3/pa)^n en carga primaria, Eur = Kur pa (σ3/pa)^n en descarga y recarga (por debajo del máximo desviador anterior; la tensión inicial cuenta), ν constante o el módulo volumétrico B = Kb pa (σ3/pa)^m con E/3 ≤ B ≤ 17 E, E_f en rotura (S ≥ 1) y con σ3 ≤ 0, nunca un módulo por debajo de E_f. σ1 y σ3, de las tres principales en compresión positiva. **Dos integraciones**: en un punto (`integrate`, el banco con `exact` y el caso 062), el módulo de las tensiones medias resuelto exacto (punto medio, Newton local), con los saltos de módulo partidos donde se alcanzan (recarga en el máximo, S = 1); **en el cálculo** (`increment`, D33), el escalón de elementos finitos de la fuente: lineal en el escalón, con el módulo de la tensión media estimada extrapolando el cambio de tensión del escalón anterior del punto (pág. 1646) y la rama decidida en ella, así que cada escalón queda en equilibrio con su primera corrección y los saltos de la ley caen entre escalones. **Solo en la referencia** (tipo 6); la primera corrección de cada escalón, con la tangente de la variante (D30) | `duncan_chang.py` | 5: qmax, el mayor desviador, y el cambio de tensión del último escalón (cuatro componentes) | Duncan y Chang (1970), ecs. (5), (6), (12), (13), (15) y págs. 1642–1645; Duncan et al. (1980), ecs. (1), (10) y pág. 18; **φ = φ0 − Δφ log10(σ3/pa)** (`phi_drop`, spec 042, D30), su ec. (12), solo con c = 0; fuera de las presiones de los ensayos φ para donde la resistencia dejaría de crecer con σ3, tan φ (1 − sen φ) = Δφ/ln 10 (`friction_range`, v0.0.218); E_f y σ3 ≤ 0, decisiones de la propietaria (D26, D27) | spec 022, T15 |
| **Cam-Clay modificado** (spec 023, D2–D11): f = q²/M² + p′(p′ − pc) ≤ 0, asociada; la línea virgen v + λ ln p′ = N (N a p′ = p_ref), K = v p′/κ; G constante, ν constante (G = α K) o G = g pc (`of_size`, spec 042, D29: el G del final del escalón; su fuente, la ec. (VII.18), caso 103). **El retorno implícito de Borja (elasticidad variable)**: el flujo al final del escalón; la elástica volumétrica y el endurecimiento integrados exactos con v congelado en el escalón; con ν constante, el G secante α Δp′/Δεv^e; Newton en (Δεv^p, Δγ) y la tangente por la función implícita. Los invariantes, en compresión positiva dentro de la ley (D8). **El estado inicial, en el primer escalón del punto**, desde su tensión: pc0 = OCR p′0 o el pc0 dado, agrandado (y marcado) si la tensión queda fuera; v0 en la línea de hinchamiento por pc0; al final de cada escalón v = vn exp(−Δεv). El modo, `SHEAR` y `DRY` del lado seco. **Solo en la referencia** (tipo 7); `stress_dependent`, como Duncan-Chang | `cam_clay.py` | 4: pc, v, εv^p (compresión positiva) y la marca de la superficie agrandada al empezar | Potts y Zdravković (1999), ecs. (7.35)–(7.40), (7.51), (VII.12)–(VII.16), (IX.53), (IX.78), (IX.83) (con una errata: κ/λ por κ/v), ap. IX.2.4 y IX.3 (Borja y Lee 1990; Borja 1991); el retorno en q y su tangente, nuestros (la estructura de de Souza Neto et al. 2008, §10.1) | spec 023, T1 |
| **Endurecimiento y ablandamiento** (spec 024, D1–D9): el Mohr-Coulomb de rozamiento y cohesión movilizados, f = τ* − σ* sin φ*(κ) − c*(κ) (tracción positiva, como la fuente), con κ la deformación plástica efectiva √(⅔ Σ Δεᵢᵖ²) del escalón (la definición, no la expresión aproximada que la fuente escribe tras la 7.4); **la ley de la fuente** (sin φ* hiperbólica hasta εᶠ; c* = c exp(−(κ/εᶜ)²), c la intacta) **o una tabla** (κ, φ, c) lineal en κ y constante tras la última fila, c la de Mohr-Coulomb (c* = c cos φ); el potencial con la dilatancia de Rowe y el φcv de los valores límite (la última fila de la tabla), con la opción sin contracción. **El retorno**: para cada κ, el de Mohr-Coulomb perfecto de la 008 con los valores movilizados; κ, la raíz de κ − κn − √⅔‖C(σᵗʳ − σ(κ))‖ (Brent): el flujo y el endurecimiento al final del escalón; la tangente por la función implícita (la de la región más el término de κ). **El estado inicial**: κ₀, el menor que admite la tensión del primer escalón (marcado si es > 0). El modo, `SHEAR` y `SOFTENING`. **Solo en la referencia** (tipo 8); **su tabla viaja con la ley** (`Geometry.laws`), no en la fila | `strain_hardening.py` | 4: κ, la marca (0 sin empezar, 1, 2 con κ₀ > 0), φ* (rad) y c* | Vermeer y de Borst (1984), ecs. (6.3)–(6.4), (6.8), (7.1)–(7.4), (7.7), (7.9)–(7.10); de Souza Neto et al. (2008), §8.2 y App. A (el retorno de la 008); el escalón en κ y su tangente, nuestros | spec 024, T1 |
| **Roca diaclasada** (spec 025, D5–D13): una **matriz** (elástica, Mohr-Coulomb con su corte y su residual, o Hoek-Brown con su residual) con **1 a 3 familias de planos** difuminados, cada una con su inclinación α (la traza desde +x, antihoraria) y la ley de una propiedad de junta de la 015 (Coulomb o Barton-Bandis, pico y residual, ψ, corte a tracción; kn y ks no actúan); en cada plano σn = n·σn y τ = s·σn, el corte f = \|τ\| − τ_s(σn) con g = \|τ\| + σn tan ψ y la tracción f = σn − σt asociada. **El escalón**: Euler implícito con todas las superficies (Koiter); la matriz, su propio retorno desde la prueba menos la deformación plástica de los planos (σ(λ) = matriz.integrate(σn, estado, Δε − Σλ m), exacto por ser isótropa); los λ de los planos sobre un conjunto activo tentativo (la actualización rápida y después las combinaciones ordenadas, la primera válida); la tangente C_m − C_m M (G C_m M)⁻¹ G C_m. **La marca por mecanismo** (`reached`). El modo, el de la matriz con `JOINT` y `RESIDUAL`. **Solo deformación plana; solo en la referencia** (tipo 9); **sus familias viajan con la ley** (`Geometry.laws`) | `jointed_rock.py` | 2 + 4F: la marca y el modo de la matriz; por familia, su marca, γᵖ (con signo), εᵖ normal y su modo (0, 1 desliza, 2 abierta) | Jaeger, Cook y Zimmerman (2007), ecs. (3.21)–(3.22), (4.42); Lourenço (1996) y Barton y Choubey (1977) (las de la 015); de Souza Neto et al. (2008), ecs. (6.73)–(6.78), (16.9), (16.70) y Box 16.3; la reducción a la matriz anidada y la tangente, nuestras | spec 025, T1 |
| **Hardening Soil** (spec 026, D2–D13): el **cono** de superficies hiperbólicas f = 2q_a/E_i · q/(q_a − q) − 2q/E_ur − γᵖ con el potencial de Rowe (ψm ≥ 0) y dγᵖ = dλ; la **rotura** de Mohr-Coulomb (c, φ, ψ; su λ también suma a γᵖ); el **casquete** f_c = q̃²/α² + p² − p_p², asociado, con dp_p = H ((σ3 + c cot φ)/(p_ref + c cot φ))^m dε_vᵖ; el **corte a tracción** σ_i ≤ σ_t (≤ c cot φ); la rigidez E_i, E_ur ∝ ((σ3 + c cot φ)/(p_ref + c cot φ))^m con σ3 + c cot φ ≥ s_min; cada superficie con su plano principal y sus dos de esquina (Koiter). **El escalón**: Euler implícito en tensiones principales con la elasticidad del principio del escalón, Newton con el jacobiano por el paso complejo y la búsqueda del conjunto activo de la 025 (dos familias en la misma esquina, de tres en tres); la tangente, la inversa del jacobiano. **El estado inicial** (marca 0): γᵖ, el cono por la tensión; p_p = OCR · el casquete por la tensión; fuera de la rotura o del corte, error. Modo: `SHEAR`, `FAILURE`, `CAP`, `TENSION`. **Solo en la referencia** (tipo 10); los internos (E_i^ref, α, K_s/K_c) se calibran fuera (`engine/hardening_soil_calibration.py`) | `hardening_soil.py` | 3: la marca, γᵖ, p_p | Schanz (1998), ecs. (4.20), (4.29)–(4.53), (4.71)–(4.77); Benz (2007), ecs. (7.10)–(7.25), (7.35), (7.87), Box 7.1 (con la errata del signo de p² de su 7.20) | spec 026, T1 |
| Término viscoso del retorno (`viscosity`), en Mohr-Coulomb (sin la caída frágil) y en Drucker-Prager, en la referencia y en Rust (desde la v0.0.36) | `mohr_coulomb.py`, `drucker_prager.py`; `rust/src/mohr_coulomb.rs`, `drucker_prager.rs` | 0 | Hageman et al. (2021), ec. (17b); Duretz et al. (2019), ecs. (15) y (18); de Souza Neto et al. (2008), ec. (11.97). Las aristas y las superficies de Rankine, un término por mecanismo, **sin fuente**; el vértice con viscosidad, rechazado (spec 011, D16) | spec 011, E1 a E3 y F1 |

### El término viscoso (spec 011, D15 y D16)

Un medio del cálculo, no una propiedad del material. Con η̄ = η/Δt > 0, en cada superficie activa
**Φ_k(σ) = η̄ Δγ_k**: el estado queda fuera de la superficie (de Souza Neto, Remark 11.3). η̄ se
suma a la diagonal de las ecuaciones de cada retorno, y en la tangente entra donde iría un módulo de
endurecimiento. Con η̄ = 0 es la ley de la fuente, bit a bit.

- **Con viscosidad, el retorno comprueba Kuhn-Tucker**: multiplicadores no negativos y cada
  superficie inactiva sin violar. Sin viscosidad, el plano principal acota a los demás; con ella, ya
  no.
- **Lo que se rechaza**: el vértice con viscosidad, y los trials que pedirían más superficies activas
  que sin ella (los tres planos de Mohr-Coulomb, o cuatro en la esquina del corte). No tienen fuente
  (changelog v0.0.35).
- **En el plano principal, η̄ ≡ 4h**: la tangente viscosa es la familia con endurecimiento de
  Vermeer y de Borst (1984), y es elíptica desde η̄_c = 4 h_c = E (sin φ − sin ψ)² / (4 (1 − ν²)),
  su ec. (8.7).
- **Relajación con la deformación fija**: en el plano, la sobretensión baja Φ_{k+1} = Φ_k η̄ / (a +
  η̄), el Euler implícito de la relajación de la ec. (11.33) de de Souza Neto. Si los puntos no
  cambian de región, termina en el retorno sin viscosidad del mismo trial. **Si cambian, termina en
  otro estado admisible**, y su distancia al retorno sin viscosidad crece con η̄ (changelog
  v0.0.35, E4).

## La tabla de materiales

16 columnas (`interface.MATERIAL_WIDTH`): el tipo, E, ν y los parámetros de la ley, el resto a cero.
**La última (`interface.VISCOSITY`) es el término viscoso η̄ de la spec 011**, la misma para todas
las leyes: 0 en una ley sin él. Hoek-Brown y la caída frágil lo rechazan (D15), en las dos
variantes.

| Tipo | Ley | Columnas 3 en adelante |
|---|---|---|
| 0 | Elástica | — |
| 1 | Mohr-Coulomb | c, φ, ψ, si hay corte, σt, si hay residual, c_r, φ_r, σt_r |
| 2 | Drucker-Prager | c, φ, ψ, el ajuste (0 deformación plana, 1 exterior, 2 interior) |
| 3 | Hoek-Brown | σci, mb, s, a, mg, si hay residual, mb_r, s_r, a_r |
| 4 | La curva potencial | a, b, d, r (la razón de dilatancia) |
| 5 | Elástica anisótropa | **las columnas 1 a 8 son E1, E2, E3, ν12, ν13, ν23, G12 y α** (no E y ν) |
| 6 | Duncan-Chang | **las columnas 1 a 12 son K, Kur, n, Rf, c, φ, pa, E_f, ν, Kb, m y si es la forma volumétrica**, y la 13, Δφ en radianes (no E y ν) |
| 7 | Cam-Clay modificado | **las columnas 1 a 9 son M, λ, κ, N, p_ref, G, ν o G/pc, cuál de las tres (0, 1, 2), el OCR y pc0** (no E y ν) |
| 8 | Endurecimiento y ablandamiento | E, ν, el φ límite, ψ, la c de la ley (la intacta; con tabla, la de su última fila), εᶠ, εᶜ (0: sin ablandamiento), la forma (0 la de la fuente, 1 tabla), sin contracción (1) y las filas de la tabla; **la tabla no va en la fila**: viaja con la ley (`interface.Geometry.laws`, spec 024, D24), y una ley reconstruida de su fila no integra |
| 9 | Roca diaclasada | E, ν (los de la matriz), el tipo de la matriz (0, 1, 3 u 11), el número de familias y los parámetros de la matriz tras E y ν (los de su fila); **las familias no van en la fila**: viajan con la ley (`interface.Geometry.laws`, spec 025, D13), y una ley reconstruida de su fila no integra |
| 10 | Hardening Soil | E_ur^ref, ν_ur, m, p_ref, c, φ, ψ, R_f, σ_t, E_i^ref, α, K_s/K_c, OCR y s_min (los internos ya calibrados, spec 026, D13) |
| 11 | Hoek-Brown con corte a tracción | las de Hoek-Brown (con los residuales a cero si no hay) y σt |

Desde la spec 020 (D12) **cada fila puede ser distinta en cada punto** aunque el material sea el mismo: la tabla es por punto (`interface.Geometry.materials`), y `solver.Model.point_laws` da la ley de cada uno.

## Cómo se añade una ley

1. La referencia en Python, en su módulo: el `dataclass` congelado que hereda de
   `laws.LawParameters`, con su `n_state` y su `integrate`, cada ecuación con su fuente (autor, año,
   ecuación, página) en el docstring.
2. Su prueba en un punto de Gauss contra su fuente (regla 8): cada región del retorno contra las
   ecuaciones que debe cumplir, escritas aparte en el test; trayectorias de tensión conocidas; la
   tangente frente a la derivada numérica.
3. Su fila en la tabla de materiales (`interface.py`) y su variante en Rust, con la identidad a 1e-10
   (ADR-0001).
4. Su validación en `engine/model.py` (el dominio de la fuente, sin corregir nada en silencio, RF-7) y
   su línea en esta tabla.
