# OGR FEM2D v0.0.32

**Spec 010, parte B: el modelo y el preproceso del agua.** En `main`.

## T4: el núcleo, de v0.2.22 a v0.2.23

OGR-Core v0.2.23 trae lo que se le pidió el 2026-12-06 (spec 010, D2;
`spec/features/010-presiones-hidrostaticas/pedido_ogr_core_agua.md`): **las reglas del agua sin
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
