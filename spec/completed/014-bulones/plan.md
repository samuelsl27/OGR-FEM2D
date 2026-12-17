# Plan de implementación — Spec 014, bulones

> **Escrito el 2026-12-07** con D1–D16 de `spec.md` (D1, D4, D5 y D15 elegidas por la propietaria).
> Cuatro partes (D16), **todas en `main`**: nada de esto toca `rust/` (D11). Si una tarea acaba
> necesitándolo, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.49**: el motor (barras, interfaz, rotura, pretensado, cargas, fases, resultados) y sus
>   identidades.
> - **B, v0.0.50**: el modelo, el archivo (versión 9), la traducción (cruces con la malla y
>   patrón), las operaciones, el `.h5`, la consulta y el informe.
> - **C, v0.0.51**: la interfaz (propiedades, colocar y editar, patrón, dibujo, tabla y gráfico).
> - **D, v0.0.52**: los casos 027 a 029, `docs/motor/bulones.md` y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit propio, con el plan de
   desarrollo al día; los casos 027 (STR-12), 028 (STR-20) y 029 (STR-21) escritos antes de medir
   (`caso.md`, `esperado.json` con la fuente, los valores y las tolerancias; las mallas por fijar),
   en otro, con `comprobaciones/barra_interfaz.py` y `comprobaciones/carranza_torres.py`.
1. **Parte A.** Primero, que un modelo sin bulones dé los mismos bits (la suite entera). Después,
   el bulón solo sobre roca rígida (la barra con interfaz frente a su solución cerrada), el anclado
   y el adherido en un bloque, la rotura, el pretensado y las fases.
2. **Parte B.** El modelo guarda lo que el motor ya sabe; la traducción busca los cruces y lo
   lleva; el archivo, las operaciones y los resultados lo conservan y lo dicen (regla 12).
3. **Parte C.** La interfaz: propiedades, colocar un bulón y un patrón, fases, dibujo, tabla y
   gráfico.
4. **Parte D.** Los casos con su malla, los documentos y el cierre.

## Formulación

Cr91 es Crisfield (1991), vol. 1; Z&T, Zienkiewicz y Taylor (2000), vol. 1; dSN, de Souza Neto,
Perić y Owen (2008). Pequeños desplazamientos. Tracción positiva (regla 10). Todo **por metro**
fuera del plano (D6): la traducción divide por la separación S y los resultados multiplican.

**Grados de libertad** (D2). El sistema de una fase tiene 2 grados por nudo, después uno por giro de
viga (013) y después **uno por grado propio de bulón**: el desplazamiento de un punto del bulón
según su dirección e (de la cabeza a la cola). Los índices de los grados propios son de todo el
modelo (0, 1, …, como los giros); el motor los renumera en cada fase.

**El desplazamiento de un punto según e**, una fila sobre los grados del sistema:

- un punto **propio**: su grado, con coeficiente 1;
- un punto **atado** en el elemento h: e·Σₐ Nₐ(L_p) uₐ, con L_p sus coordenadas de área en h (el
  mapa invertido de `loads.local_coordinates`; Z&T ec. 2.10, el reparto de una fuerza puntual).
  El elemento es el primero de sus candidatos que esté activo en la fase.

**La barra** k, entre los puntos k y k + 1, de longitud L (Cr91 §2.1, ecs. 2.8, 2.17 y 2.23 sin el
término de tensión inicial): ε = (a_{k+1} − a_k)·u / L, N = EA ε; fuerzas internas
(a_{k+1} − a_k)ᵀ N y rigidez (EA_t / L)(a_{k+1} − a_k)ᵀ(a_{k+1} − a_k).

**La interfaz** de la barra k, en el elemento h (D2, D3): en 3 puntos de Gauss en [−1, 1] (pesos
L/2·w), con t = (ξ + 1)/2, el deslizamiento δ = [(1 − t) a_k + t a_{k+1} − e·N_h(x(t))]·u y
τ = k δ; de la energía ½∫kδ² ds (las fuerzas consistentes de Z&T ec. 2.15), fuerzas Σ w rowᵀ τ y
rigidez Σ w k_t rowᵀ row: **simétrica, con los términos cruzados** entre la barra y la roca. Exacta
en elástico con un T6 (grado 4 a lo largo de una recta).

**Las leyes** (dSN, Box 6.1 con H = 0 y Box 7.1), desde el estado del inicio del escalón con los
incrementos del escalón (Box 4.2, como los puntos de los triángulos):

- **acero** (D4): N_trial = N₀ + EA Δε. Sin capacidad, elástico. Con ella, el límite de tracción es
  la capacidad si la barra no está marcada y la residual si lo está: por encima, N = límite y
  tangente 0. A compresión, elástico. Una barra sin marcar que pasa de su capacidad **llega**: si la
  residual es menor, al converger el escalón se marca y el escalón se repite (como la caída de la
  008, D5 bis, con su propio estado); si no, se marca sin repetir;
- **fuerza constante** (D5): en la fase de instalación de un bulón con ese modo, sus barras tesadas
  tienen N = N₀ y tangente 0;
- **interfaz** (D3): τ_trial = τ₀ + k Δδ, con q_max acotada a ±q_max (tangente 0, «desliza»).

El estado de una barra: (N, marca, τ₁, τ₂, τ₃) (τ nulos sin interfaz).

**El pretensado** (D5): una barra tesada entra con N₀ = T0; con fuerza constante, además, sin
rigidez en su fase de instalación. Su fuerza interna no equilibrada es carga de la fase, como
cualquier estado inicial (el solver ya resta f_int del inicio).

**Fases** (D8; 013, D9): un bulón activo en la fase k y no en la k − 1 entra con su estado inicial;
sus grados propios empiezan en cero. Uno que sale deja de sumar; sus grados conservan su valor y
salen del sistema. Si un punto atado o una barra con interfaz de un bulón instalado no tiene un
candidato activo: error de entrada que nombra el bulón y la fase.

**Piezas** (012, D7): un bulón une los nudos de los elementos a los que se ata (puntos y
interfaces). Sus grados propios no se sujetan nunca: no cuentan en los movimientos de sólido rígido.

**El solver** (`solve_stage`). Las vigas y los bulones, un grupo estructural compuesto con la misma
forma que `beam.Beams` (patrón, actualización, fuerzas, rigidez elástica, estados): se suman a las
fuerzas internas, a la rigidez elástica (y a su clave guardada), al patrón y a los valores de la
tangente. Tras cada escalón convergido, las barras que llegaron se marcan y el escalón se repite. Sin
bulones, ni una operación de más: los mismos bits.

**Los resultados** (D13): por bulón, el axil de cada barra (por metro en el motor), si se marcó o
llegó (rota) y si era fuerza constante; en cada punto de Gauss, s, τ, δ y si desliza; el
desplazamiento según e de cada punto.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/beam.py` (`Beams`, `BeamsUpdate`) | La forma de un grupo de elementos con grados propios | `reference/bolt.py` |
| `engine/reference/solver.py` (`solve_stage`, `_WithBeams`, la caída frágil de `march`) | El bucle, la tangente, la repetición del escalón | D4, D11 |
| `engine/analysis.py` (`_stages`, `_pieces`, `stage_load`, `same_data`, `beam_outcome`) | Lo que entra y sale, las piezas, las cargas, el resultado | D8, D9, D13 |
| `engine/reference/loads.py` (`local_coordinates`, `side_nodes`, `side_functions`) | Atar un punto; los lados para los cruces | D2 |
| `results/locate.Locator` | Los elementos que contienen un punto | Candidatos (B) |
| `model/liners.py`, `model/model.py` (`Span`, `LinerProperty`), `model/ogr_file.py`, `api/ops/model.py` | Objetos sobre tramos y una tabla de propiedades | D7, D14 |
| `results/store.py`, `results/liners.py`, `report/info.py`, `translate.deciding_values` | Grupos opcionales por fase; lo que decide el resultado | D13, regla 12 |
| `gui/dialogs/liners.py`, `gui/interpret/liners.py`, `ogr_ui.xy_chart` | Diálogo de propiedades; tabla con gráfico | C |
| `engine/mesh_structured.py`, `engine/mesh_radial.quarter_annulus`, `tests/_hole.py` | Bloques y cuarto de corona | Identidades y casos |

## Archivos que se tocan

**Parte A (v0.0.49)**

| Archivo | Qué | D |
|---|---|---|
| `engine/reference/bolt.py` (nuevo) | `BoltSection`, las filas de un punto, la barra, la interfaz, las leyes, `SystemBolt`, `Bolts` | D2–D5 |
| `engine/model.py`, `docs/motor/entrada.md` | `Bolt`, `BoltLoad`; `EngineModel.bolt_sections`, `bolts`, `n_bolt_dofs`; `Stage.bolts_active`, `bolt_loads`; sus reglas | D2, D8, D9, D12 |
| `engine/reference/solver.py` | El grupo compuesto; la marca y la repetición; `StageResult.bolt_states`, `bolt_results` | D4, D11 |
| `engine/analysis.py` | Los grados propios; lo que entra y sale; las piezas; las cargas; `StageOutcome.bolts_active`, `bolt_states`, `bolt_forces`, `bolt_displacements` | D8, D9, D13 |
| `engine/strength_reduction.py` | Las pruebas con bulones (no se reducen) | D10 |
| `tests/test_bolts_engine_v0049.py`, `tests/test_bolts_stages_v0049.py` (nuevos) | Identidades | D15 |

**Parte B (v0.0.50)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py`, `gui/problems.py` | `BoltProperty`, `Bolt`; `Model.bolt_properties`, `bolts`; sus reglas | D14 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py` | Versión 9, que lee la 8 | D14 |
| `model/bolts.py` (nuevo), `model/translate.py` | Cruces, puntos, grados, candidatos, secciones por metro, fases, cargas; el patrón; `deciding_values` | D2, D6, D7, D8, regla 12 |
| `model/edit.py` | Las ediciones | D7, D14 |
| `api/ops/model.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `bolt_property_set`, `bolt_property_delete`, `bolt_add`, `bolt_pattern_add`, `bolt_edit`, `bolt_delete`, `bolt_ungroup` | — |
| `results/store.py`, `docs/resultados/formato.md`, `results/bolts.py` (nuevo), `results/queries.py`, `api/ops/results.py`, `report/info.py` | Por fase en el `.h5`, por bulón; `bolt_forces`; el informe | D13 |
| `tests/test_bolts_model_v0050.py` (nuevo) | Lo de cada fila | — |

**Parte C (v0.0.51)**

| Archivo | Qué |
|---|---|
| `gui/dialogs/bolts.py` (nuevo) | *Soporte → Propiedades de bulón…*, *Bulón* (editar) y *Patrón de bulones* |
| `gui/canvas`, `gui/main_window.py`, `gui/menus.py` | *Soporte → Añadir bulón* (dos clics) y *Añadir patrón de bulones* (sobre un tramo); desagrupar; el dibujo en cada fase |
| `gui/interpret/bolts.py` (nuevo) | *Bulones → Axil…*: tabla y gráfico a lo largo del bulón, por fase, con las capacidades |
| `gui/i18n/es_*.py` | Las traducciones |
| `tests/test_gui_bolts_v0051.py` (nuevo) | Censos, diálogos, herramientas, dibujo, tabla y gráfico |

**Parte D (v0.0.52)**

| Archivo | Qué |
|---|---|
| `validacion/casos/027-…`, `028-…`, `029-…` | `caso.md`, `esperado.json` (T0b) y sus tests |
| `spec/completed/014-bulones/comprobaciones/` | `barra_interfaz.py`, `carranza_torres.py` |
| `docs/motor/bulones.md` (nuevo) | La formulación, sus fuentes y el convenio |

## Los casos (D15)

| Caso | Modelo | Esperado | Tolerancia (antes de medir) |
|---|---|---|---|
| 027, STR-12 | Bloque de 0.4 × 0.6 m, roca E = 7500 MPa, ν = 0.25, borde superior fijo; bulón con interfaz vertical de 0.5 m desde la superficie, sin placa; EA = 98600 MPa × 181 mm², k = 11.2 MN/m/m, q_max = 0.175 MN/m, capacidad 1.3 MN, residual 0; S = 1 m; tres fases con 53, 84 y 87 kN | La barra sobre roca rígida (`barra_interfaz.py`): N en los puntos y la cabeza | 1 % de F en N; 2 % en la cabeza (la roca, estimada en 0.1 %) |
| 028, STR-20 | Bloque de 0.4 × 0.6 m, roca E = 75 000 MPa, ν = 0.25; bulón con interfaz elástica de 0.5 m sin placa, EA = 98600 MPa × 232.5 mm², k = 13 882 MN/m/m; 0.1 MN | La barra sobre roca rígida: q(s), la cabeza; Farmer, comparación | 2 % de q(0) en q; 2 % en la cabeza |
| 029, STR-21 | Cuarto de corona a = 1 m, contorno fijo lejano, σ0 = 10 MPa, E = 250 MPa, ν = 0.3; 18 bulones de 1 m a 2.5° + 5°k, Ø 25 mm, Eb = 116 667 MPa, S = 1 m; excavación y bulones en la misma fase; anclados y adheridos | La solución repartida (`carranza_torres.py`) | Comparación: anclados, T entre −10 % y −30 % y ur(a) entre +3 % y +15 %; adheridos, por medir y explicar |

## Anomalías que se vigilan (regla 6)

- Que un modelo sin bulones cambie un bit: no debe.
- Que un sólido rígido dé fuerzas en un bulón: no debe.
- Que la barra con interfaz no converja a su solución cerrada al acortar las barras.
- Que el adherido en deformación homogénea no dé N = EAε exacto (con T3 y con T6).
- Que la repetición del escalón por la rotura no termine (una barra marcada que vuelve sin marca).

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin bulones, los mismos bits (la suite) | D11 |
| A | Reglas de la entrada, cada una con su sitio | D2, D8, D12 |
| A | La barra: filas de un punto atado (T3 y T6), simetría, sólido rígido sin fuerzas | D2 |
| A | La barra con interfaz sobre roca rígida frente a su solución cerrada (elástica y deslizando) | D3 |
| A | El anclado (EA/L, axil constante, reacción); el adherido en deformación homogénea | D2 |
| A | La rotura frágil y la perfectamente plástica; los dos pretensados; instalar y retirar | D4, D5, D8 |
| A | Rust = referencia; regla 7 en el motor | D11 |
| B | El archivo 8 se lee; el 9 guarda todo; la huella; las reglas; los cruces; el patrón; las operaciones con deshacer; el `.h5`; la consulta; el informe; regla 7 | D7, D13, D14 |
| C | Censos de traducción y menús; diálogos; herramientas; dibujo; tabla y gráfico | reglas 2 y 3 |
| D | Casos 027 a 029 en la suite | D15 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| El solver tocado en su sitio más delicado | Sin bulones no corre nada nuevo; la suite entera bit a bit |
| Un grado propio sin rigidez (una barra rota con su interfaz deslizando) | Es un mecanismo real con carga impuesta: el solver lo dice (tangente singular) |
| Los cruces con un lado curvo, un nudo o un lado recorrido por el bulón | Los cruces se buscan con la curva del lado; los repetidos se funden; una barra sobre un lado tiene dos candidatos |
| La singularidad de la carga puntual (STR-21) | Es la razón de que sea comparación; se mide con dos mallas y se dice |
