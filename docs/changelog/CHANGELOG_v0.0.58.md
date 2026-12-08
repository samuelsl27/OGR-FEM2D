# OGR FEM2D v0.0.58

**Spec 016, parte A: los elementos infinitos, el enlace axial y la interfaz estructural en el
motor.** En `main`; no toca `rust/` (D17).

## Lo nuevo

- **El elemento infinito** (`engine/reference/infinite.py`, `docs/motor/infinitos.md`): el elemento
  mapeado de Zienkiewicz y Taylor (2000, §9.13, ecs. 9.50–9.57, leídas sobre la página), del lado
  del contorno al infinito por las rectas que salen del polo, con u lineal en ξ (el término 1/r) y
  las funciones del lado en η (lineales con T3, cuadráticas con T6); elástico, con la E y la ν de su
  triángulo; la rigidez por Gauss 2 × 3, exacta con un lado recto. Errata de la fuente: (9.57) sin
  el «+» de su primer corchete y con el coeficiente de x_Q1 mal; manda (9.56).
- **Lo que sostiene el contorno infinito** (D3): el desequilibrio del estado inicial en sus nudos
  (lo que el contorno fijo habría devuelto como reacción) es su fuerza de partida, y su rigidez actúa
  desde ahí; una pieza con un elemento infinito está sujeta por él. **El aviso** de la fuente (pág.
  233): la fase cuya carga tiene una resultante que ninguna sujeción toma lo dice
  (`StageOutcome.unbounded`).
- **El enlace axial** (`engine/reference/link.py`, `docs/motor/interfaz.md`): una barra entre dos
  nudos con un lado de holgura (no plástica: vuelve a resistir donde estaba) y un tope en el otro
  con su residual frágil (de Souza Neto et al. 2008, Box 6.1 y 7.1); lo usarán el geosintético
  (holgura a compresión) y la punta del pilote (holgura a tracción).
- **La junta con una cara de revestimiento** (D4, D9): `Joint.liner` y su elemento `None` cuando el
  revestimiento tiene nudos propios; la junta está en la fase si su otra cara lo está; `Joint.scale`
  (el fuste del pilote, D7).
- **La junta curva**: un lado de seis nudos con el intermedio sobre un arco (la pared de un túnel),
  con los ejes y el peso de Simpson tomados en cada nudo de la tangente de la cuadrática (la rotación
  de Vignollet, May y de Borst 2015, ecs. 16–17, en cada punto). Un lado recto, los números de la
  015.
- **La entrada del motor**: `Infinite`, `Link`, `EngineModel.infinites`, `infinite_pole`,
  `link_laws`, `links`, `Stage.links_active`; nueve reglas nuevas (`joint_face`, `infinite`,
  `infinite_axisymmetric`, `infinite_inactive`, `link_law`, `link`, `links_active`, `link_node`);
  `StageOutcome` con `infinite_states`, `links_active`, `link_states`, `link_values` y `unbounded`.
  El solver suma dos grupos más (`_Structures`: los infinitos y los enlaces) y la clave de la rigidez
  elástica guardada los incluye.

## Lo que se encontró (regla 6)

- **La entrada de una junta con una cara de revestimiento no cabía en D9 tal como se escribió**
  («entra con la tracción de ese triángulo»). Con el revestimiento frente a una excavación (la pared
  del túnel de STR-07), esa tracción es toda la tensión de campo, y el revestimiento se la llevaría
  de golpe; con el revestimiento entre dos juntas (un geosintético dentro del relleno), sí hace falta,
  porque si no las caras del terreno quedan desequilibradas. La regla que cubre los dos casos y la
  015: con el elemento del revestimiento sin existir (entre dos juntas), la tracción del otro; con él
  activo, la media (la 015); con él no activo (frente a una excavación), ninguna. Se ha precisado
  D9 en la spec con esa regla, para el OK de la propietaria.
- **La junta de la 015 solo admitía lados rectos** (el nudo intermedio en el centro), y la pared de un
  túnel es un arco: la interfaz de STR-07 no cabía. La fuente del elemento trata interfaces curvas, y
  se ha extendido así (arriba), sin cambiar los números de los lados rectos.
- **`tests/_lined.py` no pone los rodillos de los ejes en los nudos del abanico del hueco** (el
  centro y los nudos intermedios radiales). No importa en el caso 025, que excava el hueco en su
  primera fase; con el hueco lleno en una fase previa, esa fase se mueve tanto como la excavación (7
  mm). El nuevo `tests/_interface.py` los pone; `_lined.py` no se toca (el caso 025 sigue igual).

- **Con contorno infinito y sin peso, una fase sin carga no se resolvía**: las fuerzas de los
  triángulos del contorno y las de los elementos infinitos se anulan, y el solver medía «no hay carga»
  frente al tamaño de su suma (redondeo), así que intentaba resolver el redondeo y no convergía. Con
  contorno infinito, el nivel es ahora el tamaño de las fuerzas en juego antes de sumarse; sin él,
  nada cambia (los mismos bits). Encontrado en la parte C con el túnel por el modelo; su test, el
  hueco lleno y luego excavado.

## Lo medido

- **Lamé con el contorno a 2a e infinito** (T6, 4, 8 y 16 divisiones): ur(a) a −0.44 %, −0.056 % y
  −0.007 % de p a/(2G); con ese contorno fijo, −47 %. Con T3, también converge.
- **La interfaz del túnel del caso 025** (las mallas de su familia, 16 × 8, 32 × 16 y 64 × 32): con
  juntas muy rígidas, N es el del revestimiento adherido (+1.07 %, +0.47 % y −0.42 % de la fuente,
  los mismos que el 025); con ks = 0, N frente al deslizamiento total de Schwartz y Einstein (1980,
  2.3a): 0.58 %, 0.20 % y 0.20 %.

## Tests

- `tests/test_infinite_engine_v0058.py` (14): el elemento frente a una cuadratura independiente,
  simétrico y definido positivo, el polo de fuera rechazado; Lamé converge y el contorno fijo no; un
  bloque con peso y contorno infinito no se mueve sin carga y sí sin su fuerza de partida; R₀ solo en
  el contorno; el aviso con peso, sin él con la base sujeta o en un campo constante; las reglas; Rust
  = referencia.
- `tests/test_interface_engine_v0058.py` (6): juntas rígidas = adherido; ks = 0, sin cortante y N del
  deslizamiento total; el revestimiento frente al hueco entra sin tracción; una junta curva y un
  revestimiento entre dos juntas entran en equilibrio; la escala.
- `tests/test_links_engine_v0058.py` (10): la ley (elástica, holgura y vuelta, tope y residual, el
  lado de holgura a tracción), la tangente, la fuerza en un modelo, la caída frágil, las reglas y
  `same_data`.
- Regla 7, con mutaciones (en `tasks.md`).
