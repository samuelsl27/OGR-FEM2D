# OGR FEM2D v0.0.73

**Fijación del núcleo: `ogr-core` v0.2.26.** Un commit propio (AGENTS.md, «Un núcleo y varios
programas»): `pyproject.toml`, el `.venv` y lo que los changelogs de las versiones 0.2.25 y 0.2.26
del núcleo piden a este programa.

## Lo que trae el núcleo

- **v0.2.25**: las líneas de corriente ya no dependen de la escala de la velocidad (el hallazgo de la
  spec 017, T7, `pedido_ogr_core_flujo.md`). **Se quita la normalización** que este programa ponía
  para rodearlo (`FlowView._directions`, `results/flow.py`): las velocidades van tal cual, y las
  líneas son las mismas.
- **v0.2.26**: el transitorio monta el almacenamiento y el agua almacenada de cada nudo elemento a
  elemento (el hallazgo de la spec 018, `pedido_ogr_core_018.md`). Ningún código de aquí cambia: no
  usaba `_node_props`, salvo el script de comprobación, que ahora solo corre la columna del núcleo.

## Lo medido

- **El caso 044** (GW-18, dos capas) en su malla: 0.22, 0.20 y **0.34 %** (B sobre A; antes 0.40 %).
  Con la malla gruesa de 0.05 m, el peor del caso 3 pasa de 0.96 % a 0.35 % y el final del caso 2 de
  0.21 % a 0.03 %: lo que daba la columna «media por área» de `nodeprops_044.txt`, en todos los
  instantes. Con el paso de 50 por fase, el 0.34 % es del tiempo, no de la interfaz.
- Ningún otro caso cambia: un nudo de un solo material da lo mismo bit a bit (CHANGELOG_v0.2.26 del
  núcleo).

## Tests

- `tests/test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.26.
- La suite entera, con la cabecera `shared: ogr_core 0.2.26`.

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.26` desde la v0.0.73 (lo corrige su sesión).
