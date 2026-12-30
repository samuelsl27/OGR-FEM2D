# v0.0.189 — El núcleo, a la v0.2.38

Fecha: 2026-12-30.

**Fijación del núcleo: `ogr-core` v0.2.38** (antes, la v0.2.36 de la v0.0.181). Un commit propio (AGENTS.md, «Un
núcleo y varios programas»): `pyproject.toml`, el entorno y lo que piden a este programa los changelogs del núcleo.
Los de la 0.2.37 y la 0.2.38 dicen que nada.

## Qué se encontró

- **La CI estaba en rojo desde que salió NumPy 2.6.0 (2026-12-28)**, sin que nada de este programa hubiera cambiado.
  En la corrida de la v0.0.188, con Python 3.12 y 3.13 y en Linux y en Windows, fallaban 317 de 440 casos y muchos
  archivos no llegaban a cargarse: `'_FakePytest' object has no attribute 'mark'`. Al importar `numpy.testing`, y SciPy
  lo importa, NumPy 2.6.0 busca `pytest.mark`; el `pytest` simulado del runner del núcleo no lo tenía hasta la v0.2.37.
- **Con Python 3.11 no pasaba**: NumPy 2.6.0 pide 3.12 o más, y pip deja allí la 2.4.6.
- **No era un fallo del programa.** Solo afecta a quien corre los tests con el runner.

## Qué cambia para este programa

- **Los tests corren con NumPy 2.6.0.**
- **Un `.ogr` de Slip2D con el símbolo ▽ del nivel de agua se abre.** Es una anotación, que el cálculo no lee; la
  v0.2.36 no conoce ese valor y rechazaba el archivo entero (núcleo v0.2.37).
- **También se abre uno con un ancla helicoidal con tope** (`plate_bearing`, núcleo v0.2.38). Este programa no usa ese
  refuerzo.
- El motor y su validación no cambian. El crate de Rust, tampoco: sigue en la 0.0.188.

## Tests

- `test_model_slip2d_v009.py`, `TestAFileWithAWaterLevelMark`: un archivo con el ▽ da los mismos contornos, materiales
  y asignaciones que sin él. Con el núcleo v0.2.36 falla.
- `test_project_setup_v001.py`: la fijación (`_PIN`) y las listas de versiones, a la 0.2.38.
- La suite entera, con la cabecera `shared: ogr_core 0.2.38`, Python 3.14 y NumPy 2.6.0 en Windows: 3056 de 3056, con
  `--jobs 6` y sin fugas.

## Para OGR-Core

- La fila de OGR FEM2D en `docs/consumidores.md`: `v0.2.38` desde la v0.0.189 (lo corrige su sesión).
