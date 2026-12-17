# OGR FEM2D v0.0.32

**Spec 010, parte B: el modelo y el preproceso del agua.** En `main`.

## T4: el núcleo, de v0.2.22 a v0.2.23

OGR-Core v0.2.23 trae lo que se le pidió el 2026-12-06 (spec 010, D2;
`spec/completed/010-presiones-hidrostaticas/pedido_ogr_core_agua.md`): **las reglas del agua sin
proyecto**, `ogr_core.hydraulic.water_rules`. Son la presión de un material en un punto
(`pore_pressure_for`, que devuelve None si su superficie no cubre esa x), Hu y el Hu automático, la
rejilla y su recorte, los niveles del freático y del embalse, y el peso de una banda. Las funciones
del proyecto de Slip2D las llaman con los mismos bits, según su changelog, que lo comprobó con
2 048 116 respuestas idénticas.

- Su changelog (sección 2) no pide nada obligatorio a FEM2D. Para usar las reglas basta con fijar la
  etiqueta. Aquí se usan desde la T6.
- La cita del Hu automático (Duncan, Wright y Brandon 2014, ec. 7.15) viene de esta spec. El núcleo
  dice que no la comprobó en el libro; aquí sí se leyó (spec 010, «Las fuentes, leídas y
  comprobadas»).
- Cambian `pyproject.toml`, el `.venv` (`pip install --no-deps --force-reinstall`), `AGENTS.md` y
  las listas de `test_project_setup_v001` y `test_gui_window_v0014`.
- La fila de FEM2D en `docs/consumidores.md` de OGR-Core la corrige su sesión: hay que decírselo.

## T5 (y la T8 del agua): el agua en el modelo, en el archivo y en las operaciones

`model/model.py`, `ogr_file.py`, `fingerprint.py`, `edit.py`, `stages.py`, `api/ops/water.py`;
`docs/modelo/formato.md`.

- **Las superficies de agua** (`WaterSurface`): niveles freáticos y líneas piezométricas. Son
  polilíneas con la x creciendo o bajando estrictamente, aparte de los contornos y fuera de la
  malla.
- **El agua de cada material**:
  - el método del núcleo (ninguno, nivel freático, línea piezométrica, Ru o constante);
  - **la superficie de cada fase** (`None`: sin agua en esa fase), como «Stage Piezo Lines» de P07;
  - Hu o la Hu automática, ru, la u constante y el interruptor de la rejilla;
  - γsat y si se usa (D5);
  - K y Kz del campo con la superficie real (D6), que se usan desde la T7.
- **Los ajustes del agua** (`WaterSettings`): γw (9.81), la Hu por defecto (1), la Hu automática
  para todos y la rejilla (`WaterGrid`: puntos, tipo de valor, TPS o IDW).
- **Tres reglas nuevas**, con su frase y su traducción:
  - `water_surface`;
  - `water`. Entre otras cosas, rechaza un valor que el método no lee (regla 7) y un método de
    superficie sin superficie en ninguna fase (D11: aquí no hay «la primera de su clase»);
  - `grid`.
- **Formato versión 5**, que lee la 4 sin agua. La huella incluye el agua, con las superficies por su
  lugar y sin nombre. Como al pasar a la 4, un resultado calculado con un programa anterior queda
  obsoleto.
- **Las ediciones**: `set_water_surface`, `delete_water_surface` (se rechaza si un material la usa),
  `set_hydraulic`, `set_water`, `set_water_grid` y `stages.set_water_surface`. `set_hydraulic`
  devuelve a su defecto lo que el método nuevo no lee. Insertar una fase copia el agua de la
  anterior, y borrarla quita la suya. Si un material se queda sin superficie, el borrado se rechaza.
- **Las operaciones**, en un juego nuevo, `water`: `water_surface_set`, `water_surface_delete`,
  `hydraulic_set`, `hydraulic_stage`, `water_settings`, `water_grid_set` y `water_grid_delete`.
  Además, `material_set` acepta `sat_unit_weight`, `use_sat_unit_weight`, `k` y `kz`. Las
  operaciones salen ya por la línea de órdenes y el MCP. Los menús llegan en la parte C.
- **Se adelantó de la T8** lo que la T5 necesitaba: el censo de la suite exige una operación para
  cada edición pública. `field_set` con la superficie real queda para la T7, con el campo.

### Tests

- `test_water_model_v0032.py` (16 tests): sin agua, los defectos; cada regla; el archivo versión 5
  con los mismos bytes, una 4 leída sin agua y una 4 con una clave de la 5 rechazada; la huella
  (doce cambios la mueven, y el nombre y los ids no); las ediciones; las operaciones, con un paso de
  deshacer cada una y los rechazos por su nombre.
- La regla en el censo de `test_model_input_v009`, y las ediciones en el de `test_api_model_v0013`.
- **Los archivos de los casos no se tocan.** Los tests que comparan sus bytes pasan lo escrito a la
  versión 4 (`tests/_format.py`, `lines_as_version_4`, con el mismo escritor), como ya se hacía con
  la 3.
- Mutaciones (9 de 9 detectadas):
  - las reglas: la x sin monotonía, la regla 7, D11 y la clase de la superficie;
  - la huella sin el agua del material;
  - el archivo sin la rejilla;
  - el método nuevo sin limpiar los valores que no lee;
  - las fases sin el agua;
  - borrar una superficie en uso.

## T6: el preproceso del agua

`model/water.py`; `translate.to_engine`, `translate.water_values`; `field.initial_stresses`.

- **La presión de cada punto de integración, fase a fase**, con las reglas del núcleo
  (`water_rules.pore_pressure_for`). Lo propio de este programa es cómo se encuentran los datos:
  - la superficie de cada material es la que nombra su fase;
  - **un punto que su superficie no cubre impide el cálculo**, con el material, la superficie y la
    fase (D11), donde el núcleo responde None.
- **Los niveles freáticos de una fase son los que usan sus materiales en ella.** Son los que deciden
  el peso saturado, el embalse y el recorte de la rejilla. Un nivel que ningún material usa en una
  fase no hace nada en ella. Es una decisión de esta tarea: el modelo del núcleo tiene un solo
  estado, y aquí cada fase tiene su agua.
- **La columna de suelo sobre un punto** (el σv de Ru, D7) **y el terreno sobre una x** se buscan en
  la malla de la fase, por sus elementos activos (Shapely, con un `STRtree`). Cada tramo de la
  vertical pesa con su material, saturado bajo el nivel si lo pide.
- **El embalse** (D4): una presión normal γw (nivel − y) en los lados de la malla activa que dan al
  agua. Un lado da al agua si un punto justo fuera de su mitad está sobre el terreno de su x y bajo el
  nivel. No se cargan los lados de la frontera lateral ni el techo de un túnel. Un lado que el nivel
  corta lleva la presión de sus extremos, una aproximación que la malla afina.
- **El peso de cada punto** (D5): solo si algún material pide su peso saturado. Si no, ningún peso
  por punto y los mismos números que sin agua.
- **La succión cortada se cuenta** (D10), sin contar la de redondeo (el TPS sobre un plano).
- **El campo total del usuario pasa a efectivas** (σ₀ + p₁ m) en los puntos que empiezan con él, como
  decidió la propietaria en la T3. Se adelanta de la T7 porque, con agua y sin ello, el estado
  inicial ya sería falso.
- **Lo que decide el resultado** (regla 12): γw, la Hu por defecto y la automática, la succión, la
  rejilla y su interpolador, y por material el método, la superficie de cada fase, la Hu y el peso
  saturado.

### Lo que se encontró

**Los puntos sobre un lado vertical se contaban dos veces en la columna.** Los puntos de integración
del T6 están en los lados del elemento. La vertical de un punto que está en un lado vertical recorre
ese lado entero y cae dentro de los dos elementos que lo comparten. En los estratos horizontales, Ru
salía un 4 % alto en esos puntos. Ahora la vertical se toma a 1e-9 del tamaño del modelo a cada lado
del punto, y se promedian las dos columnas. Si el punto está en la frontera lateral, vale solo la del
lado de dentro: el promedio a secas la dejaba en la mitad.

### Tests

- `test_water_pressure_v0032.py` (17 tests), cada uno contra su forma cerrada:
  - el nivel freático, la línea piezométrica con Hu, la Hu automática (cos² α), Ru con estratos
    horizontales (identidad 10) y con agua embalsada, y la u constante;
  - la rejilla plana con TPS igual al nivel freático (identidad 5), y la succión contada;
  - el embalse, solo en el terreno; la línea piezométrica no embalsa (identidad 6); un nivel que
    nadie usa no embalsa;
  - el peso saturado por punto, y ninguno si nadie lo pide;
  - D11;
  - el campo total, a efectivas;
  - la regla 7 (diez ajustes) y la regla 12.
- Mutaciones (9 de 9 detectadas):
  - la superficie de la fase 0 en todas;
  - el embalse sin mirar el terreno;
  - la columna con una sola vertical;
  - D11 como seco;
  - el saturado al revés;
  - el campo sin convertir;
  - todas las superficies en cada fase;
  - sin lo que decide;
  - Ru sin el embalse.
- La comparación con `pore_pressure_at` en el proyecto del caso 005 de Slip2D va con la apertura de
  Slip2D (T9).

## T7: el campo gravitatorio con la superficie real (`TI-GRAV`) y el agua en los campos

`model.SurfaceGravityField`, `water.surface_field`, `field.py`, `ogr_file.py`, `report/info.py`,
`field_set` con `kind="gravity_surface"`.

- **El campo con la superficie real** (D6), en deformación plana:
  - σv es la columna de suelo sobre cada punto hasta el terreno, en la malla con **todos** los
    elementos (el estado inicial es anterior a cualquier excavación), con el agua embalsada;
  - σ′v = σv − u, con la u de la primera fase;
  - σ′h = K σ′v y σ′z = Kz σ′v, con K y Kz de cada material (Davis y Selvadurai 2002, ec. 2.29);
  - un material que empieza con el campo sin K o Kz se rechaza por su nombre.
- **En el campo de estratos, con agua, K y Kz multiplican la vertical efectiva.**
- El aviso viejo de la apertura de Slip2D, que decía «spec 009», dice ahora dónde está el campo.

### Lo que se encontró

**Un punto sobre el nivel freático tomaba el peso de arriba.** Con el nivel en el contacto de los dos
estratos, los puntos de los lados que están sobre él (los del medio del lado, en un T6) tomaban el
peso natural aunque su elemento estuviera debajo. El campo no estaba en equilibrio y la primera fase
movía 2.5e-6 m. Ahora un punto sobre el nivel toma el lado de su elemento (por su centroide), y el
campo con agua no se mueve.

### La identidad del SSR (G&L, pág. 390; spec 009, D13), medida

El caso 019, grueso y asociado, con tolerancia 0.01. Con el peso como campo de la superficie real
(K = Kz = ν/(1 − ν)) y con el peso desde cero sale **el mismo intervalo**:

| h | T6 | Peso desde cero | `TI-GRAV` |
|---|---|---|---|
| 4 | 59 | [1.5, 1.5078] | [1.5, 1.5078] |
| 2 | 291 | [1.4375, 1.4453] | [1.4375, 1.4453] |

### Tests

- `test_water_field_v0032.py` (10 tests):
  - en terreno horizontal, el campo con la superficie real es el de estratos;
  - con K = ν/(1 − ν), la primera fase no mueve nada (≤ 1e-12 m): en seco, con el nivel en el
    contacto y el saturado debajo, y con agua embalsada;
  - K sobre la efectiva en el campo de estratos;
  - el estado inicial, antes de excavar nada;
  - el SSR con el campo o desde cero, el mismo intervalo;
  - lo que necesita, el archivo, la operación y el informe;
  - la regla 7.
- En `test_water_pressure_v0032`: el punto sobre el nivel, y la conversión del campo total con un
  campo constante (el de estratos toma ahora K sobre la efectiva).
- Mutaciones (7 de 7 detectadas):
  - sin restar u;
  - K sobre la total en los estratos;
  - el punto sobre el nivel sin su lado;
  - sin el embalse;
  - sin pedir K;
  - el archivo sin el campo;
  - la columna con los elementos de la fase. Esta no se detectaba al principio, y se añadió el
    test del estado inicial.

## T8: las operaciones

Hechas en la T5 (las del agua y `material_set` con γsat, K y Kz) y en la T7 (`field_set` con la
superficie real). El catálogo, regenerado (`docs/operaciones/catalogo.md`).

## T9: la apertura de un `.ogr` de OGR Slip2D trae el agua

`model/import_slip2d.py` (`_water`), `import_messages.py`.

- **Lo que se trae**:
  - los niveles freáticos y las líneas piezométricas. Una dibujada de derecha a izquierda se da la
    vuelta, y se dice;
  - γw, la Hu por defecto y la automática;
  - la rejilla, con el tipo que dice su método de agua y su interpolador;
  - el agua de cada material: método, Hu, ru, u constante, el uso de la rejilla y el peso saturado.
- **D11**: un material que no nombraba superficie toma la que resuelve el núcleo
  (`resolve_water_surface`, la primera de su clase), escrita explícita, y el informe lo dice.
- **Lo que no se trae, dicho**: la succión de una rejilla (D10), la presión por elementos finitos
  (fase 4), el desembalse, el exceso de presión, el agua transitoria, φb y el no drenado. Los textos
  que decían que el agua no se traía, cambiados.
- **La misma u que OGR Slip2D**: en el talud de Arai y Tagyo ej. 3 (SLP-12), abierto, mallado y con
  E y ν, la presión de cada punto de integración es la de `pore_pressure_at` del núcleo sobre el
  proyecto de Slip2D en ese punto, **bit a bit**: la regla es la misma función (D2).

### Tests

- `test_water_import_v0032.py` (5 tests); `test_model_slip2d_v009`, al día.
- Mutaciones (6 de 6 detectadas): sin resolver la superficie; sin dar la vuelta; la rejilla sin su
  tipo; sin el saturado; sin decir la succión; sin γw.

## T10: los resultados

`results/store.py`, `results/quantities.py`, `results/queries.py`, `model/conventions.py`;
`docs/resultados/formato.md`.

- **El `.h5`**: una fase con agua guarda la presión de cada punto (`pore_pressure`, opcional, sin
  cambiar `format_version`), y su `stress` es la efectiva. Al leerla, la fase lleva sus presiones. Un
  archivo de antes no tiene presión: no tenía agua.
- **Las magnitudes**:
  - las de siempre, `sigma_*`, `p`, `q`…, son **totales**;
  - las efectivas, nuevas, son `sigma_xx_eff`, `sigma_yy_eff`, `sigma_z_eff`, `sigma_1_eff`,
    `sigma_3_eff` y `p_eff`;
  - la presión, `pore_pressure`, se lee como el tensor (p, p, p, 0) para que lo lea todo lo que lee
    una tensión;
  - **el factor de resistencia se calcula sobre la efectiva**, que es la que ven las leyes;
  - la conversión, en un único sitio: `conventions.user_total_stress`.
- **Los valores en los nudos**: los que guardó el cálculo son de la efectiva. La total se recupera de
  la total cuando hay agua.
- **El resumen** da los extremos de la presión y de las efectivas solo cuando hay agua.
- El informe y lo que decide el resultado ya llevaban el agua (T6). La interpretación (sus nombres en
  castellano y de dónde sale cada valor) queda lista para la parte C.

### Tests

- `test_water_results_v0032.py` (4 tests):
  - el archivo con agua y sin ella;
  - la total igual a la efectiva más u en cada punto, y lo mismo en los nudos;
  - sin agua, son una;
  - el resumen;
  - lo que decide, en el archivo.
- En `test_results_quantities_v0011` (las clases nuevas del catálogo) y en `test_gui_files_v0014`:
  el informe de la apertura ya no dice que el agua no se trae.
- Mutaciones (6 de 6 detectadas):
  - el escritor sin p y el lector sin p;
  - la total sin p;
  - el recuperado guardado usado con agua;
  - el resumen sin filtrar;
  - la presión leída de la componente de cortante.
