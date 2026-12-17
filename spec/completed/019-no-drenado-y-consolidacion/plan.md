# Plan de implementación — Spec 019, no drenado y consolidación acoplada

> **Escrito el 2026-12-11** con D1–D20 de `spec.md`. Cuatro partes (D20), **todas en `main`**:
> el acoplamiento se monta en Python para las dos variantes y no toca `rust/` (D1). Si una tarea
> acaba necesitando Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.74**: el motor: `engine/reference/coupling.py`, `solve_stage` con la estructura del
>   acoplamiento y el paso de tiempo, `analysis.py` (los grados de presión de cada fase, el exceso
>   que pasa de una fase a otra, el congelado, los contornos), la entrada y sus reglas; las
>   identidades y la regla 7 del motor; `docs/motor/consolidacion.md`.
> - **B, v0.0.75**: el modelo (drenaje, n, Kw, consolidación, θ), el archivo 14, la traducción
>   (tiempos, permeabilidad, contornos drenantes), el `.h5` (exceso y presión total), las consultas,
>   las operaciones, el informe.
> - **C, v0.0.76**: la ventana.
> - **D, v0.0.77**: los casos 048 a 051 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit; los casos 048 a 051
   escritos antes de medir, con sus soluciones en `comprobaciones/` (comprobadas con diferencias
   finitas), en otro.
1. **Parte A.** Primero, que un modelo sin acoplamiento dé los mismos bits (la suite entera).
   Después la columna edométrica (no drenado con Kw, la serie de Terzaghi en una malla corta), el
   largo plazo y las identidades entre caminos.
2. **Parte B.** Lo que el usuario define y lo que se guarda, sin Qt.
3. **Parte C.** La ventana.
4. **Parte D.** Los casos con su malla y su paso, y el cierre.

## Formulación (D2–D4)

Convenio (D9): tracción positiva; p, el exceso y la presión de la fase, positivos en compresión;
σ = σ′ − (pₛ + pₑ) m.

**Por elemento acoplado** (T6 de desplazamiento, presión lineal en las esquinas, D3), con la regla
del elemento (los puntos y los pesos de `solver.integration_points`, que ya llevan 2π r en
axisimetría):

- Np = (L1, L2, L3) en el punto; ∇Np = J⁻¹ (∂Np/∂ξ, ∂Np/∂η), con ∂Np/∂ξ = (−1, 1, 0) y
  ∂Np/∂η = (−1, 0, 1) (L1 = 1 − ξ − η, L2 = ξ, L3 = η) y J el del T6 (`element_t6.jacobian`);
- mᵀB: en deformación plana, la fila de u_a es ∂N_a/∂x y la de v_a, ∂N_a/∂y; en axisimetría, la
  de u_a suma N_a/r (εθ);
- **Q** (12 × 3) = Σ_g w_g (mᵀB)ᵀ Npᵀ; **H** (3 × 3) = Σ_g w_g ∇Npᵀ (k/γw) ∇Np, con
  k = R diag(k1, k2) Rᵀ (k1 = Ks, k2 = K2/K1 · Ks, R el giro del ángulo de K1); **S** (3 × 3) =
  Σ_g w_g Np (1/M) Npᵀ, 1/M = n/Kw (0 sin Kw).

**El sistema de un escalón** (de tₙ a tₙ₊₁ = tₙ + Δt; Δt = (λ₁ − λ₀) T, T la duración de la fase y
λ los factores del escalón; Δt = 0 en una fase estática): incógnitas Δu y Δp desde el estado
convergido del inicio del escalón.

- fuerzas internas del acoplamiento, filas u: −Q (pₙ + Δp); filas p:
  −[Qᵀ Δu + S Δp + Δt H (pₙ + θ Δp)];
- objetivo de las filas p: 0 (sin caudal del exceso, D18);
- jacobiano: [[K_T, −Q], [−Qᵀ, −(S + θ Δt H)]], simétrico si K_T lo es (de Borst 2017, ec. 36:
  la continuidad multiplicada por −1).

En el inicio de la fase se toma Δt = 0 para las fuerzas internas de partida: sus filas p son nulas y
la carga de la fase no las incluye. En la iteración 0 de cada escalón las filas p dan el desequilibrio
Δt H pₙ, que es lo que disipa.

**Lo que cambia en `solve_stage`** (con `Model.coupling` y `duration`; sin ellos, nada):

- `_Structures` añade el acoplamiento (estado: las presiones de sus grados al inicio del escalón);
- el Δt de cada escalón se fija antes de su iteración 0; con Δt > 0 la matriz se monta y factoriza
  en cada iteración (la elástica guardada es la de Δt = 0);
- la factorización, siempre SuperLU (D1);
- `scale`: el máximo de la carga de la fase y de ‖Q p₀‖ en los grados libres (D12);
- sin búsqueda lineal ni camino regularizado (D12), lo que hace `analysis.py` al llamarlo.

**Lo que cambia en `analysis.py`** (con `coupled` el conjunto de elementos acoplados de la fase, D6):

- los grados de presión: uno por nudo de esquina de un elemento acoplado (raíz de las copias de las
  juntas no instaladas), después de los de los bulones; los drenantes (D8) sujetos; los que pasan a
  drenar con exceso, impuestos a −pₑ en el primer escalón (`imposed_at_start`);
- el exceso por nudo (`excess_nodes`) y por punto (`excess_points`) viaja de fase en fase; un elemento
  acoplado toma el de sus nudos; uno activo no acoplado conserva el de sus puntos y su fuerza,
  ∫Bᵀ m pₑ, se suma a la carga de la fase (D6);
- la fase de consolidación no se salta por tener los datos de la anterior (D12);
- el resultado: `excess_nodes`, `excess_points` y la presión total por punto (D11).

## Lo que se reutiliza

| De dónde | Qué | Para qué |
|---|---|---|
| `engine/reference/solver.py` (`integration_points`, `_Structures`, `solve_stage`) | Los puntos, el bucle de Newton, las particiones | D1, D4 |
| `engine/reference/element_t6.py` (`jacobian`) | ∇Np | D3 |
| `engine/analysis.py` (grados, piezas, cargas, `pore_force`) | La fase | D5, D6, D8 |
| `model/flow.py` (las condiciones por tramo y vértice) | Los contornos drenantes | D8 |
| `model/model.py` `Hydraulic` (ks, K2/K1, ángulo) | La permeabilidad | D10 |
| `model/translate.py`, `model/ogr_file.py`, `results/store.py`, `report/info.py`, `api/ops` | Lo de siempre | D15, D16 |

## Archivos que se tocan

**Parte A (v0.0.74)**

| Archivo | Qué | D |
|---|---|---|
| `engine/reference/coupling.py` (nuevo) | `SystemCoupling`, `Coupling` (matrices de elemento, patrón, actualización) | D2–D4 |
| `engine/reference/solver.py` | `Model.coupling`; la estructura; `duration`; el Δt por escalón; SuperLU; la escala | D1, D4, D12 |
| `engine/model.py` | `Material.permeability`, `storage`, `undrained`; `Stage.duration`, `drained`, `theta`; `EngineModel.water_unit_weight`; reglas | D5–D8, D13 |
| `engine/analysis.py` | Los grados de presión, el exceso, el congelado, el resultado | D5–D8, D11, D12 |
| `docs/motor/consolidacion.md` (nuevo), `docs/motor/entrada.md` | El acoplamiento | — |
| `tests/test_coupling_engine_v0074.py` (nuevo) | Identidades, regla 7, Rust = referencia | D17 |

**Parte B (v0.0.75)**

| Archivo | Qué | D |
|---|---|---|
| `model/model.py` | `Material.drainage`, `porosity`, `fluid_bulk`; `Stage.consolidation`; `SolverSettings.theta`; reglas | D5–D7, D15 |
| `model/ogr_file.py`, `docs/modelo/formato.md`, `model/fingerprint.py`, `model/edit.py` | Versión 14; la huella; las ediciones | D15 |
| `model/translate.py` | Tiempos y duraciones; la permeabilidad y 1/M; los contornos drenantes; los escalones de una fase de consolidación; lo que se niega; `consolidation_values` | D4–D8, D14 |
| `results/store.py`, `results/quantities.py`, `results/queries.py`, `docs/resultados/formato.md` | El exceso; la presión total; la magnitud nueva | D11 |
| `api/ops/*.py`, `docs/operaciones/catalogo.md` | Los argumentos nuevos | D15 |
| `report/info.py`, `model/report_messages.py` | La consolidación en el informe | D11, D12 |
| `tests/test_consolidation_model_v0075.py` (nuevo) | El modelo, el archivo, la traducción, los resultados | — |

**Parte C (v0.0.76)**: los diálogos del agua del material, de las fases y de los ajustes; la
interpretación; `gui/i18n/es_*.py`; `tests/test_gui_consolidation_v0076.py`.

**Parte D (v0.0.77)**: `validacion/casos/048-…` a `051-…`; `tests/_cases_019.py`;
`spec/completed/019-…/comprobaciones/`; `tests/test_cases_048_051_v0077.py`.

## Casos (D17)

| Caso | Datos | Lo que decide este programa | Malla y paso |
|---|---|---|---|
| **048**, CON-01 | Columna de 10 m, E = 200, ν = 0.3, k = 0.01 m/s, γw = 9.81 (cv = 0.2744) | q0 = 1 kPa; la anchura, 1 m; la carga instantánea (una fase estática no drenada) en lugar de la rampa; fases de consolidación hasta Tv = 1e-4, 1e-3, 1e-2, 1e-1 y 1; agua incompresible | Por su estudio |
| **049**, CON-02 | a = 1.25 m, espesor 1 m, E = 200, ν = 0.3, k = 1e-4 m/s | Media capa por simetría (x ≥ 0); la placa, una región elástica muy rígida sobre una junta elástica de ks = 0; q = 1 kPa; agua incompresible | Por su estudio |
| **050**, CON-04 | a = 2, b = 4 m, E′ = 200, ν′ = 0, c′ = 1, φ′ = 30°, ψ = 0, k = 0.01 | La franja de 0.1 m con rodillos arriba y abajo; drenan r = a y r = b; el no drenado por fases estáticas no drenadas; el drenado por fases estáticas drenadas; las rampas rápida y lenta, identidades | Por su estudio |
| **051**, CON-05 | Capa de 16 × 8 m, E′ = 200, ν′ = 0.3, c′ = 1, φ′ = 20°, ψ = 0 | La semianchura de la zapata, 1 m; la zapata flexible por fases estáticas no drenadas | Por su estudio, desde la malla del 008 |

Tolerancias, escritas en cada `caso.md` antes de medir:

- **048**: 1 % de q0 en p a lo largo del eje en cada Tv; 0.01 en U (absoluto) en cada Tv;
- **049**: 1 % de q en p en el centro y a lo largo de la línea media en cada instante;
- **050**: no drenado, 2 % en la presión de la curva de Hill en cada punto convergido y la última
  fase convergida dentro del 3 % por debajo del colapso 2 cu ln 2; drenado, 1 % en el tramo
  elástico y el colapso dentro del ±5 %; las rampas, 2 % de su límite;
- **051**: la carga de colapso, dentro de ±5 % de (2 + π) c′ cos φ′ (la banda de la variante (b) del
  caso 008).

## Anomalías que se vigilan (regla 6)

- Que un modelo sin acoplamiento cambie un bit: no debe.
- Que la consolidación larga no llegue al drenado.
- Que una fase de consolidación con k = 0 no dé la estática no drenada.
- Que el exceso inicial de la columna edométrica no sea q/(1 + n Eoed/Kw).
- Que la presión oscile en el primer paso corto (con θ = 1 no debe).
- Que Rust y la referencia den otra cosa en una fase acoplada.

## Estrategia de pruebas

| Parte | Test | Invariante |
|---|---|---|
| A | Sin acoplamiento, los mismos bits (la suite de siempre) | D1 |
| A | Matrices de elemento: Q de un campo de desplazamientos lineal = ∫εv Np; H de un campo lineal = el caudal; S = (1/M) ∫Np Npᵀ | D2, D3 |
| A | Columna edométrica: instantáneo con Kw = q/(1 + n Eoed/Kw); incompresible = q; Terzaghi en una malla corta; el largo plazo = drenado | D2, D4, D7 |
| A | Consolidación con k = 0 = estática no drenada; Rust = referencia; θ, Kw, n, k, duración y drenaje mueven el número; T3 negado; juntas plásticas negadas | D3–D8, D13 |
| B | El modelo (reglas, archivo 14 que lee el 13, huella), la traducción (tiempos, contornos, permeabilidad), el `.h5` con el exceso, las operaciones, el informe | D5–D16 |
| C | Censos de traducción y de menús; diálogos; interpretación | reglas 2 y 3 |
| D | Los casos en la suite | D17 |

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas en `tasks.md`.

## Riesgos

| Riesgo | Cómo se detecta o se acota |
|---|---|
| La matriz acoplada sin factorizar bien (punto de silla) | SuperLU con pivote; la parcela con todo impuesto, como caso límite (D19) |
| El primer paso corto de CON-01 | θ = 1 y el estudio del paso; las isócronas de Tv = 1e-4 con malla graduada |
| La placa de Mandel (junta y región rígida) | Se compara la presión, que no depende de la placa si es rígida y lisa; kn y la rigidez de la placa se barren |
| El colapso no drenado depende de la malla (051) | La banda del 008(b) y la malla de su estudio |
| El tiempo de cálculo en Python (Q, H y S por elemento) | Matrices de elemento montadas una vez por fase, con NumPy |
