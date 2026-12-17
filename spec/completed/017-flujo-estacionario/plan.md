# Plan de implementación — Spec 017, flujo FEM estacionario

> **Escrito el 2026-12-08** con D1–D19 de `spec.md` (D2, D3, D4 y D15 elegidas por la
> propietaria). Cuatro partes (D19), **todas en `main`**: el flujo no toca el motor ni `rust/`
> (D16): el motor ya recibe una presión por punto (010). Si una tarea acaba necesitando cambiar
> Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.63**: el modelo del flujo, el archivo (versión 12), la huella, el flujo sobre la
>   malla y sus presiones en el análisis; las identidades y la regla 7.
> - **B, v0.0.64**: el `.h5` del flujo, el catálogo, las consultas (sección, balance, líneas de
>   flujo), las operaciones, *calcular solo el flujo*, la apertura de Slip2D y el informe.
> - **C, v0.0.65**: la ventana.
> - **D, v0.0.66**: los casos 038, 040 y 041 (el 039 cuando llegue la axisimetría del núcleo, D2) y
>   el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan, tareas, la petición a OGR-Core
   (`pedido_ogr_core_flujo.md`) y el plan de desarrollo al día, en un commit propio; los casos 038 a
   041 escritos antes de medir, con `comprobaciones/presa_confinada.py` y `pozo_y_dique.py`, en
   otro.
1. **Parte A.** Primero, que un modelo sin flujo dé los mismos bits (la suite entera). Después el
   flujo sobre la malla, solo, contra sus identidades (Darcy 1D, el campo lineal anisótropo, capas,
   balance, el T6 partido); y sus presiones en el análisis (sin gradiente = nivel freático; la
   columna con flujo vertical).
2. **Parte B.** Lo que se guarda y se consulta del flujo, las operaciones sin Qt y la apertura de
   Slip2D.
3. **Parte C.** La ventana: condiciones, secciones, ajustes, el método y la propiedad hidráulica, y la
   interpretación del flujo.
4. **Parte D.** Los casos con su malla y el cierre.

## Formulación

**El flujo** (el del núcleo, Darcy y continuidad): div(K ∇h) = 0, h = y + p/γw, K el tensor de
permeabilidad del material (Ks, K2/K1 y el ángulo de K1), por kr(ψ) del modelo k(ψ) con ψ la succión
(D4). Galerkin con T3 (`ogr_core.fem.seepage`): Ke = A (∇N)ᵀ K ∇N; Dirichlet por eliminación; la
cara de rezume por conmutación nodal; la superficie libre, la isolínea p = 0.

**La malla del flujo** (D1), por fase:
- los elementos activos de la malla de la fase; un T3 (a, b, c) tal cual;
- un T6 (a, b, c, m_ab, m_bc, m_ca) — el orden de la malla de este programa: el nudo 3 entre 0 y 1,
  el 4 entre 1 y 2, el 5 entre 2 y 0 — en **(a, m_ab, m_ca), (m_ab, b, m_bc), (m_ca, m_bc, c),
  (m_ab, m_bc, m_ca)**, los cuatro antihorarios si lo es el T6;
- **los nudos del flujo** son los de la malla; una copia de una junta se lleva a su nudo original
  (`StoredMesh.copies`); los nudos sin triángulo activo no entran (el núcleo los dejaría sin
  ecuación: se renumeran).
- `target_size` = la media de los lados de los triángulos del flujo (el núcleo lo usa en la banda de
  presión de la cara de rezume, 0.002 h).

**Las condiciones en los nudos** (D5). Por fase, para cada condición que actúa:
- un **tramo**: los nudos de sus segmentos de la geometría (`conditions.segment_nodes`, esquinas e
  intermedios); los lados del flujo a lo largo del tramo, de la cadena de cada segmento
  (`MeshBoundary.nodes` y, con T6, `mids`: cada pieza (u, v) es (u, m) y (m, v));
- un **vértice**: su nudo.
Prioridad: el vértice manda sobre el tramo; una altura (total, de presión, nula) manda sobre una
desconocida y sobre un caudal; dos alturas distintas en un nudo, error. La **infiltración** q (m/s,
positiva hacia dentro) va por lado del flujo (`SegmentBC`, q L / 2 a cada nudo, del núcleo); el
**caudal** Q va al nudo del vértice (`NODAL_FLOW`). La casilla de D3 añade el nudo a la conmutación
del núcleo (`NodeBC(..., seepage_face=True)`; en la infiltración, un `NODAL_FLOW` de valor 0 con la
bandera en cada nudo del tramo). Lo que el núcleo llama altura de presión hp es una altura; p = γw hp.

**La presión en cada punto de integración** (D1, D6): p = γw (h − y), lineal en el sub-triángulo
que contiene el punto: la de sus nudos con las coordenadas baricéntricas del punto (el punto se busca
entre los sub-triángulos de su elemento, el que dé la menor coordenada mayor). **u = máx(p, 0)** en
los materiales `fem`; los puntos con p < 0 se cuentan (D6). El peso saturado de un material `fem`
que lo pide, donde p > 0.

**El caudal por una sección** (D10): la polilínea cortada por los triángulos del flujo (Shapely);
en cada trozo de longitud ℓ con normal n (la tangente girada +90°, a la izquierda del recorrido) y
la velocidad v del triángulo, Σ (v·n) ℓ. Exacto con v constante por triángulo. Un trozo sobre un lado
compartido toma la media de los dos triángulos.

**El balance** (D10): las reacciones del núcleo en los nudos de altura fija (positivas, agua que
entra) más los caudales y las infiltraciones impuestos: entradas, salidas y su suma (≈ 0).

**La columna con flujo vertical** (identidad de D6). Una columna de altura Hc, γ, con h = h_top en la
cara superior y h = h_bot en la inferior: el gradiente es i = (h_top − h_bot)/Hc (hacia abajo si
positivo), p(z) = γw (h(y) − y) lineal, y el equilibrio vertical de la columna da, a la profundidad z
bajo la superficie, σv = γ z (más el agua sobre la cara superior) y σ′v = σv − p. Con flujo hacia
abajo, σ′v = γ′ z + i γw z; hacia arriba, γ′ z − i γw z (z medida desde la cara superior, con el
agua al nivel de la cara superior). Se comprueba contra el motor en elasticidad con el peso desde
cero.

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `ogr_core.fem.seepage` (`UnsaturatedSeepageSolver`), `ogr_core.fem.Mesh`, `seepage_data` (`BCType`, `NodeBC`, `SegmentBC`, `SeepageBoundaryConditions`, `SeepageResult`) | El solver, sus datos y su malla | D1, D3, D4, D9 |
| `ogr_core.hydraulic.HydraulicProperties`, `PermeabilityModel` | Ks, K2/K1, ángulo y k(ψ) | D4, D8 |
| `ogr_core.fem.streamlines` | Las líneas de flujo | D10 |
| `model/conditions.py` (`segment_nodes`), `translate.Context` | Los nudos de un tramo y de un vértice | D5 |
| `model/water.py` (`stage_water`, `has_water`), `translate.to_engine` | La presión y el peso por punto, por fase | D6 |
| `engine/initial_stress.integration_point_coordinates` | Los puntos | D1 |
| `model/model.py` (`SsrArea`, `Condition`), `model/edit.py`, `model/ogr_file.py`, `model/fingerprint.py`, `api/ops/water.py` | Polígonos fuera de la malla, condiciones por fase, ediciones puras, archivo, huella, operaciones del agua | D5, D8, D11, D13 |
| `results/store.py` (grupos opcionales), `results/quantities.py`, `results/queries.py`, `report/info.py`, `translate.deciding_values` | El `.h5`, el catálogo, las consultas, el informe, la regla 12 | D10 |
| `gui/dialogs/hydraulic.py`, `water_settings.py`; la herramienta de las condiciones y la de las áreas del SSR | Los diálogos y el dibujo | D13 |

## Archivos que se tocan

**Parte A (v0.0.63)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py`, `gui/problems.py` | `PORE_FEM`; `Hydraulic` (Ks, K2/K1, ángulo, modelo k(ψ) y sus parámetros, `kr_min`) en `Material.hydraulic`; `FlowCondition` (clase, tramo o vértice, valor por fase, casilla); `FlowSettings` (tolerancia, iteraciones, relajación, tope); `DischargeSection` (polilínea); `Model.flow_conditions`, `Model.flow`, `Model.discharge_sections`; las reglas (`flow`) | D3–D5, D8, D9, D11 |
| `model/ogr_file.py`, `docs/modelo/formato.md` | Versión 12, que lee la 11 | D11 |
| `model/edit.py`, `model/fingerprint.py` | Ediciones puras; la huella con el flujo | D11 |
| `model/flow.py` (nuevo) | La malla del flujo, las condiciones en los nudos, las propiedades, el solver, el resultado por fase y la presión en los puntos | D1, D3–D9, D18 |
| `model/water.py`, `model/translate.py` | El método `fem` en `stage_water`; el flujo de cada fase en `to_engine`; `deciding_values` del flujo | D6, D7, D9, D12 |
| `docs/motor/flujo.md` (nuevo) | La formulación, con sus fuentes | D1, D6 |
| `tests/test_flow_model_v0063.py`, `test_flow_solve_v0063.py`, `test_flow_coupling_v0063.py` (nuevos) | El modelo y el archivo; las identidades del flujo; las presiones en el análisis; la regla 7 | D15 |

**Parte B (v0.0.64)**

| Archivo | Qué | D |
|---|---|---|
| `results/calculate.py`, `results/store.py`, `docs/resultados/formato.md` | El grupo `flow` por fase; *solo el flujo* | D10, D13 |
| `results/quantities.py`, `results/queries.py`, `results/flow.py` (nuevo) | Las magnitudes del flujo; la sección, el balance, las líneas de flujo, la freática | D10 |
| `api/ops/water.py`, `api/registry.py`, `docs/operaciones/catalogo.md` | `flow_condition_set/delete`, `hydraulic_set` con la propiedad hidráulica, `flow_settings`, `discharge_section_set/delete`, `flow_run`, las consultas | D13 |
| `model/import_slip2d.py`, `model/import_messages.py` | La propiedad hidráulica y el método `fem` | D14 |
| `report/info.py`, `model/report_messages.py` | El flujo en el informe (D9, D12, regla 12) | D9, D12 |
| `tests/test_flow_results_v0064.py`, `test_flow_ops_v0064.py`, `test_flow_import_v0064.py` (nuevos) | Lo de cada fila | — |

**Parte C (v0.0.65)**

| Archivo | Qué |
|---|---|
| `gui/menus.py`, `gui/inventory.py`, `gui/i18n/es_*.py` | Las entradas nuevas del menú *Agua*; las traducciones |
| `gui/dialogs/hydraulic.py`, `gui/dialogs/flow.py` (nuevo) | El método `fem` y la propiedad hidráulica; las condiciones y los ajustes del flujo |
| `gui/canvas` | La herramienta de las condiciones del flujo, sus símbolos; las secciones de descarga |
| `gui/interpret` | Las magnitudes, la freática, la cara de rezume, las líneas de flujo, las secciones y el balance |
| `tests/test_gui_flow_v0065.py` (nuevo) | Censos, diálogos, dibujo, interpretación |

**Parte D (v0.0.66)**

| Archivo | Qué |
|---|---|
| `validacion/casos/038-…` a `041-…` | `caso.md`, `esperado.json` (T0b) y sus modelos y estudios |
| `tests/_cases_017.py`, `validacion/banco.py` | Los modelos de los casos; el banco |
| `spec/completed/017-…/comprobaciones/` | Los estudios de malla |
| `tests/test_cases_038_041_v0066.py` (nuevo) | Los casos en la suite |

## Casos (D15)

| Caso | Datos | Lo que decide este programa | Malla |
|---|---|---|---|
| **038**, GW-03 | Rectángulo de 40 × 10 m, A en (0, 0); H = 5 m en x ∈ [0, 8], 0 en x ∈ [20, 40]; el resto impermeable; k = 1e-5 m/s (no cambia h) | Nada: es el problema de la ficha | T3 y T6 graduados, por su estudio |
| **039**, GW-15 | rw = 0.15, re = 40, b = 5 m, H = 16 m en re, Q = 0.125 m³/s como infiltración en la pared, k = 0.002 m/s; axisimetría | La infiltración q = −Q/(2π rw b) (sale) con la casilla desmarcada (D3) | Por su estudio, cuando llegue el núcleo |
| **040**, Charnyi | El dique del test del núcleo: L = 20, alto 12, H1 = 10, H2 = 2 m, k = 1e-5 m/s; altura en las caras bajo el agua, desconocida encima y en la coronación, base impermeable | Gardner, a = 1e4, n = 5, `kr_min` = 1e-8 (la más afilada del test del núcleo) | Por su estudio |
| **041**, SLP-36 | El talud de la ficha en ft, c = 200 psf, φ = 20°, γ = 125 pcf; altura 75 ft en el contorno derecho, presión nula en la llanura del pie, desconocida en el talud y en la coronación | En SI exacto; ψ = φ; E y ν los del 022; γw 62.4 pcf; k = 1e-6 m/s con Gardner afilado; el peso desde cero; la base fija y los lados en x | Por su estudio, como el 022 |

Tolerancias, escritas en cada `caso.md` antes de medir:

- **038, 0.5 % de H** (2.5 cm) en las dos líneas, y **1 %** en el caudal de una sección vertical;
- **039, 0.5 %** en h(r) para r ≥ 0.5 m y el caudal de una sección a 1 % (cuando se mida);
- **040, 5 %** en el caudal, la cota del test del núcleo con esa función, y su sentido: el caudal
  baja hacia el de Charnyi al afilar k(ψ);
- **041**, sin tolerancia: comparación.

## Anomalías que se vigilan (regla 6)

- Que un modelo sin flujo cambie un bit: no debe.
- Que el T6 partido dé otra cosa que un T3 con esos mismos triángulos: no debe (es la misma malla).
- Que el flujo 1D o el campo lineal no salgan exactos a redondeo con T3 y con T6 partido.
- Que la presión de un punto de integración salga de un sub-triángulo que no lo contiene.
- Que el balance no cierre a redondeo en un problema lineal.
- Que el flujo sin gradiente no dé las p del nivel freático horizontal en los puntos (la del flujo es
  lineal en los sub-triángulos; la del nivel, exacta: coinciden si el nivel no corta elementos).
- Que la conmutación de la cara de rezume deje nudos congelados: el resultado lo dice (D9).

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin flujo, los mismos bits (la suite de siempre); un material `fem` sin flujo en la fase, error | D6 |
| A | El modelo: reglas de las condiciones, de la propiedad hidráulica, de los ajustes y de las secciones; el archivo 12 (lee la 11), la huella | D5, D8, D11 |
| A | La malla del flujo: el T6 partido (áreas, orientación, nudos), las copias, la renumeración | D1 |
| A | **Flujo 1D confinado** (T3 y T6): h lineal exacta, v = k Δh/L; **campo lineal con tensor anisótropo y girado**: exacto; **capas** en serie (k armónica) y en paralelo; **balance** | D15 |
| A | Las condiciones: vértice sobre tramo, altura sobre desconocida y caudal, dos alturas, error; la infiltración (q L/2); la casilla | D3, D5 |
| A | Sin altura: se niega (RF-3); un material sin Ks: se niega | D8, D18 |
| A | **Flujo sin gradiente = nivel freático** (p por punto y F del SSR asociado); **columna con flujo vertical**: σ′v frente al equilibrio | D6 |
| A | **Regla 7**: Ks, K2/K1, ángulo, modelo k(ψ) y sus parámetros, `kr_min`, tolerancia, iteraciones, relajación, tope, casilla, γw mueven el número | RF-15 |
| B | El `.h5` del flujo escrito y leído; un `.h5` de la v0.0.62 se lee sin flujo; el catálogo; la sección frente a Q del 1D; el balance; las líneas de flujo en un campo uniforme | D10 |
| B | Las operaciones: argumentos, un paso de deshacer, el censo; *solo el flujo* | D13 |
| B | La apertura de Slip2D: la propiedad hidráulica y el método; *Simple* a constante, dicho | D14 |
| C | Censos de traducción y de menús; diálogos; dibujo; interpretación | reglas 2 y 3 |
| D | Los casos en el banco y en la suite | D15 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| La axisimetría del núcleo no llega | Solo espera el 039; el flujo en axisimetría se niega con su motivo (D2) |
| El solver del núcleo es Python puro en el montaje: lento en mallas grandes | Se mide en el 041; el flujo se resuelve una vez por fase (D7) |
| La superficie libre depende de k(ψ), que las fichas no dan | El 040 con una función fija; el 041, comparación |
| Los puntos singulares de GW-03 (B y C) | La tolerancia se mide en las líneas 1-1 y 2-2, lejos de ellos, con el estudio de malla |
| Un formato nuevo (versión 12) | La 11 se sigue leyendo; los modelos de los casos se leen y se reescriben en el censo |
