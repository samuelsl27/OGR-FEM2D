# OGR FEM2D v0.0.53

**Spec 015, parte A: las juntas en el motor.** En `main`; no toca `rust/` (D13).

## Lo nuevo

- **El elemento junta** (`engine/reference/joint.py`, `docs/motor/juntas.md`): de espesor nulo entre
  dos filas de nudos coincidentes (Vignollet, May y de Borst 2015, §2), con 2 + 2 nudos (T3) o
  3 + 3 (T6), **integrado en los nudos** (Newton-Cotes: trapecio y Simpson; Schellekens y de Borst
  1993), así que cada par de nudos es un punto de la ley, desacoplado. Tracción positiva; δn positivo
  al abrirse; la cara ⁺ a la izquierda de la junta.
- **Las leyes**: elástica; **Mohr-Coulomb** con corte a tracción, Coulomb con dilatancia no asociada
  y la esquina, perfectamente plástica, con sus tangentes consistentes (Lourenço 1996, §4.2, ecs.
  4.3–4.34 sin ablandamiento); **Barton-Bandis** (Barton y Choubey 1977, ec. 2, con φr y el tope de
  70°; φr por encima de JCS), con el mismo potencial y su retorno por Newton escalar. La junta
  abierta no tiene tracción y no se le pone ningún factor de rigidez (D4). La **residual**, frágil:
  el par que llega a su pico se marca y el escalón se repite (como la 008 y la 014).
- **La entrada del motor** (`engine/model.py`, `docs/motor/entrada.md`): `EngineModel.joint_laws` y
  `joints` (`Joint`: los nudos de sus dos caras, sus dos elementos, su ley, la fase desde la que
  desliza), `Stage.joints_active`; cinco reglas nuevas (`joint_law`, `joint`, `joint_axisymmetric`,
  `joints_active`, `joint_water`).
- **El solver y las fases** (`engine/reference/solver.py`, `engine/analysis.py`): las juntas, un
  tercer miembro del grupo estructural de vigas y bulones; **las copias de un nudo que separa una
  junta sin instalar son un nudo en la fase** (su raíz, la menor; lo que actúa sobre una copia actúa
  sobre ella); un elemento junta está en la fase si está instalado y sus dos elementos activos;
  **entra en equilibrio** (D5: la media de σ·n de sus dos elementos en cada par, con el campo de cada
  uno) y sale dejando su fuerza como carga; «desliza desde la fase» (elástica antes; en esa fase la
  tracción vuelve a su superficie y la fase se resuelve); une las piezas. Por fase, `joint_states` y
  `joint_values` (σn, τ, δn, δs, el deslizamiento plástico, el modo y la marca). Sin juntas, los
  mismos números bit a bit.
- **El SSR** (`engine/strength_reduction.py`, D11): reduce las leyes de las juntas marcadas
  (`JointLaw.ssr`, sí por defecto) con las reglas de los materiales; Barton-Bandis, su resistencia
  entre F; y cuenta los elementos junta reducibles.
- **Los nudos partidos** (`mesh/joints.py`, adelantado de la parte B porque los tests del motor lo
  necesitan): `split` da a cada nudo de una junta una copia por sector (los triángulos que lo rodean,
  unidos a través de los lados que no son de junta), con los extremos cerrados (por defecto) o
  abiertos, y los elementos junta con sus dos caras.

## Tests

- `tests/test_joints_engine_v0053.py` (15): cada ley contra su fuente en un punto (Lourenço,
  Barton y Choubey escrita otra vez), admisible en 4000 pruebas; la tangente contra diferencias
  centradas en todos los modos y la de Coulomb igual a la (4.18); la residual (Mohr-Coulomb y
  Barton-Bandis); elástica antes de su fase; el elemento: el parche (T3 y T6), el sólido rígido, la
  simetría, la punta cerrada; dos bloques que se cierran p/kn exacto (con Rust también); ks = 0, caras
  lisas; **una junta sin instalar es la malla sin partir, bit a bit** (con una fuerza sobre una
  copia); una junta muy rígida es el continuo; el SSR solo reduce lo marcado; **la regla 7** (kn, ks,
  c, φ, ψ, σt, la residual y cada valor suyo, JRC, JCS, φr, φmáx, «desliza desde», la casilla del SSR).
- `tests/test_joints_stages_v0053.py` (13): la junta que entra no mueve nada en un campo constante y
  en uno gravitatorio, con T3 y T6, y su tracción es la del campo proyectado; instalada más tarde,
  tampoco; excavar una cara es la malla sin junta excavada igual; el corte directo uniforme (el pico,
  la dilatancia, la residual con el escalón repetido, «desliza desde» con todo impuesto y con los
  rodillos, que sí resuelve la fase); un bloque sujeto solo por la junta no está suelto; **el bloque
  sobre una junta inclinada desliza en F = tan φ/tan β** en el SSR; Rust = referencia; la fase de solo
  desplazamientos impuestos (abajo).
- `tests/test_engine_input_v002.py`: las cinco reglas nuevas en su tabla.
- `tests/_jointed.py`: dos bloques con una junta, rectos o inclinados (una malla estructurada
  cizallada), partidos con `mesh.joints.split`.
- **Mutaciones**, 21 de 22 detectadas a la primera y 22 de 22 al final (en `tasks.md`).

## Lo que se encontró (regla 6)

- **El motor no resolvía una fase cuyos desplazamientos impuestos solo mueven grados impuestos**
  (dicho a la propietaria antes de corregirlo y decidido por ella el 2026-12-08). El corte directo
  uniforme impone u en todos los nudos del bloque superior: la junta se cizalla, pero ningún grado
  libre recibe fuerza y el motor daba la fase por «sin carga» (`NoLoadError`), desde la spec 002.
  Ahora la escala del residuo es, en ese caso, la fuerza que piden los impuestos; un movimiento de
  sólido rígido (cuya fuerza es solo redondeo frente a la de sus términos) sigue sin cambiar nada.
  Sin impuestos, ni una operación de más.
- **El reparto en los nudos de un campo no constante no desequilibra nada** (D5 lo dejaba por
  medir): en el campo gravitatorio la junta que entra deja la fase sin carga con T3 (el campo
  constante de cada triángulo, que el trapecio reparte como el triángulo) y con T6 (el lineal, que
  Simpson integra exacto).
- **Una fase en que empieza a deslizar una junta** tenía los mismos datos que la anterior y se daba
  por igual sin resolverla; ahora se resuelve.
- **La junta abierta es plasticidad**: abierta δnᵖ, al cerrarse toma compresión desde la posición
  abierta, no desde el contacto (como en la fuente; dicho en `juntas.md`). Un modelo de huelgo
  necesitaría otra ley, que ninguna fuente leída da.
