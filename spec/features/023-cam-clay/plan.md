# Plan de implementación — Spec 023, Cam-Clay modificado

> **Escrito el 2026-12-13** con D1–D22 de `spec.md`. Cuatro partes (D20), **todas en `main`**: no
> se toca `rust/` (la ley es de la referencia; la variante de Rust delega la fase en ella, D1). Si
> una tarea acaba necesitando Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.98**: el motor: la ley (`engine/reference/cam_clay.py`), el tipo 7, `DRY`, las reglas
>   del motor, el SSR que la rechaza, la probeta que reanuda; `docs/motor/leyes.md`.
> - **B, v0.0.99**: el material del usuario y sus reglas, el archivo 19, la traducción, el informe,
>   las operaciones, las magnitudes del estado, el banco del modelo.
> - **C, v0.0.100**: la ventana (Materiales; el modo `DRY` y las magnitudes en la interpretación).
> - **D, v0.0.101**: el caso 065 (`VER-STR-13`) y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar el resto.** Spec, plan y tareas en un commit con el caso 065
   escrito antes de medir el programa: la referencia (`tests/_cam_clay_023.py`), la tabla del
   manual reproducida (`comprobaciones/tabla_del_manual.py`, D4) y la estimación a priori del error
   del retorno (`comprobaciones/error_a_priori.py`, de donde sale la tolerancia de D15).
1. **Parte A.** La ley con sus identidades en un punto (la tangente, la línea virgen y la de
   hinchamiento, el signo, las unidades, el no drenado exacto, el estado crítico, la convergencia
   del triaxial drenado a la solución cerrada); luego el motor (el tipo, las reglas) y el banco.
2. **Parte B.** Lo que el usuario define, lo que se guarda y lo que se ve, sin Qt.
3. **Parte C.** La ventana.
4. **Parte D.** El estudio de los escalones de 065, su medida y el cierre.

## Formulación

### La ley (D2, D5, D7–D9)

En compresión positiva dentro de la ley (D8): p′ = −(σxx + σyy + σzz)/3, el desviador s = σ + p′ m
(tracción positiva, m = (1, 1, 1, 0)), q² = 3/2 (sxx² + syy² + szz² + 2 sxy²); el incremento de
deformación del motor en sus cuatro componentes (εzz = 0 en deformación plana): Δεv = −(Δεxx +
Δεyy + Δεzz) y Δe = (Δεxx + Δεv/3, Δεyy + Δεv/3, Δεzz + Δεv/3, Δγxy/2).

**El escalón** (v congelado en vn; incógnitas x = Δεv^p y g = Δγ):

    p′  = p′n exp(v (Δεv − x)/κ)                        (VII.16, IX.83)
    pc  = pc,n exp(v x/(λ − κ))                          (IX.78)
    s   = (sn + 2 Ḡ Δe)/(1 + 6 Ḡ g/M²)                   (flujo 3 g s/M², asociado)
    R1  = x − g (2p′ − pc) = 0                           (flujo, ∂f/∂p′)
    R2  = (q²/M² + p′(p′ − pc))/pc,n² = 0                (consistencia)

Ḡ = G; o, con ν constante, Ḡ = α K̄, K̄ = p′n (exp(c e) − 1)/e con c = v/κ y e = Δεv − x (la serie
cerca de e = 0). Newton en (x, g) desde x = g = 0 con el jacobiano analítico; la corrección a la
mitad mientras el residuo (|R1|/1e-14 + |R2|/1e-12) no baje; 60 iteraciones; si no,
`ReturnMappingError`. Elástico si R2 del tanteo ≤ 1e-12.

**La tangente**: las salidas σ y los residuos R dependen de z = (Δεv, Δe0..Δe3) y de y = (x, g);
dy/dz = −(∂R/∂y)⁻¹ ∂R/∂z; dσ/dz = ∂σ/∂z + ∂σ/∂y dy/dz; dσ/dΔε = dσ/dz · dz/dΔε (la matriz fija de
Δεv y Δe). Las filas y columnas (xx, yy, xy) en deformación plana, las cuatro en axisimetría.

**El estado** (n_state 4): (pc, v, εv^p, marca). pc = 0 es «sin empezar»: `initial_state` desde la
tensión del principio del escalón (D7): p′0 > 0 o error; pc0 = OCR p′0 o el pc dado; si pc0 <
p′0 + q0²/(M² p′0) (1 − 1e-9), se agranda hasta ahí y se marca; v0 de D5 (> 1 o error). Al final,
v = vn exp(−Δεv) (> 1 o error). **El modo**: `SHEAR` si plastifica, más `DRY` (8, en `laws.py`)
si 2p′ < pc.

### El motor

- `interface.CAM_CLAY = 7` en `PYTHON_ONLY`; su fila: M, λ, κ, N, p_ref, G o ν, la marca de ν,
  OCR, pc0. `solver.LAWS`.
- `engine/model.py`: `_law_problems` con la rama de la ley (`cam_clay_problems`) y `_validated`
  con T6 y Q8 en los dos análisis (D16); la regla `cam_clay`: valores por punto, acoplamiento,
  infinitos (D14). `reduction.reduced` la rechaza (D13).
- `engine/laboratory.element_test`: cada tramo desde el final del anterior con la reanudación de
  `analysis._stages(first, before)` (la misma de `stage_from`): los mismos números, coste lineal.

### El material del usuario (parte B)

- `md.CAM_CLAY = "cam_clay"` en `LAWS`, `LAW_PARAMETERS[CAM_CLAY] = ("cc_m", "cc_lambda",
  "cc_kappa", "cc_n", "cc_pref", "cc_shear", "cc_g", "cc_initial", "cc_ocr", "cc_pc")`;
  `cc_shear` en (`"g"`, `"nu"`) (el ν, el del material); `cc_initial` en (`"ocr"`, `"pc"`);
  `cc_pref` = 1 kPa por defecto y `cc_shear` = `"g"`, en `DEFAULTED_PARAMETERS` (regla 12).
  `complete`: M, λ, κ, N, el G o el ν de su forma y el OCR o pc0 de la suya.
- Reglas del modelo (las de `cam_clay_problems` con la frase del usuario; E sin uso; la regla
  `cam_clay`: variación con la profundidad, no drenado, consolidación, infinitos, SSR), con su
  frase en `gui/problems.py`.
- El archivo **19** (lee la 18): los campos, solo si la ley es esta; `formato.md`.
- `translate.law_of`; el informe y el «decidiendo»: los parámetros, N con p_ref (y si es el de
  defecto), la definición del OCR, «integrada por la referencia en Python».
- `api/ops/model.py`: `material_set` y el catálogo.
- **Los resultados** (D17): un tipo de magnitud nuevo, `cam_clay`, cuyo «tensor» (P, 4) es (pc, v,
  pc/p′, εv^p) de cada punto de un material de Cam-Clay (NaN en los demás) y la magnitud 2p′/pc de
  las dos primeras columnas y la tensión; en los nudos, la recuperación de siempre; solo en la
  lista con un material de Cam-Clay. El factor de resistencia M p′/q. El informe del cálculo: los
  puntos agrandados al empezar (de la marca del estado) y los que acaban del lado seco (del modo),
  por material.
- El banco del modelo (`model/laboratory.py`): el material de Cam-Clay en el punto y la probeta.

### La ventana (parte C)

- `gui/dialogs/materials.py`: la ley «Cam-Clay modificado» con M, λ, κ, N y p_ref (el texto de N:
  «volumen específico de la línea virgen a p′ = p_ref»), la forma del corte (G constante o ν
  constante, con el campo que toca) y el estado inicial (OCR o pc0); E deshabilitado.
- La interpretación: los puntos del lado seco con su color y su leyenda; las magnitudes del estado
  en la lista cuando hay un material de Cam-Clay.

### El caso 065 (parte D, D15)

El punto del banco en axisimetría con los cinco materiales de la ficha (λ = 0.066, κ = 0.0077, D4);
cada fila de la fuente, un tramo con σr = p′0 y, en control de carga, σa = p′0 + q de la fila; en
control de desplazamiento, εa de la fila de la referencia; n subescalones por tramo. La referencia
con 1000. El estudio de n (1, 2, 4, 8, 16, 32): el primero que cumple en las nueve variantes; la
identidad con la probeta de Q8 en el estudio (todas, con el n del caso) y en la suite (dos, con
n = 1).
