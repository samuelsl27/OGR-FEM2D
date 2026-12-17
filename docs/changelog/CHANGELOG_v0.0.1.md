# OGR FEM2D v0.0.1 (cerrada el 2026-10-27)

**Fase 0: la prueba de concepto del motor** (spec 001, tareas T0–T18).

## Resultado

- **El motor se queda en Rust**: ADR-0001 aceptada por el propietario con las medidas delante.
  Criterios 1 a 4 cumplidos; el 5 en ≈ ×9.6 sobre NumPy vectorizado en la integración constitutiva
  (×16 en la llamada por iteración), que el propietario da por suficiente.
- **Lo que queda en el repositorio**: la implementación de referencia en Python del triángulo de 6
  nudos, de la elasticidad y del Mohr-Coulomb perfectamente plástico con su tangente consistente,
  la malla radial, el solver de escalones con Newton completo y partición del incremento, la
  interfaz común de las variantes, la variante Rust (`ogr_fem2d._engine`), la variante NumPy y la
  medida (`poc/`, solo para medir), las ruedas de las tres plataformas en la CI y el congelado.
- **Validación**: caso 001 (Kirsch) con 0.19 % en el peor punto; caso 002 (Salençon con la zona de
  arista, D8) con 1.10 % (ψ = 0°) y 1.47 % (ψ = 30°) en ur(a) y R0 dentro de un elemento;
  identidad del anillo de 21 m, elástico y Mohr-Coulomb, con el error bajando en cada malla.
- **Decisiones tomadas por el camino**: D7 (Newton completo con la tangente consistente, no rigidez
  inicial) y D8 (la referencia de STR-02 es la solución exacta del modelo, porque la hipótesis de
  Salençon no se cumple con los datos de la ficha).
- 88 tests, en verde en local y en la CI (Windows, macOS ARM y Linux; Python 3.11 a 3.13).

## Lo que se encontró

- **Tarea T1, las fuentes** (`spec/completed/001-prueba-de-concepto/plan.md`, «Formulación»):
  - el desplazamiento del hueco en Mohr-Coulomb con dilatancia no nula no está impreso en Salençon
    (1969); la fórmula de la ficha coincide a 1e-12 con la integración de su modelo en pequeñas
    deformaciones, y ese es su respaldo;
  - con el contorno a 21 m (la geometría de las fichas), la solución exacta del modelo ya se aparta
    de las fórmulas de medio infinito en ur(a) un 0.60 % (Kirsch) y hasta un 1.83 % (Salençon); la
    spec decía «en torno a un 0.2 %» sin haberlo calculado. De ahí D3 bis: casos a 100 m y la
    identidad del anillo de 21 m.
- **Tarea T3, el entorno**: el núcleo se fija a `ogr-core` v0.1.0 y el runner se niega a medir
  contra cualquier otra versión, en particular contra el `ogr_core` de OGR Slip2D, que tiene el
  mismo nombre de paquete. La primera versión del envoltorio fallaba con un `ModuleNotFoundError`
  confuso en ese caso; ahora lo explica y sale con 2.
- **Tarea T4, el T6**: la cuadratura cuadrática de la tabla 9.2 de Zienkiewicz y Taylor (2000)
  pone los puntos en el centro de los lados; con los nudos intermedios del hueco sobre el círculo,
  hay puntos de integración exactamente en r = a.
- **Tarea T5, el Mohr-Coulomb**: el Box 8.6 de de Souza Neto et al. (2008) tiene una errata en σ1
  de la arista izquierda (Δγb por Δγa; la ec. 8.78 y su propia subrutina SUMC están bien), y el
  criterio de elección de arista solo se pudo fijar con la subrutina. Por eso cada retorno se
  construye desde la ec. (8.68) y los vectores de flujo, y los tests comprueban las ecuaciones de
  los planos: una comprobación con errores introducidos a propósito confirma que los cazan.
- **Tarea T6, la malla radial**: el área de la malla no es la de la corona (los arcos son parábolas)
  pero se conoce exacta, por la cuadratura de la parábola de Arquímedes, y la cuadratura del T6 la
  da a 1e-16; la diferencia con π(b² − a²)/4 baja como Δθ⁴. Una mutación sobrevivió a los primeros
  tests (el nudo intermedio de un lado radial fuera de su centro: no cambia el área ni invierte
  nada), y se añadió el invariante que define la construcción: en polares, cada nudo intermedio es
  la media de sus esquinas. Con la diagonal recta, la malla de una sola división angular sale con
  un elemento degenerado; la construcción polar lo evita.
- **Tarea T7, los escalones y las iteraciones**:
  - la (4.77) de de Souza Neto et al. (2008) divide el residuo por ‖f_ext‖, que al final de una
    excavación es cero (el hueco queda libre): se divide por la norma de la carga de la fase, el
    término de tensión inicial de la (2.13b) de Zienkiewicz y Taylor (2000);
  - la identidad de la carga de la excavación (resultante P0·a sobre el arco del hueco) falló la
    primera vez por una cuenta incompleta del test, no del código: los nudos extremos del hueco
    reciben además la parte del lado radial del eje en el que están, P0·(r1 − a)/6;
  - **la rigidez inicial converge muy despacio en Mohr-Coulomb, y empeora al refinar la malla**
    (anillo de 21 m, cinco escalones, tolerancia 1e-8; factor de reducción del residuo por
    iteración en el último escalón): con ψ = 0°, 0.965 en la malla de 4 × 12 divisiones (521
    iteraciones) y 0.9966 en la de 8 × 24 (4873 iteraciones, 141 s en Python); con ψ = 30°, 0.996
    ya en la de 4 × 12 (4170 iteraciones). Con un factor tan cerca de 1, además, un residuo pequeño
    no asegura un desplazamiento preciso (el error en u va como r/(1 − ρ)). Con mallas de la
    finura que piden las tolerancias de D3, el oráculo en Python tardaría decenas de minutos por
    caso. **Pendiente de decisión del propietario** (cambia el plan, «Iteraciones»);
  - con mallas gruesas el Mohr-Coulomb da mucha dispersión en ur(a) entre nudos vecinos del hueco
    (±10 % con ψ = 0° y −35/+56 % con ψ = 30° en la de 4 × 12, donde la zona plástica ocupa uno o
    dos elementos); con la de 8 × 24 y ψ = 0° baja a +0.4/+2.2 %. Es error de discretización que
    baja con la malla, no un defecto visto hasta ahora, pero obliga a mallas finas cerca del hueco.
  - con diagonales alternas (prueba aparte, no en el código) la dispersión del Mohr-Coulomb se
    ordena: los nudos intermedios del hueco salen bien (−1.9 % y +0.3 % en la malla de 4 × 12) y
    son las esquinas las que oscilan (hasta −22/+30 % con ψ = 30°). En todos los puntos plásticos
    σz es la intermedia y f = 0 a 1e-12: el material hace lo que debe. La firma es la de un
    bloqueo del T6 por la restricción del flujo plástico; está por respaldar con una fuente.
- **Tarea T8, parte elástica**: el anillo de 21 m contra `lame_fixed_outer` converge limpio, con
  orden ≈ 2.9 en ur y 1.5–1.9 en σθ en los puntos de integración del hueco (Zienkiewicz y Taylor
  2000, §14.1, dan O(h²) para las tensiones del elemento cuadrático). Con gradación √g y el doble
  de divisiones, las mallas quedan anidadas.
- **Tarea T9, caso 001 (Kirsch, 100 m)**: tolerancias escritas antes del estudio (commit
  962f504); la malla de 8 × 32 divisiones es la primera que cumple el 0.5 % de D3 en el peor
  punto (0.19 % en ur(a) y en σθ(a)); la de 4 × 16 se queda en 1.34 % y 0.59 %.
- **D7, Newton completo con la tangente consistente** (decidido tras la T7): la tangente del
  Mohr-Coulomb se construye desde las mismas ecuaciones lineales del retorno (con plasticidad
  perfecta cada retorno es afín en las tensiones de prueba) y coincide a 1e-15 con las expresiones
  de la subrutina CTMC de de Souza Neto et al. (2008) en el plano y en las dos aristas, y a 1e-10
  con la derivada numérica de la actualización en las cinco regiones, también con valores
  principales repetidos (ec. A.30). Newton da la misma solución discreta que la rigidez inicial
  en 6–8 iteraciones por escalón, con convergencia cuadrática.
- **La hipótesis de Salençon no se cumple en el caso STR-02** (pendiente de decisión del
  propietario). Con los datos de la ficha, si no hubiera deformación plástica en z, σz =
  p0 − ν(Δσr + Δσθ) llegaría a 20.39 MPa en la pared, por encima de σθ = 11.95 MPa: para
  r < 1.281 m, σz sería la principal mayor (en compresión), no la intermedia. El modelo lo resuelve
  como debe, con retorno a la arista (σz = σθ) en los puntos con r de 1.000 a 1.241 m y al plano
  de 1.306 a 1.721 m. Las tensiones σr y σθ y el radio plástico no cambian (el equilibrio no ve
  σz), pero el desplazamiento sí: la solución cerrada extendida con esa zona (el flujo de la
  arista, ecs. 8.58–8.59 de de Souza Neto et al., con εz = 0, da k εp_r + εp_θ = e_z) da ur(a)
  un **+0.99 % (ψ = 0°) y un +1.90 % (ψ = 30°)** por encima de Salençon en medio infinito, y en el
  anillo de 21 m un +1.93 % con ψ = 30°, que es lo que da el modelo con la malla de 32 × 96 (media
  +1.90 %). Con la tolerancia del 2 % de D3 frente a Salençon, ψ = 30° habría quedado al borde
  (la media pasaba por 0.1 %; el peor nudo, ya con la malla del caso, se va al 2.35 %): fuera como
  fuera, una coincidencia o un fallo sin entender. La primera comprobación de «σz intermedia» de esta sesión estaba
  mal planteada (contaba como intermedia una σz igual a otra principal, que es lo que pasa en la
  arista); se rehízo por regiones de retorno.
- **Newton sin control diverge con ψ = 0° y mallas finas**: en el anillo de 21 m con 16 × 48
  divisiones, en el último escalón (cuando la zona plástica crece de 272 a 555 puntos) el residuo
  sube a 2.6 y un iterado intermedio lleva un punto al vértice, que con ψ = 0° no tiene solución.
  Se añadió la partición automática del incremento de de Souza Neto et al. (2008), §5.4.3: el
  incremento que falla se parte en dos y se reintenta desde el último estado convergido; el
  resultado dice cuántas particiones hubo. La primera versión contaba solo las particiones
  sucesivas, como el texto de §5.4.3, y no terminaba nunca cuando el fallo va ligado a un nivel de
  carga (cada mitad convergida reinicia la cuenta y el último trozo se parte una y otra vez): una
  ejecución pasó de una hora. Ahora `max_cuts` cuenta las de toda la fase.
- **El resultado del Mohr-Coulomb depende del número de escalones**: en la malla gruesa del anillo
  con ψ = 0°, 1, 2 y 4 escalones dan lo mismo a 1e-15, pero 8 y 32 se apartan un 0.31 % y un
  0.17 % en ur(a). Un punto que ya está en el plano y acaba el incremento en la arista recibe una
  proyección de Euler implícito que solo es exacta dentro de una región. El número de escalones
  se fija, como la malla, con un estudio. Lo descubrió un test que comparaba la partición con 16
  escalones iguales y pasaba por coincidencia (los dos terminan con el mismo incremento); se
  rehízo para comprobar lo que es de principio.
- **D8, la referencia de STR-02**: el propietario decide comparar ur(a) con la solución exacta del
  modelo (Salençon más la zona de arista), con Salençon como dato informativo y las tolerancias de
  D3 sin cambiar. Escrita en `comprobaciones/soluciones_cerradas.py` (`salencon_edge_infinite`,
  `salencon_edge_finite`), con la consistencia comprobada: los dos multiplicadores plásticos salen
  ≥ 0 en toda la zona plástica, y tienden a cero justo en R0 y en r_e. Los valores del caso 002 se
  cambiaron antes del estudio de convergencia (commit d9adb26).
- **Tarea T8, Mohr-Coulomb**: contra la solución con arista el error baja con cada malla (ψ = 0°:
  70.7 % → 11.0 % → 1.13 %; ψ = 30°: 143.8 % → 52.8 % → 9.45 % → 1.84 % → 0.34 %). Dos pegas del
  propio test, corregidas: σz se comparaba con la componente polar σθ y no con la principal (con
  discretización τrθ no es exactamente cero), y la frontera entre arista y plano, como R0, la
  resuelve la malla dentro de un elemento.
- **Newton no converge con ψ = 0° en la malla de 16 × 48 del anillo**, y solo en el último
  escalón: al final de la carga el hueco queda libre, un iterado que se pase pone la pared en
  tracción, y con ψ = 0° el retorno a la arista conserva la presión media, que puede quedar por
  encima de la del vértice (c·cot φ): no hay estado admisible. Los escalones anteriores conservan
  presión en el hueco y convergen. Con particiones, los últimos trozos ya no divergen, pero el
  residuo oscila entre 1e-3 y 2e-2 (puntos que cambian de región en cada iteración). Usar la
  tangente del escalón anterior en la primera corrección no lo arregla. Es un límite de robustez
  de Newton sin búsqueda lineal, que las fuentes no traen.
- **Tarea T9, caso 002 (Salençon con la zona de arista, 100 m)**: frente a la solución exacta del
  modelo, el error máximo en ur(a) baja 58.4 % → 9.36 % → 1.10 % (ψ = 0°) y 141 % → 39.9 % → 6.93 %
  → 1.47 % (ψ = 30°) con la familia anidada de mallas. Cada variante fija la primera que cumple el
  2 % de D3: ψ = 0° con 8 × 32 y ψ = 30° con 16 × 64. Con ψ = 0° la de 16 × 64 no converge (el
  límite de robustez de Newton de la T8), así que no hay una malla común a las dos variantes.
  El número de escalones mueve el error poco (ψ = 30°, 16 × 64: 1.47 %, 1.44 % y 1.38 % con 5, 10
  y 20; ψ = 0°, 8 × 32: 1.10 % y 1.20 % con 5 y 10, y con 20 no converge); se fijan 5. R0 sale
  dentro de un elemento (1.7284 m frente a 1.7350 m), y las regiones del retorno son las de la
  solución: arista dentro de r_e y plano fuera.
- **Tarea T10, la interfaz común**: la frontera del ADR-0001 queda en una llamada por iteración que
  devuelve también la rigidez tangente de cada punto (12 × 12 en un patrón fijo), para que el
  ensamblaje no se quede en Python. Dos pegas de los propios tests: la primera comprobación de la
  rigidez comparaba la referencia consigo misma (una rigidez traspuesta pasaba) y ahora se compara
  con Bᵀ D B construida aparte, con tangentes no simétricas; y el modelo mixto del test apenas
  plastificaba (el único punto plástico de la malla gruesa caía en un elemento elástico).
- **Tarea T11, la variante NumPy**: coincide con la referencia a 1e-15 en punto material y a 1e-13
  en malla. Para empatar las regiones hay que reproducir también la ordenación estable de los
  valores principales (los empates conservan el orden hi, lo, zz) y devolver la tensión de prueba
  tal cual en los puntos elásticos. Una mutación sobrevivió a la primera versión del test (la
  tolerancia del retorno a 1e-6): la nube aleatoria no tenía estados cerca de la superficie, y se
  añadieron.
- **Tarea T12, la variante Rust**: compiló a la primera con pyo3 0.30 y numpy 0.30, y coincide con
  la referencia a 1e-15 en punto material y a 1e-14 en malla (**criterio 1 del ADR-0001
  cumplido**), mejor que NumPy porque sigue el mismo orden de operaciones. `maturin develop` sin
  más reinstalaría las dependencias del paquete en el `.venv` (también `ogr-core` desde git);
  con `--skip-install` solo deja el módulo en el árbol, que es donde lo buscan los tests. Como un
  módulo compilado viejo se compararía en lugar del código actual, un test exige que no sea más
  viejo que `rust/src`. La crate `ndarray` aprobada en D6 no hizo falta declararla: llega con
  `numpy`, en la versión que este exige.
- **Tarea T13, la medida (criterio 5 del ADR-0001)**: con 100 000 puntos y la proporción de
  regiones fijada, NumPy / Rust = **9.5 (control 8.6)** en la integración constitutiva, por debajo
  del ×10. Pero la medida no decide: en otra ejecución, en el mismo proceso, el mismo código dio
  10.4–12.3, y las rondas de NumPy difieren entre sí hasta un 12.6 %; la máquina deriva entre
  ejecuciones, como avisa el método de la suite, y el resultado está justo en el umbral.
  **Omisión mía**: el plan pedía revisar las variantes antes de medir, y no revisé la de Rust.
  Su envoltura reserva memoria por punto en el bucle caliente (`materials.row(p).to_vec()`, y tres
  vectores más por punto en `update`), y por eso pasa de 0.29 µs/punto con 2000 puntos a
  0.52 µs/punto con 100 000. Quitar solo la de `integrate`, en una copia fuera del repositorio,
  da los mismos resultados bit a bit y 31–32 ms frente a 37–41 ms del código subido (razón
  13.4–14.6 en ese proceso). No se ha aplicado: optimizar una variante después de ver que no
  llega al umbral sesgaría la medida; queda para decisión del propietario, junto con la revisión
  equivalente de NumPy. En la llamada por iteración sobre la malla del caso 002, Rust es unas 200
  veces más rápido que la referencia y unas 10 que NumPy; la factorización (75–94 ms) ya pesa
  más que la llamada de Rust (8 ms).
- **La primera medida de la T13 no es válida: el equipo estaba cargado** (lo advirtió el
  propietario). Al comprobarlo, Chrome usaba unos tres núcleos, otros programas uno más, la CPU
  total iba del 65 % al 99 % y quedaban 2 GB libres de 16; un bucle de prueba solo tenía su núcleo
  el 93 % del tiempo. Eso explica el 9.5 de una ejecución y el 10.4–12.3 de otra con el mismo
  código, y las rondas de NumPy que diferían un 12.6 %. Desde ahora `poc/benchmark.py` registra la
  carga de los demás programas (antes y después de cada bloque, del sistema operativo) y la
  proporción CPU/reloj de cada medida (por debajo de 1, el sistema le quitó el núcleo; por encima,
  la librería usó más hilos), dice si la medida es válida y, sin `--force`, no mide con el equipo
  cargado. El resultado anterior queda en `poc/resultados/` marcado como no válido.
- **La medida repetida (T13), con Chrome cerrado**: lo que no se puede cerrar (TextInputHost, la
  aplicación de Claude, VS Code y ráfagas de cinco procesos `pythonw` a la vez) carga el equipo un
  19–29 %, así que ninguna medida es válida por la regla del 10 %. Dentro del proceso, una salió
  limpia (proporción CPU/reloj 0.96–0.99, rondas a 2–4 %): **NumPy / Rust = 9.6, control 9.6**; la
  otra tuvo la primera ronda de Rust interrumpida (0.93): 8.6, y 10.9 en el control limpio. El
  criterio 5 queda **sin decidir**, entre 9.5 y 11. Dos fallos del propio benchmark, corregidos:
  en Windows el reloj de CPU del proceso avanza a saltos de ~15.6 ms, y en bloques cortos la
  proporción salía 0.78 o 1.22 sin que nada pasara (ahora cada medida dura al menos 1 s); y dos
  ejecuciones del mismo día escribían el mismo archivo (la del 9.6 se perdió; ahora el nombre
  lleva la hora).
- **Revisión de las dos variantes antes de volver a medir (T13)**, por indicación del propietario
  y con la medida de partida ya anotada. NumPy: el 68 % de su integración era la tangente, que
  construía matrices P de 3 × 3 por punto para cada región, las elegía con `np.where` anidados y
  multiplicaba matrices por lotes; ahora calcula solo las entradas que hacen falta, aprovechando
  que Dᵉ es isótropa, que P es la identidad menos uno o dos productos exteriores y que Cp es
  diagonal por bloques (lo mismo que ya hacía Rust). Rust: sin reservas de memoria por punto. Las
  dos siguen idénticas a la referencia. **A/B en el mismo proceso**, con las versiones anteriores
  cargadas a la vez: cada variante gana ×1.3–1.4 y la razón NumPy / Rust no cambia (9.5–9.9 antes,
  9.3–9.9 después); revisar solo Rust la habría llevado a 12.5–13.5, que habría sido una
  comparación sesgada. Medida oficial: **10.2 (control 9.2)** en la integración constitutiva y
  unas 16 veces en la llamada por iteración sobre la malla del caso 002, con la proporción
  CPU/reloj a 0.97–1.00 y la suite de otra sesión cargando el equipo un 32–34 % de forma
  constante (lo que la regla del 10 % marca como no válida). El criterio 5 queda en **≈ ×9.6**,
  justo por debajo del umbral. Durante la medida apareció, además, una suite de tests lanzada con
  el Python del sistema (no de este proyecto); no se tocó.
- **Tarea T14, las ruedas**: verdes en las tres plataformas y con Python 3.11, 3.12 y 3.13, que en
  local no se podían probar (solo hay 3.14); antes de subir se revisaron las f-strings que solo
  admite Python ≥ 3.12 (no había ninguna). La primera ejecución falló en macOS en un único test:
  el benchmark no sabía leer allí la carga del equipo (ni hay API de Windows ni `/proc/stat`) y el
  test daba por hecho que siempre se puede; se añadió la lectura con `top` y `vm_stat`. Todo lo
  demás, los casos de validación incluidos, pasó a la primera. Un trabajo de macOS se canceló sin
  llegar a ejecutarse (no le tocó máquina). La rueda solo lleva el paquete
  `ogr_fem2d` con su módulo compilado (sin `tests/` ni `poc/`: la variante NumPy no se
  distribuye, D4). Como el runner exige que `ogr_fem2d` se resuelva dentro del árbol, la CI
  instala la rueda, la comprueba desde fuera del árbol y copia su módulo compilado al árbol para
  ejecutar la suite sobre ese binario. Ejecución: https://github.com/samuelsl27/OGR-FEM2D/actions/runs/40568629109.
- **Tarea T15, el congelado**: PyInstaller 6.22.3 congela el programa de los dos casos sin recetas
  propias, a la primera en las tres plataformas; el ejecutable los resuelve desde fuera del árbol
  y sin Python a mano, con el motor compilado que lleva dentro (la comprobación lo exige: un motor
  encontrado en otra parte no valdría). El único aviso, que no encuentra `scipy.special._cdflib`,
  es de la receta de PyInstaller para SciPy y no afecta. La carpeta pesa 83 MB en macOS, 119 MB
  en Windows y 228 MB en Linux, casi todo NumPy y SciPy. Con esto el **criterio 3 del ADR-0001
  queda cumplido** (https://github.com/samuelsl27/OGR-FEM2D/actions/runs/40570492239).
- **Tarea T17, la decisión sobre el ADR-0001**: criterios 1 a 4 cumplidos, el 5 en ≈ ×9.6 (×16 en
  la llamada por iteración). El propietario, con las medidas delante: «9,6 veces para mí es más que suficiente, es prácticamente 10 y justifica el uso de Rust». El ADR-0001 pasa
  a **aceptada**: el motor se escribe en Rust, con la referencia en Python como oráculo.
