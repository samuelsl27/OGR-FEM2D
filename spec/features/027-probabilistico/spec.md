# Spec 027 — Análisis probabilístico y de sensibilidad

> **Cerrada el 2026-12-14 por la propietaria** («Si»): D1–D26 aprobadas, con los hallazgos y «Los
> RF, uno a uno»; el fallo de `Calculated.path`, corregido con su OK (v0.0.118).
>
> **La ampliación, cerrada por la propietaria el 2026-12-14** («cerramos la spec 27»), con la CI
> en verde en Linux y Windows y macOS sin máquina dado por bueno; la CI, partida por plataforma en la
> rama corta `dev/ci-plataformas`, fusionada.
>
> **Ampliada el 2026-12-14 (D27–D38, aprobadas; v0.0.120 a v0.0.123, hecha)**: 069 (D) cumple
> (0.366 % y 0.404 %); la identidad de los soportes, 10⁻⁹; la correlación en las
> estimas puntuales, la estadística de los soportes, μ + kσ, la curva de error, la exportación y
> guardar las muestras (abajo, «Ampliación»).
>
> **Rosenblueth (1975), leída después del cierre** (2026-12-14, v0.0.119; la bajó la propietaria):
> el programa hace lo que el artículo dice para dos puntos sin asimetría (P± = ½, x± = X̄ ± σ_X,
> ecs. 6–8; los momentos por la ec. 1; con una variable, sus ecs. 9–10) y, con varias variables
> independientes, sus 2ⁿ esquinas con pesos iguales (Figs. 1–2); un test reproduce sus ejemplos
> (pág. 3814). **Lo nuevo**: el artículo **sí da los pesos con correlación** para dos y tres variables
> ((1 ± ρ)/4; (1/8)(1 ± ρ₁₂ ± ρ₂₃ ± ρ₃₁)): negarla con estimas puntuales (D9) es una decisión nuestra,
> no un vacío de la fuente, y queda como ampliación posible. **Erratas** del ejemplo de la pág. 3814
> (Y = X₁X₂ por X₁²X₂²; V_Y = 1.639 por 1.300). **No cita ningún trabajo de 1972**: la «Rosenblueth
> (1972)» de la carpeta B es, con toda probabilidad, una errata.
>
> **Hecha el 2026-12-14 (v0.0.114 a v0.0.117).** Las variables de
> material, de junta y de tensión de campo con la media del modelo; las estimas puntuales de
> Rosenblueth, Monte Carlo y el hipercubo latino del núcleo, y la sensibilidad; cada muestra es el
> cálculo de siempre de su modelo, en un pool de procesos y sumada en su orden (los mismos bits con
> cualquier reparto); por fase, la media y la desviación de cada magnitud en los puntos y en los
> nudos de cada elemento, el tensor medio y su covarianza y la probabilidad de plastificación, en
> `/statistics`; con SSR, el factor de cada muestra y las dos probabilidades de rotura con su método;
> el archivo 23, las operaciones, la ventana y el informe. **El caso 069 cumple**: el peor punto del
> contorno a 0.366 % (media) y 0.388 % (desviación) con estimas puntuales y a 0.372 % y 0.417 % con el
> hipercubo latino, frente al 0.5 % del 005; la identidad del base, 2.1·10⁻¹⁴. **Hallazgos para su
> OK**: Rosenblueth (1975) no se pudo bajar (se le pide que la baje con el navegador); la normal de
> P06 da 39.21 %, no su 35.21 %; **`Calculated.path` era `None` en un cálculo `incomplete`** (un fallo
> de antes; corregido en la v0.0.118); D18 revisada al programarla (el probabilístico también con el
> base incompleto); los límites del caso 069, de ±3σ a ±2σ antes de medir (con ±3σ una muestra podía
> tener σ1 < σ3); la media de una magnitud no lineal no es la del base.
>
> **Revisada el 2026-12-14 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 027 … hasta completar la spec»). Las dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D26) tomadas con el código de la v0.0.113, el núcleo `ogr-core` v0.2.26 (su
> `ogr_core.statistics`) y lo que OGR Slip2D hace con él. **Las decisiones van con este documento
> para su OK**; las de fondo, las primeras a revisar: **el alcance (D1)**, los tres métodos y la
> sensibilidad; **la fuente (D2)**: Rosenblueth (1975) **no se ha podido bajar** (PubMed Central la
> tiene abierta, pero detrás de una comprobación de navegador): el método se toma de la
> transcripción de T08 y lo que el caso usa de él es una **identidad que se demuestra aquí**; **qué
> se guarda (D7)**, los estadísticos por fase de cada magnitud y no los campos de cada muestra;
> **la probabilidad de rotura (D10)**, las dos (la normal de la media y la desviación, y la
> fracción de muestras), cada una con su nombre; **los procesos (D13)**, las muestras en paralelo
> con el mismo resultado bit a bit; y **el caso propio 069 (D22)**, Kirsch con la tensión de campo
> incierta sobre la malla del caso 005, contra la solución cerrada. El cómo, en `plan.md`; las
> tareas, en `tasks.md`. Versiones (D21): **v0.0.114** (A, las variables, el muestreo y el
> cálculo), **v0.0.115** (B, el archivo 23, los resultados y las operaciones), **v0.0.116** (C, la
> ventana) y **v0.0.117** (D, el caso 069 y el cierre). Lo que sigue a la revisión es el alcance
> revisado; donde el borrador no coincida, mandan las decisiones.

## Ampliación del 2026-12-14 (D27–D38), para el OK de la propietaria

Pedida por la propietaria después del cierre («amplía el plan, las spec y las task para hacer todas
las ampliaciones»): la correlación en las estimas puntuales, que la fuente sí trata, y lo que D24
dejó fuera salvo `VER-SLP-91`, `EJ-SEE-03`, las variables de soporte, cargas, agua y geometría, los
campos aleatorios y las variantes de las estimas con asimetría o más puntos, que siguen fuera (sin
fuente o sin caso). Lo hecho (D1–D26) no cambia salvo D9 y D24, que se corrigen aquí.

### Lo que ya hay (v0.0.119)

- `model/statistics.py`: los planes; la correlación por rangos solo en Monte Carlo y el hipercubo;
  con estimas puntuales y sensibilidad, negada (D9).
- `results/probabilistic.py`: los acumuladores de Welford, sin pesos; cada muestra a un temporal
  que se borra; de cada fase, las magnitudes del catálogo, los tensores y los modos.
- `results/liners.py` (`rows`: N, V y M en los extremos de cada viga y si plastificó) y
  `results/bolts.py` (`tables`: N de cada barra y si está en su límite): lo que una muestra puede dar
  de sus soportes.
- `results/table.py`: las consultas a CSV (UTF-8, punto decimal, la cabecera con lo que son); la
  interpretación tiene consultas en una línea, una poligonal y un contorno, y el gráfico XY de
  `ogr_ui` (series de puntos).

### La fuente

Rosenblueth (1975), Fig. 1 y Fig. 2 (pág. 3813): con correlación, los mismos 2ⁿ vértices X̄ᵢ ± σᵢ y
los pesos (1 ± ρ)/4 con dos variables (el signo de ρ en los vértices de signos iguales) y (1/8)(1 ±
ρ₁₂ ± ρ₂₃ ± ρ₃₁) con tres, el signo de cada ρᵢⱼ el producto de los signos de i y j. Para más
variables remite a Rosenblueth (1974), que no está. Con nuestra regla de una correlación por variable
(D9), las parejas son independientes entre sí y **el peso de un vértice es el producto de los de sus
parejas por ½ de cada variable suelta**: w = 2⁻ⁿ Π (1 + sₐ s_b ρₐ_b), que es el de la Fig. 1 para una
pareja y el de la Fig. 2 con una sola ρ no nula. Los momentos, por la ec. 1 con esos pesos.

### Decisiones

| # | Qué | Decisión | Por qué |
|---|---|---|---|
| D27 | La correlación en las estimas puntuales (corrige D9) | **Se admite**, entre dos variables del mismo objeto, una correlación por variable, como en Monte Carlo: los pesos de Rosenblueth (Fig. 1) en producto por parejas (arriba); los vértices, los mismos. **Un vértice de peso 0** (ρ = ±1) no se calcula y se dice. La sensibilidad sigue negándola (barre una variable cada vez) | La fuente la da; nada inventado |
| D28 | Los acumuladores con pesos | **Welford con pesos** (la forma de West 1979, que no está: se deduce en el plan y un test la compara con la ec. 1 directa): W += w; μ += (w/W) δ; M += w δ (x − μ); σ² = M/W. Con todos los pesos 1, **los mismos bits que hoy** (w δ / W es δ / W) | Lo que hay no cambia |
| D29 | La estadística de los soportes (I05 §5.6) | Por fase: de **cada viga de revestimiento**, la media y la desviación de N, V y M en sus dos extremos y la probabilidad de que plastifique; de **cada barra de bulón**, la media y la desviación de N y la probabilidad de estar en su límite; de **cada bulón**, la media y la desviación del mayor N y del porcentaje de su longitud en el límite. En `/statistics/stages/NNNN/liners` y `bolts`. Las juntas, no (I05 no las trata; se anotan) | Lo que la fuente de la interfaz describe, con lo que la muestra ya da |
| D30 | La condición μ + kσ (I05 §5.3) | **El estadístico `condition`** con **k de −3 a 3** (0 por defecto: la media), dibujado μ + kσ en los nudos de cada elemento; **«fijar el rango a μ ± 3σ»**, una opción de la leyenda. Definición nuestra (la fuente de la interfaz no la documenta), dicha en la leyenda | Regla 12 |
| D31 | La curva de error (I05 §5.4) | Sobre una consulta de línea, poligonal o contorno: **la media y la media ± σ en cada punto**, interpolados como se dibujan (D7), en el gráfico XY como tres series; la operación `statistics_query` con los tipos `line` y `boundary` | Lo que el gráfico de `ogr_ui` puede |
| D32 | La exportación (I05 §5.5) | **A CSV**, como las consultas (`results/table.py`): la consulta estadística (la media, la desviación y el CV por punto) y **la tabla de muestras** (los valores de las variables, el estado, el factor y su motivo, el mayor desplazamiento y la fracción plastificada por fase), con la cabecera de lo que son (método, semilla, variables con su media, huella). **No a Excel**: sería una dependencia nueva; la hoja abre el CSV | Sin dependencias nuevas |
| D33 | Guardar las muestras (corrige D7, «no los campos de cada muestra») | **Una opción del análisis, `keep_samples`, apagada por defecto**: con ella, cada muestra se guarda en `<raíz>.samples/NNNN.h5` (comprimido, con sus valores recuperados), y los resultados la abren como una fase más (`sample` en las operaciones de resultados, como `trial`). El aviso de D14 dice además el tamaño estimado (el del base por las muestras). Sin ella, como hoy. Fuera de la huella (no cambia ningún número); al volver a calcular, la carpeta se rehace | Lo que pide I05 §5.10; el disco, a la vista |
| D34 | El archivo | **La versión 24**: `keep_samples` en `statistics`; lee la 23 | Como siempre |
| D35 | La ventana | **Los ajustes**: «Guardar cada muestra». **La interpretación**: el estadístico «μ + kσ» con k en una caja, «fijar a μ ± 3σ»; el selector «Muestra» con las guardadas; «Curva de error» en el menú de consultas (sobre la última consulta); «Exportar la consulta estadística» y «Exportar las muestras»; **«Estadística de revestimientos» y «de bulones»**, una tabla y sus gráficos de error (la media ± σ de N, V y M a lo largo del revestimiento; el N máximo y el porcentaje en el límite por bulón) | Reglas 2 y 3 |
| D36 | El caso | **069 (D)**: las estimas puntuales con **ρ = −0.5 entre σ1 y σ3**, contra Kirsch con correlación: σ² = a² s1² + b² s3² + 2ab ρ s1 s3 (la identidad lineal con la covarianza, que la Fig. 1 conserva), 0.5 % en los puntos del contorno; escrito antes de medir. **Los soportes**: identidad, en un túnel revestido elástico con la tensión de campo incierta, el N de cada viga es lineal en las tensiones de campo: la media de las estimas puntuales igual al N del base (10⁻⁹) | Regla 1 |
| D37 | Partes y versiones | **E, v0.0.120**: la correlación, los pesos, los soportes y guardar las muestras (motor y `/statistics`, archivo 24); **F, v0.0.121**: la lectura y las operaciones (μ + kσ, la curva de error, la exportación, los soportes, la muestra); **G, v0.0.122**: la ventana; **H, v0.0.123**: 069 (D), la identidad de los soportes y el cierre | Como A–D |
| D38 | Lo que sigue fuera | `VER-SLP-91`, `EJ-SEE-03`, las variables de soporte, cargas, agua y geometría, los campos aleatorios, las estimas con asimetría o con tres puntos, la estadística de las juntas | Sin fuente o sin caso |

## Revisión del 2026-12-14

### Lo que hay hoy en el código (v0.0.113)

- **Nada probabilístico**: el menú Statistics tiene una sola entrada deshabilitada que dice «fase
  6, spec 027» (`gui/menus.py`, `FUTURE`).
- **El modelo es inmutable** (`model/model.py`, dataclasses congeladas): una muestra es
  `dataclasses.replace` del material, de la propiedad de junta o del campo, sin tocar el modelo del
  usuario (RF-6 sale gratis). Los parámetros de cada ley, en `LAW_PARAMETERS`; los de junta, en
  `JointProperty`; el campo, `ConstantField` (σ1, σ3, σz, ángulo, compresión positiva, la conversión
  única de la 004) o `GravityField` (estratos con peso, K y Kz) o `SurfaceGravityField` (K y Kz de
  cada material).
- **El cálculo** (`results/calculate.py`): traduce, resuelve fase a fase y escribe `<raíz>.h5`
  (`store.Writer`, a un temporal que se mueve al final), y después la reducción de resistencia de la
  009 sobre el estado de antes de su fase; la cancelación deja lo escrito. El trabajo en subproceso
  (`api/worker.py`, `ogr_core.api.jobs`) da el progreso y para.
- **Los procesos** (009, D18): los ensayos del SSR van a un `ogr_core.processes.pool_scope` con un
  hilo de BLAS por proceso, y dan los mismos números con cualquier número de procesos;
  `solver.elastic_kept` (011, A3) guarda la rigidez elástica entre resoluciones con los mismos E y
  ν (los mismos bits).
- **Los resultados**: `queries.View` da cada magnitud del catálogo (`results/quantities.py`) en el
  convenio del usuario, en los puntos de integración (`point_values`) y recuperada en los nudos de
  cada elemento (`recovered`), que es lo que se dibuja (`results/drawing.py`); los modos de
  plastificación por punto (`Results.modes`).
- **El archivo** va por la versión 22; la huella (`model/fingerprint.py`) es elegida: entra lo que
  cambia un número y, lo nuevo, solo cuando el modelo lo usa.

**Medido al revisar** (regla 6): el caso 005 (28 066 T6) tarda **20 s** en calcularse con la
variante compilada, y 33 de cada 47 s del perfil son el ensamblaje de la rigidez elástica, que la
variante compilada delega en Python. Para el probabilístico, que repite el cálculo, importa:
`elastic_kept` evita repetirla cuando las muestras no cambian E ni ν (D13).

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

- **`ogr_core.statistics.distributions`**: siete distribuciones con truncamiento por mínimo y máximo
  relativos (inversa de la función de distribución, no rechazo: conserva los estratos),
  `sample_variables` (Monte Carlo e hipercubo latino, con semilla y estratos compartidos),
  `correlate_pair` (reordenación de rangos, Iman y Conover según su docstring, sin referencia
  completa) y `SampleStatistics` (media, desviación con n − 1, fracción bajo un umbral, índices de
  fiabilidad normal y lognormal, histograma). **No hay estimas puntuales.** Se usa tal cual.
- **`ogr_core.statistics.random_variables`**: las variables del `Project` de equilibrio límite (sus
  materiales, soportes, cargas, sismo y nivel freático); no sirve para el modelo de este programa,
  que es otra clase (D3).
- **OGR Slip2D**, solo lectura: `ogr_slip2d/probabilistic.py` (las muestras sobre copias, las que
  fallan contadas y con su porqué) y `ogr_slip2d/sensitivity.py` (una variable cada vez entre su
  mínimo y su máximo, las demás en la media, 50 intervalos por defecto). Los ejecutores son del
  programa, no del núcleo (núcleo v0.1.346, D337): aquí también.

**Nada que pedir a OGR-Core** para cerrar esta spec (D23).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| **Las estimas puntuales de dos puntos**: las 2ⁿ combinaciones de x̄_k ± σ_k, con pesos w = 1/2ⁿ; ȳ = Σ w f_i; σ_y² = Σ w f_i² − (Σ w f_i)²; variables independientes | Rosenblueth (1975), *PNAS* 72(10), 3812–3814: ecs. (1), (6)–(11) con ν_X = 0, y Figs. 1–2 (varias variables, con los pesos de la correlación); **leído después del cierre** (al revisar se tomó de la transcripción de T08) | págs. 3812–3813 |
| **El ejemplo**: túnel circular en medio elástico, S1 = 30 ± 5 MPa (horizontal), S3 = 15 ± 2 MPa, Sz = 10 MPa, E = 20 GPa, ν = 0.25; cuatro modelos | El mismo informe, págs. 3–4, tabla 1 (**los datos**; su resultado, 73.6 ± 14.8 MPa, es de otro programa: no es un valor esperado) | T08 §1.6 |
| **Kirsch**: σθ(a, θ) = (σ1 + σ3) − 2(σ1 − σ3) cos 2θ en el contorno del hueco | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), ec. (8.116) | §8.5, pág. 220 (caso 005) |
| **Que la estima puntual es exacta en la media y la desviación de una salida lineal**: con x_k = x̄_k ± σ_k equiprobables e independientes, la distribución discreta tiene la media, la varianza y la independencia de las de entrada, y la media y la varianza de y = a + Σ b_k x_k solo dependen de eso | **Identidad**, demostrada en el plan (T08 §1.7 lo apunta como «observación propia, a verificar») | `plan.md` |
| **El muestreo** (Monte Carlo, hipercubo latino, truncamiento, correlación de rangos) | El del núcleo, sin cambios (D2) | `ogr_core.statistics.distributions` |

**Lo que se buscó y no está** (2026-12-14): **Rosenblueth (1975)**: PubMed Central (PMC433085)
la sirve, pero detrás de una comprobación de navegador que una descarga automática no pasa; la
página de PNAS y Europe PMC devuelven 403. **Se pide a la propietaria** que la baje con el
navegador a `Referencias/Bibliografia/Por_ordenar/` (D2). La carpeta B la cita como «Rosenblueth
(1972)»: sin la de 1975 a la vista no se puede decir si es otra o una errata. Tampoco están, y no
hacen falta (nada de lo que dan se programa aquí): Valley, Kaiser y Duff (2010), Hoek (1992), Iman,
Davenport y Zeigler (1980), Startzman y Wattenbarger (1985), Law y Kelton (1991), Duncan (2000).
Leído de paso, abierto: Ko y Papakonstantinou (2024), arXiv 2403.13203, §2.2: describe la de
Rosenblueth como producto tensorial de 2ⁿ puntos, sin sus fórmulas.

### Las fichas releídas

- **`VER-SLP-91`** (talud con curva potencial, sensibilidad de A y b): la sensibilidad **no tiene
  resultados publicados**; la ley no da d ni c, la cota de la superficie izquierda está tapada y la
  malla no se documenta; el factor que publica es de Perry (1993) sobre una superficie prefijada, y
  ese artículo no está. **Fuera** (D24), con lo que falta en su ficha.
- **`EJ-SEE-03`** (desembalse con permeabilidad aleatoria): campos aleatorios generados con otro
  programa y permeabilidad variable en el espacio, que no existe. **Fuera** (D24).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 2, 8. Qué métodos | **Cuatro**: las **estimas puntuales** de Rosenblueth de dos puntos (2ⁿ cálculos, variables independientes), **Monte Carlo** y el **hipercubo latino** (los del núcleo), y la **sensibilidad**: cada variable, sola, de su mínimo a su máximo, las demás en su media. Uno por análisis | Los tres que describen T08 y M27; la sensibilidad, la de RF-12 y Slip2D, con la misma maquinaria |
| D2 | — : las fuentes | **Rosenblueth (1975) no se ha conseguido** (arriba): el método se toma de T08 (ecs. 1–2), y el caso no depende de él más que por la **identidad de la salida lineal**, que se demuestra en el plan. **El muestreo es el del núcleo, sin tocarlo**: sus distribuciones beta y gamma, su lognormal con la media y la desviación de la variable y su reordenación de rangos son suyas y viajan con sus tests | «No inventes»; lo genérico, del núcleo |
| D3 | 3. Qué variables | **Una variable aleatoria propia de este programa** (`model/statistics.py`; la del núcleo es del `Project` de equilibrio límite): **objeto** (material, propiedad de junta o campo), **parámetro**, distribución, desviación, mínimo y máximo relativos y correlación. **Los parámetros que se ofrecen**: de un **material usado** por alguna región, E, ν, el peso específico, K y Kz (con la gravedad del terreno real) y cada parámetro numérico de su ley que tenga valor (`LAW_PARAMETERS`); de una **propiedad de junta usada**, kn, ks, c, φ, ψ, la tracción, los residuales si los tiene, JRC, JCS y φr; del **campo**, σ1, σ3, σz y el ángulo (constante) o el peso, K y Kz de cada estrato (gravitatorio). Fuera: soportes, cargas, agua y geometría (D24). **Hardening Soil con los internos calibrados se niega** (cada muestra recalibraría, 20–80 s ocultos: 026, D7); con los internos dados, sí | M27 §4, D06; lo que el modelo usa (RF-1) |
| D4 | 3. La media | **El valor del modelo**, que no se edita aquí (como D06): la variable guarda la dispersión, no el valor. Cambiar el modelo cambia la media | Una sola fuente del valor |
| D5 | 4. El cálculo con las medias | **Es el cálculo de siempre** (el `.h5` de las fases y el SSR): el «archivo base». **No entra** en la media ni en la desviación de ningún método; se dice. En las estimas puntuales, con una salida lineal, la media de las 2ⁿ es la del base (identidad del caso 069) | M27 §2, I05 §5.1; lo que no está documentado no se suma |
| D6 | 5. Las muestras que fallan | **Una muestra inválida** (un parámetro que el modelo no admite: ν ≥ 0.5, c < 0…) **o con una fase que no converge** sale de los estadísticos de esa fase y de las siguientes, **contada y listada con su porqué**. **Con estimas puntuales**, si falta un punto de una fase, los estadísticos de esa fase **no se dan** (los pesos dejan de valer) y se dice; antes de calcular se comprueba que los 2ⁿ puntos son modelos válidos. **El SSR de una muestra**: su factor, como el del base; una que no llega a su fase no tiene factor y no cuenta; una en la que ningún ensayo converge (F < F_min) **cuenta como rotura** en la fracción y sale de la media y la desviación; las dos cosas, dichas | T08 no lo documenta; nada en silencio |
| D7 | 6. Qué se guarda y dónde | **Por fase y por magnitud del catálogo que la fase tenga** (las de tensión total y efectiva, de presión, de exceso, de deformación y de desplazamiento, y el factor de resistencia; no el ángulo θ1, ni los ejes del material, ni los estados de las leyes): **la media y la desviación en los puntos de integración** (el valor del motor, para las consultas), **con el tensor medio y su covarianza** en cada punto (la tensión total y efectiva y la deformación: la desviación de cualquier combinación lineal de sus componentes, como σθ, que no sale de las de cada componente) **y en los nudos de cada elemento** (el valor recuperado de cada muestra, lo que se dibuja: la media dibujada es la media de los dibujos); los desplazamientos, en los nudos. **La probabilidad de plastificación**: la fracción de muestras en que cada punto plastifica, y cada elemento (algún punto suyo). **Por muestra**: los valores de las variables, su estado y su porqué y, por fase, el mayor desplazamiento y la fracción de puntos plastificados; el factor del SSR y su motivo. **No los campos de cada muestra** (con 1000 muestras de la malla del 005, 0.9 GB por fase). El coeficiente de variación, σ/|μ|, al leer (sin valor donde μ = 0) | I05 §5.2, §5.7; memoria acotada |
| D8 | — : la desviación | **Estimas puntuales: la de T08**, poblacional con w = 1/2ⁿ; **Monte Carlo e hipercubo latino: la muestral**, con n − 1 (la de `SampleStatistics` del núcleo); **sensibilidad: ninguna**. Se dice con el resultado | Cada método con su definición; regla 12 |
| D9 | 7. Correlación y truncamiento | **El truncamiento**, el del núcleo: mínimo y máximo relativos, obligatorios en Monte Carlo y el hipercubo (sin ellos la variable no es aleatoria: se dice, RF-3). **La correlación**: entre dos variables del **mismo objeto** (c–φ, la típica), con un coeficiente de −1 a 1, por la reordenación de rangos del núcleo, solo en Monte Carlo y el hipercubo. **Las estimas puntuales** solo leen la media y la desviación: **se niegan** con correlación; la distribución y los límites no se leen, y se dice. **«Residual = Peak»** (D06) **no hace falta**: un material sin residual tiene la de pico, y uno con residual la tiene como variable propia | T08 (sin correlación); M27 §3; regla 7 |
| D10 | 1. La probabilidad de rotura | **Las dos, cada una con su nombre** (regla 12): **la normal**, Φ((u − μ)/σ) con la media y la desviación de los factores, en todos los métodos (la que I05 §5.8 dice que usa el programa de referencia); y **la fracción de muestras** con F < u, solo en Monte Carlo y el hipercubo (la del núcleo; en las estimas puntuales, la fracción de 2ⁿ puntos no es una probabilidad). Con el índice de fiabilidad β = (μ − u)/σ. **u = 1 por defecto, un dato de la lectura** (no del modelo: no cambia el cálculo). El 35.21 % de P06 no se copia: lo que no se sabe de él (el redondeo, si entra el base) no se supone | Duda 1, opción (c) |
| D11 | 8. La sensibilidad | **Aquí**, como el cuarto método: cada variable de su mínimo a su máximo (media ± límites relativos) en **11 puntos por defecto** (10 intervalos; dicho; de 2 a 101), las demás en la media. Las salidas, las de D7 por muestra: el factor del SSR, el mayor desplazamiento y la fracción plastificada de cada fase; **dónde el factor cruza u**, interpolado linealmente entre los dos puntos que lo encierran (dicho) | RF-12; Slip2D lo tiene en equilibrio límite |
| D12 | 9. El SSR probabilístico | **Se acepta el coste**: cada muestra hace su búsqueda entera. **Los ensayos de una muestra van en serie** dentro de ella; las muestras, en paralelo (D13) | Lo directo; el paralelo está en las muestras |
| D13 | RF-6: procesos y semilla | **Las muestras en un pool de procesos** (`ogr_core.processes`, el de la 009), tantos como el reparto del procesador del modelo (`cpu_percent`) y nunca más que muestras, **por tandas, sumadas en el orden de las muestras**: los mismos números, bit a bit, con cualquier número de procesos. Cada proceso calcula sus muestras dentro de `elastic_kept` (la rigidez elástica se reutiliza cuando E y ν no cambian). **La semilla**: la del generador del núcleo, guardada en el modelo, **1 por defecto** (dicha) | Lo de la 009 (D18) y la 011 (A3) |
| D14 | RF-5: el coste y los límites | **Antes de lanzar**, las operaciones y la ventana dicen **cuántos cálculos** hará (sin contar el base) y, **con el base calculado**, el progreso dice el tiempo de una muestra y lo que falta. **Límites**: estimas puntuales hasta **10 variables** (1024 cálculos; M27); Monte Carlo y el hipercubo, de 2 a 100 000 muestras. **El aviso antes de lanzar**, en la ventana, por encima de **200 cálculos** (fijado con la medida de la parte A: con la malla del 005, 20 s por muestra, 200 son 1 h 7 min en un proceso). **Por defecto**: el hipercubo latino, **100 muestras** (dichos) | RF-5; regla 12 |
| D15 | RF-1, RF-3: las reglas | **Se niega con su regla** (`statistics`): el análisis activo sin variables; una variable de un objeto o parámetro que el modelo no usa o no tiene; dos sobre el mismo parámetro; σ ≤ 0 donde se lee; sin rango en Monte Carlo o el hipercubo (con el porqué del núcleo: `not_random_reason`); la correlación fuera de [−1, 1], consigo misma, con otro objeto o con estimas puntuales; más de 10 variables con estimas puntuales; un punto de las estimas puntuales que el modelo no admite (se dice cuál); Hardening Soil calibrado | Nada en silencio (RF-3) |
| D16 | RF-11: el archivo de resultados | **El grupo `/statistics` de `modelo.h5`** (ADR-0003), opcional como `/ssr`: la versión del formato no cambia; un archivo sin él se lee como antes. Lo de D7 y, como atributos, el método, el número de muestras, la semilla, las variables con su media y la definición de la desviación | Como la 009 |
| D17 | RF-11: el modelo | **La versión 23** del archivo, con la clave `statistics` siempre (activo, método, muestras, semilla, puntos de la sensibilidad, variables); lee la 22. **La huella**: entra cuando el análisis está activo, y no cuando no (un modelo sin él conserva su huella) | Como la 015 a la 026 |
| D18 | RF-8: el cálculo | **Dentro de `calculate`**, después de las fases y el SSR del base: **se hace también si una fase del base no converge** (cada muestra es un cálculo con sus fases: un talud con F < 1 en las medias es justo aquel cuya probabilidad de rotura se pide), y no si el cálculo se paró, y se dice; una cancelación deja las fases y el SSR del base escritos y válidos, y `/statistics` `cancelled` (como el SSR). El progreso, **por muestra** (su número, cuántas, si falló) | La 006 y la 009 |
| D19 | RF-9, RF-10: la lectura | **`results_field` con `statistic`**: el base (por defecto), la media, la desviación, el coeficiente de variación o la probabilidad de plastificación; **las consultas** con la estadística en los puntos y en los nudos; **`statistics_get`**: el resumen (método, muestras, falladas y su porqué, los dos PF con su método, β, el histograma de los factores, la tabla de muestras, la sensibilidad con sus cruces) | I05 §5.2, §5.7, §5.8 |
| D20 | — : las operaciones | Los nombres de Slip2D: **`random_variable_set`**, **`random_variable_delete`**, **`random_variable_list`** (con los parámetros que se ofrecen y su valor), y **`statistics_configure`** (activo, método, muestras, semilla, puntos); el cálculo es `analysis_run` | La suite comparte nombres |
| D21 | Partes y versiones | **En `main`, sin tocar `rust/`**: **A, v0.0.114**, las variables, el plan de muestras, las reglas, el cálculo, los acumuladores y `/statistics`; **B, v0.0.115**, el archivo 23, la huella, las operaciones, la lectura (`results_field`, consultas, `statistics_get`) y el informe; **C, v0.0.116**, la ventana (el menú Statistics, sus diálogos, la estadística en la interpretación, el histograma, la sensibilidad); **D, v0.0.117**, el caso 069 y el cierre | Como la 021 a la 026 |
| D22 | — : el caso | **069, «Kirsch con la tensión de campo incierta»**, sobre el modelo y la malla del **caso 005** (T6, regla 9), con los datos del ejemplo de T08 (σ1 = 30 ± 5 MPa horizontal, σ3 = 15 ± 2 MPa, σz = 10 MPa; E y ν los del 005: en elasticidad plana σθ no depende de ellos). **(A) estimas puntuales**: la media y la desviación de σθ (del tensor medio y su covarianza, D7) en **todos los puntos de integración sobre r = a** frente a las de Kirsch, μ = (σ̄1 + σ̄3) − 2(σ̄1 − σ̄3) cos 2θ y σ = √((1 − 2 cos 2θ)² s1² + (1 + 2 cos 2θ)² s3²) (la identidad lineal), **0.5 %** relativo al valor del punto, la tolerancia del 005 en la misma malla; (B) **hipercubo latino, 8 muestras, semilla 1**: la media y la desviación muestrales de σθ frente a las de Kirsch evaluado en **las mismas muestras** (Kirsch es exacto en cada una: la comparación no depende del azar), 0.5 %; (C) **identidad**: la media de las estimas puntuales igual al base en cada punto, 10⁻⁹ relativo (linealidad; solo redondeo). La cifra del informe de T08 (73.6 ± 14.8) es de otro programa: no se usa | Regla 1: Kirsch; regla 9 |
| D23 | — : el núcleo | **Nada que pedir**. Las estimas puntuales no están en el núcleo y solo las usa este programa: viven en `model/statistics.py`, sin elementos finitos, con su test; **si OGR Slip2D las quiere, se piden a OGR-Core** y se quitan de aquí (decisión de la propietaria) | La regla de «Un núcleo y varios programas» |
| D24 | Fuera | `VER-SLP-91` y `EJ-SEE-03` (arriba, en sus fichas); variables de soporte, cargas, agua y geometría; los campos aleatorios; la estadística de bulones y revestimientos (I05 §5.6), la condición μ + kσ (§5.3), la curva de error sobre una consulta (§5.4) y la exportación (§5.5); guardar los campos de cada muestra; las variantes de las estimas puntuales con correlación o asimetría | Sin caso ni fuente; anotados |
| D25 | 10. La tolerancia estadística | **Ninguna en el caso** (D22 compara con Kirsch en las mismas muestras). La convergencia de las muestras a su distribución es del núcleo, y se mira en los tests con su tolerancia fijada antes: con N muestras, la media a 4σ/√N y la desviación a 4σ/√(2(N − 1)) (Monte Carlo, la del error típico; el hipercubo, más estrecha) | Sin azar en lo que cierra la spec |
| D26 | 11. Cuándo | **Ahora**: la abre la propietaria | — |

## Depende de

- Specs 005 (los resultados, las magnitudes, la recuperación), 006 (el trabajo en subproceso, la
  ventana), 009 (el SSR y su pool de procesos), 011 (`elastic_kept`), 004 (el modelo, el archivo, la
  huella, la conversión única de la tensión de campo) y la 008 en adelante (los parámetros de cada
  ley); el caso 005 (su malla y su tolerancia).

## Contexto y objetivo

Un cálculo determinista da un número para unos datos que no se conocen con exactitud. El
probabilístico repite el cálculo con los datos inciertos y resume la dispersión de lo que sale:
media, desviación típica y coeficiente de variación de tensiones y desplazamientos, probabilidad de
plastificación por elemento y, con SSR, la distribución del factor crítico y la probabilidad de
rotura. El análisis de sensibilidad barre un parámetro y mira cómo responde el resultado.

Es un bucle externo sobre el motor: no lo toca (regla 11), pero multiplica su coste. Con estimas
puntuales el número de cálculos crece como 2ⁿ; con SSR cada muestra es una búsqueda completa.

## Usuarios / actores

- **Ingeniero de rocas y de taludes**, que necesita la dispersión del resultado y no solo un valor.
- **Investigador y docente**, que comparan estimas puntuales con Monte Carlo en el mismo modelo.
- **Agente vía MCP**, que define las variables, lanza el análisis y lee el resumen.

## Historias de usuario

- H1: Como ingeniero quiero declarar como aleatorios parámetros de material, de junta y de tensión
  de campo, y obtener la media y la desviación de cualquier magnitud, para saber cuánto me fío.
- H2: Como ingeniero quiero la probabilidad de rotura de un talud por SSR, y saber cómo se ha
  calculado, para no tomar por buena una cifra que dependa de una hipótesis oculta (P06).
- H3: Como ingeniero quiero barrer un parámetro y ver dónde el factor crítico cruza 1.
- H4: Como investigadora quiero repetir un análisis exactamente: misma semilla, mismas muestras.
- H5: Como ingeniero quiero saber antes de lanzar cuántos cálculos hará y, al empezar, cuánto
  tardará.

## Requisitos funcionales (EARS)

**Variables y muestreo**

- RF-1: EL SISTEMA permite declarar como aleatorio un parámetro de un material, de una propiedad de
  junta o de la tensión de campo de entre los que el modelo usa (D3), con su distribución,
  desviación y límites; la media es el valor del modelo (D4); SI el parámetro no lo usa el modelo,
  ENTONCES no se ofrece y se niega (D15).
- RF-2: EL SISTEMA ofrece estimas puntuales de Rosenblueth, Monte Carlo, hipercubo latino y
  sensibilidad (D1); los dos de muestreo con el del núcleo y la semilla guardada en el modelo (D13).
- RF-3: SI una variable no tiene dispersión, o la combinación de método y datos no es válida,
  ENTONCES EL SISTEMA lo dice con su regla y no la trata en silencio como determinista (D15); lo
  que un método no lee (la distribución en las estimas puntuales) se dice (D9).
- RF-4: EL SISTEMA aplica la correlación y el truncamiento de D9 y lo escribe con el resultado.

**Cálculo**

- RF-5: CUANDO se pide un probabilístico, EL SISTEMA dice antes de empezar cuántos cálculos hará y,
  al terminar el base, el tiempo de una muestra; SI pasan de 200, ENTONCES la ventana avisa antes de
  lanzar (D14).
- RF-6: EL SISTEMA calcula cada muestra sobre una copia del modelo, nunca sobre el del usuario, y
  el resultado no depende del orden ni del número de procesos (D13).
- RF-7: SI una muestra es inválida o no converge, ENTONCES EL SISTEMA hace lo de D6 y el resultado
  dice cuántas fueron, cuáles y por qué.
- RF-8: EL SISTEMA calcula en subproceso, cancelable, con el progreso por muestra (D18).

**Resultados**

- RF-9: EL SISTEMA da la media, la desviación típica y el coeficiente de variación de las
  magnitudes de D7, y la probabilidad de plastificación por punto y por elemento.
- RF-10: CON SSR, EL SISTEMA da el factor crítico de cada muestra, su media, su desviación, su
  histograma y la probabilidad de no llegar a un umbral (1 por defecto, editable), con el método
  con que se ha calculado esa probabilidad escrito junto a ella (D10; regla 12).
- RF-11: EL SISTEMA guarda en `modelo.h5` lo de D7 (D16), con la huella del modelo, las variables,
  el método, el número de muestras y la semilla; el modelo, en el archivo 23 (D17).

**Sensibilidad**

- RF-12: EL SISTEMA barre una variable cada vez entre su mínimo y su máximo, con las demás en su
  media, y da la curva de cada salida y dónde el factor cruza el umbral; el número de puntos va con
  el resultado (D11; regla 12).

**Reglas transversales**

- RF-13: El motor no sabe que hay un probabilístico: recibe una entrada como cualquier otra (regla
  11). Lo que genera y combina las muestras es Python; no se toca `rust/`.
- RF-14: Las variables de tensión de campo se escriben en el convenio del usuario y pasan por la
  conversión única de la 004 (regla 10): la muestra es un modelo, y se traduce como cualquiera.
- RF-15: Cada ajuste nuevo (método, número de muestras, semilla, correlación, truncamiento, umbral,
  puntos del barrido, la desviación de cada variable) lleva su test que mueve el número (regla 7);
  los textos pasan por `tr()` y las acciones están en el menú Statistics (reglas 2 y 3).

## Validación numérica

| Caso | Referencia | Qué se compara |
|---|---|---|
| **069** (A) estimas puntuales | Kirsch (JCZ 8.116) y la identidad lineal | μ y σ de σθ en los puntos sobre r = a, 0.5 % |
| **069** (B) hipercubo latino, 8 muestras | Kirsch en las mismas muestras | μ y σ muestrales de σθ, 0.5 % |
| **069** (C) media de las estimas puntuales y base | Identidad (linealidad) | 10⁻⁹ relativo |
| Desviación nula | Identidad | Cada muestra igual al base, bit a bit |
| Semilla, orden y procesos | Identidad | Misma semilla, mismos resultados; con 1 y con 4 procesos, bit a bit |
| Estimas puntuales de una función conocida | Identidad (la del plan): lineal, exacta; cuadrática, la media exacta | Fórmula cerrada |
| Probabilidad de rotura | La función de distribución normal; el recuento | Φ((u − μ)/σ); la fracción |
| Sensibilidad en elasticidad | Identidad: el desplazamiento ∝ 1/E, y ∝ γ con solo peso propio | Producto y cociente constantes, 10⁻⁹ |
| Convergencia del muestreo del núcleo | El error típico (D25) | Media y desviación de las muestras |
| Regla 7 | — | Cada ajuste de RF-15 mueve el número |

## Requisitos no funcionales

- Coste: el de un determinista por el número de muestras, repartido entre los procesos; con SSR,
  también por sus ensayos. La memoria de los estadísticos, la de dos campos por magnitud y fase;
  la de cada tanda, la de los campos de sus muestras (D7, D13).
- Un modelo sin análisis probabilístico no se hace más lento ni cambia su huella.
- Sin dependencias nuevas.

## Casos límite

- Una sola variable; diez con estimas puntuales (1024); once, negadas.
- Variable que el modelo no usa: material sin asignar, cohesión de un material elástico.
- Muestra con un parámetro sin sentido físico (D6); con estimas puntuales, negada antes.
- Ninguna muestra converge; todas fallan; ninguna llega al SSR.
- Muestras en mecanismos distintos, elástico y plástico: T08 advierte que las estimas puntuales
  fallan y que la salida deja de ser normal (lo dice la nota del resultado).
- Variables en un modelo con fases; elementos excavados en una fase (sin valor).
- Modelo cambiado después del cálculo: resultados obsoletos (ADR-0003).

## Fuera de alcance

D24; la ampliación (D27–D38) trae lo que tiene fuente y deja fuera lo de D38.

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D26, 2026-12-14)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo
- [x] El caso 069 y las identidades de la tabla, dentro de tolerancia y con dientes
- [x] Coste medido (el caso 005, 20 s por cálculo) y el umbral del aviso (200) fijado con esa medida
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado (v0.0.114 a v0.0.117); fichas con su «Seguimiento» (`VER-SLP-91`,
      `EJ-SEE-03`)

## Los RF, uno a uno (2026-12-14)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: los parámetros que el modelo usa (D3), con la media del modelo; los demás, negados | `model/statistics.offered`, `variable_problems`; `test_statistics_model_v0114::TestTheOffer`, `TestTheRules` |
| RF-2 | Hecho: estimas puntuales, Monte Carlo, hipercubo latino y sensibilidad; la semilla en el modelo | `statistics.plan`; `TestThePointEstimates`, `TestTheSamples` |
| RF-3 | Hecho: cada regla de D15 con su frase; lo que un método no lee, dicho en «lo que decide» | `statistics.problems`; `translate.statistics_values` |
| RF-4 | Hecho: el truncamiento y la correlación por rangos del núcleo, escritos con el resultado | `test_the_correlation_by_ranks`; `/statistics` (`variables`) |
| RF-5 | Hecho: cuántos cálculos antes de lanzar (operaciones y ventana), el aviso por encima de 200, el tiempo del base al empezar | `statistics_configure`; `StatisticsSettingsDialog`; el evento `statistics_started` |
| RF-6 | Hecho: cada muestra sobre una copia; 1 y 3 procesos, los mismos bits | `test_probabilistic_run_v0114::TestTheProcessesAndTheSeed` |
| RF-7 | Hecho: las inválidas y las que no convergen, contadas con su porqué; sin un punto, las estimas puntuales no dan la fase | `TestTheSamplesThatFail` |
| RF-8 | Hecho: en el subproceso del cálculo, cancelable, con el progreso por muestra | `api/worker.py`; `test_a_stop_leaves_the_base`; la ventana del cálculo |
| RF-9 | Hecho: media, desviación y CV en los puntos y en los nudos; la probabilidad de plastificación por punto y por elemento | `results/statistics.py`; `results_field(statistic=…)`; caso 069 |
| RF-10 | Hecho: el factor de cada muestra, su media, su desviación, el histograma y las dos probabilidades con su método; el umbral, de la lectura | `statistics_get`; `TestTheFailure`; `test_a_job_and_what_it_says` |
| RF-11 | Hecho: `/statistics` con la huella, las variables, el método, las muestras y la semilla; el archivo 23 | `store.Writer.add_statistics`; `test_statistics_api_v0115::TestTheFile` |
| RF-12 | Hecho: cada variable de su mínimo a su máximo, los puntos con el resultado, los cruces | `TestTheSensitivity`; el gráfico de sensibilidad |
| RF-13 | Hecho: el motor no cambia; nada en `rust/` | — |
| RF-14 | Hecho: la muestra es un modelo, traducido como cualquiera (la conversión única de la 004) | `statistics.with_values` |
| RF-15 | Hecho: regla 7 de cada ajuste; `tr()` y su traducción; las acciones en Statistics | `TestRuleSeven`; `test_gui_statistics_v0116`; el censo de la ventana |

## La ampliación: requisitos, validación y criterios (D27–D38)

- RF-16: CON estimas puntuales, EL SISTEMA admite la correlación entre dos variables del mismo
  objeto con los pesos de Rosenblueth (1975, Fig. 1) y lo dice con el resultado (D27, D28).
- RF-17: EL SISTEMA da, por fase, la media y la desviación de las fuerzas de cada viga de
  revestimiento y de cada barra de bulón, el mayor N y el porcentaje en el límite de cada bulón, y la
  probabilidad de plastificar o de llegar al límite (D29).
- RF-18: EL SISTEMA dibuja μ + kσ con k de −3 a 3, y la leyenda puede fijarse a μ ± 3σ (D30).
- RF-19: SOBRE una consulta de línea, poligonal o contorno, EL SISTEMA da la media y la media ± σ en
  cada punto y su gráfico (D31).
- RF-20: EL SISTEMA exporta a CSV la consulta estadística y la tabla de muestras, con su cabecera
  (D32).
- RF-21: CUANDO se pide guardar las muestras, EL SISTEMA guarda cada una en su archivo, la abre en
  la interpretación como una fase y dice antes de lanzar el tamaño estimado (D33).
- Regla 7: k, el rango fijado, la correlación de las estimas puntuales y `keep_samples` (este, el
  número: se abren otras muestras), cada uno con su test.

| Caso | Referencia | Qué se compara |
|---|---|---|
| **069** (D) estimas puntuales con ρ = −0.5 | Kirsch con la covarianza (D36) | μ y σ de σθ en el contorno, 0.5 % |
| Pesos de Rosenblueth | La Fig. 1 y la Fig. 2 (pág. 3813) | Los pesos de 2 y 3 variables, exactos; su suma, 1 |
| Welford con pesos | La ec. 1 directa | 10⁻¹²; sin pesos, los mismos bits que antes |
| Soportes en elástico | Identidad (linealidad) | La media de las estimas puntuales igual al base, 10⁻⁹ |
| μ + kσ | Identidad | k = 0 es la media; k = 1 − k = −1 es 2σ |
| Muestra guardada | Identidad | La muestra k abierta es el cálculo de su modelo, bit a bit |
| Exportación | Lectura de vuelta | Los números del CSV son los del archivo (repr) |

- [x] D27–D38 aprobadas por la propietaria (2026-12-14, «si»)
- [x] RF-16 a RF-21 con su test y la regla 7
- [x] 069 (D) y las identidades, dentro de tolerancia y con dientes
- [x] Toda acción nueva en un menú, con su traducción; la lista por componente de la guía
- [x] Changelog v0.0.120 a v0.0.123

| RF | Estado | Dónde |
|---|---|---|
| RF-16 | Hecho: los pesos de la Fig. 1 en producto por parejas; los vértices de peso 0, sin calcular; dicho en «lo que decide» | `statistics.point_weights`; `test_statistics_extension_v0120::TestTheWeights`; 069 (D) |
| RF-17 | Hecho: vigas (N, V, M, plastificar), barras (N, límite), bulones (mayor N, % en el límite) | `probabilistic.support_values`; `statistics_supports`; `TestTheSupports` |
| RF-18 | Hecho: `condition` con k de −3 a 3 y el rango `three_sigma` | `results/statistics.py`; `test_statistics_reading_v0121::TestTheCondition` |
| RF-19 | Hecho: `statistics_query` de tipo `line` y `boundary`; su gráfico | `results/statistics.along`; `TestTheCurveOfError`; la ventana |
| RF-20 | Hecho: `statistics_table` (muestras, curva), leídas de vuelta | `results/table.py`; `TestTheTables` |
| RF-21 | Hecho: `keep_samples`, `<raíz>.samples`, `sample` en las operaciones de resultados, el tamaño dicho | `TestTheSamplesKept`; `TestTheSampleKept`; la ventana |

Las referencias D06 y P06 son de la carpeta A del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`, `dialogos/` y `reproducciones/`);
M27 e I05, de la carpeta B (`modelo/` y `compute_interpret/`); T00 y T08, de `C_teoria/`.
