# OGR FEM2D v0.0.21

**Spec 008: la caída frágil la decide el solver fuera de las iteraciones (D5 bis), el caso 011 con la
simetría axial impuesta, y Hoek-Brown en axisimetría.** En la rama `dev/leyes-plasticas` (toca
`rust/`). Sigue al hallazgo de los changelog v0.0.18 (T9) y v0.0.19 (T15), con el visto bueno de la
propietaria del 2026-12-04 («adelante… continúa con los puntos»).

## Lo que dicen las fuentes

Leídas para esto, las de la bibliografía sobre la página y las demás en la red (de estas, solo lo que
se dice aquí; no están en la bibliografía).

- **Las soluciones cerradas del hueco frágil suponen la simetría axial y la caída instantánea, y lo
  dicen como una simplificación.** Hoek y Brown (1980, pág. 249): «in the interests of simplicity, it
  is assumed that the strength reduces suddenly», y «the problem being analysed is symmetrical about
  the tunnel axis». Park y Kim (2006, pág. 617): «After yielding, the strength of rock suddenly
  drops». Ninguna estudia si esa solución es única, estable o alcanzable paso a paso, ni comprueba
  que σz sea intermedia (Park y Kim la suponen en un paréntesis, pág. 618).
- **Quien las comprobó con elementos finitos lo hizo con la simetría impuesta.** Sharan (2003, pág.
  820): «An axisymmetric analysis was done and the plane strain state was simulated by using roller
  supports […] a single element was used in the longitudinal direction of the opening». Es el modelo
  que se propuso aquí antes de leerlo. Sus resultados no cambian de 8 a 16 escalones, y la diferencia
  con la solución crece con el tamaño de la caída, «because of the inability of the finite element
  model to simulate a large abrupt change in the material behavior with high accuracy» (pág. 821).
  Reed (1986), la fuente de la ficha STR-30, compara con «a special one-dimensional finite-element
  formulation» (su resumen; el artículo no está en la bibliografía).
- **Con ablandamiento, el problema incremental no tiene solución única y el resultado depende de la
  malla.** De Borst (1986, §4.4.2, págs. 67–69): en una barra de m elementos, «if one element has a
  slight imperfection, only this element will show loading while the other elements will show
  unloading», y «computational results for materials with a local softening constitutive law are not
  objective upon mesh refinement»; con m elementos el punto límite es de bifurcación m − 1 veces
  (§6.1, págs. 98–101). Su ec. (4.105) da retroceso de la curva cuando m supera el cociente entre la
  deformación última y la de pico; con una caída instantánea ese cociente es 1 (esto último es una
  inferencia nuestra: la tesis no trata el límite frágil). Sabet y de Borst (2019) y de Borst y Duretz
  (2020): es la pérdida de elipticidad del problema, no un defecto del método. Cai et al. (2007, pág.
  264): «the uniqueness of a solution can often not be guaranteed».
- **A cuál se llega lo deciden la discretización y el camino de las iteraciones.** De Borst (1986,
  nota de la pág. 27): con la carga discretizada, «alternative equilibrium states can […] also be
  reached via non-equilibrium paths […] we actually follow a non-equilibrium path when iterating to a
  converged solution».
- **Para el túnel está descrito** (en la red, texto completo): Agalianos, Anastasopoulos y Anagnostou
  (2026, *Rock Mech. Rock Eng.* 59, 2839–2859), con ablandamiento: «the solutions of this problem are
  generally not rotationally symmetric due to deformation localisation. This limits the feasibility
  of an analytical treatment to the derivation of the trivial rotationally symmetric solution»;
  citan a Varas et al. (2005) para la bifurcación al descargar una excavación circular.
- **Ninguna fuente da el algoritmo de la caída** (Cai et al. 2007, pág. 250, describen lo que hace un
  programa; Zheng et al. 2005 proponen uno, del que solo se pudo leer el resumen). Lo más parecido a
  lo que se ha hecho es el método «force-release» de los análisis secuencialmente lineales, que
  «keeps the load unchanged after a rupture and redistributes the stresses from damaged elements until
  an equilibrium state has been reached» (Eliáš 2015, resumen).
- **Lo que ninguna dice**: el reparto en serie de la fuerza circunferencial entre los puntos de una
  corona (es la barra de de Borst puesta alrededor del hueco: una analogía nuestra, medida aquí), y
  que el frente del modelo quede un poco más allá de c sin que eso se vaya al refinar.

## D5 bis: la marca la pone el solver

**Qué cambia** (`solver.py`, «The brittle drop»; `laws.py`, `brittle`; `rust/src/lib.rs`). La ley
frágil lee la marca y no la escribe: sin marcar es la ley de pico, perfectamente plástica; marcada, la
residual, integrada desde la tensión del principio del incremento. El solver resuelve el incremento con
las marcas fijas; al converger marca, **todos a la vez**, los puntos sin marcar que han acabado en
fluencia, y resuelve otra vez **el mismo incremento**; así hasta que ninguno fluye. El resultado lleva
cuántas veces se repitió (`StageResult.repeats`). Un modelo sin ley frágil se resuelve exactamente como
antes.

**Por qué, razonado.** Sea M el conjunto de puntos marcados. Con M fijo el problema es perfectamente
plástico, sin ablandamiento. El paso del solver es T(M) = M ∪ {puntos sin marcar que fluyen con M}, y
se repite hasta M = T(M): entonces todo punto sin marcar está dentro de su pico, que es lo que la ley
pide. Las marcas solo crecen, así que termina.

- **Donde romper un punto nunca descarga a otro**, T es monótono (M ⊂ M′ ⇒ T(M) ⊂ T(M′)) y el punto
  fijo que se alcanza desde las marcas de antes es **el menor conjunto admisible**. Es lo que pasa en
  el hueco con simetría axial: las coronas cargan en paralelo, y una que rompe pasa su carga a las de
  fuera. Con las marcas hasta c′ < c, la zona que fluye en el pico llega a R(c′) < c, y R(c) = c: el
  frente sube hacia c desde abajo. Por eso no depende de los escalones, y por eso es la solución
  cerrada.
- **Donde los puntos comparten una carga en serie** (los de una corona de una malla de dos
  dimensiones, que transmiten la misma fuerza circunferencial), romper uno descarga a sus vecinos: T
  no es monótono, hay varios conjuntos admisibles mínimos y a cuál se llega depende de la malla. Eso no
  lo arregla ningún orden de marcado: es el material.
- **Como estaba (D5)**, la marca se decidía dentro de las iteraciones: un punto que caía en una
  iteración se quedaba caído (su propia deformación crece), y el conjunto final dependía del camino
  de las iteraciones, también con la simetría impuesta.

**Lo que se midió** (caso 011 como franja en axisimetría; frente entre la última marca y el primer
punto sin marcar; c = 3.8503 m):

| Elementos y escalones | Frente con D5 (m) | Frente con D5 bis (m) |
|---|---|---|
| 32 y 20 | 3.857–3.895 | 3.857–3.895 |
| 64 y 320 | 4.031–4.052 | 3.865–3.885 |
| 128 y 20 | 3.952–3.962 | 3.870–3.880 |
| 256 y 20 | 3.913–3.918 | 3.872–3.877 |
| 512 y 20 | no converge | — |

Con D5 bis las marcas son las mismas con 3, 20, 40 y 80 escalones.

> **Corregido en la v0.0.22**: el párrafo que sigue leyó mal lo medido. Las mallas de la tabla son
> anidadas y comparten el borde de celda de 3.8746 m: por eso el frente no se movía. El frente del
> modelo es un borde de celda, a un lado o a otro de c según dónde caigan los bordes; la sobretensión
> junto al salto existe, y su efecto es otro (con mallas muy finas rompe una celda de más). Y las
> marcas no son las mismas con cualquier número de escalones en todas las mallas. Está en el changelog
> v0.0.22.

**El frente del modelo converge a 3.875 m, un 0.6 % más allá de c, y eso no se va al refinar.** En el
elemento que contiene el salto de σθ, los puntos vecinos del lado elástico ven una tensión algo mayor
que la exacta y llegan al pico; el frente avanza hasta que el lado elástico queda por debajo del pico
más que ese exceso: unos 1.7 MPa, un 2 % del salto. La distancia que eso supone no depende del tamaño
del elemento. Para las tensiones no importa (0.5 % de q con 64 elementos); u(a) va con c a la cuarta
y lo nota. Sharan (2003, pág. 821) lo vio como una diferencia que crece con la caída.

**El test**, `tests/test_brittle_drop_v0021.py` (11 tests): un ensayo homogéneo (el contorno de un
parche sigue una deformación uniforme: bajo el pico no se marca ni se repite nada; pasado, **todos**
los puntos caen en el mismo incremento, que se repite una vez, y la tensión acaba en la superficie
residual, la que da la ley en un punto, igual con 4 y con 8 escalones); el incremento que se guarda es
admisible (en la franja y en un cuarto de anillo: todo punto sin marcar, elástico); con la simetría
impuesta las marcas son las mismas con 3, 20 y 80 escalones y encierran c; una ley sin residual no se
repite nunca; las marcas con las que empieza una fase se conservan; Rust igual a la referencia en
marcas, modos, repeticiones y tensiones; y el aviso de la regla 12. Los tests de la ley
(`test_mc_residual_v0018.py`, `test_hoek_brown_v0019.py`) pasan a decir lo que la ley hace ahora.
Mutaciones, 10 de 10 cazadas: el incremento sin repetir; sin marcar; un punto por repetición; las
repeticiones sin contar; la ley escribiendo la marca (Mohr-Coulomb y Hoek-Brown); la ley sin `brittle`
(las dos); el aviso sin la frase; Rust dejando caer dentro de la ley.

**Lo que se encontró al escribir el ensayo homogéneo**: el ensayo de compresión simple con la cara
lateral libre no converge con la ley residual perfectamente plástica y flujo no asociado (ni con la
frágil en cuatro escalones con flujo asociado). No es de la caída: es la pérdida de unicidad del
ensayo homogéneo con flujo no asociado (de Borst 1988, ec. 6; spec 011). El test usa un parche con la
deformación impuesta en todo el contorno.

## Regla 12: un modelo con una ley frágil dice que depende de la malla

Los valores residuales de un material salen junto al resultado con: «la caída frágil cuando un punto
llega a su superficie de pico, por corte o por tracción: con ella el resultado depende de la malla»
(`report_messages.py`, con su español).

## El caso 011 (STR-30), con la simetría axial impuesta

Por decisión de la propietaria, el modelo del caso es el que impone la hipótesis de la solución: **la
franja en axisimetría** (`tests/_brittle_hole.py`: el eje del hueco es el de revolución, una fila de
T6, v = 0 en todos los nudos, u = 0 en r = b). La tolerancia y las comparaciones, las de antes de
medir.

| Elementos | Tensiones (% de q) | c entre las marcas |
|---|---|---|
| 8 | 36.018 | sí |
| 16 | 8.803 | sí |
| **32** | **1.791** | sí |
| 64 | 0.515 | sí |

La malla del caso, 32 elementos: la primera que cumple. u(a) queda en informativa, como preveía el
caso: σz solo es intermedia en 16 de 154 puntos marcados; el motor da 0.08896 m frente a los
0.08200 m de Park y Kim (un 6.8 % es la arista σz = σθ; el resto, el frente).
`tests/test_case_011_v0021.py` (8 tests): la solución transcrita (su ec. 39, el anillo finito, el
salto, los números del caso), el modelo, el caso, el estudio de malla y por qué u(a) es informativa.

## Hoek-Brown en axisimetría, y el hueco en Hoek-Brown generalizado

La ley (`hoek_brown.py`, `rust/src/hoek_brown.rs`) con cuatro deformaciones: el retorno de deformación
plana con la dirección circunferencial en el lugar de zz y la tangente 4 × 4, como el Mohr-Coulomb.
**Un modelo de usuario la sigue rechazando en axisimetría** (D12), hasta que un caso lo abra.

`tests/test_hoek_brown_hole_v0021.py` (9 tests): la deformación plana dentro de la axisimetría (la
misma tensión con ε_θ = 0, y la tangente 3 × 3 es la 4 × 4 sin la fila y la columna de θ); la tangente
frente a la derivada numérica en las cinco regiones; Rust igual a la referencia con marcas; y **el
hueco en Hoek-Brown generalizado frente a Carranza-Torres (2004)**, ecs. (20) y (23)–(25), leídas sobre
la página y escritas en `comprobaciones/hueco_fragil.py` (con a = 1/2 son las de Park y Kim; con
a = 0.55 la tensión radial cumple el equilibrio y el criterio, integrados aparte):

| Elementos | Perfectamente plástico, a = 0.55 | Frágil, a de 0.55 a 0.60 |
|---|---|---|
| 8 | 17.6 % de q | 22.1 % |
| 16 | 5.0 % | 5.5 % |
| 32 | 1.3 % | 1.4 % |
| 64 | 0.3 % | 0.4 % |

Con el material de pico de su apéndice A y la tolerancia de los casos de hueco (2 % de q). Es la
identidad de la T15. Mutaciones, 3 de 3 cazadas: la fila y la columna de θ fuera de la tangente, en
la referencia y en Rust; la deformación circunferencial fuera del tanteo.

## El caso 012 (STR-03): otro modelo, un hallazgo mucho menor, y sigue sin malla

Con la franja: 19.251 %, 5.487 %, 1.372 % y **2.030 %** de q con 8, 16, 32 y 64 elementos, y c entre
las marcas en las cuatro. La de 32 cumple, pero **el error no baja de 32 a 64**, y el criterio del
estudio pide que baje: sigue siendo un hallazgo y el caso sigue en la lista de pendientes, con sus
criterios sin tocar. Más finas se queda quieto: 0.34 % (96), 0.39 % (128), 0.57 % (192), 0.40 % (256).
El frente queda siempre a menos de un elemento de c, por debajo con 32 y por encima con 64; con un
salto de σθ del 82 % de q, las tensiones de fuera de la banda lo siguen. **Decisión pendiente de la
propietaria**: ampliar la familia y fijar la malla de 128.

Sobre el flujo: con la simetría impuesta las tensiones y las marcas no dependen de mg (iguales con 0,
0.02, 0.1, 0.25 y 0.5); el desplazamiento sí, y con mg = mb_r sale de 0.8 m en un hueco de 1 m de radio
y cambia con los escalones. Park, Tontavanich y Lee (2008, pág. 156) avisan de resultados inestables
para Hoek-Brown con p_i = 0 y s_r = 0.

## Las pruebas del hallazgo

`comprobaciones/estudios_2026-12-04/diag_huecos_salida.txt` se obtuvo con el motor del commit `248227f`
(D5 como estaba). Con este motor, los apartados «el motor» de `diag_huecos_bateria.sh` dan lo del
prototipo de marcas congeladas con la marca en el punto.

## El coste A/B de las partes A y B (T10 y T16): un hallazgo

`comprobaciones/coste_ab.py`, la mediana de 40 llamadas a `update` de Rust, alternando los árboles,
cinco veces cada uno, con la máquina sin otra carga (2026-12-04):

| Árbol | Anillo del caso 002 (1536 puntos) | Zapata del caso 008 (1596 puntos) |
|---|---|---|
| `main` (`a5ee0d3`, antes de la spec) | 0.541–0.561 ms | 0.505–0.537 ms |
| `b77468d` (T2 a T6) | 0.599–0.631 ms | 0.560–0.587 ms |
| `8a29179` (Drucker-Prager y Hoek-Brown) | 0.623–0.642 ms | 0.560–0.588 ms |
| `248227f` (antes de D5 bis) | 0.618–0.629 ms | 0.565–0.589 ms |
| `e8f47d7` (D5 bis y Hoek-Brown en axisimetría) | 0.596–0.636 ms | 0.544–0.581 ms |

**El requisito («el Mohr-Coulomb de los casos 002 y 008, con el mismo coste») no se cumple**: la
llamada por iteración es un 12 % más lenta en el anillo y un 9 % en la zapata (unos 40 ns por punto),
**desde las T2 a T6** (el Mohr-Coulomb en axisimetría, el corte a tracción, el residual y el estado en
Rust). La medida de la T1 daba el mismo coste, y después no se repitió hasta ahora. Las leyes nuevas
(parte B) y D5 bis no añaden nada medible. No se ha corregido: falta saber de dónde sale (lo primero
que mirar, la tangente de deformación plana rellenada a 4 × 4 y el retorno con las regiones del corte
a tracción aunque no haya corte). Queda abierto en las T10 y T16.
