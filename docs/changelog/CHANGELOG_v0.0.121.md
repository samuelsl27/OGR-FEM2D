# OGR FEM2D v0.0.121

**Spec 027, ampliación, parte F (T15, T16): la lectura y las operaciones de la ampliación.**

## Lo nuevo

- **μ + kσ** (D30): el estadístico `condition` con `k` de −3 a 3 (fuera, negado por su nombre), en
  `results_field`, `statistics_query` y `results/statistics.py`; **el rango `three_sigma`** fija la
  leyenda de μ − 3σ a μ + 3σ de la fase, para que todos los k se dibujen en la misma escala.
- **La curva de error** (D31): `statistics_query` con `kind` `line` (por `points_xy`, sus vértices
  o `n` puntos) y `boundary` (sus vértices o `n` por tramo, a una distancia de un lado): la media y
  la desviación en cada punto, interpoladas como se dibujan (`results/statistics.along`).
- **Los soportes** (D29): `statistics_supports`, las filas de las vigas, las barras y los bulones de
  una fase (vacías donde no hay nada instalado).
- **Una muestra guardada** (D33): `results_field`, `results_query`, `results_summary`,
  `results_table` y `results_yielded` toman `sample` (su número, desde 1): leen su archivo de
  `<raíz>.samples` como unos resultados. Sin muestras guardadas, o con una prueba del SSR a la vez,
  negado por su nombre.
- **Las tablas** (D32): `statistics_table` escribe a CSV la tabla de las muestras (los valores de las
  variables, el peso, el estado, el factor y su motivo, el mayor desplazamiento y la fracción
  plastificada por fase) o una curva de error (la media, la desviación y el CV por punto), con la
  cabecera del método, la semilla, las variables con su media y la huella; en las unidades que
  muestra el modelo. `results/table.py`: `samples_csv`, `curve_csv`.
- `statistics_configure` toma `keep_samples` y dice lo que ocuparían las muestras (el tamaño de los
  resultados por los cálculos).
- El catálogo de operaciones, regenerado; los mensajes nuevos, con su traducción.

## Comprobado

- `tests/test_statistics_reading_v0121.py` (7): μ + kσ (k = 0 es la media bit a bit, k = ±1 dan 2σ,
  k = 3.5 negado, el rango de tres sigmas contiene todo k de −3 a 3, y mueve el rango: regla 7); la
  curva de error en una línea igual al estadístico en cada punto, y en un contorno; los soportes de
  una fase, los del archivo, y vacíos antes de instalarse; una muestra guardada dibujada (no es el
  base), las negativas; las tablas leídas de vuelta (los valores de las variables, la cabecera); el
  tamaño dicho.
- **Mutaciones**, 2 de 2: μ + kσ sin k; la curva con la desviación del primer punto.
- La suite entera.
