# OGR FEM2D v0.0.68

**La fijación del núcleo sube a `ogr-core` v0.2.24** (la filtración axisimétrica, pedida por la spec
017, D2), en un commit propio. En `main`.

## Lo que cambia

- `pyproject.toml` fija `ogr-core @ v0.2.24`; el `.venv`, reinstalado desde la etiqueta
  (`pip install --no-deps --force-reinstall`). `AGENTS.md` y `tests/test_project_setup_v001.py`, al día.
- **El caso 039 (VER-GW-15) se mide ahora en la suite**: con el núcleo fijado el flujo en
  axisimetría ya no se niega. Lo medido es lo de la v0.0.67 (pared +0.15 %, h(r) 0.037 %, caudal
  +0.64 %).
- Lo que el changelog de la 0.2.24 pide a FEM2D: comparar la media de la pared del pozo y no su
  esquina (hecho así desde la v0.0.67); la sección vertical del caudal cae donde cae (su error, unas
  centésimas del caudal en una malla gruesa: el 039 mide +0.64 % con una tolerancia del 1 %).

## Pendiente

- La fila de OGR FEM2D en `docs/consumidores.md` de OGR-Core: la corrige la sesión de OGR-Core.
- Las líneas de corriente del núcleo siguen dependiendo de la escala de la velocidad (hallazgo de la
  spec 017, en `pedido_ogr_core_flujo.md`); FEM2D sigue pasando las velocidades normalizadas.
