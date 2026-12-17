# v0.0.178 — El plan de cierre, aprobado y aplicado

Fecha: 2026-12-17.

## Qué hay

- **La propietaria aprobó el plan de cierre sección a sección** (2026-12-17). Contestó «Sí, todas» o «Sí, así» a
  cada sección:
  - §5: las 49 entradas que se cierran sin acción;
  - §2.a: las 102 en que recomendaba no hacerlas;
  - §2.b: las 73 en que recomendaba hacerlas, con su OK a D1–D25 de la 031 y a D1–D22 de la 032;
  - §3: los pedidos;
  - §4: buscar solo las fuentes de dos listas;
  - §2.c: el criterio de las fichas;
  - §1: las specs 038 a 051 y su orden.

  `spec/plan-de-cierre.md` pasa a «aprobado», con esas respuestas, los ajustes al aplicarlo y la lista final de cada
  spec nueva.
- **`spec/pendientes.md`, aplicado**. Cada una de las 413 entradas que estaban abiertas lleva ahora una de dos líneas:
  - «**Cierre (2026-12-17)**», con su porqué, en las 237 que se cierran. Su título lleva «(cerrado sin hacer: decisión de la
    propietaria, 2026-12-17)», salvo las tres que resuelve el OK (031-01, 031-02 y 032-01);
  - «**Plan (2026-12-17)**», con su destino, en las 176 que quedan abiertas: una de las specs 038 a 051 (121), una
    fuente de la lista A o la B (35) o un pedido (20).

  Los índices ya no listan las cerradas y sus totales están recontados. El resumen dice ahora 462 entradas: 176
  abiertas, 52 resueltas y 234 cerradas sin hacer.
- **Los pedidos, redactados y sin enviar**, en `spec/pedidos/`:
  - a OGR-Core, 14 puntos (el flujo con Q4 y Q8, kr por elemento, condiciones nuevas y dentro de una fase, la velocidad
    intermedia, el `.ogr` por contorno, el DXF, el hijo en un programa congelado, el pool y lo administrativo);
  - a OGR-GUI, la propuesta de la 037 y el ángulo del enganche ortogonal;
  - una nota para la sesión de OGR Slip2D: leer el `.ogrfem2d`, la paleta y los puntos, y si quiere las estimas
    puntuales.

  No se envía nada sin el OK de la propietaria.
- **Las specs 031 y 032, cerradas por la propietaria**: su `spec.md` lo dice en la cabecera.

## Qué se encontró al aplicarlo

- **Seis entradas abiertas no estaban en ningún índice**: 009-10, 029-11, 030-09, 031-14, 032-16 y 036-05. Por eso el
  resumen contaba 413 abiertas y los índices, 407. Cinco eran registros de un reparto ya hecho y se cierran. La sexta,
  031-14 (la ventana XFEM sin revisar en pantalla), va a la spec 040.
- **Algunas entradas cambian de destino por coherencia**, como se dijo al presentar cada sección:
  - los drenes (019-09 y 036-02), el levantamiento por helada (030-07) y el no drenado dinámico (028-14) se cierran
    con las entradas de la §2.a que los reunían;
  - 020-13 va a la 038 con 016-01, y 011-06 a la 044 con 007-04;
  - 017-08, 036-07 y 031-07 se cierran porque no se cumple su condición: abrir XFM-13, o conseguir Dight (1982).
- 004-02 se había clasificado entre las que se hacen, pero su recomendación era entregarla a Slip2D y cerrarla aquí.
  Así se aplicó.

## Suite

La suite entera con el registro (`--jobs 8`): ver el commit.
