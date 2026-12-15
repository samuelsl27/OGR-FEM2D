# Plan — Spec 029, conducción de calor

> **Escrito el 2026-12-15** con D1–D26 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> las fórmulas con su fuente o su deducción, los módulos y el orden.

ZT es Zienkiewicz y Taylor (2000, vol. 1); JCZ, Jaeger, Cook y Zimmerman (2007).

## Formulación

### La ecuación y su forma débil

El flujo de calor (ZT 7.5, Fourier): **q = −k∇T**, con k el tensor de conductividad; el balance (ZT 7.2,
JCZ 7.137) con la capacidad volumétrica ρc y la fuente Q (W/m³):

    ρc ∂T/∂t = −∇ᵀq + Q = ∇ᵀ(k∇T) + Q

**El tensor** (ZT 7.8 y Fig. 7.1): k₁ en la dirección que forma el ángulo β con x (antihorario) y
k₂ = (k₂/k₁)·k₁ en la perpendicular:

    k_xx = k₁ cos²β + k₂ sen²β,  k_yy = k₁ sen²β + k₂ cos²β,  k_xy = (k₁ − k₂) senβ cosβ

**El contorno** (ZT 7.7): la temperatura dada en Γ_T; en el resto, el flujo **que entra** q_in
(W/m²: el convenio de D13) y la convección hacia un medio a T_m, que mete h(T_m − T). ZT escribe el
flujo **saliente**, q_n = q̄ + αφ: con q̄ = −q_in − hT_m y α = h es lo mismo. La forma débil (ZT 7.12)
y Galerkin (ZT 7.16) dan, con a las temperaturas de los nudos:

    K = ∫ ∇Nᵀ k ∇N dΩ + ∫_Γ h NᵀN dΓ
    f = ∫ Nᵀ Q dΩ + ∫_Γ Nᵀ q_in dΓ + ∫_Γ Nᵀ h T_m dΓ + (flujos en vértices)

y **K a = f** en el estacionario. **La conversión del convenio está aquí, una vez** (`thermal.py`):
el motor recibe q_in y lo usa tal cual; nada más en el programa cambia el signo.

**La axisimetría** (ZT §5.2, como el motor tensional): x es el radio; todas las integrales, sobre el
anillo entero, con 2πr; un flujo en un vértice se da para el anillo entero (W), como las cargas
puntuales (002, D2).

**El flujo en un elemento** (ZT 7.18): q = −k ∇N a, en su centro (D21).

### El transitorio (ZT 17.8–17.10 y 18.13)

    C ȧ + K a = f,      C = ∫ ρc NᵀN dΩ

(ZT escribe C ȧ + K a + f = 0, con f del otro lado: el signo de f es el único cambio). **La
capacidad es la masa de la 028 con ρc en lugar de ρ** (`dynamics.element_masses`, exacta: la regla de
grado 5 en triángulos, 3 × 3 en cuadriláteros; la concentrada, la diagonal escalada). **El método θ**
(ZT 18.13 con f lineal en el paso, 18.15):

    (C/Δt + θK) a₊ = (C/Δt − (1 − θ)K) a + θ f₊ + (1 − θ) f

estable sin condición con θ ≥ ½ (ZT pág. 501), de orden 1 con θ = 1 y 2 con θ = ½ (pág. 500). Las
temperaturas impuestas, en a₊ (su valor al final del paso).

**Los pasos de una fase** (D11): n pasos que suman su duración T, cada uno r veces el anterior:
Δt₁ = T(r − 1)/(rⁿ − 1) (con r = 1, T/n).

### k(T): Picard (D15)

k₁ en cada punto de integración, de la tabla con la temperatura del punto (N a), lineal entre puntos
de la tabla y constante fuera. En el estacionario, K(a⁽ⁱ⁾) a⁽ⁱ⁺¹⁾ = f hasta |a⁽ⁱ⁺¹⁾ − a⁽ⁱ⁾|∞ <
tolerancia; en el transitorio, K evaluada en a_θ = θa₊ + (1 − θ)a, en las dos K del paso (ZT §18.3:
el mismo θ). Sin tabla, una sola solución por paso.

### El balance (D19)

Sumando todas las filas del sistema completo (con las de los nudos de temperatura impuesta, cuyo
residuo R es el calor que entra por ellos): en K la parte de conducción suma 0 por columnas (∑_a ∇N_a
= 0), así que

    1ᵀC (a₊ − a)/Δt = 1ᵀR_θ + ∫h(T_m − T)_θ dΓ + ∫q_in dΓ + ∫Q dΩ + flujos en vértices

y **el calor almacenado en la fase**, 1ᵀC(a_fin − a_inicio), es la suma en los pasos de Δt por cada
término. Es una **identidad a redondeo** (la del test), en el esquema que sea; en el estacionario,
el lado izquierdo es 0.

### La cota de la capacidad consistente (deducida; RF-9)

En una dimensión, con elementos lineales de lado e: C = ρce/6 [2 1; 1 2], K = k/e [1 −1; −1 1].
Un término fuera de la diagonal de C/Δt + θK es ρce/(6Δt) − θk/e; **es ≤ 0** (la matriz es una M-matriz
y el paso no crea máximos nuevos) si

    Δt ≥ ρc e²/(6kθ)

Es la ec. 1.17 de T12 (Bergheau y Fortunier 2008, sin leer). Con la concentrada ese término es −θk/e
siempre: no hay cota. **El aviso**: el primer paso de una fase menor que la cota de su elemento más
desfavorable, con e su lado más corto (una estima de una dimensión: se dice así).

### Las referencias de los casos y de las identidades

En `tests/_thermal_029.py`; contrastadas por separado en `comprobaciones/conduccion_1d.py`.

- **JCZ (7.144)**: el semiespacio con la superficie subida ΔT en t = 0, ΔT erfc[z/(4αt)^½].
- **El flujo en el extremo (076)**: F = −k ∂T/∂z cumple la misma ecuación (se deriva la ecuación en
  z), con F(0, t) = q y F = 0 en t = 0: por (7.144), F = q erfc[z/(4αt)^½]. Como T → 0 lejos,
  T = (1/k)∫_z^∞ F dξ = (q/k)(4αt)^½ ierfc[z/(4αt)^½], ierfc u = e^(−u²)/√π − u erfc u. Con k = α
  = q = 1 es la ec. 3.1 de la ficha. Comprobada contra la cuadratura de ∫ erfc a 10⁻¹².
- **La superficie convectiva (077)**: lo que entra por la superficie, −k ∂T/∂z(0) = h(T_m − T(0)).
  Con w = T − (k/h) ∂T/∂z: w cumple la ecuación, w(0, t) = T_m, w(z, 0) = T_i (la inicial es
  uniforme): por (7.144), w = T_i + (T_m − T_i) erfc[z/(4αt)^½]. T − (k/h)T′ = w con T acotada da
  T(z) = H∫_z^∞ e^(−H(ξ−z)) w(ξ) dξ, H = h/k, y en la superficie, con ∫₀^∞ e^(−Hξ) erfc(ξ/a) dξ =
  [1 − e^(H²a²/4) erfc(Ha/2)]/H (a = 2(αt)^½): **T(0) = T_i + (T_m − T_i)[1 − e^(H²αt) erfc(H(αt)^½)]**.
  Comprobada contra la cuadratura a 10⁻¹². El perfil entero, erfc(Z) − e^(Hz+H²αt) erfc(Z + H(αt)^½),
  Z = z/(2(αt)^½), escrito con erfcx para que no desborde.
- **La placa (075)**: T − T_l = (T_s − T_l) ∑_{n impar} (4/nπ) sen(nπx) senh(nπy)/senh(nπ) (separación
  de variables; 4/nπ son los coeficientes del seno de una constante). **El centro, por superposición**,
  (T_s + 3T_l)/4. **La malla de 8 T3**: en un triángulo rectángulo el término de K entre los dos nudos
  del lado opuesto al ángulo recto es k cot(90°)/2 = 0: el nudo central queda con la estrella de cinco
  puntos, 4T₅ = T₂ + T₄ + T₆ + T₈.
- **El cilindro hueco**: (1/r)(r T′)′ = 0 da T = A ln r + B.
- **La placa con fuente**: −kT″ = Q con T(0) = T(L) = 0 da Qx(L − x)/2k, cuadrática: exacta con T6 y Q8.

## Parte A — v0.0.130: el motor

- `engine/reference/thermal.py` (nuevo): `ThermalSystem` (nudos, elementos por tipo, conductividad
  por elemento —k₁, k₂/k₁, ángulo y tabla—, ρc, Q, axisimetría; temperaturas impuestas, flujos en
  nudos, lados con flujo y lados con convección, cada uno con su función del tiempo de la 028);
  `conductivity_matrix`, `capacity_matrix` (la masa de la 028), `side_vectors`; `steady` y
  `transient` (el método θ, los pasos que crecen, Picard, el balance, la cota, las historias por un
  `observe`), `ThermalResult`; `element_flux` (gradiente y flujo en el centro) y `temperature_at`.
- `docs/motor/termico.md`.
- Tests: `test_thermal_v0130.py`.

## Parte B — v0.0.131: el modelo, el archivo, los resultados y las operaciones

- `model/model.py`: `ThermalProperty` (en `Material.thermal`), `ThermalCondition`, `HeatSection`,
  `ThermalSettings` (`Model.thermal`); `Model.thermal_conditions`, `Model.heat_sections`; las reglas
  `thermal`. `model/thermal.py` (nuevo): la traducción de cada fase al `ThermalSystem` (los nudos de
  los tramos y vértices, como `conditions.py` y `flow.py`; las copias de una junta, un nudo), la
  secuencia de fases y la condición inicial.
- `model/ogr_file.py` (26), `fingerprint.py`, `edit.py`, `translate.deciding_values`,
  `report_messages.py`, `report/info.py`; `docs/modelo/formato.md`.
- `results/store.py`: `/stages/NNNN/thermal`; `results/thermal.py` (nuevo): el catálogo, la vista
  (`ThermalView`), la sección, el balance, las historias; `results/calculate.py`; `docs/resultados/formato.md`.
- `api/ops/thermal.py` (nuevo): las operaciones del modelo y `thermal_run`.
- Tests: `test_thermal_model_v0131.py`, `test_thermal_results_v0131.py`.

## Parte C — v0.0.132: la ventana

- `gui/menus.py` (Térmico), `gui/dialogs/thermal.py`, `gui/canvas/marks.py`, `gui/main_window.py`,
  la interpretación (las magnitudes, la sección, el balance), `gui/i18n/es_*.py`.
- Tests: `test_gui_thermal_v0132.py`; la lista por componente de la guía.

## Parte D — v0.0.133: los casos y el cierre

- `validacion/casos/075` a `077`: los modelos, la medida y sus tests (`tests/_case_075_077.py`,
  `tests/test_cases_075_077_v0133.py`); las fichas; «Los RF, uno a uno»; el plan de desarrollo.

## Riesgos

| Riesgo | Qué se hace |
|---|---|
| Tocar `calculate` mueve lo de siempre | Todo cuelga de `Model.thermal.enabled`; la suite entera compara los bits; la huella, sin cambio sin térmico |
| Muchos pasos, lentos | Con k constante y Δt repetido la matriz se factoriza una vez; los pasos que crecen refactorizan: se mide |
| El T6 con capacidad consistente y pasos pequeños oscila | El aviso de RF-9; la concentrada como opción |
| La malla graduada de 077 | La mapeada por regiones apiladas, con sus divisiones (la misma que el prototipo) |
