# El modelo y su archivo `.ogrfem2d`

> Spec 004 (RF-1 a RF-16) y ADR-0004. Código: `ogr_fem2d/model/`. Es lo que el ingeniero define, lo
> que se guarda y cómo se traduce a la entrada del mallador (`docs/malla/entrada.md`) y a la del motor
> (`docs/motor/entrada.md`).

El modelo es un **valor**: dataclasses congeladas (`model.Model`). Cada edición da un modelo nuevo, y
deshacer es volver al anterior (`history`). No hay Qt: se usa desde scripts, tests, la línea de
órdenes y el servidor MCP.

## Convenios

| Qué | Convenio | De dónde |
|---|---|---|
| Unidades | se guarda siempre en **m, kN, kPa y kN/m³**; `units` es solo el sistema que se muestra, de la lista del núcleo (`ogr_core.units`), y uno desconocido es un error. El motor recibe kPa | D5 |
| Tensión de campo | **compresión positiva**, como la escribe el usuario | D6 |
| Carga normal | **positiva cuando empuja hacia el terreno**, es decir, hacia el elemento activo del lado cargado | D6; D08 del análisis de interfaz |
| Otras orientaciones de carga | las del núcleo (`LoadOrientation`), positivas según su dirección: vertical (0, −1), horizontal (1, 0), ángulo desde la horizontal (cos a, sen a), ángulo al contorno (la tangente del tramo, en su sentido, girada a en sentido antihorario) | D6 |
| Desplazamientos | según +x y +y, como el motor | D6 |
| Cambio de signo | en un único sitio, `model/conventions.py`: la tensión de campo (por `engine/initial_stress.py`, que recibe compresión positiva) y la carga normal (el motor la quiere positiva hacia fuera del elemento) | RF-8, regla 10 |
| Fases | lista ordenada; cada una con **id estable** y nombre. Lo que depende de la fase se guarda una vez por fase, en el orden de las fases, y en el archivo como objeto con clave el id de la fase | D10 |
| Totales | carga y desplazamiento impuesto de cada fase = factor × valor; un factor 0 anula una carga; un factor `null` hace que un desplazamiento impuesto no actúe en esa fase | D10; spec 001, D2 |
| Axisimetría | x es el radio; el modelo está en x ≥ 0; una carga puntual es la del **anillo entero** | spec 002, D1 y D2 |
| Vértices | se nombran por sus coordenadas, que son exactas: una carga o una condición no dependen del orden de los vértices | — |

## Las piezas del modelo

### Contornos (`Boundary`)

| Campo | Qué es |
|---|---|
| `id`, `name` | identificador único y nombre |
| `kind` | `external` (uno, cerrado), `material` (abierto o cerrado), `excavation` (cerrado) o `stage` (abierto o cerrado: el que parte una región para excavarla por partes) |
| `vertices`, `closed` | los vértices en orden y si se cierra (sin repetir el primero) |
| `segments` | `SegmentAttr(index, arc, divisions)`, solo para los segmentos con algún atributo: el segmento `index` va del vértice `index` al siguiente; `arc` es el centro del arco menor (spec 003, D3 y D4); `divisions`, las divisiones forzadas (spec 003, D10) |

Los contornos **solo se tocan en vértices que comparten** (D15). Un tramo (`Span(boundary, start,
end)`) va del vértice `start` al `end` hacia delante en el orden de los vértices del contorno (dando
la vuelta en uno cerrado); con los dos a `None` es el contorno entero.

### Materiales, asignaciones y fases

| Pieza | Campos |
|---|---|
| `Material` | `id`, `name`, `color`; `E` y `nu` (elástico isótropo, D9; `None` hasta que se den, D16; sin uso con la ley anisótropa, spec 022); `unit_weight`; `initial_loading` (D11, abajo) |
| `Stage` | `id`, `name` |
| `Assignment` | `point` (dentro de la región), `material` (el de la primera fase, que es también el del estado inicial) y `excavated`, una bandera por fase; desde la spec 012, `materials` (el material de cada fase, vacío si es el mismo en todas; D3) y `released` (la fracción de su fuerza de excavación liberada al final de cada fase, de 0 a 1, vacía si es 1 en todas; D1); desde la spec 038 (D29), `materials_under` y `excavated_under`: donde algo se dijo de una sola fase, lo que la región tendría en ella sin eso, que es lo que toma una fase añadida detrás |

**Carga inicial** (`initial_loading`, D11):

| Modo | Tensión inicial | Peso propio | Por defecto |
|---|---|---|---|
| `field_stress` | el campo | no | con campo constante |
| `field_stress_and_body_force` | el campo | γ del material | con campo gravitatorio |
| `body_force` | ninguna | γ del material | — |
| `none` | ninguna | no | — |

### Tensión de campo

- `ConstantField(sigma_1, sigma_3, sigma_z, angle)`: σ1 ≥ σ3 en el plano, σz fuera, ángulo de σ1
  desde x en sentido antihorario, en grados (JCZ 2007, ecs. 2.28–2.30).
- `GravityField(surface, strata)`: superficie horizontal y estratos horizontales, cada uno con su cota
  inferior, γ, K y Kz (JCZ 2007, ecs. 13.1 y 13.5; spec 002, D3). Con agua, K y Kz multiplican la
  vertical efectiva, σ′v = σv − u de la primera fase (spec 010, D6).
- `SurfaceGravityField()` (spec 010, D6; `TI-GRAV`): el campo gravitatorio con la superficie real
  del terreno, en deformación plana, sin valores propios:
  - σv es el peso de la columna de suelo sobre el punto hasta el terreno, buscada en la malla con
    todos los elementos, más el agua embalsada; cada banda con su material, saturada bajo el nivel
    freático de la primera fase si el material lo pide;
  - σ′v = σv − u, con la u de la primera fase;
  - σ′h = K σ′v y σ′z = Kz σ′v, con `k` y `kz` de cada material (Davis y Selvadurai 2002, ec. 2.29);
  - bajo un talud no está en equilibrio: lo que falta lo resuelve la primera fase con campo y peso
    (spec 004, D14);
  - en el archivo, `{"kind": "gravitational_surface"}`.

En axisimetría el campo tiene que estar en equilibrio radial: K = Kz, y en el constante σr = σθ y
τrz = 0 (spec 002, enmienda de D3).

### Condiciones (`Condition`)

| Campo | Qué es |
|---|---|
| `kind` | `x`, `y`, `xy` (restringido), `free` (liberado) o `displacement` (impuesto) |
| `span` o `vertex` | dónde, uno de los dos |
| `active` | restricciones: si actúa en cada fase |
| `ux`, `uy`, `factors` | desplazamiento impuesto: los valores (`None`, la componente no se impone) y el factor de cada fase |

`Model.default_restraint` (escrito siempre) es la condición del contorno externo donde no se dice otra
cosa. Un modelo nuevo nace con `sides_base` desde la v0.0.213 (spec 042, D2): los laterales fijos en x,
la base en x e y y la superficie libre, el contorno de Griffiths y Lane (1999, pág. 391). Antes nacía
con `xy`, que fija también la superficie del terreno. Con una tensión de campo constante no hay superficie del
terreno (es una caja cortada a profundidad), y `sides_base` fija todo el contorno en x e y. Un archivo guardado conserva el suyo. Cómo se llevan a los nudos, en «La traducción».

### Cargas

| Pieza | Campos |
|---|---|
| `DistributedLoad` | `span`; `start_value`, `end_value` (kN/m, lineal en la longitud del tramo); `orientation`, `angle`; `factors`; `name` |
| `PointLoad` | `vertex`; `magnitude` (kN, o kN/m en deformación plana); `orientation` (vertical, horizontal o ángulo desde la horizontal), `angle`; `factors`; `name` |

### Revestimientos (`LinerProperty`, `Liner`; spec 013, D14)

| Pieza | Campos |
|---|---|
| `LinerProperty` | `id`, `name`, `color`; `formulation` (`euler_bernoulli`, por defecto, o `timoshenko`; D1); `layers` (capas de los componentes plásticos, 100 por defecto; D6); `components`, uno o varios `LinerComponent` |
| `LinerComponent` | `E`, `nu` (kPa; `None` hasta que se dan, como un material); `thickness` (m) o `area` (m²/m) e `inertia` (m⁴/m); `tension` y `compression` (kPa, las dos o ninguna: elástico); `unit_weight` (kN/m³, D8). En deformación plana el módulo es E/(1 − ν²), por metro (D5) |
| `Liner` | `property`; `span` (sus vigas van del principio al final del tramo: el sentido de los signos, D2); `installed`, una bandera por fase, en una sola tanda (de la instalación a la retirada, D9); `hinges`, vértices interiores del tramo (D7); `fixed_start`, `fixed_end` (el giro de cada extremo impedido); `name` |

La traducción (`model/liners.py`): las vigas sobre los nudos del tramo en su orden (Euler-Bernoulli,
una entre cada dos nudos consecutivos, dos por lado de T6; Timoshenko, una por lado, de tres nudos
con T6); un giro por nudo, común a los revestimientos que llegan a él, salvo en una rótula, donde
cada viga tiene el suyo (D3, D7); `docs/motor/vigas.md`.

### Bulones (`BoltProperty`, `Bolt`; spec 014, D14)

| Pieza | Campos |
|---|---|
| `BoltProperty` | `id`, `name`, `color`; `kind` (`end_anchored`, también el puntal; `fully_bonded`, por defecto; `interface`, de fricción o clavo; `tieback`, anclaje; D1); `E` (kPa, 2·10⁸ por defecto); `diameter` (m, 0.019) o `area` (m², uno de los dos); `capacity` y `residual` (kN a tracción, las dos o ninguna: elástico; 100 y 0); `spacing` (m fuera del plano, 1; D6); `bond_stiffness` (kN por m de bulón y por m de deslizamiento) y `bond_strength` (kN/m, `None` elástica), solo en los tipos con interfaz; `plate` (la cabeza atada a la roca, sí); `bonded_length` (m) o `bonded_percent` (20 %) de un anclaje; `pretension` (kN, solo anclado y anclaje) y `constant_force` (sí; D5). Los valores por defecto son los de la referencia (D05) y van con el resultado (regla 12) |
| `Bolt` | `property`; `head`, `tail` (un segmento libre en el plano: la malla no lo sigue); `installed`, una bandera por fase, en una sola tanda (D8); `pull` (kN, fuerza de arranque en la cabeza, positiva hacia fuera; solo con interfaz y sin placa, D9) y `pull_factors` (una por fase: total = factor × valor); `name`; `pattern` (el id de la fila con que se colocó, D7; vacío: suelto) |

La traducción (`model/bolts.py`): los cruces del bulón con los lados de la malla (con la curva del lado
de un T6), sus puntos y los elementos que los contienen, cada tipo como un bulón del motor, y los
números por metro (divididos por la separación); `docs/motor/bulones.md`.

### Juntas (`JointProperty`, `Joint`, `JointNetwork`; spec 015, D9, D10)

| Pieza | Campos |
|---|---|
| `JointProperty` | `id`, `name`, `color`; `criterion` (`elastic`, por defecto; `mohr_coulomb`; `barton_bandis`; D1); `kn`, `ks` (kPa/m; 10⁸ y 10⁷); `cohesion`, `tension` (kPa), `phi`, `psi` (grados; 35 y 0); `residual` (sí o no) con `residual_cohesion`, `residual_phi`, `residual_tension` (en Barton-Bandis, la residual es JRC = 0); `jrc` (9), `jcs` (kPa, 90 000), `phi_r` (28), `max_angle` (φmáx, 70; Barton y Choubey 1977); `ssr` (el SSR la reduce, sí; D11). Los valores por defecto son los de la referencia (D07) y van con el resultado (regla 12) |
| `Joint` | `boundary`, el id de un contorno de clase `joint` (una polilínea abierta que se corta con los demás como ellos y se recorta en el exterior; la cara ⁺ es la de su izquierda); `property`; `open_start`, `open_end` (cerrados por defecto: sus dos caras son un nudo allí, D3); `installed`, una bandera por fase, desde una hasta la última (no se retira, D7); `slips`, desde una, dentro de las instaladas («desliza desde»: elástica antes); `network` (el id de su red; vacío: suelta) |
| `JointNetwork` | `id`; `region` (un contorno cerrado); `angle` (grados desde la horizontal), `spacing` (m, normal a las juntas), `origin` (por donde pasa una); `length` (m; `None`: infinita, recortada al contorno), `bridge` (m entre dos de una línea) y `shift` (fracción de longitud + puente entre líneas); `open_ends`; `installed`, `slips`. Sus juntas se hacen al crearla o editarla (`networks.segments`) |

La traducción (`model/joints.py`): cada junta, una cadena de puntos de la entrada del mallador
(`JointInput`); los elementos junta de la malla guardada, cada uno con la ley de la propiedad de su
junta y la fase desde la que desliza, y por fase si está instalada; una condición sobre un vértice o
un tramo actúa sobre todas las copias de sus nudos; `docs/motor/juntas.md`.

### Malla

`mesh_settings` son los `MeshSettings` del mallador (spec 003). `mesh` es la malla guardada (D3):
`nodes`, `elements`, `element_region` (la **región** de cada elemento, no el material), `boundaries`
(el mapa segmento → nudos y lados del mallador), `notes`, `warnings` y `source`, la huella de la
entrada del mallador de la que salió. Desde la versión 10 (spec 015), `joints` (los elementos junta:
`joint`, `piece`, `elements`, `minus`, `plus`) y `copies` (`[nudo, [copias]]`). Desde la 11 (spec
016), cada elemento junta lleva `liner` y `side` (la cara de su revestimiento y el lado de la
interfaz; vacíos en una junta) y su elemento puede ser `null` (la cara de un revestimiento con nudos
propios), y la malla lleva `liners` (`[línea, [nudos]]`, el revestimiento de cada línea de una
interfaz o un pilote).

### Ajustes del cálculo (`SolverSettings`)

Cómo se resuelve cada fase (spec 007, D9): un bloque por modelo, el mismo para todas sus fases. Los
valores por defecto son los del motor (`engine.model.Stage`), fijados por el estudio de la spec 007
(`docs/motor/convergencia.md`).

| Campo | Qué es | Por defecto |
|---|---|---|
| `tolerance` | la norma de la fuerza desequilibrada entre la de la carga de la fase | 1e-7 |
| `max_iterations` | las iteraciones de un incremento | 50 |
| `max_cuts` | cuántas veces se parte en dos un incremento que falla, en toda la fase | 4 |
| `steps` | el número de escalones iguales | 20 |
| `factors` | la lista de factores de carga, creciente y terminada en 1 (de Souza Neto et al. 2008, §5.4.1), o `None` | `None` |
| `automatic` | (iteraciones deseadas, primer incremento, el mayor, el menor): el tamaño automático de Crisfield (1991), ec. (9.40), o `None` | `None` |
| `line_search` | la búsqueda lineal de Crisfield (1991), §9.2, con los valores de sus ejemplos | `True` |
| `cpu_percent` | el porcentaje de los procesadores lógicos que pueden usar las pruebas del SSR, de 1 a 100 (spec 009, D18): decide cuántas corren a la vez, nunca un número, y queda fuera de la huella | 50 |
| `regularized` | el camino regularizado de la spec 011: una fase con un material de ψ < φ (Mohr-Coulomb sin caída frágil o Drucker-Prager) que no converge se resuelve otra vez con un término viscoso en su retorno, se relaja con la carga quieta y se cierra con las leyes sin él (`docs/motor/convergencia.md`) | `True` |
| `regularized_kappa` | κ, el término viscoso sobre su umbral de elipticidad, η̄ = κ · 4 h_c (Vermeer y de Borst 1984, ec. 8.7), > 0 | 1.25 (el estudio de la spec 011, G3) |
| `regularized_relaxations` | los incrementos de relajación permitidos, ≥ 1 | 1000 (Griffiths y Lane 1999, pág. 391) |

Una fase se reparte de una de tres maneras: `factors` si se da, `automatic` si se da, y si no,
`steps` escalones iguales. `edit.set_solver` toma la que se le da y quita las otras dos.

**En un modelo con todos los materiales elásticos cada fase se resuelve con un escalón**, diga lo que
diga el modelo (spec 007, T7): en elasticidad los escalones no mueven el número. Lo que va con el
resultado es lo que recibió el motor.

### La reducción de resistencia (`SsrSettings`, `SsrArea`, `Material.ssr`)

Desde la spec 009 (D15). `SsrSettings` es un bloque por modelo, y sus valores por defecto son los del
motor (`engine/strength_reduction.Settings`, D1 y D2; qué significa cada uno, en
`docs/motor/reduccion.md`):

| Campo | Qué es | Por defecto |
|---|---|---|
| `active` | si se hace el SSR | `False` |
| `stage` | el id de la fase del SSR, o `None`: la última (D4) | `None` |
| `mode` | `search` (subir y bisecar, D1) o `sweep` (barrido con paso fijo, D2) | `search` |
| `initial` | la estimación: el factor de la primera prueba | 1.0 |
| `step` | el paso hacia arriba, y el del barrido | 0.5 |
| `tolerance` | la tolerancia de la bisección (absoluta) | 0.01 |
| `final` | el último factor del barrido | 2.0 |
| `f_min`, `f_max` | los límites del factor | 0.01 y 100 |
| `max_trials` | el número máximo de pruebas | 40 |

`Material.ssr`: si el SSR reduce ese material. Por defecto, marcado (D11). Un material elástico no
se reduce nunca, marcado o no.

`SsrArea(id, kind, vertices)`: un polígono cerrado de búsqueda (`search`) o de exclusión
(`exclusion`), guardado aparte de los contornos, que no entra en la malla (D12).

### El agua (`WaterSurface`, `WaterSettings`, `WaterGrid` y el agua de cada material)

Desde la spec 010 (D3, D5, D8, D9, D10, D11). Cada valor significa lo mismo que en el núcleo
(`ogr_core.hydraulic.water_rules`) y que en OGR Slip2D (P07). Lo que hace el motor con el agua, en
`docs/motor/agua.md`.

- **`WaterSurface(id, kind, vertices, name)`**: un nivel freático (`water_table`) o una línea
  piezométrica (`piezometric`). Es una polilínea abierta con la x creciendo (o bajando)
  estrictamente de un vértice al siguiente, un nivel sobre cada x. Va aparte de los contornos y no
  entra en la malla. Solo el nivel freático embalsa y decide dónde pesa el saturado.
- **`WaterSettings`**, una por modelo:
  - `gamma_w`, por defecto 9.81 kN/m³;
  - `default_hu`, la Hu de un material que no da la suya, por defecto 1;
  - `auto_hu`, la Hu automática para todos;
  - `grid`, la rejilla de presiones o `None`.
- **`WaterGrid(kind, interpolation, points)`**:
  - los puntos son `(x, y, valor)`;
  - el valor es una altura total (`total_head`), una altura de presión (`pressure_head`) o una
    presión (`pore_pressure`, kPa);
  - el interpolador es el del núcleo, `tps` (por defecto) o `idw` (D9). Chugh no está.
- **El agua de cada material**:
  - `pore_pressure`, el método: `none`, `water_table`, `piezometric`, `ru` o `constant`;
  - `water_surfaces`, el id de la superficie en cada fase (`None` en una fase: sin agua en ella).
    Solo con los dos métodos de superficie; con los demás, `()`. **No hay «la primera de su
    clase»**: el material la nombra (D11);
  - `hu` (`None`: la del modelo) o `auto_hu`;
  - `ru` y `constant_u`, cada uno con su método;
  - `use_grid`, si la rejilla le manda;
  - `sat_unit_weight` y `use_sat_unit_weight` (D5);
  - `k` y `kz`, del campo gravitatorio con la superficie real (D6).

  Un valor dado a un método que no lo lee es un problema (regla 7), y `edit.set_hydraulic` los
  devuelve a su defecto al cambiar de método.

### El flujo (`Hydraulic`, `FlowCondition`, `FlowSettings`, `DischargeSection`)

Desde la spec 017 (D3–D5, D8, D9, D11). El flujo lo resuelve el núcleo sobre la malla de cada fase
(`model/flow.py`); la formulación, en `docs/motor/flujo.md`.

- **El método `fem`** del material (`pore_pressure`): sus puntos toman la presión del flujo de la
  fase, sin succión (D6).
- **`Material.hydraulic`**, `Hydraulic` o `None`: `ks` (m/s; sin defecto), `k2_k1` (1), `angle`
  (el de K1 desde x, antihorario, 0°), `model`, la función k(ψ) del núcleo (`constant` por
  defecto, `brooks_corey`, `fredlund_xing`, `gardner`, `van_genuchten` o `user`; el *Simple* no,
  D4), `kr_min` (1e-6) y los parámetros de cada función (`None` donde no se dan; los de otra
  función, `None`, regla 7): `bc_lambda`, `bc_psi_b` (kPa); `fx_a` (kPa), `fx_b`, `fx_c`;
  `gardner_a`, `gardner_n` (succión en m); `vg_alpha` (1/m), `vg_n`, `vg_m` (`None`: 1 − 1/n);
  `user_curve`, `((succión kPa, k m/s), …)`, cuyo primer punto es Ks (con ella, `ks` es `None`).
  Un material de método `fem` la necesita; todo material activo de una fase con flujo, también
  (se comprueba al traducir, D8).
- **`FlowCondition(kind, span, vertex, active, values, seepage_face, name)`**: `total_head` y
  `pressure_head` (m), `zero_pressure`, `nodal_flow` (en un vértice, m³/s por metro, total del
  anillo en axisimetría), `infiltration` (en un tramo, m/s) y `unknown` (cara de rezume); positivos
  hacia dentro. `active` y `values`, uno por fase (`values` vacío en las clases sin valor).
  `seepage_face`, solo en un caudal (D3). Un contorno sin condición es impermeable.
- **`FlowSettings`**: `tolerance` (1e-4 m), `max_iterations` (200), `relaxation` (0.5, de 0.05 a
  1) y `max_switches` (`None`: el del núcleo, máx(25, ⌈10/w⌉)); desde la spec 018 (D2, D5),
  `transient` (no), `initial` (`steady`, el estacionario de la primera fase, o `pressure_head`),
  `initial_pressure_head` (m, solo con `pressure_head`), `time_steps` (0: el número automático del
  núcleo) y `step_iterations` (30). Desde la spec 041 (D18), `initial` admite `water_table`, con el id del nivel
  freático en `initial_surface`.
- **La retención y el almacenamiento** (spec 018, D3, D4), en `Hydraulic`, sin valores por defecto:
  `wc_sat` (θs), `wc_res` (θr), `wc_alpha` (1/m) y `wc_n` (los de van Genuchten 1980, propios de
  un material cuya función k(ψ) no es la de van Genuchten; con ella, `vg_alpha`, `vg_n` y `vg_m`
  son los de la retención) y `mv` (1/kPa; Ss = γw mv). Un material de un flujo transitorio necesita el
  mv, dado o de la elasticidad (`mv_source`: `given` o `elasticity`; spec 041, D5), y la retención si se
  desatura (spec 041, D17). Se comprueba al traducir y al resolver el flujo.
- **`Material.chi`** (spec 018, D8, D9): `none` (por defecto: la succión se corta), `bishop`,
  `bolzon`, `gudehus` o `khalili` (con `chi_se`, kPa, sin defecto); solo con el método `fem`.
- **`Stage.time`** (spec 018, D2): segundos desde el comienzo del transitorio hasta el final de la
  fase, o `None`; solo lo lee un flujo transitorio.
- **`DischargeSection(vertices, name)`**: una polilínea fuera de la malla; el caudal se integra
  sobre ella con los resultados (D10).

### El calor (`ThermalProperty`, `ThermalCondition`, `ThermalSettings`, `HeatSection`)

Desde la spec 029 (D4–D16, D19, D24). El calor lo resuelve el motor de este programa sobre la malla
de cada fase (`model/thermal.py` lo traduce; la formulación, en `docs/motor/termico.md`). Unidades
SI y fijas (D12).

- **`Material.thermal`**, `ThermalProperty` o `None`: `conductivity` (k₁, W/(m·°C), sin defecto),
  `ratio` (k₂/k₁, 1), `angle` (el de k₁ desde x, antihorario, 0°), `table` (`((T, k₁), …)`: k₁ en
  la temperatura de cada punto, lineal entre puntos y constante fuera; con ella `conductivity` no se
  usa), `capacity` (ρc, J/(m³·°C), sin defecto; la necesita un transitorio), `source` (W/m³, 0) e
  `initial` (su temperatura inicial, °C; `None`, la del modelo). Todo material del dominio de una
  fase necesita su conductividad (se comprueba al calcular, D10). Desde la spec 030, `expansion`
  (α, la dilatación térmica lineal, 1/°C, 0: ninguna): con el análisis térmico, la temperatura de
  cada fase después de la primera deforma el material en el análisis tensional (spec 030, D5–D10).
  Desde la spec 033, `freezing` (`FreezingWater` o `None`): el agua del material que se hiela, con
  `porosity`, `content` (θ, agua y hielo como agua, ≤ n), `dry_density` (kg/m³), la curva de su
  fracción no helada (`curve`: `linear` con `solidus`, `exponential` con `width` o `table` de (T, f);
  `liquidus`, 0 °C, y `residual`, 0), `latent` (sí), `capacity` (`constant`, la ρc de la propiedad,
  o `components` con `solid_heat`, J/(kg·°C)) y `law` (`""`, la conductividad de la propiedad;
  `johansen` con `solid_conductivity`, `texture` y `dry`; `cote_konrad` con `solid_conductivity`,
  `kappa_unfrozen`, `kappa_frozen`, `chi` y `eta`). Desde la spec 041 (D10), la curva `retention`, de la
  retención de `hydraulic`, y `content_source` (`given` o `flow`: el θ del flujo de la fase, con
  `content` a `None`). Los ajustes térmicos llevan las constantes del agua
  y del hielo (`water_density`, `latent_heat`, `water_heat`, `ice_heat`, `water_conductivity`,
  `ice_conductivity`; spec 033, D13).
- **`LinerProperty.expansion`** (spec 030, D9): la dilatación térmica de las vigas del revestimiento
  (1/°C, 0); cada componente se alarga (1 + ν)αΔT. Un geosintético no tiene (se niega).
- **`ThermalCondition(kind, span, vertex, active, values, h, function, name)`**: `temperature`
  (°C, en un tramo o un vértice), `flux` (en un tramo, W/m², positivo hacia dentro), `nodal_flux`
  (en un vértice, W/m; el anillo entero en axisimetría) y `convection` (en un tramo: el valor es la
  temperatura del medio, °C, y `h` el coeficiente, W/(m²·°C)). `active` y `values`, uno por fase;
  `function`, el id de una función del tiempo del modelo (`Model.dynamics.functions`, spec 028)
  que multiplica el valor (D8). `end_values` (spec 041, D9): en una temperatura sobre un tramo, su valor
  al final del tramo en cada fase, lineal con la longitud desde el del principio; vacío, el mismo en
  todo el tramo. Un vértice manda sobre un tramo en su nudo; un contorno sin
  condición es adiabático.
- **`ThermalSettings`**: `enabled` (no), `transient` (no: cada fase su estacionario), `initial`
  (`uniform` o `steady`), `initial_temperature` (°C, sin defecto), `theta` (1, de ½ a 1), `lumped`
  (no), `steps` (10) y `growth` (1) de cada fase, `tolerance` (10⁻⁴ °C) y `max_iterations` (50) de
  Picard.
- **`HeatSection(vertices, name)`**: una polilínea; el calor se integra sobre ella con los
  resultados (D19).
- **`Stage.time`** (spec 018): en un transitorio térmico, el final de cada fase en segundos desde 0.

## El archivo `.ogrfem2d`

JSON en UTF-8, con estas secciones en este orden (`ogr_file.to_dict`). Todas las claves se escriben
siempre (`null` cuando no hay nada).

| Sección | Qué lleva |
|---|---|
| `format`, `format_version`, `written_by` | `"ogr-fem2d"`, `37`, el programa y su versión |
| `summary` | `title`, `author`, `date`, `notes` |
| `units` | el id del sistema que se muestra |
| `analysis` | `plane_strain` o `axisymmetric` |
| `boundaries` | `id`, `kind`, `name`, `closed`, `vertices` (`[x, y]`), `segments` (`index`, `arc`, `divisions`) |
| `materials` | `id`, `name`, `color`, `E`, `nu`, `unit_weight`, `initial_loading`, `ssr` (desde la versión 4), `law` y `parameters` (desde la versión 3), `water` (desde la versión 5: `pore_pressure`, `water_surfaces` (`{id de fase: id o null}`, o `null`), `hu`, `auto_hu`, `ru`, `constant_u`, `use_grid`, `sat_unit_weight`, `use_sat_unit_weight`, `k`, `kz`) |
| `stages` | `id`, `name`; desde la versión 13 (spec 018, D15), `time` (s o `null`); desde la 14 (spec 019, D15), `consolidation` (`true`/`false`); desde la 15 (spec 020, D16), `kh` y `kv` (los coeficientes pseudoestáticos, x a la derecha e y arriba; 0 sin sismo) |
| el acoplamiento del agua | desde la versión 14 (spec 019, D15): en el `water` de cada material, `drainage` (`drained` o `undrained`), `porosity` y `fluid_bulk` (Kw, kPa; `null`, agua incompresible); en `solver`, `theta`. Un archivo de la 13 se lee drenado, sin consolidación y con θ = 1 |
| el transitorio y la succión | desde la versión 13 (spec 018, D15): en `flow`, `transient`, `initial`, `initial_pressure_head`, `time_steps`, `step_iterations`; en `hydraulic`, `wc_sat`, `wc_res`, `wc_alpha`, `wc_n` y `mv` (`null` donde no se dan); en el `water` de cada material, `chi` y `chi_se`. Un archivo de la 12 se lee estacionario, sin tiempos, retención, mv ni χ |
| `flow_conditions`, `flow`, `discharge_sections`, y `hydraulic` en cada material | desde la versión 12 (spec 017, D11): las condiciones del flujo (`kind`, `name`, `span`, `vertex`, `active` como `{id de fase: true/false}`, `values` como `{id de fase: valor}` o `null` en las clases sin valor, `seepage_face`), los ajustes (`tolerance`, `max_iterations`, `relaxation`, `max_switches` o `null`), las secciones de descarga (`name`, `vertices`) y la propiedad hidráulica de cada material (`null`, o los campos de `Hydraulic`, `user_curve` como `[[succión, k], …]`). Un archivo de la 11 se lee sin flujo |
| `interfaces`, `piles`, `infinite_pole` | desde la versión 11 (spec 016, D13): las interfaces estructurales (`boundary`, una línea de clase `joint`, abierta o cerrada; `liner`, la propiedad de revestimiento; `joint_plus` y `joint_minus`, la propiedad de junta de cada cara o `""`; `open_start`, `open_end`; `installed` como `{id de fase: true/false}`, de una fase a la última; `name`), los pilotes (`boundary`, abierta, la cabeza en su primer vértice; `section`, una propiedad de vigas, elástica, por pilote; `shaft`, la propiedad de junta del fuste; `spacing`, `diameter`, `perimeter` o `null`, `tip_stiffness`, `tip_area` o `null`, `tip_resistance` o `null`, `open_head`; `head_loads` como `{id de fase: [fx, fy]}` por pilote; `installed`; `name`) y el polo del contorno infinito (`[x, y]` o `null`: el centroide del exterior). Las propiedades de revestimiento llevan desde la 11 `tensile_stiffness`, `tensile_strength` y `tensile_residual` (el geosintético) y la condición `infinite`. Un archivo de la 10 se lee sin ellos |
| `joint_properties`, `joints`, `joint_networks` | desde la versión 10 (spec 015, D9): las propiedades (`id`, `name`, `color`, `criterion` y los campos de `JointProperty`), las juntas (`boundary`, `property`, `open_start`, `open_end`, `installed` y `slips` como `{id de fase: true/false}`, `network`) y las redes (los campos de `JointNetwork`, `origin` como `[x, y]`, las fases como las juntas). Un archivo de la 9 se lee sin juntas |
| `bolt_properties`, `bolts` | desde la versión 9 (spec 014, D14): las propiedades (`id`, `name`, `color`, `kind` y los campos de `BoltProperty`) y los bulones (`property`, `name`, `head`, `tail`, `installed` como `{id de fase: true/false}`, `pull`, `pull_factors` como `{id de fase: factor}` o `null`, `pattern`). Un archivo de la 8 se lee sin bulones |
| `liner_properties`, `liners` | desde la versión 8 (spec 013, D14): las propiedades (`id`, `name`, `color`, `formulation`, `layers`, `components` con `E`, `nu`, `thickness`, `area`, `inertia`, `tension`, `compression`, `unit_weight`) y los revestimientos (`property`, `name`, `span`, `installed` como `{id de fase: true/false}`, `hinges`, `fixed_start`, `fixed_end`). Un archivo de la 7 se lee sin revestimientos |
| `assignments` | `point`, `material`, `excavated` (`{id de fase: true/false}`); desde la versión 7 (spec 012, D10), `materials` (`{id de fase: id de material}` o `null`) y `released` (`{id de fase: fracción}` o `null`). Un archivo de la 6 se lee con `null` en las dos. Desde la versión 35 (spec 038, D29), `materials_under` y `excavated_under` (`{id de fase: valor o null}` o `null`); un archivo anterior se lee con `null` |
| `field_stress` | `{"kind": "constant", sigma_1, sigma_3, sigma_z, angle}` o `{"kind": "gravitational", surface, strata: [{bottom, unit_weight, k, kz}]}` |
| `default_restraint` | `sides_base` (desde la v0.0.213), `x`, `y`, `xy`, `free` o `infinite` |
| `conditions` | `kind`, `name`, `span` (`{boundary, start, end}` o `null`), `vertex`, `active` (`{id: bool}`, o `null` en un impuesto), `ux`, `uy`, `factors` (`{id: número o null}`, o `null` en una restricción) |
| `loads` | `{"type": "distributed", name, span, start_value, end_value, orientation, angle, factors}` o `{"type": "point", name, vertex, magnitude, orientation, angle, factors}` |
| `solver` | `cpu_percent` (desde la versión 4), `tolerance`, `max_iterations`, `max_cuts`, `steps`, `factors` (lista o `null`), `automatic` (`{desired_iterations, first, largest, smallest}` o `null`), `line_search`, `regularized`, `regularized_kappa` y `regularized_relaxations` (desde la versión 6) |
| `ssr` | desde la versión 4: `active`, `stage` (id o `null`), `mode`, `initial`, `step`, `tolerance`, `final`, `f_min`, `f_max`, `max_trials` |
| `ssr_areas` | desde la versión 4: `[{id, kind, vertices}]` |
| `water_surfaces` | desde la versión 5: `[{id, kind, name, vertices}]` |
| `water` | desde la versión 5: `gamma_w`, `default_hu`, `auto_hu`, `grid` (`null` o `{kind, interpolation, points: [[x, y, valor]]}`) |
| `mesh_settings` | `kind`, `nodes_per_element`, `quality_bound`, `boundary_nodes`, `max_size`, `size`, `elements`, `windows` (`[{polygon, size}]`) |
| `mesh` | `null`, o `source`, `nodes`, `elements`, `element_region`, `boundaries` (`[{name, nodes, sides, mids}]`), `warnings`, `notes` |

**Versiones.** La 2 (v0.0.17, spec 007, D9) añade `solver`, escrito siempre con sus valores. Un
archivo de la versión 1 no tiene esa clave: se lee con los valores por defecto del programa que lo
lee y se guarda como 2. La huella del modelo incluye los ajustes, así que los resultados calculados
con un programa anterior quedan obsoletos. **La 3** (v0.0.20, spec 008, D15) añade a cada material su
ley, `law` (`elastic`, `mohr_coulomb`, `drucker_prager` o `hoek_brown`), y sus parámetros,
`parameters`, todos los de la ley escritos (`null` donde no se dieron), en kPa y grados:

| Ley | `parameters` |
|---|---|
| `elastic` | ninguno |
| `mohr_coulomb` | `cohesion`, `phi`, `psi` (0 por defecto), `tension` (`null`: sin límite, D4), `residual_cohesion`, `residual_phi`, `residual_tension` (D5) |
| `drucker_prager` | `cohesion`, `phi`, `psi`, `fit` (`plane_strain` por defecto, `outer` o `inner`; D7) |
| `hoek_brown` | `sigma_ci`, `mb`, `s`, `a` o `gsi`, `mi`, `disturbance` (la conversión, con el núcleo; D8), `mg` (0 por defecto), `residual_mb`, `residual_s`, `residual_a` o `residual_gsi` |

Un material de un archivo de la versión 1 o 2 es elástico y se guarda como 3. Un parámetro de otra
ley, o una ley que el formato no conoce, se rechazan por su nombre.

**La 4** (v0.0.27, spec 009, D15) añade la reducción de resistencia:
- `ssr`, con sus ajustes, escritos siempre con sus valores;
- `ssr_areas`, las áreas;
- `ssr` en cada material;
- `cpu_percent` en `solver`.

Un archivo anterior se lee con el SSR inactivo, todos los materiales marcados y el 50 %, y se guarda
como 4. Como en la versión 2, la huella del modelo cambia (incluye el SSR), así que un resultado
calculado con un programa anterior queda obsoleto.

**La 5** (v0.0.32, spec 010, D3) añade el agua: `water_surfaces`, `water` y `water` en cada material.
Un archivo anterior se lee sin agua y se guarda como 5. La huella cambia otra vez (incluye el agua):
un resultado calculado con un programa anterior queda obsoleto.

**La 6** (v0.0.38, spec 011, H1) añade a `solver` el camino regularizado: `regularized`,
`regularized_kappa` y `regularized_relaxations`. Un archivo anterior se lee con los valores por
defecto del programa (el camino encendido, κ = 1.25 y 1000 relajaciones), que el resultado lleva, y
se guarda como 6. La huella cambia (incluye el camino): un resultado calculado con un programa
anterior queda obsoleto, aunque en un modelo sin ψ < φ los números sean los mismos.

**Escritura** determinista: un objeto con una clave por línea, una lista de números en una línea y
una lista de esas listas una por línea (vértices, nudos y elementos: el archivo se puede comparar con
git). Los números como los escribe Python (el texto más corto que se lee como el mismo número), así
que escribir lo leído da los mismos bytes.

**Lectura** estricta (`ogr_file.read`): una clave que falta, una que sobra (de una versión posterior
o un error), un valor de otro tipo o un `format_version` posterior son un `FileFormatError` que los
nombra, todos a la vez. Nada se pierde en silencio. Después, el modelo pasa sus propias reglas **como
documento** (`model.validate_document`): lo que un modelo a medio dibujar todavía puede romper
(`model.DRAWING_RULES`: sin externo o con dos, y las reglas geométricas de `regions`, como contornos
que se cruzan o una región sin material) no impide escribirlo ni leerlo, y `model.problems` lo dice;
calcular sí lo exige todo. Lo demás (tipos, identificadores, referencias, un valor por fase, las
reglas de cada material, carga y condición) sigue siendo obligatorio para escribir y para leer. Así
desde la v0.0.13 (spec 006, T11); antes un archivo tenía que tener un modelo listo para calcular.

## La traducción

### Al mallador (`translate.to_mesh_input`)

`regions.build` resuelve la geometría:

1. **puntos**: cada vértice una vez, en el orden de los contornos y de sus vértices;
2. **segmentos**: cada lado una vez; el mismo lado en dos contornos es uno (con arcos o divisiones
   distintos, error). Los de un contorno de excavación se marcan para la malla graduada;
3. **cruces**: con los predicados del mallador (exactos en los rectos, analíticos en los arcos);
4. **caras** del grafo plano, recorriendo cada medio lado con la cara a su izquierda y tomando en cada
   vértice el siguiente lado en sentido horario (en un arco cuenta su tangente; dos tangentes iguales,
   por la curvatura). Un recorrido que pasa dos veces por un vértice se parte en anillos simples;
5. **regiones**: los anillos antihorarios son contornos de región; los horarios, huecos (de su propia
   cara, o el anillo exterior de otro grupo de contornos, hueco de la menor región que lo contiene). El
   grupo que nada contiene es el del externo, y su anillo exterior tiene que ser exactamente él;
6. **asignaciones**: una por región, ni más ni menos (D15).

El orden es canónico: los anillos empiezan en su menor índice y las regiones se ordenan por su
contorno. En el `MeshInput`, la «material» de cada región es **el índice de la región**: la malla no
depende de los materiales (D3).

### Al motor (`translate.to_engine`)

- La malla guardada, que tiene que ser de este modelo: su `source` es la huella del `MeshInput` de
  ahora. Cambiar la geometría o los ajustes de malla la deja como de otro modelo (RF-11); cambiar un
  material, una fase, una condición o una carga, no.
- Un material del motor por cada material del modelo, en su orden; el de cada elemento, el de la
  asignación de su región. La tensión inicial y el peso propio, según el modo de carga inicial (D11);
  si ningún punto empieza con tensión, el motor recibe `None`.
- Por fase: los elementos activos (los de las regiones no excavadas), las condiciones y las cargas.
  Los ajustes del cálculo, los del modelo (`translate.stage_settings`; spec 007, D9), con un
  escalón si todos los materiales son elásticos.

**Condiciones a nudos** (`conditions.py`, D16):

1. cada segmento toma la unión de las restricciones de los tramos que actúan sobre él en la fase; un
   `free` no aporta nada pero dice que el segmento tiene condición; un segmento del externo sin ninguna
   toma `default_restraint`; con `sides_base`, según lo que sea el segmento (`model/terrain.py`): un lateral es
   un tramo recto con sus dos extremos en la x menor o en la mayor, la base uno con los dos en la y menor, y
   el resto, superficie; con un campo constante que no es nulo, todos en x e y;
2. cada nudo (esquinas e intermedios de los segmentos en la malla) toma la unión de sus segmentos:
   liberar un segmento no suelta la esquina del vecino (P14:82);
3. una condición de vértice sustituye, en su nudo, lo que dieron los segmentos;
4. desplazamientos impuestos: primero los de tramos, después los de vértices, que los sustituyen; dos
   valores distintos del mismo grado de libertad en el mismo nivel, error; una componente impuesta
   sustituye a la restricción de esa componente.

**Cargas a lados y nudos** (`loads.py`): una carga repartida, lineal en la longitud a lo largo del
tramo, da un `EdgeLoad` por lado de la malla, sobre el **único** elemento activo de ese lado en la
fase (ninguno o dos, error). La normal va con `normal=True` y el signo cambiado; las demás, en
componentes globales en cada esquina. Una carga puntual da un `NodalLoad` en el nudo del vértice.

## Lo que decide el resultado (`translate.deciding_values`)

La lista de cada valor que decide el resultado y no se dibujó (regla 12): las unidades (y que el
sistema mostrado no cambia los valores), el tipo de análisis, la condición por defecto del externo, la
carga inicial de cada material, cada ajuste de la malla, los ajustes del cálculo que la traducción da
al motor (los escalones, la tolerancia, las iteraciones, las particiones y la búsqueda lineal, cada uno
con si es el valor por defecto del programa o lo dio el usuario; spec 007, D9) y, en axisimetría con
cargas puntuales, que son las del anillo entero. Los resultados (spec 005) la llevan con ellos.

Con el SSR activo (spec 009, T9; `translate.ssr_values`) añade:
- la fase del SSR;
- cada ajuste de la búsqueda del modo que se usa, con si es el valor por defecto o el del usuario;
- el criterio de rotura de una prueba y las reglas de reducción con su fuente;
- si se reduce cada material;
- los avisos de ψ < φ (D7) y de los valores residuales (D10) en los reducidos;
- cuántos elementos dejan elásticos las áreas.

## El SSR para el motor (`translate.ssr_input`, `translate.area_mask`)

`ssr_input` da lo que recibe `strength_reduction.run`:
- la fase (su id, o la última);
- los ajustes de la búsqueda;
- una marca por material, en el orden del modelo (los materiales del motor son los del modelo);
- una marca por elemento, elástico o no en las pruebas;
- los procesos, por la regla del núcleo (`workers_for_share(cpu_percent)`).

Rechaza lo que el SSR no puede reducir (`model.ssr_material_problems`): un material de Hoek-Brown
marcado, o que no haya marcado ni un material plástico ni la propiedad de una junta con resistencia
(de una junta, conforme o XFEM, de una interfaz o de un pilote; desde la v0.0.192).

`area_mask` toma un elemento como el polígono que pasa por sus esquinas y, en T6, por sus nudos
intermedios, así que el lado curvo cuenta:
- con áreas de búsqueda, es elástico el elemento que no toca el interior de ninguna;
- con áreas de exclusión, el que cubre alguna.

Uno cortado sigue plástico (D12).

## Huellas (`fingerprint.py`)

SHA-256 de un JSON canónico (claves ordenadas, separadores fijos, ASCII, sin NaN ni infinitos).

- **Del modelo**: el contenido del archivo sin `format`, `format_version`, `written_by`, `summary`,
  `units`, los nombres, los colores, ni las notas y avisos de la malla, y con los ids de contornos,
  materiales y fases cambiados por su lugar (su orden es parte del modelo): renombrar un id en todas
  partes no la mueve. Cambia con todo lo que cambia el resultado, malla incluida, y con nada más
  (RF-16, ADR-0003). Las áreas del SSR se toman como sus polígonos, sin su id y en una sola forma
  (`canonical_polygon`), y la fase del SSR, por su lugar. `solver.cpu_percent` queda fuera: decide
  cuántas pruebas corren a la vez, no un número (spec 009, D18). El agua entra entera (spec 010).
  Las superficies van sin su id ni su nombre, y la superficie de cada material en cada fase, por el
  lugar de la superficie. Las tablas de la spec 012 (`materials`, `released`) entran cuando la región
  las tiene, con los materiales por su lugar, y quedan fuera cuando son `null`: un modelo sin ellas
  conserva su huella. `materials_under` y `excavated_under` (spec 038) quedan fuera: no deciden nada del
  cálculo. `integration` de la malla entra solo cuando es `"full"`: con la reducida, la huella es la de antes.
- **Del documento**: todo menos `written_by`.

## Abrir otros formatos

- **`.ogr` de OGR Slip2D** (`import_slip2d.open_slip2d`, D16): las regiones que resuelve el núcleo
  convertidas en contornos que se tocan en vértices compartidos. Se traen los materiales (sin E ni ν),
  las asignaciones y las cargas (con vértices insertados). Las restricciones son las de la
  referencia: laterales y fondo fijos, superficie libre. El informe (`Report`) dice qué se trajo, qué
  no, qué se puso por defecto y qué se cambió.
- **DXF** (`import_dxf.boundaries_from_dxf`, D13): las polilíneas del lector del núcleo, por capa, en
  los cuatro tipos de contorno. Desde la v0.0.10 (OGR-Core 0.2.7, `keep_arcs`) los `ARC`, `CIRCLE` y
  *bulges* llegan como arcos, en tramos de 90° como mucho, cada uno con su centro; las `SPLINE` se
  siguen aplanando. Desde la v0.0.12 (OGR-Core 0.2.8) cada entidad se lee en sus propias coordenadas
  (OCS): una reflejada (extrusión −Z) llega donde está dibujada, y una inclinada fuera del plano XY no
  se lee. **El informe nombra todo lo que el lector deja fuera**, con por qué: fuera del plano,
  ilegible, degenerada o de un tipo que no lee (`ELLIPSE`, `TEXT`…), contado en todo el dibujo.

## Reglas

| Regla | Qué rechaza | Dónde |
|---|---|---|
| `analysis`, `units` | un tipo de análisis o un sistema de unidades que no existe | `model` |
| `boundary`, `boundary_id`, `segment_attr` | contorno de tipo desconocido, sin cerrar cuando debe, con pocos vértices o repetidos; id vacío o repetido; atributo de un segmento que no existe, dado dos veces o vacío (regla 7) | `model` |
| `external` | ningún contorno externo, o más de uno | `model` |
| `left_of_axis` | en axisimetría, un vértice con x < 0 | `model` |
| `material`, `material_id` | E ≤ 0, ν fuera de (−1, 0.5), γ < 0, modo de carga inicial desconocido; id vacío o repetido | `model` |
| `stage` | ninguna fase; id vacío o repetido | `model` |
| `assignment`, `released` | material que no existe, banderas que no son una por fase, un material por fase que no existe o cuyo primero no es el de la región; una fracción liberada fuera de [0, 1], por debajo de 1 donde la región no está excavada, que baja mientras sigue excavada, o por debajo de 1 justo antes de que la región vuelva (spec 012, D1). Hasta la spec 012, `reactivated`: una región excavada que vuelve (RF-4) | `model` |
| `field` | σ1 < σ3, estratos que no bajan, valores negativos; un campo que el preproceso rechaza | `model`, `field` |
| `default_restraint`, `condition` | condición por defecto desconocida; condición sin sitio o con dos, en un tramo o vértice que no existe, con banderas o factores que no le corresponden (regla 7) | `model` |
| `load` | tramo o vértice que no existe, orientación desconocida (o normal en una puntual), ángulo que no hace nada (regla 7), factores que no son uno por fase | `model` |
| `mesh` | una malla guardada mal formada | `model` |
| `solver` | escalones < 1, iteraciones < 1, particiones < 0, tolerancia ≤ 0; factores que no crecen, fuera de (0, 1] o que no terminan en 1; un tamaño automático fuera de sus límites; los factores y el tamaño automático a la vez | `model` |
| `arc`, `segment_conflict`, `crossing`, `dangling`, `outside_external`, `region_unassigned`, `region_twice`, `assignment_outside` | arco que no es arco; el mismo lado con atributos distintos; contornos que se cortan fuera de un vértice compartido; extremo suelto; contornos fuera del externo; región sin asignación o con dos; asignación fuera de toda región | `regions` |
| `material_change` | cambiar el material de una región entre fases (RF-4) | `stages` |
| `mesh`, `mesh_stale`, `material_incomplete`, `condition_conflict`, `condition_inactive`, `load_not_on_boundary` | sin malla; malla de otro modelo (RF-11); material sin E o ν (D16); dos impuestos distintos en un grado de libertad; impuesto en un nudo sin elementos activos; carga sobre un lado sin un único elemento activo (RF-10) | `translate`, `conditions`, `loads` |
| `water_surface`, `water`, `grid` | superficie con un vértice, con la x que vuelve atrás, de clase desconocida o con id repetido; método que no es del núcleo, valor que su método no lee (regla 7), superficie que no es una por fase, de otra clase o ninguna en todas las fases (D11), Hu fuera de [0, 1], ru, u constante (D10), γsat, K o Kz negativos, γsat usado sin darlo, γw ≤ 0; rejilla de otra clase, de otro interpolador o sin puntos | `model` (spec 010) |
| `format`, `format_version`, `key`, `type` | no es un `.ogrfem2d`; versión posterior; clave que falta o sobra; valor de otro tipo | `ogr_file` |

Los errores del mallador y del motor se reescriben con los nombres del modelo: el contorno y el
segmento, el vértice, la región por su asignación, el material y la fase (RF-12). El original va
detrás, entre corchetes.

### Versión 15 (spec 020, D16)

- `stages`: `kh` y `kv` de cada fase.
- `materials`: `variations`, una lista de `{parameter, reference, datum, rate, cutoff}`
  (`parameter` `E` o `cohesion`; `reference` `datum` o `layer_top`; `datum`, la cota, solo con
  `datum`; `rate`, por metro de profundidad; `cutoff`, un máximo, o un mínimo con `rate` negativo, o
  `null`); la ley `power_curve`, con `parameters` `pc_a`, `pc_b`, `pc_d` y `pc_dilation`.
- `boundaries`: el tipo `tension_crack` (abierto, x estrictamente monótona).
- `tension_cracks`: el agua de cada grieta, `{boundary, water, percent, elevation, depth}`
  (`water`: `dry`, `filled`, `percent_filled`, `filled_below_elevation` o `filled_to_depth`; desde la versión 36,
  también `water_table` y `piezometric`, con la superficie en `surface`).

Un archivo de una versión anterior se lee sin nada de eso y se escribe como 15.

### Versión 16 (spec 021, D14)

- `mesh_settings`: `nodes_per_element` admite 4 y 8 (cuadriláteros, solo con la malla mapeada) y
  `kind` admite `mapped` (la malla mapeada, con su `size`).
- `mesh`: elementos de 4 u 8 nudos, en el orden de Zienkiewicz y Taylor (2000), fig. 8.10 (las
  esquinas antihorarias y, en el Q8, el nudo del lado k en el lugar 4 + k); en las notas de una
  malla mapeada, `divisions_asked`, `divisions` y `regions`.

Sin claves nuevas: un archivo de la 15 se lee igual y se escribe como 16. El cambio de versión es
para que un programa anterior diga «ábrelo con uno posterior» y no un error de la malla.

### Versión 17 (spec 022)

- `materials`: la ley `anisotropic` (spec 022, D2–D8), con `parameters` `aniso_kind`
  (`transverse` u `orthotropic`), `e1`, `e2`, `e3`, `nu12`, `nu13`, `nu23`, `g12` (kPa; `null` donde
  no se dan: la transversalmente isótropa no lleva `e3` ni `nu23`) y `aniso_angle` (grados, de x al
  eje 1, antihorario). νij = −εj/εi bajo σi (D3). `E` y `nu` del material, `null` con ella.

Sin claves nuevas: un archivo de la 16 se lee igual y se escribe como 17; la ley `anisotropic` solo
se acepta en un archivo de la 17.

### Versión 18 (spec 022, parte F)

- `materials`: la ley `duncan_chang` (spec 022, D22–D29), con `parameters` `cohesion` y `phi` (la
  resistencia, kPa y grados), `dc_k`, `dc_kur`, `dc_n`, `dc_rf`, `dc_ef` (kPa), `dc_pa` (kPa,
  101.325 si no se da), `dc_poisson` (`constant` o `bulk`), `dc_kb` y `dc_m` (`null` con
  `constant`). `E` del material, `null` con ella; `nu`, el ν constante (`null` con `bulk`).

Sin claves nuevas: un archivo de la 17 se lee igual y se escribe como 18; la ley `duncan_chang`
solo se acepta en un archivo de la 18.

### Versión 19 (spec 023)

- `materials`: la ley `cam_clay` (spec 023, D2–D7), con `parameters` `cc_m`, `cc_lambda`,
  `cc_kappa`, `cc_n` (M, λ, κ y N), `cc_pref` (kPa, la presión de N; 1 si no se da), `cc_shear`
  (`g` o `nu`), `cc_g` (kPa; `null` con `nu`), `cc_initial` (`ocr` o `pc`), `cc_ocr` y `cc_pc` (kPa;
  el de la otra forma, `null`). `E` del material, `null` con ella; `nu`, el ν constante (`null`
  con `g`).

Sin claves nuevas: un archivo de la 18 se lee igual y se escribe como 19; la ley `cam_clay` solo
se acepta en un archivo de la 19.

### Versión 20 (spec 024)

- `materials`: la ley `strain_hardening` (spec 024, D1–D4), con `parameters` `sh_hardening`
  (`source` o `table`; `source` si no se da), `sh_phi` (el φ límite, grados), `sh_psi` (el ψ
  límite, grados), `sh_c` (la cohesión intacta, kPa), `sh_ef` y `sh_ec` (εᶠ y εᶜ; `sh_ec` `null`:
  sin ablandamiento de la cohesión), `sh_table` (una lista de filas `[κ, φ, c]`, φ en grados y c
  en kPa, o `null`) y `sh_dilatancy` (`rowe` o `no_contraction`; `rowe` si no se da). Con
  `source`, la tabla es `null`; con `table`, `sh_phi`, `sh_c`, `sh_ef` y `sh_ec`. `E` y `nu`, los
  del material.

Sin claves nuevas: un archivo de la 19 se lee igual y se escribe como 20; la ley
`strain_hardening` solo se acepta en un archivo de la 20.

### Versión 21 (spec 025)

- `materials`: cada material lleva `families`, la lista de sus **familias de planos de debilidad**
  (spec 025, D20): `{"inclination": grados desde x hasta la traza de los planos, antihorario,
  "property": el id de una propiedad de junta}`; vacía en un material que no es una roca
  diaclasada. Con alguna, el material es una roca diaclasada cuya matriz es su ley (elástica,
  `mohr_coulomb` o `hoek_brown`).
- `ubiquitous`: **el postproceso de juntas ubicuas** (D21), `{"families": [...], "rock": true o
  false}` (las mismas familias; `rock`, si el factor es el menor de las juntas y de la roca). No
  entra en la huella del modelo: cambiarlo no deja los resultados viejos.

Un archivo de la 20 se lee sin familias ni postproceso y se escribe como 21; las dos claves solo se
aceptan en un archivo de la 21. En la huella, las familias entran solo si un material tiene, con su
propiedad por su lugar.

### Versión 22 (spec 026)

- `materials`: la ley `hardening_soil` (**Hardening Soil**, spec 026, D20) con sus parámetros
  `cohesion`, `phi` y `psi` (la rotura, los de Mohr-Coulomb), `hs_e50`, `hs_eoed` y `hs_eur`
  (E_50^ref, E_oed^ref y E_ur^ref en kPa), `hs_m` (el exponente), `hs_pref` (p_ref en kPa, 100 si
  no se da), `hs_rf` (R_f, 0.9), `hs_k0` (K_0^nc, o `null`: 1 − sin φ), `hs_tension` (el corte a
  tracción en kPa, 0), `hs_ocr` (1), `hs_smin` (en kPa, o `null`: p_ref/100), `hs_internal`
  (`calibrated` o `given`) y `hs_ei`, `hs_alpha` y `hs_kskc` (los parámetros internos, solo con
  `given`; con `calibrated`, `null`, y entonces `hs_e50` y `hs_eoed` se piden). `nu`, el del
  material (ν_ur); `E`, `null`.

Sin claves nuevas: un archivo de la 21 se lee igual y se escribe como 22; la ley `hardening_soil`
solo se acepta en un archivo de la 22.

### Versión 23 (spec 027)

- `statistics`: **el análisis probabilístico** (D17), `{"active", "method", "samples", "seed",
  "points", "variables"}`: si se hace al calcular; el método (`point_estimate`, `monte_carlo`,
  `latin_hypercube` —el de defecto— o `sensitivity`); las muestras de Monte Carlo y del hipercubo
  (100), la semilla (1) y los puntos de la sensibilidad (11). Cada variable, `{"target",
  "target_id", "parameter", "distribution", "std_dev", "rel_min", "rel_max", "correlated_with",
  "correlation"}`: el objeto (`material`, `joint` —una propiedad de junta— o `field`), su id (el
  del material o de la propiedad; del campo, `""` el constante o el número del estrato desde 1), el
  parámetro, la distribución del núcleo, la desviación, los límites relativos (distancias bajo y
  sobre la media) y la correlación con otro parámetro del mismo objeto (`null`: ninguna). **La
  media no se escribe**: es el valor del modelo (D4).

### Versión 24 (spec 027, ampliación, D34)

- `statistics.keep_samples`: si se guarda el archivo de resultados de cada muestra (en
  `<raíz>.samples`, D33); no cambia ningún número y queda fuera de la huella. Un archivo de la 23 se
  lee con `false` y se escribe como 24.

Un archivo de la 22 se lee sin análisis y se escribe como 23. La huella lleva el análisis solo
cuando está activo, con el material o la propiedad de cada variable por su lugar.

### Versión 25 (spec 028, D25)

- `dynamic` en cada fase y `dynamics` en el archivo: los ajustes, las funciones del tiempo, las
  cargas, los contornos y los puntos de control. Un archivo anterior se lee sin ellos.

### Versión 26 (spec 029, D24)

- `thermal` en cada material (`null` o `conductivity`, `ratio`, `angle`, `table`, `capacity`,
  `source`, `initial`) y en el archivo: los ajustes (`enabled`, `transient`, `initial`,
  `initial_temperature`, `theta`, `lumped`, `steps`, `growth`, `tolerance`, `max_iterations`), las
  `conditions` (`kind`, `name`, `span`, `vertex`, `active`, `values`, `h`, `function`) y las
  `sections`. Un archivo de la 25 se lee sin calor y se escribe como 26. La huella lleva el calor
  solo con el análisis térmico activado: los ajustes, la propiedad térmica de los materiales, las
  condiciones (sin nombres, sus tramos y fases por su lugar, con el contenido de su función del
  tiempo) y, en un transitorio, los tiempos de las fases; las secciones, nunca.

### Versión 27 (spec 030, D15)

- `expansion` en la propiedad `thermal` de cada material y en cada `liner_properties` (1/°C). Un
  archivo de la 26 se lee con 0 (sin dilatación) y se escribe como 27. La huella lleva la dilatación
  solo con el análisis térmico activado y si no es nula: un modelo sin ella guarda su huella.

### Versión 31 (spec 033, D17)

- `freezing` en la propiedad `thermal` de cada material (`null` o el agua que se hiela, con sus
  claves y `table`) y las constantes del agua y del hielo en `thermal`. Un archivo de la 30 se lee sin
  agua y con las constantes de D13, y se escribe como 31. La huella lleva el agua solo si algún
  material la tiene, y con ella las constantes: un modelo sin agua guarda su huella.

### Versión 32 (spec 033, ampliación, D29)

- `quartz` (el contenido de cuarzo, que da la k de las partículas) y `surface` (la superficie específica
  de la curva de Anderson y Tice, m²/g) en `freezing`. Un archivo de la 31 se lee sin ellos y se escribe
  como 32.

### Versión 33 (spec 034, D12)

- `advection` en `thermal` (el calor que lleva el agua: la velocidad de Darcy del flujo de cada fase en
  la ecuación del calor). Un archivo de la 32 se lee con `false` y se escribe como 33. La huella lo lleva
  solo si está activado, y con él ρ_w y c_w: un modelo sin advección guarda su huella.

### Versión 34 (spec 035, D24)

- En `thermal`: `static` (la temperatura estática: no se resuelve el calor), `grids` (las rejillas de
  temperatura: `id`, `name`, `method`, uno de los de `ScatteredField` del núcleo, y `points`, [x, y, T])
  y `climates` (los climas del balance superficial, con sus valores y las funciones del tiempo de cada
  dato).
- En cada condición térmica: `n_freezing` y `n_thawing` (los factores n de una temperatura; 1),
  `h_function` (la función del tiempo de h de una convección o un termosifón), `maximum` y `difference`
  (la regla de un termosifón) y `climate` (el clima de un balance superficial). Las clases nuevas,
  `thermosyphon` y `surface_balance`.
- `grid` en la propiedad térmica de cada material (la rejilla que da su temperatura).
- `insulation` («none», «perfect», «conductance») y `conductance` (W/m²·°C) en cada propiedad de junta.

Un archivo de la 33 se lee sin todo esto (las juntas no aíslan, ni rejillas, ni climas, ni estática) y
se escribe como 34. La huella lleva cada cosa solo donde se usa: un modelo sin nada de esto guarda la
suya.

### Versión 36 (spec 041, D13)

- `surface` en cada entrada de `tension_cracks` (el id de la superficie de los modos `water_table` y `piezometric`,
  o `null`).
- `initial_surface` en `flow` (el nivel freático del que parte un transitorio, o `null`).
- `mv_source` en la propiedad hidráulica (`given` o `elasticity`).
- `initial_excess` en cada fase (kPa, 0).
- `end_values` en cada condición térmica (`{id de fase: valor}` o `null`).
- `content_source` en `freezing` (`given` o `flow`), y la curva `retention`.

Un archivo de la 35 se lee sin nada de esto, con el mv y el contenido de agua dados, y se escribe como 36. La huella
lleva cada cosa solo donde se usa. La del agua que se hiela lleva además la retención y γw cuando los lee.

### Versión 37 (spec 042)

- `growth` en cada segmento de un contorno (D11): cuántas veces es más larga cada división forzada que la anterior, en
  el sentido del contorno; 1, iguales.
- `open_ends` de una red de juntas puede ser `null` (D5): cada extremo abierto donde llega al contorno externo.
- `max_closure` de una propiedad de junta (D16), m: el cierre máximo de Bandis; `null`, kn constante.
- La clase `spring` de una condición (D14), en un vértice, con `kx` y `ky` (kN/m por metro; en axisimetría, de todo el
  anillo).
- `cc_g_ratio` en los parámetros de Cam-Clay (D29), G/pc, y la forma `ratio` de `cc_shear`.
- `dc_dphi` en los de Duncan-Chang (D30), grados: lo que baja φ al multiplicar por diez la presión de confinamiento; 0.
- `tension` en los de Hoek-Brown (D31), kPa: el corte a tracción; `null`, el del propio criterio.
- En cada variación de un material (D32), las referencias `slope_distance` y `table`, y `table`: las filas
  `[cota, valor]`, o `null`.

Un archivo de la 36 se lee sin nada de esto y se escribe como 37. La huella lleva cada cosa solo donde se usa.
