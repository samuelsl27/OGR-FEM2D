# OGR FEM2D v0.0.115

**Spec 027, parte B (T5 a T7): el análisis probabilístico en el archivo, la huella, las
operaciones, la lectura y el informe.**

## Lo nuevo

- **El archivo 23** (D17): la clave `statistics` (activo, método, muestras, semilla, puntos,
  variables), siempre; la media de cada variable no se escribe (es el valor del modelo, D4). Un
  archivo de la 22 se lee sin análisis y se escribe como 23. `docs/modelo/formato.md`, al día.
- **La huella** (D17): el análisis entra solo cuando está activo, con el material o la propiedad de
  junta de cada variable por su lugar (renombrarlo no la mueve).
- **Las ediciones** (`model/edit.py`): `set_statistics`, `set_random_variable` (comprueba la
  variable para el método del modelo aunque el análisis esté apagado: una variable que nunca
  podría ser aleatoria se dice al darla) y `delete_random_variable` (con la correlación que la
  nombraba).
- **Las operaciones** (D20; `api/ops/statistics.py`, el grupo `statistics`):
  `statistics_configure` (dice cuántos cálculos hará, sin el base, y si pasa del umbral del aviso,
  200), `random_variable_set`, `random_variable_delete`, `random_variable_list` (las variables con
  su media y lo que el modelo ofrece con su valor), `statistics_get` (el resumen) y
  `statistics_query` (un estadístico en un punto o en los puntos). `analysis_run` niega antes de
  lanzar un punto de las estimas puntuales que el modelo no admite.
- **La lectura** (D19; `results/statistics.py`): `field` (los triángulos de siempre con la media,
  la desviación, el coeficiente de variación o la probabilidad de plastificación de cada elemento),
  `value_range`, `at`, `points`, `hoop` (la media y la desviación de σθ alrededor de un centro, del
  tensor medio y su covarianza) y `summary` (el método, la semilla, las variables con su media, las
  muestras por estado y las que fallaron con su porqué; con SSR, la media y la desviación de los
  factores, **las dos probabilidades de rotura, cada una con su método**, el índice de fiabilidad y
  el histograma; con la sensibilidad, las curvas y los cruces). `results_field` toma `statistic`.
- **El informe** (regla 12): la sección «Análisis probabilístico» (el método, las muestras por
  estado, las que fallaron, el factor y las dos probabilidades con su método) y, en «lo que
  decide», el método, las muestras, la semilla o los puntos (de defecto o del usuario), la
  definición de la desviación y cada variable con su media, su dispersión y su correlación; todo
  con su traducción.

## Lo encontrado

- **La media de una magnitud no lineal no es la magnitud de la media**: la media de σ1 de las
  muestras no es σ1 del base aunque la entrada sea lineal (σxx sí lo es). Es lo que se pide (la
  media de cada salida, T08 §1.2), y se dice en `results/statistics.py`.
- **Activar el análisis sin variables se niega** por su regla (el orden natural es dar las variables
  y después activarlo; la ventana lo hará en un paso).

## Comprobado

- `tests/test_statistics_api_v0115.py` (11): el archivo 23 de ida y vuelta (valor y bytes), la 22
  sin análisis, los tipos negados; la huella (apagado la conserva, encendido y la semilla la
  mueven, el material por su lugar); las operaciones (un paso de deshacer cada una, la regla al
  activar sin variables y con correlación en estimas puntuales, el aviso por encima de 200, la
  correlación borrada con su variable, lo que se niega por su nombre); **un trabajo de
  `analysis_run`** con SSR y cuatro muestras: los dos PF con su método, la fracción y la normal
  frente a su cuenta a mano, **el umbral que los mueve** (regla 7), el informe; los campos (la
  media dibujada es la del archivo y, con la entrada lineal, la del base; la desviación, el CV, la
  plastificación), las consultas, σθ; lo que decide; el punto negado antes del trabajo; sin
  análisis, dicho.
- Los tests que miran la versión del archivo, a la 23; `tests/_format.py` (`without_23`); el censo
  de las ediciones (`test_api_model_v0013`).
- La suite entera.
