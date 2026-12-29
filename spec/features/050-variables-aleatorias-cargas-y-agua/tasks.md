# Tareas — Spec 050, cargas y nivel de agua como variables aleatorias

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` y el plan de `plan.md`, sin el OK de la
> propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, v0.0.N… (D10).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a las decisiones (D1–D11) y a las dudas abiertas (D3, D5, D7).
- [ ] T1. **Leer y escribir antes de medir**:
  - el `grep` de lo que crea, copia o borra cargas y condiciones de flujo (plan, «Riesgos»), con la lista en
    `comprobaciones/ids.txt`;
  - el caso de D8: `caso.md` y `esperado.json` con (A), (B), (C) y (D), el modelo de la columna de (B) y sus
    tolerancias, **antes de medir**;
  - si algo no sale como dicen la spec o el plan, se para y se reporta (regla 6).

## Parte A — v0.0.N: el modelo y las muestras

- [ ] T2. El `id` de las cargas y de las condiciones de flujo; el archivo (versión nueva, ids al leer las de
  antes), con sus tests (RF-5).
- [ ] T3. Los objetos `load`, `water` y `flow` en `model.py` y en `statistics.offered` y `value_of`, con sus
  tests.
- [ ] T4. Las reglas: la media 0, las distribuciones solo positivas, lo que no se ofrece (RF-4), con sus tests.
- [ ] T5. `with_values` con Δh en la superficie y en la altura total, y con el valor de la carga (RF-3), con sus
  tests y el de la regla 7.
- [ ] T6. Changelog; suite; commit.

## Parte B — v0.0.N+1: la ventana, la API y el informe

- [ ] T7. El diálogo de variables con los objetos nuevos (D9), con su traducción.
- [ ] T8. La API y el MCP; el informe. Changelog; suite; commit.

## Parte C — v0.0.N+2: el caso y el cierre

- [ ] T9. El caso de D8 dentro de tolerancia, en el banco.
- [ ] T10. Un ejemplo de talud con Δh y el SSR (sin referencia, D8), con su cifra en el changelog.
- [ ] T11. `spec/pendientes.md`: 027-02 marcada; la entrada nueva de los campos aleatorios (D7); los criterios
  de finalización; changelog; suite; commit.
