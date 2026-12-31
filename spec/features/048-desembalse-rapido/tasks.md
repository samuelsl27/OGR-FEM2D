# Tareas — Spec 048, desembalse rápido

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D12 de `spec.md` y el plan de `plan.md`. Se ajustan
> al OK de la propietaria y a lo que dé el núcleo.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: versiones v0.0.N y v0.0.N+1 (N, la
> siguiente a la de `main` el día que se abra; spec D10), y T8 y la tarea de EJ-UNS-01 con las comparaciones de D8.

Pequeñas y verificables. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Lo que la bloquea

- [x] B1. La propietaria decide si se amplía el punto 4 del pedido a OGR-Core con la cara de rezume de una altura
  que baja (D2), y lo envía. *Enviado el 2026-12-30 sin ampliar; el núcleo la trae igual (`reservoir=True`).*
- [x] B2. OGR-Core publica una etiqueta con las condiciones de flujo que cambian dentro de una etapa: la v0.2.41.
- [x] B3. FEM2D fija esa etiqueta en un commit propio, con la suite entera en verde: la v0.0.194.
- Si OGR-Core no lo acepta: la propietaria elige entre la vía de D11 y cerrar 010-08 como limitación.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D12.
- [ ] T1. **Leer y medir, sin tocar el programa** (scripts en `comprobaciones/`):
  - la solución de Duhamel de la columna con la cara que baja a velocidad constante, comprobada con diferencias
    finitas finas;
  - el desembalse acoplado de D6 en la presa del 047, con lo que hay hoy: ¿funciona? (si no, se cierra esa mitad);
  - la interfaz que dio el núcleo: qué recibe, qué hace con la cara de rezume, qué pasos toma;
  - el coste de EJ-UNS-01 con su tabla de 273 puntos.
  - Si algo no sale como dicen las decisiones, se para y se reporta (regla 6).

## Parte A — v0.0.N: la función del tiempo en el flujo

- [ ] T2. `FlowCondition` con su función (D3), la negativa en un estacionario, el archivo (una versión más), la
  huella y las ediciones. Tests: f ≡ 1 = hoy, bit a bit; la negativa.
- [ ] T3. La traducción al núcleo en `model/flow`. Tests: la función en escalones = las fases partidas; el balance
  de una infiltración f(t); la regla 7.
- [ ] T4. El aviso del embalse que no coincide con la altura del paramento (D4), con su test.
- [ ] T5. Lo que se dice con el resultado (D5); la API, el MCP y el diálogo de condiciones del flujo, con su
  traducción y en su menú.
- [ ] T6. `docs/motor/flujo.md`; el changelog; la suite; el commit.

## Parte B — v0.0.N+1: los casos y el cierre

- [ ] T7. La columna de Duhamel como caso o test, con la tolerancia escrita antes de medir (regla 9: malla y pasos
  fijados).
- [ ] T8. SLP-120 caso 2 como comparación (D8): `caso.md` con la velocidad del desembalse elegida aquí y dicha;
  `esperado.json` sin tolerancia, con los FS de Huang y Jia del manual al lado.
  - *Completado el 2026-12-29 (sin aprobar)*: también con el SRF de la referencia por instante (spec, «Completado…»,
    de 1,71 en el inicial a 2,29 a las 1500 h). Antes de elegir la velocidad, mirar cómo la da el modelo que se
    distribuye.
- [ ] T8 bis. EJ-UNS-01 con la lluvia horaria como comparación (D8, completado el 2026-12-29, sin aprobar):
  - el campo de presiones a las 271 h con la media por tramo y con la función de 273 puntos;
  - el SRF en los 13 instantes, frente a la tabla de la referencia (spec, «Completado…»), solo si la 038 ya está
    cerrada. Si no lo está, solo el agua, y se dice.
- [ ] T9. El desembalse acoplado (D6), si T1 dijo que funciona: la identidad Δpₑ = Δσ_v y un ejemplo.
- [ ] T10. `pendientes.md`: 010-08 marcada; 018-09, si se resuelve aquí; lo que quede fuera.
- [ ] T11. Los criterios de finalización; el changelog; la suite; el commit.
