# 055 — Talud con la curva potencial frente a Mohr-Coulomb (Baker 2003, ejemplos 1 y 3)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-34` y `VER-SLP-100` (ej. 3); `VER-SLP-31` y `VER-SLP-94` (ej. 1) |
| Fuente científica | Baker, R. (2003), sus ejemplos 1 y 3 (no está en la biblioteca: los valores, de las fichas); la ley, la envolvente de Mohr (Jaeger, Cook y Zimmerman 2007, §4.6), `comprobaciones/curva_potencial.py` |
| Tipo de referencia | publicada (equilibrio límite con la envolvente no lineal) |
| Tipo de análisis | deformación plana; la curva potencial (spec 020, D8–D11) y Mohr-Coulomb; SSR |

## Qué comprueba

La ley de la curva potencial en el SSR (a/F), y que su diferencia con Mohr-Coulomb es la de la
fuente: con la envolvente curva el factor sube en el ej. 3 y baja mucho en el ej. 1.

## Geometría, material, condiciones

- (0, 0) → (6.434, 6) → (20, 6) → (20, 0): H = 6 m, 43°. **La coronación en 6.434**, la de la Parte 1
  de la ficha (SLP-34); la Parte 4 rotula «(6, 6)», pero su figura la dibuja en 6.43 (medido sobre la
  página: el rótulo está redondeado). Lados restringidos en x, base fija; el peso desde cero.
- Ej. 3: la curva a = 3.39344, b = 0.6, d = 0.152 kPa (Baker A = 0.535, n = 0.6, T = 0.0015, Pa =
  101.325 kPa); Mohr-Coulomb c′ = 6 kPa, φ′ = 32°. Ej. 1: la curva a = 1.10721, b = 0.86, d = 0
  (A = 0.58, n = 0.86, T = 0); Mohr-Coulomb c′ = 11.64 kPa, φ′ = 24.7°. γ = 18 kN/m³ en todas.
- Asociados: la curva con **r = 1**, Mohr-Coulomb con ψ = φ (spec 009, D7). E = 10⁵ kPa, ν = 0.3.
- Variantes: **a**, ej. 3 curva; **b**, ej. 3 Mohr-Coulomb; **c**, ej. 1 curva; **d**, ej. 1
  Mohr-Coulomb.

## Valor esperado y de dónde sale

**a 1.48, b 1.35, c 0.97, d 1.50** (Baker 2003, por las fichas). Los cocientes curva / Mohr-Coulomb:
**1.096** (ej. 3) y **0.647** (ej. 1).

## Tolerancias, escritas antes de medir

- Cada F, **5 %** (SSR frente a equilibrio límite, como el 054).
- Cada cociente, **3 %**: el sesgo común del SSR frente al equilibrio límite se cancela en buena parte
  y queda la ley.

## Malla

Por su estudio (parte D). La curva se integra con la referencia en Python (D10): la malla, la menor
que cumpla.

## Resultado

**Medido (2026-12-11, T12)**: H/20 (5675 T6): 1.488, 1.383, 0.967 y 1.541 (+0.6, +2.4, −0.3, +2.7 %); los cocientes 1.076 (−1.8 %) y 0.627 (−3.0 %). En el banco (la curva, una hora por búsqueda).
