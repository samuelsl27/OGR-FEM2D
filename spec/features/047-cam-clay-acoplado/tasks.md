# Tareas — Spec 047, Cam-Clay con la consolidación acoplada

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D7 de `spec.md` y el plan de `plan.md`. Se ajustan
> al OK de la propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: la versión, v0.0.N (D6).

Pequeñas y verificables. Al terminar:
- este archivo y el changelog, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D7.
- [ ] T1. **El prototipo, sin tocar el motor** (un script en `comprobaciones/`, con la negativa quitada en memoria):
  - el instante no drenado de una probeta axisimétrica de T6 frente a (VII.29)–(VII.30);
  - la consolidación con k = 0 frente al instante no drenado;
  - la columna sobreconsolidada con q ≪ p′₀ frente a Terzaghi, para dos valores de q/p′₀;
  - si el final de la consolidación elástica coincide con el drenado (D3);
  - las dos variantes del motor; los escalones que pide (D5).
  - Leer P&Z cap. 10 por si trae algo de Cam-Clay acoplado.
  - Si algo no sale como dice D3, se para y se reporta (regla 6).

## Parte única — v0.0.N

- [ ] T2. Quitar la negativa `cam_clay` del acoplamiento (D2). Los tests que la exigían pasan a exigir el cálculo; la
  negativa del SSR, los infinitos, las variaciones y los valores por punto sigue con su test (RF-4).
- [ ] T3. Test del instante no drenado contra (VII.29)–(VII.30) en la probeta, y de k = 0 = no drenado.
- [ ] T4. Test de las dos variantes en una fase acoplada con Cam-Clay (RF-2).
- [ ] T5. El caso nuevo: `caso.md` y `esperado.json` con las tolerancias escritas antes de medir, en un commit
  propio; la malla y los escalones fijados (regla 9); después, la medida.
- [ ] T6. La ayuda y `docs/motor/` (lo que decía la negativa).
- [ ] T7. `pendientes.md`: 023-03 marcada, el acoplamiento hecho y el resto cerrado con su porqué.
- [ ] T8. Los criterios de finalización; el changelog; la suite; el commit.
