# Tareas — Spec 027, análisis probabilístico y de sensibilidad

> **Escritas el 2026-12-14** con D1–D26 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D26, y la fila de la 027 en `plan_de_desarrollo.md`;
  Rosenblueth (1975), anotada como no conseguida en `Referencias/Bibliografia/00_LEEME.md`.
- [x] T0b. **El caso 069 escrito antes de medir el programa** (D22): `caso.md` y `esperado.json`
  con la fuente, la tolerancia y su porqué; la referencia cerrada (`tests/_kirsch_069.py`).

## Parte A — v0.0.114: las variables, el muestreo y el cálculo

- [x] T1. **Las variables y el plan** (`model/statistics.py`, `Model.statistics`, la regla).

  *Hecho cuando:* los parámetros ofrecidos son los de D3 (y no los de un material sin usar ni los
  que no tienen valor); cada regla de D15 con su frase; las estimas puntuales dan la media y la
  desviación exactas de una lineal y la media exacta de x² (y no su varianza, 2σ⁴ menos); el plan
  de Monte Carlo y del hipercubo, el del núcleo con la semilla; la correlación de rangos aplicada;
  la sensibilidad con sus P puntos.
- [x] T2. **El cálculo** (`results/probabilistic.py`, `store`, `calculate`, el progreso).

  *Hecho cuando:* en un modelo pequeño, un plan con todas las muestras en la media (σ = 0 lo niega
  la regla: se da el plan al ejecutor) da cada muestra igual al base, bit a bit; 1 y 4 procesos,
  bit a bit; la misma semilla, los mismos
  números, otra semilla, otros; una muestra inválida y una que no converge, contadas con su porqué;
  las estimas puntuales sin un punto no dan la fase; el SSR por muestra y los dos PF; la
  cancelación; `/statistics` leído.
- [x] T3. **La sensibilidad y la medida del coste**: u ∝ 1/E y u ∝ γ; el cruce; el tiempo por
  muestra en el caso 005 y el umbral del aviso (D14).
- [x] T4. **Regla 7 y cierre de la parte A**: método, muestras, semilla, correlación, límites,
  σ, puntos y umbral mueven el número; `docs/resultados/formato.md`; el changelog, la versión
  0.0.114, la suite entera.

  *T1 a T4 hechas el 2026-12-14* (CHANGELOG_v0.0.114). Lo encontrado: Rosenblueth (1975) no se pudo
  bajar; la normal de P06 da 39.21 %, no 35.21 %; **`Calculated.path` es `None` en un cálculo
  `incomplete`** (un fallo de antes, rodeado y sin corregir, para su OK); el caso 005 tarda 20 s
  (el umbral de 200 cálculos); D18 revisada (el probabilístico también con el base incompleto).
  Mutaciones, 8 de 8.

## Parte B — v0.0.115: el archivo, la huella, las operaciones y la lectura

- [x] T5. **El archivo 23 y la huella** (`ogr_file`, `formato.md`, `fingerprint`).
- [x] T6. **Las operaciones** (`statistics_configure`, `random_variable_*`, `statistics_get`) y la
  lectura (`results_field` con `statistic`, las consultas, `results/statistics.py`).
- [x] T7. **El informe**; el changelog, la versión 0.0.115, la suite entera.

  *Hecho cuando:* un modelo con variables se guarda, se abre, se calcula por `analysis_run` y su
  resumen dice los dos PF con su método, las falladas y la semilla; la media dibujada de una
  magnitud es la del archivo.

## Parte C — v0.0.116: la ventana

- [x] T8. **El menú Statistics, sus diálogos, la estadística en la interpretación, el resumen y la
  sensibilidad**; la traducción; la lista por componente de la guía; el changelog, la versión
  0.0.116, la suite entera.

## Parte D — v0.0.117: el caso y el cierre

- [x] T9. **069**: la medida (A a C), el test.
- [x] T10. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-SLP-91` y `EJ-SEE-03`; el
  plan de desarrollo; el changelog, la versión 0.0.117, la suite entera.

  *T5 a T10 hechas el 2026-12-14* (CHANGELOG_v0.0.115 a v0.0.117): el archivo 23, la huella, las
  operaciones, la lectura y el informe; la ventana (el menú Statistics, sus dos diálogos, el
  estadístico en la interpretación, el resumen y la sensibilidad); **069 cumple** (A 0.366 % y
  0.388 %, B 0.372 % y 0.417 %, C 2.1·10⁻¹⁴, frente a 0.5 % y 10⁻⁹). Las partes B a D van en un
  commit, con la suite entera. Cerrada por la propietaria el 2026-12-14 («Si»), con D1–D26 aprobadas y los hallazgos
  aceptados; el fallo de `Calculated.path`, corregido en la v0.0.118.

## La ampliación (D27–D38), escrita el 2026-12-14

- [x] T11. **Spec, plan y tareas de la ampliación**, para el OK de la propietaria.
- [x] T11b. **069 (D) escrito antes de medir**: ρ = −0.5 entre σ1 y σ3, la referencia con la
  covarianza en `_kirsch_069.py`, su tolerancia (0.5 %) y su porqué.

### Parte E — v0.0.120: el motor

- [x] T12. **La correlación en las estimas puntuales y los pesos** (D27, D28).

  *Hecho cuando:* los pesos de la Fig. 1 y de la Fig. 2 (una ρ) exactos y su suma 1; la salida
  lineal con correlación exacta (la identidad con la covarianza); Welford con pesos igual a la ec. 1
  directa (10⁻¹²) y, sin pesos, los mismos bits que la v0.0.119; un vértice de peso 0 no se calcula.
- [x] T13. **La estadística de los soportes** (D29).

  *Hecho cuando:* un túnel revestido y bulonado da, por fase, la media y la desviación de N, V y M de
  cada viga y de N de cada barra, el mayor N y el porcentaje en el límite; las probabilidades.
- [x] T14. **Guardar las muestras y el archivo 24** (D33, D34): la carpeta, rehecha al calcular otra
  vez; la huella sin `keep_samples`; el changelog, la versión 0.0.120, la suite entera.

  *T12 a T14 hechas el 2026-12-14* (CHANGELOG_v0.0.120). D27–D38 aprobadas por la propietaria
  («si»). Mutaciones, 3 de 3.

### Parte F — v0.0.121: la lectura y las operaciones

- [x] T15. **μ + kσ y el rango ±3σ; la curva de error; los soportes; la muestra en las operaciones de
  resultados** (D29–D31, D33).
- [x] T16. **La exportación a CSV** (D32): la consulta estadística y las muestras, leídas de vuelta;
  el catálogo de operaciones; el changelog, la versión 0.0.121, la suite entera.

  *T15 y T16 hechas el 2026-12-14* (CHANGELOG_v0.0.121). Mutaciones, 2 de 2.

### Parte G — v0.0.122: la ventana

- [x] T17. **Los ajustes (guardar las muestras, el tamaño), μ + kσ, la muestra, la curva de error,
  las exportaciones y la estadística de revestimientos y bulones** (D35); la traducción; la lista por
  componente; el changelog, la versión 0.0.122, la suite entera.

  *T17 hecha el 2026-12-14* (CHANGELOG_v0.0.122).

### Parte H — v0.0.123: el caso y el cierre

- [x] T18. **069 (D)**: la medida y el test.
- [x] T19. **La identidad de los soportes** (D36).
- [x] T20. **Cierre**: «Los RF, uno a uno» de RF-16 a RF-21; el plan de desarrollo; el changelog, la
  versión 0.0.123, la suite entera.

  *T18 a T20 hechas el 2026-12-14* (CHANGELOG_v0.0.123): 069 (D) cumple (0.366 % y 0.404 % frente a
  0.5 %); la identidad de los soportes a 10⁻⁹. La ampliación, hecha; las partes F a H van en un
  commit, con la suite entera.

  **Cerrada por la propietaria el 2026-12-14** («cerramos la spec 27»): la CI de b2849a6 en verde en
  Linux y Windows (3.11 a 3.13) y en macOS con 3.12, los demás trabajos de macOS cancelados sin
  máquina, dados por buenos. La CI, partida por plataforma (`platform.yml`) en la rama corta
  `dev/ci-plataformas`, fusionada en `main` y borrada.

