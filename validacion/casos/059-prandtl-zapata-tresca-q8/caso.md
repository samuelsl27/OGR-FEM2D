# 059 — Zapata en faja sobre un material de Tresca (Prandtl) con Q8

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-05` (en `../Referencias/Ejemplos/Casos_por_problema/`), que pide T6 y Q8 |
| Fuente científica | Prandtl (1921) y Hill (1950), a través de de Souza Neto, Perić y Owen (2008), §7.5.4, ec. (7.178), y §8.4.3 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Tresca (Mohr-Coulomb con φ = ψ = 0); asiento impuesto por fases en totales; Q8 con Gauss 2 × 2, reducida (spec 021, D3) |

## Qué comprueba

La carga de colapso con el Q8 de integración reducida, el elemento con el que de Souza Neto et al.
resuelven esta zapata (menos del 1 % con 135 Q8): flujo isócoro, donde un elemento que bloquea
sobrestima el colapso.

## Geometría, material, contorno y carga

La variante (a) del caso 008: medio dominio por simetría, 0 ≤ x ≤ W, −D ≤ y ≤ 0, W = D = 30 m (el
dominio de su estudio); zapata rígida y lisa de semiancho b = 3 m; E = 250 MPa, ν = 0.2,
c = 0.1 MPa; x = 0 y x = W con u = 0, y = −D fijo; los asientos de la tabla del caso 008.

## Valor esperado

P_lim = (2 + π) c = 0.514159 MPa. Tolerancias, las del caso 008, escritas antes de medir:
**2 %** en P_lim (la presión media de la última fase) y la **meseta** (|P(32 δe) − P(24 δe)| /
P(32 δe) ≤ 0.005).

## Malla

Por su estudio (`esperado.json`, «estudios»): la malla del caso 008 con Q8.
