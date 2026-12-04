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
| **32** | **1.791** | sí (3.8566 a 3.8952 m; c = 3.8503 m) |
| 64 | 0.515 | sí |

La malla del caso es la de 32 elementos, la primera que cumple. Con 40 escalones, 1.789 %, y las
mismas marcas con 3, 20, 40 y 80.

**u(a) es informativa**, como preveía el caso: σz solo es estrictamente intermedia en 16 de los 154
puntos marcados (los de r > 3.70 m); en el resto la tensión está en la arista σz = σθ y el material
fluye también fuera del plano, cosa que la solución de Park y Kim no contempla. El motor da
u(a) = 0.08896 m, un 8.5 % más que sus 0.08200 m. De ese 8.5 %, un 6.8 % es la arista (integrando su
ec. 23 con los dos mecanismos de la arista sale 0.08755 m; es nuestro y no un valor esperado) y el
resto es que el frente del modelo queda un 0.6 % más allá de c: se detiene donde el lado elástico está
unos 1.7 MPa por debajo del pico (un 2 % del salto de σθ), y u(a) va con c a la cuarta.

**En un modelo de dos dimensiones el resultado frágil depende de la malla.** Este caso valida la ley y
el solver donde la solución cerrada vale; no dice que un túnel mallado en dos dimensiones dé esta
solución (el programa lo avisa junto al resultado, regla 12).
