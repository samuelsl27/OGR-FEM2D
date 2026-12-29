# v0.0.182 — Las specs 038–051, completadas con la reproducción terminada, y la 052 en borrador

Fecha: 2026-12-29.

El lote del programa de referencia terminó el 2026-12-29: 681 de los 690 modelos están completos, y de los 9 restantes
de EJ-UNS-01 solo hay un intervalo del SRF. La propietaria encargó con sus palabras: «con todos los datos extraídos
haga un análisis, y complete las spec ya hechas y si es necesario haga de nuevas». **No se resuelve ninguna spec**, ni
se toca el código: cada spec va en su sesión.

## Qué se encontró

- **Datos que los borradores del 2026-12-17 no tenían**, recogidos en `spec/analisis-reproduccion-2026-12-29.md`, §1:
  - el SRF de EJ-UNS-01 según las horas de lluvia;
  - la fase 2 de ese ejemplo, que tampoco el programa de referencia hace converger limpia;
  - el tope de iteraciones que pasa por rotura (SLP-12, SLP-18);
  - XFM-15 y GW-17, cuyos modelos distribuidos llevan datos distintos de los del manual;
  - el espesor helado de EJ-THM-01;
  - los 11 SRF de la referencia en duda;
  - los asientos de STR-31;
  - las 170 fases que la referencia copió de la anterior al dejar de calcular, y que no son resultados;
  - lo que sigue sin traducir.
- **FEM2D también cuenta como rotura llegar al tope de iteraciones.** Lo hace sin distinguirlo de la divergencia y sin
  avisar:
  - `engine/reference/solver.py`, cerca de las líneas 2060–2075, lanza `NotConvergedError` en la última iteración sin
    mirar la tendencia del residuo;
  - `engine/strength_reduction.py`, en `trial`, solo guarda `converged=False`.

  Va a la 038 como REP-31 y D31. Para separar el tope con el residuo que baja del tope con el residuo que no baja hace
  falta una fuente.
- **Lo que no se tradujo no es siempre un hueco de FEM2D**:
  - Las condiciones de filtración por fase y el agua embalsada ya están en FEM2D (`model/flow.py`, `model/water.py`).
    Solo le faltan al traductor.
  - Son huecos de FEM2D la retención obligatoria en el transitorio (I-60, en la 041) y φ_b, cerrada sin hacer
    (018-05).
- **THM-01**: el caso 075 ya da 200 °C exactos. El 200,109 viene del modelo montado a mano por la interfaz, que dejó
  sin condición un tramo de los laterales.
- **Lo que había caducado en los borradores**:
  - la ruta de la carpeta de la reproducción, que ahora lleva la fecha delante;
  - las versiones que la 038 tenía reservadas, de la v0.0.179 a la v0.0.182, ya usadas;
  - el núcleo, que ahora es `ogr-core` v0.2.36 tanto en FEM2D como en Slip2D.
- En la v0.2.36 siguen haciendo falta los puntos 4 y 11 bis del pedido a OGR-Core: `TransientStage` tiene un solo
  `bcs` por etapa y `_write_json` no trata lo que no se puede serializar. El punto 9, el hijo de un programa
  congelado, tampoco está resuelto.

## Qué cambia

- `spec/analisis-reproduccion-2026-12-29.md`, nuevo: el análisis, con lo que decide la propietaria, de D-A a D-C.
- Specs 038 a 051 completadas, en párrafos marcados «Completado con la reproducción terminada (2026-12-29, sin
  aprobar)»:
  - **038**: D31 y T34, nuevas.
  - **043**: D30 y D31, nuevas; las fichas en duda, marcadas en `reparto-fichas.md`.
  - **048**: T8 bis, nueva.
  - **040**: I-01, I-11 e I-72, asignados.
  - **041 y 042**: lo mirado en el código sobre el traductor.
  - **039, 049 y 051**: lo que entró en las v0.0.180 y v0.0.181.
  - **044**: no le toca nada.
- **Regla nueva**: las versiones de cada spec se numeran al abrirla, a partir de la que tenga `main` ese día
  (v0.0.N, v0.0.N+1…).
- **Spec nueva 052, contraste con la reproducción**, en borrador, con D1–D15 y T0–T21. Investiga sin tocar el motor y
  se abre antes de cerrar la 043.
- `spec/pendientes.md`: REP-31 a REP-39. Ahora hay 501 entradas, de las que 215 están abiertas, y la ruta nueva.
- `spec/plan-de-cierre.md`: la sección «La reproducción, terminada (2026-12-29)».
- `spec/pedidos/pedido-ogr-core-2026-12-17.md`, que sigue sin enviar: núcleo v0.2.36 y lo que sigue haciendo falta.

## Para la propietaria

- **D-A**: el nombre de la carpeta de la reproducción lleva el del programa comercial y se cita en un repositorio
  público.
- **D-B**: la 052 como spec propia o dentro de la 043.
- **D-C**: 018-08, 029-04 e I-19.

## Tests

- No cambia ningún test. Es una versión de documentación, con la versión subida en `pyproject.toml` y en
  `ogr_fem2d/__init__.py`.
