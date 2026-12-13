# OGR FEM2D v0.0.102

**Spec 024, parte A (T1 a T3): el endurecimiento y ablandamiento en el motor.** Abierta por la
propietaria el 2026-12-13; la spec revisada (D1–D24), el plan y las tareas, y el caso 066 escrito
antes de medir, en su commit (T0, T0b). Sin tocar `rust/`: la ley es de la referencia en Python y la
variante de Rust, ante una fila de tipo 8, integra la fase con ella (D1), como la curva potencial,
la anisótropa, Duncan-Chang y Cam-Clay.

## Lo nuevo

- **La ley** (D1–D4): `engine/reference/strain_hardening.py`, `StrainHardening(young, poisson,
  phi, psi, cohesion, eps_f, eps_c, table, no_contraction, rows)` y `StrainHardening.tabulated(…)`,
  la de Vermeer y de Borst (1984), §6–7: el Mohr-Coulomb de rozamiento y cohesión movilizados,
  f = τ* − σ* sin φ* − c* (7.1), en tracción positiva como la fuente; κ, la deformación plástica
  efectiva (6.3); **la ley de la fuente** (el endurecimiento del rozamiento, 6.8, y el ablandamiento
  de la cohesión, 7.2) **o una tabla** (κ, φ, c), lineal en κ y constante tras su última fila (c la
  de Mohr-Coulomb, c* = c cos φ); el potencial con **la dilatancia de Rowe** (7.9) y el φcv de los
  valores límite (7.10), con la opción sin contracción.
- **El escalón** (D7): para cada κ, el retorno de Mohr-Coulomb perfecto de la 008 en forma cerrada
  con los valores movilizados; κ, la raíz de κ − κn − √⅔‖C(σᵗʳ − σ(κ))‖ por el método de Brent: el
  flujo y el endurecimiento al final del escalón. **La tangente consistente** por la función
  implícita (la matriz de la región más el término de κ, con las derivadas analíticas de sin φ*,
  sin ψ* y c*), ensamblada como en la 008 (`mohr_coulomb._tangent` acepta ahora la matriz de fuera,
  sin cambiar sus números). El vértice sin dilatancia o sin rozamiento movilizados, rechazado; un
  ablandamiento más rápido que la elasticidad, también (el motor parte el escalón).
- **El estado** (n_state 4): κ, la marca, φ* y c*. **El estado inicial** (D8), en el primer escalón
  del punto: el menor κ que admite su tensión (marcado si es > 0); si ninguno, el punto no se
  integra.
- **El modo** `SOFTENING` (16, en `laws.py`): acaba el escalón plastificando con la resistencia
  bajando con κ (D9).
- **El motor**: el tipo 8 en la tabla y en `PYTHON_ONLY`; **la tabla viaja con la ley** (D24):
  `interface.Geometry.laws`, que `solver.geometry` pone cuando alguna ley tiene tabla y la
  referencia usa para esas leyes (las demás, de su fila, que la vía regularizada cambia);
  `VALIDATED` con T6 y Q8 en los dos análisis (D12); la regla `strain_hardening` (D14): ni
  acoplamiento al agua ni valores por punto; el SSR la rechaza (D13).

## Lo encontrado

- **La fuente escribe tras la (7.4) un ritmo de κ, λ √(⅓(1 + sin φ* sin ψ*)), que su propio flujo
  en la definición (6.3) no da** (da 1 + sin² ψ*; regla 6). La pág. 33 advierte de que usa «a
  parameter which is either exactly or approximately equal to the effective strain». La ley usa la
  definición (D2).
- **La lectura de la fuente, comprobada con su figura 7.3** (`comprobaciones/figura_73.txt`): los
  picos de los cinco triaxiales salen de (7.1), (6.8) y (7.2) a 0.07–1.25 %; con c cos φ* (la 6.11)
  a 2.6–5.9 %. La c de la (7.2) es la c* de la (7.1), no la de Mohr-Coulomb.
- **El retorno es de primer orden**: con un escalón por fila del caso 066, un 20 % en εv en el ensayo
  de la tabla (`comprobaciones/error_a_priori.txt`).
- **La tabla no cabe en la tabla de materiales del motor** (16 columnas, que Rust comprueba): viaja
  con la ley (D24). Una ley reconstruida de su fila (la del archivo de resultados) no integra y lo
  dice.
- **El banco con T3 y Q4** no corre la ley: no están validados con ella (D12).

## Comprobado

- `tests/test_strain_hardening_engine_v0102.py` (18): **el punto del banco es el Euler implícito
  escrito en la forma reducida de cada ensayo** (`tests/_strain_hardening_024.be_*`) a 1e-12 en el
  triaxial (la arista), el biaxial (un lado) y el de volumen constante, con la ley de la fuente y con
  tabla; la convergencia de orden uno a la forma cerrada de la fuente; los picos de la fig. 7.3;
  una tabla de una fila es el Mohr-Coulomb de la 008 a 1e-11, y la ley de la fuente sin
  endurecimiento el de c/cos φ; el signo (contracción con φ* < φcv y dilatancia después; sin
  contracción); `SOFTENING` tras el pico; la tangente contra diferencias en el lado, las aristas, el
  vértice y la rama elástica, endureciendo y ablandando, con las dos leyes y en los dos análisis;
  el estado inicial (dentro, fuera y marcado, imposible); la descarga elástica tras el pico; el
  punto y la probeta con T6 y Q8 en los dos análisis a 1e-8 (también con tabla, por
  `Geometry.laws`); Rust delega y la tabla viaja; la ley reconstruida de su fila no integra; las
  reglas; la regla 7 con cada opción. **Mutaciones, 12 de 12.**
