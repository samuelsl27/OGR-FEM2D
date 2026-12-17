# Tareas — Spec 011

> **Cerrada por la propietaria el 2026-12-07.** Todas las tareas hechas.

## La parte del solver (hecha)

> **Aprobadas por la propietaria el 2026-12-05** (`spec.md`, D1–D12;
> `plan.md`). Una tarea a la vez, cada una con la suite entera en verde y su commit.

## Paso A — en `main`, sin cambiar un bit

- [x] A1. **La medida de partida.** El método A/B de la spec 001 sobre la prueba del caso 017 con
  h = 0.25 y la del talud del caso 018 con h = 1 (D5), con el equipo sin carga y sus controles. Lo
  medido, en el changelog, **antes de cambiar nada**.

  *Hecho (2026-12-05)*: `poc/medida_solver.py`; 8.2 s y 12.1 s, válida.
- [x] A2. **Montar con un mapa** (D2). *Pasada al paso B el 2026-12-05* (decisión de la propietaria): SciPy suma los repetidos en un orden no reproducible, y el mapa no puede dar los mismos bits; va en B1, en Rust, con `faer`. Lo que decía: El mapa a la CSC de los grados libres, una vez por fase, y la
  suma en cada iteración.

  *Hecho cuando:* la matriz, las factorizaciones y los incrementos son bit a bit los de hoy en la
  suite y en las pruebas del SSR (test que compara los dos montajes en el mismo proceso); la A/B
  dice la ganancia. Mutaciones: el mapa sin los duplicados; el orden de la suma cambiado.
- [x] A3. **La rigidez elástica, una vez** (D3). Se guarda por geometría y por propiedades
  elásticas, para las pruebas del SSR.

  *Hecho cuando:* bit a bit como sin caché; otra geometría u otros E y ν no la reutilizan; la A/B
  dice la ganancia del SSR de los dos modelos de A1.

  *Hecho (2026-12-05)*: ×1.11 y ×1.13 por prueba, los mismos bits.

## Paso B — rama `dev/011-solver` (toca `rust/`)

- [x] B1. **`faer` en `rust/`** (D6): la dependencia (MIT, la versión fijada), el simbólico por
  patrón y la factorización numérica, y resolver; la rigidez elástica en Rust (D3); **y el montaje
  de la tangente con un mapa del patrón a la CSC de los grados libres (D2, desde la A2)**. Leer antes la
  documentación de `faer` sobre la reproducibilidad con hilos.

  *Hecho cuando:* resuelve lo que SuperLU en matrices simétricas y no simétricas de la suite, a la
  tolerancia de identidad; las ruedas se construyen en las tres plataformas.
- [x] B2. **La variante Rust lo usa** (`interface`, `compiled`); la referencia sigue con SuperLU.

  *Hecho cuando:* la identidad de D7 (las respuestas del SSR de la suite, los casos 005 a 015, las
  iteraciones contadas); los hilos, medidos (D8).

  *Hecho (2026-12-05, rama `dev/011-solver`)*: las mismas respuestas y factores; un hilo (los hilos no
  cambian bits, pero van más lentos); un NaN de `faer` ante una matriz singular, tratado como tangente
  singular.
- [x] B3. **La medida y la decisión** (D4). La A/B con el umbral fijado; lo medido, en el
  changelog y en ADR-0001. **La decide la propietaria con la medida delante**, y fusiona la rama si
  se adopta.

  *Hecho (2026-12-06)*: la propietaria eligió subir y fusionar si la CI pasaba. La primera CI dio
  un fallo en macOS, una carrera del test de la parada del SSR (arreglada, `CHANGELOG_v0.0.29.md`);
  la segunda, todo en verde. Fusionada en `main` y borrada la rama.

## La vuelta

- [x] C1. La 009, parte D, con el solver que quede. El plan de desarrollo y la fila de la 011, al
  día.

  *Hecho (2026-12-06)*: la parte D de la 009 se midió con `faer` (v0.0.30); el plan de desarrollo
  y la fila de la 011 dicen lo hecho, y lo que le deja la 009: con ψ = 0 el SSR no da un factor, y
  el coste de sus casos en el banco.

---

## La parte de robustez con ψ < φ

> **Aprobadas por la propietaria el 2026-12-06** (`spec.md`, D13–D26; `plan.md`, «La parte de
> robustez»). Una tarea a la vez, cada una con la suite entera en verde y su commit. Las anomalías,
> antes de corregirlas (regla 6).

### Parte E — el retorno viscoso en la referencia (v0.0.35, `main`, sin tocar `rust/`)

- [x] E1. **Mohr-Coulomb** (D16): η̄ en el plano principal, en las aristas y en los retornos del
  corte a tracción, y en sus tangentes, en deformación plana y en axisimetría. El parámetro de la
  ley vale 0 por defecto (la columna de la tabla, en la E3). Lo que no tiene fuente se dice en el
  docstring.

  *Hecho cuando:*
  - con η̄ = 0, cada región da los mismos bits que hoy, en el mismo proceso;
  - con η̄ > 0, cada superficie activa cumple Φ_k = η̄ Δγ_k con Δγ_k ≥ 0;
  - la tangente coincide con la derivada numérica;
  - el vértice con ψ = 0 sigue rechazado.

  Mutaciones: η̄ sumado dos veces, o en una sola superficie de la arista; la tangente sin η̄.

  *Hecho (2026-12-06, 21e44f3)*:
  - con η̄ = 0, 240 000 de 240 000 actualizaciones dan los mismos bits que la v0.0.34;
  - mutaciones, 6 de 6 cazadas;
  - dos defectos del primer borrador, corregidos: con viscosidad, el plano principal ya no acota a
    los demás; y la tangente de la esquina del corte necesita su juego de superficies.

  **Hallazgo**: algunos trials piden más superficies activas que sin viscosidad (los tres planos, o
  cuatro en la esquina del corte). No tienen fuente y se rechazan; lo mide la parte G
  (`CHANGELOG_v0.0.35.md`).
- [x] E2. **Drucker-Prager** (D16): η̄ en el retorno al cono y en su tangente.

  *Hecho cuando:*
  - con η̄ = 0, bit a bit;
  - con η̄ > 0, el Δγ de Duretz et al. (2019), ec. (15), y su tangente, ec. (18), con H = 0;
  - el vértice con ψ = 0, rechazado.

  *Hecho (2026-12-06)*: Δγ = Φ_trial / (G + K η η̄ + η_v), Duretz (15) con H = 0, y la A de la ec.
  (8.132) con el término (Duretz, ec. 18). Con η_v = 0, 180 000 de 180 000 bit a bit; mutaciones,
  4 de 4. El vértice con viscosidad, rechazado (sin fuente).
- [x] E3. **La columna y los rechazos** (D15):
  - `interface.MATERIAL_COLUMNS` documenta η̄;
  - Hoek-Brown y las leyes con caída frágil rechazan η̄ > 0 con su mensaje;
  - la variante de Rust lo rechaza desde `compiled.py` hasta la parte F.

  *Hecho cuando:* cada rechazo tiene su test.

  *Hecho (2026-12-06)*: la columna 15 (`interface.VISCOSITY`) para todas las leyes; los rechazos,
  con su mensaje (negativo, caída frágil, Hoek-Brown, Rust hasta la F, NumPy siempre); mutaciones,
  7 de 7.
- [x] E4. **El punto de Gauss** (regla 8; RF-15; D20):
  - la relajación con la deformación fija baja la sobretensión según la ecuación del retorno y
    termina en el retorno sin viscosidad del mismo trial, en el plano, en la arista y en el corte
    (*corregido*: si el punto no cambia de región; si cambia, en otro estado admisible, E4);
  - el tensor acústico da det Q ≥ 0 en todas las direcciones con η̄ ≥ η̄_c = 4 h_c, y negativo por
    debajo (Vermeer y de Borst 1984, ec. 8.7; amplía `test_nonassociated_v0016`).

  Cierre de la parte: el changelog v0.0.35 con lo que se encontró.

  *Hecho (2026-12-06)*: la relajación en el plano sigue su ecuación, y su límite continuo es el de
  la ec. (11.33); η̄ ≡ 4h, con el umbral de elipticidad en η̄_c = 4 h_c.

  **Hallazgo**: la relajación en un punto que cambia de región no termina en el retorno sin
  viscosidad, sino en otro estado admisible. El desvío crece con η̄ (hasta el 8 % de la corrección
  con 0.2 G sin corte). Queda para la propietaria (`CHANGELOG_v0.0.35.md`, E4). Versión 0.0.35.

### Parte F — Rust (v0.0.36, rama `dev/011-viscoso`)

- [x] F1. **Lo mismo en Rust**: `rust/src/mohr_coulomb.rs`, `drucker_prager.rs`, y la lectura de la
  columna en `lib.rs`. `compiled.py` deja de rechazar η̄ > 0.

  *Hecho cuando:*
  - E1 a E4 pasan también con la variante de Rust;
  - Rust y la referencia coinciden a la tolerancia de identidad (ADR-0001);
  - con η̄ = 0, los mismos bits que antes de la rama.

  *Hecho (2026-12-07)*: Rust frente a la referencia a 1e-10, con los mismos puntos rechazados, en
  más de 5000 puntos y en una fase. Con η̄ = 0, 25 de 25 nubes bit a bit frente al Rust de `main`.
  Mutaciones, 5 de 5.
- [x] F2. **La CI y la fusión**: las ruedas y el congelado en las tres plataformas, en verde. La
  propietaria fusiona la rama, y después se borra (en GitHub y en local).

  *Hecho (2026-12-07)*: el PR #4, el run 47715913538 todo en verde. Fusionada en `main` con el OK de
  la propietaria y borrada. Versión 0.0.36.

### Parte G — el camino en el bucle (v0.0.37, `main`)

- [x] G1. **El protocolo del estudio** (D19), escrito en el changelog **antes de medir**:
  - candidatos: κ ∈ {1.25, 2, 5}, ε_r ∈ {1e-4, 1e-5, 1e-6} y N_r ∈ {100, 300, 1000};
  - casos: el anillo de 16 × 48 y el 002 de 16 × 64 y de 8 × 32 con el camino forzado, todos con
    ψ = 0, y los dos de RF-11;
  - criterios, en orden: RF-10, el cierre, RF-11 y el coste;
  - la medida del desvío de la E4 con cada κ, en un punto y en cada caso (añadida el 2026-12-07);
  - la regla de cada valor.

  *Hecho (2026-12-07)*: en `CHANGELOG_v0.0.37.md`, «G1», antes de programar el camino y de medir;
  los casos C1 a C5, los candidatos barridos de uno en uno y los criterios en orden.
- [x] G2. **`solve_stage(…, regularized=None)`** (D14, D18, D23):
  - entra solo cuando el camino normal no converge, en una fase con un material no asociado de una
    ley que lo admite;
  - carga con η̄, relaja a carga constante y cierra con las leyes sin viscosidad;
  - con N_r agotado, la fase no converge, con `reached` del camino normal y la tendencia de la
    sobretensión;
  - el resultado dice el camino, η̄, κ, los pasos de relajación, la sobretensión final y el residuo
    del cierre;
  - el progreso y la parada valen durante la relajación (007, D10);
  - `project_start` siempre con η̄ = 0.

  *Hecho cuando:* sin el argumento, todo da los mismos bits. Mutaciones: el cierre quitado; la
  relajación sin límite; el camino también con flujo asociado; la proyección con η̄.

  *Hecho (2026-12-07)*: `march`, `Regularized`, `RegularizedRun`, el estado `relaxed`, el error
  normal con su porqué; por defecto apagado en `Stage`. Encontrado: la relajación va sin búsqueda
  lineal (s₀ es redondeo con la carga quieta). El anillo fino converge (0.199 % en el peor nudo).
  Mutaciones, 5 de 6 (la que sobrevive es equivalente).
- [x] G3. **El estudio y los valores por defecto** (D19): se corre el protocolo de G1 con Rust y el
  equipo sin carga (no a la vez que la suite). `Stage` lleva los valores elegidos y el camino
  encendido; `analysis` los pasa. Lo medido, en el changelog y en `docs/motor/convergencia.md`.

  *Hecho (2026-12-07)*: κ = 1.25, 1000 relajaciones (el tope de Griffiths y Lane 1999), ε_r fuera
  (no movía el número). C4 sustituida por C4' (el 008 es Tresca, η̄ = 0). Decidido con la
  documentación por encargo de la propietaria. El camino, encendido por defecto.
- [x] G4. **Los casos y las identidades** (D20):
  - RF-10: el 002 de 16 × 64 y el anillo de 21 m de 16 × 48, con ψ = 0 y el 2 % de cada uno, como
    tests y en el banco, sin tocar el `esperado.json` del 002;
  - RF-11: la variante (b) del 008 a 1.05 (2 + π) c con el camino forzado, y la presión del 017
    con ψ = 0 a 1.05 F_asociado de la misma malla: las dos no convergen;
  - RF-12: la suite y el banco, de los casos 001 a 023, dan los mismos bits;
  - el agua: un modelo con ψ = 0 y presión que necesita el camino cierra con el equilibrio de las
    totales;
  - `test_nonassociated_v0016`, cambiado a propósito: el hallazgo sigue «sin el camino», y con el
    camino las dos mallas convergen en tolerancia;
  - cada ajuste nuevo, con su test que mueve el número (regla 7).

  *Hecho (2026-12-07)*:
  - RF-10 en `test_nonassociated_v0016`, cambiado a propósito (el anillo y el 002 finos, en el 2 %);
  - RF-11 (C4' y el 017 con ψ = 0 por encima del asociado: no convergen, con la sobretensión
    constante) y el agua (el 023 con ψ = 0, en equilibrio en totales) en
    `test_regularized_cases_v0037`;
  - Drucker-Prager elíptico con el κ por defecto (lo que faltaba de la G3);
  - RF-12: el banco, 13 de 13, con los números de siempre;
  - mutaciones, 6 de 6.

  RF-10 va en la suite y no en el banco, porque no es un caso.
- [x] G5. **El diagnóstico de la meseta** (D26), sin código: los casos 009 (h0 = 0.125), 013 (0.25
  y 0.125) y 014 (0.125), con los ajustes del programa y con 8 particiones. Lo medido, en el
  changelog; si llegan, cualquier cambio de un caso lo decide la propietaria; si no, queda como
  hallazgo en `convergencia.md`.

  *Hecho (2026-12-07)*: con los ajustes del programa llegan el 014 con 0.125 m y el 013 con 0.25 m
  (este con 8 particiones), y el 009 con 0.125 m hasta 48 δe; el 013 con 0.125 m sigue sin llegar.
  Hallazgo en `convergencia.md`; el caso 013 no se toca (opción anotada para la propietaria).

  Cierre de la parte: el changelog v0.0.37.

### Parte H — el modelo y la interfaz (v0.0.38, `main`)

- [x] H1. **Los ajustes** (D22): el encendido, κ, ε_r y N_r, en la sección `solver` del
  `.ogrfem2d`, en `analysis_configure` (también en la línea de órdenes y en MCP) y en Análisis →
  Ajustes del cálculo (regla 3), con `tr()` y su traducción (regla 2). Documentados en
  `docs/modelo/formato.md` y `docs/operaciones/catalogo.md`.

  *Hecho (2026-12-07)*: `SolverSettings` con los tres; formato 6; `analysis_configure`; el grupo
  «Flujo no asociado» en Ajustes del cálculo; lo que decide el resultado con su fuente. Mutaciones,
  5 de 5.
- [x] H2. **El resultado** (D22, regla 12):
  - el camino de cada fase, con η̄, κ, la relajación, la sobretensión y el cierre, en el `.h5`, en
    «Lo que decide el resultado», en el informe, en la interpretación y en la ayuda;
  - el aviso de la 008 completado («puede no converger…»);
  - el test que faltaba del aviso de Hoek-Brown (anomalía 8).

  *Hecho (2026-12-07)*: el `.h5` (por fase y en `failed`), el informe, `results_get`, la
  interpretación, la ayuda; el aviso de la 008 completado, el de Hoek-Brown con su test, el del
  SSR. Mutaciones, 6 de 6. Versión 0.0.38.

  Cierre de la parte: el changelog v0.0.38.

### Parte I — el SSR y el cierre (v0.0.39, `main`)

- [x] I1. **El camino en el SSR** (D21), con la misma regla y la proyección sin viscosidad.

  *Hecho cuando:*
  - las pruebas que convergían dan los mismos bits;
  - F_hoy ≤ F ≤ F_asociado en la misma malla (Radenkovic, Yu 2006, §4.5.5);
  - una prueba por encima del asociado no converge.

  *Hecho (2026-12-07):* las pruebas ya tomaban los ajustes de su fase desde la v0.0.37; cada prueba
  dice ahora si fue por el camino, en la fila, el `.h5`, el informe, la operación y la
  interpretación. `tests/test_regularized_ssr_v0039.py`, 12 tests, 8 de 8 mutaciones atrapadas.
- [x] I2. **Las medidas** (D21), con los criterios escritos antes de medir:
  - el 019 con ψ = 0 y H/20, como comparación frente a 1.35 (Griffiths y Lane 1999) con un 5 %;
  - con H/40 y en el talud de Tschuchnigg, medido y dicho;
  - el coste en el banco;
  - el aviso del SSR con ψ < φ dice si alguna prueba usó el camino.

  *Hecho (2026-12-07):* el 019 con ψ = 0 da [1.35938, 1.36133] con H/20 (+0.69 %, cumple) y
  [1.34961, 1.35156] con H/40; Tschuchnigg 1.58, 1.50 y 1.25, con el camino parado en un retorno sin
  fuente (D16); el coste, hasta 24 veces; el banco, sin cambio (asociado). En el changelog v0.0.39.
- [x] I3. **El cierre**:
  - `docs/motor/convergencia.md` y `reduccion.md`;
  - el plan de desarrollo;
  - las fichas y su «Seguimiento»;
  - las cabeceras desfasadas de los `caso.md` del 016 al 021, y el hallazgo con ψ = 0 en el del
    019 (anomalía 7);
  - los criterios de finalización de `spec.md`;
  - el changelog v0.0.39.

  *Hecho (2026-12-07)*, salvo el estado de las filas de `00_INDICE.md`, que queda para la
  propietaria (changelog v0.0.39, I3). La propietaria cierra la spec.
