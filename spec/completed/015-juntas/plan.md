# Plan de implementación — Spec 015, juntas

> **Spec cerrada el 2026-12-08 por la propietaria.** **Escrito el 2026-12-08** con D1–D17 de `spec.md` (D1, D2, D4 y D11 elegidas por la propietaria).
> Cinco partes (D17), **todas en `main`**: nada de esto toca `rust/` (D13). Si una tarea acaba
> necesitándolo, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.53**: el motor (el elemento, las leyes, las fases, los resultados, el SSR) y sus
>   identidades.
> - **B, v0.0.54**: la malla con juntas (los segmentos forzados, las semillas, los sectores, los
>   extremos).
> - **C, v0.0.55**: el modelo, el archivo (versión 10), la traducción, las redes, las operaciones, el
>   `.h5`, la consulta y el informe.
> - **D, v0.0.56**: la interfaz (propiedades, dibujar y editar juntas, redes, tabla, gráfico y
>   dibujo).
> - **E, v0.0.57**: los casos 030 a 033, `docs/motor/juntas.md` y el cierre.
>
> **Las cinco, hechas el 2026-12-08** (commits de la v0.0.53 a la v0.0.57). La parte E cambió dos
> cosas del plan con el OK de la propietaria: STR-06 (caso 031) se acota por carga y no con
> desplazamiento impuesto, y τ de la junta de la ficha en la pared del 030 se admite al 4 % (hallazgos
> en los casos y en CHANGELOG_v0.0.57).

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit propio, con el plan de
   desarrollo al día; los casos 030 (STR-28), 031 (STR-06 y STR-27), 032 (JNT-23) y 033 (STR-26)
   escritos antes de medir (`caso.md`, `esperado.json` con la fuente, los valores y las tolerancias;
   las mallas por fijar), en otro, con `comprobaciones/` (Kirsch proyectado, el plano de debilidad,
   la ley en el ensayo uniforme, la columna en serie).
1. **Parte A.** Primero, que un modelo sin juntas dé los mismos bits (la suite entera). Después el
   elemento solo (el parche, el sólido rígido), cada ley en un par de nudos contra su fuente, y el
   elemento en modelos pequeños hechos a mano: la junta que entra en equilibrio, las fases, la
   residual, el SSR.
2. **Parte B.** El mallador con juntas: los segmentos, las semillas, los sectores, los extremos; con
   T3 y T6; una función de partir que también sirve a mallas estructuradas (los casos y los tests).
3. **Parte C.** El modelo guarda lo que el motor y el mallador ya saben; la traducción lo lleva; el
   archivo, las operaciones y los resultados lo conservan y lo dicen (regla 12); las redes.
4. **Parte D.** La interfaz: propiedades, dibujar y editar juntas, redes, el dibujo, la tabla y el
   gráfico.
5. **Parte E.** Los casos con su malla, los documentos y el cierre.

## Formulación

VMB es Vignollet, May y de Borst (2015); L96, Lourenço (1996); BC77, Barton y Choubey (1977); JCZ,
Jaeger, Cook y Zimmerman (2007). Pequeños desplazamientos. **Tracción positiva** (regla 10). Por metro
fuera del plano (deformación plana).

**El elemento** (D2; VMB §2). Una cara ⁻ con los nudos (a, b) o (a, b, m) y una ⁺ con (a′, b′) o
(a′, b′, m′), en el mismo orden, coincidentes. s = (x_b − x_a)/L, n = (−s_y, s_x): la cara ⁺ es la
de la izquierda de a → b. El salto en el par de nudos k, [[u]]_k = u⁺_k − u⁻_k, en ejes de la junta:
δn = n·[[u]]_k (positivo al abrirse) y δs = s·[[u]]_k. Con la integración de Newton-Cotes en los nudos
(VMB 19), el par k es un punto con peso w_k = L/2 · (1, 1) o L/2 · (1/3, 4/3, 1/3) (Simpson), y su
tracción t_k = (σn, τ) da las fuerzas

  f⁺_k = w_k (σn n + τ s),  f⁻_k = −f⁺_k,

y la rigidez, con la tangente D_k (2 × 2 en (δn, δs)), w_k Bᵀ D_k B con B = [nᵀ ; sᵀ] · [−I, I]
sobre los cuatro grados del par. Simétrica si D_k lo es; un sólido rígido no da salto ni fuerza. Un
par cuyos dos nudos son el mismo (una punta cerrada) no tiene salto: no aporta nada.

**La ley de un par** (D6; L96 §4.2 con σ̄ fijos, h = 0), desde el estado del inicio del escalón con
el incremento de salto de todo el escalón: la tracción de prueba t^tr = t₀ + diag(kn, ks) Δ[[u]].

- **Elástica**: t = t^tr, D = diag(kn, ks).
- **Mohr-Coulomb**, con f₁ = σ − σt (asociado) y f₂ = |τ| + σ tan φ − c, g₂ = |τ| + σ tan ψ:
  - solo f₂ (L96 4.15–4.16): Δλ₂ = f₂^tr/(ks + kn tan φ tan ψ), σ = σ^tr − Δλ₂ kn tan ψ,
    τ = τ^tr − Δλ₂ ks sgn τ^tr; D = (4.18) con h₂ = 0. Si deja σ > σt, la esquina;
  - solo f₁ (4.6): σ = σt, τ = τ^tr; D = diag(0, ks) (4.9 con h₁ = 0). Si deja f₂ > 0, la esquina;
  - **la esquina** (4.33): σ = σt, |τ| = c − σt tan φ con el signo de τ^tr; Δλ₂ = (|τ^tr| −
    |τ|)/ks ≥ 0, Δλ₁ = (σ^tr − σt − Δλ₂ kn tan ψ)/kn ≥ 0; D = 0.
  El orden de las pruebas y las condiciones Δλ ≥ 0 eligen el modo, como el Mohr-Coulomb de la 008.
- **Barton-Bandis**: f₂ = |τ| − τ_B(σ′), σ′ = −σ, τ_B = σ′ tan[mín(φr + JRC log₁₀(JCS/σ′), φmáx)]
  para 0 < σ′ ≤ JCS, σ′ tan φr para σ′ > JCS (BC77 ec. 2; Hoek 2023), y f₁ = σ (sin tracción). El
  mismo potencial g₂ con ψ: la dirección de retorno, D (tan ψ, sgn τ), es fija, así que Δλ₂ sale
  de un Newton escalar sobre f₂(t^tr − Δλ D m) = 0 (monótono: dτ_B/dσ′ > 0 con φmáx ≤ 70° y JRC ≤
  20) y la tangente consistente es D − (D m)(nᵀD)/(nᵀ D m), con n = (dτ_B/dσ′, sgn τ) en el punto
  final; con Mohr-Coulomb esa misma expresión es la (4.18). La esquina (σ = 0, τ = 0) con D = 0.
- **La residual** (D7): la marca del par; con ella, (c_r, φ_r, σt_r), o JRC = 0 en Barton-Bandis.
  Un par sin marcar que acaba el escalón en su superficie (corte, tracción o esquina) **llega**: si
  tiene residual, se marca y el escalón se repite (la caída de la 008, D5 bis; la de la 014, D4).

El estado de un par: (σn, τ, marca, δn, δs, δs plástico, modo) con modo 0 elástico, 1 desliza, 2
abierta (tracción o esquina).

**La entrada** (D3, D7). `EngineModel.joint_laws` (`JointLaw`) y `joints` (`Joint`: los nudos de sus
dos caras, sus dos elementos, su ley, su fase de «desliza desde»). `Stage.joints_active` (`None`:
todos instalados). Un elemento junta está **en la fase** si está instalado y sus dos elementos están
activos.

**Las fases** (D5, D7). En una fase, las copias de un nudo que **no** están separadas por ninguna
junta instalada son el mismo grado (un mapa de alias por fase, unión de cada nudo ⁺ con su ⁻ de las
juntas sin instalar); los desplazamientos de las copias, iguales. Un elemento junta que entra lo hace
con t₀ = la media de σ·n de sus dos elementos en el punto (el campo constante del T3; en el T6, el
lineal por sus puntos en el centro de los lados, σ(L) = Σ_k σ_k (1 − 2 L_{k+2}), exacto para un
campo lineal) y saltos cero; uno que sale deja de sumar (su fuerza pasa a ser carga, como un bulón).
Antes de su fase de «desliza desde», la ley es la elástica. Un elemento junta une los nudos de sus
dos caras en las piezas (012, D7). Con presiones de agua en la fase, error `joint_water`.

**El solver** (`solve_stage`). Las juntas, un tercer miembro del grupo estructural de vigas y
bulones (`_Structures`): se suman a las fuerzas internas, a la rigidez elástica (y a su clave
guardada), al patrón y a los valores de la tangente; los pares que llegan a su pico se marcan y el
escalón se repite. Sin juntas, ni una operación de más: los mismos bits.

**El SSR** (D11). `trial_model` reduce también las leyes de las juntas con la casilla de cada una:
Mohr-Coulomb con `reduction` (c/F, arctan(tan φ/F), ψ igual, σt/máx(F, 1), la residual igual);
Barton-Bandis con su resistencia de pico dividida por F en cada σ′ (tan φ_total/F: φr, JRC y φmáx se
quedan; la función de resistencia lleva el factor).

**Los resultados** (D8): por junta, por elemento y par: su posición a lo largo de la junta, σn, τ, δn,
δs, δs plástico, el modo y la marca; `None` donde no está en la fase.

## La malla con juntas (parte B)

**La entrada** del mallador (`MeshInput.joints`: la cadena de puntos de cada junta y sus dos
extremos) entra en el grafo como segmentos forzados con etiqueta propia; un tramo que ya es un
segmento de un anillo lo comparte. **Las semillas**: a cada lado del punto medio de cada tramo de
junta dentro de una región, a una distancia menor que la de cualquier otro segmento, con la región
de ese tramo (así toda cara que una junta separa tiene la suya). **Los sectores** (D3): por cada nudo
de esquina de un lado de junta, los elementos que lo tienen se unen cruzando los lados que no son de
junta (y, en un extremo cerrado, también el lado de junta de ese extremo); el primer sector conserva
el nudo, los demás reciben copias nuevas (después de todos los nudos); el nudo intermedio de un lado
de junta (T6), una copia para el elemento ⁺. **La salida**: `Mesh.joints` (por elemento junta: la
junta, el tramo, sus dos elementos y los nudos de sus caras, en el orden de la junta) y `Mesh.copies`
(cada nudo partido, con sus copias), para que una condición sobre un vértice o un tramo actúe sobre
todas sus copias. La misma entrada da la misma malla (spec 003, D11).

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/bolt.py` (`Bolts`, `BoltsUpdate`) | La forma de un grupo de elementos con estado y marca | `reference/joint.py` |
| `engine/reference/solver.py` (`_Structures`, la marca y la repetición) | El bucle, la tangente, la repetición del escalón | D6, D7 |
| `engine/analysis.py` (`_stages`, `_pieces`, `bolt_initial_states`, `same_data`) | Lo que entra y sale, las piezas, el resultado | D5, D7, D8 |
| `engine/reference/reduction.py`, `engine/strength_reduction.trial_model` | Las reglas del SSR | D11 |
| `mesh/pslg.py`, `mesh/mesher.py` (`boundary_map`), `mesh/quadratic.py` | Los segmentos, las semillas, los lados | B |
| `model/cuts.py`, `model/regions.py` | Los cortes entre contornos | D3, D9 |
| `model/bolts.py`, `model/model.py` (`BoltProperty`, `Bolt`), `model/ogr_file.py`, `api/ops/model.py` | Objetos y una tabla de propiedades; el patrón y desagrupar | D9, D10 |
| `results/store.py`, `results/bolts.py`, `report/info.py`, `translate.deciding_values` | Grupos opcionales por fase; lo que decide el resultado | D8, regla 12 |
| `gui/dialogs/bolts.py`, `gui/interpret/bolts.py`, `ogr_ui.xy_chart`, la herramienta de dibujar contornos | Diálogos, tabla con gráfico, dibujo | D |

## Archivos que se tocan

**Parte A (v0.0.53)**

| Archivo | Qué | D |
|---|---|---|
| `engine/reference/joint.py` (nuevo) | `JointLaw`, las tres leyes, el par, `SystemJoint`, `Joints` | D2, D4, D6 |
| `engine/model.py`, `docs/motor/entrada.md` | `JointLaw`, `Joint`; `EngineModel.joint_laws`, `joints`; `Stage.joints_active`; sus reglas | D3, D7, D14 |
| `engine/reference/solver.py` | Las juntas en `_Structures`; la marca y la repetición; `StageResult.joint_states`, `joint_results` | D6, D7 |
| `engine/analysis.py` | Los alias por fase; lo que entra (D5) y sale; las piezas; `StageOutcome.joints_active`, `joint_states`, `joint_values` | D5, D7, D8 |
| `engine/strength_reduction.py`, `engine/reference/reduction.py` | Las leyes de las juntas en las pruebas | D11 |
| `tests/test_joints_engine_v0053.py`, `tests/test_joints_stages_v0053.py` (nuevos) | Identidades y leyes | D16 |

**Parte B (v0.0.54)**

| Archivo | Qué |
|---|---|
| `mesh/geometry.py`, `docs/malla/entrada.md` | `MeshInput.joints` (`JointInput`) y sus reglas |
| `mesh/pslg.py` | Los tramos de junta y sus semillas |
| `mesh/joints.py` (nuevo) | Los sectores, los extremos, las copias, los elementos junta (`split`) |
| `mesh/mesher.py` | `Mesh.joints`, `Mesh.copies`; las notas |
| `tests/test_mesh_joints_v0054.py` (nuevo) | T, X, puntas, extremos, contornos, T3 y T6, determinismo |

**Parte C (v0.0.55)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py`, `gui/problems.py` | `JointProperty`, `Joint`, `JointNetwork`; la clase de contorno `joint`; sus reglas | D9, D10 |
| `model/regions.py`, `model/cuts.py` | Las juntas fuera de las caras; los cortes | D3 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py` | Versión 10, que lee la 9; la malla con juntas | D9 |
| `model/joints.py` (nuevo), `model/translate.py`, `model/conditions.py`, `model/loads.py` | Las juntas a la malla y al motor; las condiciones sobre las copias; `deciding_values` | D3, D5, D7, regla 12 |
| `model/networks.py` (nuevo) | Las familias paralelas | D10 |
| `model/edit.py`, `api/ops/model.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `joint_property_set`, `joint_property_delete`, `joint_add`, `joint_edit`, `joint_delete`, `joint_network_add`, `joint_network_edit`, `joint_ungroup` | — |
| `results/store.py`, `docs/resultados/formato.md`, `results/joints.py` (nuevo), `results/queries.py`, `api/ops/results.py`, `report/info.py` | Por fase en el `.h5`; `joint_values`; el informe | D8 |
| `tests/test_joints_model_v0055.py` (nuevo) | Lo de cada fila | — |

**Parte D (v0.0.56)**

| Archivo | Qué |
|---|---|
| `gui/dialogs/joints.py` (nuevo) | *Juntas → Propiedades de junta…*, *Junta* (editar) y *Red de juntas…* |
| `gui/canvas`, `gui/main_window.py`, `gui/menus.py` | *Juntas → Añadir junta* (polilínea), *Añadir red de juntas*; desagrupar; el dibujo en cada fase |
| `gui/interpret/joints.py` (nuevo) | *Juntas → Tensiones a lo largo…*: tabla y gráfico, por fase; los pares que deslizan o están abiertos, en el dibujo |
| `gui/i18n/es_*.py` | Las traducciones |
| `tests/test_gui_joints_v0056.py` (nuevo) | Censos, diálogos, herramientas, dibujo, tabla y gráfico |

**Parte E (v0.0.57)**

| Archivo | Qué |
|---|---|
| `validacion/casos/030-…` a `033-…` | `caso.md`, `esperado.json` (T0b) y sus tests |
| `spec/completed/015-juntas/comprobaciones/` | Kirsch proyectado, el plano de debilidad, la ley en el ensayo uniforme, la columna en serie |
| `docs/motor/juntas.md` (nuevo) | La formulación, sus fuentes y el convenio |

## Los casos (D16)

| Caso | Modelo | Esperado | Tolerancia (antes de medir, T0b) |
|---|---|---|---|
| 030, STR-28 | Cuarto de corona a = 4 m, contorno fijo lejano, σv = 8, σh = 4 MPa, E = 5000 MPa, ν = 0.3; junta radial a 32° con kn = ks = 10⁵ y 10⁸ MPa/m | Kirsch proyectado sobre la junta (`comprobaciones/kirsch_junta.py`) | La flexibilidad estimada, en la rígida la malla |
| 031, STR-06 y STR-27 | Columna 5 × 10 m, roca Mohr-Coulomb T6, junta a varias inclinaciones; desplazamiento impuesto arriba | La (3.28) de JCZ y la rotura de la roca (`comprobaciones/plano_debilidad.py`) | La meseta de la reacción |
| 032, JNT-23 | Dos bloques, junta horizontal; el superior con ux impuesto en todos sus nudos; cuatro fases | La ley en forma cerrada (`comprobaciones/corte_uniforme.py`) | Redondeo: es la ley |
| 033, STR-26 | Columnas con una y dos juntas horizontales, presión arriba | JCZ (12.15) en deformación plana | Redondeo: campo uniforme |

## Anomalías que se vigilan (regla 6)

- Que un modelo sin juntas cambie un bit: no debe.
- Que una junta instalada en la primera fase, sin excavación ni cargas, mueva algo: no debe (D5).
- Que la tracción oscile a lo largo de una junta rígida (D2).
- Que la repetición del escalón por la residual no termine.
- Que el reparto en los nudos de un campo no constante deje un desequilibrio apreciable (D5): se
  mide y se dice.
- Que la malla con juntas no sea la misma con la misma entrada.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin juntas, los mismos bits (la suite) | D13 |
| A | Reglas de la entrada, cada una con su sitio | D3, D7, D14 |
| A | El par: cada ley contra su fuente (elástica, los tres modos de Mohr-Coulomb, Barton-Bandis), la tangente contra diferencias finitas | D6, RF-7 |
| A | El elemento: parche (T3 y T6), sólido rígido, simetría, ks = 0 | D2 |
| A | La junta que entra sin mover nada; instalar más tarde; excavar un lado; la residual y la repetición; «desliza desde»; las piezas; el SSR | D5, D7, D11 |
| A | Rust = referencia; regla 7 en el motor | D13 |
| B | La malla: una junta que cruza, una que acaba dentro, T y X, extremos abiertos y cerrados, sobre un contorno de material, T3 y T6, la misma malla dos veces | D3 |
| C | El archivo 9 se lee; el 10 guarda todo; la huella; las reglas; los cortes; las redes; las operaciones con deshacer; el `.h5`; la consulta; el informe; regla 7 | D9, D10, D8 |
| D | Censos de traducción y menús; diálogos; herramientas; dibujo; tabla y gráfico | reglas 2 y 3 |
| E | Casos 030 a 033 en la suite | D16 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| El solver tocado en su sitio más delicado | Sin juntas no corre nada nuevo; la suite entera bit a bit |
| Los alias de nudos por fase en `_stages` (lo más nuevo del motor) | Una junta sin instalar debe dar los mismos números que la malla sin partir: identidad |
| La malla con juntas (semillas, sectores) | Tests de geometría con T, X, puntas y extremos; determinismo; los casos con la malla general |
| Una junta abierta de lado a lado (bloque suelto) | Las piezas o la tangente singular lo dicen, con su nombre |
| Barton-Bandis cerca de σ′ = 0 | El tope φmáx lo hace continuo; la esquina en el origen |
