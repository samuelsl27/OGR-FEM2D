# 037 — Terraplén reforzado con un geosintético sobre arcilla blanda: los círculos A y B

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-24` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Los círculos A y B del caso 1, de Slide2 y de Borges y Cardoso (2002, sin conseguir), publicados en el manual; OGR Slip2D con el mismo modelo |
| Tipo de referencia | comparación |
| Tipo de análisis | equilibrio límite en dos círculos dados, con el geosintético; el SSR, un hallazgo sin medir |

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

**Decisión de la propietaria (2026-12-08)**: el caso compara los círculos A (centro (−4.8, 8),
R = 21.83) y B (centro (−3.8, 15), R = 31.47) de la ficha, y el SSR queda como hallazgo, sin medir.

| Círculo | OGR Slip2D, Spencer | Bishop | Sin el geosintético (Spencer) | Slide2 | Borges y Cardoso |
|---|---|---|---|---|---|
| A | 1.231 | 1.233 | 1.176 | 1.23 | 1.25 |
| B | 1.222 | 1.223 | 1.167 | 1.22 | 1.19 |

OGR Slip2D con `slip2d_caso1.ogr` (esta carpeta). Frente a Slide2, a redondeo de su segunda cifra;
el geosintético sube el factor 0.055, así que la comparación mira también el refuerzo. La búsqueda
da 0.875 en la cara del relleno superior, que el refuerzo no cruza. El test comprueba que el archivo
de OGR Slip2D es el modelo de este caso (`tests/test_cases_034_037_v0062.py`).

## Tolerancias

Ninguna (comparación): se anota la diferencia y su porqué.

## Hallazgo: el SSR

1. La cara del relleno superior (c′ = 0, φ′ = 35°) está a 39°: tan 35°/tan 39° = 0.86, y 0.875 en
   OGR Slip2D. El 1.15 de la referencia es un mecanismo profundo; la ficha no dice cómo evita la cara.
2. En elementos finitos, la fase del peso con F = 1 no converge, y no por la cara: con c′ = 0 tampoco
   converge con φ′ = 45° en los rellenos, y con c′ = 1 kPa sí con los de la ficha (malla uniforme de
   2 m). La causa, el relleno sin cohesión en la superficie libre, sin rigidez en el vértice del cono.
3. Con el geosintético, la tangente es singular con sus juntas de c = 0 sin tracción; con juntas
   elásticas, o con c = 10 kPa, converge.

Para una spec posterior (regla 6: no se corrige aquí).
