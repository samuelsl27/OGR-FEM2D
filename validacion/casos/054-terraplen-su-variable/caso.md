# 054 — Terraplén sobre arcilla con cu creciente en la profundidad (Duncan y Wright 2005)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-46` |
| Fuente científica | Duncan, J. M. y Wright, S. G. (2005), *Soil Strength and Slope Stability*, Wiley, fig. 15.9 (no está en la biblioteca: los valores, de la ficha) |
| Tipo de referencia | publicada (equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb (la arcilla, φ = 0 con c variable por punto); SSR |

## Qué comprueba

La resistencia variable por punto (D12, D13): cu = 300 + cz · z bajo la cima de la arcilla, en el
SSR (cada punto reducido).

## Geometría, material, condiciones

- En pies: (0, 0) → (0, 20) → (40, 20) → (90, 40) → (140, 40) → (140, 0); la arcilla de y = 0 a
  y = 20, el terraplén encima (de (40, 20) a (90, 40) y la coronación). Unidades coherentes en pies y
  libras (psf, pcf).
- Terraplén: c = 0, φ = 35°, γ = 125 pcf. Arcilla: φ = 0, cu = 300 + cz · z psf, **z bajo la cima de
  la arcilla (y = 20)** (la ficha lo presume; con la variación desde la cima del estrato, D13),
  γ = 100 pcf. Asociados; E = 2·10⁶ psf (≈ 10⁵ kPa) y ν = 0.3.
- Lados restringidos en x, base fija; el peso desde cero en la fase del SSR.
- Variantes **a, b, c, d**: cz = 0, 5, 10 y 15 psf/ft.

## Valor esperado y de dónde sale

**F = 0.75, 0.90, 1.03 y 1.13** (Duncan y Wright 2005, fig. 15.9).

## Tolerancias, escritas antes de medir

**5 %** en cada variante: el SSR y el equilibrio límite no son el mismo problema (la superficie no
se impone), y en los casos 020, 021 y 023 la diferencia llegó al 5–6.5 %. Además, F crece con cz
(una identidad del problema, sin tolerancia).

## Malla

Por su estudio (parte D).

## Resultado

**Medido (2026-12-11, T12)**: H/10 (5541 T6), sin búsqueda lineal: 0.789, 0.934, 1.057 y 1.145 (+5.2, +3.7, +2.6, +1.3 %): **cz = 0 fuera por 0.2 puntos**, y la búsqueda lineal y la malla fina dan colapsos falsos (el «hallazgo» de `esperado.json`). En el banco; para la propietaria.
