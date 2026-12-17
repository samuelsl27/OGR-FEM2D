# 079 — La viga que se dilata

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-16` |
| Fuente científica | Zienkiewicz y Taylor (2000), §4.2.4, ec. (4.28), pág. 94, en la tira de la viga (spec 030, D9); la viga libre, deducida (`spec/completed/030-termico-acoplado/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; viga de Euler-Bernoulli (013); térmico estacionario acoplado; dos fases |
| Modelo | viga vertical de 10 m en el lado izquierdo de una columna de 1 × 10 m; T6, la malla mapeada de 2 × 20 |

> **Escrito antes de medir el programa** (spec 030, T0b, 2026-12-15). La viga y la columna se dilatan
> lo mismo (ν = 0 en las dos): ninguna empuja a la otra, y el desplazamiento es lineal. Tolerancia de
> redondeo; no se mueve por ninguna medida.

> Corregido antes de medir (2026-12-15, T8): la malla era de Q8, y un modelo con revestimientos
> se malla con triángulos (spec 021, D12). El resultado no depende del elemento.

## Datos

La viga (la ficha): γ = 77 kN/m³, α = 5·10⁻⁵ 1/°C; la sección (no documentada), acero de E = 2·10⁸ kPa,
ν = 0, espesor 0.1 m. La columna: E = 10³ kPa (blanda: la viga manda), ν = 0, γ = 0, **α = 5·10⁻⁵**
(la misma), k = 30 W/(m·°C) (la de la ficha). La base, con el desplazamiento vertical impedido y el
horizontal en su esquina izquierda. El calor, estacionario: **fase 1, 20 °C** en la base y en la
cabeza; **fase 2, 60 °C**; los laterales, adiabáticos.

## Valor esperado y de dónde sale

ΔT = 40 °C. Viga y columna libres, con ν = 0: **Δu_y(y) = αΔT·y = 0.002·y**, 0.02 m en la cabeza (la
ficha). La viga sin su deformación térmica sujetaría la columna (E·A de la viga, 2·10⁷ kN, frente a
10³ kN de la columna): el caso tiene dientes.

## Tolerancia y por qué

10⁻⁹ de 0.02 m en cada nudo de la viga (redondeo). Las fuerzas de la viga, N, M y Q, nulas a 10⁻⁹ de
E′AαΔT = 4·10⁴ kN.

## Seguimiento

- [x] Medido (spec 030, T10, 2026-12-15, v0.0.137): **cumple**. El modelo, en `modelo.ogrfem2d` (80 T6
  y 20 vigas). 0.02 m en la cabeza de la viga, el mayor error en sus nudos, 3·10⁻¹¹ de 0.02 m; el cambio
  de sus esfuerzos, 10⁻¹³ de E′AαΔT. Lo mide `tests/test_cases_078_080_v0137.py`.
