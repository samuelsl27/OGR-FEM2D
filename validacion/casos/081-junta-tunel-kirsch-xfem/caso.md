# 081 — Junta radial desde la pared de un túnel, con XFEM (Kirsch)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-28` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Caso de la 015 | `030-junta-tunel-kirsch`: el mismo modelo con la malla partida por la junta |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.5, ecs. (8.103)–(8.106), proyectada sobre la junta: `spec/completed/015-juntas/comprobaciones/kirsch_junta.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca elástica; junta elástica **XFEM**; una fase de excavación |

## Qué comprueba

La junta XFEM (spec 031) en un campo no uniforme: el caso 030 con una malla radial que **no tiene
ninguna línea de nudos en 32°**, de modo que la junta corta los T6 y sus puntos están en los cortes con
los lados de los elementos. Con la junta casi rígida, la identidad «junta muy rígida = medio continuo»
con la junta cortando elementos y la prueba de que la integración de Newton-Cotes por tramo (031, D6)
no oscila.

## Geometría, materiales, contorno y fase

Los del 030 (a = 4 m, b = 400 m, E = 5000 MPa, ν = 0.3, σh = 4 y σv = 8 MPa de compresión, rodillos en
los ejes, contorno exterior fijo, el hueco sin mallar). La junta, la polilínea de la pared al contorno
exterior a 32°, XFEM (031, D16); sus dos extremos, en contornos (abiertos por la geometría, D3).

## Valor esperado y de dónde sale

El del 030: σn = σθθ y τ = σrθ de Kirsch en θ = 32°, ahora en los puntos de la junta (los cortes con
los lados de los elementos y, con el T6, el medio de cada tramo).

## Tolerancias, escritas antes de medir

**Las del 030**, en todos los puntos de la junta con r ≤ 10 a: con la junta de la ficha, σn al 3 % en
cada punto, τ al 3 % del mayor |τ| de Kirsch (al 4 % en el de la pared); casi rígida, al 1 % las dos.
Por qué: la aproximación de la junta XFEM es la misma que la de la malla partida (031, D2); cambian la
malla y el sitio de los puntos, que se fijan con el estudio (regla 9).

## Malla y resultado

`quarter_annulus` de T6 sin línea de nudos en 32°: **100 × 352, crecimiento 1.08**. El estudio (el error mayor
en r ≤ 10a; σn relativo en cada punto; τ del mayor |τ|; τ en la pared):

| Malla | Ficha: σn | τ | pared | Rígida: σn | τ | pared |
|---|---|---|---|---|---|---|
| 30 × 44, 1.1675 | 1.54 % | 4.37 % | 2.92 % | 2.94 % | 4.62 % | 1.26 % |
| 60 × 88, 1.08 | 0.70 % | 2.54 % | 3.66 % | 0.63 % | 2.74 % | 1.43 % |
| 100 × 176, 1.08 | 0.81 % | 2.54 % | 2.89 % | 0.17 % | 1.09 % | 0.05 % |
| 120 × 176, 1.06 | 0.81 % | 2.45 % | 2.90 % | 0.17 % | 1.10 % | 0.07 % |
| 60 × 352, 1.08 | 0.64 % | 3.06 % | 3.88 % | 0.61 % | 0.79 % | 0.05 % |
| **100 × 352, 1.08** | **0.82 %** | **2.23 %** | **2.67 %** | **0.09 %** | **0.78 %** | **0.01 %** |

Las dos juntas, **dentro de todas sus tolerancias** con 100 × 352. Lo que pedía esa malla (investigado el 2026-12-15, a
petición de la propietaria): con 100 × 176 la junta casi rígida daba τ al 1.09 %, y **todo el error estaba en el punto
medio de los tramos** (la regla de Simpson del T6); en los extremos, sobre los lados de los elementos, 0.11 %. No es la
penalización: con kn de 10⁶ a 10¹⁰ el error del punto medio no cambia. Converge al refinar en ángulo, más despacio que
el de los extremos (punto medio 2.73, 1.09 y 0.78 % con 88, 176 y 352 divisiones; extremos 0.28, 0.11 y 0.05 %), así que
el caso XFEM pide una malla más fina en ángulo que el 030 (60 × 90).
