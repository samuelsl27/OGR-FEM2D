# Plan — Spec 036, juntas con agua; XFEM con agua, consolidación y dinámico

> **Escrito el 2026-12-16** con D1–D22 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo: las
> fórmulas con su fuente o su deducción, los módulos y el orden.

dB17 es de Borst (2017); W01, Wells (2001); JCZ, Jaeger, Cook y Zimmerman (2007); Z&T, Zienkiewicz y
Taylor (2000). Convenio del motor: tracción positiva, p con compresión positiva (regla 10; 010, D1).

## Formulación

### La presión del agua en la junta (D2)

dB17 ec. (31): σ⁺·n = t_d − p n, con σ = σ′ − p m (Z&T ec. 4.44, α = 1). La fuerza interna de la junta
(dB17 ec. 48), con la regla de Newton-Cotes de la 015 (punto k de la junta, peso w_k, fila r_n,k de
δn = n·⟦u⟧ sobre sus grados):

    f_int = Σ_k w_k [r_n,kᵀ (σ_n,k − p_k) + r_s,kᵀ τ_k]

con (σ_n, τ) la tracción de su ley (efectiva). El término de p no depende de u en la fase: **pasa a la
carga de la fase en totales**, como f_int(p m) de los elementos (010, D1):

    f_ext += Σ_k w_k p_k r_n,kᵀ                   (la «fuerza del agua de las juntas»)

Sobre la cara +, +w p N n; sobre la −, −w p N n: separa las caras. **La identidad**: con p uniforme, la
fuerza del agua de un elemento, ∫Bᵀm p dV = ∮N p n dS, deja en las caras de la junta −p n por unidad de
longitud (hacia dentro de cada elemento), que la fuerza de la junta anula exactamente (T3: N lineal y p
constante, trapecio exacto; T6: N cuadrática, Simpson exacto): el terreno con la junta no se mueve y la
tracción efectiva de la junta no cambia. **Con p lineal y T6**, la fuerza del elemento por su regla de 3
puntos es exacta (grado 2) y la de la junta por Simpson también (N cuadrática × p lineal, grado 3): la
misma cancelación en cada cara.

**p_k**: la media de las caras (las que tienen elemento), cada una el campo de presión de su elemento en
el punto: T3, su único punto; T6, el plano por sus tres puntos, p(L) = Σ_q p_q (1 − 2L_{q+2}) (el mismo
que la 015 usa para la tensión, `joint_initial_states`); una parte de un cortado, la media de los puntos
de la parte (T3) o el plano por mínimos cuadrados (T6), como `_field_at` (031, D8). Solo para las juntas
**en la fase** (`joints_on`, `segments_on`); las de un revestimiento, con su cara de terreno.

### Agua sin acoplar con XFEM (D5)

Todo lo que es «por punto» se toma con **el elemento de cada punto** (`EngineModel.point_elements()`,
nuevo: `g // per` sin cortados; con ellos, por la tabla de la 031) y, donde hace falta la geometría, con
los puntos de los cortados en su sitio (`solver.Model(..., cut=...)`, como
`integration_point_coordinates`):

- `stage_load`: el peso por punto (pesos de la fase) de un cortado, ∫Nᵀb dV punto a punto en las copias
  de su parte (`_cut_body_forces` con b de cada punto);
- `pore_force`: ∫Bᵀm p dV con los puntos de todos los elementos, los cortados incluidos;
- `_cut_excavation_force`: con el peso por punto y la fuerza del agua de la fase de los datos;
- `initial_balance` y la fuerza del exceso congelado (019, D6): los puntos con los cortados.

En el modelo, `water.stage_water`, `water.surface_field`, `cracks` y `flow.point_pressures` con el
elemento de cada punto. **El flujo**: `flow.canonical_nodes` une además las copias XFEM a su origen
(`Enrichment.origin`, en el contexto); el triángulo del flujo que tiene un punto, el de su elemento.

### Acoplamiento con XFEM (D4)

Z&T §19.3 (la 019): Q = ∫Bᵀm N_p dV, H = ∫∇N_pᵀ k ∇N_p dV, S = ∫N_pᵀ(1/M)N_p dV, el T6/C3. En un
elemento cortado, **por parte**, con los nudos de desplazamiento de la parte (sus seis copias) y la
presión en sus tres esquinas (copias): con los puntos de la parte (pesos de la regla × área del
subtriángulo, 031, D5), `triangle.weight` con w = peso del punto. Grado de los integrandos (lados
rectos): B lineal × N_p lineal = 2 (Q), N_p N_p = 2 (S), ∇N_p constante (H): **exactos con 3 puntos por
subtriángulo**. El exceso en un nudo intermedio de la parte, la media de las esquinas de su lado (en la
parte); en los puntos, Σ L_q p_q con sus coordenadas. Las presiones de las copias que una junta no
instalada une, una (los alias de la 031).

`SystemCoupling.parts`: por elemento acoplado, None o la tupla de sus partes (nudos de la parte en el
sistema, sus tres grados de presión, sus puntos ((L1, L2, L3), peso)). `pressure_dofs` del elemento
cortado, los de su primera parte (sin uso).

### Dinámico con XFEM (D6)

W01 ec. (5.23) en la base de copias: M = Σ_partes ∫_parte ρNᵀN dV con las copias de la parte. Cada
subtriángulo (ξ, η) de la parte, P₁P₂P₃, lleva la regla de la masa de la 028 (`mass_rule`, la quíntica en
coordenadas de área): el punto l = (l₁, l₂, l₃) está en ξη = Σ l_i P_i, con peso w_l × A_sub/(1/2); en él,
N del elemento y det J del elemento (lados curvos incluidos). Con lados rectos, exacta (N_aN_b de grado 4
con T6; con el radio en axisimetría, que no se admite con XFEM). **Concentrada**: la diagonal de cada
parte escalada a su masa (Z&T ec. 17.20). La densidad con pesos por punto: Σ w_g γ_g / Σ w_g sobre los
puntos del elemento. Los módulos de la onda (`wave_moduli`) y el registrador, por `points_of(e)`.

### La negativa de los contornos (D6)

`dynamic`: un `absorbing`, un `free_field` o un `input` sobre el lado de un elemento cortado →
problema `xfem` («on a side of an element an XFEM joint cuts: out of spec 036 (D6)»).

## Las comprobaciones (T1), en `comprobaciones/`

- **`plano_debilidad_con_agua.py`** (092): JCZ (3.28) con la tensión efectiva (Terzaghi):
  σ₁ − σ₃ = 2(S₀ + μ(σ₃ − p))/[(1 − μ cot β) sin 2β], β el buzamiento (la normal del plano con σ₁
  vertical); comprueba que con p = 0 da los σ₁ del 031.
- **`onda_por_junta.py`** (093): la onda plana de una dimensión (JCZ 11.9, 11.22: τ = Z v, Z = ρ c_T,
  c_T = √(G/ρ)) a través de una junta. **Deducción**: la incidente v_i sube, la reflejada v_r baja y la
  transmitida v_t sube; el equilibrio de la junta, Z(v_i − v_r) = Z v_t = τ; la cara de abajo se mueve
  con v_i + v_r = 2v_i − v_t. (a) **Junta elástica** k_s: dτ/dt = k_s (2v_i − 2v_t) ⇒ τ_c dv_t/dt + v_t
  = v_i, τ_c = Z/(2k_s) (la de Schoenberg 1980, no está; en armónico, |T| = 1/√(1 + (ωZ/2k_s)²)). Con la
  rampa v_i = v₀ min(t/t_r, 1):
  v_t = (v₀/t_r)[t − τ_c(1 − e^{−t/τ_c})] (t ≤ t_r); v_t = v₀[1 − (τ_c/t_r)e^{−t/τ_c}(e^{t_r/τ_c} − 1)]
  (t > t_r). (b) **Junta que desliza** (φ = 0, cohesión c, k_s → ∞): pegada mientras Z v_i ≤ c; si no,
  τ = c ⇒ **v_t = min(v_i, c/Z)**. La cabeza absorbente (los amortiguadores de Lysmer, exactos en
  incidencia normal, la 028) deja pasar v_t sin reflejo: v_cabeza(t) = v_t(t − (H − h_j)/c_T). Ventana:
  hasta que el reflejo de la junta vuelve de la base (rígida) a la junta, t < 3h_j/c_T, más (H − h_j)/c_T.
  **Prototipo** de una dimensión (elementos cuadráticos, Newmark β = ¼, la junta como resorte entre dos
  nudos o con su retorno, la cabeza con su amortiguador) con la malla y el paso del caso: su error frente
  a la forma cerrada fija la tolerancia (× 3).
- **`terzaghi_dos_capas.py`** (094): la serie de Terzaghi de la 019 (`terzaghi.py`) para cada capa con
  su espesor, drenada por su cara exterior e impermeable en la junta: p(z, t) y U(T_v) con T_v =
  c_v t/L²; el asiento s(t) = q/k_n + Σ_i (q L_i/E_oed) U_i.

## Los casos (D15), escritos antes de medir

- **092** (VER-STR-27 con agua): la columna del 031 (5 × 10 m, roca elástica E = 100 GPa, ν = 0.3; junta
  k_n = k_s = 100 GPa/m, φ = 30°, la cohesión del 031), σ₃ en los lados y el campo, la cabeza
  desplazada hasta tres veces la rotura estimada, y **la roca con presión constante p = σ₃/2**; cuatro
  variantes (σ₃ = 35 y 70 MPa, β = 45° y 60°), **conforme y XFEM** (ocho medidas), T6 h = 0.5 m (la del
  031 y el 082). Tolerancia: **0.5 %** (la del 031: la carga de colapso no depende del reparto de
  tracciones). Y la de p = 0 = el 031 (la regla 7 del agua).
- **093** (VER-DYN-10 con junta): la columna de 2 × 40 m de la 073 (E = 20 000 kPa, ν = 0.25, γ = 20,
  g = 9.81: c_T = 62.6418 m/s, Z = 127.708 kPa·s/m), el movimiento vertical impedido en el contorno, la
  cabeza absorbente, la base con **velocidad horizontal en rampa** 0 → v₀ = 0.1 m/s en t_r = 0.05 s; la
  junta horizontal en **h_j = 20.25 m** (en medio de una fila de 0.5 m); T6, 4 × 80 cuadrados partidos;
  Δt = 10⁻³ s. Variantes, conforme y XFEM: **(a)** elástica, k_s = k_n = 1277.08 kPa/m (τ_c = 0.05 s);
  **(b)** Mohr-Coulomb φ = 0, c = 5 kPa (c/Z v₀ = 0.392), σ_t = c, k = 10⁶ kPa/m; **(c)** la misma con c
  = 50 kPa (pegada). Se compara la velocidad horizontal de la cabeza en **[H/c_T + 0.1, H/c_T + 0.5] s**
  (sin el frente), con la tolerancia del prototipo.
- **094** (VER-CON-01 con junta): la columna del 048 (10 × 1 m, E = 200 kPa, ν = 0.3, k = 0.01 m/s,
  agua incompresible, q = 1 kPa instantánea), **drenada arriba y abajo**, con **una junta XFEM
  horizontal en y = 3.1 m** elástica (k_n = k_s = 1000 kPa/m): T6 uniforme h = 0.25 m, fases a T_v
  (capa de arriba, L = 6.9 m) = 0.05, 0.2 y 0.5, 100 pasos θ = 1. Se compara p/q a lo largo del eje en
  las dos capas y el asiento de la cabeza. Tolerancias, **las del 048**: 1 % de q y 0.01 en U, U = (s −
  q/k_n)/s∞.

## Los módulos

- **`engine/model.py`**: `point_elements()`; `_xfem_stage_problems` (agua, acoplado y dinámico ya no;
  la deformación térmica, sí); `_joint_stage_problems` sin `joint_water` (la regla sale de `RULES`);
  `joint_coupled` también para los tramos XFEM; los contornos dinámicos sobre un cortado.
- **`engine/analysis.py`**: `joint_water_force(m, i)` (D2) en `stage_load`; `pore_force`,
  `excavation_force` (cortado con agua), `initial_balance` y el exceso congelado con los cortados; el
  acoplamiento con las partes y el exceso por partes.
- **`engine/reference/coupling.py`**: `SystemCoupling.parts` y las matrices por parte.
- **`engine/reference/dynamics.py`**: `cut_masses` (las partes); **`engine/dynamic.py`**: la masa de
  los cortados, la densidad por puntos, los módulos, el registrador.
- **`model/water.py`, `model/cracks.py`, `model/flow.py`**: el elemento de cada punto; las copias XFEM
  en el flujo.
- **`model/translate.py`**: las notas (D12); **`report`**: lo mismo; la ayuda y los textos (D14, D20).

## Orden

A (motor) → B (modelo, traducción, notas, ventana, ayuda) → C (casos, documentos, fichas, cierre), cada
parte con la suite entera en verde antes de su commit (AGENTS.md).

## Riesgos

- Un `g // per` olvidado con cortados: lo detectan las identidades (XFEM por los lados = conforme) con
  agua, acoplada y dinámica, que fallan si un punto cae en otro elemento.
- La fuerza del agua de las juntas sin cancelar con p uniforme: la identidad del parche lo ve a 10⁻¹².
- El dinámico con una junta muy rígida y su retorno: el Newton de la 028; si no converge, el paso se
  parte (028, D4).
