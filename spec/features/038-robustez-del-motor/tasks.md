# Tareas — Spec 038, robustez del motor

> **Escritas el 2026-12-17** y **rehechas el 2026-12-29** con el código de la v0.0.183 y lo medido en T1 (`spec.md`,
> «Adaptación al empezar»).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main` (o en la rama de D18), sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con el OK de la propietaria a D1–D20 (2026-12-17). Rehechos el 2026-12-29.
- [x] T1. **Las medidas del vértice**: `comprobaciones/estudio_vertice.py` y `medidas_t1.txt`. Cambian D3 (α = 1500) y
  D5 (no se programa). El prototipo en Python puro no acababa: se midió con una copia de Rust.

## Parte A — v0.0.184: el vértice

- [x] T2. El vértice con cualquier ψ en la referencia (D2), con su identidad (dSN 8.82–8.83).
- [x] T3. La rigidez del vértice en la referencia (D3), con el test de α (regla 7).
- [x] T4. Lo mismo en Rust y en la variante NumPy; las tres, idénticas.
- [x] T5. **Retirada**: la esquina de la junta (D5, su alternativa).
- [x] T6. El recuento de los puntos en el vértice sin dilatancia, en el `.h5`, la API, la ventana y el informe (RF-4),
  con su traducción.
- [x] T7. STR-06 con desplazamiento impuesto (D7), con su test.
- [x] T8. La documentación del motor; el changelog; la suite; el commit.

## Parte B — v0.0.185: Rust sin pánicos

- [ ] T9. `total_cmp` y la entrada finita (D9, RF-5), con el test del NaN.
- [ ] T10. `catch_unwind` en `lib.rs` (D9, RF-6), con un test que fuerza un pánico de prueba (una función solo
  para tests, oculta).
- [ ] T11. La versión del crate y su test (D11); la regla, en AGENTS.md.
- [ ] T12. Las mutaciones (D12), si se aprueba la instalación: lista de supervivientes y tests nuevos.
- [ ] T13. El changelog; la suite; el commit.

## Parte C — v0.0.185: el ensamblaje elástico y el Q8

- [ ] T14. La rigidez elástica en Rust (D13) y su identidad con la referencia (D10).
- [ ] T15. El caso 005, medido antes y después.
- [ ] T16. Repasar con `grep` todo lo que supone un número fijo de puntos por elemento (plan, «El Q8»).
- [ ] T17. El Q8 con 3 × 3 (D15): la regla en la malla, el elemento, los valores propios, la parcela y el test
  de la regla 7.
- [ ] T18. La opción en «Ajustes de la malla» y la línea del resultado (D17), con su traducción.
- [ ] T19. El changelog; la suite; el commit.

## Parte D — v0.0.186: las medidas, los casos y el cierre

- [ ] T20. El 054 con c = 0 (D8), contra sus tolerancias de hoy.
- [ ] T21. Las tres medidas (D14), con el equipo libre.
- [ ] T22. Las dos pruebas del 019 con H/40 (D16), en un worktree y con el equipo libre.
- [ ] T23. `pendientes.md`: las 14 entradas marcadas, y las nuevas (D4 y lo que pidan D14 y D16).
- [ ] T24. Los criterios de finalización; el changelog; la suite; el commit.

## Parte E — v0.0.186: la ampliación de la reproducción (D21–D31)

- [x] T25. D21–D31, por el encargo de la propietaria del 2026-12-29 (completar la spec), en una parte E.
- [ ] T26. REP-01: el ensayo del SSR que falla en el primer incremento (D21), con su test.
- [ ] T27. REP-02: los `details` sin `Problem` (D22), con su test; el punto del pedido a OGR-Core.
- [ ] T28. REP-03: el corte casado con un vértice y la semilla lejos de los segmentos (D23), con EJ-EXC-01.
- [ ] T29. REP-04: una sola función de reglas para validar y para arrancar (D24), con el test que recorre los
  rechazos.
- [ ] T30. (En la v0.0.185, con el formato 35.) REP-09: «solo esta fase» guardada por fase (D29), con su test.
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

