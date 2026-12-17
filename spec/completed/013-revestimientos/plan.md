# Plan de implementación — Spec 013, revestimientos

> **Escrito el 2026-12-07** con D1–D16 de `spec.md` (D1, D5–D8 y D13 elegidas por la propietaria).
> Cuatro partes (D16), **todas en `main`**: nada de esto toca `rust/` (D11). Si una tarea acaba
> necesitándolo, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.45**: el motor (vigas, giros, sección por capas y compuesta, rótulas, peso, cargas,
>   fases, resultados) y sus identidades.
> - **B, v0.0.46**: el modelo, el archivo (versión 8), la traducción, las operaciones, el `.h5`,
>   las consultas y el informe.
> - **C, v0.0.47**: la interfaz (propiedades, colocar y editar, dibujo, tabla y diagramas).
> - **D, v0.0.48**: los casos 025 y 026, `docs/motor/vigas.md` y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit propio, con el plan de
   desarrollo al día; los casos 025 (STR-07) y 026 (STR-16) escritos antes de medir (`caso.md`,
   `esperado.json` con la fuente, los valores y las tolerancias; la malla y el número de vigas por
   fijar), en otro.
1. **Parte A.** Primero, que un modelo sin vigas dé los mismos bits (la suite entera). Después, la
   viga sola (sin terreno: rígido, estática, capas), la viga con terreno, las fases.
2. **Parte B.** El modelo guarda lo que el motor ya sabe; la traducción lo lleva; el archivo, las
   operaciones y los resultados lo conservan y lo dicen (regla 12).
3. **Parte C.** La interfaz: propiedades, colocar sobre un tramo, fases, dibujo, tabla y diagramas.
4. **Parte D.** Los casos con su malla, los documentos y el cierre.

## Formulación

Cr91 es Crisfield (1991), vol. 1; dSN, de Souza Neto, Perić y Owen (2008); Z&T, Zienkiewicz y
Taylor (2000), vol. 1; SE80, Schwartz y Einstein (1980). Pequeños desplazamientos: las matrices B
se evalúan en la geometría inicial y no hay rigidez geométrica (los términos «initial stress» de
Cr91 se quitan). Tracción positiva (regla 10).

**Grados de libertad** (D3). El sistema de una fase tiene 2 grados por nudo (u, v) y, después, uno
por giro (θ, antihorario). Cada viga da sus nudos y el índice del giro de cada uno; sus grados, en
su orden: (u₁, v₁, θ₁, u₂, v₂, θ₂[, u₃, v₃, θ₃]).

**Ejes de la viga** (D2). En un punto, e es la tangente (del primer nudo al último), n = (−e_y, e_x),
s la longitud desde el primer nudo. Deformaciones generalizadas: axial ε₀, curvatura χ = dθ/ds,
cortante γ. Una fibra a distancia y según n se alarga ε = ε₀ − y χ. Esfuerzos: N = ∫σ dA,
M = −∫σ y dA (= EIχ en elástico), Q = κGA γ.

**Euler-Bernoulli de dos nudos** (D1; Cr91 §7.2.1, §7.2.2, §7.2.6). l la longitud, ξ ∈ [−1, 1].
El axil, constante: ε₀ = e·(d₂ − d₁)/l (7.55). El giro de sólido rígido α = n·(d₂ − d₁)/l (7.66);
los giros locales θ_lᵢ = θᵢ − α (7.57); la curvatura (7.84)

    χ(ξ) = [(−1 + 3ξ) θ_l1 + (1 + 3ξ) θ_l2] / l = [(−1 + 3ξ) θ₁ + (1 + 3ξ) θ₂ − 6ξ α] / l,

sin cortante. Integración: **2 puntos de Gauss** en ξ (exacta para la rigidez elástica, (7.87)).
El desplazamiento, para las cargas: el de sólido rígido lineal más la flecha local
w_l = (l/8)[(ξ² − 1)(ξ − 1) θ_l1 + (ξ² − 1)(ξ + 1) θ_l2] según n (7.82). Sobre un lado de T6, dos
vigas: de la esquina al nudo intermedio y de este a la otra esquina.

**Timoshenko isoparamétrica** (D1; Cr91 §7.1.4, §7.4.1). Las funciones del lado: dos nudos,
h = ((1 − ξ)/2, (1 + ξ)/2); tres nudos (primero, último, intermedio, como el T6),
h = (ξ(ξ − 1)/2, ξ(ξ + 1)/2, 1 − ξ²). X(ξ) = Σ hₐ Xₐ, J = |dX/dξ|, e = (dX/dξ)/J. Con
d(ξ) = Σ hₐ dₐ y θ(ξ) = Σ hₐ θₐ:

    ε₀ = e·(dd/dξ)/J,   γ = n·(dd/dξ)/J − θ,   χ = (dθ/dξ)/J

(el γ = dw/dx + θ de Cr91 (7.37) con su θ, del signo contrario al nuestro). **Integración
reducida para todo** (Cr91 §7.1.5 y §7.4.1): 1 punto con dos nudos, 2 con tres. κ = 5/6 (§7.1.4).
Las cargas, con las mismas h (sin momentos).

**Fuerzas y rigidez de un elemento.** En cada punto p, con su peso w_p J_p y su B_p (3 × grados):
f_int = Σ w_p J_p B_pᵀ (N, M, Q), K = Σ w_p J_p B_pᵀ D_p B_p, D_p = [[EA, EX, 0], [EX, EI, 0],
[0, 0, κGA]] la tangente de la sección (Cr91 (7.26)–(7.30); EX = 0 en elástico, con el eje en el
centro de los componentes).

**La sección** (D5, D6). Por componente i: E′ᵢ = Eᵢ/(1 − νᵢ²) en deformación plana (SE80, 2.1–2.2),
Gᵢ = Eᵢ/(2(1 + νᵢ)); por espesor, Aᵢ = tᵢ, Iᵢ = tᵢ³/12 (por metro); o Aᵢ, Iᵢ dados. Un componente
**elástico** guarda (Nᵢ, Mᵢ) y los incrementa: Nᵢ = Nᵢ,ₙ + E′ᵢAᵢ Δε₀, Mᵢ = Mᵢ,ₙ + E′ᵢIᵢ Δχ.
Uno **plástico** (resistencias σt y σc) tiene n capas de espesor tᵢ/n en y_k = −tᵢ/2 + (k − ½)tᵢ/n;
cada una (dSN, Box 6.1 con H = 0 y dos límites; Box 7.1): σ_trial = σₙ + E′ᵢ(Δε₀ − y_k Δχ);
σ = min(max(σ_trial, −σc), σt); tangente E′ᵢ dentro, 0 en un límite. Nᵢ = Σ σ_k tᵢ/n,
Mᵢ = −Σ σ_k y_k tᵢ/n; EA = Σ E_t tᵢ/n, EX = −Σ E_t y_k tᵢ/n, EI = Σ E_t y_k² tᵢ/n. Q se reparte
como κGᵢAᵢ y no plastifica. La sección suma los componentes. Con todas las capas en un límite,
N y M son exactos (la integral de un bloque constante); el EI elástico de n capas es
(1 − 1/n²)·t³/12. El estado de un punto: por componente, sus capas o (Nᵢ, Mᵢ); y Q.

**Los esfuerzos en los extremos** (D13). Por elemento, S = f_int,e − f_carga,e (su peso y sus cargas)
en los ejes de cada extremo (e y n en ξ = ∓1): con S = (S_s, S_n, S_θ) en el nudo inicial a y en el
final b, N(a) = −S_s(a), V(a) = S_n(a), M(a) = −S_θ(a); N(b) = S_s(b), V(b) = −S_n(b),
M(b) = S_θ(b). Los signos de V se fijan con la estática del voladizo y de la viga biapoyada antes
de escribir la tabla (T3), y se dicen en `docs/motor/vigas.md`.

**Cargas sobre una viga** (D10). `BeamLoad(beam, start, end)`: (q_x, q_y) por unidad de longitud en
el primer nudo y en el último, lineal en s; f = ∫ Nᵀ q ds (Z&T, ec. 2.15) con 4 puntos de Gauss (la
flecha cúbica por una carga lineal es de grado 4). El peso (D8): q = (0, −Σ γᵢ Aᵢ), en totales,
mientras la viga está activa.

**Fases** (D9; 012, D2 y D5). Una viga activa en la fase k y no en la k − 1 entra con estado nulo;
un giro que entra en el sistema empieza en cero. Una viga que sale deja de sumar. Los giros de las
vigas que salen guardan su valor y salen del sistema, como los nudos (`removed_nodes`).

**Piezas** (012, D7). Las vigas activas unen sus nudos como los triángulos; en los movimientos de
sólido rígido el giro vale c en todos los grados de giro de la pieza; un giro impedido lo para.

**El solver** (`solve_stage`). `n_dofs = 2·nudos + giros`; los triángulos con la variante (que ya
acepta vectores más largos); las vigas con la referencia, sumadas a las fuerzas internas, a la
rigidez elástica de la primera corrección (y a su clave guardada, spec 011, A3), al patrón de la
tangente (`stiffness_pattern` más el de las vigas) y a sus valores; la tangente se factoriza si un
punto de triángulo o de viga es plástico. Las vigas integran desde el estado convergido del inicio
del escalón (Box 4.2 de dSN, como los puntos); un incremento cortado no deja nada. El camino
regularizado (011) no toca las vigas; su cierre suma sus fuerzas. Sin vigas, ni una operación de
más: los mismos bits.

**Modelos sin triángulos** (STR-16). El motor acepta un modelo con vigas y sin triángulos: la
variante no se prepara y sus fuerzas son cero.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/solver.py` (`solve_stage`, `_elastic_of`, `stiffness_pattern`) | El bucle, la tangente, el sistema lineal | Las vigas como un grupo de elementos más |
| `engine/analysis.py` (`_stages`, `pieces`, `free_motions`, `stage_load`, `same_data`) | Las fases, lo que entra y sale, las piezas | D3, D7, D9 |
| `engine/reference/quadrature.py` | Gauss-Legendre | Los puntos de la viga |
| `model/translate.py` (`Context.segments_of_span`), `model/conditions.segment_nodes` | El tramo → los nudos en orden | Colocar las vigas |
| `model/model.py` (`Span`, `Material` y su tabla), `model/ogr_file.py`, `api/ops/model.py` | El patrón de objetos sobre tramos y de una tabla de propiedades | D14 |
| `results/store.py`, `report/info.py`, `translate.deciding_values` | Grupos opcionales por fase; lo que decide el resultado | D13, regla 12 |
| `gui/dialogs/materials.py`, `gui/dialogs/loads.py`, `gui/canvas/tools.py` | Un diálogo de tabla de propiedades; colocar algo sobre un tramo | C |
| `gui/interpret/queries.py`, `ogr_ui.xy_chart` | Tabla con gráfico | Los diagramas (D13) |
| `tests/_hole.py`, `engine/mesh_radial.quarter_annulus` | El cuarto de corona | Caso 025 |

## Archivos que se tocan

**Parte A (v0.0.45)**

| Archivo | Qué | D |
|---|---|---|
| `engine/reference/beam.py` (nuevo) | Componentes, sección (elástica y por capas), los dos elementos, cargas, esfuerzos en los extremos | D1, D2, D5, D6, D8, D10 |
| `engine/model.py`, `docs/motor/entrada.md` | `Component`, `Section`, `Beam`, `BeamLoad`; `EngineModel.sections`, `beams`; `Stage.beams_active`, `rotation_restraints`, `beam_loads`; sus reglas; modelos sin triángulos; vigas en axisimetría rechazadas | D3, D7, D9, D10, D12 |
| `engine/reference/solver.py` | `Model` con vigas y giros; `solve_stage` con ellas; `StageResult` con su estado y sus esfuerzos | D11 |
| `engine/analysis.py` | El sistema con giros; lo que entra y sale; las piezas con vigas; las cargas y el peso; `StageOutcome.rotations`, `beams_active`, `beam_states`, `beam_forces` | D9, D13 |
| `engine/strength_reduction.py` | Las pruebas con vigas (no se reducen) | — |
| `docs/motor/vigas.md` (nuevo) | La formulación de arriba, con sus fuentes y el convenio | D2 |
| `tests/test_beams_engine_v0045.py`, `tests/test_beams_stages_v0045.py` (nuevos) | Identidades | D15 |

**Parte B (v0.0.46)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py`, `gui/problems.py` | `LinerProperty`, `LinerComponent`, `Liner`; `Model.liner_properties`, `liners`; sus reglas | D14 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py` | Versión 8, que lee la 7 | D14 |
| `model/liners.py` (nuevo), `model/translate.py` | Los revestimientos → vigas, giros, rótulas, extremos y fases; `deciding_values` | D3, D7, D9, regla 12 |
| `model/edit.py`, `model/stages.py` | Las ediciones; las fases al insertar y borrar | D9 |
| `api/ops/model.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `liner_property_set`, `liner_property_delete`, `liner_add`, `liner_edit`, `liner_delete` | — |
| `results/store.py`, `docs/resultados/formato.md`, `results/queries.py`, `api/ops/results.py`, `report/info.py` | Los esfuerzos por fase en el `.h5`; `liner_forces`; el informe | D13 |
| `tests/test_liners_model_v0046.py`, `tests/test_liners_results_v0046.py` (nuevos) | Lo de cada fila | — |

**Parte C (v0.0.47)**

| Archivo | Qué |
|---|---|
| `gui/dialogs/liners.py` (nuevo) | *Soporte → Propiedades de revestimiento…* y *Revestimiento* (colocar y editar: propiedad, fases, rótulas, extremos) |
| `gui/canvas`, `gui/main_window.py`, `gui/menus.py` | *Soporte → Añadir revestimiento* sobre un tramo; el dibujo en cada fase (atenuado si no está instalado) con su sentido |
| `gui/interpret/liners.py` (nuevo) | *Revestimientos → Esfuerzos…*: tabla por elemento y diagramas de N, V y M frente a la distancia, por fase |
| `gui/i18n/es_*.py` | Las traducciones |
| `tests/test_gui_liners_v0047.py` (nuevo) | Censos, diálogos, herramienta, dibujo, tabla y diagramas |

**Parte D (v0.0.48)**

| Archivo | Qué |
|---|---|
| `validacion/casos/025-tunel-revestido-einstein-schwartz/`, `026-vigas-clasicas/` | `caso.md`, `esperado.json` (T0b) y sus tests |
| `spec/completed/013-…/comprobaciones/` | `einstein_schwartz.py`, `vigas_clasicas.py` |
| `tests/test_case_025_v0048.py`, `tests/test_case_026_v0048.py` (nuevos) | Los casos en la suite |

## Caso 025 (D15)

| Dato | Valor |
|---|---|
| Modelo | Cuarto de corona a = 2.5 m, b = 250 m; rodillos en los ejes y contorno exterior fijo; tensión de campo σxx = 30 MPa, σyy = 15 MPa (compresión), σzz = 15 MPa; terreno E = 6000 MPa, ν = 0.2; revestimiento E = 20000 MPa, ν = 0.2, t = 0.5 m, Euler-Bernoulli, elástico, sobre r = a, giro impedido en θ = 0° y 90° |
| Fase | Una: el hueco fuera y el revestimiento dentro |
| Esperado | SE80, (2.4a) y (2.4b): T(θ) y M(θ) en cada nudo del revestimiento (`comprobaciones/einstein_schwartz.py`) |
| Tolerancia | N: 1 % en cada nudo; M: 2 % de max|M| (0.703 MN·m) en cada nudo; la cara traccionada en la clave, la exterior |
| Malla | `quarter_annulus` con T6, la del estudio de convergencia (regla 9): crecimiento y divisiones por fijar en la T15 |

## Caso 026 (D15)

Las cinco vigas de VER-STR-16 sin terreno, w = 10 kN/m vertical, E = 200 000 kPa, ν = 10⁻⁵,
t = 0.1 m (sección que la ficha no da: con ella el cortante de Timoshenko cambia la viga 3 en menos
de 10⁻³). La viga 5, un semicírculo de r = 5 m con la carga por unidad de longitud de arco. Los
esperados, de la estática (`comprobaciones/vigas_clasicas.py`): V y M en los nudos. Tolerancias:
Euler-Bernoulli exacta en las rectas (1e-9 del mayor valor de su viga), 1 % en el arco; Timoshenko,
1 %; el número de vigas, por estudio.

## Anomalías que se vigilan (regla 6)

- Que un modelo sin vigas cambie un bit: no debe.
- Que un sólido rígido (traslación o giro, con los giros) dé fuerzas internas: no debe.
- Que Timoshenko no tienda a Euler-Bernoulli con GA grande (bloqueo): Cr91 §7.1.5 lo anuncia solo
  para esbelteces muy altas.
- Que la viga de Euler-Bernoulli sobre un lado curvo de T6 (poligonal) dé en STR-07 un M lejos de la
  fuente con la malla fina: la cuerda frente al arco.
- Que el signo de M en STR-07 no deje traccionada la cara exterior en la clave.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin vigas, los mismos bits (la suite) | D11 |
| A | Reglas de la entrada nuevas, cada una con su sitio | D3, D7, D12 |
| A | Elemento: sólido rígido sin fuerzas; rigidez de Euler-Bernoulli (EI/l)[4 2; 2 4]; Timoshenko → Euler-Bernoulli | D1 |
| A | Sección: elástica exacta; capas con 1 − 1/n²; plástica total exacta; compuesta reparte por EA y EI | D5, D6 |
| A | Estática: voladizo y biapoyada con sus N, V y M; rótula; giro impedido; voladizo que agota en Mp | D2, D7 |
| A | Con terreno: anillo hidrostático (N = cte); rigidez → 0 es Kirsch; P20; instalar y retirar | D9, D15 |
| A | Rust = referencia en todo | D11 |
| B | El archivo 7 se lee; el 8 guarda todo; la huella; las reglas; la traducción; las operaciones con deshacer; el `.h5`; la consulta; el informe; regla 7 | D13, D14 |
| C | Censos de traducción y menús; diálogos; herramienta; dibujo; tabla y diagramas | reglas 2 y 3 |
| D | Casos 025 y 026 en la suite | D15 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| El solver tocado en su sitio más delicado (`solve_stage`) | Sin vigas no se ejecuta nada nuevo; la suite entera bit a bit |
| La tangente singular de un revestimiento sin giro sujeto (un anillo libre que gira) | Las piezas lo nombran antes (giro de sólido rígido con los grados de giro) |
| La viga de Euler-Bernoulli con axil lineal y flecha cúbica sobreestima la rigidez con capas excéntricas (Cr91 §7.1.3) | Se dice en `vigas.md`; converge con la malla; el caso del voladizo plástico mide cuánto |
| El coste de las capas en Python (100 por punto) | Solo en componentes plásticos; se mide en la T6 |
