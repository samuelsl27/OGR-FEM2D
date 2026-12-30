# v0.0.192 — El SSR calcula aunque solo se reduzca una junta (031-18)

Fecha: 2026-12-30.

Una versión puntual que corrige la anomalía 031-18, anotada en la v0.0.191 y encargada después. Afecta a los modelos con
SSR en los que lo único que se reduce es una junta. No cambia ningún factor de los que ya se calculaban.

## Qué hay

- **El SSR de un modelo cuya única resistencia reducible es la de una junta da su factor crítico**, con la roca elástica
  o sin marcar. Antes el programa se negaba a calcularlo.
- **En el motor**, `strength_reduction.reducible` cuenta también los tramos XFEM cuya ley se reduce, como ya contaba los
  elementos junta de las conformes (015, D11; 031, D15).
- **En el modelo**, la regla `ssr_material` se da por cumplida con un material plástico marcado o con la propiedad de una
  junta que esté marcada, no sea elástica y la use una junta (conforme o XFEM), una interfaz o un pilote.
- **Se sigue negando** cuando no hay nada que reducir: la junta sin marcar o elástica, una propiedad que nada del modelo
  usa, o una que solo usan los planos de una roca diaclasada sin marcar (esos van con la marca de su material).
- El aviso de esa regla dice ahora que también vale marcar una propiedad de junta, y dónde.
- El motor en Rust no cambia: el crate sigue en la 0.0.188.

## Qué se encontró

- **Había dos negativas, no una.** La 031-18 describía la del motor. Al calcular el mismo modelo por el programa salió
  otra anterior: `ssr_material_problems` pedía un material plástico marcado sin mirar las juntas. Es de la spec 009,
  cuando no había juntas, y la 015 no la tocó. Con solo la primera corregida, el modelo se habría seguido negando.
- **La segunda negativa era también para las juntas conformes, las interfaces y los pilotes**, desde que el modelo los
  tiene (v0.0.55 y v0.0.60). El test de la 015 de un bloque que desliza sobre una junta no la vio porque llama al motor.
- **El número de elementos reducidos contaba ya los elementos junta**, y ni el informe ni la documentación lo decían.
  Ahora lo dicen. Con juntas XFEM reducidas, ese número sube en sus tramos respecto a los `.h5` anteriores; es
  informativo y no entra en el cálculo.

## Medidas

La columna del caso 082 (5 × 10 m, junta a 45° con c = 1 y φ = 30°) con 0.8 veces su σ1. La tensión es uniforme, así que el F
sale de la solución de Jaeger (Jaeger, Cook y Zimmerman 2007, ec. 3.28): F = (c + σn tan φ)/τ = 1.10566.
En el programa es la misma columna a otra escala: 100 kPa encima y c = 26.4 kPa, con el mismo F.

| Modelo | Intervalo del SSR | F de la solución |
|---|---|---|
| Motor, roca de Mohr-Coulomb sin marcar | 1.1031–1.1063 | 1.1057 |
| Motor, roca elástica | 1.1031–1.1063 | 1.1057 |
| Motor, roca que aguanta 1.04 σ1, marcada | 1.0219–1.0250 | 1.0242 (el de la roca) |
| Motor, la misma sin marcar | 1.1031–1.1063 | 1.1057 |
| Programa, junta XFEM y roca elástica | 1.1000–1.1063 | 1.1057 |
| Programa, junta XFEM y roca sin marcar | 1.1000–1.1063 | 1.1057 |
| Programa, junta conforme y roca elástica | 1.1000–1.1063 | 1.1057 |

## Tests

- `test_ssr_joint_only_v0192.py` (9): los modelos de la tabla contra el F de la solución; el número de reducidos, en el
  `.h5` y en el informe; y las negativas, antes de escribir nada. La roca que aguanta 1.04 σ1 se comprueba con un ensayo
  a cada lado de cada F, porque la búsqueda entera tarda casi tres minutos.
- Con el código anterior fallan 6. Los otros 3 son las dos negativas y la roca de 1.04 σ1, que va por ensayos sueltos y no
  pasa por la comprobación corregida: vigila que la marca de la roca mueva el factor.
- **Mutaciones**: ocho, y todas hacen fallar algún test. En el motor, no contar los tramos XFEM y contarlos todos. En el
  modelo, no mirar las juntas, si algo usa la propiedad, la marca, el criterio, los pilotes o las interfaces.
- La suite entera, ya unida a la v0.0.191, con la cabecera `shared: ogr_core 0.2.40`, Python 3.14 y NumPy 2.5.5 en
  Windows: 3077 de 3077, con `--jobs 8` y sin fugas. Con el núcleo v0.2.38, lo mismo.
