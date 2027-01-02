# Las juntas XFEM en el motor

> Spec 031 (D2–D12). Código: `ogr_fem2d/mesh/xfem.py` (la geometría: trozos, copias, partes y
> tramos), `ogr_fem2d/model/xfem.py` (los puntos de las partes y la entrada del motor),
> `ogr_fem2d/engine/reference/joint.py` (`SystemSegment`), `ogr_fem2d/engine/analysis.py` (las
> fases, las cargas y la fuerza de excavación de un cortado); tests: `tests/test_xfem_v0139.py`. La
> entrada, en `entrada.md`; la junta de la 015, en `juntas.md`.

## La cinemática

Una junta XFEM corta los elementos sin que la malla la siga. Las fuentes (Belytschko, Moës, Usui y
Parimi 2001; Daux et al. 2000; Moës, Dolbow y Belytschko 1999) enriquecen los nudos cuyo soporte
parte la junta con la función de Heaviside desplazada, H(x) − H(x_I), y con sus productos en los
cruces. El motor usa **la misma aproximación en otra base** (D2; Daux et al. 2000, ecs. 10–14 y §3.2):
cada nudo lleva **una copia por cada trozo en que las juntas parten su soporte**, y la parte de un
elemento cortado usa, de cada nudo suyo, la copia del trozo en que cae:

  u(x) = Σ_a N_a(x) u_{a, p(a, q)}   (x en la parte q).

Así un punto de integración de una parte es un punto normal (sus k nudos y las dN/dx del elemento):
**Rust lo integra sin saber de juntas**, y la junta que va por los lados de la malla es exactamente la
de la 015 (sus copias son las de `mesh/joints.split`). La copia de un nudo tiene el desplazamiento de
su trozo en el sitio del nudo (la función desplazada se anula en los nudos, Belytschko et al. 2001).

| Caso | Qué da (decisión) |
|---|---|
| Junta que atraviesa | Una copia por nudo cuyo soporte parte (Moës et al. 1999, pág. 5) |
| Cruce en X | Hasta tres copias (Belytschko et al. 2001, ec. 12) |
| Junta en T, extremo en otra junta | Las copias de los trozos que salen (ec. 13; la función de unión de Daux et al.) |
| Punta dentro de un elemento | La junta acaba en el último lado que cruza; los nudos de ese lado no se copian y el salto es nulo en él (D3; Moës et al. 1999, Fig. 5; Wells 2001, §5.4.1). El resultado da la longitud representada |
| Junta casi por un nudo | A menos de 3·10⁻⁴ del elemento de una esquina de la malla, la junta pasa por ella (D4, corregida en la v0.0.191: «Las astillas», abajo) |
| Astilla | Un trozo de área ≤ τ = 10⁻¹⁰ de la del soporte se une al mayor: solo para que el sistema no sea singular (D4; el criterio es el de Daux et al. 2000, ecs. 18–19, y Wells 2001, ec. 5.25) |
| Junta por un nudo | El nudo está en el trozo mayor (D4) |
| Junta por un lado | No corta elementos: es la junta de la 015 (identidad) |
| Junta sobre el contorno exterior | Error (D16) |

**Una tolerancia**: ε = 10⁻⁹ en las coordenadas de un elemento (cuyos lados miden 1 o √2): un punto a
menos de ε de una recta está en ella; un tramo más corto que 1000 ε es un punto.

## Las astillas (D4, corregida en la v0.0.191)

Una junta que pasa muy cerca de una esquina de la malla corta de su soporte un trozo casi sin área. Las fuentes lo
unen al resto (área ≤ 10⁻⁴ de la del soporte) y el nudo no lleva copia, para que el sistema no sea singular; Wells
(2001, §5.4.1) dice que ese número depende de la precisión del solver. Hasta la v0.0.189 el programa hacía lo mismo.

**Unida, la astilla es un puntal a través de la junta.** Su área es despreciable, pero tiene un nudo de cada lado: si
la junta desliza δ, se deforma δ/h y toma una tensión E δ/h, que crece con el deslizamiento. Con una roca que resiste
por rozamiento ni siquiera rompe a compresión. Una junta que ya no podía más seguía aguantando, y el factor de
seguridad salía alto.

Ahora **la junta que pasa a menos de 3·10⁻⁴ de una esquina pasa por ella** (`NEAR`; medido con el lado del cuadrado
de área doble que el mayor de los elementos de la esquina). No queda astilla, y el nudo tiene un trozo a cada lado.
Solo se dobla el corte de los elementos: los tramos conservan los extremos, la longitud y la normal de la junta
dibujada, porque un quiebro, por pequeño que sea, frena el deslizamiento. El informe dice cuántas esquinas son.

El 3·10⁻⁴ sale de medir dos errores en el parche (tensión uniforme p; el peor de cuatro juntas, T3 y T6):

| Distancia a la esquina / tamaño | 10⁻² | 10⁻³ | 3·10⁻⁴ | 10⁻⁴ | 10⁻⁵ | 10⁻⁶ |
|---|---|---|---|---|---|---|
| En la astilla, separada (T6) | 6·10⁻⁸ p | 5·10⁻⁵ p | 8·10⁻⁴ p | 6·10⁻³ p | 0.5 p | no se resuelve |
| En la roca y la junta, si pasa por la esquina | | 3·10⁻⁴ p | 8·10⁻⁵ p | 3·10⁻⁵ p | 3·10⁻⁶ p | 3·10⁻⁷ p |
| En la astilla, unida (hasta la v0.0.189) | 0.3 p | 40 p | 40 p | 40 p | 40 p | 3·10⁵ p |

Lo que se comprueba, con la malla regular, donde la distancia se elige (`tests/test_xfem_slivers_v0191.py`): la columna
del caso 082 rompe en el σ1 de Jaeger, y su factor crítico es el de esa solución, a cualquier distancia. Con la regla
anterior, a 45° y con la junta a 10⁻³ de una fila de esquinas, aguantaba 1.005 σ1 y daba F = 1.147 en vez de 1.106.

Queda τ = 10⁻¹⁰ para lo que `NEAR` no cubre: varias juntas que casi se cortan en un punto lejos de las esquinas.

## Las condiciones de contorno sobre las copias (D9)

Una condición sobre un lado (desplazamiento impuesto o restringido) se aplica al nudo y **a las copias
cuyo trozo toca ese lado** (`Enrichment.bordering`). Una copia cuyo trozo no lo toca representa material
que no está allí: fijarla ataría ese material. (Wells 2001, §5.3.1, anula el enriquecimiento en todo
nudo con condición; con una junta que no llega al contorno restringido eso ata el bloque del otro lado:
lo encontró el parche de la T4.)

## La integración

- **El elemento cortado** (D5): sus partes, triangulados en (ξ, η); en cada subtriángulo, la regla del
  elemento llevada a él (1 punto en el T3, exacto porque el integrando es constante en cada parte; los
  3 de la regla cuadrática en el T6, Wells 2001, §5.4.3), con su peso por el área. Los pesos de un
  elemento suman 1, como los de su regla.
- **La junta** (D6, D7): por tramo dentro de un elemento, Newton-Cotes en sus extremos (y su medio con
  T6), pesos L/2 · (1, 1) o L/2 · (1/3, 1/3, 4/3), como la 015; en cada punto,
  [[u]] = Σ_a N_a⁺ u_a⁺ − Σ_a N_a⁻ u_a⁻ con la ley de la 015 (Wells 2001, ecs. 5.20–5.24).

## Las fases y las cargas

- Antes de instalarse una junta, las copias que separa son un nudo (`_aliases`); su elemento cortado
  es entonces el elemento entero.
- El peso propio, una carga puntual y una carga en un lado de un elemento cortado van, punto a punto o
  tramo a tramo, a las copias de la parte en que caen.
- Un elemento cortado que se excava deja su fuerza (las de sus partes) como la de cualquiera.
- El estado con que entra un tramo (D8): la media de σ·n de sus dos partes en cada punto.

## Con agua, consolidación y dinámico (spec 036)

- **El agua** (D2, D5): cada punto de un elemento cortado lleva su presión y su peso en su sitio, como
  cualquier punto (`model_points`, `pore_force`, el peso por punto, la excavación con agua); **la junta
  lleva la presión del terreno** con su fuerza en la carga (`juntas.md`): en su punto, el campo de la
  parte de cada lado (la media de sus puntos con T3, su plano con T6).
- **La consolidación** (D4): la presión del exceso va en las esquinas de cada parte, con sus copias:
  **la junta es impermeable**, como la conforme de la 019 (D13); en el XFEM es la presión partida por
  la Heaviside (de Borst 2017, pág. 2). Q, H y S de un cortado, parte a parte con los puntos de la
  parte (`coupling.part_matrices`; tres por subtriángulo, exactos: Q y S de grado 2, H constante). Una
  junta sin instalar une las copias: la presión es una. Una con resistencia lleva dentro la media del
  exceso de sus dos lados (spec 042, D26; `juntas.md`).
- **El dinámico** (D6): la masa de un cortado es la de sus partes con sus copias (Wells 2001, ec. 5.23,
  en la base de las copias): `dynamics.part_mass`, la regla de la masa de la 028 llevada a cada
  subtriángulo; la concentrada, la diagonal escalada por parte. Las partes suman la masa del elemento y,
  con la junta sin instalar, su matriz. La 028 solo admite Newmark incondicionalmente estable: una
  astilla no limita el paso. Un contorno que absorbe, una entrada o una fuerza sobre el lado de un
  cortado se reparten por tramos, cada uno en los nudos de su parte (spec 042, D25; `cut_side`); un campo
  libre sigue negado ahí: su columna es terreno sin juntas.
- **La deformación térmica** (spec 042, D24): cada punto de un cortado toma la temperatura de su sitio, y su
  deformación va en el incremento de su ley, como en cualquier punto.
- **Los elementos infinitos** (spec 042, D23): con la junta entera dentro del modelo. Una que llega al contorno
  infinito se niega: el elemento infinito no tiene copias de sus nudos.

## Lo que no es una identidad

**Una junta muy rígida no es la malla sin ella** (hallazgo de la T4): con salto nulo en la junta, el
espacio enriquecido aún deja quebrar la deformación a través de ella (un grado más por elemento
cortado), así que la diferencia es de discretización (0.9 % con T3 y 2·10⁻⁵ con T6 en el parche con
k = 10⁸). Se comprueba contra el medio continuo (caso 081).
