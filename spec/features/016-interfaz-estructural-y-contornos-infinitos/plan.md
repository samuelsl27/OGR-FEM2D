# Plan de implementación — Spec 016, interfaz estructural, elementos infinitos y resultados de soporte

> **Spec cerrada el 2026-12-08 por la propietaria.** **Escrito el 2026-12-08** con D1–D18 de `spec.md` (D1, D5, D7, D12 y D15 elegidas por la
> propietaria). Cinco partes (D18), **todas en `main`**: nada de esto toca `rust/` (D17). Si una
> tarea acaba necesitándolo, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.58**: el motor (el elemento infinito, el enlace axial, la junta con una cara de
>   revestimiento y su escala, la reacción del contorno infinito, el aviso) y sus identidades.
> - **B, v0.0.59**: la malla (la línea de la interfaz con sus copias y los nudos propios del
>   revestimiento, el anillo, la punta del pilote).
> - **C, v0.0.60**: el modelo, el archivo (versión 11), la traducción, las operaciones, el `.h5`,
>   las consultas, el CSV de soporte y el informe.
> - **D, v0.0.61**: la ventana (interfaces, pilotes, geosintéticos, el contorno infinito y su polo;
>   los gráficos nuevos, la evolución por fases y los diagramas sobre el modelo).
> - **E, v0.0.62**: los casos 034 a 037, `docs/motor/` y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit propio, con el plan de
   desarrollo al día; los casos 034 (STR-01 infinito), 035 (STR-07 infinito y con deslizamiento),
   036 (STR-31) y 037 (SLP-24, comparación) escritos antes de medir, en otro, con
   `comprobaciones/` (Kirsch y Lamé en un punto; Einstein y Schwartz con deslizamiento; el fuste de
   Coulomb).
1. **Parte A.** Primero, que un modelo sin nada de esto dé los mismos bits (la suite entera). Después
   cada pieza sola contra su fuente o su identidad (el elemento infinito frente a una cuadratura
   independiente; el enlace en un ensayo uniforme; la junta con una cara de revestimiento) y en
   modelos pequeños hechos a mano (Lamé con el contorno cerca; la interfaz con juntas rígidas = el
   adherido; el fuste).
2. **Parte B.** La línea de la interfaz en la malla: se parte como una junta, con el anillo, y se
   le añaden los nudos propios del revestimiento cuando lleva dos juntas.
3. **Parte C.** El modelo guarda lo que el motor y la malla ya saben; la traducción lo lleva; el
   archivo, las operaciones y los resultados lo conservan y lo dicen (regla 12); el CSV de soporte.
4. **Parte D.** La ventana: dibujar y editar interfaces y pilotes, las propiedades nuevas, el
   contorno infinito; los gráficos, la evolución y los diagramas de soporte.
5. **Parte E.** Los casos con su malla, los documentos y el cierre.

## Formulación

ZT es Zienkiewicz y Taylor (2000), vol. 1; SE80, Schwartz y Einstein (1980); dSN, de Souza Neto et
al. (2008). Pequeños desplazamientos. **Tracción positiva** (regla 10). Por metro fuera del plano
(deformación plana).

**El elemento infinito** (D1; ZT §9.13, ecs. 9.51–9.57). Un lado del contorno exterior con sus
nudos P_a (dos con T3; tres con T6, a = 0, 1 y el intermedio) y el polo C. En el cuadrado
(ξ, η) ∈ [−1, 1]², con N_a(η) las funciones del lado (lineales; cuadráticas con el intermedio en
η = 0):

  P(η) = Σ N_a(η) P_a,   x(ξ, η) = C + 2 (P(η) − C) / (1 − ξ)

(9.56 con x_Q = 2x_P − x_C: ξ = −1 da P, ξ = 0 da Q y ξ → 1 el infinito; las rectas η = cte son
radiales desde C). El desplazamiento

  u(ξ, η) = Σ M_a(ξ, η) u_a,   M_a = N_a(η) (1 − ξ)/2

vale u_a en el nudo, cero en el infinito y, a lo largo de cada radial, decae como 1/r (9.55: ξ
lineal ↔ 1/r). El jacobiano J = ∂(x, y)/∂(ξ, η): ∂x/∂ξ = 2(P − C)/(1 − ξ)², ∂x/∂η = 2P′(η)/(1 − ξ);
det J = 4 [(P − C) × P′] / (1 − ξ)³. La rigidez, la de cualquier elemento isoparamétrico con ese
jacobiano («only the transformation jacobian matrix differs», ZT pág. 232):

  K = ∫∫ Bᵀ D B det J dξ dη,

D la de deformación plana con la E y la ν del triángulo vecino. Con lados rectos, (P − C) × P′ es
constante en η y el integrando es un polinomio: en ξ de grado 1 (Bᵀ D B ∝ (1 − ξ)⁴ por det J ∝
(1 − ξ)⁻³) y en η de grado 2 (T3) o 4 (T6): **Gauss con 2 × 3 puntos es exacto** (D17; el test lo
compara con una cuadratura adaptativa de SciPy). Con un lado curvo (un arco partido en cuerdas, el
caso normal) el lado de la malla es recto igualmente. **Ver el polo por dentro**: (P_1 − P_0) ×
(C − P_0) del lado del interior del dominio (el signo del contorno exterior antihorario); si no,
det J cambia de signo: error con el lado.

**La reacción del contorno infinito** (D3). En el inicio de la primera fase, el desequilibrio del
estado inicial en los grados de los nudos infinitos, r₀ = f_ext − f_int (lo que el contorno fijo
habría devuelto como reacción), queda como fuerza constante del grupo: su estado es el vector de
sus fuerzas internas, f = f₀ + K Δu con **f₀ = r₀**, de modo que el residuo inicial en esos nudos
es cero. Sin carga, nada se mueve (la identidad). **El aviso**: por fase, la resultante
de la carga del incremento (las cargas, la fuerza de excavación, el peso que entra o sale) en x y
en y; si una componente pasa de 10⁻⁶ veces la suma de los valores absolutos y **ningún nudo está
sujeto en esa dirección**, el resultado de la fase lo dice (ZT pág. 233).

**El enlace axial** (D6; dSN §6.2, Box 6.1, y §7.2.3, Box 7.1). Entre los nudos a y b, por la
dirección e (de a a b, o la dada si coinciden), de longitud de referencia L (1 en un enlace de
longitud nula: entonces ε es el acercamiento, en m): ε = e·(u_b − u_a)/L. Rigidez k (fuerza por
unidad de ε). Cada lado (tracción y compresión) es: **elástico**; **holgura** (no resiste: en ese
lado N = 0, sin deformación plástica, vuelve a resistir al recuperar la longitud); o **con tope**
N_t (o N_c), con su residual (frágil: el par se marca al converger y el escalón se repite, como los
bulones). Estado (N, ε, εp, marca): N = k (ε − εp) recortado: si cae en un lado de holgura, 0; si
pasa un tope, el tope (εp crece: el retorno de Box 7.1). La tangente: k en elástico, 0 en holgura o
en el tope. Fuerzas ±N e en a y b; rigidez k/L · e eᵀ en los cuatro grados.

- **El geosintético** (D5): un enlace entre cada dos nudos consecutivos de su línea, k = J (por
  metro de ancho: N = J ε), holgura a compresión, tope a tracción su resistencia con su residual
  (o elástico).
- **La punta del pilote** (D7): un enlace de longitud nula entre el último nudo del revestimiento
  del pilote y el nudo del terreno, por la dirección del pilote (de la cabeza a la punta: un
  acercamiento es compresión), k = kb·Ab/S, holgura a tracción, tope a compresión Qb/S.

**La junta con una cara de revestimiento** (D4, D9). La junta de la 015 sin cambios en su
elemento; en `em.Joint.elements`, la cara que es revestimiento lleva `None`: la junta está activa
si está instalada y su triángulo lo está; entra en equilibrio con la tracción σ·n de ese triángulo
solo (no la media de dos). **La escala** (D7): `em.Joint.scale` multiplica sus fuerzas y su
rigidez (1 por defecto: los bits de la 015); la tracción y los saltos de los resultados no cambian
(son los de la superficie del pilote).

**El pilote** (D7). Sobre su línea, la interfaz con dos juntas (el fuste, escala πD/(2S) o
perímetro/(2S)), el revestimiento con la sección dividida por S (EA/S, EI/S: la sección se da por
pilote), la punta y la carga en cabeza (Fx, Fy por pilote, en totales por fase) / S en el primer
nudo del revestimiento. La identidad del fuste: con el terreno en K = 1 (σh = σv = γz), la junta
entra con σn = −γz y el tope de cada par es σn tan φ; la suma de las fuerzas de corte de los pares,
× S, es πD ∫₀ᴸ γ z tan φ dz = πD γ tan φ L²/2 (Newton-Cotes integra la recta exacta).

## La malla (parte B)

- **La línea de una interfaz o de un pilote** es un contorno de clase `joint` (D13): segmentos
  forzados que parten la malla y no las regiones (como la 015: sin láminas por construcción).
- **Con una o dos juntas**, se parte con `mesh/joints.split` (los sectores, los extremos); **el
  anillo** (una línea cerrada: la pared de un túnel) no tiene extremos. Con **dos juntas**, cada
  nudo de la línea (esquinas e intermedios) recibe una copia más, **sin triángulos**, que es el
  nudo del revestimiento; las juntas de los dos lados se forman con esas copias (`JointElement` con
  la cara del revestimiento y su elemento `None`). En un extremo cerrado, las dos caras del terreno
  son un nudo y el revestimiento sigue teniendo el suyo (la punta del pilote).
- **Con una junta**, el revestimiento toma los nudos de la cara sin junta; **sin juntas**, no se
  parte nada y el revestimiento va sobre los nudos de la línea.
- La malla guardada (`StoredMesh`) lleva las interfaces: por cada una, los nudos de su
  revestimiento en orden y sus elementos junta con su lado.

## Lo que se reutiliza

- La junta de la 015 entera (elemento, leyes, fases, alias, resultados, SSR).
- El revestimiento de la 013 (secciones, giros, rótulas, extremos con el giro impedido).
- La ley uniaxial y la marca de los bulones (014) para el enlace.
- `mesh/joints.split` para la línea; `model/conditions` para la condición nueva.
- `results/table.py` (el CSV de las consultas: cabecera, celda vacía y motivo) para el de soporte.
- `ogr_ui.xy_chart` para los gráficos; el lienzo de la interpretación para los diagramas.

## Archivos que se tocan

- **Motor**: `engine/reference/infinite.py` y `engine/reference/link.py` (nuevos);
  `engine/reference/joint.py` (la escala); `engine/reference/solver.py` (`_Structures` con dos
  grupos más); `engine/model.py` (`Infinite`, `Link`, `Joint.elements` con `None`,
  `Joint.scale`; reglas); `engine/analysis.py` (la reacción, la actividad y la entrada de la
  junta con una cara, el aviso, `StageOutcome` con los enlaces).
- **Malla**: `mesh/joints.py` (el anillo), `mesh/interfaces.py` (nuevo: las copias del
  revestimiento), `mesh/mesher.py`, `model/model.py` (`StoredMesh`).
- **Modelo**: `model/model.py` (`Interface`, `Pile`, `GEOSYNTHETIC`, `INFINITE`,
  `infinite_pole`, reglas), `model/ogr_file.py` (versión 11), `model/edit.py`,
  `model/translate.py`, `model/liners.py`, `model/joints.py`, `model/conditions.py`,
  `model/interfaces.py` y `model/infinite.py` (nuevos), `model/conventions.py`.
- **Resultados**: `results/store.py`, `results/liners.py`, `bolts.py`, `joints.py`,
  `results/supports.py` (nuevo: el CSV, la evolución), `report/info.py`, `api/ops/*.py`.
- **Ventana**: `gui/` (herramientas de dibujo, diálogos de propiedades, menús, la
  interpretación), `gui/i18n/`.
- **Documentos**: `docs/motor/infinitos.md` e `interfaz.md` (nuevos), `docs/motor/entrada.md`,
  `docs/modelo/formato.md`, `docs/operaciones/catalogo.md`, los changelogs.

## Los casos (D16)

| Caso | Modelo | Esperado | Tolerancia (antes de medir, T0b) |
|---|---|---|---|
| 034, STR-01 infinito | El hueco de a = 1 m del 005 con el contorno exterior a 3a (cuadrado) e infinito, polo en el centro; p0 = 30 MPa hidrostático y σ = (30, 15) MPa | Kirsch (JCZ 8.90–8.92, 8.113–8.125) | Hidrostático: la del 005 más lo que la malla del contorno cercano pide; con K = 0.5, más el término a⁴/r³ que el elemento no lleva (estimado en T0b) |
| 035, STR-07 | El cuarto de corona del 025 con b = 5a = 12.5 m e infinito; la interfaz con kn alto y ks ≈ 0 | SE80 (2.4a) y (2.3a–f) | N, la del 025 (1 %) más la estimada del contorno; con deslizamiento, la misma |
| 036, STR-31 | Pilote de 7 m y D = 1 m, S = 15 m, en un terreno de E = 2812.5 MPa, ν = 0.40625, γ = 0.02 MN/m³, K = 1; fuste φ = 10°, c = 0; punta 0.222 MN | Qs = 0.2714 MN; Qs + Qb = 0.4934 MN | La meseta de la carga, por la del reparto de Newton-Cotes y el cambio de σn durante la carga (T0b) |
| 037, SLP-24 | El terraplén del caso 1 de Borges y Cardoso (H = 7 m) con el geosintético a y = 0.9 m, T = 200 kN/m, interfaz φ = 30.96°, J alta declarada | El Spencer de OGR Slip2D en el mismo modelo | Comparación: se anota la diferencia y su porqué |

## Anomalías que se vigilan (regla 6)

- Que un modelo sin nada de esto cambie un bit: no debe.
- Que un modelo con contorno infinito y sin carga mueva algo en la primera fase: no debe (D3).
- Que un lado infinito no vea el polo y el cálculo siga: no debe.
- Que la interfaz con juntas muy rígidas no dé el revestimiento adherido: debe darlo.
- Que la holgura del geosintético o de la punta haga oscilar Newton (el cambio de rigidez): se
  mide y se dice.
- Que la junta de la pared de un túnel desaparezca al excavar el hueco (D9): no debe.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin nada nuevo, los mismos bits (la suite) | D17 |
| A | El elemento infinito: frente a una cuadratura independiente; simetría; semidefinida; el lado que no ve el polo | D1, D2 |
| A | La reacción: un modelo con contorno infinito sin carga no se mueve; Lamé con el contorno cerca, convergencia al refinar; el aviso, con y sin sujeción | D3 |
| A | El enlace en un ensayo uniforme: elástico, holgura, tope, residual y repetición; la tangente contra diferencias finitas | D6 |
| A | La junta con una cara de revestimiento: entra en equilibrio; sigue al excavar la otra; la escala multiplica las fuerzas y no las tracciones | D4, D7, D9 |
| A | Rust = referencia; regla 7 en el motor | D17 |
| B | La línea: una cara, dos caras, ninguna; el anillo; extremos abiertos y cerrados; la punta; T3 y T6; la misma malla dos veces; el número de regiones no cambia | D4 |
| C | El archivo 10 se lee; el 11 guarda todo; la huella; las reglas; las operaciones con deshacer; el `.h5`; las consultas; el CSV; el informe; regla 7 | D12, D13 |
| D | Censos de traducción y menús; diálogos; herramientas; gráficos; evolución; diagramas | reglas 2 y 3 |
| E | Casos 034 a 037 en la suite | D16 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| El solver con dos grupos más | Sin ellos no corre nada nuevo; la suite entera bit a bit |
| La reacción del contorno infinito mal tomada (signo, fase) | La identidad sin carga; Lamé |
| La holgura (rigidez que cambia) | Newton con su búsqueda lineal; los tests de holgura con varios escalones |
| La tercera copia de los nudos (la del revestimiento) en los alias y las piezas | Una interfaz sin instalar = la malla sin partir: identidad |
| La ventana, grande en esta spec | Se parte en tareas pequeñas con su lista por componente |
