# 086 — La conductividad de Côté y Konrad, helada y sin helar

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-11` |
| Fuente científica | Côté y Konrad (2005), *Can. Geotech. J.* 42, 443–458: ecs. (13), (14), (18), (19), (22), (28) y (29), págs. 446–454 (hasta la v0.0.159, por Dai et al. 2019 y Boulanger-Martel et al. 2018) |
| Tipo de referencia | analítica (la ley en un punto: regla 8) |
| Tipo de análisis | deformación plana; térmico estacionario (spec 033); dos fases, a 20 °C y a −5 °C |
| Modelo | dos columnas de 0.1 × 1.1 m de once capas de 0.1 m, S_r = 0, 0.1, …, 1; Q4, la malla mapeada de 1 × 11 |

> **Escrito antes de medir el programa** (spec 033, T1b, 2026-12-16), y **rehecho con el original de
> Côté y Konrad (2005) el mismo día** (ampliación, D25, D28): helado, la porosidad n_f y la saturación
> S_rf del 9 % del agua que se hiela (ecs. 19 y 22), que la primera versión no llevaba. Lo esperado sale de
> `spec/completed/033-termico-cambio-de-fase/comprobaciones/conductividad_thm11.txt`, calculado con la
> forma escrita aparte. No se mueve por ninguna medida.

## Datos

La tabla 11.1 de la ficha: **arena de Fairbanks**, n = 0.29, k_s = 5.3 W/(m·°C), κ = 4.6 sin helar y
1.7 helada; **arcilla de Healy**, n = 0.42, k_s = 2.8, κ = 1.9 y 0.85; χ = 0.75 W/(m·°C) y η = 1.2 en
las dos. k_w = 0.6 y k_i = 2.24 (D13). **La saturación se da por capa** (θ = n·S_r; spec 033, D10): la
ficha la hacía variar con las presiones del agua (eso es la 034). El agua no congelada de la arcilla, la
tabla 11.3 como fracción, **(−3 °C, 0.15/0.42) y (0 °C, 1)**; la de la arena no la da la ficha: **helada
sin agua no congelada** (la curva lineal de 0 a −1 °C con r = 0). La temperatura, impuesta arriba y abajo,
**20 °C en la fase 1 y −5 °C en la fase 2**: uniforme.

## Valor esperado y de dónde sale

La k de cada capa, en W/(m·°C), para S_r = 0, 0.1, …, 1 (`conductividad_thm11.txt`):

- arena sin helar: 0.33656 … 2.81773; helada: 0.33656 … 4.06493 (sin el 9 %, 4.12865);
- arcilla sin helar: 0.23500 … 1.46614; helada: 0.23500 … 2.08597 (sin el 9 %, 2.09238).

## Tolerancia y por qué

**10⁻¹⁰ relativa**: la temperatura es uniforme y la ley se evalúa en cada punto con ella; es la ley en
un punto, al redondeo.

## Lo que se espera encontrar

La misma ley que la forma escrita. Los ensayos de Kersten (1949), con los que la ficha compara, no se
tienen (la §13 del `00_LEEME.md` de la bibliografía dice dónde está).

## Seguimiento

- [x] Medido (spec 033, T13, 2026-12-16, v0.0.159): **cumple**. Los modelos, en `modelo_arena.ogrfem2d`
  y `modelo_arcilla.ogrfem2d` (11 Q4, una capa cada uno). La k de cada capa frente a la forma escrita:
  5·10⁻¹³ (arena) y 1.4·10⁻¹² (arcilla), relativa, sin helar y helada. Lo mide
  `tests/test_cases_084_086_v0159.py`.
- [x] **Medido de nuevo** (spec 033, ampliación, 2026-12-16, v0.0.160), con lo esperado de la forma
  completa de Côté y Konrad (2005) (D25): **cumple**, a 4.5·10⁻¹³ (arena) y 1.4·10⁻¹² (arcilla). El 9 %
  cambia la k helada: en la arena saturada, de 4.129 a 4.065 W/(m·°C).
