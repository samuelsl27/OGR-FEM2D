# OGR FEM2D v0.0.106

**Spec 025, parte A (T1 a T4): la roca diaclasada en el motor y el banco con el cortante libre.**
Abierta por la propietaria el 2026-12-14; la spec revisada (D1–D24), el plan y las tareas, y el caso
067 escrito antes de medir, en su commit (T0, T0b). Sin tocar `rust/`: la ley es de la referencia en
Python y la variante de Rust, ante una fila de tipo 9, integra la fase con ella (D13), como las
leyes de las specs 020 a 024.

## Lo nuevo

- **La ley** (D5, D7, D11, D12): `engine/reference/jointed_rock.py`, `JointedRock.of(matrix,
  families)` con `Family(angle, law)`: una **matriz** de la 008 (elástica, Mohr-Coulomb con su corte
  a tracción y su residual, Hoek-Brown con su residual) y **1 a 3 familias de planos** difuminados,
  cada una con la inclinación de su traza (desde +x, antihoraria, el convenio de la 022) y la ley de
  una propiedad de junta de la 015 (`joint.JointLaw`: Coulomb o Barton-Bandis, pico y residual, ψ,
  corte a tracción; kn y ks no actúan, D4). En cada plano, σn = n·σn y τ = s·σn (JCZ 3.21–3.22); el
  corte f = |τ| − τ_s(σn) con el potencial |τ| + σn tan ψ y la tracción f = σn − σt asociada; el
  flujo de Koiter con todas las superficies (de Souza Neto et al. 2008, ecs. 6.73–6.78), sin
  componente z de los planos.
- **El escalón** (D5): el Euler implícito de todos los mecanismos a la vez, con **la parte de la
  matriz reducida a su propio retorno** desde la prueba menos la deformación plástica de los planos,
  σ(λ) = matriz.integrate(σn, estado, Δε − Σ λ m) (exacto porque la matriz es isótropa; una
  reducción nuestra, comprobada con todas las condiciones del estado final), y los multiplicadores
  de los planos sobre **un conjunto activo tentativo**, como los sistemas de deslizamiento de un
  cristal (Box 16.3): una actualización rápida desde los mecanismos violados (fuera el multiplicador
  más negativo, el signo de τ corregido, dentro el más violado) y, si no acaba, todas las
  combinaciones por orden (menos mecanismos primero), la primera válida. Un mecanismo, Brent; varios,
  Newton con el jacobiano (16.70) y mitades. **La tangente consistente**, C_m − C_m M (G C_m M)⁻¹ G
  C_m, con la de la matriz.
- **El estado** (2 + 4F) y **el modo**: la marca y el modo de la matriz; por familia su marca, su
  deformación plástica de corte (con signo) y la normal, y su modo (desliza, abierta); **el bit
  `JOINT` (32)** en `laws.py` cuando una familia plastifica.
- **La caída frágil por mecanismo** (D10): el contrato de ley gana `marks_mechanisms` y `reached`;
  el solver (`solver.py`, «The brittle drop») marca los mecanismos que la ley dice que llegaron a su
  pico y repite el incremento, como con la marca única de la 008. El camino regularizado (011) no se
  elige con ellas.
- **El motor** (D13–D16): el tipo 9 en la tabla y en `PYTHON_ONLY`; la fila con E, ν, el tipo de la
  matriz, el número de familias y los parámetros de la matriz; **las familias viajan con la ley**
  (`Geometry.laws`, como la tabla de la 024: `solver._travels`); `VALIDATED` con T6 y Q8 en
  deformación plana, y las reglas de su matriz (Hoek-Brown, T6); la regla `jointed_rock`: ni
  axisimetría, ni acoplamiento al agua, ni valores por punto. **El SSR** (D9): la matriz por su regla
  (Hoek-Brown, rechazado como siempre) y cada familia por la de su junta (`joint.reduced`, con su
  casilla).
- **El banco con el cortante libre** (D17): `laboratory.Test.shear` (`"held"` o `"free"`): con
  `free`, τ = 0 y γ libre en deformación plana con la lateral en tensión; en el punto, γ es una
  incógnita más; en la probeta, la base apoyada con un solo nudo fijo en u y la presión lateral en
  las dos caras.
- `docs/motor/leyes.md`, `entrada.md` y `ensayos.md`, al día.

## Lo encontrado

- **La Fig. 4.18 de Jaeger, Cook y Zimmerman (2007) tiene los ejes mal rotulados** (regla 6): dice
  σ1/S_o y σ3/S_o, y sus números son de S_w (con S_o = 2 S_w): con las ecuaciones impresas las
  mesetas serían 3.84 y 7.53, y la figura muestra 7.7 y 11.4, lo que dan las ecuaciones con σ/S_w
  (`spec/completed/025-roca-diaclasada/comprobaciones/figura_418.txt`). Las ecuaciones son las que se
  usan.
- **Ninguna fuente local describe el retorno de una roca con planos difuminados** (Zienkiewicz y
  Pande 1977 y Azami et al. 2012 no están): el algoritmo se arma con piezas de de Souza Neto et al.
  (2008) y una reducción nuestra; con flujo no asociado el conjunto activo puede no ser único, y el
  orden de la búsqueda es la decisión (D5).
- **Con incrementos muy grandes, la matriz en su corte a tracción y los planos en tracción**, puede
  no haber conjunto válido (un 7 % de los incrementos aleatorios de 3·10⁻³ con E = 10⁵ kPa; ninguno
  con 3·10⁻⁴): la ley lo dice (`ReturnMappingError`) y el motor parte el escalón.
- **El banco no podía ensayar una ley que acopla el cortante**: lo rechazaba («the law couples what
  the specimen cannot hold»). Con el cortante libre, sí (también la anisótropa girada de la 022).
- **El núcleo tiene otro Barton-Bandis** (de equilibrio límite, el tope del ángulo en 75° y la
  pendiente por diferencias): no es un error, es de otro método; la ley usa el de la 015 (D7, D23).

## Comprobado

- `tests/test_jointed_rock_engine_v0106.py` (15): **la meseta del biaxial en el punto, con el
  cortante libre, es la de JCZ (4.42) y (4.45)** a 10⁻⁹, con planos de Coulomb (β de 0° a 120°,
  también negativos) y de Barton-Bandis, una familia y dos perpendiculares, matriz de Mohr-Coulomb y
  de Hoek-Brown; los planos muy resistentes dan la matriz bit a bit (tensión, modo y tangente); **el
  estado final cumple las ecuaciones del escalón** (la tensión es el retorno de la matriz desde la
  prueba menos la deformación de los planos, todos dentro, los activos en su superficie, λ ≥ 0, el
  signo de τ) con una, dos y tres familias y las tres matrices; la tangente contra diferencias; el
  signo (desliza con γᵖ del signo de τ y se abre tan ψ de lo que desliza; `JOINT`); `reached` por
  mecanismo, y **el residual de un plano en la probeta cae a la resistencia residual de la forma
  cerrada** (el solver marca); el cortante libre con una ley isótropa es el sujeto, y con un plano
  inclinado la probeta (T6, Q8) es el punto a 10⁻⁸; lo que no se puede, rechazado; Rust delega y las
  familias viajan; la ley rehecha de su fila no integra; las reglas; el SSR; la regla 7.
  **Mutaciones, 12 de 12** (la tangente sin su corrección, el signo de ψ en el flujo, el signo de
  la resistencia de Coulomb, `reached` sin mirar el residual, λ negativos admitidos, γᵖ sin signo,
  el SSR sin las familias, la presión de una sola cara lateral, el solver sin poner las marcas, el
  bit `JOINT`, la regla de la axisimetría y el plano girado 90°); una más, la normal cambiada de
  sentido (n → −n), sobrevive porque es el mismo plano (una mutación equivalente) y se sustituyó
  por el giro.
