# Plan de implementación — Spec 025, roca diaclasada

> **Escrito el 2026-12-14** con D1–D24 de `spec.md`. Cuatro partes (D22), **todas en `main`**: no
> se toca `rust/` (la ley es de la referencia; la variante de Rust delega la fase en ella, D13). Si
> una tarea acaba necesitando Rust, se para y se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.106**: el motor: la ley (`engine/reference/jointed_rock.py`), el tipo 9, `JOINT`, la
>   marca por mecanismo (`laws.py`, `solver.py`), el SSR, las reglas; el banco con el cortante libre;
>   `docs/motor/leyes.md`, `entrada.md` y `ensayos.md`.
> - **B, v0.0.107**: las familias del material y el postproceso en el modelo y sus reglas, el
>   archivo 21, la traducción, el informe, las operaciones, las magnitudes, el factor de resistencia,
>   el postproceso calculado, las familias en el archivo de resultados.
> - **C, v0.0.108**: la ventana (las familias en Materiales; la plastificación de los planos, las
>   magnitudes y *Datos → Juntas ubicuas…* en la interpretación).
> - **D, v0.0.109**: el caso 067 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar el resto.** Spec, plan y tareas en un commit con el caso 067
   escrito antes de medir el programa: la referencia en forma cerrada (`tests/_jointed_rock_025.py`),
   la lectura de la fuente con su figura (`comprobaciones/figura_418.py`, con la errata de sus
   rótulos). **Dicho con franqueza**: un prototipo de la ley se corrió al diseñar D5 contra esa
   referencia, para saber si el algoritmo era viable (dio la meseta a redondeo); la tolerancia del
   caso no sale de esa medida sino del razonamiento de D18 (una ley perfectamente plástica en un
   ensayo homogéneo), y no se cambia con lo que se mida.
1. **Parte A.** La ley con sus identidades en un punto (la tangente, los planos muy resistentes, el
   signo, cada mecanismo, las condiciones del estado final, la marca) y el banco; luego el motor (el
   tipo, las reglas, la marca en el solver, el SSR).
2. **Parte B.** Lo que el usuario define, lo que se guarda y lo que se ve, sin Qt.
3. **Parte C.** La ventana.
4. **Parte D.** El caso 067, su medida y el cierre.

## Formulación

### La ley (D5, D7, D11, D12)

Tracción positiva. Por familia, con α en radianes, s = (cos α, sin α), n = (−sin α, cos α), en las
componentes del motor (σxx, σyy, τxy) y (εxx, εyy, γxy):

    dn = (nx², ny², 2 nx ny),       dt = (sx nx, sy ny, sx ny + sy nx)
    σn = dn·σ,   τ = dt·σ            (JCZ 2.54–2.55, 3.21–3.22)

    corte:     f_s = s_τ τ − τ_s(σn)      (s_τ = ±1 el signo del mecanismo; |τ| en la comprobación)
               ∇f_s = s_τ dt + τ_s′ dn,   m_s = s_τ dt + tan ψ dn
    tracción:  f_t = σn − σt,             ∇f_t = m_t = dn

con, sin marcar o marcada, Coulomb τ_s = c − σn tan φ, τ_s′ = tan φ, σt su corte (residual: c_r,
φ_r, σt_r) y Barton-Bandis τ_s = τ_B(−σn)/F con la pendiente de `joint.barton_strength` (marcada:
JRC = 0), σt = 0.

**El escalón**: σ(λ) = matriz.integrate(σn, estado de la matriz, Δε − Σ λ_a m_a). Si ningún
mecanismo está violado en σ(0) (con |τ|), el escalón es el de la matriz. Si no, la búsqueda de D5:
la actualización rápida y después los conjuntos ordenados (`_candidates`): por familia, ninguno,
corte con el signo de τ en σ(0), corte con el otro, tracción, corte y tracción con cada signo; clave
(número de mecanismos, cuántos no violados en σ(0), cuántos con el signo cambiado). Para cada
conjunto: un mecanismo, Brent en [0, λ_hi] con λ_hi doblado desde 2 f(0)/(∇f·C_m·m) hasta que f < 0;
varios, Newton con J_ab = −∇f_a·C_m(λ)·m_b y mitades. Válido (Box 16.3 viii): λ ≥ 0, todos los
mecanismos de todas las familias con f ≤ tol (|τ|), y s_τ τ ≥ −tol en los cortes activos; tol =
10⁻¹² de la escala (el mayor de |σ| de la prueba y del principio, c y σt de las familias, 1).

**La tangente**: C = C_m − C_m M (G C_m M)⁻¹ G C_m (G las filas ∇f_a en la tensión final, M las
columnas m_a), con C_m la de la matriz en σ(λ). Singular: con la seudoinversa.

**El estado** (n_state = 2 + 4F): [0] la marca de la matriz (su estado, si su ley lo tiene), [1] el
modo de la matriz en el escalón; la familia k en 2 + 4k: la marca, γᵖ (+= s_τ λ_s), εᵖ_n (+= tan ψ
λ_s + λ_t), el modo (0, 1 desliza, 2 abierta). **El modo**: el de la matriz | `JOINT` si algún λ > 0
| `RESIDUAL` si una familia marcada plastifica.

**`reached(start, end)`**: la matriz, si es frágil, sin marcar en `start` y con modo en `end`; cada
familia con residual, sin marcar y con modo: marcadas en una copia de `start`, o None.

**La fila** (D13): (E, ν, tipo de la matriz, F) + `matrix.table_row()[2:]` (el Mohr-Coulomb y el
Hoek-Brown tienen 9: cabe en las 14 columnas libres). `from_row` rehace la matriz y deja la ley sin
familias (no integra: lo dice).

### El motor

- `interface.JOINTED_ROCK = 9` en `PYTHON_ONLY`; `solver.LAWS`; `solver._laws_with_tables` pasa a
  dar las leyes cuando alguna tiene tabla **o familias** (`_ReferencePrepared` usa el objeto).
- **La marca por mecanismo** (`solver.py`, «The brittle drop»): además de los puntos `brittle`, los
  de una ley con `marks_mechanisms`: tras un escalón convergido, `law.reached(start_states[i],
  step_states[i])`; si alguno da estado, se ponen en `start_states` y el escalón se repite. La
  comprobación de «una marca que vuelve sin marcar» se hace también para ellos. El camino
  regularizado (011) no se elige con ellos (como con `brittle`).
- `engine/model.py`: la rama de la ley en `_law_problems` (las reglas de su matriz, las de
  `jointed_rock_problems`), `VALIDATED["JointedRock"]` = T6 y Q8 en deformación plana ∩ los de su
  matriz; la regla `jointed_rock`: axisimetría, valores por punto, acoplamiento.
- `reduction.reduced`: `JointedRock` → `jointed_rock.reduced(law, F, reduced)` (la matriz por su
  regla; Hoek-Brown, `NotReducible`).
- **El banco** (`engine/laboratory.py`): `Test.shear` (`"held"`, por defecto, o `"free"`); con
  `free`, deformación plana y la lateral en tensión en todos los tramos (si no, `test_problems` lo
  dice). El punto: la tercera componente libre (γ) con objetivo τ = 0, el jacobiano con la fila y la
  columna 2 de la tangente. La probeta: la base con v = 0 y el nudo (0, 0) con u = 0; la presión
  lateral en las caras x = 0 y x = 1; la axial como siempre (v impuesta en todos los nudos no
  sujetos en y, o la presión arriba).

### El modelo (parte B)

- `md.JointFamily(inclination: float, property: str)`; `Material.families: tuple[JointFamily, ...]
  = ()`; `JOINTED_LAWS = (ELASTIC_LAW, MOHR_COULOMB, HOEK_BROWN)`; `MAX_FAMILIES = 3`.
- `md.Ubiquitous(families=(), rock=False)`; `Model.ubiquitous: Ubiquitous = Ubiquitous()`.
- Las reglas (`jointed_rock`): la propiedad existe y no es elástica; ≤ 3; inclinación finita; la ley
  en `JOINTED_LAWS`; axisimetría; acoplamiento (no drenado o consolidación); variaciones. Y la del
  postproceso (`ubiquitous`): las mismas de las familias, sin la ley. Su frase en `gui/problems.py`.
- `translate.engine_law`: con familias, `JointedRock.of(la ley de siempre, familias)` con
  `md.joint_law(propiedad)` y la inclinación en radianes.
- **El archivo 21** (lee la 20): `families` del material (si tiene) y `ubiquitous` del modelo (si
  tiene familias); `formato.md`. **La huella**: `ubiquitous` fuera (como `discharge_sections`).
- El informe y el «decidiendo»: las familias de cada material (inclinación, propiedad, criterio),
  «kn y ks no actúan en una familia» (D4), «integrada por la referencia en Python»; las propiedades
  usadas por familias en la lista de las propiedades de junta (φmáx por defecto de Barton-Bandis).
- `api/ops/model.py`: `material_set` con `families`; `ubiquitous_set` (una edición nueva de
  `model/edit.py`); el catálogo.
- **Los resultados**: `results/store.py` guarda las familias de cada material diaclasado (atributo
  JSON junto a `materials`, también en las pruebas del SSR) y `laws()` rehace la ley entera; el tipo
  `jointed_rock` con su «tensor» (γᵖ, εᵖ_n de las tres familias, NaN donde no hay) y sus seis
  magnitudes; el factor de resistencia (`results/strength.py`) con la matriz y las familias, y la
  marca de cada mecanismo (en los puntos, su estado; en los nudos, el de los puntos del elemento,
  el mayor); `results/ubiquitous.py`: el factor de un plano (D8), el de las familias y el de juntas y
  roca, y la magnitud `ubiquitous` en `queries.View` cuando el modelo tiene familias de postproceso.
- El informe del cálculo: los puntos en que desliza o se abre cada familia, por material.

### La ventana (parte C)

- `gui/dialogs/materials.py`: con las leyes elástica, Mohr-Coulomb y Hoek-Brown, el grupo «Planos
  de debilidad (roca diaclasada)»: una tabla de hasta 3 filas (inclinación, propiedad de junta) con
  añadir y quitar, y su nota (kn y ks no actúan).
- La interpretación: el color y la leyenda de los puntos con `JOINT`; las seis magnitudes cuando hay
  un material diaclasado; *Datos → Juntas ubicuas…* (`gui/dialogs/ubiquitous.py`): hasta 3 familias
  y «juntas y roca», que guarda en el modelo (con deshacer) y muestra la magnitud.

### El caso 067 (parte D, D18)

El punto del banco y la probeta de T6 (y Q8 en la suite para dos), con el cortante libre, en las
variantes de `esperado.json`; cada una un tramo de 30 escalones de εa hasta tres veces la
deformación elástica de la rotura de la referencia (el residual, un tramo más); la meseta, la σ1 del
último escalón; frente a la forma cerrada de `tests/_jointed_rock_025.py`.
