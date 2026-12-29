# Tareas — Spec 046, HS-Small, y después Hardening Soil en Rust

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` y el plan de `plan.md`, sin el OK de la
> propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, v0.0.N… (D13).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main` (la parte de Rust, donde diga la 045, D9), sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a las decisiones (D1–D14) y a las dudas abiertas (D3, D11, 028-03).
  Comprobar que la 045 está cerrada (la tabla de 24 columnas).
- [ ] T1. **Leer, sin tocar el motor**, en Benz (2007), y anotarlo en `comprobaciones/lectura_benz.md`:
  - el Box 6.1 y el ap. A (págs. 167–172): cómo se suma la historia y qué estado guarda cada punto;
  - (7.34) en la página (PDF 100), y §3.3.3 (el 0.385);
  - el ap. B: qué dilatancia usa el código (D3);
  - §7.4: lo que cambia en la integración respecto de la 026;
  - el cap. 8.1: qué ensayos de elemento hay y con qué datos (D9).
  - Si algo contradice la spec o el plan, se para y se reporta (regla 6).
- [ ] T2. **Escribir el caso nuevo antes de medir** (D8): `caso.md` y `esperado.json`, con la tolerancia de
  (D).

## Parte A — v0.0.N: la ley

- [ ] T3. La historia de deformaciones (6.1)–(6.7) en la referencia, con su test (la vuelta, la rotación).
- [ ] T4. La rigidez (6.10), el corte (7.31) y la regla de Masing, con el test de D8 (A)–(C).
- [ ] T5. El endurecimiento (7.33)–(7.34) y la dilatancia de D3, con sus tests.
- [ ] T6. La ley `hs_small` (tipo 11) en el contrato de las leyes (`laws.py`), con su fila y su estado.
- [ ] T7. La calibración con HS-Small (D5). Changelog; suite; commit.

## Parte B — v0.0.N+1: el modelo, la ventana y los resultados

- [ ] T8. La ley en el modelo, sus reglas, el archivo (versión nueva, lee las de antes) y la traducción al
  motor.
- [ ] T9. El diálogo de materiales y el informe, con lo que dice la regla 12 (D6), con su traducción.
- [ ] T10. γ_Hist y G / G_0 como magnitudes (D7). Changelog; suite; commit.

## Parte C — v0.0.N+2: el caso

- [ ] T11. El caso nuevo (D8) dentro de tolerancia; si (D) no cumple, se reporta y queda como comparación.
- [ ] T12. La F del 068 con HS-Small, anotada en su `caso.md`; los ensayos del cap. 8.1 como comparación (D9).
- [ ] T13. Changelog; suite; commit.

## Parte D — v0.0.N+3: Rust

- [ ] T14. El tipo complejo de D11 (o la alternativa elegida), con su test.
- [ ] T15. Hardening Soil (tipo 10) en Rust, con su identidad (ADR-0001), y el 068 con Rust.
- [ ] T16. HS-Small (tipo 11) en Rust, con su identidad. `PYTHON_ONLY` queda vacío.
- [ ] T17. El túnel de c = 10 kPa (D12) y la calibración, medidos antes y después.
- [ ] T18. Las notas «slower» de las dos leyes, fuera (045, D8). Changelog; suite; commit.

## El cierre

- [ ] T19. `docs/motor/leyes.md`; `spec/pendientes.md` con las 3 entradas marcadas y lo que quede; los
  criterios de finalización; changelog; suite; commit.
