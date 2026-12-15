# 079 — La viga que se dilata

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-16` |
| Fuente científica | Zienkiewicz y Taylor (2000), §4.2.4, ec. (4.28), pág. 94, en la tira de la viga (spec 030, D9); la viga libre, deducida (`spec/features/030-termico-acoplado/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; viga de Euler-Bernoulli (013); térmico estacionario acoplado; dos fases |
| Modelo | viga vertical de 10 m en el lado izquierdo de una columna de 1 × 10 m; Q8, la malla mapeada de 2 × 20 |

> **Escrito antes de medir el programa** (spec 030, T0b, 2026-12-15). La viga y la columna se dilatan
> lo mismo (ν = 0 en las dos): ninguna empuja a la otra, y el desplazamiento es lineal. Tolerancia de
> redondeo; no se mueve por ninguna medida.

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

- [ ] Medido
