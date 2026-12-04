# 011 — Hueco circular en un Mohr-Coulomb frágil-plástico (Reed; Park y Kim)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-30` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Park, K.-H. y Kim, Y.-J. (2006), «Analytical solution for a circular opening in an elastic–brittle–plastic rock», *Int. J. Rock Mech. Min. Sci.* 43, 616–622: las tensiones y el radio plástico, ecs. (5)–(7) y (13)–(17), págs. 617–618; el desplazamiento de su «caso 3», ecs. (20)–(26) y (34)–(39), págs. 618–619, «the same as those of Reed [6]» (Reed 1986, la fuente que cita la ficha, que no está en la bibliografía) |
| Tipo de referencia | analítica |
| Tipo de análisis | el hueco en deformación plana, modelado **con la simetría axial impuesta** (una franja en axisimetría con ε_z = 0); Mohr-Coulomb frágil (pico y residual, spec 008, D5 y D5 bis); excavación desde un campo hidrostático |

## La ficha es incoherente (spec 008, revisión)

Con la tabla de la ficha (c = 30 MPa, φ = 30°, q = 30 MPa) la resistencia a compresión es
2c cos φ/(1 − sin φ) = 103.9 MPa > 2q = 60 MPa: **el hueco no plastifica**. Sus gráficas cuadran con
q = 100 MPa (y r0 = 4 m): con q = 100 MPa la solución da c/a = 1.94 y el salto de σθ en c de 87.6 a
174.2 MPa, los de las gráficas (c ≈ 7.8 m con r0 = 4 m; de ≈ 85–88 a ≈ 177 MPa). **El caso usa
q = 100 MPa** y el radio de la tabla, a = 2 m. Su resistencia a tracción (10 MPa) no se activa con
todo en compresión, y no entra (spec 008, D3: σt_r = 10 > c_r cot φ_r = 8.66 no sería válido).

## Geometría y contorno

El anillo a ≤ r ≤ b con a = 2 m y b = 40 m (el de la ficha), **como franja en axisimetría**: el eje
del hueco es el eje de revolución, y el modelo es la franja a ≤ r ≤ b de una fila de triángulos de seis
nudos (`tests/_brittle_hole.py`), con v = 0 en todos los nudos (ε_z = 0, la deformación plana del
hueco) y u = 0 en r = b. La solución de referencia es la del modelo tal como se malla: **el anillo
finito con u(b) = 0** (como el caso 002, spec 001, D3 bis), `comprobaciones/hueco_fragil.py`, `finite`.

**Por qué así y no el cuarto de anillo del caso 002** (enmienda del 2026-12-04, abajo): la solución
cerrada supone la simetría axial, y con una caída instantánea una malla de dos dimensiones no tiene
por qué seguirla. Este modelo impone la hipótesis de la solución.

## Materiales y parámetros

E = 40 000 MPa, ν = 0.2; pico c = 30 MPa, φ = 30°; residual c_r = 5 MPa, φ_r = 30°; ψ = 30°:
**asociado en la zona residual** (el de la ficha, ψ = φ_r), que no depende de la robustez del flujo no
asociado (spec 007, RF-8).

## Carga

El campo hidrostático de compresión q = 100 MPa en todos los puntos y una fase sin carga: el hueco,
que la malla no tiene, se excava por el término de tensión inicial (spec 001), con p_i = 0.

## Valor esperado y de dónde sale

De Park y Kim (2006) en el anillo finito (lo nuestro: el anillo elástico de Lamé con u(b) = 0, como
spec 001): **c = 3.85034 m**, σr(c) = 23.4371 MPa, σθ salta de 174.234 a 87.632 MPa en c, **u(a) =
0.0819966 m** hacia el centro. En el medio infinito, c = 3.88510 m y u(a) = 0.0856502 m (su ec. 39,
reproducida por la integración a 1e-13).

## Tolerancia y estudios

En `esperado.json`, escritos antes de la primera medida (spec 008, T9).

## El hallazgo y la enmienda del modelo (2026-12-04)

El caso se escribió con el cuarto de anillo en deformación plana del caso 002. Su estudio de malla no
encontró ninguna que cumpla (tensiones a 83, 85, 102 y 107 % de q con 8 × 4 a 64 × 32, sin bajar al
refinar): un hallazgo, según el protocolo. Investigado a petición de la propietaria (changelog v0.0.18,
T9; v0.0.21):

- **La caída instantánea no fija una solución única.** Cualquier conjunto de puntos rotos es
  admisible si los rotos están en la resistencia residual y los demás dentro de la de pico.
- **En una corona de una malla de dos dimensiones los puntos comparten la fuerza circunferencial en
  serie**: el primero que rompe descarga a sus vecinos, que ya no llegan al pico; quedan puntos
  intactos dentro de la zona rota y el resultado depende de la malla y de los escalones. Es la
  localización de un ablandamiento sin regularizar.
- **Las coronas, entre sí, trabajan en paralelo**: romper una carga a las demás. Con la simetría
  axial impuesta, el conjunto de marcas es el menor que la ley admite, y es el de la solución cerrada.

Por decisión de la propietaria, el modelo del caso es el que impone la hipótesis de la solución (la
franja en axisimetría), y el motor decide las marcas fuera de las iteraciones (spec 008, D5 bis). **La
tolerancia y las comparaciones no han cambiado.**

## Lo que dio el estudio (2026-12-04)

| Elementos | Tensiones (% de q) | c entre las marcas |
|---|---|---|
| 8 | 36.018 | sí |
| 16 | 8.803 | sí |
| 32 | 1.791 | sí (3.8566 a 3.8952 m; c = 3.8503 m) |
| 64 | 0.515 | sí |
| **128** | **0.516** | sí (3.8699 a 3.8796 m) |
| 256 | 0.535 | sí |

**La malla del caso es la de 128 elementos, fijada por la propietaria el 2026-12-04** (la enmienda del
estudio, en `esperado.json`). La primera que cumple es la de 32, y fue la del caso unas horas; cumple
por dónde caen sus bordes (abajo), y la de 128 es la primera que cumple caigan donde caigan. Con ella,
el mismo frente y el mismo error con 1, 2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100 y 160
escalones. De 64 elementos en adelante el error ya no baja: es el del frente, que en las tres mallas
queda en el mismo borde de celda.

**u(a) es informativa**, como preveía el caso: σz solo es estrictamente intermedia en 32 de los 616
puntos marcados (los de r > 3.70 m); en el resto la tensión está en la arista σz = σθ y el material
fluye también fuera del plano, cosa que la solución de Park y Kim no contempla. El motor da
u(a) = 0.08898 m, un 8.5 % más que sus 0.08200 m. De ese 8.5 %, un 6.8 % es la arista (integrando su
ec. 23 con los dos mecanismos de la arista sale 0.08755 m; es nuestro y no un valor esperado) y el
resto es que el frente del modelo queda un 0.6 % más allá de c, y u(a) va con c a la cuarta. (Ese
0.6 % es el borde de la celda de c, 3.8746 m, que rompe entera; las mallas de la familia son anidadas y
comparten ese borde. Aquí se dijo primero que el frente se detenía ahí porque el lado elástico tiene
que quedar un 2 % del salto por debajo del pico, a una distancia de c que no dependía de la malla. Esa
sobretensión junto al salto existe, pero no fija el frente: con los bordes en otro sitio queda a un
lado o a otro de c. Abajo.)

## Por qué 128 elementos: la malla de 32 cumple por dónde caen sus bordes (2026-12-04, v0.0.22 y v0.0.24)

Al fijar la malla del caso 012 se midió dónde cae el frente del modelo según dónde caigan los bordes de
las celdas (`comprobaciones/barrido_hueco_franja.py`; salida en
`comprobaciones/estudios_2026-12-04/barrido_011_franja.txt`). **El frente es siempre un borde de
celda** (la celda de c rompe entera o no rompe), entre 0.2 celdas antes de c y una después, y el error
de las tensiones lo sigue. Con el mismo número de elementos y otro crecimiento (40 mallas por número,
20 y 40 escalones):

| Elementos | Tensiones, de la mejor malla a la peor (% de q) | Dentro de la tolerancia |
|---|---|---|
| 32 | 1.07 a 6.13 | solo en algunas |
| 64 | 0.26 a 2.76 | solo en algunas |
| 128 | 0.08 a 1.55 | en todas |
| 256 | 0.03 a 0.90, y en 8 de las 40 mallas rompe una o dos celdas de más | no en todas |

**Refinar más allá de 128 no mejora.** Junto al salto de σθ los primeros puntos de la celda siguiente
ven una tensión algo mayor que la exacta (unos 1.7 MPa, un 2 % del salto, sea cual sea el tamaño de la
celda), y el margen del lado elástico bajo el pico crece con la distancia al frente: una celda pequeña
no da margen, y rompe también. Con 256 elementos pasa en 8 de las 40 mallas (las marcas dejan de
encerrar c y la comparación falla), y en 3 depende de si son 20 o 40 escalones.

En la malla de 32 elementos c cae al final de su celda (a 0.92) y el borde queda a 0.024 m de c: por
eso da 1.79 %. Con los bordes en otro sitio la misma cantidad de elementos da hasta un 6 %. La familia
del estudio es anidada y todas sus mallas comparten ese borde, así que el error bajó limpio (36, 8.8,
1.79, 0.52 %) sin que eso dijera cuánto depende de la posición de los bordes.

**Por eso la propietaria pasó la malla del caso a 128 elementos**, como la del caso 012: es la primera
que cumple caigan donde caigan sus bordes. **La tolerancia y las comparaciones no han cambiado.**

**En un modelo de dos dimensiones el resultado frágil depende de la malla.** Este caso valida la ley y
el solver donde la solución cerrada vale; no dice que un túnel mallado en dos dimensiones dé esta
solución (el programa lo avisa junto al resultado, regla 12).
