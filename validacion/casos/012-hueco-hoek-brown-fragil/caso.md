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

## El hallazgo, la enmienda del modelo y lo que queda (2026-12-04)

Con el cuarto de anillo en deformación plana ninguna malla cumplía (21.8, 19.7 y 58.7 % de q, y la de
64 × 32 no convergía): el hallazgo del caso 011 (la caída instantánea no fija una solución única, y en
una malla de dos dimensiones los puntos de una corona se descargan unos a otros; changelog v0.0.18, T9, y
v0.0.19, T15). Por decisión de la propietaria el modelo pasa a ser el que impone la simetría axial de
la solución, como en el caso 011; la ley de Hoek-Brown se amplió a axisimetría para ello (spec 008, D12;
`tests/test_hoek_brown_hole_v0021.py`). **La tolerancia y las comparaciones no han cambiado.**

**El estudio con la franja:**

| Elementos | Tensiones (% de q) | c entre las marcas |
|---|---|---|
| 8 | 19.251 | sí |
| 16 | 5.487 | sí |
| 32 | 1.372 | sí (frente entre 2.099 y 2.121 m; c = 2.1453 m) |
| 64 | 2.030 | sí (frente entre 2.199 y 2.210 m) |
| 128 | 0.389 | sí (2.153 a 2.159 m) |
| 256 | 0.400 | sí (2.155 a 2.157 m) |

**Sigue siendo un hallazgo, mucho menor, y el caso sigue sin malla**: la de 32 elementos cumple las
dos comparaciones, pero el error no baja de 32 a 64 (2.03 %, tres centésimas por encima de la
tolerancia), y el criterio del estudio pide que baje. El frente del modelo queda siempre a menos de
un elemento de c, pero por debajo con 32 y por encima con 64, y con un salto de σθ del 82 % de q las
tensiones de fuera de la banda lo siguen. Con mallas más finas el resultado se queda quieto: 0.34 % con
96, 0.39 % con 128, 0.57 % con 192 y 0.40 % con 256. Lo mismo con 3, 20, 40 y 80 escalones.
**Pendiente de la decisión de la propietaria**: ampliar la familia del estudio y fijar la malla de 128.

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
