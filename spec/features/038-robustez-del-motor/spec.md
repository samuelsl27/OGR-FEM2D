# Spec 038 — Robustez del motor

> **Abierta por la propietaria el 2026-12-17** («Sí, abre la 038») **y D1–D20 aprobadas el mismo día** («Apruebo
> D1–D20»): `main` para lo de `rust/` (D18) y `cargo-mutants` instalado (D12). Es la primera de las specs
> nuevas del plan de cierre (`spec/plan-de-cierre.md`, §1). Recoge 14 entradas de `spec/pendientes.md`:
> [002-06](../../pendientes.md#p-002-06), [007-08](../../pendientes.md#p-007-08),
> [011-09](../../pendientes.md#p-011-09), [011-12](../../pendientes.md#p-011-12),
> [011-13](../../pendientes.md#p-011-13), [012-08](../../pendientes.md#p-012-08),
> [013-07](../../pendientes.md#p-013-07), [015-13](../../pendientes.md#p-015-13),
> [015-14](../../pendientes.md#p-015-14), [016-01](../../pendientes.md#p-016-01),
> [020-13](../../pendientes.md#p-020-13), [021-05](../../pendientes.md#p-021-05),
> [027-07](../../pendientes.md#p-027-07) e [INF-03](../../pendientes.md#p-inf-03).
>
> **Las decisiones (D1–D20)**, las de fondo primero:
> - **D2**: la vuelta al vértice de Mohr-Coulomb con ψ = 0, que hoy se rechaza, pasa a aceptarse como en Clausen
>   (2007): el punto se queda en el vértice.
> - **D3**: el vértice deja de tener rigidez nula en la matriz de iteración (Clausen 2007, cap. 8).
> - **D5**: la esquina abierta de una junta recibe el mismo trato. Esta es la única decisión sin fuente propia.
> - **D8**: el caso 054 vuelve a la c = 0 de su ficha.
> - **D15**: la regla de 3 × 3 para el Q8, como opción.
> - **D18**: dónde se hace lo de `rust/`, en `main` o en una rama corta.
>
> Versiones (D19): **v0.0.179** (parte A, el vértice y la esquina), **v0.0.180** (B, Rust sin pánicos),
> **v0.0.181** (C, el ensamblaje elástico y el Q8) y **v0.0.182** (D, las medidas, los casos y el cierre).
>
> **Ampliada en borrador el 2026-12-17** con lo que encontró la reproducción de los ejemplos del programa de
> referencia: D21–D30, sin aprobar (abajo). La spec se resuelve en una sesión aparte (decisión de la propietaria).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **Mohr-Coulomb rechaza el vértice con ψ = 0.** Lo rechazan la referencia
  (`engine/reference/mohr_coulomb.py`, «return to the apex with psi = 0 (or phi = 0): the flow rule…») y Rust
  (`rust/src/mohr_coulomb.rs`, `return_mohr_coulomb`, paso iv.e: `ReturnMappingError` si `sin ψ == 0`).
  - El punto que no se puede devolver hace fallar el incremento, que se parte. Cuando se agotan las
    particiones, la fase se para.
  - Con ψ > 0 el vértice se acepta, pero su tangente es nula: P = 0, dSN, observación 8.3. Muchos puntos en el
    vértice dejan la tangente global singular (`SingularTangentError`, spec 007, T2), y el incremento también se
    parte.
  - Esto pasa con c = 0 en una superficie libre, donde la tensión media de prueba es de tracción: el caso 037
    (hallazgo 2 de la v0.0.62), el terraplén del 054 (rodeado con c = 0.1 kPa, 020 D18) y STR-06 con
    desplazamiento impuesto (caso 031, hallazgo).
  - **La reproducción de los ejemplos del programa de referencia lo acaba de ver otra vez** (2026-12-17, EJ-UNS-01): las
    pruebas del SSR fallan en la capa superior de 0.5 m, en el vértice con dilatancia nula.
- **El vértice con viscosidad** (camino regularizado, spec 011, D16) también se rechaza. Ese no es de esta spec:
  espera su fuente ([011-01](../../pendientes.md#p-011-01), lista B del plan de cierre).
- **Drucker-Prager y Hoek-Brown** rechazan su vértice igual que Mohr-Coulomb: Drucker-Prager con ψ = 0 y
  Hoek-Brown con m_g = 0 (`test_drucker_prager_v0019.py`, `test_hoek_brown_v0019.py`).
- **La esquina de una junta** (`engine/reference/joint.py`, ley de Mohr-Coulomb de Lourenço 1996, ec. 4.33) es
  el punto σ = σ_t, |τ| = c − σ_t tan φ, y tiene tangente nula (`_ZERO`). Lo mismo le pasa a Barton-Bandis en
  tracción.
  - Con c = 0 y sin tracción, una junta que se abre se queda sin rigidez. El geosintético del 037, cogido entre
    dos juntas así, deja la tangente singular en el paso 5 (hallazgo 3 de la v0.0.62).
- **Rust** (`rust/src/`, 2112 líneas):
  - Los `unwrap` de `partial_cmp` en `returned_from` y `update` (`mohr_coulomb.rs`, líneas 679 y 732) entran en
    pánico con un NaN ([011-12](../../pendientes.md#p-011-12)).
  - PyO3 convierte el pánico en `PanicException`, que deriva de `BaseException`, así que ningún `except
    Exception` lo coge. Así se cae el runner ([002-06](../../pendientes.md#p-002-06)).
  - El rodeo de hoy está en `solve_stage`: trata como tangente singular una solución de `faer` que no es finita.
  - `Cargo.toml` sigue en 0.0.2 ([INF-03](../../pendientes.md#p-inf-03)), y ningún test lo ata a nada.
  - Las mutaciones de la 007 no se pasaron nunca a `rust/` ([007-08](../../pendientes.md#p-007-08)). El equipo
    tiene `cargo` 1.99.1, pero no `cargo-mutants`.
- **El ensamblaje de la rigidez elástica** se hace en Python también en la variante compilada
  ([027-07](../../pendientes.md#p-027-07)): en el caso 005 son 33 de los 47 s del perfil. `elastic_kept` lo evita
  solo mientras E y ν no cambian.
- **El Q8** se integra con 2 × 2, la regla reducida (spec 021, D3). Un elemento solo tiene así un modo de energía
  nula (Z&T Fig. 10.5, pág. 256), que desaparece al ensamblar dos o más. El 3 × 3 solo se usa para la masa del
  dinámico (028).
- **Lo que no consta medido**:
  - el coste de las 100 capas por punto (013, D11; [013-07](../../pendientes.md#p-013-07));
  - una red de miles de juntas (015, D13; [015-14](../../pendientes.md#p-015-14));
  - la memoria de un SSR fino en muchos procesos, que se cayó una vez en el 010
    ([011-13](../../pendientes.md#p-011-13));
  - las dos pruebas del 019 con H/40 que fallan, de más de 1 h cada una
    ([011-09](../../pendientes.md#p-011-09)).

### Las fuentes (ya en `Bibliografia/01_Plasticidad_y_elementos_finitos`)

- **de Souza Neto, Perić y Owen (2008)**, §8.2, pág. 300 (PDF 325):
  - la vuelta al vértice es (8.82)–(8.86): p = p_trial − K Δε_v^p, con el vértice en p = c cot φ;
  - «with ψ = 0 the return to apex does not make sense as the purely deviatoric flow vector … does not produce
    volumetric plastic flow; α → ∞»;
  - el α de (8.84), cos φ / sin ψ, solo entra a través del endurecimiento. **Con plasticidad perfecta** c no
    depende de ε̄^p, y (8.83) se queda en c cot φ − p_trial + K Δε_v^p = 0: se resuelve con cualquier ψ;
  - el paso 5 de la estrategia (pág. 301): «apply the return algorithm to the apex. The result obtained now is
    necessarily valid».
- **Clausen (2007)**, tesis (página = PDF − 14):
  - §5.1.3, pág. 47: la vuelta al vértice es el vértice, con D_ep = 0, y la región IV se elige por t₁ > 0 y
    t₂ > 0 (Tabla 5.1). No depende de ψ: las fronteras de las regiones salen de los vectores de flujo;
  - **cap. 8, págs. 93–96**: «if many stress points are located on apex points, the global stiffness matrix
    will become singular or at least ill-conditioned». El remedio es D_apex = D_Koiter / α (ecs. 8.5 y 8.8),
    con D_Koiter = D − D Δε^p (Δε^p)ᵀ D / ((Δε^p)ᵀ D Δε^p) y Δε^p el incremento plástico del punto;
  - en su ejemplo (Nγ, φ = ψ = 50°, c = 0, 508 elementos), α = 15 000 da la media más baja de iteraciones
    globales (7.83, frente a 9.83 con D_ep = 0). Advierte: «the optimum value seems to depend on the mesh density
    and the number of load steps» y «requires further work» (pág. 102);
  - §8.3: la corrección en las aristas no mejora la convergencia (8.11) y no se usa aquí.
- **Lourenço (1996)**, §4.2 (ya citado en `joint.py`): la esquina (4.33)–(4.34), con tangente nula. No trae
  ningún remedio.
- **Zienkiewicz y Taylor (2000)**: el modo de energía nula del Q8 con 2 × 2, Fig. 10.5, pág. 256, y Fig. 9.14,
  pág. 225 (13 incógnitas frente a 12 relaciones). Con 3 × 3, integración completa, no aparece.

### Decisiones

**Alcance**

- **D1. Las 14 entradas, en cinco grupos.**
  - **El vértice y la esquina**: 016-01, 012-08, 015-13 y 020-13 (D2–D8).
  - **Rust sin pánicos**: 002-06, 011-12, INF-03 y 007-08 (D9–D12).
  - **El coste**: 027-07, 013-07, 015-14 y 011-13 (D13, D14).
  - **El Q8**: 021-05 (D15).
  - **El diagnóstico**: 011-09 (D16).
  - No entran el SSR del 037 ([016-02](../../pendientes.md#p-016-02), spec 043) ni el vértice viscoso (011-01,
    espera fuente).

**El vértice y la esquina (parte A)**

- **D2. Mohr-Coulomb vuelve al vértice también con ψ = 0**, en la referencia y en Rust.
  - Es Clausen (2007, §5.1.3) y dSN (8.82)–(8.83) con plasticidad perfecta: σ = (c cot φ) I y
    Δε_v^p = (p_trial − c cot φ) / K.
  - Lo que dice dSN en la pág. 300 se dice con el resultado. En el vértice, el punto se deforma en volumen lo
    que haga falta, aunque ψ = 0: es el único punto admisible con esa tensión de prueba, y un material que no
    dilata no puede bajar su tensión media de tracción de otro modo.
  - **Regla 12**: el resultado dice cuántos puntos acabaron en el vértice con ψ = 0 en cada fase, como
    «puntos en el vértice sin dilatancia».
  - Con φ = 0 no hay vértice (el prisma de Tresca) y se sigue negando, como hoy: ese camino no debería llegar
    nunca al paso del vértice.
  - **Con el corte de tracción**, las regiones de Rankine siguen como hoy (Clausen §5.5). T1 comprueba qué hace
    c = 0 con σ_t = 0, que STR-06 tampoco pasaba (hallazgo del 031).
- **D3. La rigidez del vértice en la matriz de iteración: D_Koiter / α** (Clausen 2007, ecs. 8.5 y 8.8), con
  Δε^p = D⁻¹(σ_trial − σ) del propio punto y **α = 15 000**, su óptimo.
  - Vale para cualquier ψ. Solo cambia la tangente: la tensión y el residuo son los de siempre, así que la
    solución convergida es la misma y lo único que cambia es si converge y en cuántas iteraciones.
  - Si Δε^p es nulo (prueba justo en el vértice), D_ep = 0, como hoy.
  - α es una **constante del motor, no un ajuste**: su óptimo depende de la malla (Clausen), y no hay base para
    que el usuario lo elija. Se documenta en `docs/motor/convergencia.md`.
  - **Regla 7**: un test enseña que con α = ∞ (lo de hoy) un caso se para o necesita más iteraciones, y que con
    15 000 converge a la misma solución.
- **D4. Drucker-Prager y Hoek-Brown no cambian en esta spec.** Su vértice sin dilatancia es el mismo problema,
  pero ninguna entrada ni ningún caso lo pide hoy. Va a `pendientes.md` como entrada nueva.
  - *Alternativa*: extender D2 y D3 a los dos, con Clausen cap. 6 para Hoek-Brown. Hace la spec algo mayor.
- **D5. La esquina de una junta recibe la rigidez de D3**: D_Koiter / α con el salto plástico del punto, y la
  misma α, en la esquina de Mohr-Coulomb y en la de Barton-Bandis en tracción.
  - **Esta es la única decisión sin fuente propia**: Clausen lo da para el continuo y la esquina de Lourenço es el
    mismo punto singular en dos dimensiones. Se dice así en `docs/motor/juntas.md`.
  - Igual que en D3, solo cambia la matriz de iteración. Con un salto plástico nulo, la tangente sigue nula.
  - *Alternativa*: no tocar las juntas y anotarlo (el 037 seguiría con juntas elásticas).
- **D6. El aviso de 020-13** («c = 0 en una superficie libre») no se añade: con D2 y D3 deja de hacer falta. Si
  T1 enseña que sigue fallando, se para y se reporta (regla 6).
- **D7. STR-06 con desplazamiento impuesto** (015-13): un test nuevo con los ángulos que fallaban (h = 1 m:
  60°; h = 0.5 m: 45°, 50°, 60° y 90°) comprueba que llegan a la meseta, la del plano de Coulomb, ya exacta
  donde convergía.
  - **El caso 031 sigue por carga**, como la ficha y la decisión de la propietaria del 2026-12-08: cambiar el
    caso es cambiar el caso (regla 9).
- **D8. El caso 054 vuelve a c = 0**, la de la ficha.
  - Se quitan el rodeo de 0.1 kPa (020 D18, segunda vuelta) y su «por_que_c», con la malla (H/10) y las
    tolerancias de hoy.
  - Si no cumple, no se cambia nada para que cumpla: se para y se reporta.
  - *Alternativa*: dejar el 054 como está y medir c = 0 solo en un estudio.

**Rust sin pánicos (parte B)**

- **D9. Ningún dato hace entrar a Rust en pánico.**
  - Las comparaciones de `partial_cmp` pasan a `total_cmp`, y una deformación o tensión que no sea finita da el
    error de un punto que no se puede actualizar (`StateUpdateError` con su elemento y su punto), como la
    referencia.
  - Cada función que exporta `lib.rs` envuelve su cuerpo en `catch_unwind`. Un pánico que quede pasa a ser un
    `RuntimeError` de Python con su mensaje: el trabajo falla y el runner sigue.
  - El rodeo de `solve_stage` se queda: `faer` puede dar una solución no finita sin que haya un pánico.
- **D10. Test de rigidez elástica Rust–Python** (002-06): sale con D13. La rigidez elástica de Rust y la de la
  referencia, idénticas a 1e-12 en T3, T6, Q4 y Q8, en deformación plana y en axisimetría.
- **D11. La versión del crate** (INF-03):
  - `Cargo.toml` lleva **la versión del programa en la que cambió `rust/` por última vez** (0.0.179 en esta
    spec);
  - el módulo la expone (`_engine.__version__`, desde `CARGO_PKG_VERSION`);
  - un test ata las dos y comprueba que no pasa de la del programa. Así se detecta un `.pyd` viejo sin tener que
    recompilar en cada versión que solo cambia documentos;
  - y AGENTS.md dice que **un cambio en `rust/` sube la versión del crate**.
  - *Alternativa*: igual a la del programa siempre, recompilando en cada versión.
- **D12. Las mutaciones de `rust/`** (007-08), con **`cargo-mutants`** (MIT/Apache-2.0, con `cargo install`,
  fuera del `.venv`). **Hay que instalarlo: pide el OK de la propietaria.**
  - Se pasan a `mohr_coulomb.rs`, `drucker_prager.rs`, `hoek_brown.rs`, `elastic.rs`, `triangle.rs` y
    `sparse.rs`, con los tests de identidad con la referencia.
  - Cada mutante que sobreviva lleva un test que lo mata o una razón escrita de por qué es equivalente.
  - Es largo (cada mutante recompila), así que va con el equipo libre.
  - *Alternativa*: sin instalar nada, una lista corta de mutaciones a mano. Es lo que hizo la 007 en Python.

**El coste (parte C) y el Q8**

- **D13. La rigidez elástica, en Rust** (027-07): Σ Bᵀ D B w de cada elemento, con los `dndx`, `dndy` y pesos
  que ya recibe el módulo, y el mismo patrón disperso.
  - La identidad con la referencia es D10.
  - El caso 005 se mide antes y después y la cifra va al changelog; el objetivo es que deje de ser lo que más
    pesa.
  - `elastic_kept` sigue igual.
- **D14. Las tres medidas** (013-07, 015-14 y 011-13), con un script en `comprobaciones/`, el equipo libre y la
  cifra en el changelog:
  - las 100 capas de la 013 en el 025 y el 026;
  - una red de 1000 a 5000 juntas, mallado y cálculo;
  - el pico de memoria por proceso de un SSR fino (el 010 con su malla más fina), con `workers_for_memory`.
  - **Solo si una cifra lo pide**, se propone lo que haga falta: la rama de Rust o un pedido a OGR-Core. Eso no se
    hace aquí, va a `pendientes.md`.
- **D15. La regla de 3 × 3 para el Q8**, como opción de «Ajustes de la malla», donde ya se elige el elemento:
  «Integración de los Q8: reducida (2 × 2) o completa (3 × 3)».
  - **Por defecto, la reducida**. Cambiarlo cambiaría todos los casos con Q8 (regla 9).
  - Vale para la rigidez y para la ley en cada punto: 9 puntos con su estado.
  - **Identidad** (Z&T, Fig. 10.5): con 3 × 3, un Q8 solo tiene 3 valores propios nulos, los del sólido rígido;
    con 2 × 2, 4. Además, la prueba de la parcela con las dos reglas.
  - **Regla 7**: el test enseña que un Q8 solo, o una fila de ellos con una carga que excita el modo, cambia el
    desplazamiento.
  - **Regla 12**: la regla elegida, junto al resultado.
  - Q9, B-bar, orden superior y adaptativo, cerrados en el plan de cierre (§2.b).

**El diagnóstico**

- **D16. Las pruebas 1.35156 y 1.35938 del 019 con H/40** (011-09) se repiten con D2 y D3, en un worktree y con
  el equipo libre.
  - Si convergen, la causa era el vértice. Si no, se dice por qué se paran: el escalón, la región y el punto.
  - **El caso 019 no cambia** (regla 9). Lo que se encuentre va al changelog y a `docs/motor/convergencia.md`.

**La interfaz, el cierre y la forma**

- **D17. Lo que se ve**:
  - la nota de los puntos en el vértice sin dilatancia (D2), en el resumen de cada fase y en el informe;
  - la integración de los Q8 (D15), en «Ajustes de la malla», con su traducción (regla 2), y en la línea del
    elemento que ya sale con el resultado (spec 021, D15).
  - Nada más cambia en la interfaz.
- **D18. Dónde se hace lo de `rust/`.**
  - AGENTS.md pone los cambios en `rust/` como el caso típico de una rama `dev/…`, porque la suite de Windows no
    predice Linux ni macOS.
  - Pero las specs anteriores que tocaron `rust/` (002, 007, 008 y 011, la última en la v0.0.36) lo hicieron en
    `main`, y desde el 2026-12-16 basta con la suite local.
  - **Recomiendo `main`**, con la suite local en verde y el `.pyd` recompilado en cada parte que toque `rust/`.
  - *Alternativa*: rama `dev/038-motor` para A, B y C, fusionada con la CI de las tres plataformas en verde.
- **D19. Versiones**:
  - **v0.0.179**, parte A: D2, D3, D5 y D7, en la referencia y en Rust, con sus tests;
  - **v0.0.180**, parte B: D9, D11 y D12;
  - **v0.0.181**, parte C: D13 con D10, y D15;
  - **v0.0.182**, parte D: D8, D14, D16, la documentación y el cierre en `pendientes.md`.
  - Si D12 no se aprueba, la B va sin mutaciones.
- **D20. Lo que no se toca**: OGR-Core, OGR-GUI y Slip2D. Si D14 pide algo al núcleo, se redacta en
  `spec/pedidos/` y no se envía sin el OK de la propietaria.

## Ampliación propuesta con la reproducción (2026-12-17, sin aprobar)

> La reproducción a mano de los ejemplos del programa de referencia
> (`Referencias/Ejemplos/Reproduccion_RS2/00_NECESIDADES.md`, fuera del repositorio) manda a esta spec
> [REP-01](../../pendientes.md#p-rep-01) a [REP-09](../../pendientes.md#p-rep-09), y dos datos nuevos de 016-01.
> **D21–D30 son propuestas**: la sesión que resuelva la 038 las lleva al OK de la propietaria antes de
> programarlas. D1–D20 no cambian.

### Lo que la reproducción añade a lo de arriba

- **016-01 no es solo c = 0.** El peso no arranca con c′ = 1–2 kPa (SLP-46) ni con c = 3 kPa en el pie de un
  talud (EJ-UNS-01, el elemento del pie en (8, 28), al 48 % de la gravedad). Con la curva potencial, el
  vértice también falla con r = 0 (SLP-31), y en Hoek-Brown frágil con m_g = 0 la fase no termina (STR-03). Los
  modelos están en las carpetas `fem2d/` de SLP-24, SLP-31, SLP-46, SLP-68 y EJ-UNS-01. Sirven de prueba a T1
  (comparación, nunca validación).
- **El prototipo de T1** está en `comprobaciones/prototipo_vertice.py`: envuelve la referencia en memoria con D2
  y D3 y mide una prueba del SSR del 054. La primera corrida no llegó a calcular (faltaba la raíz del
  repositorio en `sys.path`, ya corregido): T1 empieza por correrlo.

### Decisiones propuestas

- **D21. REP-01: el SSR no se cae si un ensayo falla en el primer incremento.** En
  `engine/strength_reduction.py` (`trial`), `float(err.reached)` con `None`: una fase sin ningún incremento
  aceptado cuenta como 0 de la carga y el ensayo sale «no converge» con su motivo. Test con un ensayo que falla en
  el primer incremento.
- **D22. REP-02: el proceso de cálculo no se cae al rechazar un modelo.** FEM2D pasa en los `details` de sus
  errores diccionarios, nunca objetos `Problem` (`api/workspace.py`, `problems_of`). Que `_write_json` del
  núcleo no caiga con un objeto que no sabe escribir es de OGR-Core: se añade a
  `spec/pedidos/pedido-ogr-core-2026-12-17.md`, sin enviarlo sin el OK de la propietaria. Test de un trabajo
  rechazado con `Problem` en los detalles.
- **D23. REP-03: el mallador no falla por el ruido de redondeo de un corte.** Al cortar dos contornos
  (`model/cuts.py`), el punto de corte se casa con un vértice existente si está a menos de una tolerancia
  relativa al tamaño del modelo; y la semilla de cada región (`mesh/pslg.py`) se busca lejos de sus segmentos.
  Test con la geometría de EJ-EXC-01 (y = −5.6 contra la línea de fase x = 21.5).
- **D24. REP-04: validar dice lo mismo que el arranque del cálculo.** Las reglas que hoy solo mira el arranque
  (el peso saturado con flujo por elementos finitos, σ_t,r = 0 con c_r = 0, dos temperaturas en un nudo, K/Kz con
  la superficie real) pasan a una sola función de reglas que usan `model.problems`, la validación de la API y el
  arranque. Test que recorre cada rechazo del arranque y comprueba que la validación lo da antes.
- **D25. REP-05: el SSR dice si su rotura es local.** Cuando los ensayos que fallan se paran siempre en el mismo
  elemento o en la misma región pequeña, el resultado lo marca «rotura local, no mecanismo», con el sitio
  (regla 12). Un criterio de rotura por mecanismo (el desplazamiento que crece sin límite en una región que
  corta el talud) necesita fuente: Griffiths y Lane (1999), ya usada en la 009, **por leer en T0**. Si la
  fuente no da un criterio, solo la marca y el sitio.
- **D26. REP-06: la junta XFEM que desliza en una onda armónica** (XFM-15: c = 5 kPa, o ks = 10⁷ con c =
  10 kPa) se diagnostica antes de proponer nada: si es la esquina de D5, ya queda; si no, se reporta (regla 6).
- **D27. REP-07: un modelo elástico con un material muy blando converge.** Con E = 1e-5 frente a 2e5 (STR-16), el
  residuo se queda en 1.2e-7 con la tolerancia de 1e-7. Propuesta: en una fase lineal (todo elástico y sin no
  linealidad geométrica) basta un paso directo, y la tolerancia no se aplica. *Alternativa*: la tolerancia
  relativa a la mayor rigidez. La regla 7, con STR-16.
- **D28. REP-08: el SSR de una fase que cambia materiales lo avisa.** Si la fase del SSR cambia materiales o
  resistencias respecto de la anterior, el resultado lo dice: el factor mide también ese cambio (EJ-UNS-01: 1.125
  frente a 2.49 con el mismo agua). *Alternativa*: hacer el SSR sobre el estado ya equilibrado de esa fase.
- **D29. REP-09: «solo esta fase» se guarda como lo que es.** Con una sola fase, la asignación «solo esta fase»
  se guarda hoy como global y las fases nuevas la copian (EJ-UNS-01: F = 7.67 sin aviso). Se guarda la intención
  por fase, y añadir fases no copia una asignación de una sola. La reproducción la mandaba a la 042; va aquí
  porque da un resultado equivocado sin avisar.
- **D30. Hoek-Brown frágil con m_g = 0** (STR-03) se mira en T1: si es el vértice sin dilatancia, va con D4 (fuera,
  a su entrada); si es otra cosa, se reporta.
- **Versión**: una parte E (después de la D), o repartir D21–D24 y D29 en una parte previa, porque son pequeñas y
  urgentes. Lo decide la sesión que la abra, con la propietaria.

## Contexto y objetivo

El motor se para donde no debería. Un suelo sin cohesión en una superficie libre, un geosintético entre juntas que
se abren o una roca con desplazamiento impuesto acaban en el vértice del cono de Mohr-Coulomb o en la esquina de
una junta. Allí la ley se niega (ψ = 0) o no da rigidez, y el cálculo se corta. Hoy esto se rodea en los casos
(c = 0.1 kPa, STR-06 por carga) y deja sin medir el 037 y los ejemplos de lluvia de la reproducción del programa de referencia.
Además:
- un dato raro tumba el proceso en Rust en lugar de dar un error;
- el ensamblaje elástico, en Python, es lo que más pesa en los casos grandes;
- el Q8 no tiene la integración completa, que STR-13 y STR-29 podrían pedir por su modo de energía nula;
- y hay cuatro costes y un fallo que nunca se midieron.

## Usuarios / actores

El ingeniero que calcula taludes, terraplenes y excavaciones con suelos granulares; el agente vía MCP, que
recibe el error en lugar de un proceso caído; quien mantiene el motor.

## Historias de usuario

- H1: Como ingeniero quiero calcular un relleno con c′ = 0 sin inventarle una cohesión, para que el factor de
  seguridad sea el de mi material.
- H2: Como ingeniero quiero que un geosintético con juntas sin tracción no pare el cálculo cuando se abren.
- H3: Como agente quiero un error con su elemento y su punto, y no un proceso muerto, cuando el motor recibe un
  dato que no puede tratar.
- H4: Como ingeniero quiero elegir la integración completa de los Q8 y verla junto al resultado.
- H5: Como quien mantiene el motor quiero saber cuánto cuestan las capas, las redes de juntas y el SSR fino antes
  de decidir si van a Rust.

## Requisitos funcionales (EARS)

- RF-1: CUANDO la tensión de prueba de un punto de Mohr-Coulomb con ψ = 0 cae en la región del vértice, EL
  SISTEMA la devuelve al vértice, σ = c cot φ I (D2), en la referencia y en Rust, con resultados idénticos.
- RF-2: CUANDO un punto acaba en el vértice, EL SISTEMA usa en la matriz de iteración D_Koiter / α con α =
  15 000 (D3), sin cambiar su tensión.
- RF-3: CUANDO un punto de una junta acaba en la esquina con salto plástico no nulo, EL SISTEMA usa en la matriz
  de iteración la rigidez de D5.
- RF-4: MIENTRAS una fase tenga puntos en el vértice sin dilatancia, EL SISTEMA lo dice en el resumen de la fase y
  en el informe (D2, regla 12).
- RF-5: SI Rust recibe una deformación o una tensión que no es finita, ENTONCES EL SISTEMA da el error de un punto
  que no se puede actualizar, con su elemento y su punto (D9).
- RF-6: SI Rust entra en pánico, ENTONCES EL SISTEMA lo convierte en un `RuntimeError` de Python con su mensaje, y
  el proceso sigue (D9).
- RF-7: EL SISTEMA monta la rigidez elástica en Rust en la variante compilada, idéntica a la de la referencia
  (D10, D13).
- RF-8: CUANDO el usuario elige la integración completa de los Q8, EL SISTEMA integra rigidez y ley con 3 × 3 y lo
  dice junto al resultado (D15).
- RF-9: EL SISTEMA expone la versión del crate, y un test la ata a `Cargo.toml` y a la del programa (D11).

## Validación numérica

- **El vértice con ψ = 0** (D2): una identidad punto a punto. Cualquier prueba de la región del vértice acaba en
  p = c cot φ con q = 0, y Δε_v^p = (p_trial − c cot φ)/K (dSN 8.82–8.83). Referencia y Rust idénticas.
- **La rigidez del vértice** (D3, D5): la solución convergida con α = 15 000 es la misma que con cualquier otra α
  con la que converja (regla 1: el residuo no cambia). Lo que mueve α se mide en iteraciones.
- **STR-06 con desplazamiento impuesto** (D7): la meseta es la tensión de rotura del plano de Coulomb, ya en el
  caso 031, con su tolerancia de hoy.
- **El caso 054 con c = 0** (D8): sus tolerancias de hoy contra la ficha (SLP-46), escritas antes de la 020.
- **El Q8 con 3 × 3** (D15): los valores propios de un elemento (Z&T Fig. 10.5) y la prueba de la parcela.
- **La rigidez elástica de Rust** (D10, D13): identidad con la referencia a 1e-12.
- Lo que la reproducción del programa de referencia devuelva del EJ-UNS-01 tras la parte A es una **comparación**, nunca una
  validación (AGENTS.md).

## Requisitos no funcionales

- Las variantes de la referencia y de Rust siguen dando el mismo número (spec 001).
- El caso 005 baja de tiempo con D13 (se dice cuánto).
- Las medidas de D14 y D16, con el equipo libre. La reproducción del programa de referencia tiene hoy el equipo cargado.

## Casos límite

- Una prueba justo en el vértice (Δε^p = 0): la tangente sigue nula (D3).
- φ = 0: no hay vértice, se sigue negando (D2).
- c = 0 con corte de tracción σ_t = 0: las regiones de Rankine, como hoy. T1 dice si converge.
- El vértice viscoso: se sigue negando (011-01).
- Una junta abierta sin salto plástico: tangente nula, como hoy (D5).
- NaN o infinito en la entrada de Rust: error del punto (D9).

## Fuera de alcance

- El vértice viscoso y los retornos a más superficies (011-01, 011-02): esperan a Rosati y Valoroso (2004) y Simo,
  Kennedy y Govindjee (1988).
- El vértice de Drucker-Prager y de Hoek-Brown (D4): entrada nueva en `pendientes.md`.
- El SSR del 037 (016-02): spec 043.
- Llevar a Rust lo que D14 pida: se anota, no se hace.
- Las leyes que solo existen en Python: spec 045.

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El 031 por carga, STR-06 con desplazamiento en su test y el 054 con c = 0, dentro de tolerancia
- [ ] Todo texto nuevo con traducción española
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; las 14 entradas, marcadas
- [ ] Toda acción nueva en un menú
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- Resueltas el 2026-12-17: D12, sí (`cargo-mutants`); D18, `main`.
