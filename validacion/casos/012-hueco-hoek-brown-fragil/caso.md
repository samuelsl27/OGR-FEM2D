# 012 — Hueco circular en un Hoek-Brown frágil-plástico (Hoek y Brown)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-03` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Hoek, E. y Brown, E. T. (1980), *Underground Excavations in Rock*, IMM, Londres: la zona rota alrededor del túnel, ecs. (92)–(106), PDF 127–128 (a partir de Ladanyi); la ficha las cita por la edición de 1982. Las mismas, en otra notación, en Park, K.-H. y Kim, Y.-J. (2006), *Int. J. Rock Mech. Min. Sci.* 43, 616–622, ecs. (3)–(4) y (7)–(12) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Hoek-Brown frágil (pico y residual con a = 1/2, spec 008, D5 y D8); excavación desde un campo hidrostático |

## Geometría y contorno

El anillo a ≤ r ≤ b con a = 1 m y b = 20 m, un cuarto por simetría:
`ogr_fem2d.engine.mesh_radial.quarter_annulus`; v = 0 en y = 0, u = 0 en x = 0, el contorno exterior
fijo. La ficha pone el contorno a 5 m con elementos infinitos, que el programa no tiene: aquí b/a =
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

## Estado: hallazgo (2026-12-04)

El estudio de malla no encontró ninguna que cumpla (tensiones a 20–59 % de q; la de 64 × 32 no
converge), y según el protocolo es un hallazgo: **el caso no tiene malla y no se corre**; sus
criterios no se han tocado. Es el del caso 011 (la caída instantánea no fija una solución única), con
dos cosas propias (changelog v0.0.19, T15): el residual casi no tiene resistencia en la pared sin
presión interior y el frente queda en 2.2–2.4 m en vez de 2.145 m incluso sin ablandamiento; y mg = mb_r,
elegido arriba, es una dilatancia de hasta 80 en la pared. La ley no está en axisimetría (D12), así que
la franja que resuelve el caso 011 no se puede montar aquí. Decisión de la propietaria (spec 008,
tasks.md, T15).
