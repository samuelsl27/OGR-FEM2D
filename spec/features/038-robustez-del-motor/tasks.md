# Tareas — Spec 038, robustez del motor

> **Escrito el 2026-12-17**, con D1–D20 de `spec.md` y el plan de `plan.md`.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, numeradas al abrir la spec
> (N, la siguiente a la de `main` ese día; spec D19), T33 con la tabla de EJ-UNS-01 y la tarea nueva T34 (D31,
> REP-31).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main` (o en la rama de D18), sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con el OK de la propietaria a D1–D20 (2026-12-17).
- [ ] T1. **El prototipo, sin tocar el motor**: `comprobaciones/prototipo_vertice.py` (ya escrito, sin correr), que, con la referencia parcheada
  en memoria, mide el 037 (la fase del peso con c′ = 0, y con el geosintético), el 054 con c = 0, STR-06 con
  desplazamiento impuesto, y c = 0 con σ_t = 0.
  - Cada uno con α = ∞ y con α = 15 000: si converge, iteraciones y solución.
  - Si algo no sale como dicen D2–D8, se para y se reporta (regla 6).

## Parte A — v0.0.N: el vértice y la esquina

- [ ] T2. El vértice con ψ = 0 en la referencia (D2), con sus tests de identidad (dSN 8.82–8.83).
- [ ] T3. La rigidez del vértice en la referencia (D3), con el test de α (regla 7).
- [ ] T4. Lo mismo en Rust (D2, D3), recompilado; las dos variantes, idénticas.
- [ ] T5. La esquina de la junta (D5), con su test.
- [ ] T6. El recuento de los puntos en el vértice sin dilatancia, en el resumen de la fase y en el informe (D2,
  RF-4), con su traducción.
- [ ] T7. STR-06 con desplazamiento impuesto (D7), con su test.
- [ ] T8. `docs/motor/convergencia.md` y `juntas.md`; el changelog; la suite; el commit.

## Parte B — v0.0.N+1: Rust sin pánicos

- [ ] T9. `total_cmp` y la entrada finita (D9, RF-5), con el test del NaN.
- [ ] T10. `catch_unwind` en `lib.rs` (D9, RF-6), con un test que fuerza un pánico de prueba (una función solo
  para tests, oculta).
- [ ] T11. La versión del crate y su test (D11); la regla, en AGENTS.md.
- [ ] T12. Las mutaciones (D12), si se aprueba la instalación: lista de supervivientes y tests nuevos.
- [ ] T13. El changelog; la suite; el commit.

## Parte C — v0.0.N+2: el ensamblaje elástico y el Q8

- [ ] T14. La rigidez elástica en Rust (D13) y su identidad con la referencia (D10).
- [ ] T15. El caso 005, medido antes y después.
- [ ] T16. Repasar con `grep` todo lo que supone un número fijo de puntos por elemento (plan, «El Q8»).
- [ ] T17. El Q8 con 3 × 3 (D15): la regla en la malla, el elemento, los valores propios, la parcela y el test
  de la regla 7.
- [ ] T18. La opción en «Ajustes de la malla» y la línea del resultado (D17), con su traducción.
- [ ] T19. El changelog; la suite; el commit.

## Parte D — v0.0.N+3: las medidas, los casos y el cierre

- [ ] T20. El 054 con c = 0 (D8), contra sus tolerancias de hoy.
- [ ] T21. Las tres medidas (D14), con el equipo libre.
- [ ] T22. Las dos pruebas del 019 con H/40 (D16), en un worktree y con el equipo libre.
- [ ] T23. `pendientes.md`: las 14 entradas marcadas, y las nuevas (D4 y lo que pidan D14 y D16).
- [ ] T24. Los criterios de finalización; el changelog; la suite; el commit.

## Parte E — v0.0.N+4 (o v0.0.N si va antes de la A): la ampliación de la reproducción (D21–D31, si se aprueban)

- [ ] T25. El OK de la propietaria a D21–D30, y a D31 (completada el 2026-12-29), y dónde van (una parte E o una
  previa a la A).
- [ ] T26. REP-01: el ensayo del SSR que falla en el primer incremento (D21), con su test.
- [ ] T27. REP-02: los `details` sin `Problem` (D22), con su test; el punto del pedido a OGR-Core.
- [ ] T28. REP-03: el corte casado con un vértice y la semilla lejos de los segmentos (D23), con EJ-EXC-01.
- [ ] T29. REP-04: una sola función de reglas para validar y para arrancar (D24), con el test que recorre los
  rechazos.
- [ ] T30. REP-09: «solo esta fase» guardada por fase (D29), con su test.
- [ ] T31. REP-05: la marca de rotura local del SSR (D25); antes, Griffiths y Lane (1999) leído.
- [ ] T32. REP-06, REP-07, REP-08 y Hoek-Brown con m_g = 0 (D26–D28, D30), con lo que diga T1.
  - *Completado el 2026-12-29 (sin aprobar)*: REP-06 empieza por XFM-15 con E = 2,5·10⁷ kPa, ν = 0,25 y
    c = 100 kPa, los datos del modelo que se distribuye, con los que la referencia desliza (spec, N4).
- [ ] T33. Repetir SLP-24, SLP-31, SLP-46, SLP-68 y EJ-UNS-01 con sus modelos de la reproducción (comparación),
  y decirlo en el changelog.
  - *Completado el 2026-12-29 (sin aprobar)*: EJ-UNS-01 se compara con la tabla del SRF de la referencia según las
    horas de lluvia (spec, «Completado…», N1; fuente `EJ-UNS-01…/comparacion.md` y `_inventario/srf_rs2.csv`).
  - Hoy FEM2D da 2,41 / 2,63 / 2,44 a las 34 / 103 / 271 h, frente a ≥ 1,30 / 1,50–1,60 / 1,15 de la referencia.
  - Se dice si el F baja con la lluvia y si la rotura es un mecanismo de talud o local (D25).
  - El factor de la fase 2 no se compara con nada: la referencia tampoco converge limpia ahí (N2, D28).
- [ ] T34. REP-31: el motivo de cada ensayo del SSR que falla y el aviso del tope de iteraciones (D31, propuesta
  del 2026-12-29).
  - Antes, buscar en Crisfield (1991, cap. 9) y dSN §5.4 un criterio para separar el tope con el residuo que baja del
    tope con el residuo que no baja. Sin fuente, solo la clase del error.
  - El campo del motivo en `Row`, la tabla de ensayos y el `.h5`. El aviso cuando el ensayo que cierra el intervalo
    falla por el tope, con su traducción.
  - El test: un ensayo que falla con un `max_iterations` bajo y converge con uno alto.
  - SLP-12 y SLP-17 como comparación, con el tope de hoy (50) y con uno mayor. Las cifras, en el changelog.

