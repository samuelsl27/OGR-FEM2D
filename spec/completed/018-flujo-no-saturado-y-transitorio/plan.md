# Plan de implementación — Spec 018, no saturado y transitorio

> **Escrito el 2026-12-09** con D1–D20 de `spec.md` (D3, D4, D9 y D17 elegidas por la
> propietaria). Cuatro partes (D20), **todas en `main`**: ni el transitorio ni la succión tocan el
> motor ni `rust/` (D1): el motor ya recibe una presión por punto (010). Si una tarea acaba
> necesitando cambiar Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.69**: el modelo (tiempo de las fases, transitorio, retención, mv, χ), el archivo
>   (versión 13), la huella, el transitorio en `model/flow.py`, χ en `model/water.py`; las
>   identidades y la regla 7.
> - **B, v0.0.70**: el `.h5` del transitorio, θ y Sr en el catálogo, el tiempo en la historia, las
>   operaciones, la apertura de Slip2D y el informe.
> - **C, v0.0.71**: la ventana.
> - **D, v0.0.72**: los casos 042 a 047 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan, tareas y el hallazgo para OGR-Core
   (`pedido_ogr_core_018.md`) en un commit propio; los casos 042 a 047 escritos antes de medir, con
   sus soluciones en `comprobaciones/` (comprobadas con diferencias finitas), en otro.
1. **Parte A.** Primero, que un modelo sin transitorio ni χ dé los mismos bits (la suite entera).
   Después el transitorio, solo, contra sus identidades; y χ contra su fórmula en un punto y en una
   columna.
2. **Parte B.** Lo que se guarda y se consulta, las operaciones sin Qt, la apertura y el informe.
3. **Parte C.** La ventana.
4. **Parte D.** Los casos con su malla y su paso, y el cierre.

## Formulación

**El transitorio** (el del núcleo; D2): la ecuación de Richards en forma mixta,
∂W(P)/∂t = div(K kr(ψ) ∇h), h = y + P, con W = θ(−P) para P < 0 (retención, D3) y θs + Ss P para
P ≥ 0, Ss = γw mv (D4). Euler implícito con masa concentrada y el Picard modificado de Celia et
al. (1990), en el núcleo.

**Por fase** (D2), con t(−1) = 0:
- el dominio: la malla del flujo de la fase (017, D1); la misma lista de elementos activos en todas;
- el solver: `TransientSeepageSolver(core_mesh, props_k, γw, relaxation, max_iterations, tolerance,
  max_node_switches, time_steps, max_picard)`, con las propiedades de los materiales de la fase k
  (`props_k`, Ss incluido);
- k = 0 y campo inicial estacionario: `solve_transient([TransientStage(t0, bcs0)])` sin campo
  inicial (el núcleo calcula el estacionario de bcs0 y lo hace evolucionar t0; con t0 = 0, la fase
  es ese estacionario: su resultado, el `initial_result` del núcleo, con velocidades y reacciones);
- k = 0 con altura de presión inicial P0: el campo h = y + P0 en todos los nudos, y
  `solve_transient([TransientStage(t0, bcs0)], initial_head=h)` (t0 > 0);
- k > 0: `solve_transient([TransientStage(t(k) − t(k−1), bcs_k)], initial_head=h(k−1))`;
- el campo del final de la fase pasa a la siguiente.

**La presión que recibe el motor** (D8), en un punto de un material `fem` con presión del flujo p:
- p ≥ 0: p (y su peso saturado, como la 017);
- p < 0 y χ «ninguno»: 0 (cortada y contada, la 017);
- p < 0 con χ: χ(s) p, con s = −p (kPa) y ψ = s/γw (m); θ = θr + (θs − θr)[1 + (αψ)ⁿ]^(−m),
  Sr = θ/θs, Se = (θ − θr)/(θs − θr):
  - Bishop (1959): χ = Sr;
  - Bolzon et al. (1996): χ = Se;
  - Gudehus (1995): χ = Sr (2 − Sr);
  - Khalili et al. (2004): χ = (s/se)^(−0.55) si s > se, 1 si s ≤ se.

En el convenio del motor (σ = σ′ − p m, tracción positiva) eso es la σ′ = σ − χu de Bishop en
compresión positiva (D8). Se comprueba en una columna con el nivel freático: σ′v(z) = σv(z) − χ p(z)
con p = γw (h − y).

**θ y Sr por triángulo** (D14): la retención del material del triángulo en la presión de su centro
(la media de sus tres nudos, lineal en él).

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `ogr_core.fem.seepage.TransientSeepageSolver`, `TransientStage` | El transitorio | D2, D5, D13 |
| `ogr_core.hydraulic.HydraulicProperties` (`water_content`, `specific_storage`, `wc_alpha`) | La retención y el almacenamiento | D3, D4, D9, D14 |
| `model/flow.py` (la malla, las condiciones, `core_properties`, `StageFlow`) | El flujo de cada fase | D2 |
| `model/water.py` (`stage_water`) | La presión de cada punto | D8 |
| `model/ogr_file.py`, `model/edit.py`, `model/fingerprint.py`, `api/ops/flow.py`, `api/ops/water.py`, `api/ops/model.py` | Archivo, ediciones, huella, operaciones | D15 |
| `results/flow.py`, `results/store.py`, `results/queries.history`, `report/info.py`, `translate.flow_values` | Lo que se guarda, consulta y dice | D13, D14 |
| `gui/dialogs/flow.py`, el diálogo de las fases, el del agua del material | La ventana | D15 |

## Archivos que se tocan

**Parte A (v0.0.69)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py` | `Stage.time`; `FlowSettings` (transient, initial, initial_pressure_head, time_steps, step_iterations); `Hydraulic` (wc_sat, wc_res, wc_alpha, wc_n, mv); `Material` (chi, chi_se); `CHI_METHODS`, `FLOW_INITIALS`; sus reglas | D2–D5, D9 |
| `model/ogr_file.py`, `docs/modelo/formato.md` | Versión 13, que lee la 12 | D15 |
| `model/edit.py`, `model/fingerprint.py` | Ediciones puras (el tiempo de una fase); la huella | D15 |
| `model/suction.py` (nuevo) | θ, Sr, Se y los cuatro χ, puros | D8, D9 |
| `model/flow.py` | `core_properties` con la retención y Ss; el transitorio por fase; lo que falta en un transitorio | D2–D5, D13, D19 |
| `model/water.py`, `model/translate.py` | χ·p en los materiales `fem` con χ; `flow_values` del transitorio y de χ | D8, D12 |
| `docs/motor/flujo.md` | El transitorio y la succión, con sus fuentes | D2–D9 |
| `tests/test_transient_model_v0069.py`, `test_transient_flow_v0069.py`, `test_suction_v0069.py` (nuevos) | El modelo y el archivo; las identidades del transitorio; χ en un punto y en la columna; la regla 7 | D17 |

**Parte B (v0.0.70)**

| Archivo | Qué | D |
|---|---|---|
| `results/flow.py`, `results/store.py`, `docs/resultados/formato.md` | El tiempo y el agua por fase; θ y Sr | D13, D14 |
| `results/queries.py` | El tiempo de cada fase en la historia | D14 |
| `api/ops/flow.py`, `api/ops/water.py`, `api/ops/model.py`, `docs/operaciones/catalogo.md` | Los argumentos nuevos; el tiempo de una fase | D15 |
| `model/import_slip2d.py`, `model/import_messages.py` | La retención y mv; las etapas que no vienen | D16 |
| `report/info.py`, `model/report_messages.py` | El transitorio y χ en el informe | D13 |
| `tests/test_transient_results_v0070.py` (nuevo) | Lo de cada fila | — |

**Parte C (v0.0.71)**

| Archivo | Qué |
|---|---|
| `gui/dialogs/flow.py`, el diálogo de las fases y el del agua del material | Transitorio, retención, mv, χ, el tiempo |
| `gui/interpret` | θ y Sr; el tiempo de la fase |
| `gui/i18n/es_*.py` | Las traducciones |
| `tests/test_gui_transient_v0071.py` (nuevo) | Censos, diálogos, interpretación |

**Parte D (v0.0.72)**

| Archivo | Qué |
|---|---|
| `validacion/casos/042-…` a `047-…` | `caso.md`, `esperado.json` (T0b) y sus modelos y estudios |
| `tests/_cases_018.py` | Los modelos de los casos |
| `spec/completed/018-…/comprobaciones/` | Las soluciones y los estudios de malla y de paso |
| `tests/test_cases_042_047_v0072.py` (nuevo) | Los casos en la suite |

## Casos (D17)

| Caso | Datos | Lo que decide este programa | Malla y paso |
|---|---|---|---|
| **042**, GW-14 | Columna de 1 m, Ks = 1e-7 m/s, α = 1 1/m, q = ±1e-8 m/s arriba, altura 0 en la base | La anchura (0.05 m); la tabla de dos puntos (D7), s1 = 50 kPa | Por su estudio |
| **043**, GW-17 | Columna de 1 m, k = 1e-5 m/s, mv = 0.01 1/kPa, P0 = 100 m; caso 1, h dada arriba y abajo; caso 2, solo arriba | γw = 9.81; la retención (no se lee: todo saturado), la de CON-09; una fase por tiempo de la ficha | Por su estudio |
| **044**, GW-18 | Columna de 1 m, k y mv 1 y 10, P0 = 1000 m, drenada arriba | γw = 1 (el del caso); las tres configuraciones | Por su estudio |
| **045**, GW-23 | Acuífero de 100 × 5 ft, k = 4 ft/h, mv = 0.1 ft²/lb, γw = 62.4 lb/ft³ (D = 0.641 ft²/h), en SI | El acuífero bajo la cota 0 (todo saturado); el borde derecho con la altura inicial; caso 1, h0 = 0; caso 2, la fase 1 estacionaria con 5 ft | Por su estudio |
| **046**, CON-09 | Columna de 1 × 2 m, E = 1e4, ν = 0.2, γ = 20, el nivel freático a media altura, α = 2.24, n = 2.286, θs = 0.36, θr = 0, se = 5 kPa | El peso (20, la estimación de la ficha); el flujo con h = 0 en la base (hidrostático); el peso desde cero | Por su estudio |
| **047**, SLP-67 | La presa de Huang y Jia (2009), cuatro estados | k, la retención y mv, elegidos y dichos; el desembalse instantáneo al pie | Por su estudio, como el 041 |

Tolerancias, escritas en cada `caso.md` antes de medir:

- **042, 1 %** del valor de la cara superior en la altura de presión a lo largo de la columna;
- **043, 1 %** de u0 en ue/u0 a lo largo de la columna en cada tiempo de la ficha;
- **044, 1 %** de u0, como el 043 (mismo elemento y mismo esquema);
- **045, 1 %** de ΔH en h(x) para x ≤ 50 ft en cada tiempo de la ficha;
- **046, 1 %** del mayor σ′v de la columna en σ′v a lo largo de ella, con cada χ y sin χ;
- **047**, sin tolerancia: comparación.

## Anomalías que se vigilan (regla 6)

- Que un modelo sin transitorio ni χ cambie un bit: no debe.
- Que el transitorio largo no tienda al estacionario de la 017.
- Que mv = 0 no dé el estacionario en cada fase.
- Que el cambio del agua de una fase de un solo paso no sea el caudal neto por el `dt`.
- Que χ = 1 (todo saturado) cambie algo.
- Que un nudo entre dos materiales dé otro almacenamiento que la suma de sus elementos (el hallazgo
  de `_node_props`): se mide en el 044.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin transitorio ni χ, los mismos bits (la suite de siempre) | D1 |
| A | El modelo: reglas del tiempo, de los ajustes, de la retención, de mv y de χ; el archivo 13 (lee la 12), la huella | D2–D5, D9, D15 |
| A | El transitorio: el largo tiende al estacionario; mv = 0 = estacionario; el balance de un paso; la difusión 1D frente a erfc; los tiempos que no crecen, el dominio que cambia, la retención y mv que faltan, negados | D2, D5, D13, D19 |
| A | χ en un punto contra su fórmula (cada uno); la columna de Bishop; χ en un material que no es `fem`, regla | D8, D9 |
| A | **Regla 7**: tiempo, transitorio, campo inicial, pasos, iteraciones por paso, θs, θr, α, n, mv, χ, se mueven el número | RF-10 |
| B | El `.h5` con el tiempo y el agua; un `.h5` de la v0.0.68 se lee; θ y Sr; la historia con el tiempo; las operaciones; la apertura; el informe | D13–D16 |
| C | Censos de traducción y de menús; diálogos; interpretación | reglas 2 y 3 |
| D | Los casos en el banco y en la suite | D17 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| El transitorio del núcleo es Python puro: lento con muchos pasos | Los casos fijan su paso; la relajación 1 en los casos lineales (todo saturado), dicha |
| El hallazgo de `_node_props` en el 044 | Se mide con la malla; si no cumple, se pide a OGR-Core con la medida |
| SLP-67 sin datos hidráulicos | Comparación, con los datos elegidos a la vista |
| Un formato nuevo (versión 13) | La 12 se sigue leyendo; los modelos de los casos se reescriben en el censo |
