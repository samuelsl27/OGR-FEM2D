# Spec 011 — Rendimiento y robustez del bucle global

> **CERRADA por la propietaria el 2026-12-07** («súbela a github y ciérrala»), con los criterios de
> finalización marcados (abajo). Dos partes: la del solver (`faer`, v0.0.29) y la robustez con ψ < φ
> (partes E a I, v0.0.35 a v0.0.39). Lo que queda como hallazgo: el retorno al vértice con
> viscosidad, sin fuente (D16), que para el camino en el talud de Tschuchnigg; el coste del SSR con
> ψ < φ (hasta 24 veces); la meseta con flujo asociado en mallas finas (D26). Lo medido, en los
> changelogs v0.0.29 y v0.0.35 a v0.0.39.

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
> **Abierta su parte de robustez el 2026-12-06** (decisión de la propietaria del mismo día: después
> de la 010): la revisión, las fuentes comprobadas y las decisiones D13 a D26, en
> «Revisión del 2026-12-06: la robustez con ψ < φ». **APROBADAS por la propietaria el 2026-12-06** («ok»), con
> las opciones recomendadas; el plan y las tareas de esta parte, en `plan.md` y `tasks.md`. El título
> cambia por D25 (la carpeta no).
>
> **Ampliada el 2026-11-29, por decisión de la propietaria**, al cerrar la T9 de la spec 007: además
> del rendimiento, esta spec lleva **la robustez del bucle con flujo no asociado** (ψ < φ), que la
> 007 dejó como hallazgo aceptado (su RF-8). Lo añadido va marcado «(ampliación)» y sigue siendo
> alcance, sin decisiones. **La propietaria dio por buena la ampliación el 2026-11-29**; la spec
> sigue sin abrir, con sus dudas por decidir.

## Antes de abrirla: reevaluar esta spec

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

*Repasada el 2026-12-06 para la parte de robustez: cada punto, con lo encontrado, en «Revisión del
2026-12-06: la robustez con ψ < φ».*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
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
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] (ampliación) Releer el diagnóstico de la spec 007: `docs/changelog/CHANGELOG_v0.0.16.md`,
      «RF-8 — Por qué no converge con ψ = 0» y «T9 y T10»; `docs/motor/convergencia.md`, «Por qué:
      el flujo no asociado»; el script `diagnostico_no_asociado.py` de las comprobaciones de la
      spec 007, con su salida, que lleva el prototipo; y
      `tests/test_nonassociated_v0016.py`, que documenta el hallazgo y es el test que esta spec
      tendrá que cambiar a propósito.
- [x] (ampliación) Comprobar si para entonces la spec 008 ha traído ya el Mohr-Coulomb al modelo del
      programa y la 009 usa la no convergencia como criterio de rotura: de eso depende el orden
      («Dudas abiertas»).
- [x] (del cierre de la spec 008, 2026-12-05) Lo que la 008 ya hizo de la ampliación: las leyes
      plásticas están en el modelo del programa, con ψ < φ al alcance del usuario, y **el aviso de
      RF-14 está hecho** (su RF-13, D6). Y lo que cambió en lo que aquí se mide: la llamada por
      iteración de Rust cuesta de un 5 a un 8 % más que antes de la 008, aceptado
      (`docs/changelog/CHANGELOG_v0.0.24.md`), y el solver repite el incremento cuando un material
      frágil rompe (008, D5 bis), que es bucle global.
- [x] (del cierre de la spec 008, 2026-12-05; **decidido en D26: entra como diagnóstico, sin código**) Decidir si entra aquí **la convergencia sobre la
      meseta de colapso con flujo asociado**, que la ampliación no cubre (es de ψ < φ, y RF-12 deja
      el flujo asociado como está). Las zapatas en faja con mallas finas, con el asiento impuesto y
      la curva ya en su meseta, no llegan a su última fase: un incremento agota las iteraciones y
      las particiones. Casos 008 y 009 con h0 = 0.125 m (`docs/changelog/CHANGELOG_v0.0.16.md`,
      «Las dos zapatas»; `CHANGELOG_v0.0.18.md`, «T8»), 013 con h = 0.25 y 0.125 m y 014 con
      0.125 m (`CHANGELOG_v0.0.25.md`, «Lo que dio el estudio de malla»). Las specs 007 y 008 lo
      anotaron como «de la 011» sin que este borrador lo recogiera. Por eso la malla del caso 013
      es la de 0.5 m, con el error a +1.884 % de un 2 %.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria (D1–D12, el solver, aprobadas; D13–D26, la robustez, aprobadas el 2026-12-06).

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

## Revisión del 2026-12-06: la robustez con ψ < φ

**Aprobada por la propietaria el 2026-12-06** («ok», con las opciones recomendadas). Hoy: v0.0.34, núcleo `ogr-core` v0.2.23, specs 007 a 010
cerradas. Las decisiones siguen la numeración de la tabla de arriba, que llega a D12: **empiezan en
D13**.

### Lo que se contrastó

**El código de hoy.**
- `solve_stage` (`engine/reference/solver.py`) es genérico: integra cada punto desde el inicio del
  incremento con la ley de su material (`laws.py`, `integrate`) y no sabe de ψ. Una fase que no
  converge agotadas las particiones da `NotConvergedError`, `StateUpdateError`,
  `SingularTangentError` o `LineSearchError` con `reached` y `smallest` (007, D2).
- Tres leyes admiten flujo no asociado (spec 008):
  - **Mohr-Coulomb**, con corte a tracción (Clausen 2007, nueve regiones) y caída frágil, en
    deformación plana y axisimetría;
  - **Drucker-Prager**, solo en deformación plana;
  - **Hoek-Brown** con m_g < m_b, con retorno por Newton, en las dos geometrías.

  Las tres rechazan el vértice con ψ = 0 (o m_g = 0).
- **Los valores por defecto del modelo son no asociados**: ψ = 0 y m_g = 0 (`model/model.py`). Casi
  todo cálculo plástico del programa tiene ψ < φ.
- **El parámetro viscoso cabe en la tabla de materiales sin tocar la frontera.** `MATERIAL_WIDTH` es
  16, y Mohr-Coulomb usa 13 columnas, Hoek-Brown 12 y Drucker-Prager 7. La última columna puede
  llevar η̄ para todas las leyes. El solver ya prepara la variante con otra tabla cuando lo necesita
  (el prototipo de la 007 lo hace así).
- **El prototipo** (`diagnostico_no_asociado.py`, clase `Viscous`) sustituye `return_principal` y
  `principal_derivatives` del Mohr-Coulomb de la referencia. Las dos siguen existiendo, pero desde la
  008 el corte a tracción tiene su propio camino (`_active_return`), que el prototipo no toca: vale
  solo sin corte, como cuando se escribió.

**Las specs cerradas.**
- **007.**
  - D2: el colapso es la no convergencia agotadas las particiones.
  - D10: el progreso y la parada.
  - RF-8: hallazgo aceptado con su causa, la pérdida de elipticidad.
  - El prototipo y sus números están en el changelog v0.0.16; la relajación del prototipo es
    repetir incrementos viscosos con la carga quieta.
  - `test_nonassociated_v0016.py`: además del hallazgo, prueba que la tangente del motor reproduce
    las ecs. (8.7) y (8.9) de Vermeer y de Borst (1984).
- **008.**
  - **El aviso de RF-14 está hecho** (su RF-13, D6): `fem.deciding.dilatancy`, «below the
    associated flow: the result can depend on the steps and on the mesh». Sale con MC y DP si
    ψ < φ y con HB si m_g < m_b, en el resultado, la interpretación, el informe y la ayuda. Su test
    es `test_model_laws_v0020.py`.
  - **No dice «puede no converger»**, que RF-14 pedía (anomalía menor, abajo).
  - El bucle de la caída frágil (D5 bis) repite el incremento cuando un punto sin marcar fluye.
  - La llamada de Rust cuesta de un 5 a un 8 % más, aceptado.
- **009.**
  - El SSR toma la no convergencia por rotura (D3), con la búsqueda de D1. Reduce tan ψ / F
    siempre (D6), así que con ψ = 0 sigue en 0.
  - Cada prueba parte de la anterior, **proyectada con la ley reducida con deformación nula**
    (D4, `project_start`).
  - Con ψ < φ: se permite, con su aviso (D7), y los casos que la cierran son asociados.
  - Hoek-Brown queda fuera del SSR (D9).
  - Lo que deja a la 011 está en el changelog v0.0.30 y en el plan de desarrollo.
- **010.**
  - **Las leyes solo ven σ′.**
  - La presión es un campo fijo por fase, sin acoplamiento. Su fuerza, f_int(p m), se calcula una
    vez por fase en Python y entra en la carga total; Rust no la ve.
  - En el SSR las presiones quedan fijas en todas las pruebas (RF-3, D13).
  - Los casos 022 y 023 son asociados.

**El núcleo y OGR Slip2D.**
- `ogr_core` v0.2.23 no tiene plasticidad: su elemento finito es la filtración.
- OGR Slip2D (HEAD v0.1.547) es equilibrio límite, sin leyes constitutivas.
- Ni viscoplasticidad ni flujo no asociado en ninguno de los dos. **Nada que pedir a OGR-Core para
  esta parte.**

### Qué está hecho, qué cambió y qué se movió

| Del borrador | Hoy |
|---|---|
| RF-14, el aviso de ψ < φ | **Hecho por la 008** (RF-13, D6), salvo «puede no converger». Pasa a D22: se completa y dice el camino |
| «Duda: ¿va antes de la 009?» | Resuelta por los hechos: la 009 se cerró con casos asociados y su D7. La propietaria la puso después de la 010 |
| RF-9, «algún material con ψ < φ» | Ahora son tres leyes, con corte a tracción, caída frágil y axisimetría. Hay que decir cuáles (D15) |
| El SSR toma la no convergencia por rotura | Sí (009, D3). Con ψ = 0 no da un factor: 019, 0.98 y 0.96 frente a 1.35 de Griffiths y Lane; Tschuchnigg, 1.58, 1.50 y 1.14. Es la razón principal de esta parte (D21) |
| Agua | La 010 la trajo sin tocar las leyes. El camino regularizado solo cambia el retorno de σ′ y añade incrementos con la carga quieta, y la presión es carga fija de la fase: no la toca. Se comprueba con una identidad (D20) |
| La proyección de cada prueba del SSR (009, D4) | Nueva interacción: tiene que seguir **sin viscosidad**, porque proyecta sobre la superficie verdadera (D16) |
| Las dudas del solver («Umbrales», «Mallas», «Reproducibilidad», «Reutilizar», «Orden», «NumPy») | Resueltas por D1–D12 |

### Las fuentes, comprobadas

Leídas sobre la página el 2026-12-06 (informe completo, con citas literales, en el scratchpad de la
sesión).

| Pieza | Fuente | Lo que dice | Estado |
|---|---|---|---|
| El retorno con término viscoso en **una** superficie | Hageman, Sabet y de Borst (2021), ec. (17b), pág. 6: 0 = f − (ησ₀/Δt) Δλ̂; «the case without viscosity is retrieved by setting η = 0» | **Drucker-Prager**, Perzyna lineal, análisis **dinámico** (Newmark); el vértice, con una sola dirección de flujo, ec. (9) | Con fuente: el plano principal de MC y el cono de DP tienen la misma forma |
| Lo mismo, en forma cerrada para DP, y su tangente | Duretz, de Borst y Le Pourhiet (2019), ecs. (15) y (18), págs. 5–6: Δλ = F(σ_trial) / (G + K sin φ sin ψ + η^vp/Δt + H); η^vp/Δt entra en el denominador **igual que H** | DP de consistencia, deformación plana. Sin vértice. Su (A1) escala todo σ_trial, en contra de (A3): **errata**, no se usa | Con fuente para DP |
| El modelo y su integración implícita | de Souza Neto et al. (2008), cap. 11: Box 11.5, pág. 457; Remark 11.3, pág. 456 (el estado queda fuera de la superficie); ec. (11.97), pág. 466, que con ϵ = 1 es Φ = (μσ_y/Δt) Δγ; Remark 11.4, pág. 462 (con Δt → ∞ recupera el retorno sin viscosidad); relajación en un punto, ec. (11.33), pág. 445 | Solo von Mises, una superficie. La pág. 466 dice «μ → ∞ (vanishing viscosity)»: **errata**, es μ → 0 | Con fuente para un punto y una superficie |
| **Un término viscoso por mecanismo** en las aristas (y en los planos de Rankine del corte) | — | El único análogo es el de los monocristales: de Souza Neto, ecs. (16.91)–(16.92), pág. 724, un γ̇ por superficie | **Sin fuente para Mohr-Coulomb** (D16) |
| El vértice con ψ = 0 | — | Ninguna fuente lo da con viscosidad | **Sin fuente: no se programa** (D16) |
| **La relajación a carga constante hasta el estado no viscoso** | Griffiths y Lane (1999), págs. 389 y 391: «the visco-plastic algorithm (Perzyna, 1966; Zienkiewicz & Cormeau, 1974)», MC con ψ = 0. Si no converge en el máximo de iteraciones, «no stress distribution can be found that is simultaneously able to satisfy both the Mohr–Coulomb failure criterion and global equilibrium». Crisfield (1991), pág. 152: la viscoplasticidad con «pseudo-time» para la plasticidad independiente del tiempo. Farnsworth (2015), apéndice A: el código del Program 6.4 de Smith y Griffiths, explícito, con la carga constante | **Nadie lo enuncia en prosa**. La fuente primaria, Zienkiewicz y Cormeau (1974), no está | **Sin fuente leída del método.** Se sustituye por una identidad de cierre (D18) |
| El umbral de η̄ para la elipticidad | Vermeer y de Borst (1984), ec. (8.7): h_c = E (sin φ − sin ψ)² / (16 (1 − ν²)). En el retorno del plano principal del motor, η̄ suma en el denominador lo mismo que 4h en la familia con endurecimiento de `test_nonassociated_v0016` (identidad de las propias ecuaciones; Duretz, ec. 18, lo muestra igual sobre la página) | Ninguna fuente elige η por elipticidad: Hageman y Duretz lo eligen por experimentos numéricos. η̄_c = 4 h_c = 0.156 G en el caso 002, lo medido en el prototipo | **Umbral derivado, no elegido por una fuente** (D17) |
| Lo que la viscosidad no arregla | Hageman (2021), pág. 2; de Borst y Duretz (2020), págs. 10 y 12; de Borst et al. (1993), pág. 117: en cuasiestático la regularización es débil y desaparece en el límite sin viscosidad | El estado relajado vuelve al problema mal planteado: **no es único** | Confirma «Fuera de alcance» |
| La cota de la carga de colapso no asociada | **Yu (2006), §4.5.5 (a), págs. 59–60**, el teorema de Radenkovic: «The collapse load … for a structure made of an associated material is an upper bound for the collapse load of the structure made of a non-associated material obeying the same yield criterion». La prueba: el campo de tensiones del no asociado es estáticamente admisible para el asociado | Nuevo | Con fuente: la base de RF-11 y del SSR (D20, D21) |
| La no unicidad del factor del SSR | Sysala et al. (2021), págs. 2, 18 y 19, y su tabla 1: con ψ = 0 «cannot be uniquely determined». Dhauri (2025), pág. 30: con ψ = 0 el factor baja un 8.5 % al refinar (remedio: Davis, no viscosidad) | — | Confirma «Fuera de alcance» |

**Por conseguir**, por orden de utilidad, todas de pago o sin copia aquí:
1. Rosati y Valoroso (2004), «A return map algorithm for general isotropic elasto/visco-plastic
   materials in principal space», *Int. J. Numer. Methods Eng.* 60. Citada por Clausen (2007): es la
   fuente natural de las aristas.
2. Simo, Kennedy y Govindjee (1988), «Non-smooth multisurface plasticity and viscoplasticity»,
   *Int. J. Numer. Methods Eng.* 26, 2161–2185 (cita de memoria, por comprobar).
3. Zienkiewicz, Humpheson y Lewis (1975), *Géotechnique* 25(4), ya en «Por conseguir (spec 009)»:
   viscoplasticidad de Mohr-Coulomb asociada y no asociada.
4. Zienkiewicz y Cormeau (1974).
5. Smith y Griffiths, *Programming the Finite Element Method*, cap. 6: el algoritmo del Program 6.4
   con su paso crítico.

Van Langen y Vermeer (1990) y Krabbenhoft et al. (2012) siguen sin conseguirse; ya no hacen falta
para lo que se propone.

### Anomalías encontradas (regla 6), sin corregir

1. **La numeración que traía el encargo**, «D1–D8 son del solver», no es la de la spec: D9 a D12 ya
   existen (el bucle a Rust, Newton modificado, la rama y la variante NumPy). Las nuevas empiezan en
   D13.
2. **La fila de validación «Variante (b) del caso 008» no puede probar RF-11**: es Tresca (ψ = φ =
   0), asociado, y por RF-12 el camino regularizado no entra nunca. Para RF-11 hace falta forzar el
   camino o un caso no asociado por encima del colapso (D20).
3. **Las fuentes que la spec da por leídas para el retorno** (Hageman, Duretz) son de Drucker-Prager,
   y la de Hageman es dinámica. Ninguna da el umbral de η ni la relajación. Además, hay dos erratas
   en las fuentes: de Souza Neto, pág. 466, y Duretz, ec. (A1).
4. **El aviso de la 008 no dice «puede no converger»**, que RF-14 pedía. El del SSR sí lo dice.
5. **Los valores por defecto del modelo son ψ = 0 y m_g = 0**: «siempre que ψ < φ» sería casi
   siempre. Pesa en D14.
6. **La meseta de los casos 009, 013 y 014 se midió con los ajustes de los estudios** (25 iteraciones
   y tolerancia 1e-10), no con los del programa (50 y 1e-7). Con 50 iteraciones, la zapata del 008
   con h0 = 0.125 sí llegó (v0.0.16). Puede ser en parte cosa de ajustes (D26).
7. **Cabeceras desfasadas**:
   - los `caso.md` del 016 al 021 siguen «escrito antes de medir… `PENDING`», con los resultados ya en
     su `esperado.json`;
   - el `caso.md` del 019 no recoge el hallazgo con ψ = 0, que solo está en su `esperado.json`;
   - fuera del repositorio, `00_INDICE.md` dice PENDIENTE en todas las filas, y VER-STR-05 no nombra
     el caso 013 y sigue pidiendo el Mohr-Coulomb en el modelo.
8. **No hay test del aviso de Hoek-Brown con m_g < m_b** (el de MC sí lo tiene).

### Lo que le deja la 009: qué se puede pedir y qué no

**Se puede pedir**, cada cosa con su razón externa:
- **Lo que converge hoy, igual**: las pruebas que convergen sin el camino dan los mismos bits, y con
  la misma secuencia de pruebas el factor no baja, F_nuevo ≥ F_hoy. Es una identidad: el camino
  solo entra donde hoy se para.
- **El factor no pasa del asociado en la misma malla**, F(ψ < φ) ≤ F(ψ = φ). Es el teorema de
  Radenkovic (Yu 2006, §4.5.5). En la malla discreta vale el mismo argumento de Yu, porque el campo
  convergido es admisible en los puntos de Gauss y está en equilibrio discreto. Ese traslado a la
  malla es razonamiento propio, y por eso va con margen.
- **Una prueba por encima del asociado sigue sin converger** (RF-11 en el SSR, por el mismo teorema).
- **Una comparación**, no una validación: el 019 con ψ = 0 frente a 1.35, el resultado publicado de
  Griffiths y Lane con su algoritmo viscoplástico. Es el mismo método en otra malla y con otro
  elemento, así que lleva una tolerancia escrita antes de medir (D21).
- **La dependencia de la malla, medida y dicha** (019 con H/20 y H/40; Tschuchnigg con 2, 1 y 0.5 m),
  sin criterio.

**No se puede pedir**:
- un factor único o independiente de la malla (Sysala 2021, Dhauri 2025, y lo que dicen las fuentes
  de la viscosidad en cuasiestático);
- acertar los números de Tschuchnigg con ψ = 0, que Sysala da como no únicos;
- las reglas de Davis, que son otro modelo y otra spec.

### La meseta con flujo asociado (D26)

Las zapatas en faja con mallas finas no llegan a su última fase: los casos 008 y 009 con h0 =
0.125 m, el 013 con h = 0.25 y 0.125 m y el 014 con 0.125 m. **No es la causa de esta parte**: son
asociadas (det Q ≥ 0), la tangente no es singular (su menor valor singular es del 2.4 al 3.8 % del
elástico), los incrementos toman de 14 a 33 iteraciones y se acaban las particiones (v0.0.16).
RF-12 deja el flujo asociado como está, y **no hay remedio con fuente**: la rigidez añadida de
Clausen (2007, cap. 8) es para flujo asociado, pero él mismo dice que «requires further work».

### Decisiones (aprobadas por la propietaria el 2026-12-06)

| # | Duda | Decisión (la recomendada) | Por qué y fuente | Alternativas |
|---|---|---|---|---|
| D13 | Alcance de esta parte | RF-9 a RF-15 con lo que digan D14–D25, más el diagnóstico de D26 si se aprueba. El solver (RF-1 a RF-8) queda como está | — | — |
| D14 | Cuándo entra el camino regularizado | **Solo cuando el camino normal no converge** (agotadas las particiones), en una fase con algún material no asociado de una ley que lo admite (D15). Un ajuste del modelo lo apaga; por defecto, encendido | Todo lo que hoy converge da los mismos bits (RF-12 ampliado a ψ < φ). Con ψ = 0 por defecto, «siempre» cambiaría casi todos los resultados plásticos del programa y obligaría a medir otra vez los casos 002 a 023 | (b) Siempre que ψ < φ: un solo camino, y en el 002 de 8 × 32 la dependencia de los escalones baja de 1.0 a 0.14 %, pero mueve todo. (c) Solo a elección del usuario, apagado por defecto: no resuelve lo que hoy se para |
| D15 | Qué leyes | **Mohr-Coulomb** (sin corte y con corte a tracción; deformación plana y axisimetría, porque el retorno es el mismo) **y Drucker-Prager**. Fuera, con su mensaje: **Hoek-Brown** y **los materiales con caída frágil**. Una fase que los necesita sigue sin converger, como hoy | DP tiene fuente directa (Duretz 15 y 18). El plano principal de MC tiene la misma ecuación. HB devuelve por Newton sin fuente viscosa, y en el SSR ya está fuera (009, D9). La caída frágil tiene su propio bucle (D5 bis), y mezclarlo con la relajación no tiene fuente ni caso | Incluir HB, porque su m_g = 0 por defecto hace que lo necesite: mismo tratamiento que las aristas de MC, sin fuente |
| D16 | La ecuación del retorno | En cada superficie activa k, **Φ_k(σ) = η̄ Δγ_k**, con η̄ = η/Δt en unidades de tensión y la Φ del motor. η̄ = 0 es el código de hoy, bit a bit. **Sin fuente para MC**: las aristas y los planos de Rankine llevan un término por mecanismo (el único análogo es de Souza Neto, ecs. 16.91–16.92), y así se dice en el código y con el resultado. **El vértice con ψ = 0 sigue rechazado.** La proyección de las pruebas del SSR (009, D4) va siempre con η̄ = 0 | Plano principal y cono: Hageman (17b), Duretz (15), de Souza Neto (11.97). El estado final no depende de cómo se trate la arista, porque se comprueba contra el modelo sin viscosidad (D18) | (b) Esperar a Rosati y Valoroso (2004) o a Simo et al. (1988) antes de programar las aristas. (c) No programarlas: el camino no serviría, porque en el 002 hay 56 puntos en la arista |
| D17 | El valor de η̄ | Por material, **η̄ = κ · η̄_c**, con η̄_c = 4 h_c = E (sin φ − sin ψ)² / (4 (1 − ν²)). Con ψ = φ es 0. κ sale del estudio (D19). El mismo η̄ al cargar y al relajar: Δt es un pseudotiempo y el modelo no depende de la velocidad. Para DP, la misma fórmula con los c, φ y ψ de Mohr-Coulomb a los que se ajusta el cono, como aproximación que el estudio comprueba con el tensor acústico | Vermeer y de Borst (1984), ec. (8.7). Que η̄ ≡ 4h en el plano principal es una identidad de las ecuaciones del motor (Duretz, ec. 18). Con κ ≥ 1 cada incremento es elíptico en el plano principal (medido: 0.156 G) | (b) η̄ = κ G fijo (el prototipo usó 0.2 G): más simple, pero ψ cerca de φ recibiría la misma viscosidad que ψ = 0 |
| D18 | Qué es converger por ese camino (RF-9, RF-11) | Tres pasos: (1) **cargar** la fase con η̄, cada incremento a la tolerancia de la fase, con sus particiones y su búsqueda lineal; (2) **relajar**, con incrementos a carga constante; (3) **cerrar**: una actualización con du = 0 y las leyes sin viscosidad deja el residuo por debajo de la tolerancia de la fase *(G3, 2026-12-07: la cota ε_r de la sobretensión no movía el número y se quitó; la sobretensión solo se dice)*, es decir, el estado está en equilibrio y es admisible para el modelo sin viscosidad. *(Corregido el 2026-12-07 con el hallazgo de la E4, OK de la propietaria)*: no es el estado que daría el retorno sin viscosidad de un paso en los puntos que cambian de región al relajar; su deformación plástica sigue las superficies por las que pasaron. El desvío crece con η̄ y tiende a cero con η̄ → 0 (de Souza Neto 2008, Remark 11.4; `CHANGELOG_v0.0.35.md`, E4). Con N_r pasos de relajación agotados, la fase no converge (007, D2): `reached` es hasta dónde llegó el camino normal, y el error da la tendencia de la sobretensión (si baja o se estanca). La fase siguiente parte del estado relajado | Griffiths y Lane (1999), pág. 391: la no convergencia en el máximo de iteraciones como rotura. Las dos condiciones: la duda del borrador. El paso (3) sustituye a la fuente que falta de la relajación (D16). Las fuentes avisan de que el estado no es único, y no se pide | Solo la sobretensión, sin el cierre: no demostraría que el estado es del modelo sin viscosidad |
| D19 | Los valores por defecto (regla 12) | Un estudio con su protocolo **escrito en el changelog antes de medir**, como en la 007 (T7). Candidatos: κ ∈ {1.25, 2, 5}, ε_r ∈ {1e-4, 1e-5, 1e-6} y N_r ∈ {100, 300, 1000}. Casos: anillo de 16 × 48, 002 de 16 × 64 y 002 de 8 × 32 con el camino forzado (la medida de los escalones), todos con ψ = 0, y los dos de RF-11 (D20). Criterios, en orden: (1) RF-10 en tolerancia; (2) el cierre de D18; (3) RF-11 no converge; (4) el menor número de iteraciones. ε_r: el mayor que cumple, entre 100 (como 007, D1). N_r: el menor del barrido que cumple. *(Añadido el 2026-12-07, OK de la propietaria)*: **se mide también el desvío de la E4** con cada κ, en un punto (frente a la corrección plástica sin viscosidad) y en cada caso (cuántos puntos cambian de región al relajar). Se dice con el resultado del estudio. *(Resultado, G3, 2026-12-07, decidido con la documentación por encargo de la propietaria: κ = 1.25; ε_r fuera, porque no mueve el número; N_r = 1000, el tope de Griffiths y Lane 1999, pág. 391, en lugar del 100 que daba la regla del protocolo, porque sus casos están lejos del colapso y cerca de él «the algorithm has to work harder»)* | Ninguna fuente da los valores: Hageman y Duretz los eligen por experimentos | — |
| D20 | Casos, tolerancias e identidades, escritos antes de medir | **RF-10**: el 002 con ψ = 0 en 16 × 64, u_r(a) con la medida y el 2 % del caso, y el anillo de 21 m en 16 × 48, el 2 % frente a su solución exacta (spec 001). Van como tests y en el banco, **sin tocar el `esperado.json` del 002**, cuya malla con ψ = 0 sigue siendo 8 × 32. **RF-11**: (a) *(sustituida en la G3: el 008 es Tresca y su η̄ es 0)* la geometría de la variante (b) del 008 con el material del caso 009 y ψ = 0, a 1.10 N_c c, no converge (C4'); (b) la presión del 017 con ψ = 0: una prueba a 1.05 F del asociado en la misma malla no converge (Radenkovic). **RF-12**: con η̄ = 0, cada región de MC y DP da los mismos bits en las dos variantes; la suite y el banco (casos 001 a 023, el 022 y el 023 con agua) dan los mismos bits. **RF-15**, en un punto de Gauss: el plano y el cono cumplen Φ = η̄ Δγ y la tangente de Duretz (18) con H = 0; la tangente coincide con la derivada numérica; la relajación con deformación fija baja la sobretensión según su ecuación y, **si el punto no cambia de región**, termina en el retorno sin viscosidad del mismo trial (identidad con el retorno ya validado); si cambia, en otro estado admisible (*corregido el 2026-12-07*, hallazgo de la E4); el tensor acústico da det Q ≥ 0 con η̄ ≥ η̄_c y negativo por debajo; Python y Rust iguales (ADR-0001). **Agua**: un modelo con ψ = 0 y presión que necesita el camino cierra con el equilibrio de las totales y σ′ admisible | Las fuentes de cada fila, arriba. «Cambiar la malla de un caso es cambiar el caso» (regla 9) | Añadir al 002 una variante «16 × 64 por el camino regularizado» en su `esperado.json`: decisión de la propietaria |
| D21 | El SSR | El mismo camino en cada prueba, con la regla de D14 y la proyección sin viscosidad. Se pide lo de «Lo que le deja la 009»: los mismos bits donde hoy converge; F_hoy ≤ F ≤ F_asociado en la misma malla; **el 019 con ψ = 0 y H/20 como comparación** frente a 1.35 de Griffiths y Lane, con **un 5 %** escrito antes de medir; con H/40 y en Tschuchnigg, medido y dicho sin criterio. El coste, en el banco | Yu (2006); Griffiths y Lane (1999); Sysala et al. (2021) | (b) El camino fuera del SSR: el factor con ψ < φ seguiría como hoy, con su aviso |
| D22 | Lo que va con el resultado (RF-13, regla 12) | Para cada fase y cada prueba del SSR: si se resolvió por el camino, η̄ y κ de cada material, los pasos de relajación, la sobretensión final y el residuo del cierre. Va en el `.h5`, en «Lo que decide el resultado», en el informe y en la interpretación, todo con `tr()`. Los ajustes (encendido, κ, ε_r, N_r) van en la sección `solver` del modelo, en `analysis_configure` y en Análisis → Ajustes del cálculo (regla 3), cada uno con su test que mueve el número (regla 7). **El aviso de la 008 se completa**: «puede no converger; si el camino normal no converge, se resuelve por el regularizado, sin viscosidad al final» | Reglas 2, 3, 7 y 12 | — |
| D23 | Los tests que cambian a propósito | `solve_stage` recibe el camino como argumento (por defecto, apagado en el motor); `Stage` lo lleva encendido y el análisis lo pasa. Así los tests que llaman a `solve_stage` con ψ = 0 (`test_stage_loop_v0016`, `test_line_search_v0016` y el hallazgo de `test_nonassociated_v0016`) siguen probando el camino normal sin cambiar. `test_nonassociated_v0016` **cambia a propósito**: el hallazgo se queda «sin el camino», y se añade que con él las dos mallas convergen en tolerancia | Regla 11: el motor recibe sus ajustes, como los demás de la 007 | Camino encendido también en el motor: habría que reescribir esos tres archivos |
| D24 | Partes, versiones y rama | **E** (v0.0.35, `main`): las leyes MC y DP de la referencia con η̄, la columna de la tabla y las pruebas en un punto (regla 8); la variante Rust **rechaza η̄ > 0** con un error claro desde `compiled.py`. **F** (v0.0.36, **rama `dev/011-viscoso`**): lo mismo en `rust/src/mohr_coulomb.rs`, `drucker_prager.rs` y `lib.rs`, la identidad, la CI en las tres plataformas y el congelado; la fusiona la propietaria. **G** (v0.0.37, `main`): el camino en `solve_stage`, el estudio de D19, RF-10, RF-11, RF-12 y el agua, `test_nonassociated` y `docs/motor/convergencia.md`. **H** (v0.0.38): el modelo, el archivo, las operaciones, la ventana, el resultado, el informe y la ayuda. **I** (v0.0.39): el SSR (D21) en el banco y el cierre. Si sale D26, su diagnóstico va en G | **Rust, porque**: el motor por defecto es Rust; el camino cuesta de 2.5 a 9 veces las iteraciones; con la referencia el prototipo tardaba de 100 a 260 s por cálculo, inservible para el SSR; y ADR-0001 pide que las dos variantes den lo mismo. Lo que se toca es el retorno de cada ley y la lectura de la fila | (b) Todo en `main`, mirando la CI después de cada push: un rojo en macOS rompe también la CI de OGR-Core, que corre esta suite. (c) Toda la parte en la rama: una rama larga, contra «rama corta» |
| D25 | El nombre | «Rendimiento y robustez del bucle global», solo el título; la carpeta no cambia | La duda del borrador | Dejarlo |
| D26 | La meseta con flujo asociado | **Entra solo como diagnóstico, sin código**, en la parte G: los casos 009 (0.125), 013 (0.25 y 0.125) y 014 (0.125) con los ajustes del programa (50 iteraciones, 1e-7, 4 particiones), y con 8 particiones. Si llegan, el hallazgo es de ajustes, y cualquier cambio de un caso lo decide la propietaria. Si no, queda como hallazgo aceptado en `convergencia.md`, para una spec propia cuando haya fuente | Anomalía 6: no se ha medido con los ajustes del programa. Es asociado (RF-12), y no hay remedio con fuente | (b) No entra: hallazgo aceptado tal como está. (c) Entra con remedio, el camino regularizado forzado también con flujo asociado: va contra RF-12 y no tiene fuente |

Lo que cubre cada duda abierta de la ampliación:
- «Orden»: ya decidida.
- «Cuándo entra»: D14.
- «Los valores»: D17 y D19.
- «Qué es converger»: D18.
- «Sin las fuentes»: D16 y D18; la propuesta es que basten la identidad de cierre y las pruebas en un
  punto.
- «El nombre»: D25.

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

Marcados el 2026-12-07, al terminar la parte I; la propietaria cierra la spec.

- [x] Medidas A/B anotadas con sus controles y la decisión de la propietaria con ellas delante
      (v0.0.29: `faer` ×2.5 frente a SuperLU)
- [x] Identidades en verde y casos de validación dentro de su tolerancia (v0.0.29 con `faer`;
      v0.0.37, G4, el banco RF-12 con el camino: 13 de 13, los mismos números)
- [x] Licencias de las dependencias nuevas comprobadas y aceptadas (`faer`, MIT; arriba, la
      revisión del 2026-12-05)
- [x] Ruedas y congelado en las tres plataformas (v0.0.29, la CI de la rama; v0.0.36, la de
      `dev/011-viscoso`)
- [x] Changelog registrando qué se encontró (v0.0.29 y v0.0.35 a v0.0.39)
- [x] (ampliación) Los dos casos de RF-8 de la spec 007 dentro de su tolerancia, y
      `tests/test_nonassociated_v0016.py` cambiado a propósito (v0.0.37, G4)
- [x] (ampliación) El retorno con el término viscoso probado en un punto de Gauss contra su fuente
      (v0.0.35, E1 a E4; en Rust, v0.0.36)
- [x] (ampliación) Una fase por encima del colapso sigue sin converger (v0.0.37, G4: C4' y el 017
      con ψ = 0 por encima de su factor asociado)
- [x] (ampliación) Con flujo asociado y en elasticidad, los mismos resultados bit a bit (v0.0.37,
      G2 y G4; en el SSR, v0.0.39, I1)
- [x] (ampliación) Valores por defecto del camino regularizado fijados por su estudio, con el
      protocolo escrito antes de medir, y mostrados con el resultado (v0.0.37, G1 y G3; v0.0.38, H)
- [x] (ampliación) El aviso de ψ < φ, con su traducción (v0.0.38, H2; en el SSR, el resultado dice
      qué pruebas fueron por el camino, v0.0.39, I1)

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
