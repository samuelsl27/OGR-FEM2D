# 090 — La columna de dos capas con una junta que aísla

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: ningún caso del manual de la referencia pide la junta que aísla (spec 035, D26) |
| Fuente científica | Las resistencias en serie: Fourier en cada capa y el contacto q = h_j (T⁻ − T⁺), la convección de Zienkiewicz y Taylor (2000), ec. (7.7b), con la otra cara como medio |
| Tipo de referencia | analítica (deducida en `spec/completed/035-termico-contornos-especiales/plan.md`) |
| Tipo de análisis | deformación plana; calor estacionario y transitorio de 30 días (spec 029) con una junta (spec 015) que aísla (spec 035) |
| Modelo | columna de 1 × 3 m; T3, la malla mapeada de 1 × (20 + 10) |

> **Escrito antes de medir el programa en este caso** (spec 035, T1b, 2026-12-16). Las tolerancias salen
> de `spec/completed/035-termico-contornos-especiales/comprobaciones/` (`juntas_y_factor_n.txt` y
> `caso_090_transitorio.txt`) y de `plan.md`. No se mueven por ninguna medida.

## Datos

Dos capas: la inferior de 2 m con **k₁ = 2 W/(m·°C)** y la superior de 1 m con **k₂ = 0.5**, las dos con
**ρc = 2·10⁶ J/(m³·°C)**; entre ellas, en y = 2 m, una **junta horizontal abierta por sus dos extremos**
(si no, no parte ningún nudo de una malla de un elemento de ancho: regla de los extremos de la 015) con
**h_j = 1 W/(m²·°C)**; **0 °C en la base y 10 °C arriba**. Tres variantes en estacionario: la junta con
conductancia, la junta perfecta y la junta que no aísla; y un **transitorio** de 30 días desde 0 °C con
la conductancia, θ = 1, la capacidad concentrada, 300 pasos iguales.

## Valor esperado y de dónde sale

    q = (T₁ − T₀)/(L₁/k₁ + 1/h_j + L₂/k₂),   lineal en cada capa, el salto en la junta q/h_j

- **Con la conductancia**: q = 10/(1 + 1 + 2) = **2.5 W/m²**; la cara inferior a **2.5 °C** y la superior
  a **5.0 °C**.
- **Perfecta**: q = 0; **la capa inferior a 0 °C y la superior a 10 °C**.
- **Sin aislar**: q = 10/3 = **3.333 W/m²**; la junta a 3.333 °C, sin salto (los nudos de la 029).
- **El transitorio a 30 días**: la referencia de una dimensión convergida (`caso_090_transitorio.txt`:
  400 + 200 elementos, 6000 pasos de Crank-Nicolson): 0.32287, 0.68617, 1.12618, **1.67086 bajo la junta y
  4.08444 sobre ella**, 6.80768 °C a 0.5, 1, 1.5, 2, 2 y 2.5 m.

## Tolerancia y por qué

- **Estacionario: 10⁻⁹ °C en todos los nudos** y en el flujo: los elementos lineales reproducen exacto un
  campo lineal a trozos (el prototipo, 3.6·10⁻¹⁵).
- **Transitorio: 0.0256 °C** en los seis puntos: cinco veces el error del prototipo de una dimensión a la
  discretización del caso (5.1·10⁻³ °C; la malla de T3 mapeada no es una de una dimensión: la 034 midió
  tres veces el error del prototipo con ella).
- **El balance**: lo almacenado igual a lo que entra a 10⁻⁶ relativo.

## Lo que se espera encontrar

Que la junta no meta nada en el balance (sus columnas suman cero) y que sin aislamiento dé los mismos nudos
del calor que antes de la spec 035.

## Seguimiento

- [x] Medido (spec 035, T13, 2026-12-16, v0.0.169): **cumple**. Los modelos, en `modelo_*.ogrfem2d` (60
  T3). Estacionario: |T − exacta| = 2.5·10⁻¹⁴ °C con la conductancia (caras a 2.5000000000 y 5.0000000000
  °C), 3.0·10⁻¹⁴ con la junta perfecta (0 y 10 °C) y 3.4·10⁻¹⁴ sin aislar (3.3333333333 °C); el flujo de
  cada elemento, a 6·10⁻¹⁴ W/m²; el balance, al redondeo. Transitorio a 30 días: 0.322827, 0.686224,
  1.126976, 1.674388 | 4.101328, 6.811823 °C; el mayor error, **1.69·10⁻² °C en la cara superior** (3.6
  veces el del prototipo de una dimensión allí, 4.7·10⁻³: la malla de T3 mapeada, como en la 034), dentro
  de 0.0256. Lo mide `tests/test_cases_090_091_v0169.py`.
