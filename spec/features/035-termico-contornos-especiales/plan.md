# Plan — Spec 035, contornos térmicos especiales

> **Escrito el 2026-12-16** con D1–D30 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo: las
> fórmulas con su fuente o su deducción, los módulos y el orden.

SS09 es Saito y Šimůnek (2009); SSM06, Saito, Šimůnek y Mohanty (2006); FAO, Allen et al. (1998, cap.
3); TM, TM 5-852-6 (1988); Z&T, Zienkiewicz y Taylor (2000, vol. 1). Todas en
`Bibliografia/13_Termico_y_cambio_de_fase/` salvo Z&T (la 01), con sus páginas en el `00_LEEME.md`.

## Formulación

### La junta que aísla (D3–D6)

El contacto: q = h_j (T⁻ − T⁺) a través de la junta, de la cara − a la +. Es la convección de Z&T (ec.
7.7b) con la otra cara como medio; en la forma débil, por cada cara, ∫N_i h_j (T_i^cara − T^otra) dS:

    K_j = h_j [[M, −M], [−M, M]],   M = ∫ Nᵀ N dS (la de la convección de la 029, × 2πr en axisimetría)

sobre los nudos (−, +) de cada elemento de junta (los dos o tres de cada cara, en el orden de
`loads.side_nodes`; las dos caras tienen las mismas coordenadas). Va en `conduction()`: cualquier
solver lo lleva. Sus columnas suman cero: el balance no cambia de forma (029, D19).

**Los nudos del calor** (D5): unión de conjuntos sobre los pares (minus[i], plus[i]) de cada elemento de
junta **que no aísla** en la fase; el representante, el menor. Los elementos de junta de las interfaces y
los pilotes, siempre unidos (como hoy). Sin juntas que aíslen: cada copia se une a su original por los
pares de sus elementos de junta, y el representante (el menor) es el original, que tiene el número
menor (las copias se añaden al final de la malla: `Split`): **los mismos nudos que `canonical_nodes`**
(se comprueba en la suite con juntas en cruz y redes).

**Comprobación** (`comprobaciones/juntas_y_factor_n.txt`, §1): dos capas en serie, q = ΔT/(L₁/k₁ + 1/h_j
+ L₂/k₂); el prototipo de elementos lineales con el contacto da todos los nudos al redondeo, y las
columnas de K suman cero.

### El factor n (D9)

TM §2-4: n = índice de la superficie / índice del aire, grados-día bajo (o sobre) 32 °F = 0 °C. Se impone
en cada instante T_s = n_t T_a (T_a > 0) o n_f T_a (T_a ≤ 0), T_a el valor por su función. Como n > 0 no
cambia el signo, min(n T_a, 0) = n min(T_a, 0) en cada instante y el índice de cada estación es n veces
el del aire **a cualquier cuadratura** (comprobación §2). En el motor, `Fixed.n_freezing/n_thawing`; con
los dos a 1, el mismo número (`_imposed`).

### La convección con h variable y el termosifón (D12, D13)

h(t) = h × función(t). La matriz de la convección ya no es constante: `convection_at(t, working)`. **El
método θ** con K variable en el paso (Z&T ec. 18.13 con K(t)):

    (C/Δt + θ K₁) a₁ = (C/Δt − (1 − θ) K₀) a₀ + θ f₁ + (1 − θ) f₀

K₀ y K₁, la conducción con la convección al principio y al final del paso; el balance de la convección,
Δt Σ[θ(f_c1 − H₁a₁) + (1 − θ)(f_c0 − H₀a₀)], y el residuo de las filas con las dos K: la identidad sigue.
Con h constante el código de antes (los mismos bits). **La entalpía** (Euler implícito): H₁ en t₁.

**El termosifón**: los lados de una condición `thermosyphon` son convecciones con su `device`; al
principio de cada paso, `working(t, T)`: trabaja si T_aire(t) ≤ T_máx y T̄ − T_aire(t) ≥ ΔT, T̄ =
Σ∫N T dS/Σ∫N dS sobre sus lados. Mientras no trabaja, h = 0 en el paso entero. Se cuenta por aparato:
los pasos en que trabajó y el calor por sus lados (Δt con su θ). En un estacionario se niega.

### El balance superficial (D15–D22)

SS09 ec. (1) con G = Rn − H − LE (Rn, G hacia abajo; H, LE hacia arriba), ecs. (8), (15), (49), (40)–(41)
y SSM06 para L_w; todas las temperaturas en kelvin **solo** en σT⁴ y en Ri (D16, `KELVIN = 273.15`):

    G = (1 − α)S + ε_s ε_a σ T_a,K⁴ − ε_s σ T_s,K⁴ − C_a (T_s − T_a)/r_a − ρ_w L_w(T_s) E
    r_a = r_aa ψ,  r_aa = ln((z_r − d + z_H)/z_H) ln((z_r − d + z_m)/z_m)/(u k²),  k = 0.41
    Ri = g (z_r − d)(T_a − T_s)/(T_a,K u²),  ψ = (1 − 10 Ri)⁻¹ (Ri < 0), 1 + 10 Ri (Ri > 0)
    L_w = 2.501·10⁶ − 2369.2 T_s (J/kg; T en °C)

σ = 5.67·10⁻⁸ (SS09 ec. 14), g = 9.81, ρ_w de los ajustes (033). Con u = 0, sin H.

**S calculada** (FAO ecs. 21–25, 34–35): J = J₀ + t/86 400 (sin redondear: la fórmula admite J real),
R_a en MJ/m²/día, R_s = (a_s + b_s n/N) R_a, en W/m² ×10⁶/86 400; ω_s = arccos(acotado a [−1, 1]); con
|φ| > 55° se avisa. **Comprobación** §1: ejemplos 8–10 (32.19, 11.67 h, R_a = 25.11, N = 10.90 h, R_s =
14.46).

**El Picard (D20)**: en cada pasada, cada lado del balance es una convección con

    h = ε_s σ T̄_K³ + C_a/r_a(T̄),   h T_m = (1 − α)S + ε_s ε_a σT_a,K⁴ − ε_s σ T̄_K³ · 273.15 + (C_a/r_a) T_a − ρ_w L_w(T̄) E

(es G = h(T_m − T_s) con T_s⁴ ≈ T̄³ T_s y r_a y L_w de T̄): exacto en el punto fijo. T̄, la media del lado
en la pasada anterior. Va en el estacionario (Picard ya existe para k(T)), en el método θ (el final del
paso iterado, el principio con lo suyo) y en la entalpía (dentro de su Picard). Lo que no converge, para
y se dice. **La partida «surface»** del balance: Δt Σ[θ(f_s1 − H_s1 a₁) + (1 − θ)(f_s0 − H_s0 a₀)].

**Comprobación** §2–3 (la columna estacionaria de k = 1.5, L = 10 m, T_b = 2 °C, el clima de 091): T_s =
17.9233977 °C neutral y 15.2370499 °C con Richardson; el Picard del programa converge en 17 y 33 pasadas
con tolerancia 10⁻⁴ °C y deja 2·10⁻⁵ y 3·10⁻⁵ °C; con 10⁻⁸, 2·10⁻⁹ y 6·10⁻⁸ °C (50 pasadas).

### La rejilla y la estática (D7, D8, D10, D11)

`ScatteredField(points, method)` del núcleo, una por rejilla, evaluada en cada nudo de los elementos del
material. El campo dado: por elemento, el de su material (rejilla → su valor en cada nudo; temperatura
propia; la del modelo); en un nudo, la media de sus elementos (029, D6). Con TIN, un nudo fuera de la
envolvente toma el método secundario del núcleo: se dice (cuántos nudos). **La estática**: cada fase, el
campo dado con los materiales de la fase; el resultado es un `StageThermal` sin `ThermalResult` del motor
(converged, sin balance), con sus campos de elemento (gradiente y flujo de la temperatura dada, con k si
el material la da; si no, NaN) y la nota «static».

## Las comprobaciones (T1)

- `comprobaciones/juntas_y_factor_n.py` (§1 la junta, §2 el factor n).
- `comprobaciones/balance_superficial.py` (§1 FAO-56, §2 la columna, §3 el Picard).

## Los módulos

- **`engine/reference/thermal.py`**: `Fixed.n_freezing/n_thawing`, `Convection.h_function/device`,
  `Thermosyphon`, `Contact`, `Climate`, `SurfaceSide`; `Assembly`: `_contacts`, `convection_at`,
  `working`, `device_heat`, `surface_at`; los tres solvers; `ThermalResult.devices`. Sin nada nuevo, el
  mismo camino (los mismos bits). `climate.py` (nuevo, en `engine/reference`): el FAO-56 y el balance en
  un punto, funciones puras (regla 8).
- **`model/model.py`**: `JointProperty.insulation/conductance`, `TemperatureGrid`, `Climate`,
  `ThermalProperty.grid`, `ThermalSettings.static`, `ThermalCondition.n_freezing/n_thawing/h_function/
  maximum/difference/climate`, los kinds `thermosyphon` y `surface_balance`; `Model.temperature_grids`,
  `Model.climates`.
- **`model/thermal.py`**: las reglas, los nudos del calor (D5), los contactos, el campo dado, la
  estática, los termosifones y los climas al motor; las notas.
- **`model/ogr_file.py`**: la versión 34; **`model/fingerprint.py`**: la huella.
- **`api/ops/thermal.py`** y `api/ops/model.py` (la junta): las operaciones.
- **`report`**, `results/thermal.py`: lo dicho y el balance.
- **`gui/dialogs/thermal.py`**, `gui/dialogs/joints.py`: la ventana.

## Los casos (D26)

Sus tolerancias, de las comprobaciones, **antes de medir**:

- **090**: la columna de 1 × 3 m, dos capas (L₁ = 2 m, k₁ = 2; L₂ = 1 m, k₂ = 0.5 W/m °C), una junta
  horizontal en y = 2 m de h_j = 1 W/m² °C; 0 °C abajo y 10 °C arriba; **T3, malla mapeada 1 × 30**.
  Estacionario: **|T − exacta| ≤ 10⁻⁹ °C** en todos los nudos (la exacta es lineal a trozos: el
  prototipo, 3.6·10⁻¹⁵) y el flujo 2.5 W/m² a 10⁻⁹. Con «perfect»: cada capa a su extremo, ≤ 10⁻⁹. Un
  transitorio de 30 días desde 0 °C (ρc = 2·10⁶), 300 pasos: **|T − referencia| ≤ 0.0256 °C**. *Corregido
  antes de medir* (la primera redacción pedía 10⁻⁶ frente a un prototipo «con el mismo método», y la malla
  de T3 mapeada con la capacidad concentrada no es una de una dimensión): la referencia es la de una
  dimensión convergida y la tolerancia, cinco veces el error del prototipo de una dimensión a la
  discretización del caso (`comprobaciones/caso_090_transitorio.txt`).
- **091**: la columna de 1 × 10 m, k = 1.5, 2 °C en la base, el clima de la comprobación §2 en la
  superficie (S calculada del FAO-56 a 65° N el día 180 con n/N = 0.6), **T3, 1 × 10**; estacionario con
  tolerancia de Picard 10⁻⁹ °C y 200 pasadas: **|T_s − 15.2370498749| ≤ 10⁻⁶ °C** (Richardson) y
  **|T_s − 17.9233977351| ≤ 10⁻⁶ °C** (neutral); el flujo G a 10⁻⁵ W/m².

## Orden

A (motor) → B (modelo, archivo, resultados, operaciones) → C (ventana) → D (casos, cierre), cada parte con
la suite entera en verde antes de su commit (AGENTS.md).
