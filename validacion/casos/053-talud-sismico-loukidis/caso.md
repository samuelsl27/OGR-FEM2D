# 053 — Talud con sismo pseudoestático (Loukidis et al. 2003, ej. 1)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-101` (y `VER-SLP-68`, casos 1 y 2) |
| Fuente científica | Loukidis, D., Bandini, P. y Salgado, R. (2003), «Stability of seismically loaded slopes using limit analysis», *Géotechnique* 53(5), 463–479 (no está en la biblioteca: los valores, de las fichas) |
| Tipo de referencia | publicada (análisis límite: cotas superior e inferior; y equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; el peso y el sismo desde cero en una fase; SSR en esa fase |

## Qué comprueba

El sismo pseudoestático (D5–D7): la fuerza de masa γ (kh, kv − 1) del terreno, en el SSR. kc es el
coeficiente que deja el talud en el límite: con kh = kc, F = 1.

## Geometría, material, condiciones

- (−50, 0) → (0, 0) → (75, 25) → (150, 25) → (150, −25) → (−50, −25): H = 25 m, 3:1, el talud mira a
  −x. Los lados, restringidos en x; la base, fija.
- c′ = 25 kPa, φ′ = 30°, γ = 20 kN/m³; **asociado** (ψ = 30°: las cotas del análisis límite lo
  suponen); E = 10⁵ kPa y ν = 0.3, los nominales de Griffiths y Lane.
- kh **hacia fuera del talud**, −x (SLP-68); kv = 0.
- Variante **a**: seco, kh = −0.432. Variante **b**: ru = 0.5 (spec 010), kh = −0.132.

## Valor esperado y de dónde sale

**F = 1.000** en las dos (kc de Loukidis et al. 2003, Spencer con espiral logarítmica, que la ficha
SLP-101 da como el kc de F = 1). Las cotas del análisis límite (SLP-68): kc entre **0.423 y 0.454**
(a) y entre **0.126 y 0.145** (b).

## Tolerancias, escritas antes de medir

- El intervalo final del SSR dentro del **3 %** de 1.000 (la de los casos publicados 018, 019 y 022).
- Sin criterio, anotado: si el kc del programa cae dentro de las cotas (con F en kh = 0.423 y 0.454
  en la variante a).

## Malla

Por su estudio (parte D), las dos familias uniformes del caso 018.

## Resultado

**Medido (2026-12-11, T11)**: H/10 (6503 T6): seco [1.0039, 1.0059], ru [1.0039, 1.0059]; con H/20 (seco) [0.998, 1.000]. En el banco.
