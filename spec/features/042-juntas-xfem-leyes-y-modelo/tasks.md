# Tareas — Spec 042, juntas, XFEM, leyes y modelo

> **Borrador del 2026-12-17**, con D1–D35 de `spec.md` y el plan de `plan.md`. Se revisa al abrirla.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: versiones v0.0.N… (D34), y N4 y N12 en
> T1 (a, h, i).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Tres sesiones (D1): A y B; C y E; D. Las versiones de
los encabezados siguen ese orden; si E se cierra antes que C, se cambian entre ellas (D34).

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D35 y a las dudas abiertas (REP-30, el material de los elementos
  infinitos, el módulo volumétrico de Duncan-Chang en rotura, y cómo se parte la spec). Lo que cierre, se anota en
  `pendientes.md` con su fecha.
- [ ] T1. **Leer y medir, sin tocar el código**:
  - [ ] a. XFM-15 (REP-14): la fase estática del modelo de la reproducción con la base fija en X. Si se calcula,
    D6 se confirma; si no, se para y se reporta.
    - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: si se calcula, con la E = 2,5·10⁷ kPa
      y la ν = 0,25 del modelo distribuido, no con los 100 000 kPa del manual (N4). El deslizamiento frente al
      programa de referencia no es de aquí: REP-36, de la 052.
  - [ ] b. Griffiths y Lane (1999): el contorno de sus taludes (D2).
  - [ ] c. La lista de tests que crean modelos con `project_new` o juntas con `add_joint` y dependen de `XY` o de
    los extremos cerrados (D2, D5).
  - [ ] d. JCZ ecs. 12.18–12.20 (D16); Duncan et al. (1980), págs. 30–31 (D30); P&Z, G = g p0′ (D29); Hoek y
    Martin (2014) (D31). Lo leído, con página, en `plan.md`.
  - [ ] e. Por deducir: el anillo con presión exterior (D17) y el bloque con presión de poro (D26), en
    `comprobaciones/`.
  - [ ] f. Por qué falló la traducción de SLP-99 en la reproducción (D19).
  - [ ] g. Si los muelles de la 028 se montan en Python o en Rust (D14).
  - [ ] h. *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: «Lo que hay hoy en el código» es
    de la v0.0.178, con el núcleo v0.2.26; se vuelve a mirar en la versión de `main` del día y con la v0.2.36,
    también lo citado con archivo y línea en «Lo que el traductor deja aproximado en juntas y modelo».
  - [ ] i. *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: qué presión pone en la junta la
    opción PWP del programa de referencia, frente a la que FEM2D ya pone (036, D2). Lo leído, en `plan.md`; si es
    otra, se reporta como hueco sin entrada (duda abierta de la spec).
  - Si algo no sale como dicen las decisiones, se para y se reporta (regla 6).

## Antes de la parte A (si D1 se aprueba así)

- [ ] T2. **REP-27 en una versión puntual** (v0.0.N, D34): `_each_stage_table` con interfaces y pilotes, y
  el test que recorre todas las tablas por fase (D7). Changelog que cite REP-27; suite; commit.

## Parte A — v0.0.N+1: el modelo que engaña o se rompe

- [ ] T3. La regla de laterales, base y superficie, en una función común, con sus tests de geometría (D2).
- [ ] T4. El defecto «laterales y base»: valor nuevo de `default_restraint`, condiciones por fase, lienzo e
  informe; un modelo nuevo nace con él (D2, RF-1).
- [ ] T5. El talud de los casos 018 y 019 montado desde cero da su factor con el defecto nuevo (validación de D2).
- [ ] T6. La nota de la superficie fija en el SSR, con el test de la regla 7 (D3, RF-2).
- [ ] T7. El rótulo de lo no impuesto y la línea de «lo que decide el programa» (D4, RF-3).
- [ ] T8. Los extremos abiertos al crear una junta o una red, y la nota del extremo cerrado; el corte directo
  carga la junta (D5, RF-4).
- [ ] T9. El mensaje del modelo entero libre (D6, RF-5); REP-14 cerrada si T1.a lo confirmó.
- [ ] T10. La masa sin peso en el diálogo, con el test de la regla 7 (D8, RF-7).
- [ ] T11. Traducciones y menús (D33); el changelog; la suite; el commit.

## Parte B — v0.0.N+2: la geometría y la malla

- [ ] T12. El tramo común en `cuts` (D9, RF-8), con sus identidades; la interfaz de EJ-EXC-01 sobre la línea de
  fase se dibuja.
- [ ] T13. El punto sobre la cuerda (D10), con la asignación original del caso 007.
- [ ] T14. La razón de crecimiento por segmento, en la graduada y en la mapeada (D11, RF-9), con sus tests.
- [ ] T15. El contorno externo automático, sin margen por defecto (D12, RF-10).
- [ ] T16. Las dos mutaciones (D13).
- [ ] T17. Traducciones, ayuda y menús; el changelog; la suite; el commit.

## Parte C — v0.0.N+3: juntas y sostenimiento

- [ ] T18. Los muelles estáticos: modelo, motor, instalación y retirada, con sus tests (D14, RF-11).
- [ ] T19. El diálogo de los muelles, con su columna por fase (D14, D33).
- [ ] T20. Bandis en la ley de la junta, con su test en un punto (D16, RF-12), si T1.d lo confirma.
- [ ] T21. El corte directo en el banco, idéntico al caso 032 (D18, RF-12).
- [ ] T22. El caso del anillo con presión exterior (D17).
- [ ] T23. El test dinámico con bulones (D20).
- [ ] T24. Las historias de las vigas (D21, RF-13).
- [ ] T25. El caso SSR con clavos, comparado con Slip2D (D19).
- [ ] T26. El changelog; la suite; el commit.

## Parte D — v0.0.N+5: XFEM

- [ ] T27. El SSR con XFEM igual al conforme (D22).
- [ ] T28. XFEM con elementos infinitos, con la identidad (D23).
- [ ] T29. XFEM con deformación térmica, con la identidad (D24).
- [ ] T30. Los contornos dinámicos en un elemento cortado, con la identidad (D25).
- [ ] T31. La junta plástica junto a un elemento acoplado y su caso propio (D26).
- [ ] T32. El changelog; la suite; el commit. 031-05 y el probabilístico con XFEM, cerrados (D23, D27).

## Parte E — v0.0.N+4: leyes

- [ ] T33. La probeta a volumen constante (D28).
- [ ] T34. G = g p0′ y la §9.7.2 como validación (D29).
- [ ] T35. φ variable en Duncan-Chang (D30), si T1.d lo confirma.
- [ ] T36. El corte a tracción de Hoek-Brown (D31), o su cierre.
- [ ] T37. Las variaciones por tabla y por distancia al talud, con su caso sintético (D32).
- [ ] T38. El changelog; la suite; el commit.

## El cierre

- [ ] T39. `pendientes.md`: las 31 entradas marcadas, y las nuevas (lo que T0 decida de REP-30 y del material de
  los elementos infinitos, y lo que quede fuera).
- [ ] T40. Los criterios de finalización.
