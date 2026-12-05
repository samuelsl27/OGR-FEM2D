# Spec 011 — Rendimiento del bucle global

> **Revisada el 2026-12-05 para su parte del solver, que se adelanta entre las partes C y D de la
> spec 009 (D17 de la 009, decisión de la propietaria): la revisión y las decisiones propuestas,
> en «Revisión del 2026-12-05», **APROBADAS por la propietaria el 2026-12-05** («me parece bien»), con el umbral de D4 y la regla de los hilos de D8.** Lo de abajo de esa sección es el borrador de
> alcance de siempre.
>
> **Borrador de alcance (2026-11-23), sin aprobar.** Fase 2 del plan de desarrollo
> (`spec/constitution/plan_de_desarrollo.md`, «Spec 011 — Rendimiento del bucle global (P4)»).
> Solo el **qué** y el **porqué**, sin fórmulas ni decisiones tomadas. **Antes de abrirla hay que
> reevaluarla** (sección siguiente); después, plan y tareas con el OK de la propietaria.
>
> **Ampliada el 2026-11-29, por decisión de la propietaria**, al cerrar la T9 de la spec 007: además
> del rendimiento, esta spec lleva **la robustez del bucle con flujo no asociado** (ψ < φ), que la
> 007 dejó como hallazgo aceptado (su RF-8). Lo añadido va marcado «(ampliación)» y sigue siendo
> alcance, sin decisiones. **La propietaria dio por buena la ampliación el 2026-11-29**; la spec
> sigue sin abrir, con sus dudas por decidir.

## Antes de abrirla: reevaluar esta spec

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [ ] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [ ] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador:
      `ogr_fem2d/engine/interface.py` (la frontera: `update(start, du)` una vez por iteración, con
      la rigidez de cada punto en un patrón fijo, `stiffness_pattern`);
      `ogr_fem2d/engine/reference/solver.py` (`solve_stage`: ensamblaje disperso y factorización
      con SuperLU de SciPy en Python); `ogr_fem2d/engine/compiled.py` y `rust/src/lib.rs` (la
      variante Rust); la medida A/B de la spec 001 (tarea T13: conjunto con semilla y controles
      repetidos; `docs/changelog/CHANGELOG_v0.0.1.md`). En el núcleo, ninguno: su solver de
      filtración (`ogr_core/fem/seepage.py`) usa también SciPy y podría beneficiarse de lo que se
      mida aquí, pero eso se pide a OGR-Core, no se toca.
- [ ] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [ ] (ampliación) Releer el diagnóstico de la spec 007: `docs/changelog/CHANGELOG_v0.0.16.md`,
      «RF-8 — Por qué no converge con ψ = 0» y «T9 y T10»; `docs/motor/convergencia.md`, «Por qué:
      el flujo no asociado»; el script `diagnostico_no_asociado.py` de las comprobaciones de la
      spec 007, con su salida, que lleva el prototipo; y
      `tests/test_nonassociated_v0016.py`, que documenta el hallazgo y es el test que esta spec
      tendrá que cambiar a propósito.
- [ ] (ampliación) Comprobar si para entonces la spec 008 ha traído ya el Mohr-Coulomb al modelo del
      programa y la 009 usa la no convergencia como criterio de rotura: de eso depende el orden
      («Dudas abiertas»).
- [ ] (del cierre de la spec 008, 2026-12-05) Lo que la 008 ya hizo de la ampliación: las leyes
      plásticas están en el modelo del programa, con ψ < φ al alcance del usuario, y **el aviso de
      RF-14 está hecho** (su RF-13, D6). Y lo que cambió en lo que aquí se mide: la llamada por
      iteración de Rust cuesta de un 5 a un 8 % más que antes de la 008, aceptado
      (`docs/changelog/CHANGELOG_v0.0.24.md`), y el solver repite el incremento cuando un material
      frágil rompe (008, D5 bis), que es bucle global.
- [ ] (del cierre de la spec 008, 2026-12-05) Decidir si entra aquí **la convergencia sobre la
      meseta de colapso con flujo asociado**, que la ampliación no cubre (es de ψ < φ, y RF-12 deja
      el flujo asociado como está). Las zapatas en faja con mallas finas, con el asiento impuesto y
      la curva ya en su meseta, no llegan a su última fase: un incremento agota las iteraciones y
      las particiones. Casos 008 y 009 con h0 = 0.125 m (`docs/changelog/CHANGELOG_v0.0.16.md`,
      «Las dos zapatas»; `CHANGELOG_v0.0.18.md`, «T8»), 013 con h = 0.25 y 0.125 m y 014 con
      0.125 m (`CHANGELOG_v0.0.25.md`, «Lo que dio el estudio de malla»). Las specs 007 y 008 lo
      anotaron como «de la 011» sin que este borrador lo recogiera. Por eso la malla del caso 013
      es la de 0.5 m, con el error a +1.884 % de un 2 %.
- [ ] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [ ] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Revisión del 2026-12-05: la parte del solver

### Lo que se contrastó

- **El código de hoy** (v0.0.28). Cada iteración de una fase plástica hace en Python, en
  `solve_stage`, lo siguiente:
  - monta la tangente desde la rigidez de cada punto que da la variante (COO → CSR, ordena los
    índices y corta los grados de libertad libres);
  - la factoriza con `splu` de SuperLU (Newton completo: una factorización por iteración);
  - resuelve.

  Rust solo integra las leyes (`update`). La rigidez **elástica** de cada fase (la de la primera
  corrección de cada escalón) se monta con la referencia en Python (`solver.stiffness`), también
  con el motor de Rust. El bucle de escalones e iteraciones sigue en Python.
- **El perfil de hoy**, medido el 2026-12-05 en una prueba del SSR del modelo del caso 017 (2940 T6,
  12 062 grados de libertad, F = 1.1, motor Rust, 20 escalones, 95 iteraciones y 89
  factorizaciones, 9.8 s):

  | Qué | Segundos | Parte |
  |---|---|---|
  | Factorizar con SuperLU (`gstrf`, 49 ms cada una) | 4.35 | 45 % |
  | La rigidez elástica, en Python (`triangle.stiffness`, una vez por fase) | 2.10 | 21 % |
  | Montar la tangente: COO → CSR, ordenar, CSC, cortar | ~1.5 | ~15 % |
  | Integrar las leyes en Rust (`update`) | 0.29 | 3 % |
  | Resolver con la factorización | 0.22 | 2 % |
  | El resto (el bucle en Python, las fuerzas) | ~1.3 | ~14 % |

  La 009 midió lo mismo en una fase plástica del caso 014: factorizar, un 51 %; montar, un 17 %;
  integrar, un 3.5 %. **Llevar el bucle a Rust (RF-6) ganaría como mucho el 14 %**; lo que pesa
  es factorizar, montar y la rigidez elástica.
- **El núcleo** (`ogr_core` v0.2.20) no tiene solver disperso propio: su filtración usa SciPy.
  Nada que pedirle para esta parte.
- **`faer`** (crates.io, v0.24.4): licencia **MIT**, compatible con AGPL. Tiene LU y Cholesky
  dispersas (`sparse-linalg`) y reparto en hilos con `rayon` (por defecto). Comprobado con
  `cargo info`; la documentación de su reproducibilidad entre números de hilos, **por leer** antes
  de la T2.
- **Lo que cambió desde el borrador**:
  - el motor por defecto es Rust;
  - el ajuste «Procesadores a usar» de la 009 (D18) ya existe, y la 009 promete que no cambia
    ningún número: es lo que permite dejarlo fuera de la huella;
  - la variante NumPy no se mantiene (spec 002, D4).

### Alcance de esta vez

**Solo la parte del solver: RF-1 a RF-8.** La robustez con ψ < φ (RF-9 a RF-15) y la convergencia
sobre la meseta con flujo asociado (la lista de arriba) siguen en la 011, para después de la parte
D de la 009. Su orden se decide entonces, con lo que hayan medido los casos del SSR.

### Decisiones (aprobadas por la propietaria el 2026-12-05)

| # | Duda | Propuesta | Por qué |
|---|---|---|---|
| D1 | Alcance | Solo RF-1 a RF-8, en dos pasos: **A**, sin dependencias nuevas y sin cambiar un bit; **B**, el solver en Rust con `faer` | Lo de A no se discute, porque el resultado es el mismo. Lo de B cambia los últimos bits y añade una dependencia: va después, con su medida |
| D2 | Montar la tangente (*pasada al paso B el 2026-12-05*: SciPy suma los repetidos en un orden no reproducible, y en A no puede dar los mismos bits; changelog v0.0.29) | Un **mapa precalculado** de las entradas de cada punto a la matriz CSC de los grados libres (el patrón es fijo, `stiffness_pattern`), y en cada iteración una suma en ese orden (`np.bincount` o `np.add.at`). **Se adopta si da los mismos bits que hoy** (sumar los duplicados en el mismo orden que `coo_tocsr`) y gana algo medible | Se quita la conversión de formato, que hoy es un 15–20 %, sin cambiar ningún número |
| D3 | La rigidez elástica | **Paso A**: se guarda la de una fase para las demás pruebas del SSR que la resuelven con la misma geometría y los mismos E y ν (reducir no cambia E ni ν), con la misma aritmética: los mismos bits. **Paso B**: en la variante Rust, una función nueva que la monte en Rust desde E y ν; la referencia sigue con la suya | Es un 21 % de cada prueba y hoy se repite en cada prueba del SSR con los mismos datos. Montarla en Rust cambia los últimos bits frente a hoy, dentro de la identidad de ADR-0001 (Rust y la referencia ya no coinciden bit a bit), así que va con la medida del paso B |
| D4 | Umbrales, antes de medir (RF-2) | Paso A: se adopta con **cualquier ganancia medible** fuera del ruido de los controles, porque no cambia ningún bit. Paso B: se adopta si una prueba plástica de 2940 T6 (la del perfil) es **al menos ×1.5 más rápida** con un hilo, en A/B en el mismo proceso, con el método de la spec 001 (controles repetidos, el equipo sin carga) | ×1.5 es lo que justifica una dependencia nueva en `rust/`. La ×10 de ADR-0001 era para la integración, que ya no pesa |
| D5 | Mallas de la medida (RF-1) | La prueba del modelo del caso 017 con h = 0.25 (2940 T6, la del perfil) y la de un talud (el modelo del caso 018 con h = 1, 4633 T6), y la identidad en los casos 005 a 015 y en las de la suite | El 017 es el tamaño de los casos de la parte D; el talud, la forma |
| D6 | Paso B: qué factoriza `faer` | **LU siempre** (RF-4: la tangente con ψ < φ no es simétrica), con el análisis simbólico **hecho una vez por fase** (el patrón no cambia) y la factorización numérica en cada iteración. Cholesky para la tangente simétrica, solo si la medida de la LU no llega al umbral | Una sola forma de resolver; reutilizar el simbólico es lo que SuperLU de SciPy no deja hacer |
| D7 | Identidad del paso B (RF-7) | La referencia en Python sigue con SuperLU y es el oráculo. Con `faer`, la variante Rust debe dar: las mismas respuestas en cada prueba del SSR de las identidades de la suite (la misma tabla de factores y convergencias); los casos 005 a 015 dentro de su tolerancia sin tocar su `esperado.json`; desplazamientos y tensiones a la tolerancia de identidad de los tests de hoy. **Las iteraciones pueden diferir en ±1** en un incremento que converge en el límite de la tolerancia: se cuentan y se dicen | Otro solver da otros bits; exigir las mismas iteraciones siempre sería exigir los mismos bits |
| D8 | Hilos (RF-5) | El solver usa **hilos solo si da el mismo resultado bit a bit con cualquier número de hilos**: se mide en la T2. Si es así, cada proceso usa `max(1, n // W)` hilos, con n los procesadores del ajuste y W los procesos del SSR, y en una fase normal n. Si no lo es, un hilo por proceso, y el reparto sigue siendo el de los procesos del SSR | La 009 promete que «Procesadores a usar» no cambia ningún número (D18), y por eso está fuera de la huella. Un solver que dependa de los hilos rompería esa promesa |
| D9 | El bucle a Rust (RF-6) | **No ahora**: según el perfil gana como mucho un 14 % | La medida no lo pide |
| D10 | Reutilizar la factorización entre iteraciones (Newton modificado) | **No ahora**: cambia las iteraciones y el resultado dentro de la tolerancia, y la no convergencia es el criterio de rotura del SSR (009, D3) | Sería un cambio del criterio, no del solver |
| D11 | Rama | El paso A, en `main` (solo Python). El paso B toca `rust/` y la CI de ruedas: **rama corta `dev/011-solver`**, que fusiona la propietaria cuando las tres plataformas y el congelado estén en verde (AGENTS.md) | La regla del repositorio para `rust/` |
| D12 | Variante NumPy | No se usa: las medidas son Python de referencia, Rust con SuperLU y Rust con `faer` | La spec 002 (D4) la dejó de mantener |

## Depende de

- Specs 007 y 009: el bucle que se mide es el de escalones, iteraciones y pruebas del SSR, con su
  criterio ya fijado; medir antes sería medir un bucle que va a cambiar.
- Spec 008: la integración de las leyes nuevas entra en el coste por iteración.
- (ampliación) Spec 007, cerrada en su parte A: el bucle, la definición de colapso (D2) y el
  diagnóstico del flujo no asociado. Y, en sentido contrario, **las specs 008 y 009 dependen de esta
  parte**: la 008 pone ψ < φ al alcance del usuario y la 009 toma la no convergencia por rotura,
  cuando un cálculo con ψ < φ puede no converger sin estar en colapso.
- No depende de la interfaz; la 006 solo muestra el progreso.

## Contexto y objetivo

ADR-0001 fijó la frontera en una llamada por iteración global y dejó el solver lineal en SuperLU de
SciPy, con `faer` «solo tras medirlo». La decisión P4 del plan lo trae a la fase 2 con un dato: en
la malla del caso 002 la factorización en Python (75–94 ms) ya pesa más que la llamada de Rust
(5–9 ms). El SSR multiplica ese coste por el número de pruebas (P05: ocho pruebas de diez escalones,
cada una con sus iteraciones), y la fase 6 lo multiplicará otra vez.

**Confirmado por la propietaria el 2026-11-28**, al cerrar la fase 1: el ensamblaje, la factorización
y el bucle pasan a Rust en la fase 2, con esta spec, después de la medida A/B. Ese día el motor por
defecto del programa pasó a ser el de Rust (v0.0.15). Un cálculo entero con su `.h5`, medido en el
equipo de desarrollo, tardaba así con el motor de referencia y con el de Rust:

| Caso | Referencia | Rust |
|---|---|---|
| 005 | 17.8 s | 13.2 s |
| 006 | 11.4 s | 8.3 s |
| 007 | 16.2 s | 5.0 s |

En elástico el tiempo se va en lo que sigue en Python: ensamblar, factorizar, recuperar y escribir.
Es el dato de P4 con las mallas de la fase 1, y el punto de partida de la medida.

El objetivo es decidir con medidas, no con supuestos: comparar SuperLU con `faer` en el mismo proceso
y con el método de la spec 001, mirar si el paralelismo de la integración compensa, y llevar a Rust
el bucle de escalones e iteraciones solo si la medida lo pide. Ningún cambio de esta spec puede
mover un resultado más allá de la identidad: la referencia en Python sigue siendo el oráculo.

### La robustez con flujo no asociado (ampliación)

La spec 007 encontró que el caso 002 con ψ = 0 en la malla de 16 × 64 y el anillo de 21 m en la de
16 × 48 no convergen con ningún ajuste del bucle, y que en mallas más gruesas el resultado se mueve
hasta un 1 % con el número de escalones, sin orden. La causa es del modelo y no del motor: con
ψ < φ y sin endurecimiento las ecuaciones pierden la elipticidad (Vermeer y de Borst 1984; Sabet y
de Borst 2019), los equilibrios de la malla fina son inestables y el incremento se vuelve un
problema de qué puntos cargan y cuáles descargan que Newton recorre en círculo. Partir el
incremento, la búsqueda lineal, la rigidez elástica y una tolerancia más floja no lo arreglan
(medido; changelog v0.0.16).

Lo que sí convergió, en un prototipo fuera del motor: **un término viscoso en el retorno**, que
devuelve la elipticidad a cada incremento, **y después incrementos a carga constante** hasta que la
sobretensión desaparece. El estado final está sobre la superficie de fluencia sin viscosidad y en
equilibrio. En los dos casos de RF-8, con 20 escalones, dio la solución exacta al 0.1–0.4 %, con
2.5 a 9 veces las iteraciones de un cálculo que converge sin él. Por eso va en esta spec: es un
cambio del bucle global, y lo que cuesta hay que medirlo con el mismo método.

El objetivo de esta parte es que una fase con ψ < φ que hoy se para llegue a un resultado válido,
dicho con el resultado, sin tocar lo que ya converge y sin esconder un colapso de verdad. **No es
objetivo hacer único el resultado**: ninguna fuente da un método que lo consiga sin cambiar el
modelo, y con el prototipo el caso 002 fino siguió moviéndose entre +0.3 y +1.0 % con los escalones.

## Usuarios / actores

- **La propietaria**, que decide con las medidas qué solver y qué parte del bucle van a Rust.
- **Ingeniero**, que espera un SSR en minutos y no en horas.
- **Los tests**, que comprueban que el camino rápido da lo mismo que la referencia.
- (ampliación) **Ingeniero que calcula con ψ < φ**, lo habitual en roca y en suelos (ψ = 0 es el
  valor que más se usa): quiere un resultado, y saber cuánto fiarse de él.

## Historias de usuario

- H1: Como propietaria quiero medidas A/B en el mismo proceso del ensamblaje, la factorización y la
  solución, con SuperLU y con `faer`, en mallas de casos reales, para decidir con números.
- H2: Como ingeniero quiero que un SSR de un talud de la fase 2 termine en un tiempo razonable, sin
  cambiar su factor crítico.
- H3: Como auditora quiero poder repetir cualquier cálculo con la referencia en Python y obtener lo
  mismo, para que el código compilado nunca sea la única verdad (ADR-0001).
- H4 (ampliación): Como ingeniero quiero que un modelo con ψ < φ y una malla fina termine con un
  resultado en equilibrio, y que el resultado me diga por qué camino se obtuvo.
- H5 (ampliación): Como ingeniero quiero que el programa me avise de que con ψ < φ el resultado
  depende de la malla y de los escalones, para no leerlo con más cifras de las que tiene.
- H6 (ampliación): Como auditora quiero que una fase por encima del colapso siga sin converger, con
  cualquier camino, para que la robustez no esconda una rotura.

## Requisitos funcionales (EARS)

**Medida**

- RF-1: EL SISTEMA mide, con el método A/B en el mismo proceso de la spec 001 y controles repetidos,
  el tiempo del ensamblaje, la factorización, la solución y la integración, por separado, en mallas
  fijadas de casos de la fase 2 (al menos STR-02, STR-05 y un SSR de talud).
- RF-2: Los umbrales que deciden un cambio se fijan **antes** de medir, por la propietaria, como en
  el ADR-0001; si los controles difieren tanto como el efecto, la medida no decide.

**Solver lineal**

- RF-3: CUANDO `faer` supere el umbral fijado y su licencia se haya comprobado (AGPL-3.0), EL SISTEMA
  lo usa como solver; si no, se queda SuperLU y la medida queda anotada.
- RF-4: EL SISTEMA resuelve también la tangente no simétrica (flujo no asociado) con el solver
  elegido, como hace hoy SuperLU (spec 001, D7).

**Paralelismo y bucle**

- RF-5: SI el paralelismo de la integración por puntos (`rayon`) compensa en la medida, ENTONCES EL
  SISTEMA lo usa, con resultados reproducibles entre ejecuciones (o la desviación acotada y
  documentada).
- RF-6: SI la medida lo pide, EL SISTEMA lleva a Rust el bucle de escalones e iteraciones, con la
  misma interfaz hacia Python y la referencia en Python intacta como oráculo.

**Identidad**

- RF-7: Con cualquier combinación nueva, EL SISTEMA da los mismos resultados que la referencia en
  Python dentro de la tolerancia de identidad del ADR-0001, con el mismo número de iteraciones, y
  los casos de validación siguen dentro de su tolerancia sin tocar su `esperado.json`.
- RF-8: La elección de solver y de paralelismo no es un ajuste visible si no cambia el número; si lo
  cambia, se muestra con el resultado (regla 12) y tiene su test (regla 7).

**Robustez con flujo no asociado (ampliación)**

- RF-9: CUANDO una fase tiene algún material con ψ < φ y el camino normal no converge, EL SISTEMA
  la resuelve por un camino regularizado (un término viscoso en el retorno y relajación a carga
  constante) y da un estado en equilibrio y sobre la superficie de fluencia del modelo sin
  viscosidad, dentro de tolerancias fijadas antes de medir. [NECESITA ACLARACIÓN: solo cuando el
  camino normal falla, siempre que ψ < φ, o a elección; abajo.]
- RF-10: EL SISTEMA resuelve con ese camino el caso 002 con ψ = 0 en 16 × 64 y el anillo de 21 m en
  16 × 48, dentro de la tolerancia de sus casos; es el RF-8 de la spec 007, ahora por cumplir.
- RF-11: SI la relajación no llega a un estado sin sobretensión, ENTONCES la fase no converge, con
  lo que alcanzó (spec 007, D2). Una fase por encima de la carga de colapso no converge por ningún
  camino.
- RF-12: Con flujo asociado y en elasticidad, EL SISTEMA no usa el camino regularizado y da los
  mismos resultados que hoy, bit a bit.
- RF-13: El resultado dice si una fase se resolvió por el camino regularizado y con qué valores
  (regla 12); cada ajuste nuevo tiene el test que demuestra que mueve el número (regla 7).
- RF-14: CUANDO un modelo tiene un material con ψ < φ, EL SISTEMA avisa de que el resultado depende
  de la malla y de los escalones y de que puede no converger, con su texto traducido (regla 2).
- RF-15: El retorno con el término viscoso se prueba en un punto de Gauss contra su fuente antes de
  usarse en un modelo (regla 8), en el plano principal, en las aristas y donde ψ = 0 no admite el
  vértice; la referencia en Python y Rust dan lo mismo (ADR-0001).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| Identidad entre solvers | — | Desplazamientos, tensiones e iteraciones con SuperLU y con `faer`, en punto material y en malla |
| Identidad entre bucles | — | Bucle en Python y en Rust: mismos escalones, iteraciones, particiones y resultado |
| `validacion/casos/001` y `002` | Kirsch (1898); Salençon (1969) (spec 001) | Siguen dentro de su tolerancia |
| STR-05 (spec 007) y los casos de SSR de la 009 | Los de su spec | Mismo factor crítico y misma tabla de pruebas |
| (ampliación) Retorno con término viscoso, en un punto de Gauss | Hageman, Sabet y de Borst (2021), ec. (17b); Duretz, de Borst y Le Pourhiet (2019), ec. (15), leídas; la de las aristas, por conseguir | Trayectoria de tensiones conocida; con viscosidad cero, el retorno de hoy bit a bit |
| (ampliación) `validacion/casos/002` con ψ = 0 y la malla de 16 × 64 | Salençon (1969) con la zona de arista (spec 001, D8) | u_r(a) y las tensiones dentro de la tolerancia del caso, por el camino regularizado |
| (ampliación) Anillo de 21 m, 16 × 48, ψ = 0 | Identidad: la solución exacta del anillo finito (spec 001) | Lo mismo |
| (ampliación) Estado relajado | Identidad | Residuo del modelo sin viscosidad y sobretensión por debajo de lo fijado |
| (ampliación) Variante (b) del caso 008, fase de 1.05 (2 + π) c | de Souza Neto et al. (2008), ec. (7.178) (spec 007) | Sigue sin converger con el camino regularizado |
| (ampliación) Pérdida de elipticidad | Vermeer y de Borst (1984), ecs. (8.7) y (8.9), ya en `tests/test_nonassociated_v0016.py` | Con el término viscoso, a partir de qué valor det Q deja de ser negativo |

La parte de rendimiento no tiene cálculo nuevo que validar: se cierra con identidades y con los casos
ya validados. La de robustez sí: una ley con un término nuevo y dos casos que hoy no convergen. Las
tolerancias y el protocolo de cada estudio se escriben antes de medir, como en la spec 007.

## Fuentes por conseguir

- La documentación de `faer` y de `rayon` (licencias y garantías de reproducibilidad), por comprobar.
- Si se cambia el reordenamiento de la matriz, la fuente del método que use cada solver.
- (ampliación) **Zienkiewicz y Cormeau (1974)**, *Int. J. Numer. Methods Eng.* 8, 821–845 (cita de
  memoria, por comprobar): la relajación viscoplástica hasta el estado estacionario. El prototipo la
  usa y no tiene fuente leída.
- (ampliación) Una fuente para el término viscoso con **varias superficies** (las aristas del
  Mohr-Coulomb en tensiones principales). Hageman et al. (2021) y Duretz et al. (2019) usan
  Drucker-Prager; en el prototipo, un término por mecanismo, sin fuente.
- (ampliación) **Krabbenhoft, Karim, Lyamin y Sloan (2012)**, *Int. J. Numer. Methods Eng.* 90,
  1089–1117, y **van Langen y Vermeer (1990)**, *Int. J. Numer. Methods Eng.* 29, 579–598: de los
  dos, solo el resumen. La cohesión aparente del primero se probó y converge con un error de primer
  orden (−30 % con 20 escalones); el artículo diría si hay una variante mejor.
- (ampliación) Ya leídas, en `Referencias/Bibliografia/02_Flujo_no_asociado` (antes `Flujo_no_asociado_2026-11-29`): de Borst (1988)
  y su tesis (1986), Vermeer y de Borst (1984), Sabet y de Borst (2019), Hageman et al. (2021),
  Duretz et al. (2019), de Borst y Duretz (2020), Sloan et al. (2000), Sheng et al. (2002).

## Requisitos no funcionales

- Ruedas en Windows, macOS ARM y Linux, con la CI en verde; el congelado con PyInstaller sigue
  resolviendo los casos.
- Sin dependencias nuevas sin el OK de la propietaria y su licencia comprobada.
- Memoria: la malla más grande de la fase 2 cabe en un equipo normal; medirlo.
- (ampliación) El coste del camino regularizado se mide A/B con el mismo método; en el prototipo fue
  de 2.5 a 9 veces las iteraciones. El progreso y la cancelación (spec 007, D10) valen también
  durante la relajación.

## Casos límite

- Matriz singular (restricciones insuficientes o mecanismo): el error llega igual de claro que hoy.
- Tangente no simétrica y mal condicionada cerca del colapso.
- Malla pequeña, donde el coste fijo de la llamada domina y el paralelismo empeora.
- Equipo con carga de fondo (la medida de la spec 001 la tuvo): controles que lo detecten.
- (ampliación) Una fase en colapso de verdad: la relajación no termina, y no puede confundirse con
  una que tarda.
- (ampliación) ψ apenas por debajo de φ, y varios materiales con ψ distintos en el mismo modelo.
- (ampliación) La fase siguiente a una resuelta por el camino regularizado: empieza de un estado sin
  sobretensión, como cualquier otra.
- (ampliación) Un punto que pide el vértice con ψ = 0, que la fuente del retorno no admite.
- (ampliación) Con flujo asociado el camino regularizado **no es neutro**: en el caso 002 con
  ψ = 30° cambió el resultado dentro de su tolerancia. Por eso RF-12.

## Fuera de alcance

- Cambiar la frontera de una llamada por iteración salvo que la medida lo exija (ADR-0001).
- Solvers iterativos, GPU, PARDISO o MKL (excluidos por licencia, `tech-stack.md`).
- El rendimiento del mallador (spec 003) y del flujo del núcleo.
- (ampliación) Hacer único o independiente de la malla el resultado con ψ < φ: pide cambiar el
  modelo (un continuo de Cosserat o no local, endurecimiento por encima del crítico), y eso es otra
  spec. La resistencia reducida con flujo asociado (Davis) es también otro modelo.
- (ampliación) La viscosidad como propiedad física del material (fluencia): aquí es un medio del
  cálculo, y el resultado que se da es el del modelo sin ella.
- (ampliación) La longitud de arco, fuera desde la spec 007 (D5).

## Criterios de finalización

- [ ] Medidas A/B anotadas con sus controles y la decisión de la propietaria con ellas delante
- [ ] Identidades en verde y casos de validación dentro de su tolerancia
- [ ] Licencias de las dependencias nuevas comprobadas y aceptadas
- [ ] Ruedas y congelado en las tres plataformas
- [ ] Changelog registrando qué se encontró
- [ ] (ampliación) Los dos casos de RF-8 de la spec 007 dentro de su tolerancia, y
      `tests/test_nonassociated_v0016.py` cambiado a propósito
- [ ] (ampliación) El retorno con el término viscoso probado en un punto de Gauss contra su fuente
- [ ] (ampliación) Una fase por encima del colapso sigue sin converger
- [ ] (ampliación) Con flujo asociado y en elasticidad, los mismos resultados bit a bit
- [ ] (ampliación) Valores por defecto del camino regularizado fijados por su estudio, con el
      protocolo escrito antes de medir, y mostrados con el resultado
- [ ] (ampliación) El aviso de ψ < φ, con su traducción

## Dudas abiertas

- [NECESITA ACLARACIÓN] **Umbrales**: ¿qué ganancia justifica cambiar de solver o llevar el bucle a
  Rust? El ×10 del ADR-0001 era para la integración constitutiva; aquí puede ser otro.
- [NECESITA ACLARACIÓN] **Mallas de medida**: ¿cuáles fijan la decisión? Las de STR-02 son pequeñas;
  la de un SSR de talud fino o de STR-05 puede invertir el resultado.
- [NECESITA ACLARACIÓN] **Reproducibilidad con paralelismo**: sumar en otro orden cambia el redondeo;
  ¿se exige igualdad al bit entre ejecuciones o una tolerancia?
- [NECESITA ACLARACIÓN] **Reutilizar la factorización** cuando la matriz no cambia (fases elásticas,
  pruebas del SSR que empiezan igual): ¿es un ajuste del motor o una optimización invisible?
- [NECESITA ACLARACIÓN] **Orden**: el plan pone la 011 al final de la fase; si el SSR de la 009 resulta
  inservible en tiempo, ¿se adelanta la medida del solver?
- [NECESITA ACLARACIÓN] (ampliación) **Orden**: la robustez con ψ < φ, ¿va antes de la 009? El SSR
  toma la no convergencia por rotura, y con ψ < φ un cálculo puede no converger sin estar en
  colapso. Y la 008 pone ψ < φ al alcance del usuario: ¿lleva ya el aviso de RF-14?
- [NECESITA ACLARACIÓN] (ampliación) **Cuándo entra el camino regularizado**: solo cuando el camino
  normal falla (el resultado de lo que hoy converge no cambia), siempre que ψ < φ (un solo camino,
  y en el caso 002 de 8 × 32 la dependencia de los escalones bajó de 1.0 a 0.14 %), o como ajuste
  a elección.
- [NECESITA ACLARACIÓN] (ampliación) **Los valores**: el término viscoso y el criterio de la
  relajación cambian el coste y, algo, el resultado. ¿Se fijan con un estudio como el de la spec
  007 (T7), con su protocolo antes de medir?
- [NECESITA ACLARACIÓN] (ampliación) **Qué es converger por ese camino**: ¿la tolerancia de la fase
  sobre el residuo del modelo sin viscosidad, una cota de la sobretensión, o las dos?
- [NECESITA ACLARACIÓN] (ampliación) **Sin las fuentes**: si no se consiguen Zienkiewicz y Cormeau
  (1974) ni una fuente para las aristas, ¿basta con la identidad (el estado final cumple el modelo
  sin viscosidad) y la prueba en un punto de Gauss, o no se programa?
- [NECESITA ACLARACIÓN] (ampliación) **El nombre**: la spec ya no es solo de rendimiento. ¿Se queda
  «Rendimiento del bucle global» o pasa a «Rendimiento y robustez del bucle global»?
- [NECESITA ACLARACIÓN] **Variante NumPy**: la spec 002 (D4) dejó de mantenerla; ¿se usa en las
  medidas como en la spec 001 o se compara solo Python de referencia con Rust?
