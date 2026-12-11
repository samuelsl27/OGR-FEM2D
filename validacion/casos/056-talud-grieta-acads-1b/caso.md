# 056 — ACADS 1(b): talud con una franja de grietas llenas de agua

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-70` |
| Fuente científica | Giam, S. K. y Donald, I. B. (1989), *Example problems for testing soil slope stability programs*, Monash University, problema 1(b); la profundidad de la grieta z = 2c′/(γ√Ka), Craig (1997), según la ficha |
| Tipo de referencia | **comparación** (equilibrio límite, el árbitro de un ejercicio de programas), como el caso 020 |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; la franja con σt = 0 y el agua de la grieta (spec 020, D2, D3); SSR |

## Qué comprueba

La grieta de tracción (D2, D3): la franja sin tracción por encima del contorno `tension_crack` y el
agua de la grieta como presión intersticial hidrostática.

## Geometría, material, condiciones

- (20, 20) → (70, 20) → (70, 35) → (50, 35) → (30, 25) → (20, 25), el talud del caso 020.
- La grieta: (20, 21) → (30, 21) → (50, 31) → (70, 31), 4 m bajo toda la superficie (la ficha; z de
  Craig con Ka = 0.704: 3.81 m, redondeada a 4).
- c′ = 32 kPa, φ′ = 10°, γ = 20 kN/m³, asociado; E = 10⁵ kPa, ν = 0.3. **Llena de agua** (el
  enunciado), γw = 9.81.
- Lados restringidos en x, base fija; el peso desde cero en la fase del SSR.

## Valor esperado y de dónde sale

**1.65**, el factor del árbitro (Giam y Donald 1989).

## Tolerancias, escritas antes de medir

**5 %**, la del caso 020 (comparación). Sin criterio, anotado: la misma franja seca, y sin franja.

## Malla

Por su estudio (parte D).

## Enmienda del 2026-12-11 (segunda vuelta de D18)

El árbitro (1.65) no es el valor de la grieta llena: el equilibrio límite del mismo modelo da 1.584 (OGR Slip2D, Spencer circular), 1.567 (no circular) y 1.592 (el programa comercial de la ficha), y con la grieta seca 1.650–1.669. La comparación pasa a **1.584**, con el mismo 5 %. El análisis, en `Referencias/Analisis_spec020/056_grieta_acads_1b.md`.

## Resultado

**Medido (2026-12-11, T13)**: h = 0.5 m (11285 T6): llena 1.5625 (**−5.3 %**, fuera de la comparación); seca 1.645; sin franja 1.674. En el banco; el «hallazgo», para la propietaria.

Con la referencia enmendada: **−1.36 % y −1.24 %**, dentro del 5 %.
