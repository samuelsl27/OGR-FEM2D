# OGR FEM2D v0.0.2 (cerrada el 2026-11-02)

**Fase 1, primera parte: el motor elástico general** (spec 002, tareas T0–T15).

## Resultado

- **El motor es general en elástico**: triángulos de 3 y de 6 nudos, deformación plana y
  axisimetría (anillo entero, D2; u_r = 0 en el eje, D1 bis), cargas nodales, puntuales,
  repartidas y peso propio como fuerzas consistentes, tensión inicial constante y gravitatoria por
  estratos (preproceso, D3 y su enmienda), fases con elementos que se desactivan, restricciones y
  desplazamientos impuestos en totales, y reacciones por nudo. Entrada validada antes de calcular
  (`docs/motor/entrada.md`). Mohr-Coulomb, solo con T6 en deformación plana (D6).
- **Validación**: caso 003 (cavidad esférica, STR-09) con T6, σt 0.341 % y ur(a) 0.130 % (0.5 %);
  caso 004 (carga en faja, STR-04) con T6, σ1 0.0012 q y σ3 0.0054 q (0.01 q), en un dominio de
  200 × 200 m porque el de la ficha no basta. Identidades de la esfera finita y del semiespacio
  truncado (solo discretización). Los casos 001 y 002 dan **exactamente** lo que daban.
- **Rust** con todo lo anterior, idéntico a la referencia a ≤ 2·10⁻¹⁶; ruedas y ejecutable
  congelado con los cuatro casos en Windows, macOS ARM y Linux.
- **Decisiones por el camino**: enmienda de D3 (en axisimetría K = Kz, σr = σθ y τrz = 0); el
  elemento que vuelve a activarse se rechaza hasta que una spec lo defina; la tabla de validación
  del caso 003 se alinea con D4 (T15).
- 185 tests, en verde en local y en la CI (Windows, macOS ARM y Linux; Python 3.11 a 3.13).

## Lo que se encontró

- **Tarea T0** (2026-10-27): el propietario aprueba D1–D7 tal como se propusieron.
- **Tarea T1, las fuentes** (`spec/completed/002-motor-elastico/plan.md`, «Formulación»):
  - la solución de Michell para la carga en faja (Timoshenko y Goodier 1951, §34) coincide a
    2·10⁻¹⁶ MPa con la superposición numérica de la fuerza puntual de Flamant (§33): las dos
    fuentes se comprueban una contra otra;
  - en la cavidad esférica, el contorno fijo a 21 m solo aparta la solución exacta del modelo un
    0.022 % en ur(a) (el efecto va con 1/b³), así que STR-09 no necesita dos geometrías;
  - en STR-04 no hay desplazamiento de referencia: el de Flamant lleva log r y una constante que
    depende del punto que se toma como fijo (§33, ecs. g–72); solo se comparan tensiones;
  - la regla cuadrática del T6 pone puntos de integración sobre el eje en axisimetría (D1);
  - la (5.13) y el §5.2.6 de Zienkiewicz y Taylor (2000) trabajan con el anillo entero: confirman D2;
  - la carga puntual dentro de un elemento no está impresa en la fuente; se deriva del trabajo
    virtual de la (2.10): fᵢ = Nᵢ(x_p)·P;
  - la ley K = a + b·zᶜ de la tensión gravitatoria del análisis inicial no tiene fuente (D3);
  - **anomalía en D3 (error propio de la spec)**: en axisimetría el equilibrio radial lleva
    (σr − σθ)/r (Timoshenko y Goodier 1951, §116, ec. 177, pág. 343). Un campo gravitatorio con
    K ≠ Kz, o uno constante con σr ≠ σθ o con τrz ≠ 0, **no está en equilibrio**, y el motor lo
    convertiría en una carga que nadie ha puesto. D3 proponía K y Kz por separado sin decir esto.
    **Enmienda de D3** (decidida por el propietario el 2026-10-27): en axisimetría el preproceso
    exige K = Kz en el campo gravitatorio y, en el constante, σr = σθ y τrz = 0; si no, un error
    que lo explica. En deformación plana, K y Kz siguen separados.
  - con T3 en axisimetría, la regla del centroide no integra exactos los términos de grado 2 de la
    tensión inicial y del peso propio: la identidad gravitatoria será exacta en deformación plana y
    en axisimetría con T6, y con T3 axisimétrico se espera un error que baja con h² (se comprobará
    en la T8).
- **Tarea T2, la entrada del motor** (`ogr_fem2d/engine/model.py`, `docs/motor/entrada.md`): el
  esquema discreto y 27 reglas de validación, que informan todas a la vez con su sitio. Al probar
  los dientes, tres mutaciones sobrevivían (un elemento de área nula, que la tabla solo probaba
  invertido; un nudo con x < 0 en deformación plana; ψ > φ): se añadió el test que las caza.
- **Tarea T3, las reglas de integración** (`ogr_fem2d/engine/reference/quadrature.py`): la tabla 9.2
  de Zienkiewicz y Taylor (2000) **trunca** sus valores a diez decimales, no los redondea (α₂ =
  0.79742698535… sale como 0.7974269853), y sus pesos suman 0.9999999996. La regla quíntica se
  escribe en forma cerrada, que la fuente no imprime, y se comprueba contra cada dígito de la tabla
  y contra la integral exacta de los monomios hasta grado 5 (ec. 8.38) a 1e-15. La regla cuadrática
  del T6 sale ahora de este módulo, con los mismos puntos y en el mismo orden que en la spec 001.
- **Tarea T4, el T3 y el T6 generalizado** (`reference/triangle.py`, `element_t3.py`): el triángulo
  isoparamétrico es uno solo, con las funciones de forma y la regla como parámetros. Los casos 001
  y 002 dan los mismos números **bit a bit** que antes, en la referencia y en Rust. Al probar los
  dientes, la rigidez por punto con el ancho fijo del T6 no la cazaba ningún test, porque en
  elasticidad no se ensambla: se añadió la comprobación de que las dos rutas dan la misma matriz.
- **Tarea T5, la axisimetría** (Zienkiewicz y Taylor 2000, §5.2): el T3 con el centroide, que es
  la ec. (5.14) de la fuente, tiene en el elemento aislado **un segundo modo de energía nula**,
  espurio, porque B es de 4 × 6 en un solo punto. El test esperaba uno solo, como en el T6 con
  siete puntos. Comprobado que la malla ensamblada no tiene ningún mecanismo, con y sin el eje,
  y que la parcela y el cilindro traccionado salen exactos con los dos elementos. Los casos 001 y
  002 siguen dando los mismos números bit a bit.
- **Tarea T6, restricciones, impuestos y reacciones** (`ogr_fem2d/engine/analysis.py`). Dos hallazgos
  en el criterio de las fases, los dos por el redondeo:
  - **una fase con la misma carga total que la anterior no daba carga cero**, sino un resto de
    redondeo de 1e-16 de las fuerzas; dividido por él, el residuo relativo era ruido y Newton no
    convergía. Ahora una fase cuyo desequilibrio es menor que 1e-12 veces la mayor fuerza en juego
    no tiene carga y no se resuelve (`solver.NO_LOAD`); el resultado lo dice (`solved`);
  - **una carga pequeña frente a las fuerzas presentes no podía converger**: el residuo no baja
    del redondeo de esas fuerzas, y relativo a una carga de 1e-9 de ellas ese suelo es 1e-7,
    por encima de cualquier tolerancia estricta. Es el caso de una sobrecarga pequeña sobre un
    terreno con grandes tensiones gravitatorias. Ahora una iteración con el residuo por debajo de
    1e-12 veces la mayor fuerza en juego también converge. Donde la tolerancia se alcanza, ese
    suelo queda muy por debajo y no cambia nada: los casos 001 y 002 dan los mismos números bit
    a bit. La tolerancia por defecto del programa sigue siendo cosa de la fase 2 (spec 007).
- **Tarea T7, las cargas** (`reference/loads.py`):
  - con **cinco** puntos de Gauss, una carga en componentes globales sobre un lado curvo del T6
    tenía un error de 1.7·10⁻⁶ en un lado de 90° de circunferencia (|dx/ds| no es un
    polinomio); con **diez**, 2·10⁻¹¹, y redondeo a partir de 22.5°. Se usan diez;
  - la tabla 9.1 de Zienkiewicz y Taylor (2000) **redondea** a 15 decimales (la 9.2 truncaba):
    cada valor es el exacto, calculado con 40 cifras, redondeado. Los de NumPy se apartan
    2·10⁻¹⁶ y no sirven para comprobar dígito a dígito;
  - la carga puntual dentro de un elemento no está impresa en la fuente: se deriva del trabajo
    virtual de la ec. (2.10), y en axisimetría una fuerza radial puntual sobre el eje se rechaza
    (D1 bis).
- **Tarea T8, la tensión inicial** (`ogr_fem2d/engine/initial_stress.py`): el campo gravitatorio
  con estratos horizontales está en equilibrio exacto con el peso propio en deformación plana
  (T3 y T6) y en axisimetría con T6: la fase de gravedad sale con un desequilibrio de redondeo y
  no se resuelve. Con T3 en axisimetría no: la regla del centroide no integra exactos los
  términos de grado 2, y el desplazamiento baja con la malla con razones de 2.7 a 3.9 por cada
  mitad de h, un orden de 1.4 a 1.9. **En la T1 escribí que bajaría con h²: era una estimación
  sin calcular, y no se cumple.** El test pide solo que baje en cada refinamiento.
- **Tarea T9, las fases y la excavación**: excavar desactivando elementos da lo mismo, a 1e-12,
  que la malla sin ellos con el hueco abierto, lo que hacía la spec 001; la carga de la
  excavación sale sola del desequilibrio de las tensiones que quedan (Z&T ec. 2.13b). **Decisión
  de diseño**: un elemento que vuelve a activarse (construcción, relleno) se rechaza hasta que
  una spec defina su estado al volver; no se adivina.
- **Tarea T10, las mallas de prueba** (`mesh_structured.py`; T3 en `mesh_radial.py`): un nudo
  intermedio fuera del centro de su lado recto no lo cazaba ningún test, porque el área y un
  campo lineal siguen saliendo exactos; se añadió la comprobación del punto medio.
- **Tarea T11, el caso 003 (cavidad esférica, STR-09)**: con T6 y la regla de 7 puntos, la malla
  4 × 16 ya cumple el 0.5 % (σt 0.341 %, u_R 0.130 %); el error baja ×4 en σt y ×6–8 en u_R con
  cada refinamiento. **El T3, que es el elemento de la ficha, necesita 32 × 128** (16 384
  elementos) para el mismo 0.5 %: converge con orden 1 en tensiones. El caso queda con T6 (regla
  9). Las comprobaciones de la spec 001 y de la 002 tenían el mismo nombre de módulo y la primera
  que se cargaba ocupaba el nombre: `tests/_sphere.py` carga la suya por la ruta.
- **Tarea T12, el caso 004 (carga en faja, STR-04)**: **el dominio de la ficha, 50 × 25 m, no
  basta.** Con el contorno apoyado a 25 m del eje, σ3 se queda a 0.035 q de Michell con cualquier
  malla, más de tres veces la tolerancia (0.01 q). El efecto del contorno baja como 1/L (las
  tensiones de Flamant decaen como 1/r): 0.018 q a 50 m, 0.009 q a 100 m, 0.0045 q a 200 m. El
  caso se fija con W = D = 200 m, T6 y h0 = 0.125 m (σ1 0.0012 q, σ3 0.0054 q). La identidad del
  semiespacio truncado (las tracciones exactas de Michell en el contorno) separa la
  discretización del dominio: el T6 baja ×4 por refinamiento y el T3 ×2, sin cumplir en σ3 ni
  con 37 088 elementos. El manual del programa de referencia publica un 0.6 % de error en σ1 con
  el dominio de la ficha y no da el de σ3, que es donde está el efecto del contorno; ese 0.6 % es
  el resultado de otro programa y no un valor esperado.
- **Tarea T13, Rust con T3 y axisimetría**: con el mismo orden de operaciones que la referencia,
  la identidad es exacta en deformación plana y de 2·10⁻¹⁶ en axisimetría, donde la `sum` de
  Python (que compensa el redondeo desde la 3.12) y el bucle de Rust difieren en el último bit.
  En los casos 003 y 004 los desplazamientos salen idénticos bit a bit. Dos cosas que conviene
  saber: **en elástico la rigidez que calcula Rust no llega al resultado** (la primera corrección
  usa la K elástica que monta Python y la fase converge con ella), así que solo la vigilan los
  tests de los puntos; y **Rust apenas acelera el elástico** (caso 004: 9.4 s con la referencia,
  6.3 s con Rust), porque el tiempo se va en Python preparando los puntos y la K. Un pánico de
  Rust (índice fuera de rango) no es una excepción normal en Python: tumba el runner de la suite,
  que sale con código 1 y el traceback, sin informe de los demás tests.
- **Tarea T14, ruedas y congelado**: el CI no necesitó cambios, porque ya corría la suite
  entera sobre cada rueda; el programa congelado resuelve los cuatro casos en las tres
  plataformas, con el mismo código de los tests para construir y comparar el 003 y el 004.
  **Un test de la spec 001 es intermitente en el CI**: `test_the_cpu_share_sees_a_core_taken_away`
  pide que un `time.sleep(0.02)` pase menos del 20 % del tiempo en la CPU, y en los ejecutores
  compartidos a veces no se cumple (Linux con Python 3.11 aquí, Windows en la T8). Repetido el
  job, pasa. **Causa en Windows, medida**: el tiempo de CPU de un proceso avanza a saltos de
  15.6 ms, y el bloque medido eran tres sueños de 20 ms, unos 60 ms; un solo salto que cae dentro
  da 0.26. Es el mismo salto que la spec 001 ya encontró en el propio benchmark (por eso cada
  medida dura allí al menos 1 s), pero el test se quedó con bloques cortos. **En Linux, hipótesis
  sin confirmar**: allí el reloj es fino, y lo que cuenta son los
  hilos del álgebra lineal que arrancaron tests anteriores (el benchmark limita NumPy a un hilo
  solo si se importa antes que NumPy, y en la suite ya está importado). **Arreglo** (con el OK del
  propietario): bloques de al menos medio segundo (un salto pesa 0.03), y los dos bucles, el
  ocupado y el dormido, medidos en un intérprete nuevo que importa primero el benchmark, como
  se ejecuta él. Se añadió el tope de un núcleo al bucle ocupado (≤ 1.1): una mutación que
  dividía la CPU de todo el bloque por el tiempo de la última llamada sobrevivía; ahora las
  cuatro mutaciones de la medida de la cuota se cazan.
- **Tarea T15, el cierre**, repasando cada criterio de finalización:
  - de la tabla «Formulación», solo faltaba citar en el código la ec. (2.14) de Zienkiewicz y
    Taylor (fuerzas concentradas en los nudos, pág. 25): vuelta a leer en la fuente y citada en
    `analysis.stage_load`;
  - los casos 001 y 002 dan, en la referencia y en Rust, **exactamente** los mismos números que
    con el código anterior a la spec 002;
  - **anomalía, error propio de la spec**: la tabla «Validación numérica» dice que en el caso 003
    se comparan σR, σt y ur «a lo largo de un radio, R de 1 a 5 m», y que «basta una geometría».
    D4 fijó la tolerancia en σt(a) y ur(a), y eso es lo que compara el caso. A lo largo del radio
    no basta: el error de la malla se queda por debajo del 0.36 % hasta R = 5 m, pero la esfera
    exterior fija a 21 m se aparta del medio infinito como R³, del 0.022 % en R = a al 0.5 % hacia
    R = 3.6 m y al 1.3 % en R = 4.9 m (ur contra Lamé, 1.53 % en R ≤ 5 m). En el caso 004, «z de 0 a
    5 m» no cambia nada: la primera columna no tiene puntos por encima de z = 0.25 m que muevan el
    resultado (σ3 0.0053 q en los dos tramos);
  - las fichas STR-01 y STR-02 tenían el «Seguimiento» vacío: la spec 001 no lo pedía. Rellenado
    después del cierre, a petición del propietario, con lo que dejó la spec 001 (modelo, resultados,
    el contorno a 100 m y la zona de arista de D8);
  - **decisión del propietario**: la tabla se alinea con D4 (σt y ur junto a la cavidad; z de
    0.25 a 5 m en el 004), con la nota de que a lo largo del radio haría falta un contorno más
    lejano y otro caso.
