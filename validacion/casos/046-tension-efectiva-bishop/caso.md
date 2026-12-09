# 046 — Tensión efectiva no saturada de Bishop

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-09` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Bishop (1959), σ′ = σ − χu, con la retención de van Genuchten (1980) y el χ de Bishop (1959), Bolzon et al. (1996), Gudehus (1995) y Khalili et al. (2004); `spec/features/018-flujo-no-saturado-y-transitorio/comprobaciones/bishop.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo estacionario (hidrostático); elástico; el peso desde cero; cinco variantes |

## Qué comprueba

La tensión efectiva no saturada (spec 018, D8, D9): la presión que recibe el motor es χ·p sobre el
nivel freático, con cada χ, y la columna se equilibra con ella.

## Geometría, material, condiciones y fase

- Columna de 1 m de ancho y 2 m de alto (y de −1 a 1), el nivel freático en y = 0.
- Elástico, E = 1e4 kPa, ν = 0.2; γ = 20 kN/m³ (la ficha no lo da); el peso desde cero; los lados
  en rodillos y la base fija.
- El flujo: altura total 0 en la base, el resto impermeable (p = −γw y, γw = 9.81).
- Retención: α = 2.24 1/m, n = 2.286, θs = 0.36, θr = 0; Khalili, se = 5 kPa.
- Variantes: sin χ (la succión se corta), Bishop, Bolzon, Gudehus y Khalili.

## Valor esperado y de dónde sale

σ′v = γ(1 − y) − χ p: en la cara superior 0, 3.202, 3.202, 5.358 y 6.771 kPa; 20 kPa en el nivel
freático y 30.19 en la base en todas. Sin χ es el de este programa (la succión cortada, spec 017,
D6), no el «None» de la referencia (que cuenta la succión entera). Con θr = 0, Bishop y Bolzon
coinciden.

## Tolerancias, escritas antes de medir

- **1 %** del mayor σ′v (30.19 kPa) en σ′v a lo largo del eje, en cada variante.

## Malla y resultado

Por fijar (T13).
