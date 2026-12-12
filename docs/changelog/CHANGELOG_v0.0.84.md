# OGR FEM2D v0.0.84

**Spec 021, parte B (T5 a T8): la malla mapeada y los cuadriláteros en la malla.**

## Lo nuevo

- **La malla mapeada** (D8; `mesh/mapped.py`, clase `"mapped"`): cada región de cuatro esquinas y
  sin huecos, mallada por las funciones de mezcla de Zienkiewicz y Taylor (2000), §9.12, ec.
  (9.49), con los nudos de sus lados como parámetro. Las esquinas, los puntos donde gira el
  contorno (no el que está entre dos segmentos rectos alineados: una unión en T vale). Las
  divisiones, las del paso 1 (forzadas, o ⌈L/h⌉ con `size`), igualadas en los lados opuestos: en
  cadena al mayor o al forzado, y un lado de un segmento frente a uno de varios toma su suma. Q4, Q8,
  y también T3 y T6 (cada celda por su diagonal más corta; la duda 3 del borrador). Las juntas, con
  triángulos y por los lados de las regiones, se parten como en las otras mallas
  (`mesher._split_joints`, sacado de `_mesh_once` sin cambiar nada).
- **Reglas** (`geometry`): `mapped_region` (una región sin cuatro esquinas o con huecos) y
  `mapped_divisions` (lados opuestos que no casan, o dos forzadas distintas en una cadena), con la
  región y los lados; Q4 y Q8 solo con la mapeada (`element_kind`); en la mapeada, nada del
  refinado (B, ventanas, nudos de contorno, `elements`: regla 7) y `size` si algún segmento no tiene
  sus divisiones forzadas; juntas con cuadriláteros o dentro de una región, negadas. El paso 1
  (`discretize`) da las divisiones igualadas.
- **La malla radial** (D9) con Q4 y Q8: cada celda polar, un elemento.
- **Lo común**: `engine/topology.py` (las esquinas, los lados, el polígono y el centroide de un
  elemento de 3, 4, 6 u 8 nudos); `quadratic.promote` con celdas de cuatro esquinas;
  `mesher.boundary_map` con los lados de cualquier elemento; `checks` con cuadriláteros (D7): el
  mínimo de det J del Q4, exacto en las esquinas; el del Q8, muestreado en los nudos, los puntos de
  Gauss y una rejilla de 9 × 9, y el mensaje lo dice.

## Lo encontrado

- **La comprobación de los nudos que unen abanicos suponía triángulos**: buscaba el lado entre un
  nudo y cada otra esquina del elemento, y en un cuadrilátero la esquina opuesta no es un lado
  (`KeyError`). Ahora solo los lados que existen; con triángulos, lo mismo que antes.
- **Un círculo de cuatro arcos tiene cuatro esquinas a 180°**: la mapeada lo acepta como región y el
  jacobiano rechaza las celdas de esas esquinas; un hueco circular se malla con un núcleo cuadrado y
  cuatro bloques (el caso 057).
- El área de un cuarto de corona con Q8 de lados parabólicos es la de los T6 de los mismos nudos a
  10⁻¹³, y la del anillo exacto a 5·10⁻⁷ (la flecha de las parábolas).

## Los tests

`tests/test_mapped_mesh_v0084.py` (18): el mapa bilineal en una región recta (los nudos, uno a uno);
los arcos (los nudos y los intermedios en su círculo, el área de los Q8 igual a la de los T6); dos
regiones que comparten su lado, conforme, sin huecos ni nudos colgados, con T3, T6, Q4 y Q8; las
divisiones (una fila, un trapecio, dos forzadas distintas, una unión en T, lados que no casan, el
paso 1); las negativas (cinco esquinas, un hueco, cuadriláteros en la graduada y la uniforme,
ventanas, B, nudos de contorno, sin tamaño, juntas con cuadriláteros y dentro de una región) y una
junta por el lado de dos bloques de T6 partida; la diagonal más corta; la misma entrada, la misma
malla; la radial con 4 y 8; las comprobaciones (un Q4 cóncavo, el mínimo en una esquina, el mínimo
muestreado del Q8, un nudo intermedio fuera de la mitad central). `test_mesh_input_v008`: un caso
por cada regla nueva; `test_mesh_radial_v008` y `test_mesh_structured_v002`: el 4 ya es válido.
Mutaciones, 9 de 9 (el signo del término bilineal, todos los puntos esquina, el menor en vez del
mayor, sin propagar la suma, la diagonal más larga, el mínimo del Q4 en una esquina sola, el Q8 sin
la rejilla, cuadriláteros en la graduada, la radial partida).
