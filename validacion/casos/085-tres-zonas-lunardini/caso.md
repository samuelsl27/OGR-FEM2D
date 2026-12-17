# 085 — La congelación con agua no congelada en tres zonas (Lunardini)

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso sale de la fuente) |
| Fuente científica | Tubini, Gruber y Rigon (2021), *The Cryosphere* 15, ap. F, ecs. (F1)–(F8) y tabla F1, págs. 2558–2559, tras McKenzie, Voss y Siegel (2007); deducida de nuevo de sus condiciones en `spec/completed/033-termico-cambio-de-fase/plan.md` (F3 y F8 tienen erratas) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; térmico transitorio con cambio de fase (spec 033); una fase de 24 h, tres variantes |
| Modelo | barra de 0.1 × 2 m; Q4, la malla mapeada de 1 × 200 (Δx = 0.01 m, el de Tubini) |

> **Escrito antes de medir el programa** (spec 033, T1b, 2026-12-16). Las tolerancias salen de
> `spec/completed/033-termico-cambio-de-fase/comprobaciones/cambio_de_fase.txt`. No se mueven por ninguna
> medida.

## Datos

La tabla F1 de Tubini: **ρc = 690 030 J/(m³·°C)** en las tres zonas, **λ₁ = 3.462696** (helada),
**λ₂ = 2.939946** (parcialmente helada) y **λ₃ = 2.417196 W/(m·°C)** (sin helar), como una tabla k(T) de
la 029 con saltos de 10⁻⁹ °C en la sólidus y en la líquidus; **γ_d = 1680 kg/m³, ξ₀ = 0.2, ξ_f = 0.0782**:
θ = γ_d ξ₀/ρ_w = **0.336**, la curva **lineal** de T_f = 0 °C a la sólidus T_m con la fracción residual
**r = ξ_f/ξ₀ = 0.391**; **L = 334 560 J/kg** (el de la tabla). La porosidad, 0.4 (no pesa: ni ley ni
capacidad por componentes). **+4 °C** al principio y en el extremo lejano, **−6 °C** en x = 0; los lados,
adiabáticos. Tres variantes, **T_m = −0.1, −1 y −4 °C**. 24 pasos de una hora, θ = 1, capacidad
concentrada, tolerancia 10⁻⁷ °C.

## Valor esperado y de dónde sale

ψ y γ de las condiciones de continuidad (iguales a los de la tabla F1 en todas sus cifras), y los
frentes a las 24 h: X₁ el de la sólidus, X el de la líquidus (0 °C):

| T_m | ψ | γ | X₁ (m) | X (m) |
|---|---|---|---|---|
| −0.1 | 0.1588 | 5.6162 | 0.20906 | 0.21625 |
| −1 | 0.1374 | 2.0600 | 0.18093 | 0.24971 |
| −4 | 0.0617 | 1.3973 | 0.08129 | 0.33380 |

## Tolerancia y por qué

En los nudos de los 0.5 m más fríos y en el cruce de 0 °C, con margen sobre el prototipo (que da 0.0214,
0.0833 y 0.0501 °C y 3.98, 1.52 y 0.42 mm): **T_m = −0.1: 0.035 °C y 6 mm; −1: 0.13 °C y 2.5 mm; −4:
0.08 °C y 0.7 mm**. El programa es el prototipo: su error, a ±10 % del de él.

## Lo que se espera encontrar

Que el programa cierre la solución de tres zonas con pasos de una hora, como el esquema de Tubini (su
tabla 4: 0.47 a 0.62 mm en el frente con los mismos Δx y Δt). Con T_m = −0.1 la zona intermedia (7 mm)
es más fina que un elemento, y el error del frente es mayor.

## Seguimiento

- [x] Medido (spec 033, T13, 2026-12-16, v0.0.159): **cumple** las tres. Los modelos, en
  `modelo_01.ogrfem2d`, `modelo_1.ogrfem2d` y `modelo_4.ogrfem2d` (200 Q4). |T − Lunardini| en los 0.5 m
  fríos: **0.0214, 0.0833 y 0.0501 °C** (el prototipo, las mismas cifras); el frente de 0 °C a **3.98,
  1.52 y 0.42 mm** de X. ψ y γ, los de la tabla F1. Lo mide `tests/test_cases_084_086_v0159.py`.
