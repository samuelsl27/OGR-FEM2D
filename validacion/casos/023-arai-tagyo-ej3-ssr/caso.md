# 023 — Arai y Tagyo (1985), ejemplo 3, con nivel freático, por reducción de resistencia

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-12`; el caso 005 de OGR Slip2D |
| Fuente científica | Arai, K. y Tagyo, K. (1985), «Determination of noncircular slip surface giving the minimum factor of safety in slope stability analysis», *Soils and Foundations* 25(1), 43–51, ejemplo 3 |
| Tipo de referencia | **comparación** (equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; tensiones efectivas con presión hidrostática bajo un nivel freático; el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo.ogrfem2d` (spec 010, T15) |

> **Estado (2026-12-06): medido y en el banco** (spec 010, T15). Se escribió antes de medir, con la
> malla a `null` (T0b); lo medido, abajo y en `esperado.json`.

## Por qué este caso

Es `VER-SLP-12`, el caso del plan, que la spec 009 pasó aquí (su D16). Es el talud del caso 021 con un
nivel freático, el caso 005 de OGR Slip2D. Por eso su cociente con el 021 aísla el efecto del agua,
como el de los valores publicados (1.138/1.451). Es una comparación, como el 021: la referencia es
Bishop simplificado.

## Geometría, material y agua

La del `modelo.ogr` del caso 005 de OGR Slip2D, el mismo contorno que el 021:

```
(0, 0) → (66, 0) → (66, 35) → (48, 35) → (18, 15) → (0, 15)
nivel freático: (0, 15) → (18, 15) → (30, 23) → (48, 29) → (66, 32)
```

El nivel va por la superficie desde el contorno izquierdo hasta (30, 23) (el tramo del pie a (30, 23)
tiene la pendiente del talud) y después entra en el terreno hasta 3 m bajo la coronación. **No hay
agua embalsada.**

- c′ = 41.65 kPa, φ′ = 15°, **asociado** (ψ = 15°).
- γ = 18.82 kN/m³, un solo γ: γsat no se usa, como en el caso 005 de Slip2D.
- γw = 9.81 kN/m³ (el de Slip2D y el defecto); u = γw · h, con h la distancia vertical al nivel, Hu = 1.
- E = 10⁵ kPa y ν = 0.3. Los contornos, el peso desde cero y la presión en la misma fase, como el 021.

## El SSR y el cálculo

Como el caso 021.

## Valor esperado y tolerancia

**1.138**, el publicado, el que usa OGR Slip2D en su caso 005. El mayor F que converge y el menor que
no, los dos, dentro del **5.5 %**:

- el 2.5 % de OGR Slip2D en su caso 005 (el valor de 1985 y los reanálisis modernos discrepan un
  1.9 %);
- más el 3 % de los casos 018 y 019.

La búsqueda para por `found`.

**OGR Slip2D en la misma geometría** (Bishop y Spencer, con la búsqueda de su caso 005) y **el
cociente F_023/F_021** frente a 1.138/1.451 = 0.784 y a Slip2D: se anotan, sin criterio.

## La malla, y sus estudios

Las familias del 021 (A, h = 4, 2 y 1 m; B, h = 2.8 y 1.4 m). **La malla del caso es la más fina de
A**, si cumple. El criterio y la sensibilidad, los del 021.

## Dónde se corre

En el banco (`validacion/banco.py`, `run_ssr_case`), con su malla.

## Lo medido (2026-12-06)

- **La malla**: F baja al refinar en las dos familias, y todas cumplen el 5.5 % y paran por
  `found`. La del caso, A con h = 1 m (8417 T6), da [1.11914, 1.12109], con errores de −1.66 % y
  −1.49 %. La B de 1.4 m da el mismo intervalo.
- **El agua embalsada por redondeo** (una anomalía vigilada en el plan): el nivel va por la cara de
  (18, 15) a (30, 23), y en ninguna de las cinco mallas sale un lado con embalse.
- **La sensibilidad**: con 200 iteraciones y con 8 particiones, el mismo intervalo.
- **OGR Slip2D** 0.1.547, con su caso 005: Bishop 1.1200 y Spencer 1.1191. El SSR queda a −0.08 %
  de Bishop. Se anota, sin criterio.
- **El cociente con el 021**: F_023 / F_021 = 1.11914 / 1.40625 = 0.7958. El publicado es 1.138 /
  1.451 = 0.7843, y el de OGR Slip2D (Bishop), 1.1200 / 1.4123 = 0.7930. El agua quita aquí un
  20.4 % de F, y en los dos equilibrios límite un 20.7 % y un 21.6 %.
