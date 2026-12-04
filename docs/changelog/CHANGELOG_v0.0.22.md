# OGR FEM2D v0.0.22

**Spec 008: el caso 012 con su malla, Hoek-Brown en axisimetría abierto a los modelos, la mitad del
coste de más recuperada, y lo que se encontró al fijar esa malla.** En la rama `dev/leyes-plasticas`
(toca `rust/`), con el «adelante, fija la malla en 128, fusiona y continúa» de la propietaria del
2026-12-04.

## El caso 012 (STR-03): la malla de 128 elementos

La propietaria amplió la familia del estudio (8 a 64 elementos) con 128 y 256, y fijó la de 128. La
enmienda, hecha después de medir, está en `esperado.json` con ese nombre. La tolerancia (2 % de q) y las
comparaciones no cambian.

| Elementos | 8 | 16 | 32 | 64 | **128** | 256 |
|---|---|---|---|---|---|---|
| Tensiones (% de q) | 19.251 | 5.487 | 1.372 | 2.030 | **0.389** | 0.400 |

c queda entre las marcas en las seis. Con la malla del caso, el mismo frente y el mismo error con 1 a
160 escalones (quince valores), y las mismas marcas, punto a punto, con 3, 20 y 40.

**El criterio del estudio (que el error baje en cada malla) no se cumple de 32 a 64, y queda como
hallazgo.** La malla del caso no es «la primera que cumple» (la de 32) sino la primera a partir de la
cual cumplen ella y todas las más finas. El caso sale de `PENDING`
(`tests/test_validation_cases_v001.py`), que queda vacío: ya no hay ningún caso sin malla.

## Lo que se encontró: el frente del modelo es un borde de celda

Para saber por qué el error no baja de 32 a 64 se movieron los bordes de las celdas: el mismo número
de elementos con otro crecimiento, 40 mallas por número, con 20 y con 40 escalones
(`comprobaciones/barrido_hueco_franja.py`; salidas en
`comprobaciones/estudios_2026-12-04/barrido_011_franja.txt` y `barrido_012_franja.txt`).

1. **El frente del modelo es siempre un borde de celda.** Dentro de una celda el desplazamiento es
   cuadrático, y sus puntos no pueden quedar a los dos lados del salto de σθ: si rompen unos, los demás
   llegan al pico. La celda de c rompe entera o no rompe; rompe cuando c entra en ella más de entre
   una décima y una cuarta parte, según la malla.
2. **Queda entre 0.2 celdas antes de c y una después**, según dónde caigan los bordes.
3. **Las tensiones de fuera de la banda siguen al frente**: su error, relativo a q, es unas tres
   cuartas partes del error relativo del frente.

Así que el error de una malla depende de dónde cae c dentro de su celda, y una familia anidada no lo
enseña:

| Elementos | Caso 011: tensiones, de la mejor malla a la peor (% de q) | Caso 012 |
|---|---|---|
| 32 | 1.07 a 6.13 | 1.25 a 4.96 |
| 64 | 0.26 a 2.76 | 0.33 a 2.89 |
| 128 | 0.08 a 1.55 | 0.13 a 1.52 |
| 256 | 0.03 a 0.90, y una o dos celdas de más en 8 de las 40 mallas | 0.03 a 0.88, y una celda de más en 4 de las 40 |

**128 elementos es la primera malla que cumple caigan donde caigan sus bordes, en los dos casos.** En
el 012, con 32 elementos c cae al principio de su celda, que no rompe, y el frente queda cerca
(1.37 %); con 64 cae a un tercio, la celda rompe y el frente queda 0.6 celdas más allá (2.03 %). Eso es
el «no baja».

**Lo que esto corrige de la v0.0.21.** Allí se dijo, y se le dijo a la propietaria, que el frente del
caso 011 convergía a 3.875 m, un 0.6 % más allá de c, y que eso no se iba al refinar, porque el frente
se detiene donde el lado elástico queda un 2 % del salto por debajo del pico. **Estaba mal leído.** Las
mallas de la familia son anidadas y comparten el borde de 3.8746 m, que es el de la celda de c en
todas: por eso el frente no se movía. Con otros crecimientos queda a un lado o a otro de c (con 256
elementos, hasta a menos de una décima de celda). La sobretensión junto al salto existe y sí tiene efecto, pero es otro: el
del apartado siguiente. Corregido en el `caso.md` del 011, en `docs/motor/leyes.md` y en las notas de
`solver.py`.

**Lo que esto dice del caso 011.** Su malla, 32 elementos, cumple (1.79 %) porque c cae al final de su
celda y el borde queda a 0.024 m. Con los bordes en otro sitio, la misma cantidad de elementos da hasta
un 6 %. El estudio, tal como estaba escrito, la fijó bien (el error bajaba y era la primera que
cumplía), y **el caso no se ha tocado**. Queda a la decisión de la propietaria si pasa a 128, como el
012.

## Lo que se encontró: con mallas muy finas rompe una celda de más, y depende de los escalones

D5 bis decía que con la simetría axial impuesta las marcas son las menos que la ley admite «sea cual
sea el número de escalones». Medido:

- **Con las mallas de los casos 011 y 012, sí**: el mismo frente con 1, 2, 3, 5, 10, 15, 20, 25, 30,
  40, 50, 60, 80, 100 y 160 escalones.
- **Con 128 elementos y los bordes en otro sitio**: en el caso 012, en ninguna de las 40 mallas cambia
  de 20 a 40 escalones; en el 011, en una (la celda de c rompe con 40 y no con 20; las dos dentro de la
  tolerancia).
- **Con 256 elementos, no**: en el 012 el frente cambia en una celda con los escalones en 6 de las 40
  mallas, y en 4 rompe una celda más que la de c; en el 011 cambia en 3, y rompe una celda o dos de más
  en 8. Cuando rompe de más, las marcas dejan de encerrar c y la comparación de las tensiones falla
  (78 y 83 % de q en la celda de más), como tiene que ser.

**Por qué.** Junto al salto de σθ, los primeros puntos de la celda siguiente ven una tensión algo
mayor que la exacta (en el 011, unos 1.7 MPa, un 2 % del salto, sea cual sea el tamaño de la celda),
y el margen del lado elástico bajo el pico crece con la distancia al frente: una celda pequeña no deja
margen. Si además una repetición del incremento deja una celda a medio romper, sus últimos puntos y
los primeros de la celda siguiente llegan al pico en la misma repetición, se marcan juntos y la celda
siguiente acaba rompiendo (se ve con `barrido_hueco_franja.py 012 --n 256 --s 0.86 --escalones 20
--traza`, frente a `--escalones 10`). Qué repetición deja la celda a medias depende del tamaño del
incremento.

**No se ha cambiado el algoritmo.** El estado con una celda de más es otro de los equilibrios que la
ley admite (D5 bis: hay muchos), una celda más allá. **Refinar más allá de 128 elementos no mejora
estos casos.** Lo que se corrige es lo que se decía: la fila de D5 bis en `spec.md`, «La caída frágil»
en `docs/motor/leyes.md`, las notas de `solver.py` y la cabecera de `test_brittle_drop_v0021.py`. Marcar
de otra forma (por elementos enteros, o el punto más cargado cada vez, como el análisis secuencialmente
lineal) no tiene fuente aquí ni caso que lo pida; si hace falta, es de la spec 011.

## Hoek-Brown en axisimetría, abierto a un modelo (D12 enmendada)

D12 rechazaba Drucker-Prager y Hoek-Brown en axisimetría «hasta que un caso las valide». El caso 012 es
ese caso para Hoek-Brown (y el hueco de Carranza-Torres 2004 con a = 0.55, en la suite desde la
v0.0.21): `engine/model.py` deja pasar Hoek-Brown con T6 en deformación plana y en axisimetría. Con T3
se sigue rechazando, y Drucker-Prager en axisimetría también. La ley y Rust ya estaban (v0.0.21). RF-10
y D12, enmendadas en `spec.md`; `docs/motor/entrada.md` y `docs/motor/leyes.md`, al día.

## El coste A/B: de dónde salía, y la mitad recuperada

La v0.0.21 dejó anotado que la llamada por iteración de Rust era un 12 % más lenta en el anillo del
caso 002 y un 9 % en la zapata del 008, sin saber por qué. Buscado quitando y poniendo una cosa cada
vez, sobre el motor de `main` y sobre el de la rama (`comprobaciones/coste_ab.py`, la mediana de 40
llamadas, alternando los árboles de 8 a 12 veces; el ruido entre tandas es de ±1.5 %):

| Motor | Anillo del 002 | Zapata del 008 |
|---|---|---|
| `main` (`a5ee0d3`) | 0.54 ms | 0.50 ms |
| `main` con la ley de Mohr-Coulomb de la rama (corte a tracción, residual, axisimetría) | igual | igual |
| lo anterior con la tabla de materiales de 16 columnas, el modo y las dos salidas nuevas | igual | igual |
| lo anterior con el estado como argumento (siempre vacío) | +1 % | +1 a +3 % |
| lo anterior con Drucker-Prager y Hoek-Brown en la función del punto | +3 a +4 % | +3 a +4 % |
| lo anterior con el estado leído en cada llamada y el cambio a la ley residual | +3 a +5 % | +2 a +4 % |
| la rama (`7e67074`) | +10 a +13 % | +9 a +14 % |
| **la rama con la función del punto partida** (esta versión) | **+6 a +8 %** | **+5 a +6 %** |

**No eran las leyes, ni la tabla, ni el estado.** La mitad del coste de más era la función que
integra un punto en `rust/src/lib.rs`: servía a las dos clases de análisis y a todas las leyes, con las
leyes detrás de funciones anónimas, y el camino de los puntos elásticos y de Mohr-Coulomb en
deformación plana (el de todos los modelos de hasta ahora) arrastraba el resto. Ahora ese camino es
una función corta, `integrate_plane_strain`, y las otras leyes y la axisimetría van aparte
(`integrate_other_plane_strain`, `integrate_axisymmetric`); la marca de la ley frágil se lee en un
solo sitio (`marked`). Los números no cambian: la huella de los casos 001 a 008, 60 de 60 bit a bit
con `main` (`comprobaciones/huella_casos.py`).

**Lo que queda, +6 % y +5 %, no se ha podido atribuir a ninguna operación**: aparece al estar las
otras leyes en la función del punto (+3 %) y al separar la axisimetría (+2 %), cada paso dentro del
ruido de la medida. Forzar o impedir que las funciones se integren unas en otras, y calcular las
derivadas solo en la región que las usa, no lo mueve. El requisito («el Mohr-Coulomb de los casos 002
y 008, con el mismo coste») **sigue sin cumplirse**, por la mitad. En tiempo total pesa poco: la
llamada de Rust es la parte menor de una iteración (la factorización pesa diez veces más en la malla
del caso 002: plan de desarrollo, P4). La esfera elástica en axisimetría (caso 003) cuesta un 1.4 %
más que en `main` con la rama, y un 2.8 % con esta versión.

## Los tests

`tests/test_case_012_v0022.py` (14 tests): la solución cerrada de Hoek y Brown (1980) tal como se
transcribió (equilibrio sobre el criterio residual, integrado aparte; el radio donde la zona rota
llega a la presión a la que el lado elástico toca el pico; el anillo finito tiende al medio infinito;
el salto; los valores de control de la ficha y los números del caso); el modelo es el del caso; el
caso cumple, y las marcas dos celdas más allá o tres antes no encerrarían c; las mismas marcas con 3,
20 y 40 escalones; el estudio tal como lo cuenta el caso (fuera, fuera, dentro, **fuera**, dentro,
dentro, y el frente en un borde de celda en las seis); con los bordes en otro sitio la malla de 128
sigue dentro y la de 64 no; y Hoek-Brown en axisimetría abierto: la entrada del motor lo acepta con T6
y lo rechaza con T3, Drucker-Prager sigue rechazado, el caso dado como modelo del motor da lo que da la
franja, una cavidad esférica da lo mismo en la referencia y en Rust (con y sin caída), y un modelo de
usuario en axisimetría con un material de Hoek-Brown llega al motor y se resuelve (con Drucker-Prager
se rechaza por su nombre); y Drucker-Prager con cuatro deformaciones falla en el punto, en la
referencia y en Rust.

`tests/test_brittle_variant_v0022.py` (2 tests): una variante que devuelve sin marcar un punto que
estaba marcado se rechaza por su nombre, y una que conserva la marca no.

Mutaciones, 17 de 17 cazadas al final. Del caso y de la entrada (8): Hoek-Brown en axisimetría rechazado otra
vez; aceptado con T3; Drucker-Prager aceptado en axisimetría; la malla del caso, la de 64 y la de 32;
la banda que se deja fuera de la comparación, de dos celdas; las marcas sin comparar con c. De la
función del punto en Rust (9): la marca sin leer; escrita siempre; el residual sin su bit; con la
cohesión de pico; Hoek-Brown residual con los valores de pico; Drucker-Prager en axisimetría tratado
como Mohr-Coulomb; Hoek-Brown en axisimetría tratado como Mohr-Coulomb; el vértice de Hoek-Brown sin
tracción en el modo; Drucker-Prager en deformación plana tratado como Hoek-Brown.

**Lo que las mutaciones encontraron:**

- **Las marcas sin comparar con c sobrevivió** a la primera pasada: ningún test pedía que unas marcas
  mal puestas fallaran. Añadido el que lo pide (las marcas dos celdas más allá de la de c, o tres
  antes, no la encierran).
- **Con la marca sin leer en Rust, los tests no fallaban: no terminaban.** El solver repite el
  incremento mientras algún punto sin marcar acabe en fluencia, y una variante que devuelve sin marcar
  lo que estaba marcado se lo hace repetir para siempre. Ahora lo rechaza por su nombre (`TypeError`,
  como a la variante que no lleva el estado: spec 008, D2).
- **Drucker-Prager con cuatro deformaciones en Rust** (la segunda línea del rechazo, detrás de la
  entrada del motor) no tenía test. Añadido.

## El barrido de las reglas 7 y 12 sobre lo que la spec ha añadido (T10, T16 y T21)

Cada opción nueva, el test que demuestra que mueve el número (regla 7) y dónde sale junto al resultado
(regla 12, `translate.law_values`, con su español):

| Opción | Mueve el número | Con el resultado |
|---|---|---|
| La ley del material | `test_model_laws_v0020` (cada parámetro cambia la huella y llega al motor) | la ley y su fuente |
| Corte a tracción de Mohr-Coulomb | `test_mc_tension_v0018` (una tracción uniforme se queda en T; sin corte, bit a bit) | «tension cut-off», y «none» cuando no hay (D4) |
| Residuales de Mohr-Coulomb y de Hoek-Brown | `test_mc_residual_v0018`, `test_hoek_brown_v0019`, `test_brittle_drop_v0021`; casos 011 y 012 | «residual», con el aviso de que el resultado depende de la malla (D5 bis) |
| Dilatancia ψ y mg | caso 002 con sus dos dilatancias; `test_hoek_brown_v0019` (sin dilatancia no se llega al vértice; la mutación «mg ignorado») | «dilatancy», con el aviso de RF-13 por debajo del flujo asociado |
| Ajuste de Drucker-Prager | `test_drucker_prager_v0019` (los meridianos de los tres); el banco, tres cargas en la zapata del 009 | «Drucker-Prager match», con η, ξ y η̄ |
| mb, s, a de Hoek-Brown, o GSI, mi y D | `test_hoek_brown_v0019` (a = 1/2 es la forma de 1980; s = 0); `test_model_laws_v0020` (por el núcleo, sin recortes); el hueco con a = 0.55 | «Hoek-Brown m_b, s, a», y si vienen de GSI |
| Axisimetría con Mohr-Coulomb y con Hoek-Brown | `test_mc_axisymmetric_v0018`, `test_hoek_brown_hole_v0021` (la deformación circunferencial mueve la tensión); casos 010 y 012 | el tipo de análisis |
| Los escalones, con un material plástico | `test_model_laws_v0020` (llegan al motor; con todo elástico, uno) | «solver: steps» |

Cada campo del diálogo de materiales mueve el modelo por su operación
(`test_gui_laws_v0020`), y los valores por defecto están escritos en él (dilatancia 0, sin corte a
tracción, el ajuste en deformación plana).

**Una cosa que no sale junto al resultado**: cuántos incrementos repitió la caída frágil
(`StageResult.repeats`). No cambia el número (dice cómo se resolvió, como las iteraciones), y no pasa
de la fase del motor al archivo de resultados. Anotado, sin hacer.

## Lo que queda de la spec 008

- **El caso 011**: si su malla pasa a 128 elementos (arriba). Decisión de la propietaria.
- **El coste**: la mitad que falta (arriba).
- **T21**: los casos 008 a 010 desde el modelo. El plan los pedía «como los 005 a 007», que son casos
  nuevos con la malla general (spec 004, D4: cambiar la malla de un caso es cambiar el caso). Son tres
  casos nuevos, cada uno con su protocolo antes de medir y su estudio de carga de colapso en el banco:
  necesita el plan y el visto bueno de la propietaria.
