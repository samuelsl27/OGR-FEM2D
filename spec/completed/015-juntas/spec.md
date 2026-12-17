# Spec 015 — Juntas

> **Cerrada el 2026-12-08 por la propietaria**, que aprobó D3, D5–D10 y D12–D17. Hecha el
> 2026-12-08 (v0.0.53 a v0.0.57). Los casos 030 (STR-28), 031 (STR-06 y STR-27), 032
> (JNT-23) y 033 (STR-26) en la suite; tres hallazgos con la decisión de la propietaria (τ de la
> junta flexible en la pared del 030; STR-06 por carga; la búsqueda lineal sobre un residuo de
> redondeo) y dos fallos corregidos (CHANGELOG_v0.0.57). Los RF, uno a uno, en `tasks.md` (T20).

> **Revisada el 2026-12-08.** Las cuatro decisiones de fondo las eligió la propietaria ese mismo día
> entre las opciones propuestas: **el alcance** (el elemento, Mohr-Coulomb y Barton-Bandis, y las
> redes deterministas de juntas paralelas; fuera el hiperbólico, la dilatancia con límite o
> direccional, las redes estadísticas y el bulón-junta) (D1); **la integración en los nudos
> (Newton-Cotes) y la junta abierta sin tracción**, sin factor de rigidez (D2, D4); **el SSR reduce
> las juntas por defecto** (D11). El resto (D3, D5–D10, D12–D17) sale de ellas y de las fuentes, y va
> con este documento para su OK. El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D17):
> **v0.0.53** (A, el motor), **v0.0.54** (B, la malla con juntas), **v0.0.55** (C, el modelo, el
> archivo, la traducción, las redes, las operaciones y los resultados), **v0.0.56** (D, la interfaz)
> y **v0.0.57** (E, los casos 030 a 033 y el cierre). Lo que sigue a la revisión es el borrador de
> alcance; donde no coincida, mandan las decisiones.
>
> **Desde la spec 012 (D5, 2026-12-07)**: la instalación y la retirada de los objetos de esta spec
> son suyas, con el convenio de `docs/motor/fases.md` («Instalación y retirada de soportes»):
> fase de instalación y, si la admite, de retirada, editables sin borrar el objeto; retirarlo
> devuelve su fuerza como una excavación; qué pasa si su región se excava, aquí (D7). La relajación
> de la 012 retiene la fuerza de excavación (D1), no reparte la tensión de campo.

## Revisión del 2026-12-08

### Lo que hay hoy en el código (v0.0.52)

- **El motor ya suma grupos estructurales al solver sin tocar `rust/`** (013 y 014): las vigas y los
  bulones son un grupo (`solver._Structures`) con su patrón, su actualización desde el estado del
  inicio del escalón, su rigidez elástica, sus estados de fase a fase y la caída frágil con marca y
  repetición del escalón (008, D5 bis; 014, D4). **Una junta es un grupo más**, sin grados propios:
  une los grados de los nudos de sus dos caras.
- **Las fases ya hacen lo que pide un objeto que entra y sale** (012; 014, D8): lo que entra empieza
  con su estado de entrada, lo que sale deja su fuerza como carga, y las piezas se comprueban una a
  una (los bulones unen los nudos de sus elementos).
- **La malla no tiene juntas**: la spec 003 las dejó fuera. El mallador recibe un grafo con los
  segmentos de los anillos de las regiones (`mesh/pslg.py`), el núcleo los conserva y devuelve la
  cadena de nudos de cada uno, y `mesher.boundary_map` da, por tramo, los dos (elemento, lado) de
  un contacto. **Falta todo lo de la junta**: un segmento que no limita regiones (puede acabar dentro
  de una), las semillas de las regiones que una junta parte en dos, y los nudos duplicados.
- **El modelo no tiene juntas**: sus contornos (`Boundary`) son de cuatro clases y `regions.build`
  rechaza un lado suelto; `cuts.cut` ya pone un vértice donde un contorno cruza a otro, que es lo que
  pide «la junta se interseca sola con los contornos» (D07). El archivo va por la versión 9.
- **El SSR** reduce materiales con `reduction.reduced` (c/F, arctan(tan φ/F), ψ igual, σt/máx(F, 1),
  la residual igual; 009, D5, D6, D10); los bulones y las vigas entran sin reducir.

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- **El núcleo no tiene la mecánica**: `WEAK_LAYER` es una polilínea de equilibrio límite que nunca
  se interseca ni parte la malla; `BartonBandis` y `Hyperbolic` (`materials/builtin_models.py`) son
  envolventes de resistencia sin rigidez ni dilatancia, la primera con un tope de 75° por defecto
  (Barton y Choubey proponen 70°) y la segunda sin fuente citada. `statistics/` tiene variables
  escalares y no distribuciones de orientación (Fisher) ni procesos de Poisson en el plano.
  `refine.quality_triangulation` devuelve la cadena de nudos de cada segmento (lo que permite
  duplicarlos) y rechaza los segmentos que se cruzan (las juntas se parten antes, D3).
- **No se le pide nada**: la junta, su ley y la duplicación de nudos son de elementos finitos y de
  este programa. Si más adelante Slip2D quisiera la ley de Barton-Bandis con su tope de 70°, sería una
  petición a OGR-Core con este código como evidencia (anotado para la propietaria).
- **OGR Slip2D**: capas débiles de equilibrio límite (`weak_layers.py`, herramienta de dibujo); nada
  que reutilizar para la junta con rigidez.

### Las fuentes, leídas y comprobadas

Nuevas en `Bibliografia/08_Juntas_e_interfaces/` (2026-12-08; el índice, en su `00_LEEME.md`):

| Fuente | Dónde | Qué da |
|---|---|---|
| **Vignollet, May y de Borst (2015)**, IJNME 102, 1733–1749 | Versión aceptada, §2 | **El elemento de espesor nulo**: el salto [[u]] = u⁺ − u⁻ = M uₑ (ecs. 14–15), la tracción en ejes locales tˡ = Dᵢ[[u]] (6)–(8), las fuerzas ∫MᵀRᵀt dΓ (16) y la rigidez ∫MᵀRᵀDᵢRM dΓ (17); **Gauss frente a Newton-Cotes** en el cuadrático (18)–(19): con Newton-Cotes cada par de nudos queda desacoplado y desaparecen las oscilaciones de la tracción con rigidez alta |
| **Schellekens y de Borst (1993)**, IJNME 36, 43–66 | Copia de la TU Eindhoven, págs. 43–51 | El elemento integrado numéricamente o concentrado en los nudos (§2); con Gauss y rigidez alta, la tracción oscila; con Newton-Cotes o Lobatto, no (resumen). Es la fuente de la regla de D2 |
| **Lourenço (1996)**, tesis, TU Delft | §4.2, págs. 48–59 (PDF + 11) | **La ley**: corte a tracción f₁ = σ − σ̄₁ con flujo asociado (4.3), su retorno (4.6) y su tangente (4.9); **Coulomb** f₂ = \|τ\| + σ tan φ − σ̄₂ (4.10) con potencial no asociado g₂ = \|τ\| + σ tan ψ − c (4.13), su retorno (4.15), la derivada (4.16) y **la tangente consistente (4.18)**; **la esquina tracción-corte** (4.33)–(4.34). Con tracción positiva, como el motor. Sin ablandamiento (σ̄ constantes, h = 0), es la ley perfectamente plástica de D3 |
| **Barton y Choubey (1977)**, Rock Mech. 10, 1–54 | Original escaneado, pág. 4 | **(2) τ = σn tan[JRC log₁₀(JCS/σn) + φb]**; «arctan τ/σn = 70° is the suggested maximum allowable shear strength for design purposes»; φr en lugar de φb para juntas meteorizadas |
| **Jaeger, Cook y Zimmerman (2007)** | §3.5, PDF 86–88; §12.3, PDF 382–387; §8.5 | **El plano de debilidad** (Jaeger 1960): (3.28) σ₁ − σ₂ = 2(S₀ + µσ₂)/[(1 − µ cot β) sin 2β], β entre la normal al plano y σ₁, compresión positiva (STR-06 y STR-27). **La junta en serie con la roca**: (12.15) dL = −(L/Er)dσ − (1/κn)dσ y (12.16) (STR-26); el macizo con familias de juntas paralelas, (12.86) 1/Ex = 1/Er + 1/(S κn) (la identidad de las redes, D10). Kirsch (8.104)–(8.106) para STR-28. La hipérbola de cierre de Bandis et al. (1983), (12.18)–(12.20): por si se pide la rigidez normal no lineal (fuera, D1) |
| Hoek y Brown (1980), (57) | PDF 81 | La misma resistencia del plano de debilidad con β entre σ₁ y el plano: comprobación de la (3.28) |
| Hoek (2023), cap. 4 | PDF 78–90 | Barton y Choubey con φr y sus límites (no vale con σn = 0, tope de 70°, σn ≤ JCS). Secundaria |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Goodman, Taylor y Brekke (1968)
(el elemento sale de Vignollet et al., que cita la misma idea); Bandis, Lumsden y Barton (1983)
(sus ecuaciones, en JCZ §12.3); Deb y Das (2009, 2010) (las de STR-26 y STR-27 son las de JCZ);
Esterhuizen, Filz y Duncan (2001) (el hiperbólico, fuera); Chen (STR-24, fuera); Dight (1982)
(bulón-junta, fuera); Baecher et al. (1978), Dershowitz (1985) y Veneziano (redes estadísticas,
fuera); Crouch y Starfield (la «deformación inicial» de la referencia, D5).

### Las fichas releídas

- **VER-STR-28** (`P09`): la junta radial a 32° con kn = ks = 100 GPa/m en roca de E = 5000 MPa,
  a = 4 m. **La junta no es rígida**: su flexibilidad frente a la de la roca, E/(kn a) = 1.25 %, se
  ve en σn junto a la pared (P09 midió de −0.6 % a −2 % en la referencia). La ficha se contradice
  sobre si compara las tensiones de la junta o las del terreno: aquí, **las de la junta** (D16). El
  dominio de la ficha (122 m, rodillos) está a 15a: aquí, más lejos (D16).
- **VER-STR-06**: la columna de 5 × 10 m con una junta; la tabla 6.2 es la (3.28) de JCZ con σ₂ = 0 y
  la rotura de la roca, 2c cos φ/(1 − sin φ) = 8.578 kPa; comprobado a 30°, 45° y 50°. Con T3 y
  Mohr-Coulomb (rechazado, 002 D6): el caso fija su T6 (regla 9).
- **VER-STR-26** y **VER-STR-27**: la junta en serie (JCZ 12.15) y el plano de debilidad con σ₃
  (JCZ 3.28); valores de control recalculados: 0.21 mm y 1.64 mm; 148.3 y 192.5 MPa a 45°.
- **VER-JNT-23** (`P19`): el ensayo de corte de la ficha gira (σn de −6.4 a −0.4 MPa); aquí, uno de
  tensiones uniformes (D16). Su residual es igual al pico: no mueve nada (regla 7), y la residual se
  prueba aparte. Sus valores de control, recalculados con la ley de Lourenço: cierre 0.3 mm,
  τ = 1.742 MPa desde 0.174 mm, δn a 1 mm de −0.154, +0.001 y +0.177 mm con ψ = 10°, 20° y 30°.
- **VER-JNT-22** (hiperbólico, experimental) y **VER-STR-24** (Chen): fuera (D1, D16).
- **D07** y **M20**: cuatro criterios; Kn 100 000 y Ks 10 000 MPa/m por defecto (P21 los vio en
  kPa/m con el modelo en kPa: el número por defecto no sigue a las unidades); extremos cerrados por
  defecto («abierto» donde la junta llega a una superficie libre o a otra junta); instalación sin
  retirada, y la junta se quita sola si se excava un lado; «deslizamiento desde la fase»; la
  «deformación inicial» marcada por defecto; el factor 0.01 de la junta abierta (un ajuste del
  proyecto); *Apply SSR* desmarcado; en axisimetría, deshabilitada; la tabla con
  1.79769e+308 en lo excavado.

### Decisiones

VMB es Vignollet, May y de Borst (2015); L96, Lourenço (1996); BC77, Barton y Choubey (1977); JCZ,
Jaeger, Cook y Zimmerman (2007).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Dudas 6, 8 y 10; RF-4, RF-9, RF-10: el alcance | (Elegido por la propietaria.) **Entran** el elemento junta con T3 y T6, las leyes **elástica, Mohr-Coulomb** (corte a tracción, pico y residual, dilatancia ψ constante) **y Barton-Bandis** (BC77, ec. 2), las fases, el SSR y **las redes deterministas de juntas paralelas** (D10). **Fuera**: el hiperbólico (Esterhuizen et al. 2001, sin conseguir; JNT-22 es experimental), la dilatancia con límite o direccional (sin fuente: ni la ficha de JNT-23 la da), la rigidez normal no lineal de Bandis (duda 10: solo resistencia), las redes estadísticas (Baecher, Veneziano, Voronoi: sin fuentes, a una spec propia) y el bulón-junta (Dight 1982 sin conseguir, sin caso, transcripción dudosa: aplazado) | Lo que tiene fuente leída y caso que lo valide |
| D2 | Duda 2, RF-2: el elemento | **Espesor nulo** entre dos filas de nudos duplicados (VMB §2): [[u]] = u⁺ − u⁻ interpolado con las funciones del lado (lineales con T3, 2 + 2 nudos; cuadráticas con T6, 3 + 3), en ejes de la junta (s de su primer vértice al último, n = s girado 90° a la izquierda; la cara ⁺ es la de la izquierda), tˡ = (σn, τ) = D[[u]]ˡ, fuerzas ±∫Nᵀ Rᵀ tˡ ds y rigidez ∫MᵀRᵀDRM ds (VMB 16–17). **Integración de Newton-Cotes en los nudos** (elegido por la propietaria): pesos L/2 · (1, 1) con 2 + 2 nudos y L/2 · (1/3, 4/3, 1/3) con 3 + 3 (VMB 19; Schellekens y de Borst 1993); cada par de nudos es un punto de la ley, desacoplado de los demás. **Solo en deformación plana** (la axisimetría, rechazada: sin caso; como la referencia) | La regla sin oscilaciones con la rigidez alta que piden STR-28 y una junta casi cerrada; el resultado dice la regla (regla 12) |
| D3 | Duda 3, RF-1: los nudos duplicados | **En el mallador de este programa** (`mesh/`), no en el núcleo: la junta entra como segmentos forzados (el núcleo los conserva) y, después de mallar, cada nudo de una junta se **parte por sectores**: los elementos que lo rodean se agrupan cruzando los lados que no son de junta, y cada grupo lleva su copia del nudo (los nudos intermedios del T6 de un lado de junta, siempre dos). Así una junta que acaba dentro de un material tiene su punta cerrada (un sector), una que llega a un contorno libre o a otra junta se abre, y un cruce en X da cuatro copias. **Extremo cerrado** (por defecto, como la referencia): en ese extremo se unen los dos sectores de sus dos caras; **abierto**, solo donde parte algo (un extremo abierto dentro de un material es un error: no haría nada, regla 7). Las juntas se cortan entre sí y con los contornos antes (`cuts`, como los contornos); una junta sobre un contorno de material lo comparte; sobre el contorno exterior, error. Las semillas de las regiones que una junta parte, a los dos lados de cada tramo | Lo que pide la geometría sin datos nuevos; el mismo algoritmo para T, X, puntas y contornos |
| D4 | Duda 4, RF-6: la junta en tracción | (Elegido por la propietaria.) **Abierta, sin tracción**: el corte a tracción es perfectamente plástico (L96 4.3 y 4.6 con σ̄₁ = σt fija) y su tangente pierde la rigidez normal (L96 4.9 con h₁ = 0); **sin factor de rigidez**. Una junta abierta de lado a lado deja una pieza suelta o una tangente singular, que se dicen. El corte a tracción por defecto, **0** (como la referencia); Barton-Bandis, siempre 0 | La ley de su fuente, sin un número inventado que cambie el resultado |
| D5 | Duda 5, RF-8: el estado con que entra | **La junta entra en equilibrio**: su tracción inicial en cada par de nudos es la media de σ·n de los dos elementos que la tocan, con el campo de tensiones de cada uno (constante en el T3; lineal por sus tres puntos en el T6) en ese punto; su salto, cero. En la primera fase, con el estado inicial: una junta sin excavación ni cargas no mueve nada. **Sin la «deformación inicial» de la referencia** (que la cierra con la tensión inicial; su fuente, Crouch y Starfield, sin conseguir). Lo que el reparto en los nudos no equilibra de un campo no constante es carga de la fase (se mide, regla 6) | La junta preexistente en un macizo ya cargado; la otra opción mueve el resultado de la primera fase sin fuente |
| D6 | RF-3, RF-4, RF-5: las leyes | Por par de nudos, desde el estado del inicio del escalón con su incremento (como los puntos de los triángulos), tracción positiva. **Elástica**: kn, ks. **Mohr-Coulomb** (L96 con h = 0): corte a tracción σ − σt ≤ 0 (asociado); Coulomb \|τ\| + σ tan φ − c ≤ 0 con potencial \|τ\| + σ tan ψ; la esquina; tangentes consistentes (4.9), (4.18), cero en la esquina. Límites: c ≥ 0, 0 ≤ ψ ≤ φ < 90°, 0 ≤ σt ≤ c/tan φ. **Barton-Bandis** (BC77 ec. 2 con φr): \|τ\| ≤ σ'n tan[mín(φr + JRC log₁₀(JCS/σ'n), φmáx)] con σ'n = −σ, **φmáx = 70° por defecto** (BC77, pág. 4; va con el resultado), φr por encima de σ'n = JCS (Hoek 2023), sin tracción; el mismo potencial con ψ; retorno por Newton en Δλ (la dirección de retorno es fija, así que la tangente consistente es la continua en el punto final) | Las fórmulas de sus fuentes, sin nada añadido |
| D7 | RF-6, RF-8: residual, fases y regiones | **Residual frágil** (como la 008, D5 bis, y la 014, D4): el par que llega a su pico, por corte o por tracción, se **marca** al converger el escalón y el escalón se repite con la residual (c_r, φ_r, σt_r; en Barton-Bandis, JRC = 0, τ = σ'n tan φr); sin residual, perfectamente plástica. **Fase de instalación** (la primera por defecto) **y «desliza desde la fase»** (antes, elástica; como la referencia), sin retirada. **Antes de instalarse, sus dos caras son un nudo** (las copias comparten grados). **Un elemento junta sale si sale el elemento de cualquiera de sus caras** (D07: la referencia la quita) y deja su fuerza como carga; vuelve, con D5, si vuelven los dos. **Con agua en la fase, error** (la presión dentro de la junta es de la fase 4) | El convenio de la 012; la marca y la repetición, ya probadas; una junta con agua sin su presión daría un desequilibrio sin física |
| D8 | RF-3: los resultados | Por fase, por junta y por par de nudos: **σn, τ, los saltos δn y δs** (totales desde su instalación), el deslizamiento plástico, el estado (**elástico, desliza, abierta**) y la marca; lo que no existe en la fase (excavado, sin instalar), **sin dato** (`None`), nunca 1.79769e+308. Tracción positiva y δn positivo al abrirse en el motor; en la interpretación, **σn con compresión positiva** (en `model/conventions.py`, el único sitio). En el `.h5`, grupos opcionales; una consulta (`joint_values`); el informe; en la interpretación, **la tabla y el gráfico a lo largo de la junta** (σn, τ, δn, δs frente a la distancia, por fase; se adelantan de la 016, como en la 013 y la 014) y el dibujo de los pares que deslizan o están abiertos | Lo que pide H2 y lo que da la referencia (D07 §3) |
| D9 | El modelo y el archivo | **Propiedades de junta** (tabla: nombre, color, criterio, kn y ks, c, φ, ψ, σt y la residual; JRC, JCS, φr, φmáx; si el SSR la reduce) con los valores por defecto de la referencia (kn = 10⁸ y ks = 10⁷ kPa/m, φ = 35°, JRC 9, JCS 90 MPa, φr 28°), que van con el resultado (regla 12). **Juntas**: una polilínea abierta (un contorno de clase `joint`, que se corta con los demás como ellos), su propiedad, sus dos extremos, su fase de instalación y la de «desliza desde», su nombre y la red de la que sale. **Versión 10** del archivo, que lee la 9. La malla guardada lleva sus elementos junta y las copias de cada nudo | Como los bulones; la junta es geometría (parte la malla) y la huella de la malla la incluye |
| D10 | Duda 6, RF-9, H3: las redes | (Elegido por la propietaria: las deterministas.) **Familias de juntas paralelas** dentro de un contorno cerrado: ángulo, separación normal, un punto por el que pasa una, y longitud **infinita** (recortada al contorno) o **finita** con su puente entre juntas de una misma línea y el desfase entre líneas (fracción de longitud + puente). Sin azar: «misma red» por construcción (H3). Las juntas generadas son juntas normales con el id de su red; la red se puede **editar** (se regeneran) y **desagrupar**. **Identidad**: un bloque con una familia paralela en compresión da el módulo de JCZ (12.86) | Lo que no necesita fuente; las estadísticas esperan las suyas |
| D11 | Duda 7, RF-11: el SSR | (Elegido por la propietaria.) **Se reducen por defecto**, con su casilla por propiedad: las reglas de los materiales (`reduction.reduced`: c/F, arctan(tan φ/F), ψ igual, σt/máx(F, 1), la residual igual); Barton-Bandis, **tan φ total/F** en cada σn (la regla de Griffiths y Lane aplicada a la resistencia de pico: JRC y φr se reducen juntos, sin fuente propia, dicho con el resultado). El resultado lista las propiedades reducidas | Como los materiales (009, D11); el defecto de la referencia cambiaba el factor sin decirlo (P21) |
| D12 | Casos límite | Juntas en T y en X, puntas cerradas, extremos en contornos libres: D3. Junta en una excavación: D7. Junta muy corta o casi paralela a otro segmento: las avisa el mallador (spec 003). Rigidez nula: válida (σt y la resistencia, no); una junta de rigidez nula de lado a lado, una pieza suelta. Junta que entra en una excavación por su punta: la parte de dentro se excava con ella | Lo que ya dicen 003 y 012 |
| D13 | RF-12: Python y Rust | **No se toca `rust/`**: las juntas las calcula la referencia en Python para las dos variantes, como vigas y bulones (013 y 014, D11); Rust = referencia en las identidades | Los pares de una junta son pocos al lado de los puntos de los triángulos; la 011 medirá si una red grande lo pide |
| D14 | Axisimetría | **Fuera**: el motor y el modelo rechazan juntas en axisimetría | Sin caso; la referencia tampoco |
| D15 | Unidades y signos | kn y ks en **kPa/m** (fuerza por área y por desplazamiento); c, σt, JCS en kPa; ángulos en grados en el modelo y radianes en el motor. τ positiva cuando la cara ⁺ desliza hacia +s respecto a la ⁻ | Lo de los demás objetos |
| D16 | Validación | **Caso 030, STR-28** (validación, Kirsch): un cuarto de corona con una junta radial a 32° (con los rodillos de los ejes, las cuatro simétricas), contorno fijo lejano, σv = 8 y σh = 4 MPa, E = 5000 MPa, ν = 0.3, a = 4 m; **las tracciones de la junta** frente a Kirsch proyectado, con **dos rigideces**: la de la ficha (100 GPa/m), con la tolerancia que da su flexibilidad estimada antes de medir, y una casi rígida (10⁸ MPa/m), con la de la malla: la junta muy rígida es el medio continuo (identidad de la spec) y no oscila (D2). **Caso 031, STR-06 y STR-27** (validación, JCZ 3.28): la columna con una junta a varias inclinaciones, a compresión uniaxial (y con σ₃ de STR-27), con desplazamiento impuesto: la meseta de la reacción frente a la resistencia del plano de debilidad o de la roca. **Caso 032, JNT-23** (identidad de la ley, RF-7): un corte directo de **tensiones uniformes** (el bloque superior con ux impuesto en todos sus nudos y la presión arriba) con las cuatro fases de la ficha y ψ = 0, 10, 20 y 30°, frente a la ley en forma cerrada (L96); una serie con residual (que la ficha no prueba) y otra de Barton-Bandis (BC77). **Caso 033, STR-26** (validación, JCZ 12.15): columnas con una y dos juntas horizontales, u(y) = P y (1 − ν²)/E + Σ P/kn (deformación plana). Las tolerancias, escritas antes de medir (T0b); las mallas, por sus estudios (regla 9). **Identidades** (en la suite): el parche (σn y τ uniformes exactos, T3 y T6); el sólido rígido a través de la junta sin fuerzas; la junta muy rígida igual al continuo; ks = 0, caras lisas; la junta que entra sin mover nada (D5); la red frente a JCZ 12.86; Rust = referencia. **Regla 7**: kn, ks, c, φ, ψ, σt, la residual, JRC, JCS, φr, φmáx, los extremos, la instalación, «desliza desde» y la casilla del SSR mueven el número. **STR-24** (Chen) y **JNT-22**, fuera | Cada ley contra su fuente en un ensayo uniforme (RF-7); los casos de la fase con su solución |
| D17 | Partes y versiones | **Cinco partes, todas en `main`** (no tocan `rust/`): **A, v0.0.53**, el motor (elemento, leyes, fases, resultados, SSR) con sus identidades; **B, v0.0.54**, la malla con juntas (los segmentos, las semillas, los sectores, los extremos); **C, v0.0.55**, el modelo, el archivo, la traducción, las redes, las operaciones, el `.h5`, la consulta y el informe; **D, v0.0.56**, la interfaz (propiedades, dibujar y editar juntas, redes, tabla, gráfico y dibujo); **E, v0.0.57**, los casos 030 a 033, `docs/motor/juntas.md` y el cierre | Como en la 013 y la 014, con la malla aparte: es lo nuevo de esta spec |

### Consecuencias en el resto del proyecto

- **Spec nueva (sin número aún)**: las redes estadísticas (Baecher, Veneziano, Voronoi), con sus
  fuentes por conseguir y `ogr_core.statistics` (que necesitaría distribuciones de orientación: una
  petición al núcleo, si se abre).
- **Bulón-junta (Dight 1982)**: aplazado; se apoyará en los cruces de `model/bolts.path` y en las
  copias de los nudos de esta spec.
- **Spec 016**: la interfaz estructural (revestimiento + junta) usará este elemento; los gráficos de
  juntas llegan aquí (D8).
- **Fase 4**: la presión del agua en la junta (D7 la rechaza hasta entonces).
- **Spec 020**: los casos de SSR con juntas (VER-JNT-01 a -21), con las redes estadísticas.
- `plan_de_desarrollo.md`, «Spec 015»: el alcance de D1 y las cinco partes.
- Fichas VER-STR-06, -26, -27 y -28 y VER-JNT-23, en su «Seguimiento» al cerrar; S06, duda 12
  (dilatancia en juntas), resuelta con D1 y D6.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-08: lo encontrado, en «Revisión del 2026-12-08».)*

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - Aquí: la spec 003 dejó fuera las juntas con nudos duplicados; `ogr_fem2d/mesh/pslg.py`
        (segmentos forzados: una junta lo es antes de duplicar sus nudos) y `docs/malla/entrada.md`
        (`Mesh.boundaries`). La entrada del motor no tiene elementos de interfaz.
      - Núcleo: `geometry/boundary_type.py`, `WEAK_LAYER` (polilínea con resistencia propia, que
        en equilibrio límite no es geometría: aquí la junta sí lo es, se interseca y parte la
        malla); `materials/builtin_models.py` (envolventes `Hyperbolic` y de Barton-Bandis como
        resistencia en función de la tensión normal: sirven como envolvente, no como ley con
        rigidez); `statistics/` (variables aleatorias y distribuciones, para las redes, con
        semilla); `support/support.py`, `intersections_with_polyline` (cruce bulón-junta).
      - Lo observado: `dialogos/D07` (extremos, cuatro criterios y sus valores por defecto,
        presión interna, deslizamiento desde una fase, redes, *Apply SSR*, tabla de resultados),
        `reproducciones/P09` (STR-28), `P19` (JNT-23, sin dilatancia) y `P21` (redes y SSR);
        teoría en `C_teoria/T04`, `T02` §2 (bulón-junta) y `T07a` §9 (criterios de juntas).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 003 (malla con segmentos forzados), `004-modelo-y-proyecto` (el contorno de junta: su duda
  9), 007 y 008 (no linealidad y Mohr-Coulomb de la roca, que STR-06 necesita), 012 (instalación y
  deslizamiento por fase), 014 (para la interacción bulón-junta), 009 (para el SSR con juntas).

## Contexto y objetivo

Una junta es una discontinuidad: dos caras que se separan, se cierran y deslizan según su rigidez y
su resistencia. En elementos finitos convencionales es un elemento de espesor nulo entre dos filas
de nudos duplicados (Goodman et al. 1968, por comprobar). Ningún manual de teoría lo formula
(`C_teoria/T00`, §3.1): hay que ir a la literatura. Esta spec añade el elemento junta, sus
criterios de resistencia con dilatancia, las redes de juntas y la interacción con los bulones, y lo
valida con STR-28 y STR-06, los dos casos de la fase. Juntas es el área con más casos (27, más los
16 de XFEM que usan la misma ley), casi todos con SSR.

## Usuarios / actores

- **El ingeniero de rocas** (taludes y túneles en macizos con discontinuidades); **el ingeniero de
  suelos**, para interfaces muro-suelo; **el modelo** (004), **el mallador** (003) y **la
  interpretación** (016); **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero dibujar una junta con sus extremos abiertos o cerrados y que corte los
  contornos que cruza, para representar una falla.
- H2: Como ingeniero quiero elegir el criterio de la junta (ninguno, Mohr-Coulomb con residual,
  Barton-Bandis, hiperbólico) con dilatancia, y ver dónde desliza o se abre.
- H3: Como ingeniero quiero generar una red de juntas reproducible (misma semilla, misma red).
- H4: Como ingeniero quiero que un bulón que cruza una junta que desliza la resista.

## Requisitos funcionales (EARS)

**Elemento y malla**

- RF-1: EL SISTEMA malla cada junta como un segmento forzado y duplica sus nudos, con extremos
  abiertos o cerrados, y la interseca con los contornos y con otras juntas; SI una junta deja un
  elemento degenerado o un ángulo que el mallador no garantiza (spec 003), ENTONCES lo dice.
- RF-2: EL SISTEMA calcula el elemento junta compatible con T3 y con T6, con rigidez normal y
  tangencial, en deformación plana (duda 2 para la axisimetría).
- RF-3: EL SISTEMA da por elemento y fase la tensión normal y tangencial, los desplazamientos
  relativos normal y tangencial y el estado (elástico, deslizando, abierto), con el convenio
  interno (tracción positiva, regla 10); lo que no tiene valor (junta excavada) va como «sin dato»,
  no como un número enorme (la referencia escribe 1.79769e+308, D07).

**Leyes**

- RF-4: EL SISTEMA ofrece los criterios ninguno (elástico), Mohr-Coulomb con tracción, pico y
  residual, Barton-Bandis e hiperbólico, cada uno con su fuente.
- RF-5: EL SISTEMA admite dilatancia en las juntas (S06, duda 12) con el límite y la opción
  direccional que se decidan.
- RF-6: EL SISTEMA trata la junta en tracción como se decida (duda 4); cualquier factor de rigidez
  por defecto va con el resultado (regla 12).
- RF-7: Cada ley se prueba en un ensayo de corte de tensiones uniformes contra su fuente antes de
  usarse en un modelo, que es para la junta lo que la regla 8 es para el punto de Gauss.

**Fases, redes, bulones y SSR**

- RF-8: EL SISTEMA instala cada junta en una fase y permite que deslice desde otra (spec 012); SI
  uno de sus lados se excava, ENTONCES hace lo que se decida en la duda 7 de la 012.
- RF-9: EL SISTEMA genera redes de juntas en una región con los modelos que se decidan (duda 6), con
  semilla guardada en el modelo: misma semilla, misma red.
- RF-10: CUANDO un bulón adherido cruza una junta, EL SISTEMA puede añadir su resistencia de pasador
  (Dight 1982, modificada, por comprobar), opción que lleva su test (regla 7; duda 8).
- RF-11: EL SISTEMA deja que el SSR reduzca o no la resistencia de cada junta, y el resultado dice
  qué se ha reducido (la referencia no las reduce por defecto, P21; spec 009).
- RF-12: EL SISTEMA tiene el elemento y cada ley en la referencia en Python, oráculo de Rust, con su
  identidad (ADR-0001).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-STR-28`, junta que corta un túnel | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4; Deb y Das (2010) | σn, τ y τ/σn a lo largo de la junta. La solución es la del medio continuo: vale si la junta es lo bastante rígida para no perturbarlo, y hay que comprobarlo (regla 1). Las tensiones de la junta y las del terreno a lo largo de su traza, las dos (la ficha se contradice) |
| `VER-STR-06`, columna con una junta, compresión uniaxial | Jaeger y Cook (1979), plano de debilidad; Jaeger, Cook y Zimmerman (2007) lo trata y está en la bibliografía | Resistencia de la columna para cada inclinación; necesita Mohr-Coulomb en la roca (008). La ficha usa T3, y Mohr-Coulomb con T3 está rechazado (spec 002, D6): el caso fija su elemento (regla 9) |
| `VER-STR-26`, columnas con una y dos juntas | Deb y Das (2009) | Desplazamiento a lo largo del eje: la suma de la deformación de la roca y el salto de cada junta |
| `VER-STR-27`, columna con junta, carga triaxial | Deb y Das (2010) | Diferencia de tensiones principales que hace deslizar la junta, por inclinación |
| `VER-JNT-23`, corte directo, Mohr-Coulomb con residual y dilatancia | La de la ley que se adopte; la ficha cita Deb y Das (2010) y Esterhuizen, Filz y Duncan (2001) para otras cosas | Cierre, resistencia y pendiente desplazamiento normal-tangencial; con un ensayo de tensiones uniformes (P19 vio que el de la ficha gira) |
| `VER-JNT-22`, corte directo, hiperbólico con ablandamiento | Esterhuizen, Filz y Duncan (2001), experimental | Curvas tensión tangencial-desplazamiento frente a los ensayos |
| `VER-STR-24`, empuje pasivo sobre un muro | Chen (la ficha da 2007 en el texto y 2008 en la bibliografía) | Carga de colapso con tres adherencias muro-suelo; necesita 007 y 008 |
| Identidades | — | Parcela del elemento junta (σn y τ uniformes exactos); sólido rígido a través de la junta; junta muy rígida, igual al medio continuo; junta sin rigidez tangencial, caras lisas; referencia y Rust idénticas |

Los casos de SSR con juntas (`VER-JNT-01` a `-21`) necesitan además la 009 y casi todos las redes:
los de Goodman y Bray (1976) son **aproximados**, los de Alejano et al. y de Lorig y Varona,
**numérica publicada**, y los que solo tienen otro programa, **comparaciones**. Ninguno cierra la
fase según el plan. `VER-CON-02` (fase 4), `VER-DYN-13` y los `VER-XFM` (fase 7) usan la ley.

## Fuentes por conseguir

- Goodman, Taylor y Brekke (1968), el elemento junta (volumen por comprobar: el catálogo da «14» y
  «R.D.»). La regla de integración del elemento, con fuente.
- Bandis, Lumsden y Barton (1983); Barton y Choubey (1977). Jaeger, Cook y Zimmerman (2007), en la
  bibliografía, trata la rigidez normal y la resistencia de juntas (por comprobar si basta).
- La dilatancia de la junta y su límite: la ficha de JNT-23 la describe, sin fuente propia.
- Esterhuizen, Filz y Duncan (2001); Deb y Das (2009, 2010); Jaeger y Cook (1979); Chen (2007 u
  2008); Goodman y Bray (1976).
- Dight (1982), tesis, y Grasselli (2005), para el bulón-junta (T02 §2 marca una transcripción
  dudosa de la fórmula).
- Baecher, Lanney y Einstein (1978) y Dershowitz (1985) para las redes; la formulación original de
  Veneziano no se cita; la regularización de Voronoi no se describe (T04).

## Requisitos no funcionales

- El motor recibe pares de nudos y la ley de cada elemento junta, sin contornos (regla 11).
- Una red con miles de juntas tiene que mallarse y calcularse en un tiempo razonable (a medir con la
  011). Sin dependencias nuevas.

## Casos límite

- Juntas que se cortan en T y en X; junta que termina dentro de un material; junta sobre un
  contorno de material o sobre el exterior; junta que entra en una excavación.
- Juntas muy cortas o casi paralelas (ángulos de entrada pequeños: spec 003); muchas juntas.
- Rigidez muy alta (condicionamiento) o nula; junta abierta en toda su longitud (bloque suelto:
  modelo sin sujetar, spec 002).
- Inversión del sentido de corte con dilatancia direccional; presión normal que cambia por fase.

## Fuera de alcance

- La presión de agua dentro de la junta (fase 4); XFEM (fase 7).
- Juntas ubicuas o roca diaclasada como ley del material (fase 5): STR-06 es una junta discreta y
  queda aquí (duda 9).
- La interfaz estructural (016) y los gráficos de juntas en la interpretación (016).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1, D2, D4 y D11 elegidas;
      D3, D5–D10 y D12–D17, aprobadas el 2026-12-08)
- [x] Cada ley probada en el ensayo de corte uniforme contra su fuente (RF-7)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo
- [x] STR-28 y STR-06 dentro de la tolerancia fijada antes de medir, con la malla y el estudio de
      convergencia que la justifican (regla 9); los demás de la tabla, según se decida (STR-28: τ de la junta de la ficha en la pared, al 3.44 %, admitido por la
      propietaria como hallazgo; STR-06, por carga)
- [x] Las identidades, en verde y con dientes; referencia y Rust idénticas
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. Dilatancia** (S06, duda 12): la referencia observada no la tiene y
  JNT-23 la pide. ¿Con límite por desplazamiento, opción direccional (dmín, dmáx) y en qué
  criterios? La parte de totales e incrementos ya está fijada (spec 001, D2).
- [NECESITA ACLARACIÓN] **2. Formulación del elemento**: espesor nulo en desplazamientos relativos
  (Goodman et al. 1968) u otra; regla de integración; axisimetría, sí o no.
- [NECESITA ACLARACIÓN] **3. Nudos duplicados**: en el mallador de este programa o pedidos al núcleo;
  qué pasa en un extremo cerrado y en un cruce de juntas.
- [NECESITA ACLARACIÓN] **4. Junta en tracción**: la referencia multiplica la rigidez por 0.01 cuando
  se abre (ajuste del proyecto, P19). ¿Se adopta, con otro valor o sin rigidez?
- [NECESITA ACLARACIÓN] **5. «Deformación inicial de la junta»**, marcada por defecto en la
  referencia (D07): qué hace y si mueve el número.
- [NECESITA ACLARACIÓN] **6. Redes**: cuáles de los seis modelos observados (paralelas deterministas
  y estadísticas, cruzadas, Baecher, Veneziano, Voronoi); medida de intensidad; recorte; aquí o en
  una spec propia.
- [NECESITA ACLARACIÓN] **7. SSR de las juntas**: qué por defecto (spec 009, su duda de juntas).
- [NECESITA ACLARACIÓN] **8. Bulón-junta**: ningún caso del índice lo valida y la fórmula tiene una
  transcripción dudosa. ¿Aquí con un test de la fórmula, o se aplaza hasta tener un caso?
- [NECESITA ACLARACIÓN] **9. STR-06**: el plan lo llama «roca diaclasada», pero la ficha es una sola
  junta discreta (`JUNTA`), no la ley de roca diaclasada de la fase 5. Se propone dejarlo aquí.
- [NECESITA ACLARACIÓN] **10. Barton-Bandis**: solo como resistencia, o también con la rigidez
  normal que depende de la tensión (Bandis et al. 1983).
