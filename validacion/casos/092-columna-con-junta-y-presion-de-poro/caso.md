# 092 — Columna de roca con una junta y presión de poro: el plano de debilidad en efectivas

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-27` (en `../Referencias/Ejemplos/Casos_por_problema/`), con agua que la ficha no tiene |
| Casos de las specs 015 y 031 | `031-columna-con-junta-plano-de-debilidad` y `082-columna-con-junta-xfem`: el mismo modelo sin agua |
| Fuente científica | Jaeger (1960), en Jaeger, Cook y Zimmerman (2007), §3.5, ec. (3.28), con la tensión efectiva; la junta en efectivas con la presión del terreno, de Borst (2017), §3.1, ec. (48): `spec/completed/036-xfem-agua-y-dinamico/comprobaciones/plano_debilidad_con_agua.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca elástica; junta Mohr-Coulomb **conforme y XFEM**; presión de poro constante |

> **Escrito antes de medir el programa** (spec 036, T1b, 2026-12-16).

## Qué comprueba

La presión del agua dentro de la junta (spec 036, D2): con una presión constante p en la roca, la junta
desliza cuando su tracción efectiva llega a su resistencia, τ = S₀ + μ(σ_n − p), y la meseta de la
reacción total de la cabeza es la de la (3.28) con σ₃ − p. Si la junta no llevase la presión del agua
(o la llevase sin las tensiones efectivas), la meseta sería la del 031.

## Geometría, materiales, contorno y fases

Los de STR-27 en el 031: columna de 5 × 10 m, roca elástica E = 100 GPa, ν = 0.3; junta k_n = k_s =
100 GPa/m, φ = 30°, ψ = 0, sin tracción, con la cohesión de cada variante, recta por el centro de lado a
lado con su buzamiento; σ₃ en los dos lados y en el campo inicial (total); la base con v = 0 y un punto
fijo; la cabeza desplazada hacia abajo en seis fases hasta tres veces el acortamiento de la rotura
estimada. **La roca con una presión de poro constante p = σ₃/2** (el método «constante» de la 010) en
todas las fases. Cada variante, con la junta **conforme** (la malla la sigue) y **XFEM** (la corta).

## Valor esperado y de dónde sale

σ₁ total de la meseta, `plano_debilidad_con_agua.py` (que comprueba además que con p = 0 da los del
031):

| Variante | σ₃ (MPa) | p (MPa) | β | σ₁ (MPa) | sin agua (031) |
|---|---|---|---|---|---|
| str27_35_45 | 35 | 17.5 | 45° | 135.5023 | 183.3132 |
| str27_35_60 | 35 | 17.5 | 60° | 108.5728 | 143.5728 |
| str27_70_45 | 70 | 35 | 45° | 166.9226 | 262.5444 |
| str27_70_60 | 70 | 35 | 60° | 140.9523 | 210.9523 |

## Tolerancias, escritas antes de medir

**0.5 %**, la del 031 y el 082 en las variantes en que rige la junta: la carga de colapso por la junta
no depende del reparto de tracciones, y la presión constante no cambia eso.

## Malla

La del 031 y el 082: mallador general, T6, h = 0.5 m (la conforme, siguiendo la junta; la XFEM, sin
seguirla).

## Seguimiento

- [x] Medido (spec 036, T11, 2026-12-16, v0.0.172): **cumple**. La meseta de σ₁ en las dos últimas fases,
  frente a la (3.28) con σ₃ − p: **conforme, a 10⁻¹³** en las cuatro variantes; **XFEM, a 2·10⁻⁹ como
  mucho** (str27_35_45: 1.9·10⁻⁹; 35_60: 1.2·10⁻⁹; 70_45: 6.9·10⁻¹⁰; 70_60: 3.6·10⁻¹⁰), lejos del 0.5 %.
  Lo mide `tests/test_cases_092_094_v0172.py`, que comprueba también que no es la de sin agua (a más del
  10 %).
