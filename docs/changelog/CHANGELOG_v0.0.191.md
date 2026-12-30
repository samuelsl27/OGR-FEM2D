# v0.0.191 — Una junta XFEM cerca de un nudo ya no resiste de más (031-17)

Fecha: 2026-12-30.

Una versión puntual que corrige la D4 de la spec 031 (cerrada), con el OK de la propietaria para prepararla («Sí,
prepáralo», 2026-12-30). Afecta a los modelos con juntas XFEM desde la v0.0.140. Las juntas conformes no cambian. Se
preparó como v0.0.190, y ese número salió antes con la fijación del núcleo.

## Qué hay

- **Una junta XFEM que pasa a menos de 3·10⁻⁴ del elemento de una esquina de la malla pasa por ella** (`NEAR`, en
  `mesh/xfem.py`). Antes, el trozo que cortaba allí, una astilla, se unía al resto del soporte del nudo.
- Solo se dobla el corte de los elementos. Los tramos conservan los extremos, la longitud y la dirección de la junta
  dibujada.
- El criterio de área de las fuentes (Daux et al. 2000, ecs. 18–19; Wells 2001, ec. 5.25) se queda para lo que ellas
  lo ponen, que el sistema no sea singular: τ pasa de 10⁻⁴ a 10⁻¹⁰.
- El informe dice por cuántas esquinas pasa cada junta y a qué distancia (regla 12). La ayuda y `docs/motor/xfem.md`
  («Las astillas»), al día.
- El motor y el crate de Rust no cambian: el crate sigue en la 0.0.188.

## Qué se encontró

- **El fallo de macOS era del programa, en cualquier sistema.** El caso 082 (una columna sobre un plano de debilidad)
  fallaba solo en la CI de macOS: `str06_40` aguantaba 1.005 veces su resistencia. No es el sistema: al mover los
  extremos de la junta 3 ulp, en Windows, el mallador da otras mallas, y las que dejan cuatro astillas unidas fallan
  igual. La malla de macOS no se ha visto; que sea una de esas es una deducción.
- **La astilla unida es un puntal a través de la junta.** La 031 decía que su tensión no representa nada y que su área
  es despreciable. Su rigidez no lo es: tiene un nudo a cada lado, y cuanto más desliza la junta, más carga toma. Con
  la roca de Mohr-Coulomb llegaba a 75 MPa y no rompía. La columna aguantaba entre 1.025 y 1.072 σ1.
- **El factor de seguridad salía alto.** En esa columna, con la junta a 45° y a 10⁻³ de una fila de esquinas, el SSR
  daba 1.147; la solución es 1.106.
- **Lo tapaba otro fallo.** Hasta la v0.0.183 el cálculo se paraba al llegar un punto al vértice de Mohr-Coulomb con
  ψ = 0, y eso pasaba justo en σ1. Con el vértice resuelto (v0.0.184), el cálculo sigue y la astilla se nota.
- **Bajar τ no basta**: el mismo puntal aparece con la junta más cerca del nudo.
- **Doblar la junta tampoco**: con la normal del tramo doblado, el quiebro frena el deslizamiento. Por eso se conserva
  la dirección dibujada.
- **Una junta por los lados de la malla que otra cruza a mitad de un lado** daba al tramo entero la parte de uno de los
  dos lados del cruce. En el parche, un error del orden de la presión. Corregido: un tramo por cada par de partes.
- **Una junta que cruza un lado casi en paralelo** (menos de 2·10⁻³ rad) tampoco daba el parche: cada elemento
  prolongaba el corte 10⁻⁹ más allá del lado, el cruce quedaba en dos sitios y se unían partes de lados distintos.
  Corregido: el corte, en el lado.
- **Con la junta entre 10⁻⁶ y 10⁻⁸ de un nudo**, la tensión en la astilla llegaba a un millón de veces la presión
  aplicada. Con la regla nueva no hay astilla.
- **La nota del 082 sobre STR-27 a 45° con h = 0.25 m** (0.23–0.34 % de error, «7 astillas unidas») era esto. Con la
  regla nueva, 1.000000 σ1 en las dos presiones. La ficha no se toca.
- **Un test pasaba gracias a este defecto.** `test_rule_7_the_choice_moves_the_number` (`test_xfem_model_v0140.py`) pide
  que la junta XFEM y la conforme den números distintos, y lo pedía bajo una presión uniforme, donde las dos dan la
  solución exacta. Con la regla anterior, las astillas desviaban la XFEM 1.8·10⁻⁸; con la nueva solo queda el redondeo
  (4·10⁻¹⁴), y en la CI de Linux con Python 3.13 los dos números salieron idénticos. Salió en la primera CI del PR.
- **Una anomalía nueva, sin corregir (031-18; regla 6)**: el SSR se niega si lo único marcado para reducir es una junta
  XFEM («no element has a strength to reduce»), aunque sus ensayos sí la reducen.

## Medidas

- Las diez mallas del 082 con alguna astilla (30°, 40° y 45°, de mover los extremos de la junta ≤ 3 ulp): cinco no
  rompían; ahora las diez rompen en σ1, y también las otras 24 mallas distintas que salieron en esos ángulos.
- El parche elástico con 1, 2 y 3 juntas al azar, muchas apuntadas a un nudo (3300 modelos de cada elemento): ninguno
  por encima de 2·10⁻⁴ de la presión en la roca. En las partes de menos del 1 % del elemento, 3 % en el peor (T6, tres
  juntas). Con la regla anterior y 1200 modelos de cada uno, uno de cada tres o cuatro pasaba de 10⁻³ en la roca.
- El límite de 3·10⁻⁴, en `docs/motor/xfem.md`: ahí, mover la junta y el redondeo cuestan menos de 10⁻³ de la presión.

## Tests

- `test_xfem_slivers_v0191.py` (11), sobre una malla regular, así que la distancia de la junta a los nudos se elige y
  es la misma en todos los sistemas: la columna rompe en el σ1 de Jaeger y su factor crítico es el de esa solución a
  cualquier distancia; el parche; los dos defectos del corte; y la junta que pasa por una esquina conserva su longitud y
  su dirección. Con el `mesh/xfem.py` anterior fallan 8; los otros 3 comprueban la regla antigua y una junta que ya
  pasa por los nudos.
- El factor crítico cierra la 031-11: el SSR con XFEM no tenía test.
- **Mutaciones**: seis. No pasar por la esquina, eso más la regla de las fuentes, dejar el quiebro en los tramos, el corte
  con su 10⁻⁹ de más y el tramo entero en el lado hacen fallar algún test. Dejar el vértice dibujado junto a la esquina,
  no: queda un ramal que no corta nada, y el resultado es el mismo.
- `test_xfem_v0139.py`: el test de τ pide ahora sus dos valores (10⁻⁴ y 0), que antes eran el de por defecto y 0.
- `test_xfem_model_v0140.py`: la regla 7 se mide ahora bajo una presión en triángulo, que ninguna de las dos mallas
  contiene: la elección mueve el asiento 7.9·10⁻⁵ con h = 1 m y 5·10⁻⁷ con h = 0.25 m, y el test pide más de 10⁻⁶. La
  presión uniforme pasa a un test nuevo, que compara las dos juntas con la solución exacta a 10⁻⁹; con el
  `mesh/xfem.py` anterior falla.
- Los casos 081 a 083 y 092 a 094, sin tocar sus fichas ni sus tolerancias, cumplen.
- La suite entera, ya unida a la v0.0.190, con la cabecera `shared: ogr_core 0.2.40`, Python 3.14 y NumPy 2.6.0 en
  Windows: 3068 de 3068, con `--jobs 8` y sin fugas. Con el núcleo v0.2.38, lo mismo.
