# Spec 045 — Las leyes de Python a Rust

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. Es la spec 045 del plan de cierre
> (`spec/plan-de-cierre.md`, §1, «Las leyes de Python a Rust (rama `dev/…`)»). Recoge 5 entradas de
> `spec/pendientes.md`:
> - [020-01](../../pendientes.md#p-020-01), la curva potencial (tipo 4);
> - [022-07](../../pendientes.md#p-022-07), la elástica anisótropa (tipo 5) y Duncan-Chang (tipo 6);
> - [023-05](../../pendientes.md#p-023-05), Cam-Clay modificado (tipo 7);
> - [024-05](../../pendientes.md#p-024-05), el endurecimiento y ablandamiento (tipo 8) y la tabla;
> - [025-05](../../pendientes.md#p-025-05), la roca diaclasada (tipo 9).
>
> Hardening Soil (tipo 10, [026-05](../../pendientes.md#p-026-05)) no es de esta spec: va en la 046, después de
> HS-Small. Ningún REP de la reproducción de los ejemplos del programa de referencia es de esta spec; la
> reproducción (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio) cita 020-01 por la
> lentitud de la curva potencial en `VER-SLP-31`.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: solo lo caducado (la ruta, las versiones
> y «Lo que hay hoy», a revisar al abrir). La reproducción terminada no trae dato nuevo para esta spec.
>
> **Las decisiones de fondo**, para revisar primero: **D2** (la tabla: 16 columnas por punto más un vector
> aparte para las tablas y las familias, en lugar de ensancharla para todo), **D4** (el orden de las leyes),
> **D6** (Brent en Rust), **D9** (rama `dev/…` o `main`) y **D10** (empezar después de la 038).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178. Entre medias
solo han entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo pasa a
`ogr-core` v0.2.36, el mismo que fija OGR Slip2D); nada de aquí depende del núcleo. Se vuelve a mirar al abrir.

- **Siete leyes solo en Python**: `engine/interface.py`, `PYTHON_ONLY` = tipos 4 a 10 (`POWER_CURVE`,
  `ANISOTROPIC`, `DUNCAN_CHANG`, `CAM_CLAY`, `STRAIN_HARDENING`, `JOINTED_ROCK`, `HARDENING_SOIL`).
  - `engine/compiled.py`, `RustVariant.prepare`: si alguna fila de la tabla es de `PYTHON_ONLY`, **la fase
    entera** la integra la referencia (`REFERENCE.prepare(g)`). La variante de Rust coincide entonces con la
    referencia a 1e-10, no bit a bit (020-01).
  - El usuario lo ve en el diálogo de materiales (`gui/dialogs/materials.py`: seis notas «It is integrated by
    the reference in Python, also with the Rust engine: slower») y en el informe (`model/report_messages.py`:
    «integrated by the reference in Python, also when the engine is Rust»).
- **Rust** (`rust/src/`, 2112 líneas): solo el elástico (0), Mohr-Coulomb (1), Drucker-Prager (2) y
  Hoek-Brown (3), en `lib.rs` (`integrate_point`, `integrate_plane_strain`, `integrate_axisymmetric`).
  - **Hallazgo**: `lib.rs` no comprueba el tipo. Un tipo que no es 0, 2 ni 3 cae en `mohr_coulomb_at` y se
    integra como Mohr-Coulomb. Hoy no pasa porque `compiled.py` desvía antes los de `PYTHON_ONLY`, pero un
    tipo nuevo olvidado en esa tupla se calcularía mal y sin aviso.
- **La tabla de materiales**: `interface.MATERIAL_WIDTH = 16` por punto (el tipo, E, ν, los parámetros de la
  ley y, en la última, la viscosidad de la 011, D16). `lib.rs` tiene su `WIDTH = 16` y `check_width` rechaza
  otro ancho.
  - Lo que ocupa cada ley hoy (tipo más columnas): la curva potencial 1 + 6, la anisótropa 1 + 8,
    Duncan-Chang 1 + 12, Cam-Clay 1 + 9, el endurecimiento 1 + 10, la roca diaclasada 1 + 13 y Hardening Soil
    1 + 14. **Todas caben en 16.**
  - Lo que no cabe viaja aparte, en `Geometry.laws` (el objeto de la ley): la tabla del endurecimiento (024,
    D24; hasta `MAX_ROWS = 50` filas de (κ, φ, c), 150 números) y las familias de la roca diaclasada (025, D13;
    hasta `MAX_FAMILIES = 3`, cada una con su ángulo y una ley de junta de `joint.JointLaw`).
  - **Hallazgo**: ensanchar la tabla por punto no basta para la 024. Una tabla de 50 filas pediría unas 166
    columnas en cada punto, con un coste de memoria que no se justifica (100 000 puntos: 133 MB frente a 13 MB).
    Lo que hace falta es otro sitio para la tabla y las familias (D2).
  - **El archivo de resultados** guarda la tabla de materiales (`results/store.py`, `_write_materials` y
    `_read_materials`): las familias van en un atributo JSON (`families`), y **la tabla de la 024 no se
    guarda**. Por eso una ley rehecha de su fila del archivo no integra (024-05).
- **Lo que piden las leyes que no está en Rust**:
  - la curva potencial usa `hoek_brown._solve` y `_tangent` (`power_curve.py`), que ya tienen su
    equivalente en `hoek_brown.rs`;
  - el endurecimiento y la roca diaclasada buscan una raíz con `scipy.optimize.brentq` (Brent);
  - la roca diaclasada usa `np.linalg.solve` y, como último recurso, `np.linalg.pinv` (025-06, cerrada como
    hallazgo aceptado), y las leyes de junta de `joint.py` (Lourenço 1996 y Barton-Bandis), que solo están en
    la referencia (015, D13);
  - el endurecimiento y Hardening Soil reusan funciones de `mohr_coulomb.py` (`_tangent`).
- **Los casos de estas leyes**: 055 (curva potencial; una hora por búsqueda, en el banco), 061 (anisótropa),
  062, 063 y 064 (Duncan-Chang; 063 y 064, hallazgos aceptados), 065 (Cam-Clay), 066 (endurecimiento) y 067
  (roca diaclasada). 022-07 cita solo 061 y 062.
- **La spec 038 cambia lo que hay que llevar**: el vértice de Mohr-Coulomb con ψ = 0 (D2, D3) y la esquina de
  las juntas (D5), en la referencia y en `mohr_coulomb.rs`; los pánicos (D9) y la versión del crate (D11). La
  curva potencial con r = 0 se niega hoy en el mismo vértice (020, D9; `VER-SLP-31` en la reproducción).

### Las fuentes

- **Ninguna fuente nueva para las leyes**: cada una ya tiene la suya en su spec cerrada (020 a 025), y la
  referencia en Python es el oráculo (AGENTS.md, «Stack»). Lo que se valida aquí es la **identidad** Rust =
  referencia (ADR-0001, criterio 1: 1e-10 en un punto y en una malla), y después los casos de cada ley con sus
  tolerancias de hoy.
- **El método de Brent**: Brent (1973), *Algorithms for Minimization without Derivatives*. **No está** en la
  bibliografía: por conseguir, o usar como descripción el código de `scipy.optimize.brentq` (BSD-3,
  compatible con AGPL), citándolo (D6).

### Decisiones

**Alcance**

- **D1. Las 5 entradas, una ley por parte**: los tipos 4 a 9 a `rust/`, con su identidad con la referencia.
  - El tipo 10 (Hardening Soil) va en la 046, que necesita esta infraestructura (D2) para HS-Small.
  - No entran el acoplamiento de la 019 (también solo en Python, y no es una ley), las juntas como elementos
    (015, D13: solo en la referencia) ni el retorno viscoso (011-01).

**La tabla (una sola vez)**

- **D2. La tabla por punto pasa de 16 a 24 columnas, y las tablas y las familias van en un vector aparte.**
  - **24 columnas** dan sitio a HS-Small (046), que necesita 1 + 16 parámetros + la viscosidad = 18, y dejan
    margen. La viscosidad sigue en la última (`VISCOSITY = MATERIAL_WIDTH - 1`).
  - **Un vector `law_data`** (float64, plano, uno por fase) con la tabla de cada ley de la 024 y las familias
    de cada roca diaclasada, y en una columna libre de su fila **dónde empieza y cuánto ocupa**. Rust lo
    recibe en `integrate` y `update`; las leyes 0 a 7 no lo leen.
  - **El archivo de resultados guarda el vector** junto a `materials`, y lee los archivos de 16 columnas y con
    el atributo `families` de antes: así una ley rehecha del archivo integra (024-05).
  - *Alternativa A*: ensanchar solo a 24 y seguir pasando tabla y familias en `Geometry.laws`. Entonces el
    endurecimiento y la roca diaclasada no podrían ir a Rust.
  - *Alternativa B*: una tabla por material (m filas) y un índice por punto. Es lo más limpio, pero cambia la
    interfaz de las tres variantes y todo lo que lee `Geometry.materials`.
- **D3. Rust rechaza un tipo que no conoce**, con el error de un punto que no se puede actualizar, en lugar de
  integrarlo como Mohr-Coulomb (hallazgo de arriba). Un test lo enseña con un tipo inventado.

**Las leyes**

- **D4. El orden, de lo simple a lo grande**, una parte por grupo:
  - **A**: la tabla (D2, D3) y la anisótropa (tipo 5), que es elástica y prueba la infraestructura;
  - **B**: la curva potencial (tipo 4), que reusa el Hoek-Brown de Rust y es la que más tiempo ahorra (055);
  - **C**: Cam-Clay (tipo 7) y Duncan-Chang (tipo 6);
  - **D**: el endurecimiento (tipo 8), con su tabla en `law_data`;
  - **E**: la roca diaclasada (tipo 9), con sus familias y las leyes de junta de `joint.py` en Rust.
  - *Alternativa*: primero la curva potencial, sola, por el caso 055.
- **D5. La identidad con la referencia**, ley a ley: la de ADR-0001 (1e-10 relativo en tensiones, tangentes y
  estados; en un punto, con una nube de pruebas en todas las regiones del retorno, y en una malla), en
  deformación plana y en axisimetría donde la ley la admite.
  - Las negativas de la referencia (vértice, ley rehecha sin tabla, parámetros fuera de rango) dan en Rust el
    mismo error del punto.
  - Lo que hoy prueba un test con «PYTHON_ONLY» pasa a probar la ley en las dos variantes.
- **D6. Brent en Rust**: la misma iteración que `scipy.optimize.brentq`, con sus tolerancias de hoy (`xtol`,
  `rtol`, `maxiter` de `strain_hardening.py:336` y `jointed_rock.py:494`), para que la identidad de D5 se
  cumpla.
  - **Hay que elegir la descripción**: Brent (1973), que no está y hay que conseguir, o el código de scipy
    (BSD-3), citado en el módulo. Recomiendo el de scipy, citado: es lo que la referencia ejecuta.
  - *Alternativa*: un método propio (bisección con secante) y la identidad a una tolerancia mayor, medida.
- **D7. La roca diaclasada en Rust necesita las leyes de junta** (Lourenço 1996, Barton-Bandis) como
  funciones de punto, y un `solve` 3 × 3 con su respaldo de pseudoinversa (`pinv`).
  - Solo la ley del plano, no el elemento de junta: los elementos de junta siguen en la referencia (015, D13).
  - La pseudoinversa, con la SVD de `faer` (ya dependencia, spec 011). Sin dependencias nuevas.

**La interfaz, la rama y el cierre**

- **D8. Lo que se ve**: las notas «slower» del diálogo de materiales y del informe se quitan ley a ley, cuando
  esa ley pase a Rust, con su traducción (regla 2). Cuando no quede ninguna en `PYTHON_ONLY` salvo Hardening
  Soil, la nota de la fase integrada por la referencia solo saldrá con él (regla 12).
- **D9. Dónde se hace.**
  - El plan de cierre la pone en una **rama `dev/045-leyes-en-rust`**, porque la suite de Windows no predice
    Linux ni macOS (AGENTS.md). Fusionada en `main` con la CI de las tres plataformas en verde.
  - Pero la 038 (D18) eligió `main` para `rust/`, y desde el 2026-12-16 basta la suite local sin mirar la CI.
  - **Recomiendo la rama**, por el tamaño (seis leyes) y porque es lo que aprobó el plan. Exige mirar la CI de
    la rama antes de fusionar.
  - *Alternativa*: `main`, parte a parte, como la 038.
- **D10. Empieza cuando la 038 esté cerrada**: lo que se lleva a Rust es la referencia ya corregida (el
  vértice, la esquina de las juntas, los pánicos, la versión del crate).
- **D11. Versiones**: una por parte (A a E) y una de cierre con los casos y el tiempo medido. Cada parte sube
  la versión del crate (038, D11) y recompila.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Regla nueva: **las versiones se numeran
    al abrir la spec, a partir de la que tenga `main` ese día** (hoy, v0.0.182). A es la v0.0.N, B la v0.0.N+1, y
    así hasta el cierre, F, la v0.0.N+5.
- **D12. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D.

## Contexto y objetivo

Seis leyes del motor existen solo en Python. Con una de ellas en el modelo, la fase entera se calcula en Python
aunque el usuario haya elegido Rust, y el diálogo se lo advierte con un «más lento». El caso 055, con la curva
potencial, tarda una hora por búsqueda del SSR. Llevar las seis a `rust/` quita esa diferencia sin cambiar
ningún número: la referencia en Python sigue siendo el oráculo, y Rust la tiene que repetir. De paso, la tabla
de materiales se ensancha una sola vez y deja sitio para HS-Small (046).

## Usuarios / actores

El ingeniero que usa una ley no lineal en un modelo grande o con el SSR; quien mantiene el motor; la sesión
de la 046, que parte de esta infraestructura.

## Historias de usuario

- H1: Como ingeniero quiero que un talud con la curva potencial se calcule a la velocidad de uno con
  Mohr-Coulomb.
- H2: Como ingeniero quiero el mismo número con el motor de Rust y con el de Python, ley a ley.
- H3: Como quien mantiene el motor quiero que un tipo de ley desconocido dé un error y no un Mohr-Coulomb.
- H4: Como ingeniero quiero reabrir los resultados de un modelo con una ley de tabla y que sus puntos se
  puedan volver a integrar.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA integra en Rust los tipos 4 a 9, con el mismo resultado que la referencia a 1e-10 (D5).
- RF-2: CUANDO una fase no tiene ningún material de `PYTHON_ONLY`, EL SISTEMA la calcula entera en Rust.
- RF-3: SI Rust recibe un tipo de ley que no conoce, ENTONCES EL SISTEMA da el error del punto, con su
  elemento y su punto (D3).
- RF-4: EL SISTEMA pasa la tabla del endurecimiento y las familias de la roca diaclasada a Rust en `law_data`
  (D2), y las guarda en el archivo de resultados.
- RF-5: CUANDO se abre un archivo de resultados de antes (16 columnas, `families` en un atributo), EL
  SISTEMA lo lee como hoy.
- RF-6: MIENTRAS una ley siga solo en Python, EL SISTEMA lo dice en el diálogo y en el informe; cuando pase a
  Rust, deja de decirlo (D8).

## Validación numérica

- **Identidad Rust = referencia** (ADR-0001, criterio 1), ley a ley: un punto con una nube de pruebas que
  recorre todas las regiones del retorno, y una malla pequeña; tensiones, tangentes, estados y modos, a 1e-10.
- **Los casos de cada ley**, calculados con Rust y con sus mallas y tolerancias de hoy (regla 9): 055, 061,
  062, 065, 066 y 067. Su referencia externa ya es la de su ficha. 063 y 064 siguen como hallazgos aceptados.
- **La regla 7**: un test enseña que una fase con, por ejemplo, la curva potencial ya no la integra la
  referencia (la variante que la calcula, en el resultado).
- No hay referencia externa nueva: no hace falta. Lo que se mide aparte es el tiempo (RNF).

## Requisitos no funcionales

- El caso 055 y los de las otras leyes, medidos antes y después con el equipo libre; la cifra va al changelog.
- Las tres plataformas en la CI de la rama (D9).
- Ninguna dependencia nueva en `Cargo.toml` (D7).

## Casos límite

- Una ley rehecha de su fila sin tabla ni familias: el mismo error en Rust que en la referencia.
- La tabla de 1 fila y la de 50; una roca con 0 y con 3 familias.
- La curva potencial con r = 0 en el vértice: lo que diga la referencia tras la 038.
- La axisimetría donde la ley la rechaza: el mismo rechazo.
- Un archivo de resultados de 16 columnas.
- NaN o infinito en la entrada: el error del punto (038, D9).

## Fuera de alcance

- Hardening Soil y HS-Small en Rust: spec 046.
- Los elementos de junta y el acoplamiento de la 019 en Rust.
- El retorno viscoso con más superficies (011-01): espera fuente.
- Cambiar cualquier ley: solo se traduce la referencia de hoy (la de después de la 038).

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] La identidad de las seis leyes a 1e-10; los casos 055, 061, 062, 065, 066 y 067 con Rust, dentro de
  tolerancia
- [ ] Todo texto nuevo o cambiado con traducción española
- [ ] La CI de la rama en verde en las tres plataformas, y la rama fusionada y borrada (D9)
- [ ] Las 5 entradas, marcadas en `spec/pendientes.md`; lo que quede, anotado
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D2: ¿24 columnas y `law_data`, o una de las alternativas?
- [NECESITA ACLARACIÓN] D6: ¿la Brent de scipy, citada, o conseguir Brent (1973)?
- [NECESITA ACLARACIÓN] D9: ¿rama `dev/…` con la CI, o `main` como la 038? La rama pide mirar la CI, que desde
  el 2026-12-16 no se mira salvo que ella lo pida.
