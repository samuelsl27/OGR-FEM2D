# 034 — El hueco de Kirsch con el contorno exterior cerca e infinito

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-01` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4–8.5; el elemento infinito, Zienkiewicz y Taylor (2000), vol. 1, §9.13: `spec/completed/016-interfaz-estructural-y-contornos-infinitos/comprobaciones/kirsch_lame.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; una fase; contorno exterior infinito |

## Qué comprueba

Que el elemento infinito (spec 016, D1–D3) hace de medio infinito con el contorno exterior a 3a: el
hueco del caso 005 con el contorno cuadrado de semilado 3 m en lugar de 100 m.

## Geometría, materiales, contorno y fase

- Hueco de a = 1 m en un cuadrado de semilado 3 m; los cuatro lados, infinitos, con el polo en el
  centro del hueco.
- Roca elástica, E = 10 000 MPa, ν = 0.2.
- Tensión inicial **hidrostática**, p0 = 30 MPa, y **con K = 0.5**, σ1 = 30 MPa según x y σ2 = 15 MPa
  según y (compresión positiva); una fase que excava el hueco.
- Contraste informativo: el mismo modelo con el contorno exterior fijo.

## Valor esperado y de dónde sale

σθ(a) y ur(a) de Kirsch (JCZ 8.113–8.125), en `esperado.json`: en el hidrostático, 60 MPa y 3.6 mm
en toda la pared; con K = 0.5, de 15 a 75 MPa y de 4.68 a 0.72 mm de θ = 0 a 90°.

## Tolerancias, escritas antes de medir

- **Hidrostático, 0.5 %**: el campo inducido es a²p/(2Gr), que el elemento lleva exacto por cada
  radial; queda la malla (la tolerancia del 005).
- **K = 0.5, 4 %**: lo anterior más la parte del campo que el elemento (1/r) no lleva, el término
  (a/r)³: en r = 3a es el 3.5 % de ur, tomado sin atenuar hasta el hueco como cota.

Relativas al mayor valor absoluto de cada magnitud en la pared.

## Malla y resultado

Por fijar con su estudio en la T17 (regla 9).
