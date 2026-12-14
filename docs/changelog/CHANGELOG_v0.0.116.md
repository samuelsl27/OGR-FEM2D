# OGR FEM2D v0.0.116

**Spec 027, parte C (T8): el análisis probabilístico en la ventana.**

## Lo nuevo

- **El menú Statistics** (reglas 2 y 3): «Ajustes del análisis probabilístico…» y «Variables
  aleatorias…»; la entrada deshabilitada «llega en la fase 6» se va (`menus.FUTURE` queda vacío).
  Las dos acciones, en el inventario con su operación.
- **Los ajustes** (`gui/dialogs/statistics.py`, `StatisticsSettingsDialog`): si se hace al
  calcular (deshabilitado, con su porqué, mientras el modelo no tiene variables); el método, uno de
  cuatro, cada uno con lo que lee; las muestras y la semilla solo con Monte Carlo y el hipercubo, los
  puntos solo con la sensibilidad (deshabilitados con su porqué); **cuántos cálculos** después del
  base, al momento, y **el aviso por encima de 200** (D14); los valores por defecto del programa,
  escritos y repuestos por un botón (regla 12). Da UN `statistics_configure` con lo cambiado.
- **Las variables** (`RandomVariablesDialog`): una fila por variable con su objeto y su parámetro
  (con su nombre del oficio), **su media, la del modelo** (no se edita: D4), la distribución, la
  desviación y los límites relativos en las unidades del modelo, y la correlación con otro parámetro
  del mismo objeto. **Añadir** pone un parámetro de los que el modelo ofrece con una desviación de la
  décima parte de su media y los límites a tres desviaciones (la regla de las tres sigmas), escritos y
  dichos para cambiarlos; **Aplicar** da cada fila cambiada a `random_variable_set`; **Borrar** la
  quita. Los problemas de las reglas, a la vista; un rechazo, dicho en el diálogo.
- **La interpretación** (D19): el selector «Estadístico» (y el menú Estadística, con las mismas
  opciones): el base, la media, la desviación típica, el coeficiente de variación o la probabilidad
  de plastificación de cada elemento; deshabilitado con su porqué sin análisis, o con una prueba del
  SSR a la vista (sus pruebas son del base). **La leyenda dice qué estadístico, con el método y las
  muestras**; el valor bajo el cursor es el del estadístico (`statistics_query`). **El resumen**
  (Estadística > Resumen…, con el umbral que se pide, 1 por defecto): el método, las muestras por
  estado, la semilla, las variables con su media, las que fallaron con su porqué y, con SSR, la media
  y la desviación de los factores, **las dos probabilidades de rotura con su método**, β y el
  histograma. **El gráfico de sensibilidad** (Estadística > Gráfico de sensibilidad…): el factor (o
  el mayor desplazamiento de la última fase, sin SSR) frente a cada variable.
- **La ventana del cálculo**: el comienzo del análisis (cuántos cálculos y lo que tardó el base), cada
  muestra con su estado, cuántas van y cuántas han fallado, y el análisis en el resumen final.
- `results_open` dice el análisis de los resultados (método, muestras, las fases con estadísticos).
- Toda la traducción española; los textos iguales en los dos idiomas (Monte Carlo, Normal, Beta…),
  en la lista de los que lo son.

## Lo encontrado

- **La lista de la guía, por componente**:
  - *Acción*: en el menú Statistics y en el de la interpretación, con `tr()` y su traducción; sin
    atajo (no son frecuentes); deshabilitadas con su porqué; los nombres de Slip2D donde hacen lo
    mismo (sus operaciones, `random_variable_*`).
  - *Diálogo*: título con lo que se edita; bloques con título; los números con su unidad (la del
    modelo) y su rango; la media del modelo a la vista y no editable; los valores por defecto, del
    modelo (`md.Statistics()`), escritos; Aplicar con el verbo; Esc cierra sin aplicar; regla 7, en los
    tests (el método, las muestras, los puntos, la desviación mueven el modelo y el número).
  - *Proceso largo*: el progreso por muestra y Cancelar (el del cálculo: para entre muestras y dentro
    de ellas); el resumen final lo dice.
  - *Resultado*: la leyenda con la magnitud, el estadístico, el método, las muestras, la unidad (o
    adimensional), el convenio y la fase; la paleta, la de siempre; lo que decidió el resultado, a la
    vista (regla 12); los resultados obsoletos, como siempre.
  - *Mensaje*: los rechazos dicen qué regla y cómo seguir; el estado vacío del selector dice qué
    hacer.
  - *Lienzo*: no aplica (no hay herramientas nuevas en el lienzo).
- **La correlación con estimas puntuales se niega al activar**: el diálogo lo dice y no aplica nada.

## Comprobado

- `tests/test_gui_statistics_v0116.py` (11): el menú y sus operaciones, en inglés y en español; los
  ajustes (lo cambiado y nada más, la cuenta, el aviso a partir de 201, los defectos, el porqué sin
  variables, el rechazo dicho); las variables (las filas, el nombre del oficio, añadir con σ = media/10
  y límites a 3σ, aplicar que mueve el modelo, borrar, un paso de deshacer cada uno, el rechazo); la
  interpretación (sin análisis, deshabilitado; la media dibujada es la del archivo; la leyenda; el
  valor bajo el cursor; la plastificación, adimensional; el resumen con los dos PF y su método, que el
  umbral mueve; la sensibilidad con una curva por variable y su gráfico); la ventana del cálculo.
- Los censos de la ventana (`test_gui_window_v0014`), de los textos y de las reglas.
- La suite entera.
