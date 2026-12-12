# 060 — Zapata circular sobre un material con cohesión y rozamiento (Cox et al.) con Q8

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el ejemplo de §8.4.4 de de Souza Neto et al. 2008, con el Q8 de su malla) |
| Fuente científica | Cox, Eason y Hopkins (1961), *Phil. Trans. R. Soc. Lond. A* 254, 1–45, a través de de Souza Neto, Perić y Owen (2008), §8.4.4, ecs. (8.152)–(8.153) |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimetría; Mohr-Coulomb asociado, φ = ψ = 20°; asiento impuesto por fases en totales; Q8 con Gauss 2 × 2 (spec 021, D3, D5) |

## Qué comprueba

La plasticidad de Mohr-Coulomb con el Q8 en axisimetría (spec 021, D6). El caso 010, el mismo con
T6, necesitó 7696 elementos y 45 minutos para el 3 % y va en el banco.

## Geometría, material, contorno y carga

Los del caso 010: zapata circular rígida y lisa de radio a = 3 m sobre un medio sin peso,
0 ≤ r ≤ 30 m, −30 ≤ z ≤ 0; E = 10⁴ MPa, ν = 0.48, c = 0.49 MPa, φ = ψ = 20°; el eje con u = 0,
r = W con u = 0, la base fija; los asientos de la tabla del caso 010. La presión media, la suma de
las reacciones del anillo entero sobre π a².

## Valor esperado

P_lim = 20.1 c = 9.849 MPa. Tolerancias, las del caso 010, escritas antes de medir: **3 %** y la
**meseta** (|P(64 δe) − P(48 δe)| / P(64 δe) ≤ 0.005).

## Malla

Por su estudio (`esperado.json`, «estudios»). Dónde corre (la suite o el banco), por lo que tarde.
