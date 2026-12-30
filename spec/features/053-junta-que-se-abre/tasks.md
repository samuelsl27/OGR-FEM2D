# Tareas — Spec 053, la junta que se abre y se cierra

> **Aprobadas con la spec el 2026-12-30.** T1 hecha ese día. T2 y las demás esperan a los PR 8 y 9.

Una sola parte y una versión, v0.0.N. Al terminar: este archivo y el changelog al día; la suite entera en verde
(`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`); el commit en `main`, sin push hasta que
la propietaria lo pida.

## Antes de programar

- [ ] T0. Dos cosas:
  - [x] El OK de la propietaria a D3–D16 y a las dudas abiertas (2026-12-30).
  - [ ] Los PR 8 y 9, fusionados o descartados. El 2026-12-30 siguen abiertos.
- [x] T1. **Leer y medir, sin tocar el código** (2026-12-30; los números, en `comprobaciones/medidas_t1.txt`):
  - [x] a. Cerfontaine y otros (2015), el manual del USACE y la guía de la FERC, a la bibliografía de FEM2D (fuera del
    repositorio), y cada ecuación citada, comprobada en su página.
  - [x] b. La fórmula del bloque con σt > 0, comprobada por otro camino, en `comprobaciones/bloque_a_mano.py`.
  - [x] c. La caída (D6) con tres mallas, tres números de pasos y H cerca del vuelco: no depende del camino.
  - [x] d. Una fase dinámica y otra con agua en la junta: se resuelven y cuadran con la cuenta a mano.
  - [x] e. El 037 y el 093 con el prototipo. Los tests que citan una junta abierta, sobre el `main` del día (35147a1):
    los dos de D13, y `test_gui_joints_v0056.py`, que solo admite «open» como estado y no cambia. **Se repite al
    fusionarse los PR 8 y 9**, que traen tests de juntas.
- [ ] T2. **Las tolerancias de los cuatro casos**, escritas en su `caso.md` antes de medirlos con el programa.

## El cambio

- [ ] T3. La ley y su casilla en `joint.py` (D1, D2, D4, D5, D7, D8) — RF-1 a RF-4 y RF-8 — Hecho cuando: el ciclo del
  punto da los valores a mano y las tres mutaciones del plan hacen fallar algún test.
- [ ] T4. Los dos tests de D13 — Hecho cuando: fallan con la ley de antes y pasan con la nueva.
- [ ] T5. El hueco de una fase a la siguiente y en el SSR (D10) — RF-5.
- [ ] T6. El archivo de resultados y la lectura de uno anterior (D11) — RF-6 — Hecho cuando: lo leído es lo que dio el
  motor, y un `.h5` de siete columnas se abre.
- [ ] T7. Revestimientos, fuste de pilotes, geosintéticos y XFEM (D9) — Hecho cuando: hay un test que abre una junta en
  cada uno.
- [ ] T8. Los textos en los dos idiomas (D12) — RF-7 — Hecho cuando: el test de traducciones pasa.

## La validación y el cierre

- [ ] T9. Los cuatro casos en `validacion/casos/`, dentro de sus tolerancias.
- [ ] T10. El banco entero, antes y después. Una diferencia se reporta antes de seguir (regla 6).
- [ ] T11. `docs/motor/juntas.md`, `docs/motor/interfaz.md` y `docs/resultados/formato.md`.
- [ ] T12. `pendientes.md`: 015-12, marcada; las juntas ubicuas que conservan la cohesión abiertas, como entrada nueva.
  La tabla de specs del plan de desarrollo.
- [ ] T13. El changelog, con lo que se encontró; la suite; el commit.
