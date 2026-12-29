# Plan — Spec 038, robustez del motor

> **Escrito el 2026-12-17**, con D1–D20 de `spec.md`, aprobadas por la propietaria. El qué y el porqué, en la
> spec; aquí, el cómo: las fórmulas con su fuente, los módulos y el orden.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, numeradas al abrir la spec
> (v0.0.N…, spec D19), y el cómo de la propuesta D31 (al final).

dSN es de Souza Neto, Perić y Owen (2008); C07, Clausen (2007, tesis; página = PDF − 14); L96, Lourenço (1996);
Z&T, Zienkiewicz y Taylor (2000). Convenio del motor: tracción positiva (regla 10).

## Formulación

### La vuelta al vértice con ψ = 0 (D2)

dSN (8.82)–(8.83) con c constante (plasticidad perfecta):

    p_apex = c cot φ,    Δε_v^p = (p_trial − p_apex) / K,    σ = p_apex (1, 1, 1)

La región del vértice es lo que queda cuando fallan el plano y las dos aristas (dSN, pág. 301, paso 5; C07 §5.1.4,
Tabla 5.1), y no cambia con ψ. Para el estado del punto (la deformación plástica acumulada, que lleva el
resultado), Δε^p = D⁻¹(σ_trial − σ) en principales: una deformación volumétrica pura de Δε_v^p / 3 en cada
dirección, como hoy con ψ > 0. La marca de la región (`Region::Apex`) ya existe. Lo nuevo es una marca «sin
dilatancia» para el recuento de RF-4, que el punto lleva en su modo.

### La rigidez del vértice (D3)

C07 ecs. (8.5)–(8.8), en principales (3 × 3, o 4 × 4 en axisimetría con la dirección circunferencial):

    a = D Δε^p,    D_Koiter = D − a aᵀ / (Δε^pᵀ a),    D_apex = D_Koiter / α,    α = 15 000

Con Δε^p volumétrico puro (el del vértice), a = 3K Δε_v^p / 3 (1, 1, 1) y D_Koiter es la rigidez elástica sin
su parte volumétrica: el módulo de corte en todas las direcciones desviadoras. Se rota a x-y con el mismo
término de rotación del par en el plano que el resto de la tangente (dSN §8.2.4, Apéndice A.3). Si
Δε^pᵀ a ≤ TOLERANCE · escala, D_apex = 0, como hoy. **En la referencia y en Rust, con los mismos nombres**
(spec 001, T16).

### La esquina de la junta (D5)

L96 (4.33): σ = σ_t, |τ| = c − σ_t tan φ. Con D = diag(kn, ks) y el salto plástico del paso
Δd^p = D⁻¹(t_trial − t):

    a = D Δd^p,    D_corner = (D − a aᵀ / (Δd^pᵀ a)) / α

con la misma α, y lo mismo en la esquina de Barton-Bandis en tracción. `LawResult.tangent` deja de ser `_ZERO`
cuando Δd^p ≠ 0. Las juntas solo están en la referencia (015, D13): no se toca Rust.

### Rust sin pánicos (D9, D11)

- `mohr_coulomb.rs`: `partial_cmp(..).unwrap()` pasa a `total_cmp`, y la comprobación de que todo es finito va
  a la entrada de `update` y `update_axisymmetric`, que si no lo es da `ReturnMappingError`. El `failed` de
  `lib.rs` ya lleva el elemento y el punto a `StateUpdateError` (`compiled.py`).
- `lib.rs`: cada `#[pyfunction]` envuelve su cuerpo en `std::panic::catch_unwind(AssertUnwindSafe(..))`, y el
  `Err` pasa a `PyRuntimeError`.
- `Cargo.toml` a 0.0.N (la versión de la parte A; el borrador decía 0.0.179, ya usada), y
  `m.add("__version__", env!("CARGO_PKG_VERSION"))`.

### La rigidez elástica en Rust (D13)

Una función nueva `elastic_stiffness(dndx, dndy, weight, d_rows, element_of_point, pattern)` que devuelve los
valores en el patrón disperso que hoy monta Python. Es Σ_p Bᵀ D B w_p, con el B de deformación plana o
axisimétrica que ya usa `internal_forces`. La llamada se sustituye en `RustVariant.prepare`, detrás de la misma
interfaz que la referencia.

### El Q8 con 3 × 3 (D15)

`quadrature.GAUSS_3X3` ya existe (la masa de la 028). La malla lleva la regla elegida; `element_q8` la toma, y el
número de puntos por elemento pasa a 9. Todo lo que hoy supone `per` puntos fijos lo lee de la malla: es la misma
lista de la 036 (`stage_load`, `pore_force`, `initial_balance`, el dinámico, las presiones por punto). T10 la
repasa con `grep` antes de tocar nada.

## Módulos

| Parte | Archivos |
|---|---|
| A (v0.0.N) | `engine/reference/mohr_coulomb.py`, `rust/src/mohr_coulomb.rs`, `rust/src/lib.rs`, `engine/reference/joint.py`, `engine/analysis.py` (recuento), `results/`, `report/`, `docs/motor/convergencia.md`, `docs/motor/juntas.md` |
| B (v0.0.N+1) | `rust/src/*.rs`, `rust/Cargo.toml`, `engine/compiled.py`, `AGENTS.md` |
| C (v0.0.N+2) | `rust/src/lib.rs` (+ un módulo nuevo), `engine/compiled.py`, `engine/reference/element_q8.py`, `quadrature.py`, `mesh/`, `gui/` (ajustes de la malla), `gui/i18n/` |
| D (v0.0.N+3) | `validacion/casos/054-…`, `spec/features/038-…/comprobaciones/`, `docs/motor/`, `spec/pendientes.md` |

## Riesgos

- **D3 con α fija** puede no ayudar en todas las mallas (C07 lo advierte). Si T1 enseña un caso en el que α =
  15 000 converge peor que ∞, se para y se reporta.
- **D2 cambia tests que hoy exigen el rechazo**: `test_mohr_coulomb_v001.py`, `test_numpy_variant_v001.py`,
  `test_mohr_coulomb_tangent_v001.py`, `test_benchmark_v001.py` y `test_rust_variant_v001.py`. Pasan a exigir el
  vértice, con su número. Los de Drucker-Prager y Hoek-Brown no cambian (D4).
- **Los casos con ψ = 0 que hoy convergen** no deberían moverse: si ningún punto llega al vértice, nada cambia. La
  suite lo dice. Un caso que cambie se reporta antes de tocar nada (regla 6).
- **Recompilar** (`maturin develop --release`) con LTO fat tarda varios minutos, y se hace una vez por parte.

## Completado con la reproducción terminada (2026-12-29, sin aprobar)

N es la versión siguiente a la que tenga `main` el día que se abra la sesión que resuelve la spec (D19). La parte E
es la v0.0.N+4; si va antes de la A, es la v0.0.N y las demás corren una.

### El motivo de cada ensayo que falla (D31, REP-31)

- **Lo que hay** (v0.0.182, leído):
  - `NotConvergedError` sale en la última iteración permitida (`engine/reference/solver.py:2074–2075`) con `history`,
    el residuo relativo de cada iteración.
  - `trial` (`engine/strength_reduction.py:458–466`) solo guarda `type(err).__name__` en el texto de `Row.failure`.
- **El cómo propuesto**:
  - `Row` gana un campo con el motivo, sacado de la clase del error: el tope de iteraciones (`NotConvergedError`), un
    punto (`StateUpdateError`), la tangente (`SingularTangentError`), la búsqueda lineal (`LineSearchError`) o el
    camino regularizado (`RegularizedPathError`). El texto de hoy se queda.
  - El resultado del SSR mira el motivo del ensayo que cierra el intervalo crítico (el menor factor que no converge).
    Si es el tope, el aviso lleva el `max_iterations` de la fase.
  - El campo nuevo va en el `.h5` y en la tabla de ensayos. Si cambia el formato, sube su versión, y los archivos
    viejos se leen con el motivo vacío.
  - La tendencia del residuo (si bajaba al llegar al tope) **no se programa sin fuente** (T34).
- **Archivos**: `engine/strength_reduction.py`, `results/` (la tabla del SSR y el `.h5`), `report/`, `gui/i18n/` (el
  aviso, con su traducción) y `docs/motor/convergencia.md`.
- **Riesgo**: el criterio de la tendencia es lo único que podría pedir un umbral. Si T34 no encuentra fuente, el
  motivo se queda en la clase del error.
