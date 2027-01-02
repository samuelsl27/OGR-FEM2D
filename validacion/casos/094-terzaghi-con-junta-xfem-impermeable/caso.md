# 094 — Consolidación de una columna partida por una junta XFEM impermeable: Terzaghi en dos capas

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-01` (en `../Referencias/Ejemplos/Casos_por_problema/`), con una junta que la ficha no tiene |
| Caso de la spec 019 | `048-consolidacion-terzaghi`: la misma columna sin junta |
| Fuente científica | Terzaghi (1923), la serie del 048 (`spec/completed/019-no-drenado-y-consolidacion/comprobaciones/terzaghi.py`) en cada capa; la junta impermeable con la media del exceso de sus dos caras, de Borst (2017), ec. (31) y pág. 13: `tests/_two_layers_094.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; consolidación acoplada (spec 019); junta elástica **XFEM** (spec 036, D4, y v0.0.218) |

> **Escrito antes de medir el programa** (spec 036, T1b, 2026-12-16). **Vuelto a deducir el 2027-01-02**
> (v0.0.218, pendiente 042-01), otra vez antes de medir: hasta la v0.0.217 una junta elástica entre
> elementos acoplados trabajaba en tensiones totales, y el caso esperaba que se cerrase q/k_n en el
> instante. Con el terreno sin drenar eso no puede pasar: el agua toma toda la carga, la junta no recibe
> tensión efectiva y no tiene con qué cerrarse. Las tolerancias, la malla y los pasos no cambian.

## Qué comprueba

La junta XFEM en una fase acoplada (spec 036, D4): la presión del exceso en las esquinas de cada parte,
con sus copias, la hace impermeable; la columna drenada arriba y abajo se consolida como **dos capas**,
cada una drenada por su cara exterior. La junta lleva la media p_m del exceso de sus dos caras: trabaja con
la tensión efectiva q − p_m, no se cierra en el instante y llega a q/k_n al acabar la consolidación. El agua
que pierde al cerrarse entra en el terreno, la mitad a cada lado, y eso liga un poco las dos capas.

## Geometría, material, condiciones y fases

La columna del 048: 10 × 1 m, E = 200 kPa, ν = 0.3, k = 0.01 m/s, γ_w = 9.81, agua incompresible, sin
peso; rodillos en los lados, la base fija; **drenada arriba y abajo** (presión nula); q = 1 kPa
arriba, instantánea (la fase 1 no drenada). **Una junta XFEM horizontal en y = 3.1 m**, de lado a
lado, elástica, k_n = k_s = 1000 kPa/m: capa de abajo L = 3.1 m, de arriba L = 6.9 m. Fases de
consolidación hasta **T_v de la capa de arriba = 0.05, 0.2 y 0.5** (t = 8.6739, 34.6954 y 86.7386 s).

## Valor esperado y de dónde sale

En cada capa, c_v p'' = ∂p/∂t, con p = 0 en la cara drenada y p = q al empezar. En la junta (z, desde ella
hacia fuera), −(k/γ_w) p_i'(0) = −(∂p_m/∂t)/(2 k_n), con p_m = (p_1(0) + p_2(0))/2. Se resuelve en Laplace
y se invierte (Talbot; Abate y Valko 2004): `tests/_two_layers_094.py`. El mismo archivo lo resuelve sin
transformada, por volúmenes finitos y Crank-Nicolson: coinciden a 10⁻⁶ de q y a 10⁻⁷ m en las tres
fases. Con k_n infinita salen las dos series independientes de Terzaghi de antes.

El asiento de la cabeza, s = (q − p_m)/k_n + Σ ∫(q − p_i) dz/E_oed: 0.0129152, 0.0238044 y 0.0316077 m. En
el instante, p = q en toda la columna y **s = 0**. En la cara de arriba de la junta, en la primera fase, p
pasa de q (1.0136 q): es el agua que expulsa la junta al cerrarse por el drenaje de la capa de abajo.

## Tolerancias, escritas antes de medir

**Las del 048**: **1 % de q** en p a lo largo del eje (las dos capas) en cada fase, y **0.01** en U =
s/s∞ (s∞ = q H/E_oed + q/k_n = 0.038143 m). El asiento del instante, a 10⁻⁶ m. Las dos hipótesis se distinguen
con esas tolerancias: entre ellas hay 0.023 q en p en la junta en la segunda fase, y 0.026 en U en la primera.

## Malla y paso

Mallador general, **T6 uniforme h = 0.25 m**, sin seguir la junta (XFEM); **100 pasos por fase**,
θ = 1. Las fases más tempranas del 048 (T_v ≤ 10⁻²), que pedían la malla graduada, no se miden aquí: la
primera es T_v = 0.05 en la capa de arriba (0.25 en la de abajo).

## Seguimiento

- [x] Medido con la solución anterior (spec 036, T13, 2026-12-16, v0.0.172): **cumplía**. 1793 nudos, 12 elementos cortados. El
  instante: p = q a 10⁻¹⁰ y el cierre q/k_n a 1.7·10⁻¹² m. p/q a lo largo del eje (fuera de la banda de
  los cortados) a **0.14, 0.19 y 0.13 %** de q en T_v = 0.05, 0.2 y 0.5; U a **3.8·10⁻⁴, 6.5·10⁻⁴ y
  5.9·10⁻⁴**.
- [x] Medido con la solución de hoy (2027-01-02, v0.0.218): **cumple**, con la junta XFEM y con la conforme. El
  instante: p = q a 5·10⁻¹¹ y el asiento, a 2·10⁻¹⁵ m de cero. p/q a **0.14, 0.19 y 0.13 %** de q y U a
  **3.7·10⁻⁴, 6.4·10⁻⁴ y 6.0·10⁻⁴**; con 200 pasos por fase, 0.08, 0.09 y 0.06 %. Lo mide
  `tests/test_cases_092_094_v0172.py`.
