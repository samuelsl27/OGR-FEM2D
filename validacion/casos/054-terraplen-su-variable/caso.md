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

## Segunda vuelta (2026-12-11)

- **Lo numérico**: el terraplén de c = 0 tiene el fallo conocido del motor con c = 0 en una superficie libre (spec 016):
  sin rigidez en el vértice del cono, pruebas por debajo del colapso fallan (tangente singular, búsqueda lineal
  agotada) y la búsqueda del factor leía colapsos falsos (1.014 en c y d; 0.19 con H/20). Con **c = 0.1 kPa** (2 psf)
  ninguna prueba falla, vuelve la búsqueda lineal y la malla converge (H/10 y H/20 a 0.25 %).
- **El equilibrio límite del mismo modelo** (OGR Slip2D, Spencer) da 0.755, 0.903, 1.033 y 1.134: reproduce a Duncan y
  Wright. La referencia está bien.
- **Medido**: 0.789, 0.934, 1.059, 1.152 (+5.2, +3.7, +2.8, +2.0 %); con H/20, a 0.787. El SSR queda un 4–5 % por encima
  del equilibrio límite con el foso de cu constante (el programa de referencia de la ficha, +4 %): a, en el borde
  del 5 %. Diferencia de método, no de aplicación. El análisis, en `Referencias/Analisis_spec020/054_terraplen_su_variable.md`.

**Aceptado por la propietaria el 2026-12-12**: la variante a pasa hasta su error aceptado (5.5 %, el campo «aceptado» de la variante); la tolerancia del caso sigue en el 5 % y el banco lo dice con el resultado.

## Con la cohesión de la ficha (2026-12-29, spec 038, D8)

El vértice del cono tiene rigidez para iterar desde la v0.0.184, y el terraplén vuelve a **c = 0**. Con H/10 y la
búsqueda lineal: 0.789, 0.934, 1.057 y 1.139 (**+5.2, +3.7, +2.6 y +0.8 %** en el F del límite inferior), sin
colapsos falsos: las cuatro búsquedas acotan F entre una prueba que converge y otra que no, a 0.002. La a da el
mismo intervalo que con c = 0.1 kPa y sigue pasando por su error aceptado. La d baja de 1.152 a 1.139 al quitar los
0.1 kPa. Con H/20, la a da 0.781 (+4.2 %), un 1 % por debajo de H/10; sin la rigidez del vértice daba 0.19.
