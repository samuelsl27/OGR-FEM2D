# v0.0.195 — El diálogo de Estadística se abre sin un error interno

Fecha: 2026-12-31.

## Qué hay

- Al abrir «Ajustes del análisis probabilístico» con el análisis ya activo, el programa lanzaba un `StopIteration`.
  Corregido, con el OK de la propietaria («Sí, corrígelo», 2026-12-31).
- `show_settings` marca ahora el método antes que la casilla «activo». Son las mismas dos líneas, en otro orden.
- No cambia ningún resultado ni lo que el diálogo enseña.

## Qué se encontró

- **Estaba desde que existe el diálogo** (v0.0.116, spec 027). La casilla «activo» avisa al marcarse, y ese aviso
  pregunta qué método está elegido. En ese momento no había ninguno.
- **No se veía.** Qt no pasa a quien llama una excepción de una de sus señales: la escribe por la consola y sigue. El
  diálogo acababa bien relleno, porque la última línea de `show_settings` vuelve a preguntarlo todo. Por eso pasaban
  los tests, con el error escrito dos veces en el registro de la suite, y ahí se vio al preparar el PR 9.
- Ningún otro diálogo busca así el botón marcado, y en ese registro no hay más errores de este tipo.

## Tests

`test_it_opens_active_without_an_error`, en `tests/test_gui_statistics_v0116.py`: abre el diálogo con el análisis
activo y cada uno de los métodos, restaura los valores por defecto y comprueba que `sys.excepthook` no recibe nada. Con
el orden anterior falla con `StopIteration()`.

## Suite

La suite entera, con `ogr_core 0.2.41`, Python 3.14 en Windows y `--jobs 6`: **3078 de 3078**, sin fugas ni tramos
muertos, y el `StopIteration` ya no sale en el registro. La primera pasada, con `--jobs 8` y otros programas pesados
abiertos, dio 3075: a tres tests ajenos a este cambio les faltó memoria (los casos 081 a 083, el camino regularizado y
los cuatro procesos de la reducción de resistencia). En la repetición pasan los tres.
