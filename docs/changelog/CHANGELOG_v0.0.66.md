# OGR FEM2D v0.0.66

**Spec 017, parte D: los casos 038, 040 y 041 y el cierre.** En `main`; no toca el motor ni
`rust/`. El 039 (GW-15) espera la axisimetría del núcleo (D2).

## Los casos

- **038, VER-GW-03** (validación, la solución exacta por transformación conforme,
  `comprobaciones/presa_confinada.py`): T6 graduada (2 m y 0.5 m sobre la base de la presa), la altura
  en la 1-1 al **0.13 %** de H y en la 2-2 al **0.25 %**, el caudal a **+0.56 %** (tol. 0.5 % y 1 %).
  La convergencia va con h, no h², por los puntos singulares B y C (`estudio_038.txt`).
- **040, el dique de Charnyi** (identidad): T6 con 256 nudos en el contorno, el caudal que entra por
  aguas arriba a **+2.66 %** (tol. 5 %); la familia de k(ψ) cada vez más afilada, +34.5, +15.3, +6.2
  y +2.7 % (`estudio_040.txt`).
- **041, VER-SLP-36** (comparación): el SSR con las presiones del flujo, **F = 1.145**; Duncan y
  Wright 1.138, el SSR de la ficha 1.12 (`ssr_041.txt`). OGR Slip2D, sin medir (su ventana no estaba
  abierta).
- **039, VER-GW-15**: escrito, en `PENDING` hasta la axisimetría del núcleo.

## Lo que se encontró (regla 6)

- **Una sección cortada por los triángulos no conserva la masa donde la superficie libre corta un
  triángulo** (kr cae varios órdenes dentro de él): en el dique, las verticales x = 5, 10 y 15 m daban
  hasta un 10 % de diferencia entre sí. El caso 040, escrito antes de medir con «la vertical x = L/2»,
  se mide por las reacciones de los nudos de altura dada de la cara de aguas arriba, la medida
  conservativa. **Y el balance no contaba la salida por la cara de rezume**: corregido (las reacciones
  de los nudos que acabaron sujetos a P = 0); con ella cierra a 1e-13.
- **El SSR del 041 con h = 8 ft y el pool de procesos murió** (`BrokenProcessPool`, un proceso de las
  pruebas terminó de golpe a los ~10 min); en un proceso, la malla de 12 ft se midió en 15 min. Sin
  investigar más: para una spec del rendimiento o para cuando se mida el 041 más fino.
- **El test de tiempo del caso 005** (`test_gui_interpret_v0015::test_case_005`) falla hoy también en
  HEAD sin el flujo (1.02–1.13 s frente a 1 s): la máquina.

## El cierre

- Los RF, uno a uno: RF-1 (`test_flow_solve_v0063`: el tensor girado), RF-2 y RF-3
  (`test_flow_solve_v0063`: condiciones, sin altura), RF-4 (D3, `test_flow_solve_v0063` y
  `test_flow_coupling_v0063`), RF-5 (se niega hasta el núcleo, D2; caso 039), RF-6 (`flow_values`, la
  convergencia con el resultado), RF-7 a RF-9 (`test_flow_results_v0064`), RF-10 y RF-11 (la columna y
  el nivel freático, `test_flow_coupling_v0063`), RF-12 (las presiones forman parte de la fase; el 041),
  RF-13 (D12, `test_flow_results_v0064`), RF-14 (`model/flow.py` arma el problema; el motor no cambia),
  RF-15 (la regla 7 de `test_flow_coupling_v0063`, los textos, los menús).
- Las fichas GW-03, GW-04, GW-15 y SLP-36 con su «Seguimiento»; S06, duda 11, respondida; el plan de
  desarrollo.

## Tests

- `tests/test_cases_038_041_v0066.py` (4): 038 y 040 con sus mallas y tolerancias, el sentido de la
  familia del 040, el 039 se niega en axisimetría, el flujo del 041 con su malla.
- `tests/_cases_017.py`: los modelos de los casos y lo que mide cada uno.
