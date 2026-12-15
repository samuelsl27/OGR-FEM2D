# OGR FEM2D v0.0.139

**Spec 031, T0, T0b y parte A (T1 a T4): las juntas XFEM en el motor.** Abierta por la propietaria el
2026-12-15; la spec revisada (D1–D25), el plan, las tareas, el borrador 036 de la partición (D1) y los
casos 081 a 083 escritos antes de medir, en su commit. Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **Las fuentes**, bajadas con su permiso de copias abiertas y anotadas en el índice de la bibliografía
  (§12): Belytschko, Moës, Usui y Parimi (2001), Daux et al. (2000), Moës, Dolbow y Belytschko (1999) y
  la tesis de Wells (2001), cap. 5. Ninguna estaba en la carpeta; T13 resolvía su errata (J(x_j) por
  J(x_k)) con ellas.
- **La spec se parte** (D1): la 031 es la junta XFEM del análisis tensional estático en deformación
  plana, T3 y T6; el agua, la consolidación con drenes y el dinámico, al borrador **036**.
- **`mesh/xfem.py`** (D2–D6): el enriquecimiento de Heaviside desplazado escrito como **una copia del
  nudo por trozo de su soporte** (Daux et al. 2000, ecs. 10–14 y §3.2): las caras de cada elemento
  cortado, los trozos de cada nudo, las astillas (τ = 10⁻⁴, ecs. 18–19 de Daux et al.), las copias, los
  elementos renumerados, las partes y sus triángulos, los tramos de junta (dentro de un elemento o por
  un lado), la longitud representada de cada junta y qué lados toca cada copia.
- **`model/xfem.py`**: la regla del elemento llevada a cada triángulo de una parte (1 punto en el T3, 3
  en el T6) y la entrada del motor.
- **El motor** (D11, D12): `CutElement`, `CutPoint` y `XfemSegment` en `EngineModel`, `Stage.xfem_active`;
  **los puntos de un elemento cortado son puntos normales** con los nudos de su parte, así que Rust los
  integra sin cambios; `points_of(e)` y `element_nodes(e)` sustituyen al número fijo de puntos por
  elemento en `analysis.py`; `jt.SystemSegment`, el tramo con el salto interpolado de las dos partes,
  en el mismo grupo que las juntas de la 015 (estados, marcas, residual y resultados); los alias de las
  copias de una junta no instalada; el peso propio, las cargas puntuales y de lado y la fuerza de
  excavación de un elemento cortado, en las copias de sus partes; el estado con que entra un tramo
  (D8); la regla `xfem` (axisimetría, cuadriláteros, infinitos, bulones, revestimientos o enlaces en
  nudos con copias, agua, dinámico, agua acoplada, deformación térmica).
- `docs/motor/xfem.md`; `docs/motor/entrada.md`, los campos y la regla.

## Lo encontrado

- **Las condiciones de contorno sobre las copias** (D25, para su OK): Wells (2001, §5.3.1) anula el
  enriquecimiento en todo nudo con condición; con una junta que no llega al contorno restringido eso ata
  el bloque del otro lado (el parche daba un error de 9 veces la presión). La condición de un lado se
  aplica a las copias cuyo trozo lo toca.
- **Una junta XFEM muy rígida no es la malla sin ella**: con salto nulo, el espacio enriquecido aún deja
  quebrar la deformación a través de la junta (un grado más por elemento cortado). En el parche con
  k = 10⁸, el 0.9 % con T3 y 2·10⁻⁵ con T6; la identidad de la 015 pasa a compararse con el medio
  continuo (caso 081).
- **La tensión de una astilla no representa nada** (D4): unida a la copia del otro lado, el triangulito
  da tensiones grandes en un área despreciable (10⁻⁵ en el parche); es lo que hacen las fuentes.
- De paso, en la geometría: los cortes con los lados calculados por dos elementos vecinos difieren en
  10⁻⁹ y un solape de ese tamaño unía los dos lados de la junta (un tramo de lado menor que 1000 ε es un
  punto); y dentro del elemento de un cruce cada junta tiene que partirse en el cruce.

## Pruebas

`tests/test_xfem_v0139.py`, 19 tests: la geometría (pasante, punta, cruce en X, por los lados, pesos,
τ y la regla 7, el contorno exterior); **el parche exacto** con una junta oblicua, dos en X y una que
acaba en el lado cargado, T3 y T6, referencia y Rust; el peso propio exacto con T6; **la junta por los
lados = la de la 015** a redondeo; la junta no instalada = la malla sin ella, también excavando un
elemento cortado; la rigidez que acerca a la malla sin junta; las reglas. Mutaciones: 8 de 8.
`tests/_xfem.py`, el cuadrado con juntas XFEM. `test_engine_input_v002`, el caso de la regla `xfem`.
