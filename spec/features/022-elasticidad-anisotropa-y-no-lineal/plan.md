# Plan de implementación — Spec 022, elasticidad anisótropa, banco de ensayos (y Duncan-Chang)

> **Escrito el 2026-12-12** con D1–D21 de `spec.md`. Seis partes (D20), **todas en `main`**: no se
> toca `rust/` (la ley anisótropa es de la referencia; la variante de Rust delega la fase en ella,
> como con la curva potencial, D9). Si una tarea acaba necesitando Rust, se para y se propone la
> rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.88**: el motor: la ley (`engine/reference/anisotropic.py`), la rotación, la
>   admisibilidad, la fila 5 de la tabla, la delegación de Rust y lo que pregunta por E y ν fuera
>   de la ley; `docs/motor/leyes.md`.
> - **B, v0.0.89**: el material del usuario y sus reglas, el archivo 17, la traducción, el informe,
>   las operaciones y las magnitudes en ejes del material.
> - **C, v0.0.90**: el banco de ensayos sin Qt: el punto, la probeta, el ensayo del usuario y su
>   operación; `docs/motor/ensayos.md`.
> - **D, v0.0.91**: la ventana (el material anisótropo, Análisis > Ensayo de laboratorio…).
> - **E, v0.0.92**: el caso 061 (`VER-STR-08`) y el cierre de A–E.
> - **F**: Duncan-Chang, con su fuente (D1); sin ella, sin programar.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit; el caso 061 escrito antes de
   medir (tolerancias, malla de 057), y la solución de la ficha comprobada como identidad
   (`comprobaciones/lekhnitskii.py`, ya hecha: equilibrio 2e-9, Hooke 2e-10, borde libre 5e-12,
   campo lejano 4e-9; el casi isótropo da Kirsch).
1. **Parte A.** Primero, que lo isótropo dé los mismos bits (la suite entera); después la ley con
   sus identidades en un punto (el límite isótropo, el giro, la reciprocidad, el ensayo uniaxial).
2. **Parte B.** Lo que el usuario define, lo que se guarda y lo que se ve, sin Qt.
3. **Parte C.** El banco sin Qt, con la identidad del punto y la probeta.
4. **Parte D.** La ventana.
5. **Parte E.** El caso con su malla y el cierre.

## Formulación

### La ley (D2–D6)

**Ejes del material** 1, 2 en el plano, 3 fuera (z en deformación plana, θ en axisimetría); α de x
al eje 1, antihorario (D5). **Compliancia en ejes del material** (Jaeger, Cook y Zimmerman 2007,
(5.185)–(5.188)), sobre (σ11, σ22, σ33, τ12) → (ε11, ε22, ε33, γ12), γ ingenieril:

    S_m = | 1/E1       −ν12/E1    −ν13/E1    0     |
          | −ν12/E1    1/E2       −ν23/E2    0     |
          | −ν13/E1    −ν23/E2    1/E3       0     |
          | 0          0          0          1/G12 |

(Sij = −νij/Ei, que por la reciprocidad νij/Ei = νji/Ej es simétrica.) **Transversalmente
isótropa** (D4): E3 = E1, ν23 = ν12 E2/E1, con E1, E2, ν12, ν13, G12.

**El giro** (JCZ, ec. 2.30, τ′ = L τ Lᵀ, escrito sobre los vectores): con c = cos α, s = sin α, las
tensiones de los ejes globales a los del material son σ_m = T σ_g sobre (x, y, z, xy):

    T = | c²    s²    0   2cs    |
        | s²    c²    0   −2cs   |
        | 0     0     1   0      |
        | −cs   cs    0   c² − s² |

y, como el trabajo σ·ε no depende de los ejes, las deformaciones ingenieriles van con Tᵀ:
ε_g = Tᵀ ε_m, de donde **S_g = Tᵀ S_m T** (nuestra deducción; el test comprueba que el giro de α y
el de α + π son iguales, que S_g es simétrica y que la energía es la misma en los dos ejes).

**Deformación plana** (D6): ε_z = 0 da σ_z = −(S_g[z,x] σx + S_g[z,y] σy + S_g[z,xy] τxy)/S_g[z,z]
y la reducida b = S_g[i,j] − S_g[i,z] S_g[z,j]/S_g[z,z] sobre (x, y, xy); **D = b⁻¹** (3 × 3), y el
incremento de σ_z por la misma fórmula sobre el incremento de tensiones. **Axisimetría**: D = S_g⁻¹
(4 × 4) sobre (r, z, θ, rz), el mismo orden de componentes que (x, y, z, xy). La ley es lineal: la
tangente es D en todo punto; `integrate` devuelve σ + D Δε y el modo 0.

**Admisibilidad** (D7): E1, E2, E3, G12 > 0 (finitos); los menores 1 − ν12 ν21, 1 − ν13 ν31,
1 − ν23 ν32 > 0 (ν21 = ν12 E2/E1, ν31 = ν13 E3/E1, ν32 = ν23 E3/E2) y det(E-normalizado) =
1 − ν12ν21 − ν23ν32 − ν13ν31 − 2 ν21ν32ν13 > 0. Cada una con su frase (`anisotropic_problems`).

**Inversas**: 3 × 3 y 4 × 4 por eliminación de Gauss con pivote parcial en Python puro (la
referencia no usa NumPy en las leyes); el test las compara con `numpy.linalg.inv`.

### Lo que pregunta por E y ν fuera de la ley

- `solver.elastic_matrix`: si la ley tiene `elastic_matrix(axisymmetric)`, la suya; si no, la
  isótropa de hoy (los mismos bits).
- `_elastic_of`, la clave de la caché: `elastic_key(law)` = (E, ν) para las isótropas (la de hoy) y
  las constantes y α para la anisótropa.
- `ELASTIC_LAWS = (Elastic, Anisotropic)` donde hoy se pregunta `isinstance(law, Elastic)`:
  `translate.all_elastic`, `reduction.py`, `strength_reduction.py` (las zonas elásticas de los
  tanteos: la anisótropa queda como está), `results/strength.py`.
- `engine/model.py`: `_law_problems` con la rama anisótropa (sus problemas, el peso); la regla
  `anisotropic` para los elementos infinitos de un elemento anisótropo, el acoplamiento (019) y los
  valores por punto (020); `POINT_PARAMETERS` sin entrada (nada varía).
- `interface.ANISOTROPIC = 5`; la fila: E1, E2, E3, ν12, ν13, ν23, G12, α. `compiled.prepare`
  delega en la referencia las filas de tipo 4 **y 5** (`PYTHON_ONLY`).

### El material del usuario (parte B)

- `md.ANISOTROPIC = "anisotropic"` en `LAWS`, con `LAW_PARAMETERS[ANISOTROPIC] = ("aniso_kind",
  "e1", "e2", "e3", "nu12", "nu13", "nu23", "g12", "aniso_angle")`; `aniso_kind` en
  `("transverse", "orthotropic")`; `aniso_angle` 0 hasta que se dé, en `DEFAULTED_PARAMETERS`
  (regla 12: se dice con el resultado). `Material.plastic` pasa a «no es una ley elástica»
  (`ELASTIC_LAWS_USER = (ELASTIC_LAW, ANISOTROPIC)`).
- Reglas del modelo: las constantes que pide su tipo (las de la transversalmente isótropa sin E3 ni
  ν23, regla 7); la admisibilidad (la del motor, con la frase del usuario); **E y ν no se usan con
  la anisótropa** y, si se dan, se dice (regla 7); la regla `anisotropic` (infinitos, variaciones
  de E, no drenado, consolidación) con su frase en `gui/problems.py`.
- El archivo **17** (lee la 16): los campos nuevos del material, solo si la ley es anisótropa.
- `translate.law_of`: la ley del motor en radianes; la transversalmente isótropa con E3 = E1 y
  ν23 = ν12 E2/E1. El informe y el «decidiendo»: las constantes, el tipo, α (y si es el de defecto)
  y «integrada por la referencia en Python».
- `api/ops/model.py`: `material_set` con la ley y sus parámetros; el catálogo.
- **Magnitudes en ejes del material** (D10): `stress_11`, `stress_22`, `stress_12`, `strain_11`,
  `strain_22`, `strain_12` en `results/quantities.py`, de `NEEDS_LAW`: la ley del punto da α
  (`getattr(law, "angle", 0.0)`) y el giro es el de `anisotropic.py` (`to_material`).

### El banco (parte C, D12–D16)

**El motor** (`engine/laboratory.py`, sin unidades, tracción positiva):

- `Leg(lateral, axial, steps)`: cada dirección `("stress", valor)` o `("strain", valor)`, en
  totales; `Test(analysis, sigma0, legs)`; lateral = x (r) y axial = y (z); en axisimetría
  σθ = σr por la simetría del estado, en deformación plana εz = 0.
- **El punto** (`point_test(law, test)`): el estado homogéneo de cuatro componentes; en cada
  escalón, los objetivos interpolados linealmente desde el final del escalón anterior. Las
  componentes controladas por deformación se imponen; las controladas por tensión se resuelven con
  Newton: R = σ_c(Δε) − σ_objetivo, J = la tangente consistente de la ley restringida a ellas, desde
  el estado convergido del principio del escalón (como el solver, Box 4.2), hasta |R| ≤ 1e-12
  (relativo a la escala de las tensiones) en 50 iteraciones; si no, `LabError` con el tramo y el
  escalón. En axisimetría las componentes son (εr, εz, εθ, γrz) con εθ = εr y γrz = 0; en
  deformación plana (εx, εy, γxy) con γxy = 0. **Una ley anisótropa con α ≠ 0 acopla el corte**:
  el estado deja de ser el de un triaxial y el banco lo niega (el ensayo solo con α = 0 o 90°).
- **La probeta** (`element_test(law, test, element)`): el cuadrado 1 × 1 en T3/T6 (dos triángulos
  por la diagonal), Q4 (uno) o Q8 (2 × 2 celdas); apoyos u = 0 en x = 0 y v = 0 en y = 0; en la
  cara x = 1 la presión del objetivo lateral (`EdgeLoad` normal) o u = ε (imposición), lo mismo en
  y = 1; tensión inicial σ0 en todos los puntos; **una fase por escalón**, con `steps = 1`,
  `max_cuts = 0`, sin búsqueda lineal ni camino regularizado y la tolerancia 1e-10; una primera fase
  con las cargas de σ0, que no mueve nada. Las tensiones del punto 0 del elemento 0 y los
  desplazamientos de la esquina (1, 1) dan el estado de cada escalón.
- **La identidad** (`compare(a, b)`): la mayor diferencia relativa de tensiones y deformaciones; el
  banco la da con el resultado y marca el ensayo como no válido por encima de 1e-8 (D15).

**El modelo** (`model/laboratory.py`, kPa y compresión positiva): el ensayo del usuario (el material
del proyecto por su id, el análisis, σ0, los tramos con sus controles, el nivel y el elemento), los
ensayos con nombre (`preset(name, …)`), la conversión al motor en el sitio único
(`model/conventions.py`), `run(model, test)` y las magnitudes de D16 por escalón
(`curves(result)`), y la tabla en CSV (`to_csv`).

**La operación** (`api/ops/laboratory.py`, `laboratory_run`): el ensayo en JSON, la respuesta con
las curvas y la identidad; en el catálogo.

### La ventana (parte D)

- `gui/dialogs/materials.py`: la ley «Elástica anisótropa (transversalmente isótropa u
  ortótropa)», el tipo, las constantes que pide cada tipo (las otras ocultas), α, y el texto de la
  definición de cada ν; E y ν deshabilitados con ella.
- `gui/dialogs/laboratory.py`: Análisis > Ensayo de laboratorio…; el material, el análisis, σ0, la
  tabla de tramos (añadir, quitar, rellenar con un ensayo con nombre), el nivel y el elemento;
  Calcular (en el hilo de la ventana: es un punto y una probeta); las gráficas con
  `ogr_ui.xy_chart.show_xy_chart`; Exportar CSV. La lista de la guía de interfaz.

### El caso 061 (parte E, D19)

El modelo de 057 (`tests/_cases_021.kirsch_blocks`: el cuadrado de 100 m con el hueco de 1 m en
bloques, malla mapeada de Q8) con el material de la ficha en la notación de D3 (E1 = E3 = 40 000,
E2 = 20 000 MPa, ν12 = 0.2, ν13 = 0.25, ν23 = 0.1, G12 = 4000 MPa, α = 0) y p0 = 10 MPa; σθ en los
puntos de Gauss de los elementos que tocan el hueco (en su radio y su ángulo) y ux, uy en los nudos
de la pared frente a `lekhnitskii.solution`. Una variante con α = 30° (la solución girada). La malla
por su estudio (regla 9), empezando por la de 057.

### Duncan-Chang (parte F, D1)

Sin programar hasta tener Duncan y Chang (1970). Cuando llegue: la ley con su estado (la variable
de historia del criterio de la fuente), su esquema dentro del escalón, el punto contra la hipérbola
en el banco, la probeta de `VER-STR-29` y el caso.
