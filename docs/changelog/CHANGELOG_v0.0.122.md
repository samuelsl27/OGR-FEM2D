# OGR FEM2D v0.0.122

**Spec 027, ampliación, parte G (T17): la ampliación en la ventana.**

## Lo nuevo

- **Los ajustes**: «Guardar cada muestra (sus resultados, para abrirla en Interpretar)», un argumento
  de `statistics_configure`; con resultados ya calculados, lo que ocuparían las muestras (los MB de
  los resultados por los cálculos); sin ellos, dicho.
- **La interpretación** (D35), con su menú Estadística:
  - **μ + kσ**: el estadístico, con **k** en su caja (−3 a 3, de 0.5 en 0.5), habilitada solo con
    él; la leyenda dice k. **«Fijar la leyenda a μ ± 3σ»**: el rango de la fase de μ − 3σ a μ + 3σ,
    el mismo para todo k, dicho en la leyenda.
  - **El selector «Muestra»**: los resultados (las medias) y cada muestra guardada; una muestra se
    dibuja desde su archivo, como una fase, y la leyenda lo dice; sin muestras guardadas,
    deshabilitado con su porqué.
  - **«Curva de error de la última línea…»**: la media y la media ± σ a lo largo de la última línea
    consultada, en el gráfico XY; sin línea, lo dice.
  - **«Estadística de revestimientos…» y «de bulones…»**: la tabla (N y M en los extremos de cada
    viga, media ± σ, y la probabilidad de plastificar; el mayor N y la longitud en el límite de cada
    bulón) y su gráfico de error.
  - **«Exportar las muestras…» y «Exportar la curva de error de la última línea…»**, a CSV.
- `results_open` dice las muestras guardadas (`statistics.kept`).
- La traducción española de todo; `gui/interpret/statistics.py`, lo que la ventana muestra fuera
  del campo.

## La lista de la guía, por componente

- *Acción*: todas en el menú Estadística de la interpretación, con `tr()` y su traducción;
  deshabilitadas con su porqué (sin análisis, sin muestras guardadas, k fuera de μ + kσ).
- *Diálogo*: la casilla nueva en su sitio, con lo que ocupa a la vista (§4).
- *Resultado*: la leyenda dice el estadístico, k, la muestra y el rango fijado; los gráficos de
  error con sus series nombradas; las tablas con las unidades en su nota.
- *Mensaje*: «Pide antes una línea…», «Ninguna muestra guardada…»: qué hacer.
- *Lienzo* y *proceso largo*: no aplican (nada nuevo).

## Comprobado

- `tests/test_gui_statistics_extension_v0122.py` (4): la casilla y su tamaño; μ + kσ con k = 2 y la
  leyenda; el rango a ±3σ; la muestra 2 dibujada desde su archivo y dicha; la curva de error (tres
  series, la superior por encima); las tablas y gráficos de los soportes; las dos exportaciones; sin
  muestras, el selector deshabilitado con su porqué; el menú y su traducción.
- Los censos de la ventana y de los textos.
- La suite entera.
