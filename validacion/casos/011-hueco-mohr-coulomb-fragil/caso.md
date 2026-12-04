# 011 — Hueco circular en un Mohr-Coulomb frágil-plástico (Reed; Park y Kim)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-30` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Park, K.-H. y Kim, Y.-J. (2006), «Analytical solution for a circular opening in an elastic–brittle–plastic rock», *Int. J. Rock Mech. Min. Sci.* 43, 616–622: las tensiones y el radio plástico, ecs. (5)–(7) y (13)–(17), págs. 617–618; el desplazamiento de su «caso 3», ecs. (20)–(26) y (34)–(39), págs. 618–619, «the same as those of Reed [6]» (Reed 1986, la fuente que cita la ficha, que no está en la bibliografía) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb frágil (pico y residual, spec 008, D5); excavación desde un campo hidrostático |

## La ficha es incoherente (spec 008, revisión)

Con la tabla de la ficha (c = 30 MPa, φ = 30°, q = 30 MPa) la resistencia a compresión es
2c cos φ/(1 − sin φ) = 103.9 MPa > 2q = 60 MPa: **el hueco no plastifica**. Sus gráficas cuadran con
q = 100 MPa (y r0 = 4 m): con q = 100 MPa la solución da c/a = 1.94 y el salto de σθ en c de 87.6 a
174.2 MPa, los de las gráficas (c ≈ 7.8 m con r0 = 4 m; de ≈ 85–88 a ≈ 177 MPa). **El caso usa
q = 100 MPa** y el radio de la tabla, a = 2 m. Su resistencia a tracción (10 MPa) no se activa con
todo en compresión, y no entra (spec 008, D3: σt_r = 10 > c_r cot φ_r = 8.66 no sería válido).

## Geometría y contorno

El anillo a ≤ r ≤ b con a = 2 m y b = 40 m (el de la ficha), un cuarto por simetría:
`ogr_fem2d.engine.mesh_radial.quarter_annulus`; v = 0 en y = 0, u = 0 en x = 0, el contorno exterior
fijo. La solución de referencia es la del modelo tal como se malla: **el anillo finito con u(b) = 0**
(como el caso 002, spec 001, D3 bis), `comprobaciones/hueco_fragil.py`, `finite`.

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

## Estado: hallazgo (2026-12-04)

El estudio de malla no encontró ninguna que cumpla (tensiones a 83–107 % de q, sin bajar al refinar),
y según el protocolo es un hallazgo: **el caso no tiene malla y no se corre**; sus criterios no se han
tocado. Investigado (changelog v0.0.18, T9): la caída instantánea a residual no fija una solución
única. Con la simetría axial impuesta (el mismo problema como franja en axisimetría) el motor da esta
solución, a 1.79 % con 32 elementos y a 0.52 % con 64; en el cuarto de anillo llega a otro equilibrio,
con puntos intactos dentro de la zona rota. u(a) quedaría en informativa, como preveía el caso: σz no
es intermedia para r < 3.70 m. Qué modelo lleva el caso es decisión de la propietaria (spec 008,
tasks.md, T9).
