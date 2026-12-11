# OGR FEM2D v0.0.79

**Spec 020, parte B (T5 a T8): el sismo, las grietas de tracción, la curva potencial y las
variaciones con la profundidad en el modelo, el archivo, la traducción, la apertura de OGR Slip2D,
las operaciones y el informe.**

## Lo nuevo

- **El modelo** (`model/model.py`): `Stage.kh`, `kv` (x a la derecha, y arriba, totales por fase);
  la ley `power_curve` (`pc_a`, `pc_b`, `pc_d`, `pc_dilation`, r = 0 por defecto); `Variation`
  (E o c, desde una cota o desde la cima del estrato, gradiente por metro y corte) y
  `Material.variations`; el contorno `tension_crack` (abierto, x estrictamente monótona, parte las
  regiones) y `TensionCrack`, el agua de cada grieta (seca, llena, en porcentaje, bajo una cota, a
  una profundidad). Reglas `crack`, `variation` y `seismic`; una variación o un valor de agua que no
  hace nada se niega (regla 7).
- **El archivo, versión 15**: lee la 14 sin nada de eso. La huella no se mueve en un modelo sin
  ello.
- **La traducción**: kh y kv a cada fase del motor; `model/variations.py` da a cada punto el valor
  de E o c (la ley lineal con corte del núcleo, `cohesion_at`; la cima del estrato, en la vertical
  del punto dentro de su región; un valor E ≤ 0 o c < 0, error con el punto); `model/cracks.py`, la
  zona (los elementos por encima de la grieta, por su centroide), σt = 0 de Mohr-Coulomb (donde c >
  0) y d = 0 de la curva por punto, y el agua de la grieta como presión intersticial con
  `TensionCrackProperties.water_level_at` del núcleo, la mayor con la de un nivel freático. Otra ley
  en la zona, negada. Lo que decide el resultado (regla 12): kh y kv de cada fase, el agua de cada
  grieta, las variaciones, la curva (con «la integra la referencia en Python»).
- **La apertura de Slip2D** (D20): el sismo en la fase, kh con el signo del sentido de la rotura y
  kv cambiado de signo; cada grieta con su agua, sus extremos puestos en el contorno exterior y las
  partes de las regiones que corta asignadas a su material; la curva potencial con c = 0 y sin
  ondulación; los no drenados (constante, desde la cima, desde una cota) como Mohr-Coulomb con φ = 0
  y su variación. No viene, y se dice: el exceso sísmico, los acelerogramas, el agua de la grieta
  por superficies, la curva con c o W.
- **Las operaciones**: `stage_seismic` (con `onward`), `tension_crack_set`, `boundary_add` del tipo
  `tension_crack`, `material_set` con la curva y `variations`. Borrar la grieta o cambiar su tipo se
  lleva su agua.
- **El informe**: la línea de la ley de la curva; lo demás, en lo que decide el resultado.

## Lo encontrado

- **Shapely no parte una región por una línea que acaba en su borde**: al abrir una grieta de Slip2D
  cuyos extremos están sobre el contorno, la banda no recibía asignación. La línea se alarga un
  pelo (10⁻⁶ del tamaño) por sus extremos para partir.
- **El nivel del terreno de la grieta se busca en la malla** (`water._Mesh.ground`, un pelo a cada
  lado de x), así que la presión de la grieta coincide con la hidrostática de la columna a 10⁻⁶, no
  al último bit.
- La clave de la rigidez elástica guardada lleva ya las leyes por punto (parte A); un test que leía
  su penúltimo campo, al día.

## Los tests

`tests/test_ssr_complements_model_v0079.py` (22): el archivo 15 de ida y vuelta, la 14 sin nada, la
huella; las reglas; la traducción (el sismo, cota = cima en un estrato horizontal, el corte y el
valor negativo, la grieta seca = una franja con σt = 0, la llena = la hidrostática de su columna,
cada modo mueve la presión, la mayor con un nivel freático, otra ley negada, d = 0 en la zona, lo
que decide el resultado); la apertura de Slip2D (el signo del sismo, la grieta con su banda, la
curva, los no drenados); las operaciones y las ediciones.
