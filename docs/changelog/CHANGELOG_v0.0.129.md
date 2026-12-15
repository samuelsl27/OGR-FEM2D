# OGR FEM2D v0.0.129

**La leyenda de la interpretación, con la procedencia de los estados de las leyes.**

## Lo encontrado

- **Dibujar un estado de Cam-Clay, de la ley con endurecimiento, de Hardening Soil o de una roca
  diaclasada daba un `KeyError`** (specs 023 a 026): la leyenda dice de dónde sale cada magnitud
  (`SOURCE_TEXT` de `gui/interpret/window.py`) y no tenía esas cuatro clases. Se vio en la spec 028
  (T14), al darle las suyas a la velocidad y la aceleración, y se anotó sin corregir (regla 6); la
  propietaria pidió arreglarlo el 2026-12-15. Ningún test dibujaba esos estados en la ventana.

## Lo nuevo

- Los cuatro estados dicen «Recuperados en los nudos (SPR, material a material)»: son valores de los
  puntos de integración recuperados como las tensiones (`queries.View.recovered`).

## Tests

- `tests/test_gui_state_legend_v0129.py` (2): el censo (toda clase y todo convenio del catálogo con su
  texto y su español) y, en el túnel de los tests de cada ley calculado, cada magnitud de su estado
  dibujada con su leyenda. Sin el arreglo, los dos fallan (el de las leyes, con `KeyError: 'cam_clay'`).

**Mutación**: `cam_clay` fuera de `SOURCE_TEXT`; los dos tests fallan.

## Versión

0.0.129 en `ogr_fem2d/__init__.py` y `pyproject.toml`.

---

© 2026 Samuel Sáez López — UPCT — AGPL-3.0-or-later
