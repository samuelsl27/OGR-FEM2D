# Spec 026 — Hardening Soil (y los modelos de suelo blando y fluencia, fuera)

> **Cerrada el 2026-12-14 por la propietaria** («ok a todo cierra 026»): D1–D26 aprobadas, con los
> hallazgos y «Los RF, uno a uno».
>
> **Hecha el 2026-12-14 (v0.0.110 a v0.0.113).** La ley de Hardening Soil (el cono, la rotura, el
> casquete y el corte con sus esquinas, la rigidez con σ3, Rowe) en el motor, con su calibración de
> los tres internos, el modelo (archivo 22), los resultados (γᵖ, p_p, φm), el informe y la ventana;
> **el caso 068 cumple**: el peor error, 2.3·10⁻¹² en el punto y en la probeta frente a 10⁻⁹ y
> 10⁻⁸, y la identidad del punto y la probeta con el cono, el casquete y la rotura a la vez,
> 3.8·10⁻¹¹. **Hallazgos para su OK**: la errata del signo de p² de Benz (7.20); E_i^ref puede pasar
> de E_ur^ref (Benz lo publica así); el casquete solo con p > 0; en una esquina de dos familias, tres
> planos de cuatro; en el vértice, multiplicadores no únicos; **los internos de Benz** (F): con ellos
> la ley da sus datos a menos del 0.5 % en las tres arenas y hasta el 35 % en los suelos con
> cohesión, y nuestra calibración no halla los de su caliza (sus tablas son de su modelo de pequeñas
> deformaciones); **Hostun** (G): σ1/σ3 a 1–5 % de
> la figura de Schanz y la dilatancia de la densa a menos de 0.01, pero una contracción de la suelta
> cinco veces mayor; un túnel de prueba con c = 10 kPa que no converge en 4 escalones; el cálculo,
> lento. Aprobado todo por la propietaria el 2026-12-14.
>
> **Revisada el 2026-12-14 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 026 … hasta completar la spec»). Las dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D26) tomadas con el código de la v0.0.109, el núcleo `ogr-core` v0.2.26 y dos fuentes que **no
> estaban** y se consiguieron para ello, abiertas en la página del Institut für Geotechnik de la
> Universität Stuttgart: **la habilitación de Schanz (1998)**, donde el autor del modelo lo formula
> por primera vez, y **la tesis de Benz (2007)**, que lo escribe entero con su casquete. **Las
> decisiones van con este documento para su OK**; las de fondo, las primeras a revisar: **el alcance
> (D1)**, solo Hardening Soil, y los otros seis modelos fuera; **las fuentes (D2)**, Schanz (1998) y
> Benz (2007) en lugar del artículo de 1999, que no se ha conseguido; **el algoritmo (D5)**, el Euler
> implícito en tensiones principales con todas las superficies y sus esquinas, y la búsqueda del
> conjunto activo de la 025; **la calibración (D7)**, la de los tres parámetros internos que describe
> Benz, que con sus parámetros publicados **devuelve sus datos** en las tres arenas a menos del 0.5 %
> (y no en los suelos con cohesión: un hallazgo, D18); y **el caso propio 068 (D17)**, contra las
> soluciones cerradas de las ecuaciones de la fuente. El cómo, en `plan.md`; las tareas, en
> `tasks.md`. Versiones (D22): **v0.0.110** (A, el motor y la calibración), **v0.0.111** (B, el
> modelo, el archivo 22 y los resultados), **v0.0.112** (C, la ventana) y **v0.0.113** (D, el caso
> 068, la comparación con Hostun y el cierre). Lo que sigue a la revisión es el alcance revisado;
> donde el borrador no coincida, mandan las decisiones.

## Revisión del 2026-12-14

### Lo que hay hoy en el código (v0.0.109)

- **El contrato de ley** (`engine/reference/laws.py`, spec 008, D1), con el estado por punto de
  ancho fijo y los bits del modo; diez leyes (tipos 0 a 9); de la 4 a la 9, **solo en la referencia
  de Python** (`interface.PYTHON_ONLY`). La bandera `stress_dependent` (022, D30) hace que el solver
  factorice la tangente en cada corrección.
- **Mohr-Coulomb** (008): la rotura que Hardening Soil alcanza, con su corte a tracción; su
  ensamblaje de la tangente desde las derivadas principales (`mohr_coulomb._tangent`, de Souza Neto
  et al. 2008, ap. A), que ya reutiliza la 024.
- **Duncan-Chang** (022, parte F): la hipérbola de Kondner como ley elástica no lineal, la misma
  curva que Hardening Soil da en el triaxial drenado, pero sin plasticidad ni casquete.
- **Cam-Clay modificado** (023): un casquete con endurecimiento volumétrico y el estado inicial por
  OCR, dicho si queda fuera.
- **El endurecimiento y ablandamiento** (024): Mohr-Coulomb con el rozamiento movilizado y la
  dilatancia de Rowe; su ψ* ≥ 0 opcional. **La búsqueda del conjunto activo** (025, D5): un primer
  conjunto, actualizaciones rápidas y, si no acaba, todos por orden.
- **El banco de ensayos** (022, `engine/laboratory.py`): triaxial en axisimetría y biaxial en
  deformación plana, con cada dirección controlada por tensión o por deformación: el triaxial
  drenado, la compresión isótropa y el edómetro caben sin cambiarlo.
- **El archivo** va por la versión 21.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

Ninguna ley tensión-deformación de suelos (las de OGR Slip2D son de equilibrio límite). Las
correlaciones de K0 con el OCR (T06) son de la tensión de campo, que ya trae el programa. **Nada que
pedir a OGR-Core** (D23).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **La hipérbola del triaxial drenado**, q = (γ/2)/(a + b γ/2) (Kondner y Zelasko 1963) | Schanz (1998), ec. (4.20); Benz (2007), ecs. (7.10)–(7.11) con q_f y q_a = q_f / R_f de Duncan y Chang | págs. 78; 77 |
| **La rigidez con σ3**: E_50 (o E_i) y E_ur = E^ref ((σ3 + c cot φ)/(p_ref + c cot φ))^m; G_ur = E_ur / (2(1 + ν_ur)) | Schanz, ecs. (4.31)–(4.33); Benz, ec. (7.19) | págs. 81–82; 79 |
| **El cono**: f12 y f13 = 2q_a/E_i · q/(q_a − q) − 2q/E_ur − γ^p (con E_50 en Schanz); γ^p = ε1^p − ε2^p − ε3^p ≈ 2ε1^p; sin dilatancia, la hipérbola exacta (Benz 7.14) | Schanz, ecs. (4.34)–(4.36); Benz, ecs. (7.12)–(7.15) | págs. 82–83; 77–79 |
| **La rotura** q_a = q_f/R_f = M (p + c cot φ)/R_f; el cono no pasa de q_f: «auf die Mohr-Coulombsche Grenzfläche zurückgeführt» | Schanz, ecs. (4.37)–(4.38) y pág. 87 | págs. 83, 87 |
| **El potencial**: g = (σ1 − σ3)/2 − (σ1 + σ3)/2 sin ψm, el flujo de Koiter en las esquinas (4.29)–(4.30), «Spannungszustände unter triaxialer Belastung liegen jedoch genau auf diesen Eckpunkten» | Schanz, ecs. (4.29)–(4.30), (4.39) y pág. 80; Benz, ec. (7.16) | págs. 80, 84; 79 |
| **Rowe**: sin ψm = (sin φm − sin φcs)/(1 − sin φm sin φcs), sin φm = (σ1 − σ3)/(σ1 + σ3 + 2c cot φ), sin φcs = (sin φ − sin ψ)/(1 − sin φ sin ψ), **≥ 0** «in the original HS model» | Schanz, ecs. (4.40)–(4.41) (Rowe 1962); Benz, ecs. (7.17)–(7.18), (7.35) y Box 7.1 | págs. 84; 79, 85, 82 |
| **El casquete**: f_c = q̃²/M² + p² − p_c², q̃ = σ1 + (α − 1)σ2 − ασ3, α = (3 + sin φ)/(3 − sin φ); asociado; ṗ_c = H ε̇_v^p con H = K_c K_s/(K_s − K_c) | Schanz, ecs. (4.71)–(4.77) | págs. 102 |
| **El casquete escrito entero**: f_c = q̃²/α² + p² − p_p² (con α el parámetro interno y δ = (3 − sin φ)/(3 + sin φ) en q̃); dp_p = H ((σ3 + c cot φ)/(p_ref + c cot φ))^m dε_v^p, H = K_s K_c/(K_s − K_c), K_s = E_ur^ref/(3(1 − 2ν)) | Benz, ecs. (7.20)–(7.25) y Box 7.1 | págs. 79–82 |
| **Los parámetros internos** E_i^ref, α y K_s/K_c, «solved for in an iterative scheme so that the HS model simulates the user input E_50^ref in triaxial element tests and both, E_oed^ref, and K_0^nc in oedometer element tests»; E_oed^ref «the tangent stiffness at σ1 = p_ref in K0 (oedometer) loading»; la Tabla 7.1; el ap. D, con los internos de diez materiales | Benz, págs. 81 y 96, ap. D; Schanz, §4.5.3 («vorab durch eine analytische Simulation eines Oedometerversuchs») | págs. 81, 96, 179–181; 103 |
| **La integración**: Δσ = D(Δε − ΔΛ ∂g/∂σ), «D aus den Spannungen zum Beginn des Inkrements berechnet (Euler explizit)»; el retorno implícito (ω = 1) de punto más cercano y su tangente | Schanz, ecs. (4.42)–(4.53), págs. 85–86; Benz, §7.4.1–7.4.3, ecs. (7.62)–(7.85), Box 7.3 | págs. 85–86; 97–101 |
| **Las esquinas y el corte a tracción**: Koiter con cono y casquete (7.86); σ_i ≤ σ_tension (7.87); el orden de las comprobaciones de Bonnier (2000) | Benz, §7.4.4 y ap. B y C | págs. 102–103, 173–177 |
| **Hostun**: los parámetros de la Tabla 4.1 (suelta y densa) y los ensayos triaxiales a σ3 = 300 kPa y edométricos, medidos y calculados (Figs. 4.17–4.20; Schanz y Vermeer 1996) | Schanz, §4.5.4 | págs. 105–107 |
| **La búsqueda del conjunto activo** (Box 16.3) y la tangente de un retorno implícito (4.81) | de Souza Neto, Perić y Owen (2008) (spec 025) | (spec 025) |

**Erratas vistas en la página** (regla 6): **Benz (2007), ec. (7.20) y Box 7.1**: f_c = q̃²/α²
**−** p² − p_p², negativa para toda tensión isótropa; Schanz (1998), ec. (4.71), tiene **+** p², la
que se usa (D4). **Benz, ec. (7.12)** escribe el cono con q_a/E_50 y (7.15) con 2q_a/E_i: son la
misma hipérbola con E_i = 2E_50/(2 − R_f) sin casquete (la secante en q_f/2 es E_50); con el
casquete, E_i es un parámetro interno (D7). **El catálogo** (T07b §4.2) escribe sin φcv con
denominador 1 − sin φ − sin ψ (errata: Benz, Box 7.1, 1 − sin φ sin ψ), endurece el casquete con
p_c en lugar de σ3 (Benz 7.22–7.23 lo hace con σ3: se sigue a Benz) y escribe E_50 con σ1 donde E_ur
lleva σ3 (con la compresión positiva de las fuentes, las dos con σ3, la menor).

**Lo que se buscó y no está** (2026-12-14): Schanz, Vermeer y Bonnier (1999) (actas, sin copia
abierta); Vermeer (1978) (*double hardening*); Schanz y Vermeer (1996) (*Géotechnique*, de pago; sus
ensayos están en Schanz 1998, §3 y §4.5.4); Schanz y Vermeer (1998) (el esquema numérico); Bonnier
(2000). Para los otros seis modelos del catálogo (T07b §2, §3, §6–§8), ninguna publicación
original local (D1).

**Lo que se comprobó con el programa al diseñar** (prototipo del 2026-12-14, regla 6): con los
parámetros internos que Benz publica (ap. D), la ley y la calibración de D7 **devuelven sus datos**
(E_50, E_oed, K_0^nc) **a menos del 0.5 % en las tres arenas sin cohesión** (D.1 densa y suelta, D.3
arena), lo que confirma la lectura de las ecuaciones y de la calibración; en los suelos con cohesión
y en la arcilla de D.1, hasta el 35 %. Las tablas de Benz son de su modelo de pequeñas
deformaciones (sus títulos: «HS-Small parameters»), que endurece distinto (su ec. 7.33): el hallazgo
va en D18 y en el caso 068 como **comparación**, no como validación.

### Las fichas releídas

- **`VER-CNS-01`** (D4 y D5, Hostun densa y suelta, triaxiales drenados a 300 kPa): la referencia
  es experimental (Schanz y Vermeer 1996) y los parámetros del manual son de otro modelo; Schanz
  (1998) trae los mismos ensayos con sus parámetros de Hardening Soil (Tabla 4.1), **ajustados por el
  autor a esos ensayos**: un ajuste no valida la integración (regla 1). Pasan a **comparación**
  (D18), en el caso 068, parte G.
- **`EJ-EXC-01`**: referencia de campo, cuatro modelos, faltan parámetros de Hardening Soil
  (exponente, presión de referencia, R_f, K0): **fuera** (D24); su ficha lo anota.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1, 2, 10. Qué modelos entran | **Solo Hardening Soil** (RF-3 a RF-5). **Fuera, anotados**: los dos de rozamiento movilizado (T07b §2, §3), el de suelo blando (§6), el de fluencia (§7) y el de roca expansiva (§8), sin publicación original local; el de pequeñas deformaciones (§5), con fuente ya local (D3). Una spec por modelo cuando tenga fuente y caso. La 024 no se toca (duda 10) | El aviso de la cabecera; «no inventes» |
| D2 | — : las fuentes | **Schanz (1998)**, la habilitación del autor del modelo (§4.2 y §4.5), **y Benz (2007)**, §7.2 y Box 7.1, donde el modelo está escrito entero (el casquete con su endurecimiento, E_i, los internos), con la errata de D4. El artículo de 1999 no se ha conseguido; las dos son de la misma escuela (Vermeer) y la segunda cita la primera como el original (pág. 77) | Fuentes científicas leídas en la página, abiertas |
| D3 | 3. Pequeñas deformaciones | **Fuera de esta spec**, con fuente local (Benz 2007, cap. 6 y §7.3, el código de su ap. A): necesita la historia de deformaciones por punto y cambia el endurecimiento (7.33); va en su propia spec cuando la propietaria la abra | Una ley a la vez; el Hardening Soil, base de la otra, primero |
| D4 | 7. Erratas | **Las de arriba**, resueltas con la otra fuente: + p² en el casquete (Schanz 4.71); 1 − sin φ sin ψ en φcs (Benz); el casquete con σ3 (Benz). Las del catálogo de los otros modelos (15.10, 18.4, 19.5), sin resolver: sus modelos no entran | Regla 6; dos fuentes que se corrigen |
| D5 | — : el algoritmo | **Euler implícito en tensiones principales** (Benz §7.4, ω = 1: el flujo, ψm, E_i, E_ur de la superficie y el endurecimiento en la tensión del FINAL del escalón), **con la elasticidad del principio** (Schanz §4.2.7: «Euler explizit» para D; así la tangente sigue siendo la consistente). **Todas las superficies a la vez** (Koiter): el cono, la rotura y el casquete con su plano principal y sus dos planos de esquina (σ2 = σ3 del triaxial de compresión, σ1 = σ2 de la extensión), y el corte a tracción en cada principal. Para un conjunto activo, las incógnitas son las tres tensiones principales y los multiplicadores, con **Newton y el jacobiano por el paso complejo** (exacto a redondeo, sin derivar a mano); el cono escrito multiplicado por (q_a − q)/q_a (los mismos ceros, sin el polo en q_a). **La búsqueda del conjunto**, la de la 025: el cono (o la rotura) y el casquete violados por la prueba, las actualizaciones rápidas y todos los conjuntos por tamaño; dos familias con su esquina en el mismo empate no son independientes (jacobiano singular): se prueban de tres en tres (Carathéodory, como las esquinas del corte de la 008). **La tangente**: el bloque 3 × 3 de la inversa del jacobiano, ensamblada como la de Mohr-Coulomb. Ningún conjunto: `ReturnMappingError` y el motor parte el escalón (007) | Las fuentes; la estructura probada de la 025 |
| D6 | — : la rotura | **La rotura de Mohr-Coulomb** con c, φ y el potencial de ψ (en la rotura ψm = ψ), como la Fig. 4.15 (casos III y IV) y el ap. C de Benz; **su multiplicador también suma a γ^p** (decisión nuestra: el cono sigue a la rotura y, al descargar y recargar, la recarga es elástica hasta la rotura) | Schanz pág. 87; lo que la fuente no dice, dicho |
| D7 | 6. La calibración (RF-4) | **Los tres parámetros internos de Benz** (pág. 81): **E_i^ref, α y K_s/K_c** tales que la ley dé **E_50^ref** como secante en q_f/2 de un triaxial drenado a σ3 = p_ref desde un estado isótropo normalmente consolidado, y **E_oed^ref** (la tangente) **y K_0^nc** (dσ3/dσ1) en el edómetro desde el estado K_0^nc normalmente consolidado con σ1 = p_ref (el «estado K0nc con tensión axial p_ref» del catálogo, T07b §4.4). El procedimiento numérico es nuestro (Newton en logaritmos sobre los tres; el triaxial en 50 y 100 escalones y extrapolado, a 10⁻⁶; en la tabla de la ley, la de 200 y 400 escalones da un E_50 un 3·10⁻⁶ mayor), se calcula **una vez por material y datos** al traducir (en memoria), **viaja en la fila de la ley y se muestra** con el resultado (regla 12). **O el usuario los da** («parámetros internos dados»), con su test de regla 7. Comparado con los internos publicados por Benz (D18) | RF-4; la fuente describe qué, no cómo |
| D8 | — : el estado inicial (RF-5) | **γ^p0, el del cono por la tensión inicial** (la tensión inicial en su superficie de corte: el esfuerzo de corte inicial como carga noval), **p_p0 = OCR · el del casquete por la tensión inicial** (OCR ≥ 1, 1 por defecto: normalmente consolidado). **Fuera de la rotura o del corte a tracción: error** con su frase, sin reajustar (RF-5). Ninguna fuente lo da (Benz §8.2.4 remite al programa comercial): definición nuestra, dicha con el resultado | RF-5; regla 12 |
| D9 | — : el límite de la tensión (RF-4) | **s_min**, el menor σ3 + c cot φ en la rigidez (E_i, E_ur y el H del casquete), **p_ref/100 por defecto**, sin fuente (el catálogo da un límite parecido sin documentarlo): dato del material, mostrado y con su test de regla 7. q_a no lleva límite (es la resistencia) | Rigidez nula en superficie; regla 12 |
| D10 | — : la dilatancia | **Rowe con ψm ≥ 0** (Benz, Box 7.1), sin opciones: la «simplificada» y el corte por e_max del catálogo no tienen fuente | La fuente; regla 7 (ψ, φ mueven el número) |
| D11 | RF-8: los signos | **Tracción positiva en la ley** con las ecuaciones reescritas (s_a ≥ s_b ≥ s_c, σ1 = −s_c, σ3 = −s_a); las fuentes, compresión positiva; el test de signo, un triaxial de compresión que da γ^p > 0, q > 0 y la contracción del casquete | Regla 10 |
| D12 | — : el estado y el modo | **El estado** (3): la marca (0, no empezado), γ^p y p_p. **Dos bits nuevos**: **`CAP` (64)**, el punto en el casquete, y **`FAILURE` (128)**, en la rotura; el cono es `SHEAR`, la rotura `SHEAR | FAILURE`, la tracción `TENSION` | Las cuatro regiones de la Fig. 4.15 |
| D13 | — : el motor | **`hardening_soil`, tipo 10, clase `HardeningSoil`, solo en la referencia de Python** (`PYTHON_ONLY`: no se toca `rust/`; la identidad Python–Rust de RF-8 no se aplica, como en la 020 a la 025). **La fila** (14 columnas): E_ur^ref, ν_ur, m, p_ref, c, φ, ψ, R_f, σ_t, E_i^ref, α, K_s/K_c, OCR y s_min, los internos ya calibrados; `stress_dependent` | La tabla tiene 16 columnas |
| D14 | — : el análisis | **Deformación plana y axisimetría**; `VALIDATED` con T6 y Q8 en las dos (el banco: el punto y la probeta) | La ley es isótropa |
| D15 | 9, RF-10: con qué no va | **Se niega con su regla** (`hardening_soil`): el acoplamiento con el agua de la 019 (no drenado y consolidación; duda 9: el banco a volumen constante ya puede hacerse con las dos direcciones en deformación), las variaciones con la profundidad y los valores por punto (020), y **el SSR de un material marcado** (sin fuente que diga qué se reduce: RF-10). **Con agua estática** (010) **funciona**; los elementos infinitos toman E_ur^ref y ν_ur | Lo que se valida aquí |
| D16 | — : el banco | **Sin cambios**: el triaxial drenado (lateral en tensión, axial en deformación o tensión), la compresión isótropa (las dos en tensión) y el edómetro (lateral en deformación nula) | Caben |
| D17 | — : el caso | **068, «ensayos de Hardening Soil en un punto»**, en el punto del banco y en la probeta de T6 y Q8: (A) el triaxial drenado sin dilatancia con el casquete lejos (OCR grande), **la hipérbola exacta** ε1 = (q_a/E_i) q/(q_a − q) (Benz 7.14) hasta q_f y **la meseta q = q_f**; una descarga y recarga, Δε1 = Δq/E_ur; (B) el biaxial en deformación plana, la misma con la parte elástica de la deformación plana; (C) con Rowe (ψ = 16°), **el Euler implícito de la fuente en forma cerrada** (σ3 fijo, q impuesto: cada escalón es exacto salvo ψm, que va al final) y la integral como convergencia; (D) **la compresión isótropa en el casquete** (m = 0: exacta, ε_v = Δp/K_c; m ≠ 0: el Euler de la fuente en forma cerrada); (E) el triaxial normalmente consolidado con el casquete y el cono a la vez: la identidad del punto y la probeta; (F) **comparación** con los internos de Benz (ap. D); (G) **comparación** con Hostun (D18). **Tolerancia**: 10⁻⁹ relativo en A–D, por la teoría: en esos caminos cada escalón del esquema es exacto salvo redondeo (σ3 constante: E_ur, E_i y q_a fijos; o el escalón de la fuente en forma cerrada); el Newton del punto va a 10⁻¹²; la probeta a 10⁻⁸ (el banco, D15 de la 022). **Dicho**: el prototipo se midió al diseñar el algoritmo (la hipérbola, a 1.4·10⁻¹¹); la tolerancia no sale de esa medida sino de la teoría | Regla 1; regla 9: la probeta es de una celda |
| D18 | VER-CNS-01; RF-4 | **Dos comparaciones**, sin tolerancia que cierre la spec: (F) **los internos de Benz** (ap. D, diez materiales): con ellos, la ley y la calibración de D7 dan E_50, E_oed y K_0^nc; lo medido al diseñar, a menos del 0.5 % en las tres arenas y hasta el 35 % en los suelos con cohesión (hallazgo: las tablas son de su modelo de pequeñas deformaciones); (G) **Hostun** (`VER-CNS-01` D4 y D5) con la Tabla 4.1 de Schanz: el triaxial a 300 kPa frente a las curvas de sus Figs. 4.18 y 4.20, leídas en la página | Regla 1: un ajuste no valida |
| D19 | RF-1, RF-2: resultados | **Tres magnitudes** de un tipo nuevo (`hardening_soil`, del estado y de la tensión): **γ^p**, **p_p** y **φm** (el rozamiento movilizado, Benz 7.18). **El factor de resistencia**: el de Mohr-Coulomb de la 008 con c, φ y σ_t de la rotura. **La plastificación**: cono, rotura, casquete y tracción con su color y su leyenda. **El informe**: la fuente, el caso, los internos calibrados o dados, s_min y la definición del estado inicial (RF-2, regla 12); los puntos en cada región, por material | RF-1, RF-2, RF-4 |
| D20 | — : el modelo | **`Material.law = "hardening_soil"`**: E_50^ref, E_oed^ref, E_ur^ref, m, p_ref (100 kPa por defecto), R_f (0.9 por defecto, Benz Tabla D.1 y Schanz pág. 83: «oft mit R_f ≈ 0.9»), K_0^nc (1 − sin φ por defecto, Schanz 4.69), σ_t (0), OCR (1), s_min (p_ref/100), la calibración (calculada o dada, con E_i^ref, α, K_s/K_c), con c, φ, ψ de los campos de Mohr-Coulomb y ν del material (ν_ur). Los que tienen valor por defecto se dicen con el resultado (regla 12) | El catálogo (T07b §4.3) menos lo que no tiene fuente |
| D21 | — : el archivo | **La versión 22**: las claves `hs_*` de cada material, siempre (el lector pide las claves exactas de su versión); lee la 21 | Como la 015 a la 021 |
| D22 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.110**, la ley, el tipo 10, los bits, las reglas del motor y la calibración; **B, v0.0.111**, el modelo, el archivo 22, la traducción con la calibración, el informe, las operaciones, los resultados y el factor de resistencia; **C, v0.0.112**, la ventana (el material, la plastificación y las magnitudes); **D, v0.0.113**, el caso 068 y el cierre | Como la 021 a la 025 |
| D23 | — : el núcleo | **Nada que pedir a OGR-Core** | — |
| D24 | 8. `EJ-EXC-01` | **Fuera**: referencia de campo con parámetros incompletos; queda en su ficha, con lo que falta | Regla 1 |
| D25 | 4, 5. Tiempo y roca expansiva | **Fuera** (D1): sin fuente; cuando la haya, con el tiempo físico de la 019 | — |
| D26 | RF-6, RF-7 | **No se aplican**: no entra ningún modelo con historia de deformación ni con tiempo | D1, D3 |

## Depende de

- Specs 008 (el contrato, Mohr-Coulomb, su tangente), 022 (el banco, `stress_dependent`), 023 (el
  casquete y el estado inicial por OCR), 024 y 025 (Rowe; la búsqueda del conjunto activo); 007
  (el corte del escalón).

## Contexto y objetivo

Los suelos reales tienen una rigidez que depende de la tensión y del nivel de deformación, distinta
en carga noval y en descarga. **Hardening Soil** (Schanz 1998; Schanz, Vermeer y Bonnier 1999) la
modela con dos endurecimientos: el de corte, cuyas superficies son las líneas de deformación de
corte constante de la hipérbola del triaxial drenado, y el volumétrico, un casquete elíptico; con
la rotura de Mohr-Coulomb, un corte a tracción y la dilatancia de Rowe. Sus datos son los de los
ensayos habituales: E_50 del triaxial, E_oed del edómetro, E_ur de la descarga, el exponente m y
K_0^nc. Esta spec lo integra con la fuente leída, lo valida en un punto contra la solución cerrada
de sus ecuaciones y deja fuera, anotados, los modelos del catálogo sin publicación original.

## Usuarios / actores

- **El ingeniero de excavaciones y obras en arena y arcilla**, que trabaja con E_50, E_ur y E_oed.
- **El investigador**, que necesita la formulación auditable de un modelo que conoce por un manual.
- **Los casos de validación.**

## Historias de usuario

- H1: Como ingeniero quiero usar Hardening Soil con sus parámetros habituales y ver con el resultado
  cada valor que el programa calibró o tomó por defecto.
- H2: Como ingeniero quiero saber, al elegir el modelo, de qué publicación sale y cuál es su caso de
  validación; y que un modelo sin publicación no se me ofrezca.
- H3: Como investigador quiero reproducir un triaxial y un edométrico de Hardening Soil en un punto
  y compararlos con la fuente.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA solo ofrece un modelo de esta spec cuando su publicación científica original está
  leída, citada en el código por autor y año, y el modelo tiene su prueba en un punto de Gauss contra
  ella (regla 8); hasta entonces no aparece en ningún menú ni diálogo (D1).
- RF-2: CUANDO el usuario elige Hardening Soil, EL SISTEMA muestra su fuente y su caso de
  validación (D19).
- RF-3: EL SISTEMA integra Hardening Soil con su endurecimiento de corte y de casquete, su rotura de
  Mohr-Coulomb, su corte a tracción, su rigidez dependiente de la tensión y la dilatancia de Rowe,
  según Schanz (1998) y Benz (2007) (D2, D5, D6, D10).
- RF-4: EL SISTEMA no tiene calibraciones ocultas: los parámetros internos se calculan de forma
  reproducible una vez por material, o se dan; se guardan con el modelo y se muestran con el
  resultado, con s_min y los valores por defecto (D7, D9, D19; regla 12).
- RF-5: EL SISTEMA fija el estado inicial con la definición de D8 a partir de la tensión inicial, y
  SI el estado inicial queda fuera de la rotura o del corte a tracción, ENTONCES lo dice; no lo
  reajusta en silencio.
- RF-8: La ley tiene su referencia en Python, su tangente consistente comprobada contra la derivada
  numérica, su prueba en un punto de Gauss contra la fuente (caso 068) y un test de signo (D11). No
  tiene Rust (D13).
- RF-9: Cada opción (R_f, m, ψ, OCR, s_min, σ_t, K_0^nc, E_oed, la calibración calculada o dada)
  lleva su test que mueve el número (regla 7); los textos pasan por `tr()` y las acciones están en un
  menú.
- RF-10: SI se pide la reducción de resistencia con un material de Hardening Soil marcado, ENTONCES
  EL SISTEMA la rechaza con su regla (D15).
- RF-11: SI un material de Hardening Soil está acoplado al agua, varía con la profundidad o tiene
  valores por punto, ENTONCES EL SISTEMA lo rechaza con su regla (D15).

(RF-6 y RF-7 del borrador no se aplican: D26.)

## Validación numérica

| Caso | Referencia | Qué se compara |
|---|---|---|
| **068** (A) triaxial drenado, ψ = 0, casquete lejos | Benz (7.14), Schanz (4.20): la hipérbola exacta; la meseta q_f (4.37); la descarga con E_ur | ε1 frente a q; q_f; Δε1, 10⁻⁹ |
| **068** (B) biaxial en deformación plana | La misma con la elasticidad de la deformación plana | ídem |
| **068** (C) con Rowe | El Euler implícito de la fuente en forma cerrada; la integral, como convergencia | ε1, ε_v, 10⁻⁹ |
| **068** (D) compresión isótropa | ε_v = Δp/K_c (m = 0); el Euler de la fuente en forma cerrada (m ≠ 0) | ε_v, 10⁻⁹ |
| **068** (E) triaxial normalmente consolidado | Identidad del punto y la probeta (T6, Q8) | 10⁻⁸ |
| **068** (F) los internos de Benz | **Comparación**: sus datos (ap. D) | E_50, E_oed, K_0^nc |
| **068** (G) Hostun (`VER-CNS-01` D4, D5) | **Comparación**: Schanz (1998), Tabla 4.1 y Figs. 4.18 y 4.20 | σ1/σ3 y ε_v frente a ε1 |
| Tangente | La derivada numérica | 10⁻⁶ |
| Regla 7 | — | Cada opción de RF-9 mueve el número |

## Requisitos no funcionales

- El motor recibe los parámetros ya en sus unidades, con los internos calibrados (regla 11); la
  calibración se calcula una vez por material y se guarda, no en cada punto.
- Un modelo sin Hardening Soil no se hace más lento: la ley vive en su módulo y solo corre en sus
  puntos.

## Casos límite

- σ3 + c cot φ que se acerca a cero (rigidez nula: s_min, D9); un iterado más allá del vértice (el
  cono no está definido: la búsqueda lo salta).
- Estado inicial fuera de la rotura o del corte (error, D8); tensión inicial nula (p_p = 0).
- La rotura dentro de un escalón; las esquinas cono–casquete en el triaxial (cuatro planos, de tres
  en tres) y rotura–tracción.
- Descarga y recarga (elástica hasta la superficie de antes).

## Fuera de alcance

- Los modelos de rozamiento movilizado, suelo blando, fluencia y roca expansiva (D1); pequeñas
  deformaciones (D3); `EJ-EXC-01` (D24).
- El modelo de usuario cargado desde código externo (008, RF-8).
- El no drenado y la consolidación con esta ley, el SSR, las variaciones y los valores por punto
  (D15).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D26, 2026-12-14)
- [x] Hardening Soil con su fuente leída (Schanz 1998, Benz 2007), su prueba en un punto (068) y su
      tangente contra la derivada numérica; los demás modelos fuera de los menús y anotados en el
      changelog (v0.0.110)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] 068 dentro de su tolerancia, fijada por la teoría antes de medir el programa entero
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado (v0.0.110 a v0.0.113); fichas con su «Seguimiento» (`VER-CNS-01`,
      `EJ-EXC-01`)

## Los RF, uno a uno (2026-12-14)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: solo Hardening Soil, con su fuente citada en el código y el caso 068; ningún otro modelo de la spec en un menú | `engine/reference/hardening_soil.py`; `gui/dialogs/materials.py` (`LAW_NAMES`) |
| RF-2 | Hecho: la fuente y el caso en la nota de la página, en el informe y en «lo que decide» | `test_gui_hardening_soil_v0112`; `test_hardening_soil_model_v0111::TestTheTranslation` |
| RF-3 | Hecho: el cono, la rotura, el casquete y el corte con sus esquinas, la rigidez con σ3, Rowe ≥ 0 | `test_hardening_soil_engine_v0110`; caso 068 |
| RF-4 | Hecho: los internos calibrados (D7) o dados, en memoria por material, en la fila de la ley y el archivo de resultados, dichos con el resultado; s_min y los valores por defecto dichos; «Calibrar ahora» en la ventana | `engine/hardening_soil_calibration.py`; `translate._hardening_soil_values`; `TestTheCalibration` |
| RF-5 | Hecho: el estado inicial de D8; fuera de la rotura o del corte, error con su frase | `hardening_soil.initial_state`; `TestTheInitialState` |
| RF-8 | Hecho, salvo Rust (D13): la referencia, la tangente contra diferencias en 150 estados, el caso 068, el signo | `test_hardening_soil_engine_v0110`; `test_case_068_v0113` |
| RF-9 | Hecho: m, R_f, ψ, OCR, s_min, σ_t, E_i^ref, α, K_s/K_c, E_ur^ref, ν, p_ref, c y φ mueven el número; E_50, E_oed y K_0^nc mueven los internos; los internos dados mueven el desplazamiento del modelo; `tr()` y el menú | `TestRuleSeven`; `TestTheCalibration`; `TestTheTranslation` |
| RF-10 | Hecho: el SSR de un material marcado se rechaza (regla del modelo y `reduction.NotReducible`) | `TestTheRules` de los dos archivos |
| RF-11 | Hecho: acoplado al agua, variando con la profundidad o con valores por punto, rechazado con su regla | `TestTheRules` de los dos archivos; los censos |

Las referencias T00 y T07b son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); la carpeta B es la de la
documentación de la interfaz del programa de referencia, en el mismo sitio.
