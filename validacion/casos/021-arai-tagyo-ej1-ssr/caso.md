# 021 — Arai y Tagyo (1985), ejemplo 1, por reducción de resistencia

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-10` (y `VER-SLP-78`); el caso 004 de OGR Slip2D |
| Fuente científica | Arai, K. y Tagyo, K. (1985), «Determination of noncircular slip surface giving the minimum factor of safety in slope stability analysis», *Soils and Foundations* 25(1), 43–51, ejemplo 1 |
| Tipo de referencia | **comparación** (equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo.ogrfem2d` (spec 009, T14 y T22) |

> **Estado (2026-12-06): medido y en el banco** (spec 009, T22; `CHANGELOG_v0.0.30.md`), con
> la familia A, h = 1 m (8417 T6). Se escribió antes de medir, con la malla a `null` (T0b); lo medido, en
> `esperado.json`.

## Por qué este caso

Sustituye a `VER-SLP-12`, el mismo talud con nivel freático (Arai y Tagyo, ejemplo 3), que necesita
el agua de la spec 010 y pasa a ella. Es una comparación, como el caso 020: la referencia es Bishop
simplificado.

## Geometría y material

La del `modelo.ogr` del caso 004 de OGR Slip2D:

```
(0, 0) → (66, 0) → (66, 35) → (48, 35) → (18, 15) → (0, 15)
```

Talud de 20 m, 1:1.5 (β = 33.69°), del pie (18, 15) a la coronación (48, 35), sobre 15 m de suelo.
c = 41.65 kPa, φ = 15°, γ = 18.82 kN/m³, sin agua. E = 10⁵ kPa y ν = 0.3 (los nominales de Griffiths y
Lane), **asociado** (D7); los contornos de Griffiths y Lane; el peso, desde cero en la fase del SSR
(D13).

## El SSR y el cálculo

Como el caso 018.

## Valor esperado y tolerancia

**1.451**, el publicado, el que usa OGR Slip2D en su caso 004. El mayor F que converge y el menor que
no, los dos, dentro del **6.5 %**: el 3.5 % de OGR Slip2D en su caso 004 (el valor de 1985 y los
reanálisis modernos difieren un 2.6–2.9 %) más el 3 % de los casos 018 y 019. La búsqueda para por
`found`.

**OGR Slip2D en la misma geometría**, con la búsqueda de su caso 004: se anota, sin criterio.

## La malla, y sus estudios

Uniforme, con H = 20 m: **A**, h = 4, 2 y 1 m (H/5, H/10, H/20); **B**, h = 2.8 y 1.4 m. El criterio
y la sensibilidad, los del caso 018.

## Dónde se correrá

En el banco.
