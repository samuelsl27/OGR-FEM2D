# OGR FEM2D v0.0.18

**Fase 2, spec 008, parte A: el contrato de ley y el Mohr-Coulomb completo** en el motor. En la rama
`dev/leyes-plasticas` (D2: toca `rust/`). Este archivo cuenta lo que fue entrando, tarea a tarea.

## T0 — La spec, el plan y las tareas (2026-12-03)

Revisados contra el código, el núcleo `v0.2.13`, OGR Slip2D, las fuentes y las fichas, y aprobados
con D1–D16 (`spec/features/008-leyes-plasticas/`, commit `a5ee0d3`). Lo que se encontró al
revisarla:

- **El motor no tiene variables de estado**: la frontera con las variantes pasa tensiones y nada más.
  El residual (y la fase 5) pide ampliarla, y eso toca `rust/` (D2).
- **El modelo de usuario sigue siendo elástico**: el Mohr-Coulomb del modelo, la resistencia de los
  archivos de Slip2D, el estado de plastificación y el factor de resistencia los dejaron aquí las
  specs 004, 005 y 007 (parte C).
- **VER-STR-30 es incoherente**: con su tabla (c = 30 MPa, φ = 30°, q = 30 MPa) la resistencia a
  compresión es 103.9 MPa > 2q y el hueco no plastifica. Se hará con parámetros propios (D13).
- **dSN trae dos casos con solución publicada** que el borrador no tenía: la zapata corrida con
  φ = 20° frente a Prandtl (14.8 c) y la circular en axisimetría frente a Cox et al. (20.1 c).
- **Clausen (2007) fija el signo del corte a tracción**: f_R = σ1 − σt con σ1 la mayor y tracción
  positiva (ec. 5.25).
- **Ninguna fuente da un algoritmo para la caída frágil a residual ni el factor de resistencia**: los
  dos son decisiones (D5, D10), validadas con soluciones cerradas e identidades.
- Erratas nuevas de dSN: p. 327 (α y β del vértice de Drucker-Prager con las barras cambiadas; manda
  SUDP) y el Box 8.10.
- Las fuentes de los huecos frágiles, de pago, las consiguió la propietaria (Hoek y Brown 1980, Park y
  Kim 2006, Sharan 2003, Carranza-Torres 2004); la bibliografía quedó ordenada por temas.

## T1 — El contrato y el estado (2026-12-04)

**El contrato** (D1), `engine/reference/laws.py`: una ley da `n_state`, `integrate(stress, state,
strain_increment)` (tensión, estado, modo y tangente consistente del escalón) y `replace(**cambios)`.
La elástica y el Mohr-Coulomb pasan a él sin cambiar ninguna cuenta: `solver.update_stress`, que hacía
el trabajo por tipo de material, ahora llama a la ley. El modo es un conjunto de bits (`SHEAR`,
`TENSION`, `RESIDUAL`); el Mohr-Coulomb de hoy da `SHEAR` en todos sus retornos. Documentado en
`docs/motor/leyes.md`.

**El estado en el bucle** (D2): `solve_stage` guarda el estado del principio del escalón junto a sus
tensiones, lo pasa a la variante en cada iteración y solo se queda con el que dio el escalón que
converge. `StageResult` y `StageOutcome` llevan el estado y el modo de cada punto, y `analysis` pasa el
estado de una fase a la siguiente. La variante recibe el estado **solo si alguna ley del modelo lo
guarda**: Rust y la de NumPy, que todavía no lo llevan (la T3), siguen igual con los modelos de hoy, y
una variante que no devuelve el estado de una ley que lo guarda se rechaza por su nombre. El estado y
el modo quedan fuera de la comparación de `StageOutcome` hasta que el `.h5` los guarde (T19), como
hizo la 007 con los incrementos.

**Bit a bit**: la huella de los casos (`comprobaciones/huella_casos.py`: el anillo de Mohr-Coulomb con
ψ = 0 y ψ = φ en dos mallas, con la referencia y con Rust; la zapata del caso 008 en dos fases; un
modelo elástico de tres fases), 60 de 60 resultados iguales bit a bit con los del `main` de antes.

**El test**, `tests/test_law_contract_v0018.py`, 12 tests: la elástica y el Mohr-Coulomb por el
contrato dan bit a bit lo de antes (400 estados aleatorios, las cinco regiones del retorno); la copia
con otros parámetros; una ley que guarda menos variables deja las demás; con una ley de prueba que
guarda una y una variante que la incrementa en cada llamada, el estado final del anillo con
particiones es el número de incrementos convergidos, aunque la variante se llamó muchas más veces y
siempre con el estado del principio del escalón; el estado inicial y el de fase a fase; una variante
de las de antes sigue resolviendo un modelo sin estado; el modo llega al resultado, igual en Rust.
Mutaciones, 7 de 7 cazadas: el estado guardado en cada iteración, el del incremento partido guardado,
las columnas de más perdidas, el estado inicial ignorado, el de una fase sin pasar a la siguiente, el
modo del Mohr-Coulomb a cero y `replace` sin cambiar nada.
