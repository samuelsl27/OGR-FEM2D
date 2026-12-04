# 012 — Hueco circular en un Hoek-Brown frágil-plástico (Hoek y Brown)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-03` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Hoek, E. y Brown, E. T. (1980), *Underground Excavations in Rock*, IMM, Londres: la zona rota alrededor del túnel, ecs. (92)–(106), PDF 127–128 (a partir de Ladanyi); la ficha las cita por la edición de 1982. Las mismas, en otra notación, en Park, K.-H. y Kim, Y.-J. (2006), *Int. J. Rock Mech. Min. Sci.* 43, 616–622, ecs. (3)–(4) y (7)–(12) |
| Tipo de referencia | analítica |
| Tipo de análisis | el hueco en deformación plana, modelado **con la simetría axial impuesta** (una franja en axisimetría con ε_z = 0, como el caso 011); Hoek-Brown frágil (pico y residual con a = 1/2, spec 008, D5, D5 bis y D8); excavación desde un campo hidrostático |

## Geometría y contorno

El anillo a ≤ r ≤ b con a = 1 m y b = 20 m, **como franja en axisimetría** (el modelo del caso 011,
`tests/_brittle_hole.py`): el eje del hueco es el eje de revolución, v = 0 en todos los nudos (ε_z = 0)
y u = 0 en r = b. (Hasta la enmienda del 2026-12-04 era un cuarto de anillo en deformación plana; abajo.) La ficha pone el contorno a 5 m con elementos infinitos, que el programa no tiene: aquí b/a =
20, como en el caso 011, y la solución de referencia es la del modelo tal como se malla, **el anillo
finito con u(b) = 0** (`comprobaciones/hueco_fragil.py`, `finite`: las tensiones de la zona rota no
dependen de b; el anillo elástico es el de Lamé, como la spec 001).

## Materiales y parámetros

E = 10 000 MPa, ν = 0.25, σci = 100 MPa; pico mb = 2.515, s = 0.003865; residual mb_r = 0.5, s_r =
1·10⁻⁵ (la tabla de la ficha dice «1e10⁻⁵»; con 1·10⁻⁵ salen sus valores de control); a = a_r = 1/2,
el criterio de 1980 (ec. 92) en la forma generalizada de la ley. mg = 0.5 = mb_r: **asociado en la
zona residual**, como el caso 011. Las tensiones y el radio plástico no dependen del flujo; la ficha da
dos dilatancias (0° y 30°) y un solo juego de resultados.

## Carga

El campo hidrostático de compresión q = 30 MPa en todos los puntos y una fase sin carga: el hueco se
excava por el término de tensión inicial (spec 001), con p_i = 0.

## Valor esperado y de dónde sale

De Hoek y Brown (1980) en el anillo finito: **c = 2.14529 m**, σr(c) = 7.52368 MPa, σθ salta de
51.4652 a 26.9217 MPa en c (compresión positiva). En el medio infinito, c = 2.16834 m y σr(c) =
7.73248 MPa (M = 0.22268), los valores de control de la ficha (2.17 m y 7.73 MPa; σθ de 52.3 a 27.4
MPa; en el borde σθ = 0.316 MPa).

**No se compara el desplazamiento**: la ficha no lo compara, y el de Park y Kim supone el flujo de
Mohr-Coulomb (su ec. 22), que no es el potencial de esta ley (Clausen 2007, ec. 6.13).

## Tolerancia y estudios

En `esperado.json`, escritos antes de la primera medida (spec 008, T15).

## El hallazgo, la enmienda del modelo y la malla (2026-12-04)

Con el cuarto de anillo en deformación plana ninguna malla cumplía (21.8, 19.7 y 58.7 % de q, y la de
64 × 32 no convergía): el hallazgo del caso 011 (la caída instantánea no fija una solución única, y en
una malla de dos dimensiones los puntos de una corona se descargan unos a otros; changelog v0.0.18, T9, y
v0.0.19, T15). Por decisión de la propietaria el modelo pasa a ser el que impone la simetría axial de
la solución, como en el caso 011; la ley de Hoek-Brown se amplió a axisimetría para ello (spec 008, D12;
`tests/test_hoek_brown_hole_v0021.py`). **La tolerancia y las comparaciones no han cambiado.**

**El estudio con la franja** (20 escalones; c = 2.1453 m):

| Elementos | Tensiones (% de q) | Frente: última marca y primer punto sin marcar (m) | c entre las marcas |
|---|---|---|---|
| 8 | 19.251 | 2.075 y 2.167 | sí |
| 16 | 5.487 | 2.090 y 2.134 | sí |
| 32 | 1.372 | 2.099 y 2.121 | sí |
| 64 | 2.030 | 2.199 y 2.210 | sí |
| **128** | **0.389** | 2.153 y 2.159 | sí |
| 256 | 0.400 | 2.155 y 2.157 | sí |

**El error no baja de 32 a 64, y se sabe por qué.** El frente del modelo es siempre un borde de celda:
dentro de una celda el desplazamiento es cuadrático y sus puntos no pueden quedar a los dos lados del
salto de σθ, así que la celda de c rompe entera o no rompe (rompe cuando c entra en ella más de entre
una décima y una cuarta parte, según la malla). El frente queda entonces entre 0.2 celdas antes de c y una después, según
dónde caigan los bordes, y las tensiones de fuera de la banda lo siguen: su error es unas tres cuartas
partes del error relativo del frente. Con 32 elementos c cae al principio de su celda, que no rompe, y
el frente queda cerca; con 64 cae a un tercio, la celda rompe y el frente queda 0.6 celdas más allá.

**Con los bordes en otro sitio** (el mismo número de elementos con otro crecimiento, 40 mallas por
número, 20 y 40 escalones: `comprobaciones/barrido_hueco_franja.py`, salida en
`comprobaciones/estudios_2026-12-04/barrido_012_franja.txt`):

| Elementos | Tensiones, de la mejor malla a la peor (% de q) | Dentro de la tolerancia |
|---|---|---|
| 32 | 1.25 a 4.96 | solo en algunas |
| 64 | 0.33 a 2.89 | solo en algunas |
| **128** | **0.13 a 1.52** | **en todas** |
| 256 | 0.03 a 0.88, y en 4 de las 40 mallas rompe una celda de más (abajo) | no en todas |

**La malla del caso: 128 elementos, fijada por la propietaria** (2026-12-04, ampliando la familia del
estudio después de medir; la enmienda está en `esperado.json`). Es la primera de la familia a partir de
la cual cumplen ella y todas las más finas, y la primera que cumple caigan donde caigan sus bordes. La
de 32 cumple, pero por dónde caen los suyos. **El criterio del estudio (que el error baje en cada
malla) no se cumple, y queda como hallazgo con su causa. Ni la tolerancia ni las comparaciones han
cambiado.**

**Los escalones.** Con la malla del caso el frente y el error de las tensiones son los mismos con 1,
2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100 y 160 escalones (y las marcas, punto a punto, con 3,
20 y 40). **No es así en todas las mallas**: con 256
elementos, en 6 de las 40 mallas del barrido el frente cambia en una celda de 20 a 40 escalones, y en 5
corridas rompe una celda más que la de c, con lo que las marcas dejan de encerrar c y la comparación de
las tensiones falla (78 % de q en la celda de más). Pasa cuando una repetición del incremento deja una
celda a medio romper: sus últimos puntos y los primeros de la celda siguiente llegan al pico a la vez.
Y pasa con celdas pequeñas porque junto al salto de σθ los primeros puntos de la celda siguiente ven
una tensión algo mayor que la exacta, sea cual sea el tamaño de la celda, mientras que el margen del
lado elástico bajo el pico crece con la distancia al frente: una celda pequeña no da margen. Es otro
equilibrio que la ley admite (hay muchos: spec 008, D5 bis), una celda más allá. Con 64 y con 128
elementos no pasa en ninguna de las 40 mallas. **Refinar más allá de 128 no mejora.**

**El flujo.** Con la simetría axial impuesta las tensiones y las marcas no dependen de mg (las mismas
con mg = 0, 0.02, 0.1, 0.25 y 0.5), como dice la solución. El desplazamiento sí, y **mg = mb_r, elegido
arriba, no es un flujo razonable para este residual**: «asociado» en una superficie con s_r = 10⁻⁵ es
una dilatancia de hasta 80 en la pared, y u(a) sale de 0.8 m en un hueco de 1 m de radio y cambia con
los escalones. Con mg = 0, u(a) = 0.0176 m (la solución de Park y Kim con ψ = 0 da 0.0171 m, y supone
σz intermedia). El caso no compara el desplazamiento. Park, Tontavanich y Lee (2008, pág. 156) ya avisan
de resultados inestables para Hoek-Brown con p_i = 0 y s_r = 0.

**El mismo problema con otro exponente sí sale limpio**: el hueco en Hoek-Brown generalizado con
a = 0.55, perfectamente plástico y frágil (a 0.60), frente a Carranza-Torres (2004), a 1.3 % y 1.4 % con
32 elementos y a 0.3 % y 0.4 % con 64, bajando en cada malla (`tests/test_hoek_brown_hole_v0021.py`).
