# OGR FEM2D v0.0.114

**Spec 027, parte A (T1 a T4): las variables aleatorias, el muestreo y el cálculo probabilístico.**
Abierta por la propietaria el 2026-12-14; la spec revisada (D1–D26), el plan y las tareas, y el caso
069 escrito antes de medir el programa, en su commit (T0, T0b). Sin tocar `rust/` ni el núcleo: el
probabilístico es un bucle sobre el cálculo de siempre (regla 11), y el muestreo es el de
`ogr_core.statistics` tal cual (D2).

## Lo nuevo

- **Las variables** (D3, D4, D9): `model.RandomVariable` (el objeto —un material, una propiedad de
  junta o el campo, con el número del estrato—, el parámetro, la distribución del núcleo, la
  desviación, los límites relativos y la correlación con otro parámetro del mismo objeto) y
  `model.Statistics` (activo, método, muestras, semilla, puntos, variables), en `Model.statistics`.
  **La media es el valor del modelo.** `model/statistics.py`: `offered(m)` da los parámetros que se
  ofrecen, solo de lo que el modelo usa (el material que tiene alguna región, la propiedad de junta
  que usa una junta, una interfaz, un pilote, una red o una familia; los números que la ley lee y el
  material tiene; el campo constante o cada estrato del gravitatorio); un Hardening Soil calibrado,
  ninguno.
- **Las reglas** (D15): la regla `statistics` del modelo, con su frase en la ventana y su
  traducción; solo cuando el análisis está activo. `check_points` comprueba antes de calcular que
  cada punto de las estimas puntuales es un modelo válido (`model.sample_problems`: los materiales,
  las propiedades de junta y el campo) y nombra el que no.
- **Los planes** (D1, D8, D11, D13): las **estimas puntuales** de dos puntos (los 2ⁿ puntos de
  media ± σ, en el orden de los bits, la desviación poblacional de la ec. 2 de T08); **Monte Carlo y
  el hipercubo latino**, los del núcleo con la semilla del modelo y la correlación por rangos del
  núcleo (desviación con n − 1); **la sensibilidad**, cada variable sola de su mínimo a su máximo en
  `points` puntos, las demás en la media.
- **El cálculo** (D6, D7, D12, D13, D18): `results/probabilistic.py`. **Cada muestra es el cálculo de
  siempre** de su modelo (`calculate` a un archivo temporal, leído y borrado): sus fases y su SSR,
  bit a bit. De cada fase se toman las magnitudes del catálogo en los puntos y en los nudos de cada
  elemento (el valor recuperado que se dibuja), los desplazamientos en los nudos, los tensores del
  usuario (para su covarianza), los modos, el mayor desplazamiento y la fracción plastificada; y el
  factor del SSR con su motivo. **Las muestras van en un pool de procesos** (el de la 009, cortado a
  la memoria y partido si un proceso muere), por tandas, **sumadas en su orden** (Welford): los
  mismos bits con uno o con varios procesos. Cada proceso reutiliza la rigidez elástica
  (`elastic_kept`) cuando E y ν no cambian. Las inválidas (un parámetro que el modelo no admite) y
  las que no convergen se cuentan con su porqué y salen de los estadísticos de sus fases; con
  estimas puntuales, una fase sin todos sus puntos no tiene estadísticos.
- **`calculate`** lo hace después de las fases y el SSR del base, **también si una fase del base no
  convergió** (D18, revisada al programarla: un talud con F < 1 en las medias es justo el que pide su
  probabilidad de rotura); los eventos `statistics_started` (cuántos cálculos y lo que tardó el
  base), `sample` y `statistics_done`; una parada deja el base escrito y válido y `/statistics`
  `cancelled`. `Calculated.statistics_status` y `statistics_reason`; el trabajo en subproceso los da
  en su resumen y lleva las muestras oídas (`samples`).
- **`/statistics`** en `modelo.h5` (D16), opcional, sin cambiar la versión del formato:
  `Writer.add_statistics`, `Results.statistics()` y `Results.statistic(k, path)`;
  `docs/resultados/formato.md` lo describe.
- **La probabilidad de rotura** (D10): `pf_normal` (Φ((u − μ)/σ)) y `pf_fraction` (las muestras sin
  ningún ensayo convergido cuentan como rotura); `crossings` de la sensibilidad (D11).

## Lo encontrado

- **Rosenblueth (1975) no se ha podido bajar** (D2): PubMed Central la tiene abierta, pero detrás de
  una comprobación de navegador; PNAS y Europe PMC dan 403. Anotada en
  `Referencias/Bibliografia/00_LEEME.md` para que la propietaria la baje con el navegador. El caso
  069 no depende de ella: la exactitud de las estimas puntuales en una salida lineal se demuestra en
  el plan (y un test comprueba que en x² la media es exacta y la varianza no: el método es el de T08).
- **P06**: con la media 1.03 y la desviación 0.1095 del programa de referencia, la normal da 39.21 %,
  no su 35.21 % (un test lo fija); D10 da las dos probabilidades, cada una con su nombre.
- **Un fallo de antes, sin corregir** (regla 6, para su OK): en `calculate`, cuando una fase no
  converge, la variable local `path` (la ruta del archivo de resultados) se pisa con
  `getattr(err, "regularized", None)`, así que **`Calculated.path` es `None` en un cálculo
  `incomplete`** (y el resumen del trabajo dice `"results": "None"`). Lo encontró la sensibilidad
  del SSR (una cohesión baja deja la fase sin converger). Aquí se rodea (la muestra lee su archivo
  por su ruta); la corrección, renombrar la variable, espera su OK.
- **El caso 005 tarda 20 s** con la variante compilada, y 33 de cada 47 s del perfil son el
  ensamblaje de la rigidez elástica en Python (la variante compilada lo delega). Con 200 muestras
  serían 1 h 7 min en un proceso: el umbral del aviso de D14. `elastic_kept` lo evita en las muestras
  que no cambian E ni ν.
- **Un factor de resistencia elástico es infinito**: su media y su desviación, sin valor (NaN).
- **El ajuste de la desviación nula** se comprueba con un plan dado al ejecutor: la regla niega σ = 0.

## Comprobado

- `tests/test_statistics_model_v0114.py` (22): lo que se ofrece (el túnel, Mohr-Coulomb, los
  estratos, el peso con su modo de carga, Hardening Soil calibrado y dado, las juntas solo usadas);
  **cada regla de D15** con su frase; las estimas puntuales (el orden, **la salida lineal exacta**
  en 1, 2, 3 y 5 variables, **x²**: la media exacta y la varianza 2σ⁴ por debajo de la normal); el
  plan del núcleo con la semilla; la correlación por rangos (marginal conservada, ρ de Spearman
  −0.7 ± 0.1 con 400 muestras); **la convergencia del muestreo** (D25: 2000 muestras, la media a
  4σ/√N y la desviación a 4σ/√(2(N − 1))); la sensibilidad; el modelo de una muestra; el punto que el
  modelo no admite; **regla 7** (método, muestras, semilla, σ, límites, distribución, correlación,
  puntos).
- `tests/test_probabilistic_run_v0114.py` (16): **en las medias, cada muestra es el base bit a
  bit** y su desviación 0; **1 y 3 procesos, los mismos bits**; la semilla; las estimas puntuales de
  una salida lineal (la media es el base a 10⁻⁹ y la desviación la de la ec. 2); la desviación con
  n − 1 de Monte Carlo; las inválidas contadas y fuera; las estimas puntuales sin un punto, sin
  estadísticos; el punto inválido negado antes de escribir; las dos probabilidades; el factor de
  cada muestra (F ∝ c con Tresca, a la tolerancia de la búsqueda); **la sensibilidad, u·E constante
  a 10⁻⁹**; los cruces; `/statistics` escrito y leído (los valores, las medias de las variables, la
  media de los nudos); la parada; sin análisis, nada.
- **Mutaciones**, 8 de 8 (con un guion): el signo de los bits, la correlación sin aplicar, el estrato
  desde 0, el paso de la sensibilidad, las muestras en el orden en que acaban, la desviación
  poblacional en Monte Carlo, las de ningún ensayo convergido sin contar, la de las estimas puntuales
  con n − 1.
- `tests/test_api_analysis_v0013.py`: el resumen del trabajo lleva `statistics_status`,
  `statistics_reason` y `samples`.
- La suite entera.
