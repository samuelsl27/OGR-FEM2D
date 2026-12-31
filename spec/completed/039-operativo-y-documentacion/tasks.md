# Tareas — Spec 039, operativo y documentación

> Rehechas el 2026-12-31 con `spec.md` y `plan.md`. Al terminar cada versión: este archivo y el changelog al día, la suite
> entera en verde y el commit en `main`, sin push.

## Antes de programar

- [x] T0. El encargo de la propietaria (2026-12-31): completar la spec. D1–D17 quedan para su revisión.
- [x] T1. Lo que había que mirar:
  - la CI, en verde en los tres sistemas (corrida 52934388739);
  - el umbral de D14, medido: `c` en las esquinas, 0.1 (`comprobaciones/umbral_e0.py` y `.txt`);
  - `poc/freeze/casos.py` no importa nada de lo que D10 excluye; en la CI lo arrastra Matplotlib.

## Parte A — v0.0.197: el reloj

- [x] T2. El umbral del primer dibujo del caso 005, a 1.5 s (`5f456f5`, 2026-12-30). Medido por parejas: el código del
  2026-11-28 y el de la v0.0.190 tardan lo mismo; es el equipo.
- [x] T3. `SERIAL_LANE` en `test_api_analysis_v0013.py` (hecho, `35147a1`) y en `test_gui_ssr_progress_v0028.py`.
- [x] T4. `TestBusy::test_an_edit_while_calculating` sin depender del reloj: 20 de 20 con el equipo cargado.
- [x] T5. La suite entera dos veces seguidas con `--jobs 8`: la de la v0.0.197 y, a continuación, la de la v0.0.198, que
  lleva los mismos tests y los nuevos.

## Parte B — v0.0.197: la CI, el benchmark y el entorno

- [x] T6. El benchmark: los hilos al cargar NumPy, con su test (D8).
- [x] T7. Los archivos con CRLF (146 al contarlos por primera vez; 160 al pasarlos), a LF: `git ls-files --eol` sin ningún `w/crlf` y `git status` igual (D9).
- [x] T8. El congelado de los casos: exclusiones y carpetas más grandes; construido y corrido en local (D10).
- [x] T9. El changelog, la suite y el commit.

## Parte C — v0.0.198: la documentación

- [x] T10. Los criterios de la 010, la 017, la 031 y la 032, con su evidencia (D11).
- [x] T11. 020-15: la ayuda y `docs/motor/reduccion.md` (D12).
- [x] T12. `comprobaciones/estado_fichas.md` y las líneas de STR-14 y STR-15 (D13), para su OK. Sin escribir en las fichas.

## Parte D — v0.0.198: el aviso de E casi nulo

- [x] T13. `modulus_profiles` y la fila de lo que decide el resultado (RF-6).
- [x] T14. `start_warnings`; la clave `warnings` en la validación y el arranque; el catálogo (RF-7).
- [x] T15. El aviso en la ventana del cálculo, con su traducción (RF-7).
- [x] T16. Los tests y las mutaciones.

## El cierre

- [x] T17. `pendientes.md`: 12 de las 14 entradas, resueltas; 011-14 y 022-02, preparadas a falta de su OK; nueva, 039-01.
- [x] T18. Los criterios, el changelog, la suite, el commit y la carpeta a `spec/completed/`.
