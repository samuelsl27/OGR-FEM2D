# OGR FEM2D v0.0.96

**Spec 022, parte F4 (T18): el escalón del cálculo de la fuente para Duncan-Chang (D33) y el caso
063 (`VER-STR-15`), un hallazgo.** La propietaria pidió (2026-12-13) evaluar las tres salidas que
dejó abierta la v0.0.95 —la rama de cada punto fijada por escalón, el esquema sin iteraciones de la
fuente o dejar la ley como estaba— con la bibliografía, y aprobó la recomendada.

## La evaluación

- **Lo que fallaba es la ley de la fuente en un Newton, no el Newton**: su respuesta es discontinua
  en la carga neutra (Et o Eur según el signo del escalón) y en S = 1 (de (1 − Rf)² Ei a E_f, del
  orden de 10⁻⁴ Ei); los puntos en rotura viven a q constante, justo en la carga neutra. Con una
  respuesta discontinua puede no haber equilibrio exacto que encontrar. Las leyes elastoplásticas son
  continuas ahí porque el multiplicador plástico se anula; esta no.
- **Medido en 064** (r = 1): el Newton completo, el Newton con la rama fija por escalón y el Newton
  modificado (la matriz del inicio del escalón, el que Potts y Zdravković 1999, cap. 9, encuentran
  más robusto) no pasan de 5 psi; el modificado estricto no termina 2.5 psi en 15 min.
- **El esquema de la fuente** (págs. 1642 y 1646): lineal en cada incremento, con el módulo de las
  tensiones medias estimadas extrapolando las del incremento anterior. Potts y Zdravković (cap. 9)
  avisan de que el método tangente deriva y depende del tamaño del incremento; aquí esa dependencia
  se mide con el número de escalones (regla 12), y la ley de la fuente es incremental: su solución es
  el límite de escalones pequeños.
- **Mantener el módulo volumétrico en rotura** quitaría la dependencia de los escalones cerca del
  hundimiento (medido), pero no tiene fuente para esta ley: no se hace.

## Lo nuevo

- **D33, el escalón del cálculo** (`DuncanChang.increment`, `duncan_chang.source_step`): σm = σ0 +
  Δσprev/2 con Δσprev el cambio del escalón anterior del punto (0 en el primero), la rama decidida en
  σm, Δσ = D(σm) Δε y la tangente D(σm). El solver lo llama en lugar de `integrate`
  (`solver.integrate_laws`): cada escalón queda en equilibrio con su primera corrección. Cinco
  estados por punto: qmax y Δσ. La actualización exacta de D25 queda para el punto (el banco con
  `exact=True` y el caso 062); por defecto el punto del banco integra con el escalón del cálculo, y
  la identidad punto–probeta sigue a 1e-8.
- **Lo que dice el resultado** (regla 12): el esquema del escalón, «las tensiones medias del
  escalón, extrapoladas», sin iteraciones y dependiente del número de escalones.
- `tests/test_duncan_chang_step_v0096.py`: el escalón lineal y su tangente, la media extrapolada, la
  rama en la media, el estado; la zapata de 064 llega al final con una corrección por escalón; el
  orden (segundo en carga primaria contra la hipérbola, primero en una recarga que pasa qmax).
- **063 medido** (`comprobaciones/estudio_063_064.py` y `.txt`): r = 1 a 4, uno y cuatro escalones.

## Lo encontrado

- **063 es un hallazgo** (regla 6), para la propietaria: a 1.5 t/ft² la malla converge (0.0709 y
  0.0719 m con r = 3 y 4) pero el asiento es un 49 % mayor que el de la fuente (0.0482 m; tolerancia
  20 %); a 2.0 t/ft², el doble y −4.3 % de r = 3 a 4; a 2.5 y 3.0 el asiento salta con la malla y
  con los escalones. El tramo elástico cumple (a 0.25 t/ft², −1.8 % de la ec. 16). Sin malla fijada
  y pendiente en la suite con su motivo; la tolerancia no cambia.
- **El escalón del cálculo y los tests de D25**: el punto del banco integraba con `integrate`; los
  tests de la ley exacta (`test_duncan_chang_engine_v0093`) y los valores de 062 llevan ahora
  `exact=True`. Con el escalón del cálculo el error en una recarga que pasa qmax es de primer orden
  y no monótono (donde cae el cruce dentro de su escalón lo mueve).
- **El suelo del redondeo**: en 064, pasado el hundimiento (más de 0.5 m de asiento), el residuo
  relativo de un escalón lineal se queda en 1e-7, por encima de la tolerancia; el motor corta el
  escalón y sus mitades convergen. Un escalón partido extrapola el escalón anterior entero (D33).
