# 078 — La columna que se dilata

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-15` |
| Fuente científica | Zienkiewicz y Taylor (2000), §4.2.4, ecs. (4.26)–(4.28), pág. 94; Timoshenko y Goodier, §135, (b), pág. 408; la columna libre, deducida (`spec/completed/030-termico-acoplado/plan.md`) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; térmico estacionario acoplado (spec 030); tres fases |
| Modelo | columna de 0.1 × 1 m; Q8, la malla mapeada de 2 × 10 |

> **Escrito antes de medir el programa** (spec 030, T0b, 2026-12-15). La deformación térmica es
> uniforme y el desplazamiento, lineal: cualquier elemento lo reproduce, y la tolerancia es la del
> redondeo. No se mueve por ninguna medida.

## Datos

γ = 20 kN/m³ (el peso, en la fase 1); E = 10⁵ kPa (la ficha no lo da); **A, ν = 0** (la ficha);
**B, ν = 0.3**; α = 10⁻⁵ 1/°C. La base, con el desplazamiento vertical impedido y el horizontal solo en
su esquina izquierda; los laterales y la cabeza, libres. El calor, estacionario, k = 1 W/(m·°C):
**fase 1, 125 °C** en la base y en la cabeza; **fase 2, 250 °C**; **fase 3, 500 °C**; los laterales,
adiabáticos (la temperatura sale uniforme).

## Valor esperado y de dónde sale

La referencia de temperatura es la de la fase 1 (spec 030, D7): ΔT = 125 °C en la fase 2 y 375 °C en
la 3. La columna está libre: σ_xx = σ_yy = 0 por la parte térmica, y con ε_zz = 0, σ_zz = −EαΔT y
**ε_yy = ε_xx = (1 + ν)αΔT** (ZT 4.28; T&G (b)). El cambio del desplazamiento vertical desde la fase 1,
**Δu_y(y) = (1 + ν)αΔT·y**:

| | fase 2, cabeza | fase 3, cabeza |
|---|---|---|
| A (ν = 0) | 0.00125 m (la ficha) | 0.00375 m (la ficha) |
| B (ν = 0.3) | 0.001625 m | 0.004875 m |

El peso, elástico, no cambia entre fases: se resta con la fase 1.

## Tolerancia y por qué

10⁻⁹ del valor de la cabeza en cada nudo (redondeo), Δu_y y Δu_x = (1 + ν)αΔT·x.

## Lo que se espera encontrar

La ficha (y su referencia, con la deformación térmica «solo en i = 1 o 3», T12 §1.2.E) da αΔT·y: es la
de las fuentes solo con ν = 0. Con ν = 0.3, (1 + ν)αΔT·y.

## Seguimiento

- [x] Medido (spec 030, T10, 2026-12-15, v0.0.137): **cumple**. Los modelos, en `modelo_a.ogrfem2d` y
  `modelo_b.ogrfem2d` (20 Q8). A: 0.00125 y 0.00375 m en la cabeza (la ficha), el mayor error en los
  nudos, 7·10⁻¹³ de la cabeza; B: 0.001625 y 0.004875 m, (1 + ν)αΔT, 2·10⁻¹². Lo mide
  `tests/test_cases_078_080_v0137.py`.
