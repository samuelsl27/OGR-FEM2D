# Plan de implementación — Spec 024, endurecimiento y ablandamiento

> **Escrito el 2026-12-13** con D1–D24 de `spec.md`. Cuatro partes (D19), **todas en `main`**: no
> se toca `rust/` (la ley es de la referencia; la variante de Rust delega la fase en ella, D1). Si
> una tarea acaba necesitando Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.102**: el motor: la ley (`engine/reference/strain_hardening.py`), el tipo 8,
>   `SOFTENING`, la tabla con la ley (`Geometry.laws`, D24), las reglas, el SSR que la rechaza;
>   `docs/motor/leyes.md` y `entrada.md`.
> - **B, v0.0.103**: el material del usuario y sus reglas, el archivo 20, la traducción, el informe,
>   las operaciones, las magnitudes del estado, el factor de resistencia, el banco del modelo.
> - **C, v0.0.104**: la ventana (Materiales con la tabla; el modo `SOFTENING` y las magnitudes en la
>   interpretación).
> - **D, v0.0.105**: el caso 066 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar el resto.** Spec, plan y tareas en un commit con el caso 066
   escrito antes de medir el programa: la referencia en forma cerrada (`tests/_strain_hardening_024.py`),
   la comprobación de la lectura de la fuente con su figura (`comprobaciones/figura_73.py`) y la
   estimación a priori del error del esquema (`comprobaciones/error_a_priori.py`, de donde sale la
   tolerancia).
1. **Parte A.** La ley con sus identidades en un punto (la tangente, el límite de Mohr-Coulomb, el
   signo, la dilatancia de Rowe, el estado inicial, el esquema reducido del ensayo) y su
   convergencia a la forma cerrada; luego el motor (el tipo, las reglas, la tabla con la ley).
2. **Parte B.** Lo que el usuario define, lo que se guarda y lo que se ve, sin Qt.
3. **Parte C.** La ventana.
4. **Parte D.** El estudio de los escalones de 066, su medida y el cierre.

## Formulación

### La ley (D2–D4, D7)

Tracción positiva, como la fuente; en la ordenación de la 008, σ₁ ≥ σ₂ ≥ σ₃ (σ₃ la mayor
compresión): τ* = (σ₁ − σ₃)/2, σ* = −(σ₁ + σ₃)/2, y la función de la 008 es Φ = σ₁ − σ₃ + (σ₁ + σ₃)
sin φ − 2 c cos φ = 2 f con **c cos φ = c*** (7.1). Las funciones de κ:

    ley de la fuente:  s(κ) = sin φ* = 2√(κ εf)/(κ + εf) sin φ  (κ < εf),  sin φ (κ ≥ εf)     (6.8)
                       c*(κ) = c exp(−(κ/εc)²)   (sin εc: c)                                    (7.2)
    tabla:             φ(κ), c(κ) lineales entre filas, la última después; c* = c cos φ
    Rowe:              sin ψ* = (s − scv)/(1 − s scv),  scv = (sin φu − sin ψ)/(1 − sin φu sin ψ)  (7.9, 7.10)
                       «sin contracción»: máx(sin ψ*, 0)

con φu el φ de la ley de la fuente o el de la última fila. Sus derivadas en κ, analíticas (s′ =
sin φ √εf (εf − κ)/(√κ (κ + εf)²); c*′ = −2κ c*/εc²; con tabla, la pendiente del tramo; la de Rowe
por la regla de la cadena, 0 donde la opción la corta).

**El escalón** (D7): el tanteo elástico σᵗʳ (la descomposición espectral de la 008: el par del plano
y zz, o el anular en axisimetría); si Φ(σᵗʳ, κn) ≤ tolerancia, elástico. Si no, para cada κ,
`mohr_coulomb.return_principal` con `MohrCoulomb(E, ν, c*/cos φ*, φ*, ψ*)` da σ(κ) y su región;
Δεᵖ = C (σᵗʳ − σ(κ)) en principales (C la flexibilidad); **R(κ) = κ − κn − √⅔ ‖Δεᵖ‖ = 0**,
acotada: R(κn) < 0; la cota superior κn + √⅔‖Δεᵖ(κn)‖ (que basta si endurece), doblada mientras
R < 0 (ablandamiento) hasta un límite, después `ReturnMappingError`; Brent hasta 1e-15 relativo.
El vértice con ψ* ≤ 0 o φ* = 0, `ReturnMappingError`.

**La tangente**: en principales, dσ/dσᵗʳ = P + (∂S/∂κ) ⊗ dκ/dσᵗʳ, con P la de la región
(`principal_derivatives`), dκ/dσᵗʳ = −(∂R/∂σᵗʳ)/(∂R/∂κ), ∂R/∂σᵗʳ = −√⅔ (eᵀ/‖e‖) C (I − P),
∂R/∂κ = 1 + √⅔ (eᵀ/‖e‖) C ∂S/∂κ, e = Δεᵖ. **∂S/∂κ** del sistema lineal de la región: σ = σᵗʳ −
Σ λk dk, A λ = b, Ajk = gj·dk, bj = gj·σᵗʳ − 2c*; con g′ = s′ ∂g/∂s, d′ = D ∂n/∂ sin ψ* · (sin ψ*)′:
λ′ = A⁻¹(b′ − A′λ), σ′ = −Σ(λ′k dk + λk d′k); en el vértice σ = (c*/s)(1, 1, 1). Ensamblada con
`mohr_coulomb._tangent`, que pasa a aceptar la P de fuera (sin cambiar sus números).

**El estado** (n_state 4): (κ, marca, φ*, c*). Marca 0 = «sin empezar»: en el primer escalón, κ₀ de
D8 (el primer κ de una malla fina con f(σ₀, κ) ≤ 0, y bisección en su tramo; ninguno →
`ReturnMappingError`), marca 1, o 2 si κ₀ > 0. **El modo**: `SHEAR` si plastifica, más `SOFTENING`
(16, en `laws.py`) si ∂f/∂κ = −σ* s′ − c*′ > 0 al final.

**La fila de la tabla de materiales** (D24): φu, ψ, la c de la ley (la intacta; con tabla, la de la
última fila), εf, εc (0 sin ella), la forma (0 fuente, 1 tabla), la opción de dilatancia, el número
de filas. `from_row` de una fila de tabla da la ley sin tabla, que no integra (lo dice).

### El motor

- `interface.STRAIN_HARDENING = 8` en `PYTHON_ONLY`; `Geometry.laws` (opcional): los objetos de las
  leyes por punto, que `solver.geometry` pone cuando alguna ley tiene tabla y `_ReferencePrepared`
  usa en lugar de las filas. `solver.LAWS`.
- `engine/model.py`: `_law_problems` con la rama de la ley (`strain_hardening_problems`),
  `VALIDATED` con T6 y Q8 en los dos análisis (D12); la regla `strain_hardening`: valores por
  punto, acoplamiento (D14). `reduction.reduced` la rechaza (D13).

### El material del usuario (parte B)

- `md.STRAIN_HARDENING = "strain_hardening"` en `LAWS`, `LAW_PARAMETERS[STRAIN_HARDENING] =
  ("sh_hardening", "sh_phi", "sh_psi", "sh_c", "sh_ef", "sh_ec", "sh_table", "sh_dilatancy")`;
  `sh_hardening` en (`"source"`, `"table"`) y `sh_dilatancy` en (`"rowe"`, `"no_contraction"`), con
  su valor por defecto en `DEFAULTED_PARAMETERS` (regla 12); `sh_table` una tupla de filas.
  `complete`: E, ν, ψ y, con la ley de la fuente, φ, c y εf; con tabla, la tabla.
- Reglas del modelo (la ley con su frase; lo que no hace nada: φ, c, εf, εc con tabla, la tabla con
  la ley de la fuente; la regla `strain_hardening`: variación, no drenado, consolidación, SSR), con
  su frase en `gui/problems.py`.
- El archivo **20** (lee la 19): los campos, solo si la ley es esta; la tabla como lista de listas;
  `formato.md`.
- `translate.engine_law`; el informe y el «decidiendo»: la ley, la tabla, φcv, «integrada por la
  referencia en Python».
- `api/ops/model.py`: `material_set` (con la tabla) y el catálogo.
- **Los resultados** (D17): el tipo `strain_hardening` con «tensor» (κ, φ*, c*, ψ*) de cada punto de
  un material de esta ley (NaN en los demás) y sus cuatro magnitudes; el factor de resistencia con
  la superficie última; el informe del cálculo: los puntos marcados al empezar y los que acaban
  ablandando, por material, con el aviso de la malla.
- El banco del modelo (`model/laboratory.py`): la ley en el punto y la probeta.

### La ventana (parte C)

- `gui/dialogs/materials.py`: la ley «Endurecimiento y ablandamiento (Vermeer y de Borst)», con la
  forma (ley de la fuente o tabla), φ, ψ, c, εf, εc, la tabla (filas κ, φ, c con añadir y quitar) y
  la dilatancia (Rowe o sin contracción).
- La interpretación: los puntos que ablandan con su color y su leyenda; las magnitudes del estado
  en la lista cuando hay un material de esta ley.

### El caso 066 (parte D, D15)

El punto del banco con los ocho ensayos de `esperado.json` (cinco de la fig. 7.3 en axisimetría, el
de la tabla, el biaxial en deformación plana y el de volumen constante), cada uno en 30 tramos de
εa con n subescalones; la referencia en forma cerrada a las mismas εa. El estudio de n (1, 2, 4, …,
64): el primero que cumple en los ocho; la identidad con la probeta de Q8 en el estudio (con el n del
caso) y en la suite (dos ensayos, n = 1).
