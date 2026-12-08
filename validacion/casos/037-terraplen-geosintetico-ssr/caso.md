# 037 — Terraplén reforzado con un geosintético sobre arcilla blanda: SSR frente a OGR Slip2D

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-24` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Comparación con OGR Slip2D (Spencer); el problema, el caso 1 de Borges y Cardoso (2002), sin conseguir |
| Tipo de referencia | comparación |
| Tipo de análisis | deformación plana; Mohr-Coulomb; SSR; geosintético con interfaz a los dos lados |

## Qué comprueba

El geosintético (spec 016, D5) con su interfaz en un SSR, frente al equilibrio límite de OGR
Slip2D con el mismo refuerzo. **Es una comparación, no una validación** (D15): la ficha no da la
rigidez del refuerzo ni los módulos, que mueven el factor del SSR (P22).

## Geometría, materiales y refuerzo

- La del caso 1 de la ficha (H = 7 m): el relleno superior (φ' = 35°, γ = 21.9) e inferior
  (φ' = 33°, γ = 17.2), c' = 0, sobre cinco estratos de arcilla (cu 43, 31, 30, 32 y 32 kPa).
- E = 10 000 kPa y ν = 0.3 en todos (sin documentar: declarados).
- El geosintético a y = 0.9 m, de x = −50 a −1.107 m: T = 200 kN/m, **J = 20 000 kN/m** (100 T, la
  regla de la referencia al importar, declarada); la interfaz a los dos lados, φ = 30.96°, c = 0,
  kn = 100 000 y ks = 10 000 kPa/m (los de la referencia al importar, declarados).
- Lados con rodillos, base fija; sin agua.

## Valor esperado y de dónde sale

El factor de Spencer de OGR Slip2D con el mismo refuerzo, medido con su archivo en la T18. Como
contexto: la referencia dio 1.15 por SSR, y los círculos A y B, 1.23 y 1.22 (Slide2) y 1.25 y 1.19
(Borges y Cardoso). SLP-88, el mismo problema, da otros (contradicción anotada en la spec).

## Tolerancias

Ninguna (comparación): se anota la diferencia y su porqué.

## Malla y resultado

Por fijar en la T18.
