# 020 — ACADS 1(a) por reducción de resistencia

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-01` (y `VER-SLP-69`); el caso 001 de OGR Slip2D |
| Fuente científica | Giam, S. K. y Donald, I. B. (1989), *Example problems for testing soil slope stability programs*, Civil Engineering Research Report 8/1989, Monash University, problema 1(a) |
| Tipo de referencia | **comparación** (equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo.ogrfem2d` (spec 009, T14 y T22) |

> **Estado (2026-12-06): medido y en el banco** (spec 009, T22; `CHANGELOG_v0.0.30.md`), con
> la familia A, H/20 (11 223 T6). Se escribió antes de medir, con la malla a `null` (T0b); lo medido, en
> `esperado.json`.

## Por qué es una comparación

La referencia es de equilibrio límite: el factor del árbitro (1.00) y la media de 33 programas
(0.991). No es una solución del problema plástico, y el SSR y el equilibrio límite no tienen por qué
coincidir. Es el caso del plan de desarrollo, y el de OGR Slip2D, que da en el mismo modelo una
comparación independiente.

## Geometría y material

La del enunciado (texto, no figura), la del `modelo.ogr` del caso 001 de OGR Slip2D:

```
(20, 20) → (70, 20) → (70, 35) → (50, 35) → (30, 25) → (20, 25)
```

Talud de 10 m, 1:2 (β = 26.57°), del pie (30, 25) a la coronación (50, 35); el firme a la cota 20,
5 m bajo el pie. c = 3 kPa, φ = 19.6°, γ = 20 kN/m³, sin agua. El enunciado no da E, ν ni ψ (es un
problema de equilibrio límite): E = 10⁵ kPa y ν = 0.3, los nominales de Griffiths y Lane (pág. 390), y
**asociado** (D7). Los contornos tampoco: los de Griffiths y Lane (los lados restringidos en x, la
base fija). El peso, desde cero en la fase del SSR (D13).

## El SSR y el cálculo

Como el caso 018: búsqueda con tolerancia 0.002 y los ajustes del cálculo de defecto del modelo.

## Valor esperado y tolerancia

**0.991**, la media de los 33 programas, la que usa OGR Slip2D en su caso 001 (no consagra a ningún
programa). El mayor F que converge y el menor que no, los dos, dentro del **5 %**: el 2 % de OGR
Slip2D en su caso 001 (el árbitro y la media difieren un 0.9 %) más el 3 % de diferencia de método y
de malla que admiten los casos 018 y 019. La búsqueda para por `found`.

**OGR Slip2D en la misma geometría** (Bishop simplificado y Spencer, con la búsqueda de su caso 001),
con la versión que lo da: se anota la diferencia, sin criterio.

## La malla, y sus estudios

Las dos familias uniformes del caso 018 (A: h = 2, 1 y 0.5 m; B: 1.4 y 0.7 m) con su criterio, y la
sensibilidad, sin criterio. Con c = 3 kPa el mecanismo es somero: puede hacer falta la malla más fina
cerca de la cara.

## Dónde se correrá

En el banco.
