# Tareas — Spec 039, operativo y documentación

> **Borrador del 2026-12-17**, con D1–D17 de `spec.md` y el plan de `plan.md`, para revisarlas al abrirla.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones de las partes y T7.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su versión, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main` (o en la rama de D17), sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D17 y a las cuatro dudas abiertas (D6, D9, D13, D17).
- [ ] T1. **Lo que hay que mirar o medir antes**:
  - con `gh`, si D6 se aprueba: la última corrida de `wheels` en `main`, y si el tutorial 01 está en verde en Linux
    y macOS;
  - si siguen en el equipo los procesos huérfanos de la 037 (D4). Si siguen, se le dice a la propietaria, sin
    tocarlos;
  - el umbral de D14: el caso 052 con E0 = 0.0001, 1 y 29.9 kPa (sobre una copia, sin tocar el caso). Por cada
    uno, el cociente r y la oscilación de la superficie (nudos de lado frente a nudos de esquina). Se elige r₀ y
    se escribe en la spec antes de programar. Si no hay frontera clara, se para (plan, «Riesgos»);
  - que `poc/freeze/casos.py` no importa nada de lo que D10 va a excluir.

## Parte A — v0.0.N: los tests que comparan con el reloj

- [x] T2. El umbral del primer dibujo del caso 005, a 1.5 s, con su porqué (D2, RF-2). Hecha antes de abrir la spec, el
  2026-12-30, con el OK de la propietaria. Medido ese día, por parejas: el código del 2026-11-28 (`000ee03`, con su
  núcleo) y el de la v0.0.190 tardan lo mismo (medianas de 0,92 a 0,99 s y de 0,93 a 0,98 s): es el equipo.
- [ ] T3. `SERIAL_LANE` en `test_api_analysis_v0013.py` y en `test_gui_ssr_progress_v0028.py`, con su comentario
  (D3, D4, RF-1). El primero, hecho el 2026-12-30 (`35147a1`); falta el segundo.
- [ ] T4. `TestBusy::test_an_edit_while_calculating` sin depender del reloj (D5, RF-3). Hecho cuando pasa 20 de 20
  con el equipo cargado (la suite en paralelo de fondo).
- [ ] T5. La suite entera dos veces seguidas con `--jobs 8`, y el tiempo del tramo en serie, al changelog.

## Parte B — la misma versión: la CI, el benchmark y el entorno

- [ ] T6. El benchmark (D8, RF-4): los hilos al cargar NumPy en el registro, el motivo en el veredicto y en el
  `.txt`, y su test.
- [ ] T7. Los archivos con CRLF, a LF (D9): 277 el 2026-12-17 y 146 el 2026-12-29, ninguno `.py` (*Completado con la
  reproducción terminada (2026-12-29, sin aprobar)*). Se cuentan otra vez antes de empezar. Hecho cuando
  `git ls-files --eol` no da ningún `w/crlf` y `git status` sigue limpio.
- [ ] T8. El congelado de los casos (D10, RF-5): el paso que lista las carpetas, las exclusiones y, en la rama de
  D17, la CI en verde con el tamaño antes y después.
- [ ] T9. El changelog: INF-02 cerrado sin hacer nada (D7); 032-05 según lo que diga T1 (D6); la mitad del
  `dist-info` de INF-04, que ya no existe. La suite; el commit.

## Parte C — v0.0.N+1: la documentación

- [ ] T10. Los criterios de la 010, la 017, la 031 y la 032, con su evidencia o su nota (D11).
- [ ] T11. 020-15: la línea de E0 en la ayuda, con su traducción, y la sección de los estudios con guiones en
  `docs/motor/reduccion.md` (D12, RF-8).
- [ ] T12. `comprobaciones/estado_fichas.md`: las 62 fichas con su estado propuesto y su porqué, y las dos líneas de
  STR-14 y STR-15 (D13). **Para el OK de la propietaria.**
- [ ] T13. Con su OK, el estado en `00_INDICE.md` y en cada ficha (fuera del repositorio).

## Parte D — la misma versión (o v0.0.N+2 si espera a la 038): el aviso de E0 ≈ 0

- [ ] T14. El E mínimo por material y su punto en `variations.py`, y su línea en lo que decide el resultado (D14,
  RF-6), con su traducción.
- [ ] T15. El aviso en la función de reglas de la 038 (REP-04): la validación y el arranque, sin bloquear (D14,
  RF-7).
- [ ] T16. El aviso en la ventana antes de calcular, con su traducción. Hecho cuando el test de la regla 7 pasa
  (0.0001 kPa avisa, 29.9 no).

## El cierre

- [ ] T17. `pendientes.md`: las 14 entradas marcadas. La de 008-09, con lo aceptado (a) y (c); INF-02 e INF-04
  (dist-info), con lo que ya estaba hecho.
- [ ] T18. Los criterios de finalización; el changelog; la suite; el commit.
