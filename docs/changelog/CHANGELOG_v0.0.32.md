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
