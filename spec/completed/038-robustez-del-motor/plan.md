# Plan — Spec 038, robustez del motor

> **Escrito el 2026-12-17** y **rehecho el 2026-12-29** con el código de la v0.0.183 y lo medido en T1 (`spec.md`,
> «Adaptación al empezar»). El qué y el porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos y
> el orden.

dSN es de Souza Neto, Perić y Owen (2008); C07, Clausen (2007, tesis; página = PDF − 14); Z&T, Zienkiewicz y Taylor
(2000). Convenio del motor: tracción positiva (regla 10).

## Formulación

### La vuelta al vértice con cualquier ψ (D2)

dSN (8.81)–(8.83) con c constante (plasticidad perfecta):

    p_apex = c cot φ,    Δε_v^p = (p_trial − p_apex) / K,    σ = p_apex (1, 1, 1)

La región del vértice es lo que queda cuando fallan el plano y las dos aristas (dSN, pág. 301, paso 5; C07 §5.1.4,
tabla 5.1), y no cambia con ψ. Solo se niega con φ = 0. La deformación plástica es Δε^p = D⁻¹(σ_trial − σ): su parte
volumétrica es la de la (8.82) y la desviadora, s_trial / 2G.

### La rigidez del vértice (D3)

C07, ecs. (8.5)–(8.8), en ejes principales:

    a = σ_trial − σ = D Δε^p,    D_Koiter = D − a aᵀ / (Δε^pᵀ a),    D_apex = D_Koiter / α,    α = 1500

En principales `a` no tiene parte tangencial, así que el término de corte es el elástico, G/α. Se gira a los ejes x-y
con el mismo término que el resto de la tangente (dSN §8.2.4, apéndice A.3). Si `a` es nulo (una prueba justo en el
vértice), la rigidez es nula. En la referencia (`apex_stiffness`), en Rust con el mismo nombre y en la variante NumPy.

### El recuento (RF-4)

`mohr_coulomb.apex_without_dilatancy(leyes, tensiones, estados, modos)` sobre el resultado convergido. `StageOutcome` lo
lleva; el `.h5`, como atributo opcional de la fase (los archivos viejos se leen con 0, y el formato no sube); la API, el
informe y la ventana de resultados lo dicen cuando no es 0.

### Rust sin pánicos (D9, D11)

- `partial_cmp(..).unwrap()` pasa a `total_cmp`. La entrada no finita se busca antes de integrar, en `compiled.py` y en
  la frontera de `lib.rs`: da el índice del punto, y `StateUpdateError` dice su elemento y su punto.
- Cada `#[pyfunction]` envuelve su cuerpo en `std::panic::catch_unwind(AssertUnwindSafe(..))` y el `Err` pasa a
  `PyRuntimeError` con el mensaje. Una función oculta, `_panic_for_the_tests`, lo prueba.
- `Cargo.toml`, a la versión del programa del último cambio en `rust/`; `m.add("__version__", env!("CARGO_PKG_VERSION"))`.

### La rigidez elástica en Rust (D13, D10)

`stiffness(...)` en `lib.rs`: Σ_p Bᵀ D B w_p por elemento, con el B de deformación plana o axisimétrica que ya usa
`internal_forces`. Devuelve las matrices de los elementos en el mismo orden que hoy monta Python, y el patrón disperso no
cambia. La variante la ofrece y `solver.stiffness` la usa cuando la tiene.

### El Q8 con 3 × 3 (D15)

`quadrature.rule_for(nudos, análisis)` elige hoy la regla. Pasa a recibir también la integración del modelo, y todo el
que supone el número de puntos lo pide por ahí: `engine/analysis.py`, `dynamic.py`, `model.py`, `solver.py`,
`mesh/checks.py`, `model/thermal.py` y `results/recovery.py`. `coupling.py` es solo de T6. Se guarda en los ajustes de la
malla, con la reducida por defecto.

### La reproducción (D21–D31)

- **D21**: `reached` y `smallest` a 0 en `trial` y en quien los convierta con `float`, cuando la fase no aceptó ningún
  incremento.
- **D22**: los problemas de un rechazo, como diccionarios antes de salir del proceso. Lo del núcleo ya está escrito en el
  pedido, sin enviar.
- **D23**: casar el corte con un vértice a menos de una tolerancia relativa al tamaño del modelo (`model/cuts.py`), y la
  semilla de la región lejos de sus lados (`mesh/pslg.py`).
- **D24**: un test recorre los rechazos del arranque y pide que la validación los dé antes.
- **D25**: la marca de rotura local, con lo que dé Griffiths y Lane (1999).
- **D27**: el residuo de una fase lineal se mide contra el redondeo de sus rigideces, o se resuelve de una vez.
- **D28, D31**: el motivo de cada ensayo, en su fila, y los dos avisos junto al factor.
- **D29**: la asignación por fase, guardada como tal con una sola fase.

## Módulos

| Parte | Archivos |
|---|---|
| A (v0.0.184) | `engine/reference/mohr_coulomb.py`, `rust/src/mohr_coulomb.rs`, `poc/vectorized.py`, `engine/compiled.py`, `engine/analysis.py`, `results/store.py`, `api/ops/results.py`, `report/info.py`, `gui/interpret/window.py`, `gui/i18n/`, `docs/motor/` |
| B (v0.0.185) | `rust/src/*.rs`, `rust/Cargo.toml`, `engine/compiled.py`, `AGENTS.md` |
| C (v0.0.185) | `rust/src/lib.rs`, `engine/compiled.py`, `engine/reference/solver.py`, `quadrature.py`, `engine/model.py`, `mesh/`, `model/`, `gui/`, `gui/i18n/` |
| D (v0.0.186) | `validacion/casos/054-…`, `comprobaciones/`, `docs/motor/` |
| E (v0.0.186) | `engine/strength_reduction.py`, `results/`, `api/`, `model/cuts.py`, `mesh/pslg.py`, `model/`, `gui/`, `spec/pendientes.md` |

## Riesgos

- **Los casos con ψ = 0 que hoy convergen** no deberían moverse: si ningún punto llega al vértice, nada cambia. La suite
  lo dice. Un caso que cambie se reporta antes de tocar nada (regla 6).
- **El 054 con c = 0** (D8): si sale de su tolerancia, se dice y no se ajusta.
- **El Q8 con 9 puntos** toca cada sitio que cuenta puntos. La identidad con la regla de 2 × 2 en los casos de hoy, y la
  parcela con las dos, son la red.
- **D25 y D31** podrían pedir un umbral. Sin fuente no se inventa: se dice el dato y no el juicio.
