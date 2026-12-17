# Plan — Spec 028, análisis dinámico en el tiempo

> **Escrito el 2026-12-15** con D1–D28 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> las fórmulas con su fuente o su deducción, los módulos y el orden.

ZT es Zienkiewicz y Taylor (2000, vol. 1); JCZ, Jaeger, Cook y Zimmerman (2007).

## Formulación

### El esquema (D3)

ZT (18.62), con γ = β₁ y β = β₂/2:

    u₊ = u + Δt v + Δt² [(½ − β) a + β a₊]        v₊ = v + Δt [(1 − γ) a + γ a₊]

Despejando (ZT 18.67–18.68) con el incremento del paso Δu = u₊ − u:

    a₊ = Δu/(βΔt²) − v/(βΔt) − (1/(2β) − 1) a
    v₊ = γ Δu/(βΔt) + (1 − γ/β) v + Δt (1 − γ/(2β)) a

El equilibrio al final del paso, f_int(u₊) + M a₊ + C v₊ = f(t₊), por Newton: el residuo del
`solve_stage` gana −(M a₊ + C v₊) y la tangente, M/(βΔt²) + γ C/(βΔt) (la A de ZT 18.69). **Con Δu = 0
las fuerzas del grupo son las de la predicción**: la iteración 0 ya mide el desequilibrio del paso.

**Estabilidad** (ZT 18.52): 2β ≥ γ ≥ ½.

**El error local** (D7). Con la aceleración lineal en el paso, el desplazamiento exacto es u + Δt v +
Δt² (a/3 + a₊/6); el de Newmark lleva (½ − β) a + β a₊. La resta, e = (β − 1/6) Δt² (a₊ − a) (los
términos en a: ½ − β − ⅓ = −(β − 1/6)). Se da el mayor de |e| en la fase sobre el mayor
desplazamiento de la fase.

**La aceleración inicial** (D11): M a₀ = f(0⁺) − f_int − C v₀ en los grados con masa; en los demás, 0
(los giros y los grados de los bulones obedecen al equilibrio estático en cada paso).

### El movimiento impuesto (D10)

Con γ = ½, derivar un desplazamiento con la recurrencia de Newmark no amortigua nada: un escalón U en
un paso da v₁ = 2U/Δt y después v₂ = −2U/Δt, v₃ = 2U/Δt…: con Δu = 0, v₊ = −v − ... no decae, y con
masa consistente esa aceleración entra en los nudos vecinos. Por eso, en los grados impuestos:

- **aceleración** a(t): u₊ por Newmark (los mismos bits que una inercia −M a(t) en relativo);
- **velocidad** v(t): u₊ = u + Δt (v + v₊)/2, a₊ = (v₊ − v)/Δt;
- **desplazamiento** u(t): v₊ = (u₊ − u)/Δt, a₊ = (v₊ − v)/Δt. El impulso total, Σ a Δt, es el
  cambio de velocidad: exacto.

### La masa (D6)

M = ∫ Nᵀ ρ N dV (ZT 17.15), ρ = γ/g por punto. N² es de grado 4 en el T6 y 2 en el T3, uno más en
axisimetría: la regla de grado 5 (la quíntica de la 002) es exacta con lados rectos; en Q4 y Q8, de
grado 4 por dirección (5 en axisimetría): Gauss 3 × 3 (ZT, tabla 9.1). El peso de cada punto de
integración de la rigidez pasa a los de la masa como el de su elemento: la media pesada de los suyos.
**Concentrada**: la diagonal de la consistente, escalada para conservar la masa del elemento (ZT
17.20, procedimiento 2): T3 ⅓; T6 3/57 y 16/57; Q8 3/76 y 16/76.

**Los revestimientos**: por viga, m = Σ γ_c A_c / g y la inercia de giro Σ γ_c I_c / g por metro (ZT,
pág. 472), repartidas en sus nudos: ½ y ½ con dos, 1/6, 4/6 y 1/6 con tres (Simpson: positivas).

### Rayleigh (D8)

C = αM + βK; en el modo i, ζ_i = (α/ω_i + β ω_i)/2 (ZT 17.68). Con la misma ζ en ω₁ y ω₂: α =
2ζω₁ω₂/(ω₁ + ω₂), β = 2ζ/(ω₁ + ω₂) (restando y sustituyendo; un test lo comprueba), ω = 2πf.

### El contorno absorbente (D12)

Una onda plana que sale según la normal n, u = f(x·n − ct) d: la tracción sobre el plano de normal n
es t = ρc² f′ (en el sentido de d) y la velocidad u̇ = −c f′, así que **t = −ρc u̇**, con c_L si d es
paralelo a n y c_T si es perpendicular (JCZ 11.22, 11.25, 11.55 y 11.57). En la forma débil, la
fuerza de los nudos del lado es −∫ Nᵀ Z N dS u̇, Z = ρ[c_T I + (c_L − c_T) n nᵀ]: una matriz de
amortiguamiento (la forma de ZT 19.29), con 2πr en axisimetría. Con detrás un medio de impedancia Z₂,
el coeficiente de reflexión es (Z₁ − Z₂)/(Z₁ + Z₂) (JCZ 11.19): cero si es el mismo.

### La base flexible (D14)

Por debajo del contorno, una onda sube (u_i) y otra baja (u_r); u = u_i + u_r. La tracción de la que
sube sobre el terreno de encima es +Z u̇_i, la de la que baja −Z u̇_r: t = Z(u̇_i − u̇_r) = **2Z u̇_i − Z
u̇**. El segundo término es el contorno absorbente. En un afloramiento del mismo medio la superficie
libre dobla la onda (JCZ 11.18 con Z₂ → 0): u̇_o = 2u̇_i, y t = **Z u̇_o − Z u̇**.

### El campo libre (D15)

Lejos de la perturbación el estrato no depende de x: ε_x = 0, ε_y = ∂v/∂y, γ_xy = ∂u/∂y. La
ecuación de cada componente es la de la barra de JCZ (11.2): (G u′)′ = ρ ü y ((λ + 2G) v′)′ = ρ v̈. La
columna son los lados del lateral como elementos de 2 o 3 nudos, con su masa (consistente o
concentrada, como el modelo), su Rayleigh y su base. Sus tensiones en el lado: σ_x′ = λ v′, τ_xy′ = G u′.
Lo que recibe el modelo, l = ±1 la normal exterior:

    t_x = l σ_x′ + ρc_L (u̇′ − u̇)        t_y = l τ_xy′ + ρc_T (v̇′ − v̇)

es decir, el contorno absorbente y una fuerza que solo depende de la columna, que se adelanta un paso
antes que el modelo (un sentido). Lo estático lo pone la reacción del apoyo soltado (D11).

### Las referencias de los casos

En `tests/_dynamics_028.py`, con su fuente; contrastadas en `comprobaciones/ondas_1d.py` (un
prototipo de una dimensión que no usa el programa; el oscilador, contra DOP853 a 10⁻¹³).

- **070**: u_tt = c²u_xx − g, en reposo, u(0) = 0, u_x(L) = 0. La cabeza cae libre, −gt²/2, hasta que
  llega la onda del pie (t = L/c); la solución tiene periodo 4L/c y es simétrica respecto a 2L/c, donde
  vale −g(L/c)²: el doble de la estática −ρgL²/(2E).
- **071**: JCZ (11.11) con U = 0 y V continuada impar en el extremo fijo y par en el libre.
- **073**: el escalón viaja a c_T; un extremo fijo lo devuelve cambiado de signo (JCZ 11.19, Z₂ → ∞).
- **074**: JCZ (11.142)–(11.144), con el signo hacia fuera.

## Parte A — v0.0.124: el motor

- `engine/reference/dynamics.py` (nuevo): `TimeFunction` (tabla y armónica, con su integral);
  `mass_matrix`, `lumped`, `rayleigh`; `SystemDynamics` (lo que una fase da al `solve_stage`: duración,
  esquema, M, C, muelles, fuerzas con función, movimientos impuestos, estado inicial) y `Dynamics` (el
  grupo: `begin(t, dt)`, `update(du)`, `values`, `accept`, el error local).
- `engine/reference/solver.py`: el argumento `dynamics`: el objetivo f(t) de cada incremento, el
  movimiento impuesto de cada paso, las fuerzas y la tangente del grupo detrás de las estructuras, la
  escala del residuo del paso, el factorizado que se reutiliza mientras no cambien sus valores (con
  el resolutor de la variante), `observe` por paso aceptado, y `StageResult.dynamics`. Sin
  `dynamics`, ninguna rama nueva.
- `engine/model.py`: `Stage.dynamic: Dynamic | None` y `Stage.tied`; las reglas `dynamic`.
- `engine/analysis.py`: monta el sistema; las reacciones de los apoyos soltados; lleva velocidades y
  aceleraciones de fase a fase; las historias y los máximos; `natural_frequencies`.
- `docs/motor/dinamico.md`.
- Tests: `test_dynamics_v0124.py`.

## Parte B — v0.0.125: los contornos

- `dynamics.py`: `absorbing_matrix`, `input_traction`, `FreeField` (la columna); en `model.py`,
  `AbsorbingSide`, `InputMotion`, `FreeFieldSide`; `Stage.tied` en los alias.
- Tests: `test_dynamic_boundaries_v0125.py`.

## Parte C — v0.0.126: el modelo, el archivo, los resultados y las operaciones

- `model/model.py`: `TimeFunction`, `DynamicLoad`, `DynamicBoundary`, `HistoryPoint`,
  `DynamicSettings`; `Stage.dynamic`; las reglas. `model/dynamic.py` (nuevo): la traducción a la fase
  del motor, la lectura de registros y sus avisos, los elementos por longitud de onda.
- `model/ogr_file.py` (25), `fingerprint.py`, `edit.py`, `translate.deciding_values`,
  `report_messages.py`, `report/info.py`; `docs/modelo/formato.md`.
- `results/store.py`: `/stages/NNNN/dynamic`; `results/dynamic.py` (nuevo): las historias, su CSV, el
  espectro; las magnitudes `velocity_*`, `acceleration_*` y los máximos; `docs/resultados/formato.md`.
- `api/ops/dynamic.py` (nuevo).
- Tests: `test_dynamic_model_v0126.py`, `test_dynamic_results_v0126.py`.

## Parte D — v0.0.127: la ventana

- `gui/menus.py` (Dinámico), `gui/dialogs/dynamic.py`, `gui/canvas/marks.py`,
  `gui/interpret/dynamic.py`, `gui/main_window.py`, `gui/i18n/es_*.py`.
- Tests: `test_gui_dynamic_v0127.py`; la lista por componente de la guía.

## Parte E — v0.0.128: los casos y el cierre

- `validacion/casos/070` a `074`: los modelos, la medida y sus tests (`tests/_case_070_074.py`,
  `tests/test_cases_070_074_v0128.py`); las fichas; «Los RF, uno a uno»; el plan de desarrollo.

## Riesgos

| Riesgo | Qué se hace |
|---|---|
| Tocar `solve_stage` mueve lo estático | Las ramas nuevas cuelgan de `dynamics is not None`; la suite entera compara los bits de siempre |
| Miles de pasos, lentos | La matriz se factoriza una vez por paso distinto; se mide antes de dar un número |
| El campo libre con triángulos no es exacto en el borde | La identidad se cierra con Q4 (exacta) y con T6 se mide |
| El contorno viscoso con ondas esféricas | El prototipo lo estima (074): el máximo a 48.67 m, 3.5 % |
