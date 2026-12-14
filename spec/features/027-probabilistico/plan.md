# Plan — Spec 027, análisis probabilístico y de sensibilidad

> **Escrito el 2026-12-14** con D1–D26 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> los módulos, las fórmulas y el orden.

## Formulación

**Las estimas puntuales** (Rosenblueth, según T08, ecs. 1–2). Con n variables de media x̄_k y
desviación σ_k, los 2ⁿ puntos x^(i) con x_k^(i) = x̄_k + s_k^(i) σ_k, s^(i) ∈ {−1, +1}ⁿ (el bit k de
i, el primero el de la variable 1: −1, −1, …; +1, −1, …), con pesos w = 1/2ⁿ; para cada salida y,
ȳ = Σ w y_i, σ_y² = Σ w y_i² − ȳ² (poblacional, D8).

**La identidad de la salida lineal** (D2, D22). Los 2ⁿ puntos equiprobables son la distribución
discreta del producto de n variables independientes X_k que valen x̄_k ± σ_k con probabilidad ½:
E[X_k] = x̄_k, Var[X_k] = σ_k², independientes. Para y = a + Σ b_k x_k, E[y] = a + Σ b_k E[X_k] y
Var[y] = Σ b_k² Var[X_k]: **solo dependen de las medias, las varianzas y la independencia**, que
son las de cualquier entrada independiente con esos dos momentos (normal incluida). La ec. 1 es
E[y] sobre la discreta y la ec. 2 es su varianza: **exactas**. Para y = x² (una variable), la media
μ² + σ² también (solo pide el segundo momento); la varianza da 4μ²σ², y la de la normal es 4μ²σ² +
2σ⁴ (pide el cuarto momento, que la discreta tiene σ⁴ y la normal 3σ⁴): el test de la función
conocida comprueba las dos cosas, la exacta y la que no lo es.

**Monte Carlo e hipercubo latino**: `ogr_core.statistics.sample_variables({k: Distribution}, N,
method, seed)` con `Distribution(tipo, media = valor del modelo, σ, mín. y máx. relativos)`, en el
orden de las variables del modelo; después, cada par correlacionado, `correlate_pair(a, b, ρ)`
reordena la segunda. La matriz de muestras, N × n.

**La sensibilidad**: para cada variable k (en su orden) y j = 0 … P − 1, x_k = lo + (hi − lo) j/(P −
1) con lo = x̄ − |mín. rel.|, hi = x̄ + |máx. rel.|, las demás en su media; N = n P. **El cruce**: entre
dos puntos seguidos con (F_j − u)(F_{j+1} − u) < 0, x* = x_j + (u − F_j)(x_{j+1} − x_j)/(F_{j+1} − F_j);
un punto con F = u es él mismo el cruce.

**Los acumuladores** (Welford 1962, la forma de un paso: en el orden de las muestras, los mismos
bits con cualquier reparto). Para cada valor (escalar o vector x): n += 1; δ = x − μ; μ += δ/n;
M += δ (x − μ) (escalar) o M += δ ⊗ (x − μ) (la covarianza del tensor). σ² = M/n con estimas
puntuales (todos los pesos iguales: la ec. 2 de T08 es la varianza poblacional, y la de Welford con
pesos iguales la da), M/(n − 1) con Monte Carlo y el hipercubo. **La de σθ** en un punto, con
n_θ = (sin²θ, cos²θ, 0, −2 sin θ cos θ) sobre (σxx, σyy, σzz, τxy): μ_θ = n_θ · μ, σ_θ² = n_θᵀ C n_θ.

**La probabilidad de rotura** (D10): normal, Φ((u − μ_F)/σ_F) (`scipy.stats.norm.cdf`; con σ_F = 0,
1 si μ_F < u y 0 si no); fracción, #{F < u} / #(muestras con factor o sin ensayo convergido), estas
últimas contadas como rotura (D6); β = (μ_F − u)/σ_F.

**Kirsch** (caso 069). En r = a, σθ = (σ1 + σ3) − 2(σ1 − σ3) cos 2θ = (1 − 2c) σ1 + (1 + 2c) σ3,
c = cos 2θ; con σ1 y σ3 independientes, μ_θ = (1 − 2c) σ̄1 + (1 + 2c) σ̄3 y σ_θ = √((1 − 2c)² s1² +
(1 + 2c)² s3²), en el convenio de compresión positiva de la tensión de campo (D6 de la 004).

## Parte A — v0.0.114: las variables, el muestreo y el cálculo

- `model/statistics.py` (nuevo, sin el motor): los métodos (`POINT_ESTIMATE`, `MONTE_CARLO`,
  `LATIN_HYPERCUBE`, `SENSITIVITY`), los objetos (`MATERIAL`, `JOINT`, `FIELD`), `RandomVariable`
  (objeto, id, parámetro, distribución, σ, mín. y máx. relativos, correlación: el parámetro y ρ) y
  `Statistics` (activo, método, muestras, semilla, puntos, variables); `offered(m)` (los parámetros
  que se ofrecen con su valor, D3); `mean_of(m, v)`; `with_values(m, variables, values)` (el modelo
  de una muestra, por `replace`); `problems(m)` (D15); `point_estimates(means, sigmas)`;
  `plan(m) -> Plan` (método, la matriz de valores, los pesos, la definición de la desviación);
  `calculations(m)`.
- `model/model.py`: `Model.statistics`; la regla `statistics` en las del modelo (D15).
- `results/probabilistic.py` (nuevo): `run(m, writer, variant, progress, should_stop)`; la tarea de
  una muestra (`calculate` de la muestra a un temporal, sin comprimir, con sus valores recuperados;
  las magnitudes de D7 leídas con `queries.View`; el temporal borrado), en el pool de la 009 por
  tandas de W y sumada en orden (D13); los acumuladores; `pf_normal`, `pf_fraction`, `crossings`.
- `results/store.py`: `Writer.add_statistics`, `Results.statistics()` (`/statistics`, D16);
  `docs/resultados/formato.md`.
- `results/calculate.py`: el probabilístico después del SSR (D18); los eventos `SAMPLE_*` del
  progreso; `api/worker.py`, el progreso por muestra.
- Tests: `test_statistics_model_v0114.py` (los parámetros ofrecidos, las reglas, las estimas
  puntuales y su identidad, el plan de cada método, la semilla, la correlación, la convergencia
  del muestreo, la regla 7) y `test_probabilistic_run_v0114.py` (un modelo pequeño: la desviación
  nula bit a bit, 1 y 4 procesos bit a bit, las falladas, el SSR por muestra y los dos PF, la
  sensibilidad con E y con γ, la cancelación, el grupo leído).

## Parte B — v0.0.115: el archivo, la huella, las operaciones y la lectura

- `model/ogr_file.py`: versión 23 con `statistics`; lee la 22; `docs/modelo/formato.md`.
- `model/fingerprint.py`: `statistics` cuando está activo.
- `model/edit.py` y `api/ops/statistics.py` (nuevo): `statistics_configure`, `random_variable_set`,
  `random_variable_delete`, `random_variable_list`, `statistics_get`; el catálogo de operaciones.
- `results/statistics.py` (nuevo): el campo de una estadística para dibujarlo (los mismos
  triángulos que `drawing.field`), la consulta en un punto, en los nudos y en los puntos, y el
  resumen (`summary(results, u)`).
- `api/ops/results.py`: `statistic` en `results_field` y en las consultas.
- `model/report_messages.py`, `report/info.py`: el análisis en el informe (el método, las
  variables con su media, los valores por defecto dichos).
- `tests/_format.py` y los tests que miran la versión del archivo.
- Tests: `test_statistics_api_v0115.py`.

## Parte C — v0.0.116: la ventana

- `gui/menus.py`: el menú Statistics, sin `FUTURE`: «Probabilistic Settings…», «Random
  Variables…», y en la interpretación «Statistics Summary…», «Sensitivity Plot…».
- `gui/dialogs/statistics.py` (nuevo): los ajustes (método, muestras, semilla, puntos; cuántos
  cálculos; el aviso de D14) y las variables (la tabla: objeto, parámetro, media, distribución, σ,
  mín. y máx. relativos, correlación).
- `gui/interpret/window.py` y `gui/interpret/statistics.py` (nuevo): el selector de la estadística
  (base, media, desviación, CV, probabilidad de plastificación), la leyenda que la dice, el resumen
  (los PF con su método, β, el histograma, la tabla de muestras) y la curva de sensibilidad.
- `gui/i18n/es_*.py`; `gui/main_window.py` (las acciones).
- Tests: `test_gui_statistics_v0116.py`; la lista por componente de la guía.

## Parte D — v0.0.117: el caso y el cierre

- `validacion/casos/069-kirsch-tension-de-campo-incierta/` (`caso.md`, `esperado.json`), escrito en
  T0b; `tests/_kirsch_069.py` (la referencia cerrada, sin el programa); `tests/_case_069.py`,
  `tests/test_case_069_v0117.py`.
- Fichas: `VER-SLP-91` y `EJ-SEE-03`, su «Seguimiento».
- `plan_de_desarrollo.md`, el changelog.

# La ampliación (D27–D38), escrita el 2026-12-14

## Formulación

**Los pesos con correlación** (Rosenblueth 1975, Figs. 1–2). Vértice i con signos s ∈ {−1, +1}ⁿ (el
bit k de i); las parejas correlacionadas (a, b, ρ), disjuntas (una correlación por variable):
w_i = 2⁻ⁿ Π_(a,b) (1 + s_a s_b ρ_ab). Con una pareja es la Fig. 1; con tres variables y una sola
ρ no nula, la Fig. 2. Suman 1: el factor (1 + s_a s_b ρ), promediado sobre los cuatro signos de su pareja,
vale 1 (los términos en ρ se anulan), y cada variable suelta lleva ½ por signo. Los momentos de la pareja:
E[s_a] = 0, E[s_a²] = 1, E[s_a s_b] = ρ, de modo que X tiene la media, la varianza y la covarianza
dadas; **la identidad lineal** se extiende: Var y = Σ b_k² σ_k² + 2 Σ_pares b_a b_b ρ_ab σ_a σ_b,
exacta.

**Welford con pesos.** Con W₀ = 0, para cada (x, w): W ← W + w; δ = x − μ; μ ← μ + w δ / W;
M ← M + w δ (x − μ). Por inducción, μ = Σ w x / W y M = Σ w (x − μ)² (la demostración, dos líneas:
la de Welford con la suma pesada). σ² = M / W. Con w = 1 las operaciones son las de hoy (w δ = δ).
Para Monte Carlo y el hipercubo, w = 1 y σ² = M / (W − 1).

**μ + kσ** en los nudos de cada elemento, con la media y la desviación de D7.

**La curva de error**: en cada punto de la consulta, la media y la desviación interpoladas con las
funciones de forma del elemento desde sus nudos (como `results/statistics.at`).

**Los soportes** (por muestra y fase): de `liners.rows`, (N, V, M) en los dos extremos de cada viga
y `yielded`; de `bolts.tables`, N de cada barra y `at_limit`, y por bulón max |N| y la longitud en
el límite sobre la total (en %).

## Parte E — v0.0.120: el motor

- `model/model.py`: `Statistics.keep_samples`; `model/statistics.py`: las reglas (la correlación en
  las estimas puntuales), `Plan.weights`, `point_weights(signs, pairs)`, los vértices de peso 0.
- `results/probabilistic.py`: `Moments.add(x, w)`; los soportes en `StageValues` y `StageMoments`;
  guardar la muestra (`keep`); `written` con los pesos, los soportes y la carpeta.
- `results/store.py`: los grupos `liners` y `bolts` de una fase de `/statistics`; el atributo
  `weights`.
- `model/ogr_file.py`: versión 24; `fingerprint`: `keep_samples` fuera.
- Tests: `test_statistics_extension_v0120.py`.

## Parte F — v0.0.121: la lectura y las operaciones

- `results/statistics.py`: `condition` con k; el rango ±3σ; `along` (la curva de error); los
  soportes; `samples_csv` y la consulta estadística a CSV (en `results/table.py`).
- `api/ops/statistics.py`: `statistics_query` con `line` y `boundary`; `statistics_table`
  (exportar); `statistics_supports`; `results_open`/`results_field`/`results_query` con `sample`.
- Tests: `test_statistics_reading_v0121.py`.

## Parte G — v0.0.122: la ventana

- `gui/dialogs/statistics.py`: «Guardar cada muestra» y el tamaño estimado.
- `gui/interpret/window.py` y `gui/interpret/statistics.py`: μ + kσ y el rango ±3σ; el selector de
  muestra; la curva de error; las exportaciones; la estadística de revestimientos y bulones.
- Tests: `test_gui_statistics_extension_v0122.py`; la lista por componente.

## Parte H — v0.0.123: el caso y el cierre

- 069 (D) en `caso.md` y `esperado.json` (escrito en T11b); `_case_069.py` y su test.
- La identidad de los soportes; el changelog; la spec y el plan de desarrollo.

