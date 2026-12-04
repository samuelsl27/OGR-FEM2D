# OGR FEM2D v0.0.23

**Spec 008, lo que apareció al repasar los requisitos para cerrarla: el informe y la interpretación
fallaban con Hoek-Brown o con valores residuales; el informe no decía ni las leyes ni los puntos
plastificados; y el factor de resistencia en los puntos se juzgaba con la marca del elemento.** En
`main`.

## Lo que se encontró

1. **Con un material de Hoek-Brown, o con un Mohr-Coulomb con valores residuales, el informe y la
   interpretación daban un error** (`TypeError`), desde la v0.0.20. Entre lo que decide el resultado
   (regla 12) esos materiales tienen valores que son varios números (los residuales; mb, s y a), y el
   informe solo sabía escribir uno. La interpretación dice lo que decide el resultado junto al campo
   (RF-20), así que **tampoco se podía abrir**. Ningún test abría el informe ni la interpretación con
   esas leyes: los de la v0.0.20 probaban los valores, no la ventana que los escribe.
2. **RF-16 pide el estado de plastificación y el factor de resistencia «en las consultas, en la
   interpretación y en el informe», y el informe no los tenía.** `report/info.py` no se había tocado en
   la spec, aunque el plan lo listaba en la parte C. Tampoco decía los parámetros de un material
   plástico: de un Mohr-Coulomb salían E, ν y el peso, y la cohesión y el rozamiento no estaban en
   ningún sitio.
3. **El factor de resistencia de un punto de integración se juzgaba con la marca de su elemento.** D10
   dice «con los parámetros del estado del punto». Con un punto roto en el elemento, los puntos
   intactos de ese elemento se juzgaban con la resistencia residual y salían por debajo de 1 (0.74 en
   el túnel de los tests), como si estuvieran más allá de su resistencia. Se vio al escribir el menor
   factor en el informe.

## Lo que hace ahora

**Varios números de un valor se escriben uno a uno**, en el informe y en la interpretación
(«1000, 30, 0»).

**En «Materiales»**, debajo de cada material plástico, su ley con sus parámetros como los guarda el
modelo, en las unidades que se muestran: Mohr-Coulomb (c, φ, ψ, el corte a tracción o «ninguno»),
Drucker-Prager (c, φ, ψ y el ajuste), Hoek-Brown como se dio (σci, mb, s, a, o σci, GSI, mi, D; y mg).
Los valores residuales, en una fila suya, solo si los hay. Un material elástico queda como estaba.

**En «Resultados»**, por cada fase resuelta de unos resultados calculados con alguna ley plástica:

- los puntos que plastificaron en el último escalón: cuántos de los de los elementos activos, por
  corte y por tracción; y cuántos están en su resistencia residual, plastifiquen o no (el modo de
  cada punto, D11);
- el menor factor de resistencia en los puntos, dónde está, y cuántos puntos no tienen número (en
  tracción o hidrostáticos, D10). Los puntos de una región excavada no cuentan.

Lo dice de los resultados, no del modelo: con resultados obsoletos (el material cambiado después de
calcular) las filas son las de lo que se calculó. Unos resultados de antes de la v0.0.20, que no
guardaban el modo, no dicen nada de esto. Todas las líneas, con su español.

**El factor de resistencia en los puntos de integración, con la marca del punto**
(`queries.View.point_values`): en la consulta de todos los puntos, en el resumen y en el informe. Así
ninguna tensión que el motor haya guardado da menos de 1, y un punto que plastifica por corte da 1,
también en un modelo frágil. **En los nudos y en un punto cualquiera de un elemento se sigue juzgando
con la marca del elemento** (roto si alguno de sus puntos lo está): ahí no hay un punto de integración
al que preguntar. Por eso el dibujo del factor, que va por los nudos, puede bajar de 1 en los elementos
del frente de rotura. Dicho en `docs/resultados/formato.md`.

## El banco, con el motor de la v0.0.22

Los dos casos que no van en la suite, medidos con su malla y con el motor que quedó en `main`
(`validacion/banco.py`; salida en `comprobaciones/estudios_2026-12-04/banco_v0022_2026-12-04.txt`):
**2 de 2 cumplen.** El 009 (zapata corrida c–φ), +1.471 % con Mohr-Coulomb y +1.470 % con
Drucker-Prager ajustado en deformación plana (el cono exterior, 2.388 veces; el interior, 1.155), los
mismos números que antes de D5 bis y de partir la función del punto. El 010 (zapata circular), +2.074 %
con una meseta del 0.017 %, por primera vez con el banco y no con el script del estudio. 16 y 48
minutos.

## Los tests

`tests/test_report_laws_v0023.py` (14 tests). Lo que el informe dice se compara con lo que el archivo
de resultados guarda por otro lado (las marcas `plastic`, escritas aparte del modo) y con la operación
`results_yielded`. El menor factor de resistencia es 1 donde algún punto plastifica (un punto que
plastifica está en su superficie, donde el factor vale 1 por definición) y mayor que 1 donde ninguno
lo hace. La interpretación se abre con valores residuales y con Hoek-Brown, y el informe en español
dice las líneas nuevas en español.

Mutaciones, 14 de 14 cazadas: la fila de la ley, quitada; la cohesión sin pasar a las unidades que se
muestran; la fila de residuales, siempre; la tracción contada como corte; en residual, todos los
plastificados; el menor factor, el mayor; los puntos sin número, sin contar; los puntos excavados,
contados; el total, con los puntos excavados; las filas, también en un modelo elástico; plástico por el modelo y no por los resultados; los
puntos, con la marca de su elemento; una lista sin escribir; la lista, cruda en la interpretación.
