# Entrada del mallador

> Spec 003, RF-1. Código: `ogr_fem2d/mesh/geometry.py`; tests: `tests/test_mesh_input_v008.py`. Es
> lo que el modelo (spec 004) tiene que entregar al mallador, y lo que recibe de él.

El mallador recibe una **geometría** (puntos, regiones de material, atributos de los segmentos) y los
**ajustes de la malla**. No sabe de menús ni de unidades de usuario: las longitudes llegan en las
unidades coherentes que elija quien llama, las mismas del motor (`docs/motor/entrada.md`).

## Convenios

| Qué | Convenio | De dónde |
|---|---|---|
| Puntos | se comparten por índice: dos regiones que se tocan usan el mismo punto, y el lado entre dos puntos es un solo segmento de las dos | conformidad de la malla |
| Contorno de una región | en sentido **antihorario**; sus huecos, en sentido **horario** | el de `MaterialRegion` de `ogr_core` |
| Segmento | el lado entre dos puntos consecutivos de un anillo | — |
| Segmentos que se tocan | **solo en un extremo que compartan** | Shewchuk (2002a), §1, pág. 1: la definición del grafo plano (PSLG) que malla el refinado de Delaunay |
| Arco | el **arco menor** de la circunferencia de centro dado que pasa por los dos puntos del segmento: el del lado de la cuerda opuesto al centro, de menos de 180° | spec 003, D3 y D4 |
| Excavación | una región como las demás, que se malla; sus segmentos se marcan como de excavación para la malla graduada | spec 003, D5; el programa de referencia malla siempre el interior de las excavaciones |
| Axisimetría | el eje es x = 0 y el modelo está en x ≥ 0, arcos incluidos | spec 002, D1 |

## La entrada: `MeshInput`

| Campo | Qué es |
|---|---|
| `analysis` | `"plane_strain"` o `"axisymmetric"` |
| `points` | coordenadas (x, y) de cada punto; el índice es el número del punto. Un punto que no está en ningún anillo es un **punto suelto**: tiene que caer dentro de una región y será un nudo de la malla |
| `regions` | `Region(outline, holes, material)`: el contorno y los huecos como tuplas de índices de puntos, y el índice del material, que pasa a todos sus elementos |
| `segments` | `SegmentSpec(a, b, arc, divisions, excavation, growth)`, solo para los segmentos que tienen algún atributo: `Arc(centre)`, un número de divisiones forzado (D10) y su crecimiento de `a` a `b` (spec 042, D11), y si limita una excavación |
| `settings` | `MeshSettings`, abajo |
| `joints` | las juntas (spec 015, D3): `JointInput(points, open_start, open_end)`, una cadena de puntos de la entrada con un segmento recto entre cada dos y si su primer y su último extremo están abiertos (por defecto, cerrados). Un segmento de una junta es un lado compartido por dos regiones o está dentro de una, y solo toca a los demás en sus puntos (el modelo los corta antes) |

## Los ajustes: `MeshSettings`

Todos **cambian la malla**, y la malla dirá con cuáles se hizo (regla 12). Un ajuste que no sirve
para el tipo de malla elegido se rechaza, no se ignora (regla 7).

| Campo | Por defecto | Qué es |
|---|---|---|
| `kind` | `"graded"` | `"graded"` (graduada), `"uniform"` (uniforme) o `"mapped"` (mapeada, spec 021, D8: abajo). La malla radial (D8) no sale de una geometría y tiene sus propios ajustes |
| `nodes_per_element` | 6 | 3 o 6; con la mapeada, también 4 u 8 (cuadriláteros, spec 021) |
| `integration` | `"reduced"` | la regla de los Q8 (spec 038, D15): `"reduced"`, 2 × 2, la de las fuentes de plasticidad; `"full"`, 3 × 3, sin el modo de energía nula de un Q8 solo (Zienkiewicz y Taylor 2000, vol. 1, fig. 10.5), y más rígida en casi incompresible. Solo con `nodes_per_element` = 8: con otro tipo se rechaza |
| `quality_bound` | √2 | la cota B del cociente circunradio / lado más corto de cada triángulo. Con √2, ningún ángulo menor de 20.7° (Shewchuk 2002a, §2, pág. 5); el refinado termina con B ≥ √2 (teorema 4, pág. 16); por debajo, se rechaza. La graduación solo está garantizada con B > √2 (teorema 8, pág. 23; spec 003, RF-5) |
| `boundary_nodes` | — | graduada: los nudos que se reparten entre los segmentos de excavación, o entre los del contorno exterior si no hay excavación (D5). Los segmentos con divisiones forzadas no entran en el reparto |
| `max_size` | sin cota | graduada: cota opcional de la longitud de cualquier lado |
| `size` | — | uniforme: cota de la longitud de cualquier lado; mapeada: la longitud que da las divisiones de los segmentos sin divisiones forzadas, ⌈L/h⌉ |
| `elements` | — | uniforme: número aproximado de elementos, del que sale `size` (D5); uno de los dos |
| `windows` | ninguna | `Window(polygon, size)`: zonas, de cualquier polígono, cuyos elementos no pasan de `size` (D9). Sus esquinas que caen dentro del dominio entran como nudos sueltos: el núcleo mira la cota en los vértices y el centroide de cada triángulo, y una ventana pequeña podría quedar entre esos puntos sin verse |

## Lo que se deriva de una entrada válida

- `segments(m)`: cada segmento una vez, en el orden en que aparece recorriendo los anillos (región a
  región, contorno y después huecos), con sus atributos y los anillos que lo usan. Un segmento de un
  solo anillo está en el contorno exterior del dominio mallado. La misma entrada da el mismo orden
  (D11).
- `graded_targets(segmentos)`: los segmentos que reciben `boundary_nodes`.
- `region_area(m, r)`: el área exacta de una región, con sus arcos y sus huecos.

## El paso 1: la discretización

`discretize(m)` (`ogr_fem2d/mesh/discretize.py`) valida la entrada y devuelve los nudos de cada
segmento, que se pueden ver antes de mallar (RF-2). El refinado los conserva todos y puede añadir
más en un segmento cuando lo necesita (RF-3, D10).

| Caso | Divisiones de un segmento |
|---|---|
| Arco, en todos los casos | al menos ⌈θ/10°⌉, para que ningún tramo gire más de 10° (D14 y D15; Pav y Walkington, def. 4, pág. 4, y corolario 3, pág. 13: con tramos de 10° la terminación del refinado está probada para B > 1.76); un arco de 10° justos es un tramo aunque sus coordenadas vengan redondeadas |
| Divisiones forzadas (`SegmentSpec.divisions`) | esas (D10), si no bajan del mínimo del arco; con `growth` = r (spec 042, D11), cada una r veces la anterior, en longitud o en ángulo: la primera mide L (r − 1)/(rⁿ − 1). La potencia se hace con productos. Si el mallador dobla las de un arco, usa √r, y los nudos que había se quedan |
| Malla graduada, segmentos de excavación (o del contorno exterior si no hay excavación) | `boundary_nodes` repartidas en proporción a la longitud (la del arco en los arcos): cada uno recibe la parte entera de lo suyo, al menos su mínimo, y las que quedan van a los mayores restos, con los empates al primero; la suma es exacta (D5) |
| Malla graduada, los demás segmentos | su mínimo (una en un segmento recto): entran con sus extremos y el refinado gradúa |
| Malla uniforme | ⌈L/h⌉ (o el mínimo del arco, si es mayor), la menor con la que ningún trozo pasa de h; con `elements` = N, h² = 4A/(√3 N), el área A del dominio cubierta por N triángulos equiláteros (D5) |

Los nudos de un segmento recto están a distancias iguales; los de un arco, a ángulos iguales del
arco menor, sobre la circunferencia. Los extremos son los puntos de la entrada, compartidos con los
segmentos que llegan a ellos, y los nudos nuevos se numeran después de los puntos de la entrada,
segmento a segmento en el orden de `segments(m)`: la misma entrada da los mismos nudos (D11). Las
ventanas no se miran aquí: son cotas del refinado. La h de una malla uniforme va con el resultado
(`Discretization.size`, regla 12).

## El paso 2: `mesher.mesh(entrada)`

`ogr_fem2d/mesh/mesher.py` (RF-3, RF-11, RF-15), de principio a fin:

1. el paso 1 (`discretize`), con los arcos en tramos de 10° como mucho;
2. el grafo para el núcleo (`pslg.build`): los tramos, cada uno con la etiqueta de su segmento, y el
   centro de cada arco; una semilla por región y un punto en cada vacío, **fuera de todo casquete**
   (la zona entre un tramo de arco y su cuerda, que el núcleo no admite); las esquinas de las
   ventanas que caen dentro, salvo las que caen en un casquete;
3. el refinado de calidad del núcleo (`ogr_core.fem.refine.quality_triangulation`, OGR-Core 0.2.6),
   con la B de los ajustes y la cota de tamaño de `sizing`; conserva todos los nudos del paso 1, puede
   añadir más en un segmento (D10) y parte los tramos de arco **sobre el arco** (D14);
4. con T6, los nudos intermedios (sobre el arco en los lados de un arco);
5. las comprobaciones (RF-13, RF-14) y **la red de seguridad de D14 (a)**: si todos los elementos que
   rechaza el jacobiano tienen un lado en un arco, o si el núcleo rechaza la entrada porque un tramo o
   un vértice cae entre la cuerda de un tramo de arco y el arco (`refine.segment_in_arc`,
   `refine.vertex_in_arc`: una capa más delgada que la flecha de un tramo, R(1 − cos 5°) = 0.0038 R),
   se vuelve a mallar con el doble de divisiones en esos arcos y en los demás de su circunferencia,
   hasta `MAX_ARC_RETRIES` = 3 veces; después, el error. Un elemento rechazado sin lado en un arco es
   el error enseguida.

Los errores: `MeshInputError` (la entrada), `refine.QualityMeshError` del núcleo (demasiados
triángulos, `MAX_TRIANGLES` = 10⁶; lados demasiado cortos para la coma flotante) y `MeshError` (una
malla que no se puede entregar). Nunca una malla mala en silencio.

## La salida: `Mesh`

`ogr_fem2d/mesh/mesher.py` (RF-15). La numeración: las esquinas en el orden del núcleo, cuyos primeros
nudos son los puntos del paso 1 en su orden (el punto i del paso 1 es el nudo i); después, los nudos
intermedios.

| Campo | Qué es |
|---|---|
| `analysis` | el de la entrada |
| `nodes`, `elements` | como en el motor: esquinas en sentido antihorario y, en el T6, los nudos intermedios de los lados 0-1, 1-2 y 2-0; en el Q8, los de 0-1, 1-2, 2-3 y 3-0 |
| `element_region`, `element_material` | la región de cada elemento y el índice de su material |
| `boundaries` | `Boundary(name, nodes, sides, mids)`: para cada contorno («segment a-b», o el nombre que le dé el mallador), sus nudos de esquina en orden y, por tramo, los (elemento, lado) que lo tienen (uno en el contorno exterior, dos en un contacto) y su nudo intermedio con T6. El lado k va de la esquina k a la k + 1, como `EdgeLoad.side` |
| `notes` | cada valor que decidió la malla (regla 12): abajo |
| `warnings` | los avisos de las comprobaciones: piezas sin lados comunes, nudos que unen abanicos (RF-14) |
| `joints` | los elementos junta (`mesh.joints.JointElement`: la junta y su lado, sus dos triángulos, ⁻ y ⁺, y los nudos de sus dos caras en el orden de la junta), spec 015 |
| `copies` | cada nudo partido por una junta, con sus copias nuevas: una condición sobre un nudo actúa sobre todas |

Las notas de `mesher.mesh`:

| Nota | Qué dice |
|---|---|
| `kind`, `nodes_per_element`, `quality_bound`, `boundary_nodes`, `max_size`, `size`, `elements_asked`, `windows` | los ajustes con que se hizo (los que no aplican, `None`); `size` es la h de la uniforme, dada o sacada de N |
| `angle_guaranteed` | arcsin(1/2B), el ángulo que garantiza B (Shewchuk 2002a, pág. 5) |
| `window_corners` | cuántas esquinas de ventanas entraron como vértices |
| `max_arc_turn` | 10°, lo más que gira un tramo de arco (D15) |
| `divisions` | las divisiones de cada segmento en el paso 1 |
| `added_on_segments` | por segmento, los nudos que añadió el refinado y dónde (RF-3, D10) |
| `min_input_angle`, `theorem_12_bound`, `above_ratio`, `declined_splits` | los ángulos pequeños de la entrada: el menor, la cota del teorema 12 y los triángulos que quedan por encima de B (D6) |
| `length_unit` | la malla depende de la unidad de longitud (las capas son potencias de dos) |
| `arc_pieces`, `arc_turn`, `arc_bound` | con arcos: cuántos tramos, cuánto gira el mayor y la cota del corolario 3 de Pav y Walkington (κ y B) |
| `arc_termination_proven` | si la B pedida cumple esa cota (con tramos de 10°, B > 1.76): con √2, `False`; sin arcos, `None` (D15) |
| `arc_unproven` | el mensaje del núcleo: con arcos, que este refinado termine no lo prueba ninguna fuente |
| `arc_retries` | cada vuelta de la red de seguridad: el motivo, los elementos y las divisiones nuevas |
| `max_triangles` | el tope de triángulos |
| `quality` | el resumen de calidad (RF-12, D7; `quality.py`): de cada medida (ángulo mínimo y máximo, las dos de Shewchuk 2002b), el peor valor, la media y la distribución por intervalos; los elementos por encima de B, con su cociente; los invertidos. Sobre las esquinas: lo curvo lo juzga el jacobiano |

## La malla mapeada (spec 021, D8; `mesh/mapped.py`)

Por las funciones de mezcla de Zienkiewicz y Taylor (2000), §9.12, ecs. (9.45)–(9.49): cada región
de **cuatro esquinas** (los puntos de su contorno donde gira: no lo es el que está entre dos
segmentos rectos alineados; un arco siempre acaba en esquina) y sin huecos se malla con los nudos
de sus lados (los del paso 1: las divisiones forzadas, o ⌈L/h⌉ con `size`), **iguales en los lados
opuestos** (los lados de un segmento se igualan en cadena al mayor, o al forzado; un lado de un
segmento frente a uno de varios toma su suma; si aun así no casan, `mapped_divisions`). El
interior, por la ec. (9.49) con el índice de cada nudo como parámetro de su lado:

    P(i, j) = (1 − u) L(j) + u R(j) + (1 − v) B(i) + v T(i)
              − [(1 − u)(1 − v) c0 + u (1 − v) c1 + u v c2 + (1 − u) v c3],  u = i/n, v = j/m

(en un cuadrilátero de lados rectos, el mapa bilineal de sus esquinas). Q4: las celdas; Q8: las
celdas con los nudos de lado de `quadratic.promote` (en el medio o en el arco); T3: cada celda por
su diagonal más corta; T6, esos promovidos. Las notas: `kind`, `nodes_per_element`, `size`,
`divisions_asked` (las del paso 1), `divisions` (las de la malla), `regions` (las esquinas y las
celdas n × m de cada región) y la fuente. Las juntas, con triángulos y por los lados de las
regiones, se parten como en las otras mallas.

**Los cuadriláteros en la malla radial** (D9 de la spec 021): con 4 u 8 nudos, cada celda polar es
un elemento; los lados de r constante, en el arco.

`boundary_map(elementos, cadenas)` hace los `Boundary` y rechaza una cadena con un tramo que no es
lado de la malla (RF-3). `to_engine(malla, materiales, fases, tensiones_iniciales)` da el
`EngineModel`, validado por las reglas del motor; los materiales, las fases y las tensiones los pone
quien llama (spec 004).

## Las juntas (spec 015, D3)

- **En el paso 1**, un segmento de junta dentro de una región toma sus dos extremos en una malla
  graduada (el refinado lo parte donde haga falta) y ⌈L/h⌉ divisiones en una uniforme; uno sobre un
  lado conserva los nudos del lado.
- **En el grafo**, sus tramos entran como segmentos forzados con etiqueta propia, después de los de
  los anillos; **a cada lado del punto medio** de cada segmento de junta dentro de una región va una
  semilla de esa región (a un cuarto de la distancia al tramo más cercano o de media longitud, dentro
  de la región y fuera de todo casquete): una junta de lado a lado parte la región, y cada parte
  necesita la suya. La semilla de una región que cae sobre una junta se quita.
- **Después de mallar** (y de los nudos intermedios del T6 y las comprobaciones), los nudos de cada
  junta se **parten por sectores** (`mesh/joints.py`): los triángulos que rodean el nudo, unidos a
  través de los lados que no son de junta; cada sector, su copia (el primero conserva el nudo). Una
  punta dentro de un material queda cerrada; un extremo que llega a un contorno libre o a otra junta
  se abre; un cruce en X da cuatro copias. Un **extremo cerrado** une los dos sectores de sus dos
  caras; uno **abierto** donde nada se abre es un error (no haría nada, regla 7). El nudo intermedio
  de un lado de junta (T6), siempre dos.
- **La cara ⁺** es la de la izquierda de la junta, de su primer punto al último.

## La misma malla en todas las plataformas

La huella de `mesher.mesh` (túnel en T6 y cavidad en T3) se comprueba en las tres plataformas en la
CI, como la de la discretización.

La misma entrada da la misma malla bit a bit también entre sistemas (RF-11, D11). Las coordenadas de
los nudos de los arcos y de la malla radial, las longitudes y los ángulos que deciden cuántas
divisiones lleva un segmento se calculan con `ogr_fem2d/mesh/_trig.py`, que solo usa + − × ÷ y raíz
cuadrada, en lugar de las funciones trigonométricas de la biblioteca de cada sistema, que pueden
redondear distinto la última cifra. La malla del núcleo depende además de la **unidad de longitud**
(sus capas concéntricas son potencias de dos de la unidad; nota `length_unit`).

## Reglas de validación

`validate()` lanza `MeshInputError` con **todos** los problemas a la vez; cada uno (`Problem`, el
mismo del motor) dice la regla, el sitio (punto, región y anillo, segmento, ventana o ajustes) y por
qué. Los segmentos rectos se comprueban con aritmética exacta (un número de coma flotante es un
racional); los arcos, de forma analítica, con una tolerancia relativa de 10⁻⁹ por la diagonal del
modelo. Si hay errores de índices, de puntos o de atributos, no se miran la orientación ni los
cruces; si dos segmentos se cortan, no se miran huecos, solapes ni puntos sueltos, que dependen de que
no se corten.

| Regla | Qué rechaza | Por qué |
|---|---|---|
| `analysis` | un tipo de análisis que no es deformación plana ni axisimetría | el motor solo tiene esos dos |
| `points` | menos de tres puntos, o uno que no son dos números finitos | — |
| `duplicate_point` | dos puntos en el mismo sitio | dos regiones que se tocan allí no compartirían el punto y la malla no sería conforme |
| `left_of_axis` | en axisimetría, un punto con x < 0 o un arco que llega a x < 0 aunque sus extremos no | el eje es x = 0 |
| `no_region` | ninguna región | — |
| `ring` | un anillo de menos de tres puntos, con puntos que no existen o con un punto repetido | — |
| `material` | un material que no es un índice ≥ 0 | — |
| `shared_edge` | un segmento en más de dos anillos, o en dos que lo recorren en el mismo sentido | dos regiones que se tocan lo recorren en sentidos opuestos; en el mismo, se solapan |
| `unknown_segment` | atributos de un par de puntos que no es lado de ningún anillo | — |
| `segment_twice` | atributos del mismo segmento dados dos veces | ¿cuál vale? |
| `divisions` | un número de divisiones que no es un entero ≥ 1, o que en un arco no llega a ⌈θ/10°⌉ | D15: ningún tramo de arco gira más de 10° (Pav y Walkington, def. 4 y corolario 3) |
| `arc` | un centro no finito, puntos a distinta distancia del centro, o el centro sobre la cuerda (medio círculo o más) | el arco es el menor; uno de 180° o más se parte con un punto (D4) |
| `orientation` | un contorno que no va en sentido antihorario o un hueco que no va en sentido horario (por el área exacta, arcos incluidos) | el convenio de `ogr_core`; sin él no se sabe de qué lado está la región |
| `crossing` | dos segmentos rectos que se cortan, se solapan, o un punto de uno en el interior de otro (una unión en T) | Shewchuk (2002a), §1 |
| `arc_crossing` | un arco que corta o toca otro segmento lejos de sus extremos compartidos | lo mismo, con el arco como arco y no como su cuerda |
| `hole` | un hueco fuera de su contorno o que se solapa con otro hueco de la misma región | — |
| `overlap` | un segmento de una región dentro de otra (una región dentro de otra sin ser su hueco, o solapadas) | cada punto del dominio, en una sola región |
| `loose_point` | un punto suelto fuera de toda región, o sobre un segmento | sobre un segmento sería una unión en T |
| `element_kind` | elementos que no son de 3, 6, 4 u 8 nudos, o cuadriláteros con la graduada o la uniforme | los del motor; sin fuente de mallado no estructurado de cuadriláteros (spec 021, D9) |
| `mesh_kind` | un tipo de malla que no es graduada, uniforme ni mapeada | — |
| `quality_bound` | B < √2 o no finita; en la mapeada, una B distinta de √2 | sin garantía de que el refinado termine (RF-9); la mapeada no se refina (regla 7) |
| `graded_nodes` | graduada sin `boundary_nodes`, con menos nudos que la suma de los mínimos de los segmentos que los reciben, o con `boundary_nodes` cuando todos tienen sus divisiones forzadas; uniforme con `boundary_nodes` | cada segmento necesita al menos una división; un valor que no hace nada se rechaza (regla 7) |
| `max_size` | una cota que no es una longitud > 0, o una cota máxima en una malla uniforme | regla 7 |
| `uniform_size` | uniforme sin `size` ni `elements`, con los dos, o con un valor no válido; graduada con alguno de ellos; mapeada con `elements`, o sin `size` con algún segmento sin divisiones forzadas | regla 7 |
| `window` | una ventana de menos de tres puntos, sin área, que se corta a sí misma o con un tamaño no válido; ventanas en la mapeada | la mapeada no se refina |
| `joint` | una junta de menos de dos puntos, con puntos que no existen o repetidos | spec 015, D3 |
| `joint_crossing` | un segmento de junta que toca otro segmento o el de otra junta lejos de un punto que compartan, o que está en dos juntas | se cortan antes, en el modelo |
| `joint_outside` | un segmento de junta sobre el contorno exterior o fuera de toda región | una junta necesita material en sus dos caras |
| `mapped_region` | en la mapeada, una región que no tiene cuatro esquinas o que tiene huecos | spec 021, D8: las funciones de mezcla mallan regiones de cuatro lados; se parte en bloques |
| `mapped_divisions` | en la mapeada, lados opuestos de una región que no casan, o dos divisiones forzadas distintas en una cadena de lados opuestos | spec 021, D8 |

Con la mapeada, además: juntas con cuadriláteros (`joint`, spec 021, D12) y una junta que no va por
los lados de las regiones (`joint`: la malla mapeada no tiene otras líneas).

## Cómo se decide si un punto está dentro

El número de vueltas del anillo alrededor del punto: el de las cuerdas (regla de cruces de Sunday,
exacta para cualquier polígono), corregido por cada arco cuyo segmento circular contiene el punto.
El lazo «arco de a a b, cuerda de b a a» rodea ese segmento en sentido antihorario si el arco se
abomba a la derecha de a → b, y suma +1; en sentido horario si se abomba a la izquierda, y resta 1.
Por eso un punto entre un arco que entra en la región y su cuerda queda fuera, aunque esté dentro
del polígono de las cuerdas. Con la misma cuenta, el área de un anillo es la de las cuerdas más o
menos R²/2 (θ − sen θ) por arco.
