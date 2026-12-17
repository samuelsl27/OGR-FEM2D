# Plan — Spec 026, Hardening Soil

> **Escrito el 2026-12-14** con D1–D26 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> los módulos, las fórmulas en el convenio del motor y el orden.

## Formulación (en tracción positiva; las fuentes en compresión positiva)

Tensiones principales ordenadas s_a ≥ s_b ≥ s_c (etiquetas 0, 1, 2 de la prueba ordenada); σ1 = −s_c,
σ2 = −s_b, σ3 = −s_a. c cot φ = cc; σ3* = cc − s_a; f(σ3*) = (máx(σ3*, s_min)/(p_ref + cc))^m.

| Mecanismo | Función (en tensión) | Flujo | Endurecimiento | Fuente |
|---|---|---|---|---|
| Cono, plano (i, j) | [2q/E_i − (2q/E_ur + γ^p)(1 − q/q_a)] · E_ur,n, q = s_i − s_j, q_a = 2 sin φ/(1 − sin φ) σ3*/R_f, E_i = E_i^ref f, E_ur = E_ur^ref f | ½(1 + sin ψm) e_i − ½(1 − sin ψm) e_j | dγ^p = dλ | Benz 7.15–7.19, 7.22; Schanz 4.34–4.41 |
| Rotura, plano (i, j) | ½(s_i − s_j) + ½(s_i + s_j) sin φ − c cos φ | ½(1 + sin ψ) e_i − ½(1 − sin ψ) e_j | dγ^p = dλ (D6) | Schanz 4.37, pág. 87 |
| Casquete, orden (x, y, z) | √(q̃²/α² + p²) − p_p, q̃ = s_x/δ − (1/δ − 1) s_y − s_z, p = −(s_a + s_b + s_c)/3 | su gradiente | dp_p = H f(σ3*) dλ p/p_eq | Schanz 4.71–4.74; Benz 7.20–7.25 |
| Tracción, k | s_k − mín(σ_t, cc) | e_k | — | Benz 7.87 |

sin ψm = máx(0, (sin φm − sin φcs)/(1 − sin φm sin φcs)), sin φm = (s_a − s_c)/(2cc − s_a − s_c),
sin φcs = (sin φ − sin ψ)/(1 − sin φ sin ψ), 1/δ = (3 + sin φ)/(3 − sin φ), H = K_s/(K_s/K_c − 1),
K_s = E_ur^ref/(3(1 − 2ν)).

Planos de esquina: (0, 2) el principal; (1, 2) para s_a = s_b (compresión triaxial); (0, 1) para
s_b = s_c (extensión). El casquete: (0, 1, 2), (1, 0, 2) y (0, 2, 1).

**El escalón** (D5): E_ur,n de la tensión del principio; la prueba s_tr; para un conjunto A, las
incógnitas x = (s, λ_A) y R(x) = [s − s_tr + D Σ λ_k m_k(s); f_k(s, γ^p(λ), p_p(s, λ))]; Newton con
J por el paso complejo (h = 10⁻³⁰) y mitades; tres arranques (la prueba, la tensión del principio,
el último resuelto). Válido si λ ≥ 0, todo mecanismo inactivo ≤ 0 y el orden se conserva. La
tangente: P = (J⁻¹)[0:3, 0:3] (con `lstsq` si las esquinas dejan λ sin unicidad: la parte de la
tensión es única), y `mohr_coulomb._tangent` con la elástica del principio.

**La calibración** (D7, `engine/hardening_soil_calibration.py`): x = (ln E_i^ref, ln α, ln(K_s/K_c
− 1)), F(x) = (ln E_50(x)/E_50^ref, ln E_oed(x)/E_oed^ref, K_0(x) − K_0^nc); Newton con el jacobiano
por diferencias, desde E_i = 2E_50/(2 − R_f), α = 1, K_s/K_c = 2, con mitades si el ensayo falla.
E_50: el punto del banco, axisimetría, σ0 = −p_ref, OCR 1, lateral −p_ref, axial en tensión hasta
−(p_ref + q_f/2) en 50 y 100 escalones, extrapolado (Richardson, primer orden). E_oed y K_0: un
escalón de 10⁻⁹ desde (−K0 p_ref, −p_ref, −K0 p_ref, 0) con la marca 0 (el estado inicial de D8):
la tangente consistente, E_oed = T_zz,z, K_0 = T_r,z/T_zz,z.

## Parte A — v0.0.110: el motor

- `engine/reference/hardening_soil.py`: la ley (hecha en el prototipo), `hardening_soil_problems`.
- `engine/reference/laws.py`: `CAP`, `FAILURE`.
- `engine/interface.py`: `HARDENING_SOIL = 10`, `PYTHON_ONLY`, la nota de la fila.
- `engine/reference/solver.py`: `LAWS`.
- `engine/model.py`: `VALIDATED` (T6 y Q8, PS y AXI), las reglas `hardening_soil` (parámetros,
  acoplamiento, valores por punto, SSR).
- `engine/reference/reduction.py`: el rechazo (la regla lo para antes).
- `engine/hardening_soil_calibration.py`: `calibrate`, `e50`, `oedometer`.
- Tests: `test_hardening_soil_engine_v0110.py` (la hipérbola, la isótropa, la tangente contra
  diferencias en estados al azar en PS y AXI, el signo, el estado inicial y sus errores, cada
  parámetro mal dado, la regla 7 de cada parámetro, la calibración que devuelve sus datos, las
  reglas del motor, un modelo pequeño con el solver).
- `docs/motor/leyes.md`, `entrada.md`.

## Parte B — v0.0.111: el modelo, el archivo, los resultados

- `model/model.py`: `HARDENING_SOIL`, los campos `hs_*`, `LAW_PARAMETERS`, `DEFAULTED_PARAMETERS`,
  las comprobaciones, `hardening_soil_law(mat)` (con la calibración en caché por los datos),
  la regla del modelo (variaciones, no drenado, consolidación, SSR).
- `model/translate.py`: la ley y «lo que decide» (los internos, s_min, K_0^nc, R_f, p_ref).
- `model/ogr_file.py`: versión 22; `docs/modelo/formato.md`.
- `model/report_messages.py`, `report/info.py`: la ley en el informe con su fuente y su caso; los
  puntos por región.
- `api/ops/model.py`: `material_set` con la ley; el catálogo.
- `results/quantities.py`, `results/queries.py`: `hs_gamma`, `hs_pp`, `hs_phim`.
- `results/strength.py`: la rotura de Mohr-Coulomb.
- `tests/_format.py` y los tests que miran la versión del archivo.
- Tests: `test_hardening_soil_model_v0111.py`.

## Parte C — v0.0.112: la ventana

- `gui/dialogs/materials.py`: la página de Hardening Soil (los datos, la calibración calculada o
  dada, con los internos calculados mostrados), la fuente y el caso (RF-2).
- `gui/interpret/window.py`: las regiones del modo y las magnitudes.
- `gui/i18n/es_*.py`, `gui/problems.py`.
- Tests: `test_gui_hardening_soil_v0112.py`; la lista por componente de la guía.

## Parte D — v0.0.113: el caso y el cierre

- `validacion/casos/068-ensayos-hardening-soil/` (`caso.md`, `esperado.json`), escrito en T0b.
- `tests/_hardening_soil_026.py` (las referencias en forma cerrada, sin el programa),
  `tests/_case_068.py`, `tests/test_case_068_v0113.py`.
- `spec/completed/026-…/comprobaciones/`: los internos de Benz (F) y Hostun (G).
- Fichas: `VER-CNS-01` y `EJ-EXC-01`, su «Seguimiento».
- `plan_de_desarrollo.md`, `Bibliografia/00_LEEME.md` (hecho), el changelog.
