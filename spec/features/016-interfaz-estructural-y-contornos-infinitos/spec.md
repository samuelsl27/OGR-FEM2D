# Spec 016 — Interfaz estructural, elementos infinitos y resultados de soporte

> **Cerrada el 2026-12-08 por la propietaria**, que aprobó D2–D4, D6, D8–D11, D13, D14 y D16–D18.
> Hecha el 2026-12-08 (v0.0.58 a v0.0.62). Los casos 034 (STR-01 infinito: u_r a 0.05 %, σθ a
> 0.70 %), 035 (STR-07 infinito: N a 0.38 % adherido y 0.18 % con deslizamiento total) y 036 (STR-31:
> la meseta a +0.5–1 % de Coulomb) y la identidad de STR-21 en la suite; el 037 (SLP-24), por su
> decisión, **una comparación en los círculos A y B** (OGR Slip2D 1.231 y 1.222; Slide2 1.23 y 1.22),
> con el SSR como hallazgo sin medir. Lo encontrado (CHANGELOG_v0.0.58 a v0.0.62): la entrada de la
> junta con una cara de revestimiento (D9 precisada), la junta curva, el nivel de «sin carga» con
> contorno infinito, la escala del fuste solo en el corte (D7, decisión de la propietaria) y, en el
> 037, la cara del relleno más empinada que φ, el relleno sin cohesión en la superficie libre (sin
> rigidez en el vértice) y las juntas del geosintético sin cohesión (tangente singular).

> **Revisada el 2026-12-08.** Las cuatro decisiones de fondo las eligió la propietaria ese mismo día
> entre las opciones propuestas: **los elementos infinitos entran**, mapeados con decaimiento 1/r y
> elásticos (D1); **el pilote entra como interfaz estructural** (D7); **el geosintético entra como
> elemento validado con identidades y con una comparación con OGR Slip2D** (D5, D15); **los
> resultados de soporte, completos**: exportar, más ejes, varios soportes, la evolución por fases y
> los diagramas sobre el modelo (D12). El resto (D2–D4, D6, D8–D11, D13, D14, D16–D18) sale de
> ellas y de las fuentes, y va con este documento para su OK. El cómo, en `plan.md`; las tareas, en
> `tasks.md`. Versiones (D18): **v0.0.58** (A, el motor), **v0.0.59** (B, la malla), **v0.0.60** (C,
> el modelo, el archivo, la traducción, las operaciones y los resultados), **v0.0.61** (D, la
> ventana) y **v0.0.62** (E, los casos 034 a 037 y el cierre). Lo que sigue a la revisión es el
> borrador de alcance; donde no coincida, mandan las decisiones.
>
> **Desde la spec 012 (D5, 2026-12-07)**: la instalación y la retirada de los objetos de esta spec
> son suyas, con el convenio de `docs/motor/fases.md` («Instalación y retirada de soportes»):
> fase de instalación y, si la admite, de retirada, editables sin borrar el objeto; retirarlo
> devuelve su fuerza como una excavación; qué pasa si su región se excava, aquí (D9).

## Revisión del 2026-12-08

### Lo que hay hoy en el código (v0.0.57)

- **El motor suma grupos estructurales sin tocar `rust/`** (013 a 015): vigas, bulones y juntas
  son grupos de `solver._Structures`, en Python para las dos variantes; Rust solo factoriza el
  patrón que recibe. Un elemento lineal más (el infinito) o una barra de un eje (el geosintético,
  la punta del pilote) caben igual.
- **La junta (015)** une los nudos de sus dos caras (`em.Joint`: `minus`, `plus`, `elements`); está
  activa si está instalada **y** están activos los elementos de sus dos caras, entra en equilibrio
  con la media de σ·n de esos dos elementos (D5 de la 015) y, sin instalar, ata sus copias. Todo eso
  supone que cada cara es un triángulo: **una cara que es un revestimiento no cabe aún**.
- **El revestimiento (013)** comparte los nudos de la malla de su tramo (`model/liners.span_nodes`,
  los nudos originales; un revestimiento que cruza el extremo de una junta se ata a una cara,
  CHANGELOG_v0.0.57). Euler-Bernoulli o Timoshenko con capas elastoplásticas; **no hay barra solo a
  tracción ni sección sin flexión**. Un revestimiento va sobre el tramo de un contorno que es
  geometría de regiones; **una línea suelta dentro de una región solo la admite la junta** (clase
  `joint`, que parte la malla y no las regiones; abierta).
- **El contorno exterior** se sujeta con `Model.default_restraint` (`x`, `y`, `xy`, `free`) y con
  las condiciones por tramo y por fase (`model/conditions.py`); **no hay contorno infinito**. La
  tensión de campo y el peso entran por los preprocesadores; la excavación es el desequilibrio de lo
  que queda (`engine/analysis.excavation_force`).
- **Los resultados de soporte** (013–015): el motor da por fase `BeamForces`, `BoltForces` y
  `joint_values`; el `.h5` los guarda (NaN lo que no está); `results/liners.py`, `bolts.py` y
  `joints.py` dan las filas con el convenio de signos en un sitio (`model/conventions.py`); tres
  consultas (`liner_forces`, `bolt_forces`, `joint_values`); el informe da sus extremos; la
  interpretación, **una tabla y un gráfico frente a la distancia** por soporte y fase (el de los
  bulones con sus capacidades). **Falta**: exportarlos (el CSV de `results/table.py` es solo de las
  consultas de campo, con la celda vacía y el motivo donde no hay dato), las juntas frente a x o y,
  una magnitud frente a otra, varios soportes en un gráfico, la evolución por fases y los diagramas
  sobre el modelo. Un soporte que no está en la fase **se omite** de las filas.
- **El archivo** va por la versión 10; las operaciones, con `@OPERATIONS.operation` y su paso de
  deshacer; el servidor MCP las expone todas.

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- El núcleo tiene `support/` con `PileMicropile` y `Geosynthetic` **de equilibrio límite** (una
  fuerza en la superficie de rotura, sin rigidez) y `result_rows` de rebanadas y caras. **No se le
  pide nada**: los elementos, la malla y las filas de soporte son de elementos finitos y de este
  programa.
- **OGR Slip2D** calcula taludes con geosintéticos por equilibrio límite (`Geosynthetic`: tracción y
  arrancamiento): es el otro lado de la comparación del caso 037 (D15), por su servidor MCP o su
  archivo, sin tocar su código.

### Las fuentes, leídas y comprobadas

| Fuente | Dónde | Qué da |
|---|---|---|
| **Zienkiewicz y Taylor (2000)**, vol. 1, §9.13 | Págs. 229–235 (PDF 245–251), leídas sobre la página | **El elemento infinito mapeado**: el decaimiento C₁/r + C₂/r² + … (9.50); la transformación de una línea C–P–Q (9.51a, b), con ξ = −1 en P (punto medio de C y Q), ξ = 0 en Q y ξ = 1 en el infinito; r desde el **polo** C (9.53); ξ = 1 − (x_Q − x_C)/r (9.55): **u lineal en ξ es el término 1/r**, cuadrática el 1/r²; el elemento en dos dimensiones, el producto con la función «estándar» en η, lineal (Fig. 9.18, ec. 9.57) o cuadrática (Fig. 9.19); «only the transformation jacobian matrix differs from standard forms»; el polo, «arbitrarily for each radial line … taking account of the knowledge of the physical solution expected». **Erratas** de (9.57): falta el «+» del primer corchete y el coeficiente de x_Q1 es (1 + ξ/(1 − ξ)) (manda 9.56). **El aviso (pág. 233)**: en elasticidad plana, una carga no autoequilibrada da desplazamientos infinitos en todas partes, y el cálculo no lo verá |
| **Schwartz y Einstein (1980)**, vol. 1 | §2.4, ecs. (2.3a–f), págs. 23–24 (PDF 39–40), leídas sobre la página | **El revestimiento con deslizamiento total** («full slip»: T, M y los desplazamientos con a₀* (2.3e) y a₂* (2.3f)), la otra mitad de la solución con que la 013 validó el adherido (2.4a–h): la interfaz estructural con ks = 0 |
| de Souza Neto, Perić y Owen (2008) | §6.2, Box 6.1; §7.2.3, Box 7.1 | La ley uniaxial elastoplástica y su retorno, ya usados por los bulones (014): el geosintético y la punta del pilote |
| Vignollet, May y de Borst (2015); Lourenço (1996) | Los de la 015 | La junta de cada cara de la interfaz, sin cambios |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Bettess (1977, 1992),
Zienkiewicz, Emson y Bettess (1983) y Marques y Owen (1984), los artículos del elemento infinito
(Zienkiewicz y Taylor los resume y basta para el de 1/r); Pande, Beer y Williams (1990), que cita la
referencia; Cernica (1995), del pilote (la resistencia del caso es Coulomb en el fuste y una punta
dada: D7); Borges y Cardoso (2002), con copia bajo petición a sus autores, y Leshchinsky y Han
(2004), de pago, de los geosintéticos (D15); Day y Potts (1994). Ninguna tiene copia abierta
legítima (búsqueda del 2026-12-08).

### Las fichas releídas

- **Elementos infinitos** (índice, «OTRO»): STR-03, -07, -11, -21 y -30. STR-03 y -30 están
  validadas con contorno lejano (casos 011 y 012) y STR-07 y -21 también (025 y 029); STR-11 es una
  comparación con otro programa, sin fuente. Ninguna dice cómo se combinan los infinitos con la
  carga; P20 (reproducción) los usó con tensión de campo y excavación por fases y dio el
  desplazamiento de Kirsch a −0.4 %. El radio exterior de STR-07 es ≈ 12.5 m en la ficha y 17.5 m
  en P03 (contradicción anotada; el caso 035 fija el suyo).
- **Interfaz estructural** (D04 §6, M16): revestimiento con una junta a cada lado (lado positivo y
  negativo, cada uno con su propiedad), los extremos de las juntas, la fase de instalación y «no se
  puede retirar». P22 (SLP-24): la interfaz partió una región y dejó una lámina de 0.1 m que hubo
  que asignar a mano (el porqué de RF-1).
- **Pilote** (STR-31; M16 §7–11, de otra versión del programa de referencia): pilote de 7 m y 1 m
  de diámetro a 15 m fuera del plano; fuste Coulomb (φ 10°, c 0, K = 1) y punta 0.222 MN; carga en
  cabeza; carga última 0.271 MN solo fuste y 0.493 MN con punta.
- **Geosintéticos** (GEOSINT, 12 casos, todos de SSR): **ninguno da la rigidez del refuerzo** (S06,
  duda 13); en P22 el factor pasó de 0.98 a 1.05 al multiplicarla por 10. SLP-24 y SLP-88 son el
  mismo problema y dan factores distintos (1.15/0.95 frente a 1.24/1.21/0.98): contradicción
  anotada. SLP-48 a 55 se comparan con Leshchinsky y Han (2004), que no está.
- **Resultados** (D04 §5, D05 §3, D07 §3): las tablas copiables y los gráficos de los tres
  soportes; la referencia exporta 1.79769e+308 donde no hay dato.
- **Muelles** (D08 §5): solo los pide VER-DYN-08 (dinámico).

### Decisiones

ZT es Zienkiewicz y Taylor (2000), vol. 1; SE80, Schwartz y Einstein (1980); dSN, de Souza Neto et
al. (2008).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 1, RF-4, RF-5: los infinitos | (Elegido por la propietaria.) **Entran**, como **elemento mapeado de ZT §9.13**: en cada lado del contorno exterior marcado, el elemento va del lado al infinito por las rectas que salen del **polo** C; x = C + 2(P(η) − C)/(1 − ξ) (9.56 con x_Q = 2x_P − x_C), con P(η) el lado (lineal con T3, cuadrático con T6); **u = Σ Nₐ(η) (1 − ξ)/2 uₐ**: los grados son los nudos del lado y u decae como 1/r (9.55), cero en el infinito. **Elástico**, con la E y la ν (la parte elástica de la ley) del elemento finito al que toca; la rigidez, por Gauss en el cuadrado de referencia (2 puntos en ξ, 3 en η: exacta con lados rectos, D17). **Solo en deformación plana** | La única fuente leída; el decaimiento que corresponde a una excavación autoequilibrada; sin estado ni ley, un grupo lineal como los de la 013–015 |
| D2 | RF-4: dónde y con qué polo | Una **condición nueva, `infinite`**, por tramo del contorno exterior (y `Model.default_restraint` puede ser `infinite`); un tramo infinito **lo es en todas las fases** (cambiarlo de una a otra, error) y en otro contorno, error. **Un polo por modelo** (`Model.infinite_pole`), por defecto el centroide del contorno exterior; error que nombra el lado si un lado infinito no «ve» el polo por dentro (el polo, en su lado interior, D04: «no convexo»). El resultado dice qué tramos son infinitos y el polo (regla 12) | Lo de la referencia (D04 §1) con lo que pide la transformación; el polo cambia el número y va con él |
| D3 | RF-5: la tensión inicial y las cargas | El dominio infinito **sostiene lo que sostenía el contorno**: en el inicio de la primera fase, la fuerza que los nudos de los lados infinitos recibirían como reacción del contorno fijo (el desequilibrio del estado inicial en esos nudos) queda como una **fuerza constante** del grupo infinito, y su rigidez actúa sobre los desplazamientos desde ahí. Así la tensión de campo y el peso entran en equilibrio y la excavación es la única carga. **El aviso de ZT pág. 233**: cuando la carga de una fase no está autoequilibrada (su resultante, por encima de una fracción de la suma de sus valores absolutos), el resultado lo dice: «con contorno infinito en deformación plana, el desplazamiento de una carga no autoequilibrada depende del tamaño del modelo» | Un estado inicial que no se mueve sin carga (como D5 de la 015); la advertencia de la fuente, junto al resultado (regla 12) |
| D4 | Duda 2, RF-1: la interfaz estructural | **Un revestimiento sobre una línea** (un contorno de clase `joint`, abierta o **cerrada**: el anillo de un túnel) **con una junta a su lado positivo, a su lado negativo, a los dos o a ninguno**, cada una con su propiedad de junta (015). En la malla (parte B), la línea se parte como una junta (D3 de la 015: sectores, extremos abiertos o cerrados): **con una junta**, el revestimiento toma los nudos de la cara sin junta y la junta une esa cara con la otra; **con dos**, el revestimiento tiene nudos propios (una tercera copia, sin triángulos) y cada junta une su cara con ellos; **con ninguna**, un revestimiento adherido sobre una línea suelta (no parte nada). La línea **no parte las regiones**: **no hay láminas** que nadie ha pedido (P22) | Un solo mecanismo para la interfaz, el revestimiento compuesto (CON-02, XFM-16), el geosintético sobre una línea y el pilote |
| D5 | Duda 2, RF-1: el geosintético | (Elegido por la propietaria.) **Una formulación más de revestimiento, `geosynthetic`**: una barra entre cada dos nudos consecutivos, **sin flexión** (sin giros), con su **rigidez axial J** (kN/m por metro de ancho), **solo a tracción** (en compresión se afloja: N = 0 y vuelve a tensarse al recuperar su longitud), **elástica o plástica** con su resistencia a tracción de pico y la residual (frágil, la marca y la repetición de la 008, D5 bis). **J no tiene valor por defecto** (P22: cambia el factor; spec 004, D16). Sobre un contorno o sobre una interfaz (D4) | La referencia (M16 §6); la tracción sola es la definición del refuerzo; la ley, la de dSN con un lado de holgura |
| D6 | La barra de un eje | **Un elemento nuevo del motor, el enlace axial** (`link`): entre dos nudos, por una dirección, con rigidez k, un tope a tracción y otro a compresión (cada uno: ninguno, cero = holgura, o un valor con su residual). La holgura no es plasticidad: N = k máx(0, ε − εp) (εp solo de la fluencia del lado que resiste). Lo usan **el geosintético** (k = J/L, holgura a compresión) y **la punta del pilote** (D7, holgura a tracción) | Un solo elemento, con la ley uniaxial de dSN Box 6.1/7.1, para dos usos |
| D7 | Duda 3, RF-3: el pilote | (Elegido por la propietaria.) **Una interfaz estructural (D4) con junta a los dos lados**, sobre una línea abierta, con: su **sección** (la de un revestimiento, por pilote); su **separación fuera del plano** S y su **perímetro** (πD por defecto con su diámetro); la junta del fuste con sus fuerzas **escaladas por perímetro/(2S)** (las dos caras de la malla son el perímetro de un pilote cada S metros); la sección dividida por S. *Precisado el 2026-12-08 por la propietaria (caso 036)*: la escala, **solo en el corte** (su rigidez y su resistencia); la componente normal, entera (un muro en deformación plana), porque escalada la tensión normal subía ~9 veces. La **punta**: un enlace (D6) a lo largo del pilote entre su último nudo y el del terreno, de rigidez kb·Ab/S y resistencia Qb/S, sin tracción; la **carga en cabeza**, por pilote y por fase (totales, regla 10), dividida por S. La cabeza, en el primer vértice de la línea. Todo lo que divide por S va con el resultado (regla 12) | Lo que da STR-31 sin el pilote embebido de la referencia (que cruza la malla: sin fuente): la resistencia por fuste es la de la junta (Coulomb con la σn del terreno) y la punta, un número dado |
| D8 | RF-2: los resultados de la interfaz y del pilote | Los del **revestimiento** (013) y los de **cada junta** (015), con el nombre de la interfaz y el lado (positivo, negativo); el pilote, además, la fuerza de su punta y la carga en cabeza, **por pilote** (× S) además de por metro. El geosintético, solo N | Lo que pide H3 y la referencia (I04 §2–3) |
| D9 | Fases | La interfaz y el pilote **se instalan en una fase y no se retiran** (D04 §6: «cannot be removed»); antes, todas sus copias son un nudo (como la junta sin instalar, 015 D7) y el revestimiento no está. **Una cara que es revestimiento no cuenta para la actividad de la junta**: la junta de una interfaz está activa si está instalada y el triángulo de su otra cara está activo (así la interfaz de la pared de un túnel sigue cuando se excava el hueco). *Precisado en la T4 (CHANGELOG_v0.0.58, regla 6)*: **entra** con la tracción del triángulo de su otra cara cuando el revestimiento tiene nudos propios (entre dos juntas, que se equilibran sobre él); con la media de los dos (la 015, D5) cuando el triángulo del lado del revestimiento está activo; y **sin tracción** cuando no lo está (el revestimiento frente a una excavación: el contacto empieza descargado; con la tracción del terreno se llevaría de golpe la tensión de campo). La junta admite lados **curvos** (la pared de un túnel: los ejes y el peso en cada nudo, de la tangente; Vignollet et al. 2015, ecs. 16–17). El geosintético sobre un contorno, como un revestimiento (013, D9: instalación y retirada) | El convenio de la 012 y la referencia; la excavación del lado del revestimiento es el uso normal |
| D10 | El SSR | La junta de la interfaz y la del fuste, **como las juntas** (015, D11: se reducen por defecto, con su casilla); el revestimiento, el geosintético, la punta y los infinitos, **sin reducir** (como vigas y bulones, 013 y 014) | Lo de cada objeto en su spec |
| D11 | Duda 6: los muelles | **Fuera** (solo VER-DYN-08, dinámico): sin caso estático, un muelle sería un ajuste sin test que mueva un número validado (regla 7) | La regla 7 |
| D12 | Duda 4, 5, RF-6, RF-7: los resultados de soporte | (Elegido por la propietaria.) Para revestimientos, bulones y juntas (y lo de D8): **exportar** cada tabla a CSV (como las consultas: cabecera con versión, magnitud, unidades, convenio, fase y huella; **la celda vacía y el motivo** donde no hay dato: sin instalar, excavado; nunca 1.79769e+308); en las filas, **el elemento que no está se da con su motivo** en vez de omitirse; los gráficos, **frente a la distancia, x o y**, **una magnitud frente a otra** (N–M de un revestimiento), **varios soportes de una clase a la vez**, y **la evolución por fases** de un punto de un soporte; **los diagramas sobre el modelo** (N, V, M de los revestimientos, N de los bulones, σn y τ de las juntas) en la interpretación, con su escala. Cada cosa, una operación sin Qt; el convenio de signos, en `model/conventions.py` | Lo que pide H3 con lo que ya está (la 013–015 adelantaron las tablas) |
| D13 | El modelo y el archivo | **Interfaces** (línea, propiedad de revestimiento, propiedad de junta del lado positivo y del negativo o ninguna, extremos, fase de instalación, nombre), **pilotes** (línea, sección, junta del fuste, separación, diámetro o perímetro, rigidez y resistencia de punta, área de punta, cargas en cabeza por fase, fase de instalación, nombre), la formulación `geosynthetic` de las propiedades de revestimiento, la condición `infinite` y el polo. Las líneas de interfaz y de pilote son contornos de clase `joint` (cerrados solo en una interfaz). **Versión 11** del archivo, que lee la 10. La malla guardada lleva los nudos propios de los revestimientos de interfaz y las juntas de cada lado | Como los objetos de la 013–015; la línea es geometría (parte la malla) y la huella de la malla la incluye |
| D14 | Casos límite | Interfaz que cruza un contorno de material o una excavación: se corta como una junta (015, D3); con un extremo en el contorno exterior: se abre allí; dos interfaces que se cortan: error (sin caso; la 015 corta juntas, no revestimientos con nudos propios). Infinitos en un contorno rectangular: las esquinas comparten su recta desde el polo; junto a una carga o con peso: D3. Un soporte sin instalar en la fase pedida: sus filas con el motivo (D12). Un pilote cuya línea no tiene su cabeza en el contorno: válido (un pilote enterrado) | Lo que ya dicen 003, 012 y 015 |
| D15 | Validación del geosintético | (Elegido por la propietaria.) **Identidades** en la suite (la barra en tracción uniforme, N = J ε; en compresión, cero; el tope y la residual; con dos juntas de rigidez muy alta, el revestimiento adherido) y **una comparación**: **caso 037, SLP-24** (caso 1 de Borges y Cardoso, H = 7 m) por SSR frente al Spencer de **OGR Slip2D** con el mismo refuerzo (T = 200 kN/m, interfaz φ = 30.96°) y una rigidez J alta, declarada; es una **comparación, no una validación** (la rigidez no la da la ficha; Borges y Cardoso no está). Los demás casos GEOSINT, en su «Seguimiento»: sin rigidez ni fuente, fuera | Lo que se puede afirmar sin un número inventado |
| D16 | Validación | **Caso 034, STR-01 con contorno infinito** (validación, Kirsch, JCZ §8.4): el hueco del caso 005 con el contorno exterior **cerca** (a 3a) e infinito: σθ(a) y ur(a) frente a Kirsch, hidrostático (todo 1/r) y con K = 0.5 (con el término a⁴/r³, que el elemento no representa); el mismo modelo con el contorno fijo, como contraste informativo. **Caso 035, STR-07 con contorno infinito y con deslizamiento** (validación, SE80): el revestimiento del caso 025 con el contorno a **5a** (12.5 m, la ficha) e infinito, N frente a (2.4a); y **la interfaz con ks ≈ 0** (deslizamiento total) frente a (2.3a–f). **Caso 036, STR-31** (validación, Coulomb): el pilote con K = 1 (σh = σv = γz), la meseta de la carga en cabeza frente a Qs = πD K γ tan φ L²/2 = 0.2714 MN (solo fuste) y Qs + Qb = 0.4934 MN. **Caso 037, SLP-24** (comparación, D15). Las tolerancias, escritas antes de medir (T0b); las mallas, por sus estudios (regla 9). **Identidades** (en la suite): el elemento infinito frente a una cuadratura independiente; Lamé con el contorno cerca converge a la solución al refinar; STR-21 (el caso 029) con el contorno a 6 m e infinito frente al de 50 m fijo; la interfaz con juntas muy rígidas = el revestimiento adherido; ks = 0, sin τ; el enlace (D6) en un ensayo uniforme; el pilote sin punta = la suma de las τ del fuste. **Regla 7**: el polo, los tramos infinitos, cada lado de la interfaz, los extremos, la instalación, J, los topes y la residual del geosintético, S, el perímetro, kb, Qb, Ab y la casilla del SSR de las juntas mueven el número | Cada pieza contra su fuente; lo que no tiene fuente, como comparación o identidad |
| D17 | RF-9: Python y Rust | **No se toca `rust/`**: el infinito, el enlace y la interfaz son grupos en Python para las dos variantes (como vigas, bulones y juntas); Rust = referencia en las identidades | Ninguno tiene puntos con ley que integrar en cada iteración |
| D18 | Partes y versiones | **Cinco partes, todas en `main`**: **A, v0.0.58**, el motor (el infinito, el enlace, la junta con una cara de revestimiento, la escala del fuste, D3) con sus identidades; **B, v0.0.59**, la malla (la línea de la interfaz con sus copias, el anillo, los lados infinitos); **C, v0.0.60**, el modelo, el archivo, la traducción, las operaciones, el `.h5`, las consultas, el CSV y el informe; **D, v0.0.61**, la ventana (dibujar interfaces y pilotes, el geosintético, la condición infinita y el polo, los gráficos, la evolución, los diagramas); **E, v0.0.62**, los casos 034 a 037, `docs/motor/` y el cierre | Como la 015 |

### Consecuencias en el resto del proyecto

- **Fase 7 (dinámico)**: los muelles (D11) y los contornos absorbentes.
- **Spec 020**: los casos de SSR con geosintéticos (GEOSINT) si llegan su rigidez y sus fuentes.
- **Fase 4**: la presión del agua en la interfaz.
- `plan_de_desarrollo.md`, «Spec 016»: el alcance de D1–D16 y las cinco partes.
- Fichas VER-STR-01, -07, -21, -31 y VER-SLP-24 en su «Seguimiento» al cerrar; S06, duda 13 (la
  rigidez de SLP-24), con D15.

## Depende de

- Specs 013 (revestimiento), 014 (bulones: la ley uniaxial) y 015 (elemento junta y la línea que
  parte la malla).
- Spec 003 (malla), `004-modelo-y-proyecto` (condiciones del contorno), `005-resultados` (CSV) y
  `006-interfaz-y-calculo`.

## Contexto y objetivo

Tres piezas que cierran la fase. **La interfaz estructural**: un revestimiento con una junta a uno
o a los dos lados, para que el terreno deslice sobre una pantalla, un geosintético o una placa
(D04 §6), y con ella **el pilote** (STR-31) y **el geosintético**. **Los elementos infinitos** en
el contorno exterior, para representar un medio infinito sin alejar el contorno. **Los resultados
de soporte** en la interpretación: exportar, gráficos y diagramas de revestimientos, bulones y
juntas por fase.

## Usuarios / actores

- **El ingeniero** de pantallas, refuerzos y pilotes; **el ingeniero de túneles** que quiere un
  contorno cercano; **quien lee resultados** en la interfaz, la API o el servidor MCP.

## Historias de usuario

- H1: Como ingeniero quiero una pantalla o un geosintético que deslice sobre el terreno según la
  resistencia del contacto.
- H2: Como ingeniero quiero un contorno exterior con elementos infinitos, para un modelo pequeño
  que se comporte como el medio infinito, y saber en el resultado cuál usé.
- H3: Como ingeniero quiero ver y exportar el axil, el cortante y el momento a lo largo de un
  revestimiento, el axil de un bulón y las tensiones de una junta, por fase y entre fases.
- H4: Como ingeniero quiero un pilote cargado en cabeza con su resistencia por fuste y por punta.

## Requisitos funcionales (EARS)

**Interfaz estructural, geosintético y pilote**

- RF-1: EL SISTEMA coloca una interfaz estructural sobre una línea abierta o cerrada, con un
  revestimiento y una junta en el lado positivo, en el negativo, en los dos o en ninguno, con
  extremos abiertos o cerrados, y parte la malla sin partir las regiones (sin láminas, P22) (D4).
- RF-2: EL SISTEMA da los resultados del revestimiento y de cada junta de la interfaz, como en las
  specs 013 y 015, con su lado (D8).
- RF-3: EL SISTEMA ofrece el pilote con la junta del fuste escalada por su perímetro y su
  separación, la resistencia de punta sin tracción y la carga en cabeza por pilote, con la
  separación junto al resultado (regla 12) (D7).
- RF-3 bis: EL SISTEMA ofrece el geosintético, sin flexión y solo a tracción, elástico o plástico,
  sin rigidez por defecto (D5, D6).

**Elementos infinitos**

- RF-4: EL SISTEMA ofrece como condición de cada tramo del contorno exterior la fija y la infinita,
  con su polo; la que se use va con el resultado (regla 12) (D1, D2).
- RF-5: CUANDO hay elementos infinitos, EL SISTEMA los hace compatibles con T3 y con T6, con la
  tensión de campo, el peso y la excavación (D3); SI un lado no ve el polo por dentro, ENTONCES
  error que lo explica; SI la carga de una fase no está autoequilibrada, ENTONCES lo dice junto al
  resultado.

**Resultados de soporte**

- RF-6: EL SISTEMA da gráficos por fase a lo largo de cada revestimiento (axil, cortante, momento;
  también uno frente a otro), bulón (axil, tensión, con su capacidad) y junta (tensiones y
  desplazamientos frente a la distancia, x o y), varios soportes a la vez, la evolución de un punto
  por fases y los diagramas sobre el modelo, con la conversión de signos de la regla 10 en un único
  sitio (D12).
- RF-7: EL SISTEMA exporta esas tablas con el mismo número que se dibuja, y lo que no tiene valor va
  como «sin dato» con su motivo (D12).
- RF-8: Todo texto visible pasa por `tr()` con su traducción (regla 2) y toda acción está en un
  menú (regla 3); cada operación existe también sin Qt, en las operaciones de la 006.

**Motor**

- RF-9: EL SISTEMA tiene la interfaz, el enlace, el pilote y los elementos infinitos en la
  referencia en Python, que usan las dos variantes; Rust = referencia en las identidades (D17).

## Validación numérica

| Caso | Fuente | Qué se compara |
|---|---|---|
| **034**, `VER-STR-01` con contorno infinito | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4 | σθ(a) y ur(a) con el contorno a 3a e infinito, hidrostático y con K = 0.5 (D16) |
| **035**, `VER-STR-07` con contorno infinito y deslizamiento | Schwartz y Einstein (1980), (2.4a) y (2.3a–f) | N con el contorno a 5a e infinito; N y M con la interfaz deslizante |
| **036**, `VER-STR-31`, pilote | Coulomb en el fuste con σh = K γ z; la punta, dada | La meseta de la carga en cabeza: solo fuste y fuste y punta |
| **037**, `VER-SLP-24`, geosintético | **Comparación** con OGR Slip2D (Spencer) | El factor del SSR con el refuerzo de la ficha y una J declarada |
| Identidades | — | Las de D16, en la suite |
| Regla 7 | — | Cada ajuste de D16, con el test que mueve el número |

Fuera, con su porqué en el «Seguimiento» de su ficha: STR-03, -30 (ya validadas con contorno
lejano), STR-11 (comparación con otro programa), los demás GEOSINT (sin rigidez ni fuente),
`VER-CON-02` (fase 4), `VER-XFM-16` (fase 7), `EJ-THM-08` (sin referencia).

## Fuentes por conseguir

- Zienkiewicz, Emson y Bettess (1983) y Bettess y Bettess (1984), «Infinite elements for static
  problems», para el elemento de orden superior en ξ (fuera de esta spec).
- Cernica (1995); Borges y Cardoso (2002) (copia bajo petición a sus autores); Leshchinsky y Han
  (2004).

## Requisitos no funcionales

- Los resultados de soporte van en `modelo.h5` con la huella (ADR-0003) y se leen desde un solo
  sitio para la interfaz, la API y el informe.
- El motor no sabe de gráficos ni de contornos (regla 11). Sin dependencias nuevas.

## Casos límite

- Los de D14.
- Revestimiento o bulón sin fases activas en la fase pedida; junta toda excavada; gráficos de
  varios soportes a la vez; la evolución de un punto que no existe en alguna fase (sin dato).

## Fuera de alcance

- **Muelles** (D11); contornos absorbentes y de campo libre (fase 7); la presión de agua en la
  interfaz (fase 4).
- El elemento infinito de orden superior en ξ (1/r², 1/r³) y en axisimetría.
- El pilote embebido que cruza la malla; la cabeza articulada o semirrígida (la cabeza del pilote es
  la del revestimiento: su extremo, libre o con el giro impedido).
- La interfaz hiperbólica del geosintético (Esterhuizen, Filz y Duncan 2001, sin conseguir).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1, D5, D7, D12 y D15
      elegidas; el resto, aprobado al cerrar, 2026-12-08)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo
- [x] Los casos 034 a 036 dentro de la tolerancia fijada antes de medir, con la malla y el estudio
      de convergencia (regla 9); el 037, medido y anotado como comparación (el 037, por decisión de la
      propietaria, en los círculos A y B; el SSR, hallazgo sin medir)
- [x] Las identidades de D16, en verde y con dientes; referencia y Rust idénticas
- [x] Textos traducidos y acciones en menús; changelog con lo encontrado; fichas con su
      «Seguimiento»

## Dudas abiertas

Todas convertidas en decisiones (arriba). Lo que queda para el OK de la propietaria son D2–D4, D6,
D8–D11, D13, D14, D16–D18.
