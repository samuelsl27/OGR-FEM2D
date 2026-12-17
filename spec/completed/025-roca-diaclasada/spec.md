# Spec 025 — Roca diaclasada (juntas ubicuas)

> **Cerrada el 2026-12-14 por la propietaria** («sí»): D1–D24 aprobadas, con los hallazgos y
> «Los RF, uno a uno».
>
> **Hecha el 2026-12-14 (v0.0.106 a v0.0.109).** La roca diaclasada
> (una matriz elástica, Mohr-Coulomb o Hoek-Brown con 1 a 3 familias de planos con la resistencia
> de una propiedad de junta) en el motor, el modelo (archivo 21), los resultados, el banco (con el
> cortante libre) y la ventana, y el postproceso de juntas ubicuas (*Juntas → Juntas ubicuas…*);
> **el caso 067 cumple**: el peor error, 9.2·10⁻¹³ en el punto y 2.1·10⁻¹¹ en la probeta, frente a
> 10⁻⁶, con el mecanismo de la referencia en cada variante. **Hallazgos para su OK**: la errata de
> los rótulos de la Fig. 4.18 de JCZ (S_o por S_w); el algoritmo sin fuente que lo describa entero
> (D5: piezas de de Souza Neto et al. y una reducción nuestra), con dos defensas añadidas al
> calcular (la primera aproximación de un conjunto con los multiplicadores ya resueltos y el
> jacobiano elástico donde la matriz es singular, y mínimos cuadrados como último recurso); un
> túnel sin sostenimiento en roca con planos débiles colapsa y la fase acaba con la negativa de la
> ley en el punto donde el iterado se va; el banco que antes rechazaba una ley que acopla el
> cortante; el Barton-Bandis del núcleo, distinto y no usado (D23). Lo que queda para su OK: D1–D24
> y «Los RF, uno a uno».
>
> **Revisada el 2026-12-14 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 025 … hasta completar la spec»). Las dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D24) tomadas con el código de la v0.0.105, el núcleo `ogr-core` v0.2.26 y las fuentes de
> `Referencias/Bibliografia` leídas para ello. **Las decisiones van con este documento para su OK**;
> las de fondo, las primeras a revisar: **el alcance (D1)**, la ley y el postproceso de las juntas
> ubicuas, con un caso propio (**067**) contra la teoría del plano de debilidad de Jaeger, Cook y
> Zimmerman (2007), §4.9, porque ningún caso del índice la pide; **el algoritmo (D5)**, el Euler
> implícito con varias superficies (Koiter) y la búsqueda del conjunto activo de los cristales de de
> Souza Neto et al. (2008, Box 16.3), con el retorno de la matriz anidado (una reducción nuestra,
> exacta por ser la matriz isótropa); **las envolventes (D7)**, las de las propiedades de junta de la
> 015, sin una segunda implementación; **el residual por mecanismo (D10)**, que generaliza la marca
> del solver de la 008; y **el banco con el cortante libre (D17)**. El cómo, en `plan.md`; las
> tareas, en `tasks.md`. Versiones (D22): **v0.0.106** (A, el motor y el banco), **v0.0.107** (B, el
> modelo, el archivo 21, los resultados y el postproceso), **v0.0.108** (C, la ventana) y
> **v0.0.109** (D, el caso 067 y el cierre). Lo que sigue a la revisión es el alcance revisado;
> donde el borrador no coincida, mandan las decisiones.

## Revisión del 2026-12-14

### Lo que hay hoy en el código (v0.0.105)

- **El contrato de ley** (`engine/reference/laws.py`, spec 008, D1): `integrate(stress, state,
  strain_increment)` → tensión, estado, modo y tangente consistente, con el estado por punto de
  ancho fijo por ley. Nueve leyes (tipos 0 a 8); las de los tipos 4 a 8, **solo en la referencia
  de Python** (`interface.PYTHON_ONLY`: la variante de Rust delega la fase entera).
- **La matriz** que pide el modelo del catálogo ya existe entera: el elástico, el **Mohr-Coulomb**
  de la 008 (retorno en principales en forma cerrada, corte a tracción de Clausen, caída frágil a
  residual `MC-RES`) y el **Hoek-Brown generalizado** (con su residual), cada uno con su tangente
  consistente y su `integrate`.
- **Las envolventes de los planos ya existen** en las juntas discretas de la 015
  (`engine/reference/joint.py`): Coulomb con corte a tracción, pico y residual y dilatancia ψ
  (Lourenço 1996, h = 0), y **Barton-Bandis** (Barton y Choubey 1977, ec. 2, con φmáx = 70° y φr
  por encima de JCS); en tracciones (σn, τ) del plano, con tracción positiva. **El hiperbólico no**
  (015, D1: sin fuente). El modelo las guarda como **propiedades de junta** (`JointProperty`: kn,
  ks, criterio y sus parámetros, si el SSR la reduce) y las juntas discretas las usan por su id.
- **La caída frágil** (008, D5 bis; 014, D4; 015, D7): la ley lee la marca y el solver la escribe;
  **una marca por punto** (la primera variable del estado), que el solver pone a los puntos que
  acaban un escalón convergido plastificando, y repite el escalón.
- **La tabla de materiales del motor** (16 columnas) no cabe una ley con familias: la 024 (D24)
  ya resolvió que lo que no cabe **viaje con el objeto de la ley** (`interface.Geometry.laws`).
- **El banco de ensayos** (022, `engine/laboratory.py`): el punto y la probeta, con el cortante
  **sujeto** (γ = 0); una ley que acopla el cortante con las normales se **rechaza** («the law
  couples what the specimen cannot hold»). Un plano inclinado acopla: el banco no podía ensayar
  esta ley sin cambiar.
- **El convenio del ángulo** de la 022 (`aniso_angle`): el eje 1 del material desde +x, en grados,
  antihorario.
- **El factor de resistencia** (`results/strength.py`, 008 D10, definición del programa) por ley;
  el SSR (`engine/strength_reduction.py`) reduce los materiales marcados con `reduction.reduced`
  (Hoek-Brown no se reduce, 009 D9) y las juntas por su casilla (015, D11).
- **Las secciones de caudal** (017) son el precedente de algo que se guarda con el modelo, se
  calcula de los resultados y **no entra en la huella** (no cambia ningún número).
- **El archivo** va por la versión 20.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

`ogr_core.materials.builtin_models` tiene un `BartonBandis` de equilibrio límite (resistencia frente
a σn, con el tope del ángulo total en 75° por defecto, la pendiente por diferencias centradas y σn
acotada a 10⁻⁶), un `Hyperbolic` y los anisótropos (`AnisotropicLinear`, que cita a Mercer 2012 y
2013; `SnowdenModifiedAnisotropicLinear`, `GeneralizedAnisotropic`); `geometry/anisotropic_surface.py`
orienta la estratificación punto a punto. **Ninguno es una ley tensión-deformación**: no tienen
potencial ni tangente, y el Barton-Bandis del núcleo no es el de la 015 (otro tope, otra pendiente).
La ley de los planos usa el de la 015, el que ya cumple el contrato (D7). OGR Slip2D no tiene leyes
tensión-deformación. **Nada que pedir a OGR-Core** (D23); la diferencia de los dos Barton-Bandis se
dice aquí, sin cambiar ninguno (no es un error: son de dos métodos).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **El plano de debilidad**: \|τ\| = S_w + µ_w σ, σ y τ en el plano (3.21)–(3.22); la tensión que lo hace deslizar, σ1 = σ3 + 2(S_w + µ_w σ3)/((1 − µ_w cot β) sin 2β), β entre σ1 y la normal; sin deslizamiento si β ≤ φ_w o β = 90° | Jaeger, Cook y Zimmerman (2007), §3.5, ecs. (3.20)–(3.28), y §4.9, ec. (4.42) (Jaeger 1960); la misma con el ángulo al plano, Hoek y Brown (1980), ec. (57), pág. 157 | págs. 73–74 y 104 (PDF 86–87, 117) |
| **La roca con una familia**: la menor de la (4.42) y la de la roca intacta (4.45), σ1 = 2S_o tan β_o + σ3 tan² β_o, tan 2β_o = −1/µ_o (4.46); «failure somewhere within the rock … the smaller of two values»; Fig. 4.18 con µ_w = 0.5, µ_o = 0.7, S_o = 2S_w | ídem, §4.9, ecs. (4.42)–(4.46), Fig. 4.18 | págs. 104–105 (PDF 117–118) |
| **La resistencia de Barton**: τ = σn tan(JRC log₁₀(JCS/σn) + φr), «arctan τ/σn = 70° is the suggested maximum» | Barton y Choubey (1977), ec. (2), pág. 4 (la de la 015, D6) | (spec 015) |
| **El Hoek-Brown generalizado** de la matriz: σ1 = σ3 + σci (m_b σ3/σci + s)^a | Hoek, Carranza-Torres y Corkum (2002), ec. (1) (la de la 008) | (spec 008) |
| **El Coulomb de un plano y su potencial**: f = \|τ\| + σ tan φ − c, g = \|τ\| + σ tan ψ, el corte a tracción f = σ − σt asociado, tracción positiva | Lourenço (1996), §4.2, ecs. (4.3), (4.10), (4.13) (la de la 015) | (spec 015) |
| **Varias superficies**: el flujo de Koiter ε̇ᵖ = Σ γ̇ᵢ Nᵢ, γ̇ᵢ ≥ 0, y las condiciones Φᵢ ≤ 0, γ̇ᵢ ≥ 0, Φᵢ γ̇ᵢ = 0 de cada una | de Souza Neto, Perić y Owen (2008), §6.3, ecs. (6.73)–(6.78) | págs. 156–157 (PDF 181–182) |
| **Planos de deslizamiento con su normal y su dirección**, el flujo de varios a la vez (16.9), la tensión resuelta sobre cada uno; **la búsqueda del conjunto activo**: «a tentative active set», Newton en sus multiplicadores con el jacobiano (16.70), la comprobación «Δγα < 0 for any α ∈ A OR \|Φα\| > ϵtol for any α» y el siguiente conjunto; los sistemas «mirrored» (los dos sentidos del deslizamiento) | ídem, §16.4 y §16.6, ecs. (16.9)–(16.10), (16.70), Box 16.3 y la Tabla 16.1 | págs. 694–710 (PDF 719–735) |
| **La tangente consistente** de un retorno implícito, dσ/dε del escalón | ídem, ec. (4.81) y Box 4.2 | (spec 001) |

**Lo que se comprobó en la página** (`comprobaciones/figura_418.py`): la Fig. 4.18 de JCZ, con las
ecuaciones como están impresas, daría σ1/S_o = 3.84 y 7.53 en las mesetas y 1.62 y 4.25 en los
mínimos; la figura muestra 7.7 y 11.4, 3.3 y 5.9. **Con los ejes leídos como σ/S_w** (σ3/S_w = 0 y
1) las ecuaciones dan la figura: 7.68 y 11.37, 3.24 y 5.85, con los planos mandando de unos 35° a
81°. **Errata de la figura** (regla 6): sus rótulos dicen S_o donde los números son de S_w; las
ecuaciones son las que se usan. Con los datos de T07a §9.6 (matriz φ = 35°, c = 100 kPa; planos φ =
30°, c = 40 kPa), las mismas ecuaciones dan 384.2 kPa y un mínimo de 138.6 kPa a 60° con una familia,
y a 30° y 60° con dos perpendiculares, la comprobación propia de T07a.

**Lo que no está y se buscó** (2026-12-14): Zienkiewicz y Pande (1977), el modelo multilaminar (de
pago, viscoplástico, dependiente del tiempo); Azami, Yacoub y Curran (2012) (actas de un congreso,
sin copia); Bandis, Lumsden y Barton (1983); Hoek (1983); Pande, Beer y Williams (1990), que cita
JCZ. Ningún texto local describe el retorno de un material con planos de debilidad difuminados
(Clausen 2007, Potts y Zdravković 1999, Yu 2006 y Davis y Selvadurai 2002, buscados): el algoritmo
se arma con las piezas de de Souza Neto et al. (2008) de arriba (D5).

### Las fichas releídas

- **`VER-STR-06`** y **`VER-STR-27`** son el caso 031 de la 015 (una junta discreta, JCZ 3.28):
  se quedan allí (D2). **Ningún caso del índice pide la roca diaclasada** (no hay código de función
  para ella); los de juntas con SSR que hablan de estratificación (`VER-JNT-09`, `-10`, `-15`) la
  modelan con juntas discretas y son de la 015 y la 020.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1. ¿Se abre sin caso? | **Se abre entera**: la **ley de roca diaclasada** (RF-1 a RF-5) y el **postproceso de juntas ubicuas** (RF-6 a RF-8), con un **caso propio, el 067** (D18), contra la teoría del plano de debilidad (JCZ §4.9), como la 024 tuvo el 066 | La propietaria la abrió; hay solución cerrada exacta y fuente leída |
| D2 | 2. `VER-STR-06` | **Se queda en la 015** (caso 031, la junta discreta). Su solución, JCZ (3.28) = (4.42), es la referencia del 067 con el material difuminado; la comparación de las dos en una misma columna se deja al investigador (H3), sin caso | Lo que proponía el borrador |
| D3 | 3. Cuántas familias; T07c §5 | **De 1 a 3 familias por material** (T07a §9, M12c §4); el algoritmo admite más, la interfaz y las reglas no. **Los criterios anisótropos de equilibrio límite de T07c §5 fuera**: sin fuente citable de elementos finitos (Mercer no está) y no son leyes con potencial | El catálogo; «no inventes» |
| D4 | 4. Rigidez de los planos | **Solo resistencia**, como el catálogo: los planos no añaden flexibilidad elástica; **kn y ks de la propiedad de junta no actúan en una familia**, y el informe lo dice. La rigidez equivalente de JCZ cap. 12 con la elasticidad anisótropa de la 022, fuera (otra spec, si un caso la pide) | El catálogo (T07a §9.8: «el modelo parece solo de resistencia»); regla 7: un número que no hace nada se dice |
| D5 | 5. Algoritmo | **Euler implícito con todas las superficies a la vez** (Koiter, dSN ecs. 6.73–6.78): σ = σn + D(Δε − Σ λp mp − Δεᵖ_matriz), el flujo de la matriz en la tensión final, cada mecanismo activo en su superficie, los demás dentro, λ ≥ 0. **Reducción nuestra, exacta**: como la matriz es isótropa y su elasticidad es D, la parte de la matriz es su propio retorno desde la prueba σn + D(Δε − Σλp mp): **σ(λ) = matriz.integrate(σn, estado, Δε − Σλp mp)**, con su tangente C_m. Los λ de los planos son las raíces de f_a(σ(λ)) = 0 sobre **un conjunto activo tentativo**, buscado como dSN para los cristales (Box 16.3): primero una actualización rápida desde los mecanismos violados en σ(0) (fuera el multiplicador más negativo, el signo de τ corregido, dentro el más violado); si no acaba, **todas las combinaciones** (ninguno, el corte con cada signo de τ —los sistemas «mirrored»—, la tracción o los dos, por familia), primero las de menos mecanismos, y entre ellas las violadas en σ(0) y con su signo de τ; **la primera válida** (Box 16.3 viii) es el escalón. Con un mecanismo, la raíz acotada por Brent; con varios, Newton con J_ab = −∇f_a·C_m·m_b (16.70 con H = 0) y mitades. **La tangente consistente**: C_m − C_m M (G C_m M)⁻¹ G C_m (nuestra derivación; el test la compara con la derivada numérica). Ninguno válido: `ReturnMappingError` y el motor parte el escalón (007). Zienkiewicz y Pande (1977), viscoplástico, no (no está) | Las piezas de la fuente leída; la reducción, comprobada por los tests con las condiciones del estado final; con flujo no asociado la elección puede no ser única: el orden es la decisión |
| D6 | 6. Orientación | **α, la inclinación de la traza de los planos desde +x, en grados, antihorario**: el convenio de la 022 (con la estratificación en el eje 1, el mismo número); s = (cos α, sin α), n = (−sin α, cos α). **Cualquier valor finito**: α y α + 180° son el mismo plano (se guarda como se da). **Fuera**: la traza desde el buzamiento y su dirección (el modelo no tiene norte ni el azimut de su sección) y la orientación variable de la superficie anisótropa del núcleo | Un único convenio en el programa (RF-5); lo que no tiene dato en el modelo, fuera |
| D7 | 7. Las envolventes | **Cada familia toma una propiedad de junta de la 015** (por su id), Mohr-Coulomb o Barton-Bandis: la misma ley, el mismo convenio, las mismas comprobaciones (`joint.law_problems`) y el mismo SSR; una propiedad elástica no tiene resistencia y se rechaza. Barton-Bandis: log₁₀ (BC77, ec. 2; la «JCR» de T07a §9.2 es errata), \|τ\|, σ′ = −σn, φmáx = 70° (va con el resultado, como en la 015), sin tracción (f_t = σn); `joint.barton_strength`. **El hiperbólico no** (015, D1). **Tracción positiva** como la fuente de la 015 | RF-2: una sola implementación |
| D8 | 8. Postproceso | **Vive aquí** (comparte la envolvente). **El factor de un plano**: la resistencia al corte de su propiedad en su σn entre \|τ\| (pico; el postproceso no tiene historia); **más allá de su corte a tracción, «tracción»** (sin número, como el factor de resistencia de la 008; la referencia da 0, que parece un factor: RF-7); con τ = 0, infinito (sin cortante; como magnitud dibujada, sin valor). **Con varias familias, el menor**; **«Juntas y roca»**, el menor con el factor de resistencia de la 008 del material del punto (D10 de la 008: una definición del programa, dicha) | RF-6, RF-7; I02 §4 |
| D9 | 9. SSR | **Un material diaclasado marcado se reduce entero**: la matriz por su regla de la 009 (`reduction.reduced`; con Hoek-Brown, rechazado como siempre, 009 D9) y **cada familia por la regla de su propiedad de junta y su casilla** (015, D11: reducida por defecto; c/F, arctan(tan φ/F), ψ igual, σt/máx(F, 1); Barton-Bandis, τ_B/F). Sin marcar, nada. El resultado ya lista los materiales y las propiedades reducidas | Las reglas que ya hay, sin una nueva |
| D10 | 10. Residual en los planos | **La caída frágil por mecanismo**: la de la 008 (D5 bis) y la 015 (D7), con **una marca por mecanismo** (la matriz, si su ley tiene residual, y cada familia, si su propiedad lo tiene). La ley lee las marcas y nunca las escribe; **`reached`** dice al solver, con el estado al final de un escalón convergido, qué mecanismos llegaron a su pico sin marcar; el solver los marca y repite el escalón (el contrato de ley gana `marks_mechanisms` y `reached`) | El precedente probado; el mismo «cuándo cae» de la 008 |
| D11 | — : la ley | **La matriz**: elástica, Mohr-Coulomb (con su corte a tracción y su residual; sin el término viscoso de la 011) o Hoek-Brown generalizado (con su residual), con sus propios parámetros del material. **Cada familia**: corte f_s = \|τ\| − τ_s(σn) con g_s = \|τ\| + σn tan ψ y tracción f_t = σn − σt asociada; mᵢ = ∂gᵢ/∂σ en (εxx, εyy, γxy), sin componente z (en deformación plana εz sigue nula sin parte plástica de los planos) | El catálogo (T07a §9.1–9.2); las fórmulas de la 015 |
| D12 | RF-3: el estado y el modo | **El estado** (2 + 4F): la marca de la matriz y su modo en el escalón; por familia, su marca, **su deformación plástica de corte γᵖ** (con signo, a lo largo de s), **su deformación plástica normal** (la apertura: tan ψ λ_s + λ_t) y su modo en el escalón (0 elástica, 1 desliza, 2 abierta: los de la 015). **El modo del punto**: los bits de la matriz, **un bit nuevo, `JOINT` (32)**, cuando una familia plastifica, y `RESIDUAL` cuando lo hace una marcada | RF-3; el precedente de `SOFTENING` |
| D13 | — : el motor | **`jointed_rock`, tipo 9, clase `JointedRock`, solo en la referencia de Python** (`PYTHON_ONLY`: no se toca `rust/`; la identidad Python–Rust de RF-9 no se aplica). **La fila**: E, ν, el tipo de la matriz, el número de familias y los parámetros de la matriz; **las familias viajan con la ley** (`Geometry.laws`, como la tabla de la 024); el **archivo de resultados guarda las familias** de cada material (un atributo aparte) para que los resultados rehagan la ley entera | La tabla tiene 16 columnas y Rust comprueba el ancho; el factor de resistencia necesita las familias |
| D14 | — : el análisis | **Solo deformación plana**: una familia de planos inclinados no es axisimétrica (en axisimetría serían conos), como las juntas discretas (015, D14); se rechaza con su regla | Lo que la geometría admite |
| D15 | — : con qué no va | **Se niega con su regla** (`jointed_rock`): el acoplamiento con el agua de la 019 (no drenado y consolidación), las variaciones con la profundidad y los valores por punto (020). **Con agua estática** (010) **funciona** (las tensiones efectivas); los elementos infinitos toman la E y la ν de la matriz | Lo que se valida aquí |
| D16 | — : `VALIDATED` | **T6 y Q8 en deformación plana** (el caso 067 en el punto y la identidad del punto y la probeta con T6 y Q8), **y lo que admita su matriz** (con Hoek-Brown, T6) | Spec 008, D12; la 024 |
| D17 | — : el banco | **El cortante libre** (`Test.shear = "free"`): τ = 0 con γ libre, en deformación plana, con la dirección lateral en tensión; **en el punto**, γ es una incógnita más de su Newton; **en la probeta**, la base apoyada en v con un solo nudo fijo en u, la presión en las dos caras laterales y v impuesta en todos los nudos (u libre). Lo que el banco rechazaba (una ley que acopla el cortante, también la elasticidad anisótropa girada de la 022) se puede ensayar así | El ensayo de la fuente tiene τ = 0 en los ejes del ensayo, y la columna de la 015 (caso 031) también |
| D18 | — : el caso | **067, «biaxiales de roca diaclasada: el plano de debilidad»**, en deformación plana con el cortante libre, **en el punto del banco y en la probeta de T6** (una celda) y Q8: (A) **la Fig. 4.18 de JCZ** (µ_w = 0.5, µ_o = 0.7, S_o = 2 S_w = 1000 kPa; σ3/S_w = 0 y 1, leídas como D: la errata) con β de 0° a 90° cada 10°; (B) **los datos de T07a §9.6** a compresión simple con una familia y con dos perpendiculares; (C) **un plano de Barton-Bandis**; (D) **una matriz de Hoek-Brown**; (E) **el residual de un plano** (solo en la probeta: lo marca el solver). **La referencia**: la menor de la (4.42) de cada familia y la de la matriz, en forma cerrada (`tests/_jointed_rock_025.py`; Barton-Bandis, la primera raíz por bisección). **Tolerancia: 10⁻⁶ relativo a la meseta**, escrita antes de medir el programa: el retorno de una ley perfectamente plástica deja la tensión en la superficie a redondeo, el ensayo homogéneo no tiene error de malla (el parche), y queda la del Newton del banco (10⁻¹² en el punto, 10⁻¹⁰ en la probeta) | Regla 1: la solución de la fuente sin el programa; regla 9: la probeta es de una celda y no hay malla que converger |
| D19 | RF-3, RF-6: resultados | **Seis magnitudes** de un tipo nuevo (`jointed_rock`, del estado, solo con un material diaclasado): **γᵖ y εᵖ_n de cada familia** (1 a 3). **El factor de resistencia** de un material diaclasado: el menor del de su matriz y el de cada familia (el de D8, con su marca: pico o residual); «tracción» si una familia está más allá de su corte. **La plastificación**: los puntos con `JOINT` con su color y su leyenda. **El informe del cálculo**: los puntos en que desliza o se abre cada familia, por material. **El postproceso** (D21) | RF-3, RF-6 |
| D20 | — : el modelo | **`Material.families`**: de 0 a 3 **familias** (`JointFamily`: la inclinación en grados y el id de una propiedad de junta), solo con las leyes elástica, Mohr-Coulomb y Hoek-Brown (un material con familias es «diaclasado»: su ley en el motor es `JointedRock` con la de siempre como matriz). La regla `jointed_rock` del modelo: la propiedad existe y no es elástica, como mucho 3, inclinación finita, la ley de la matriz, la axisimetría, el acoplamiento, las variaciones | El catálogo (M12c §4: la casilla *Jointed Material* sobre Mohr-Coulomb o Hoek-Brown) |
| D21 | RF-6 a RF-8: el postproceso | **`Model.ubiquitous`**: de 0 a 3 familias (inclinación y propiedad, como D20) y «juntas y roca» (sí o no); **se guarda con el modelo y no entra en la huella** (como las secciones de caudal de la 017: se calcula de los resultados y no cambia ningún número). **Una magnitud**, «juntas ubicuas», en la lista cuando hay familias; **la acción en el menú de interpretación** (*Datos → Juntas ubicuas…*, regla 3) con su diálogo; la leyenda dice las familias y la opción. Los planos no se dibujan (no hay bloque de tensiones en el programa) | I02 §4; RF-8 |
| D22 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.106**, el motor (la ley, el tipo 9, `JOINT`, la marca por mecanismo en el solver, el SSR, las reglas) y el banco con el cortante libre; **B, v0.0.107**, el modelo, el archivo 21, la traducción, el informe, las operaciones, los resultados, el factor de resistencia y el postproceso; **C, v0.0.108**, la ventana (las familias en Materiales; la plastificación, las magnitudes y el diálogo de juntas ubicuas en la interpretación); **D, v0.0.109**, el caso 067 y el cierre | Como la 021 a la 024 |
| D23 | — : el núcleo | **Nada que pedir a OGR-Core** (arriba) | — |
| D24 | — : el archivo | **La versión 21**: `families` en cada material (lista de {inclinación, propiedad}, vacía si no tiene) y `ubiquitous` en el modelo ({familias, juntas y roca}), siempre (el lector pide las claves exactas de su versión, como las variaciones de la 15); lee la 20; en la huella, las familias solo si un material tiene (un modelo sin ellas conserva su huella) | Como la 015 a la 020 |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila de la 025 (fase 5) con lo hecho y el caso 067.
- **El contrato de ley** (`laws.py`, `docs/motor/leyes.md`): el bit `JOINT` y la marca por
  mecanismo (`marks_mechanisms`, `reached`).
- **El banco** (`docs/motor/ensayos.md`): el cortante libre.
- **La tabla de fuentes** de `Referencias/Bibliografia/00_LEEME.md`: JCZ §3.5 y §4.9 leídos (con la
  errata de la Fig. 4.18); de Souza Neto §6.3 y §16.4–16.6 leídos.
- **S06** (pendientes de la carpeta D del análisis de interfaz): *Define Ubiquitous Joints*, con
  destino (esta spec).

## Depende de

- Spec 008 (la matriz: Mohr-Coulomb y Hoek-Brown generalizado con residual, dilatancia y tracción;
  el contrato de ley; la caída frágil) y 007 (el corte del escalón).
- Spec 015 (las envolventes de los planos y sus propiedades) y 022 (el banco de ensayos; el convenio
  del ángulo).
- Specs 005 y 006 (el factor de resistencia, las magnitudes, los menús de interpretación), para el
  postproceso; 009 y 015 (D11) para el SSR; 024 (la ley que viaja con la geometría).

## Contexto y objetivo

Un macizo con familias de discontinuidades muy próximas no se puede mallar junta a junta. El modelo
de **roca diaclasada** las «difumina»: en cada punto, una matriz (elástica, Mohr-Coulomb o
Hoek-Brown generalizado) y hasta tres familias de planos de debilidad, cada una con su criterio de
junta (Coulomb o Barton-Bandis), pico y residual, dilatancia y tracción. La resistencia a compresión
de una probeta deja de ser una sola: depende de la inclinación de los planos, con la curva en «U» de
Jaeger (1960).

Aparte está el pendiente de S06, «*Define Ubiquitous Joints*»: en la interpretación, un
**postproceso** que, con las tensiones ya calculadas, da el factor de seguridad frente al
deslizamiento en planos de orientación dada, sin cambiar tensiones ni desplazamientos. Comparte con
la ley la envolvente del plano.

## Usuarios / actores

- **El ingeniero de rocas**, en taludes y túneles en macizos estratificados o con familias densas.
- **La interpretación** (006), que ofrece el postproceso; **el investigador**, que compara la junta
  difuminada con la discreta de la 015.

## Historias de usuario

- H1: Como ingeniero quiero dar a un material una o varias familias de planos con su inclinación y su
  propiedad de junta, y ver dónde rompe la matriz y dónde desliza o se abre cada familia.
- H2: Como ingeniero quiero, después de calcular, comprobar la seguridad frente a deslizamiento en
  planos de una orientación dada, sin repetir el cálculo.
- H3: Como investigador quiero saber que la ley con una familia da la resistencia del plano de
  debilidad de la fuente para cualquier inclinación.

## Requisitos funcionales (EARS)

**Ley de roca diaclasada**

- RF-1: EL SISTEMA integra una matriz (elástica, Mohr-Coulomb o Hoek-Brown) y de una a tres
  familias de planos difuminados, cada una con su inclinación y una propiedad de junta (D7, D11); la
  plastificación en un plano cambia tensiones y desplazamientos.
- RF-2: EL SISTEMA usa para cada plano la envolvente de la propiedad de junta de la 015, con el
  mismo convenio y las mismas comprobaciones (D7).
- RF-3: EL SISTEMA guarda por punto el modo de la matriz y de cada familia, la deformación plástica
  de corte y la normal de cada familia y sus marcas, y da las deformaciones como magnitudes (D12,
  D19).
- RF-4: CUANDO los planos son mucho más resistentes que la matriz, EL SISTEMA da la ley de la
  matriz a redondeo; CUANDO la familia es una sola, la resistencia en el biaxial frente a la
  inclinación es la del plano de debilidad de la fuente (D18).
- RF-5: EL SISTEMA define la inclinación con el convenio de la 022 (D6).

**Postproceso de juntas ubicuas (pendiente de S06)**

- RF-6: CUANDO el usuario define hasta tres familias con su inclinación y su propiedad de junta,
  EL SISTEMA da en cada punto el factor frente al deslizamiento sobre ellas, el menor de las
  familias y, si se pide, el menor entre juntas y roca, sin tocar los resultados (D8, D21).
- RF-7: SI la tensión normal sobre un plano supera su corte a tracción, ENTONCES EL SISTEMA da
  «tracción» y no un número (D8).
- RF-8: La acción está en el menú de interpretación (regla 3), todo texto pasa por `tr()` (regla
  2) y las familias se guardan con el modelo, fuera de la huella (D21).

**Reglas transversales**

- RF-9: La ley tiene su referencia en Python, su tangente consistente comprobada contra la derivada
  numérica, su prueba en un punto de Gauss contra la fuente (regla 8: el caso 067) y un test de signo
  (regla 10). No tiene Rust (D13).
- RF-10: EL SISTEMA reduce en el SSR la matriz y las familias de un material marcado por sus reglas
  (D9), y el resultado lo dice.
- RF-11: Cada opción (número de familias, criterio, residual, dilatancia, tracción, la casilla del
  SSR de la propiedad, «juntas y roca») lleva su test que mueve el número (regla 7).
- RF-12: SI un material diaclasado está en axisimetría, en el acoplamiento con el agua, con
  variaciones o con valores por punto, o su propiedad no existe o es elástica, ENTONCES EL SISTEMA lo
  rechaza con su regla (D14, D15, D20).

## Validación numérica

| Caso | Referencia | Qué se compara |
|---|---|---|
| **067** (A) Fig. 4.18 de JCZ, dos confinamientos, β cada 10° | JCZ (4.42) y (4.45) en forma cerrada | La meseta de σ1 en el punto y en la probeta, 10⁻⁶ |
| **067** (B) T07a §9.6, una familia y dos perpendiculares, compresión simple | ídem | ídem |
| **067** (C) un plano de Barton-Bandis | BC77 ec. 2 en el plano de JCZ (3.21)–(3.22), la primera raíz | ídem |
| **067** (D) matriz de Hoek-Brown | Hoek et al. (2002) ec. 1 y JCZ (4.42) | ídem |
| **067** (E) el residual de un plano (probeta) | JCZ (4.42) con los valores residuales | la meseta antes y después de la caída |
| Fig. 4.18 de JCZ | Comparación (la figura, leída a ojo; con la errata de sus rótulos) | Las mesetas y los mínimos |
| Planos muy resistentes | Identidad (RF-4) | Igual a la matriz de la 008 |
| Punto y probeta | Identidad (spec 022) | T6 y Q8, a 10⁻⁸ |
| Postproceso | El factor calculado a mano desde una tensión uniforme (JCZ 3.21–3.22) | El factor de cada familia, el menor y el de juntas y roca |
| Regla 7 | — | Cada opción de RF-11 mueve el número |

## Requisitos no funcionales

- El motor recibe la inclinación ya en radianes y las propiedades ya en sus unidades (regla 11).
- Con planos que no plastifican, el escalón es el de la matriz más una comprobación por familia; la
  búsqueda del conjunto activo solo corre donde algún plano está violado.

## Casos límite

- Plano paralelo o perpendicular a la carga (β = 0° o 90°: no desliza); β ≤ φ del plano (tampoco);
  familias casi paralelas; α fuera de −90…90° (el mismo plano que α ± 180°).
- Activación simultánea de la matriz y de varias familias; la esquina corte–tracción en un plano.
- Barton-Bandis con tensión normal nula o de tracción (la esquina en el origen); residual igual a
  pico.
- Incrementos muy grandes con la matriz en su corte a tracción y los planos en tracción: puede no
  haber conjunto válido, y el motor parte el escalón (visto al diseñar, D5).
- Postproceso sobre un material sin resistencia (elástico: solo las juntas), en un punto sin
  cortante en el plano (infinito) o en tracción («tracción»).

## Fuera de alcance

- La junta discreta, las redes de juntas y `VER-STR-06`, `-26`, `-27` (015).
- La rigidez propia de los planos (D4); el hiperbólico (015, D1).
- Los modelos anisótropos de equilibrio límite de T07c §5 (D3); la orientación desde el buzamiento
  y la superficie anisótropa del núcleo (D6); la axisimetría (D14); la presión de agua en los planos.
- El acoplamiento con el agua, las variaciones y los valores por punto con esta ley (D15).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D24, 2026-12-14); el
      pendiente de S06, con destino
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] La ley probada en un punto contra el plano de debilidad (caso 067)
- [x] Las identidades de la tabla, en verde y con dientes (mutaciones 12 de 12), con la tolerancia
      fijada antes de medir
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado (v0.0.106 a v0.0.109)

## Los RF, uno a uno (2026-12-14)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: la matriz (elástica, Mohr-Coulomb, Hoek-Brown) y 1 a 3 familias; el escalón de D5 | `engine/reference/jointed_rock.py`; `test_jointed_rock_engine_v0106` |
| RF-2 | Hecho: cada familia toma la ley de una propiedad de junta de la 015 (`md.joint_law`, `joint.law_problems`, `joint.barton_strength`) | `translate.families`; `TestTheRules` de los dos archivos |
| RF-3 | Hecho: el estado (marcas, modos, γᵖ y εᵖ_n por familia); seis magnitudes; el bit `JOINT`; el informe por familia | `results/quantities.py`, `results/queries.py`; `test_jointed_rock_model_v0107::TestTheResults` |
| RF-4 | Hecho: planos muy resistentes = la matriz bit a bit; una familia = el plano de debilidad (caso 067) | `TestTheStrongPlanes`; `test_case_067_v0109` |
| RF-5 | Hecho: α desde +x, antihoraria, el convenio de la 022; cualquier valor | `jointed_rock.Family.axes`; `TestThePlaneOfWeakness` (β negativo y > 90°) |
| RF-6 | Hecho: el factor de cada familia, el menor, «juntas y roca» | `results/ubiquitous.py`; `TestTheResults` |
| RF-7 | Hecho: más allá del corte a tracción, «tracción» (sin número) | `ubiquitous.plane_factor`; `TestTheResults` |
| RF-8 | Hecho: *Juntas → Juntas ubicuas…*, `tr()`, guardado con el modelo y fuera de la huella | `gui/dialogs/ubiquitous.py`; `test_gui_jointed_rock_v0108`; `TestTheFingerprint` |
| RF-9 | Hecho, salvo Rust (D13): la referencia, la tangente contra diferencias, el caso 067, el signo | `test_jointed_rock_engine_v0106`; `test_case_067_v0109` |
| RF-10 | Hecho: la matriz por su regla y cada familia por la de su propiedad | `reduction.reduced`; `TestTheRules.test_the_strength_reduction` |
| RF-11 | Hecho: el número de familias, el criterio, el residual, la dilatancia, la tracción y la casilla del SSR mueven el número; «juntas y roca» también | `TestRuleSeven`; `TestTheResults` |
| RF-12 | Hecho: axisimetría, acoplamiento, variaciones, valores por punto, propiedad inexistente o elástica, rechazados con su regla | `TestTheRules` de los dos archivos |

Las referencias de la carpeta A y la B son del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`); T00, T07a y T07c, de la carpeta C
(`C_teoria/`); S06, de la carpeta D (`D_sintesis/`); P21, de la carpeta A (`reproducciones/`).
