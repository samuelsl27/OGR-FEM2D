# 081 — Junta radial desde la pared de un túnel, con XFEM (Kirsch)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-28` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Caso de la 015 | `030-junta-tunel-kirsch`: el mismo modelo con la malla partida por la junta |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.5, ecs. (8.103)–(8.106), proyectada sobre la junta: `spec/features/015-juntas/comprobaciones/kirsch_junta.py` |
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

`quarter_annulus` de T6, 60 × 88, crecimiento 1.08 (sin línea de nudos en 32°): el estudio, en la T9.
