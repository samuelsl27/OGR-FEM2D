# Tareas — Spec 053, la junta que se abre y se cierra

> **Aprobadas con la spec el 2026-12-30.** T1 hecha ese día. Los PR 8 y 9 se fusionaron el 2026-12-31 y se sigue sobre
> `194ad4f` (v0.0.192).

Una sola parte y una versión, v0.0.N. Al terminar: este archivo y el changelog al día; la suite entera en verde
(`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`); el commit en `main`, sin push hasta que
la propietaria lo pida.

## Antes de programar

- [x] T0. Dos cosas:
  - [x] El OK de la propietaria a D3–D16 y a las dudas abiertas (2026-12-30).
  - [x] Los PR 8 y 9, fusionados o descartados: fusionados el 2026-12-31 (`6034fdc` y `194ad4f`). Ninguno toca
    `joint.py` ni `store.py`, y el plan sigue valiendo.
- [x] T1. **Leer y medir, sin tocar el código** (2026-12-30; los números, en `comprobaciones/medidas_t1.txt`):
  - [x] a. Cerfontaine y otros (2015), el manual del USACE y la guía de la FERC, a la bibliografía de FEM2D (fuera del
    repositorio), y cada ecuación citada, comprobada en su página.
  - [x] b. La fórmula del bloque con σt > 0, comprobada por otro camino, en `comprobaciones/bloque_a_mano.py`.
  - [x] c. La caída (D6) con tres mallas, tres números de pasos y H cerca del vuelco: no depende del camino.
  - [x] d. Una fase dinámica y otra con agua en la junta: se resuelven y cuadran con la cuenta a mano.
  - [x] e. El 037 y el 093 con el prototipo. Los tests que citan una junta abierta, sobre el `main` del día (35147a1):
    los dos de D13, y `test_gui_joints_v0056.py`, que solo admite «open» como estado y no cambia. **Repetido el
    2026-12-31 sobre `194ad4f`**: los cuatro archivos de tests XFEM y del SSR con juntas (51 tests) pasan con la ley de
    hoy y con el prototipo. No cambia ningún test más.
- [x] T2. **Las tolerancias de los cuatro casos** (095 a 098), escritas en su `caso.md` antes de medirlos con el
  programa. Salen de la separación entre pares; un bloque rígido sobre los mismos pares, sin el programa, queda dentro
  (`comprobaciones/bloque_en_pares.py` y `tolerancias_t2.txt`).

## El cambio

> Hecho el 2026-12-31, v0.0.196. Los tests, en `tests/test_joint_gap_v0196.py`.

- [x] T3. La ley y su casilla en `joint.py` (D1, D2, D4, D5, D7, D8) — RF-1 a RF-4 y RF-8 — Hecho cuando: el ciclo del
  punto da los valores a mano y las tres mutaciones del plan hacen fallar algún test. Las mutaciones y los tests que
  fallan: no cruzar el hueco, 11; dejar la cohesión en lo abierto, 3; contar σt con la junta ya abierta, 2. Dos más de la
  ley: dejarle rigidez, 4, y abrir la de kn = 0, 1.
- [x] T4. Los dos tests de D13 — Hecho cuando: fallan con la ley de antes y pasan con la nueva. El de Lourenço, así es. El
  de los ajustes **pasa con las dos**: el paso que gana mueve σt_r también en la ley de antes, y fallaba con la nueva sin
  ese paso.
- [x] T5. El hueco de una fase a la siguiente y en el SSR (D10) — RF-5. No hizo falta tocar nada: el estado ya pasaba
  entero.
- [x] T6. El archivo de resultados y la lectura de uno anterior (D11) — RF-6 — Hecho cuando: lo leído es lo que dio el
  motor, y un `.h5` de siete columnas se abre. Mutaciones: no guardar el hueco, 1, y no rellenar el de siete, 1.
- [x] T7. Revestimientos, fuste de pilotes, geosintéticos y XFEM (D9) — Hecho cuando: hay un test que abre una junta en
  cada uno.
- [x] T8. Los textos en los dos idiomas (D12) — RF-7 — Hecho cuando: el test de traducciones pasa. La fila sale también
  en los modelos que solo tienen interfaces o pilotes, que no la tenían (RF-7 con D9), y la ayuda de las juntas lo dice.

## La validación y el cierre

- [x] T9. Los cuatro casos en `validacion/casos/`, dentro de sus tolerancias, a la primera y sin tocarlas. Con la ley de
  la v0.0.192, los cuatro fuera.
- [x] T10. El banco entero, antes y después. Una diferencia se reporta antes de seguir (regla 6). Ninguna: los 19 casos
  cumplen y escriben lo mismo línea a línea con las dos leyes, y los casos con juntas de la suite (030 a 037, 081 a 083 y
  090 a 094), lo mismo dígito a dígito.
- [x] T11. `docs/motor/juntas.md`, `docs/motor/interfaz.md` y `docs/resultados/formato.md`.
- [x] T12. `pendientes.md`: 015-12, marcada; las juntas ubicuas que conservan la cohesión abiertas, como entrada nueva
  (053-01). También la anomalía con ks = 0 (053-02) y lo demás que queda fuera (053-03). La tabla de specs del plan de
  desarrollo.
- [x] T13. El changelog, con lo que se encontró; la suite; el commit.
  - La suite entera, 3100 de 3100, con el núcleo v0.2.41. La primera pasada dio 3099: a los casos 096, 097 y 098 les
    faltaba la tolerancia general que enseña la ayuda. Se añadió con el OK de la propietaria (2026-12-31); los valores
    esperados y las tolerancias de los tests no cambian.
