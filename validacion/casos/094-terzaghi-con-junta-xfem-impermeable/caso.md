# 094 — Consolidación de una columna partida por una junta XFEM impermeable: Terzaghi en dos capas

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-01` (en `../Referencias/Ejemplos/Casos_por_problema/`), con una junta que la ficha no tiene |
| Caso de la spec 019 | `048-consolidacion-terzaghi`: la misma columna sin junta |
| Fuente científica | Terzaghi (1923), la serie del 048 (`spec/completed/019-no-drenado-y-consolidacion/comprobaciones/terzaghi.py`) en cada capa; la junta impermeable en una fase acoplada sin el exceso, de Borst (2017), §3.2, ec. (70): `spec/completed/036-xfem-agua-y-dinamico/comprobaciones/terzaghi_dos_capas.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; consolidación acoplada (spec 019); junta elástica **XFEM** (spec 036, D4) |

> **Escrito antes de medir el programa** (spec 036, T1b, 2026-12-16).

## Qué comprueba

La junta XFEM en una fase acoplada (spec 036, D4): la presión del exceso en las esquinas de cada parte,
con sus copias, la hace impermeable; la columna drenada arriba y abajo se consolida como **dos capas
independientes**, cada una drenada por su cara exterior; la junta no lleva el exceso y se cierra q/k_n
en el instante.

## Geometría, material, condiciones y fases

La columna del 048: 10 × 1 m, E = 200 kPa, ν = 0.3, k = 0.01 m/s, γ_w = 9.81, agua incompresible, sin
peso; rodillos en los lados, la base fija; **drenada arriba y abajo** (presión nula); q = 1 kPa
arriba, instantánea (la fase 1 no drenada). **Una junta XFEM horizontal en y = 3.1 m**, de lado a
lado, elástica, k_n = k_s = 1000 kPa/m: capa de abajo L = 3.1 m, de arriba L = 6.9 m. Fases de
consolidación hasta **T_v de la capa de arriba = 0.05, 0.2 y 0.5** (t = 8.6739, 34.6954 y 86.7386 s).

## Valor esperado y de dónde sale

`terzaghi_dos_capas.py`: p/q en cada capa con su serie (drenada por fuera, impermeable en la junta);
el asiento de la cabeza s = q/k_n + Σ (q L_i/E_oed) U_i; en el instante, p = q en toda la columna y s
= q/k_n = 0.001 m.

## Tolerancias, escritas antes de medir

**Las del 048**: **1 % de q** en p a lo largo del eje (las dos capas) en cada fase, y **0.01** en U =
(s − q/k_n)/s∞ (s∞ = q H/E_oed = 0.037143 m) frente a Σ (L_i/H) U_i. El cierre del instante, a 10⁻⁶ m.

## Malla y paso

Mallador general, **T6 uniforme h = 0.25 m**, sin seguir la junta (XFEM); **100 pasos por fase**,
θ = 1. Las fases más tempranas del 048 (T_v ≤ 10⁻²), que pedían la malla graduada, no se miden aquí: la
primera es T_v = 0.05 en la capa de arriba (0.25 en la de abajo).

## Seguimiento

- [x] Medido (spec 036, T13, 2026-12-16, v0.0.172): **cumple**. 1793 nudos, 12 elementos cortados. El
  instante: p = q a 10⁻¹⁰ y el cierre q/k_n a 1.7·10⁻¹² m. p/q a lo largo del eje (fuera de la banda de
  los cortados) a **0.14, 0.19 y 0.13 %** de q en T_v = 0.05, 0.2 y 0.5; U a **3.8·10⁻⁴, 6.5·10⁻⁴ y
  5.9·10⁻⁴**. Lo mide `tests/test_cases_092_094_v0172.py`.
