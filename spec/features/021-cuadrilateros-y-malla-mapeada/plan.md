# Plan de implementación — Spec 021, cuadriláteros y malla mapeada

> **Escrito el 2026-12-12** con D1–D19 de `spec.md`. Cinco partes (D18), **todas en `main`**: no se
> toca `rust/` (la variante de Rust lee k de la anchura de `nodes`: un Q4 o un Q8 llega con sus
> dN/dx, dN/dy, el peso y N/r por punto, como un T6). Si una tarea acaba necesitando Rust, se para y
> se propone la rama corta `dev/…` (AGENTS.md).
> - **A, v0.0.83**: el motor: las funciones de forma, la regla de Gauss, el elemento isoparamétrico
>   general, las cargas, la inversión del mapa, las reglas de la entrada, el cuarto de corona y el
>   rectángulo con cuadriláteros; la prueba de la parcela; `docs/motor/`.
> - **B, v0.0.84**: la malla: la topología de los elementos en un sitio, la promoción a Q8, la
>   calidad, la radial con cuadriláteros, la malla mapeada (`mesh/mapped.py`), el mapa de contornos;
>   `docs/malla/`.
> - **C, v0.0.85**: el modelo (el agua, el campo inicial, la grieta, las cargas de lado, lo que se
>   niega), el archivo 16, la recuperación, el dibujo y la localización, las operaciones y el informe.
> - **D, v0.0.86**: la ventana.
> - **E, v0.0.87**: los casos 057 a 060 y el cierre.

## Enfoque

0. **T0 y T0b, antes de programar.** Spec, plan y tareas en un commit; los casos 057 a 060 escritos
   antes de medir (tolerancias y protocolo del estudio de malla), en otro.
1. **Parte A.** Primero, que un modelo de triángulos dé los mismos bits (la suite entera); después
   cada elemento con sus identidades (las funciones de forma, la regla, la parcela, el elemento
   solo, las cargas), en las tres variantes.
2. **Parte B.** La malla sin Qt, con sus identidades geométricas.
3. **Parte C.** Lo que el usuario define, lo que se guarda y lo que se ve, sin Qt.
4. **Parte D.** La ventana.
5. **Parte E.** Los casos con su malla y el cierre.

## Formulación

### Los elementos (D2)

Coordenadas locales (ξ, η) ∈ [−1, 1]²; nudo a en (ξa, ηa), ξ0 = ξ ξa, η0 = η ηa (Zienkiewicz y
Taylor 2000, ec. 8.21). Orden (fig. 8.10): esquinas 0 (−1, −1), 1 (1, −1), 2 (1, 1), 3 (−1, 1);
en el Q8, los lados 4 (0, −1), 5 (1, 0), 6 (0, 1), 7 (−1, 0): el nudo del lado k, de la esquina k
a la k + 1 (módulo 4), en el lugar 4 + k.

**Q4** (ec. 8.22): N_a = ¼ (1 + ξ0)(1 + η0);
∂N_a/∂ξ = ¼ ξa (1 + η0), ∂N_a/∂η = ¼ ηa (1 + ξ0).

**Q8** (ec. 8.23), esquinas: N_a = ¼ (1 + ξ0)(1 + η0)(ξ0 + η0 − 1);
∂N_a/∂ξ = ¼ ξa (1 + η0)(2 ξ0 + η0), ∂N_a/∂η = ¼ ηa (1 + ξ0)(ξ0 + 2 η0).
Lados con ξa = 0: N_a = ½ (1 − ξ²)(1 + η0); ∂/∂ξ = −ξ (1 + η0), ∂/∂η = ½ ηa (1 − ξ²).
Lados con ηa = 0: N_a = ½ (1 + ξ0)(1 − η²); ∂/∂ξ = ½ ξa (1 − η²), ∂/∂η = −η (1 + ξ0).
(Las derivadas son nuestras, de derivar la fuente; los tests las comprueban con diferencias
finitas, la partición de la unidad y la reproducción de los polinomios de la serendípita.)

**El elemento isoparamétrico general.** `engine/reference/triangle.py` ya es el elemento
isoparamétrico de n nudos con una forma (`shape`) y una regla: J, B (3 × 2n o 4 × 2n), el peso
w det J / 2 × (2πr), la rigidez, las fuerzas internas. Se generaliza sin cambiar un bit de los
triángulos:

- las coordenadas locales de un punto son una tupla que se pasa entera a la forma (`*local`): tres
  de área en los triángulos, (ξ, η) en los cuadriláteros;
- **el peso** es w det J / D, con **D = 2 en los triángulos** (el triángulo de referencia de área
  1/2 con pesos que suman 1: la misma división de hoy) y **D = 1 en los cuadriláteros** (el
  cuadrado de área 4 con pesos que suman 4, ec. 9.40): `shape.DIVISOR`;
- cada forma dice `CORNERS` (3 o 4), `NODES_L` (las coordenadas locales de sus nudos), `CENTRE`,
  `local_of(xi, eta)` (de las dos coordenadas del Newton a las locales) y `outside(local)` (cuánto
  se sale el punto del elemento: −min L en el triángulo, max(|ξ|, |η|) − 1 en el cuadrado).

### La regla (D3)

`quadrature.GAUSS_2X2`: los puntos (∓1/√3, ∓1/√3) en el orden de las esquinas (−−, +−, ++, −+),
peso 1 cada uno (tabla 9.1, n = 2; ec. 9.40), grado 3 en cada dirección. `rule_for(n, análisis)`:
Q4 y Q8, en los dos análisis, `GAUSS_2X2`. 1/√3 = `math.sqrt(3.0) / 3.0`, como lo imprime la tabla
(1/√3), y los tests lo comparan con las cifras de la tabla y con la integral exacta de cada monomio
ξ^p η^q hasta p, q ≤ 3.

### Lados, cargas y la inversión del mapa (D10)

- `loads.side_nodes(n, k)`: esquinas c = 3 (T3, T6) o 4 (Q4, Q8); el lado k es (k, c + k, (k + 1)
  % c) en los cuadráticos y (k, (k + 1) % c) en los lineales. Las funciones del lado (dos o tres
  nudos) son las de hoy: la restricción de las del elemento a su lado (en el Q8, ξ o η = ±1 da las
  de Lagrange de tres nudos en el parámetro del lado).
- Las de masa: `body_forces` y `body_forces_at` con la regla del elemento (ya genéricas, con
  `*local`).
- `local_coordinates`: Newton desde `shape.CENTRE` en las dos coordenadas (ξ, η) del mapa (las de
  hoy en el triángulo, con L1 = 1 − ξ − η), y fuera si `shape.outside(local) > INSIDE`.

### Las reglas de la entrada (D4, D6, D7, D12)

- `element_kind`: todos de 3, todos de 6, todos de 4 o todos de 8 nudos.
- `degenerate_element`: con cuatro esquinas, el área con signo de los cuatro triángulos (k − 1, k,
  k + 1) de esquinas consecutivas, cada uno > SLIVER × (lado mayor)²: antihorario y convexo, que es
  det J > 0 en las esquinas del Q4 (en la esquina k, x_ξ y x_η son la mitad de los lados que salen
  de ella, así que det J = ½ del área con signo de ese triángulo).
- `plasticity_not_validated`: la tabla de lo validado pasa a ser un conjunto de (ley, elemento,
  análisis); los cuadriláteros entran en la parte E, cada uno con el caso que lo valida.
- Juntas, infinitos y bulones con Q4 o Q8: sus reglas (`joint`, `infinite`, `bolt`) lo dicen.

### La calidad (D7)

- **Q4**: det J = a0 + a1 ξ + a2 η (con x_ξ = α1 + α3 η, x_η = α2 + α3 ξ y lo mismo en y, el
  término en ξη se anula): su mínimo en el cuadrado está en una esquina; se evalúa en las cuatro.
  Exacto.
- **Q8**: det J en los ocho nudos, en los cuatro puntos de Gauss y en una rejilla de 9 × 9 del
  cuadrado; el menor. Muestreado, dicho en el mensaje.
- El umbral, el de hoy: det J > 2 SLIVER × (lado mayor)².

### La malla mapeada (D8)

Entrada: la de la 003 (`MeshInput`), con `settings.kind = "mapped"`, `size` (h) y los elementos
3, 4, 6 u 8. Reglas nuevas: `mapped_region` (una región sin cuatro esquinas, con huecos) y
`mapped_divisions` (lados opuestos que no casan); las ventanas, con `mapped`, se niegan
(`window`), y las juntas con cuadriláteros (`joint`).

1. **Esquinas.** En el contorno de cada región (antihorario), el punto p entre los segmentos (q, p)
   y (p, r) **no** es esquina si los dos son rectos, alineados y en el mismo sentido: |(p − q) ×
   (r − p)| ≤ 10⁻⁹ |p − q| |r − p| y (p − q)·(r − p) > 0. Tiene que haber exactamente cuatro; los
   lados son los tramos del contorno entre esquinas consecutivas, cada uno de uno o más segmentos.
2. **Divisiones.** Las del paso 1 (`discretize.divisions`): la forzada del segmento o max(la
   mínima del arco, ceil(L/h)). Después, **igualar los lados opuestos**: los lados de un solo
   segmento se agrupan (unión de conjuntos) con su opuesto de un solo segmento en cada región; un
   grupo toma la forzada de sus segmentos si la tiene (dos forzadas distintas: `mapped_divisions`)
   o la mayor de las suyas. Un lado de varios segmentos no se cambia. Después, cada región
   comprueba que sus lados opuestos suman lo mismo; si no, `mapped_divisions` con la región, los
   dos lados y sus divisiones.
3. **Los nudos de los lados**, los del paso 1 (`discretize.discretize` con esas divisiones: los
   arcos, en el arco).
4. **El interior** de cada región, con las esquinas c0 a c3 en el orden del contorno empezando por
   la de menor índice de punto, B(i) los nudos del lado c0→c1 (i = 0…n), R(j) los de c1→c2 (j =
   0…m), T(i) los de c3→c2 (el lado c2→c3 al revés) y L(j) los de c0→c3 (el lado c3→c0 al revés);
   con u = i/n y v = j/m (ec. 9.49 discreta, con N1 = 1 − u y N2 = u sobre [0, 1]):

       P(i, j) = (1 − u) L(j) + u R(j) + (1 − v) B(i) + v T(i)
                 − [(1 − u)(1 − v) c0 + u (1 − v) c1 + u v c2 + (1 − u) v c3]

   para 0 < i < n, 0 < j < m; en el contorno, P son los nudos de los lados (la ec. los reproduce
   exactamente). Las celdas (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1), antihorarias.
5. **Los elementos.** Q4: las celdas; Q8: más los nudos de los lados (`quadratic.promote`
   generalizado a celdas de 3 o 4 esquinas: en el centro del lado o en el arco); T3: cada celda
   partida por su diagonal más corta (empate: la (0, 2)); T6: los T3 promovidos.
6. **Numeración**: los puntos del paso 1 en su orden, después los nudos interiores región a región
   (j y luego i), después los de los lados (el orden de `promote`). La misma entrada, los mismos
   nudos (D11 de la 003).
7. **La salida**, la `Mesh` de la 003: región y material de cada elemento, los contornos de cada
   segmento (`boundary_map` con los lados de cualquier elemento), las notas (la clase, h, las
   divisiones de cada segmento antes y después de igualar, las esquinas de cada región, el menor
   det J relativo) y la calidad (`checks.check` con los cuadriláteros).

La identidad: en una región de cuatro lados rectos con las divisiones iguales en los opuestos, P(i,
j) es el mapa bilineal de las cuatro esquinas en (u, v) (las ecs. 9.45–9.48 con lados rectos).

### La radial y las mallas de los tests (D9)

- `mesh/radial.py`: con 4 u 8, la celda (p00, p10, p11, p01) entera; con 8, los lados de r
  constante en el arco.
- `engine/mesh_radial.quarter_annulus` y `engine/mesh_structured.rectangle`: con 4 u 8, las celdas
  enteras; el Q8 con los nudos de lado de la rejilla de medio paso (los de r constante, en el
  círculo, como el T6).

### Los resultados (D11)

- **SPR**: el polinomio de cada elemento, `basis(x, y, términos)`: T3 [1, x, y]; T6 [1, x, y, x²,
  xy, y²]; Q4 [1, x, y, xy]; Q8 [1, x, y, x², xy, y², x²y, xy²]. Las parcelas en las esquinas
  interiores de la zona; cada parcela determina su esquina, los nudos de los lados que salen de
  ella (Q8, T6) y los del contorno de sus elementos (como hoy). El ajuste propio de un elemento sin
  parcela: T3 y Q4, grado 0; T6, [1, x, y]; Q8, [1, x, y]. Los triángulos, **los mismos bits**: el
  método sigue siendo `spr-by-material/1`.
- **Dibujo**: la subdivisión del cuadrado de referencia en 2^level × 2^level celdas, cada una en dos
  triángulos, por las funciones de forma del elemento.
- **Localización y consultas**: `local_coordinates` de la forma.

### El modelo (D12, D13)

- **Lo que se niega** con Q4 o Q8, una regla nueva del modelo, `quadrilaterals`, con lo que hay:
  juntas, interfaces, pilotes, geosintéticos, infinitos, bulones, revestimientos, flujo `fem`
  (materiales con presión `fem`, el análisis de flujo) y materiales con consolidación.
- **Lo que se generaliza**: el centroide de un elemento (la media de sus esquinas) en el campo por
  estratos y la grieta; los lados en el agua (el contorno del dominio) y en las cargas de lado; el
  polígono de un elemento (esquinas y lados en orden) en la traducción y en el lienzo.

### El archivo (D14)

`FORMAT_VERSION = 16`; la 15 se lee igual (nada cambia de forma). La huella no cambia de
estructura.

## Anomalías previstas

- Q4 con ψ = 0 (058): posible bloqueo volumétrico (de Souza Neto et al., cap. 15). Si el caso no
  cumple, se reporta antes de tocar nada y la plasticidad del Q4 con ψ = 0 queda negada.
- El Q8 con 2 × 2 en la zapata (059, 060) con el vértice de la zapata: el modo de energía nula
  puede aparecer en un elemento poco sujeto (Zienkiewicz y Taylor, §10.4: «non-robust»): se mira
  en el estudio de malla.
