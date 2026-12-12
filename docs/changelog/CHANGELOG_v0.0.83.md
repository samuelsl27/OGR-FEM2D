# OGR FEM2D v0.0.83

**Spec 021, parte A (T1 a T4): los cuadriláteros Q4 y Q8 en el motor.** Sin tocar `rust/`: la
variante de Rust lee k de la anchura de `nodes` y recibe dN/dx, dN/dy, el peso y N/r de cada punto,
así que un Q4 (k = 4) o un Q8 (k = 8) se integra en ella como un T6.

## Lo nuevo

- **Los elementos** (D2): `engine/reference/element_q4.py`, el bilineal de la ec. (8.22) de
  Zienkiewicz y Taylor (2000), y `element_q8.py`, el serendípito de la ec. (8.23), con las
  derivadas deducidas de ellas; el orden de la fig. 8.10 (las esquinas antihorarias y, en el Q8, el
  nudo del lado k, de la esquina k a la k + 1, en el lugar 4 + k).
- **La regla** (D3): `quadrature.GAUSS_2X2`, Gauss-Legendre 2 × 2 (tabla 9.1, n = 2; ec. 9.40),
  la normal del Q4 y la reducida del Q8 (de Souza Neto et al. 2008, §4.1.3; Griffiths y Lane 1999),
  en deformación plana y en axisimetría (los puntos son interiores: ninguno en el eje).
- **El elemento isoparamétrico general**: `triangle.py` recibe las coordenadas locales de cualquier
  forma (`*local`) y divide w det J por `shape.DIVISOR` (2 en los triángulos, la división de
  siempre, bit a bit; 1 en el cuadrado, cuyos pesos suman 4). Cada forma dice además `CORNERS`,
  `CENTRE`, `local_of` y `outside`, con los que `loads.local_coordinates` invierte el mapa de
  cualquiera (la carga puntual, la localización).
- **Los lados** (D10): `loads.side_nodes` con cuatro esquinas (el lado k, de la esquina k a la k + 1
  módulo 4, y en el Q8 su nudo 4 + k); las fuerzas de lado son las de siempre.
- **Las reglas de la entrada**: `element_kind` admite 3, 6, 4 u 8 nudos (uno por modelo);
  `degenerate_element` rechaza un cuadrilátero horario o no convexo (cada triángulo de tres esquinas
  seguidas, como det J en esa esquina); el lado 3 de un cuadrilátero se puede cargar; **las juntas,
  los elementos infinitos y los bulones con cuadriláteros se niegan** (D12); la plasticidad, por la
  tabla `model.VALIDATED` (ley, elemento, análisis), que de momento solo tiene los T6 (D6).
- **Las mallas del motor** (D9): `mesh_structured.rectangle` y `mesh_radial.quarter_annulus` con 4 y
  8 nudos (cada celda, un elemento; los centros de las celdas, que ningún Q8 usa, fuera).

## Lo encontrado

- **La variante de NumPy no sirve para cuadriláteros**: es la de la prueba de concepto (T6 en
  deformación plana, sin mantener desde la spec 002) y tiene k = 6 fijo. La spec decía «en las tres
  variantes» (RF-1): corregido a la referencia y Rust.
- **de Souza Neto et al. (2008), ec. (4.42)**: N2 y N4 del Q4 están cambiadas respecto de su fig.
  4.5 (la N2 impresa vale 1 en (−1, 1)). Manda Zienkiewicz y Taylor, ec. (8.22).
- **El Q8 de 2 × 2 en el hueco de Kirsch** (la familia del caso 001, comprobación de T3): 1.84, 0.33
  y 0.059 % en u_r(a) con 4 × 2, 8 × 4 y 16 × 8, donde el T6 da 79, 54 y 25 % (y 0.19 % con 32 × 8).
- **El área de un Q8 es exacta con 2 × 2**: det J tiene grado 3 en ξ y en η (x_ξ, grado 1 en ξ y 2
  en η; x_η, al revés), y la regla integra hasta el grado 3 en cada dirección; también con los lados
  parabólicos del hueco (el área coincide con la de los T6 de los mismos nudos).

## Los tests

`tests/test_quadrilaterals_v0083.py` (26): la regla (las cifras de la tabla 9.1, ξ^p η^q exactos
hasta p, q ≤ 3, ξ⁴ no); las formas (δ en los nudos, la partición de la unidad, las derivadas frente a
diferencias, los polinomios del Q4 y de la serendípita); el área y el volumen del anillo (Pappus);
det J lineal en el Q4 y la mitad del área en la esquina; **la prueba de la parcela** B y C de
Zienkiewicz y Taylor (§10.3–10.4) con Q4 y Q8 distorsionados, en deformación plana y en axisimetría,
y la C igual en la referencia y en Rust; la regla 7 (el mismo voladizo con T6, Q4 y Q8, tres
números); **el modo singular** del Q8 solo (13 incógnitas, rango 12) y no con dos (rango 23) ni en
el Q4 (fig. 9.14); las cargas de lado (1/2, 1/2 y 1/6, 2/3, 1/6) y de masa (−1/12 en las esquinas y
1/3 en los lados del Q8, la integral de sus funciones); la inversión del mapa en un Q8 con un lado
curvo; las reglas (un tipo, cóncavo y horario, el lado 3, juntas e infinitos negados, la
plasticidad todavía no); las mallas del motor (áreas, lados compartidos con el mismo nudo, det J > 0)
y el hueco de Kirsch con Q8 que converge. `test_quadrature_v002`: el 4 ya tiene regla.
Mutaciones, 8 de 8 (una esquina del Q8, una derivada de un lado, el divisor del Q4, la abscisa de
Gauss, el nudo del lado, la regla del cuadrilátero degenerado, `outside` y las juntas negadas).
