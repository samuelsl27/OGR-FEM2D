# Los bulones en el motor

> Spec 014 (D2–D6, D8–D13; v0.0.49). Las decisiones, con su porqué, en
> `spec/completed/014-bulones/spec.md`; los campos, en `entrada.md`. Código:
> `ogr_fem2d/engine/reference/bolt.py` (la referencia, que usan todas las variantes, D11),
> `engine/analysis.py` y, fuera del motor, `model/bolts.py` (los cruces con la malla). Tests:
> `tests/test_bolts_engine_v0049.py`, `tests/test_bolts_stages_v0049.py`.

Cr91 es Crisfield (1991), vol. 1; Z&T, Zienkiewicz y Taylor (2000), vol. 1; dSN, de Souza Neto,
Perić y Owen (2008). Pequeños desplazamientos. Tracción positiva (regla 10). **Todo por metro fuera
del plano** (D6): el modelo divide por la separación de los bulones y multiplica los resultados.

## El bulón: una cadena de barras (D2)

Un bulón es **recto**, de su cabeza a su cola; **e** es su dirección (de la cabeza a la cola) y s la
longitud desde la cabeza. Sus **puntos**: la cabeza, los **cruces con los lados de la malla** (con
el lado curvo de un T6, su curva), la cola y, en un anclaje, el paso del tramo libre al de
interfaz. Entre cada dos puntos, **una barra de dos nudos** (Cr91 §2.1: funciones lineales, axil
constante, N = EAε, ec. 2.8; fuerzas internas q_i = N l b, ec. 2.17; rigidez EA l b bᵀ, ec. 2.23,
sin el término de tensión inicial). Con las barras entre cruces, cada una queda dentro de un
elemento, donde sus funciones de forma son suaves.

Cada punto es **propio** (un grado: su desplazamiento según e) o **atado** a la roca: su
desplazamiento según e es e·Σₐ Nₐ(L_p) uₐ, con **las funciones de forma de su elemento entero** (T3 o
T6) en las coordenadas de área del punto (el mapa invertido, `loads.local_coordinates`). Son los
mismos números con que una fuerza puntual se reparte entre los nudos (Z&T §2.2.4, ec. 2.10,
`loads.point_forces`). Un punto sobre un lado o un nudo está en varios elementos: se ata al primero
**activo** en la fase de sus candidatos.

| Tipo | Puntos | Barras |
|---|---|---|
| Anclado en los extremos (y puntal) | cabeza y cola, atadas (solo ellas tienen que estar en la malla) | una, sin interfaz, tesada |
| Totalmente adherido | los cruces, todos atados | entre los cruces, sin interfaz (las barras independientes del manual) |
| Con interfaz (fricción, clavo) | todos propios; la cabeza atada si tiene placa | con interfaz |
| Anclaje | la cabeza atada (su placa); los demás, propios | la libre (tesada) hasta el tramo adherido, y las de este con interfaz |

## La interfaz (D2, D3)

A lo largo de una barra k de longitud L, en el elemento h que la contiene, la **fuerza por unidad de
longitud τ = k δ**, con el deslizamiento δ = u_barra − e·u_roca (según e) y k la rigidez de la
interfaz (fuerza por unidad de longitud de bulón y de deslizamiento, «kN/m/m»). De la energía
½∫kδ² ds (las fuerzas consistentes de Z&T ec. 2.15): fuerzas Σ w δ_rowᵀ τ y rigidez Σ w k δ_rowᵀ
δ_row, en **3 puntos de Gauss** por barra (pesos w L/2; exacta con un T6 elástico, grado 4 a lo
largo de una recta), con δ_row = (1 − t) a_k + t a_k+1 − e·N_h(x(t)). Es **simétrica y acopla la
barra y la roca**: el manual de la referencia la escribe sin esos términos cruzados (T02 §1.8),
y sin ellos la roca no recibiría la fuerza del bulón.

El signo: un arranque (el bulón sale de la roca, hacia −e) da τ < 0 en la cabeza.

## Las leyes (D3, D4, D5)

Desde el estado del inicio del escalón con los incrementos del escalón entero (dSN, Box 4.2, como
los puntos de los triángulos), con la ley uniaxial perfectamente plástica (dSN Box 6.1 con H = 0, y
su retorno, Box 7.1):

- **El acero**: N = N₀ + EA Δε. Sin capacidad, elástico. Con ella, el límite de tracción es la
  **capacidad** mientras la barra no está marcada y la **residual** cuando lo está; por encima, el
  límite y tangente 0. **A compresión, elástico**. Una barra sin marcar que pasa su capacidad la
  **alcanza**: si la residual es menor, al converger el escalón el solver la marca y **repite el
  escalón** (la caída frágil de la spec 008, D5 bis, con su propio estado); si no (residual igual a
  la capacidad, o ninguna), se marca a la vez: perfectamente plástica.
- **La interfaz**: τ = τ₀ + k Δδ, acotada en ±q_max (tangente 0: «desliza»); sin q_max, elástica.
  Sin residual.
- **La fuerza constante**: ver el pretensado.

El estado de una barra: (N, marca, τ₁, τ₂, τ₃, δ₁, δ₂, δ₃).

## El pretensado (D5)

Solo en el anclado y en el anclaje, sobre sus barras **tesadas** (el tramo libre). T0 no supera la
capacidad.

- **Fuerza constante en la fase de instalación** (por defecto): en la fase en que el bulón entra,
  sus barras tesadas son la fuerza T0, **sin rigidez**: la roca se mueve como bajo dos fuerzas T0
  según e en sus extremos (lo comprueba un test). Desde la fase siguiente, una barra que parte de
  T0. Es el bloqueo después de tesar.
- **Con rigidez**: la barra entra con N = T0 y lo que ceden sus extremos se lo quita:
  N = T0 + (EA/L) e·(u_cola − u_cabeza).

Las dos son el estado con que la barra entra; su fuerza interna no equilibrada es carga de la fase
(el solver ya resta las fuerzas internas del inicio).

## Las fases (D8)

El sistema de una fase tiene 2 grados por nudo, después uno por giro de viga (spec 013) y después
**uno por grado propio de cada bulón instalado**. Un bulón que entra lo hace con sus barras a cero (o
a T0) y sus grados propios desde cero; uno que sale deja de sumar, y lo que aportaba pasa a ser carga
(como el revestimiento de la 013, D9; `fases.md`). Si un punto atado o una barra con interfaz de un
bulón instalado no tiene ningún candidato activo, la entrada se rechaza con el bulón y la fase
(regla `bolt_host`): se retira antes. Un bulón **une las piezas** a las que se ata (spec 012, D7);
sus grados propios no se sujetan nunca.

## Las cargas (D9)

`BoltLoad`: una fuerza **total** según e sobre un punto propio (un arranque es negativo). Sobre un
punto atado sería una carga puntual en la roca, que ya existe.

## Los resultados (D13)

Por fase y bulón (`BoltForces`, por metro): por barra, s al principio y al final, N, si está en su
límite en el último escalón, si está marcada y si era una fuerza constante; por punto de Gauss de
sus interfaces, s, τ, δ y si desliza; por punto, s y su desplazamiento según e. Además, el estado de
las barras y los desplazamientos de los grados propios, para la fase siguiente.

## Lo que no hacen

- El cable de cordón simple (sin formulación, D1); la interacción con las juntas (spec 015).
- Axisimetría (D12): se rechaza.
- En el SSR, los bulones entran **sin reducir** (D10).
- **La singularidad de un punto atado**: en 2D, una fuerza en un punto da un desplazamiento que
  crece con el logaritmo del tamaño del elemento; los extremos de un anclado (y los de un adherido)
  ceden más al refinar la malla. Es la razón de que el caso de STR-21 sea una comparación (D15).
