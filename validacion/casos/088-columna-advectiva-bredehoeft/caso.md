# 088 — La columna con conducción y advección (Bredehoeft y Papadopulos)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-07` |
| Fuente científica | Bredehoeft y Papadopulos (1965), *Water Resources Research* 1(2), 325–328, deducida de nuevo por Kurylyk, McKenzie, MacQuarrie y Voss (2014), *Advances in Water Resources* 70, ecs. (21)–(28), pág. 176 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo estacionario (spec 017) y calor con advección (spec 034), estacionario y transitorio de 150 días |
| Modelo | columna de 0.02 × 0.3 m; T3, la malla mapeada de 2 × 30 (h = 0.01 m) |

> **Escrito antes de medir el programa en este caso** (spec 034, T1b, 2026-12-16). Las tolerancias salen
> de `spec/completed/034-termico-agua-y-calor/comprobaciones/adveccion.txt` (el prototipo de una
> dimensión) y de `plan.md`. No se mueven por ninguna medida.

## Datos

La ficha: **Ks = 10⁻⁶ m/s**, **k = 0.01 W/(m·°C)**, **ρc = 2.5·10⁶ J/(m³·°C)**, **ρ_w = 1000 kg/m³ y
c_w = 4186 J/(kg·°C)** (las constantes de los ajustes térmicos); **0 °C en la base y 1 °C arriba**. El
flujo, del núcleo, con las cabezas totales de la ficha: **0.31 arriba y 0.30 abajo** (hacia abajo),
**al revés** (hacia arriba), y, para el flujo horizontal, **0.300667 a la izquierda y 0.300 a la
derecha** con arriba y abajo impermeables (la ficha no da sus cabezas: las de la misma velocidad). En
los tres, q = Ks Δh/L = **3.333·10⁻⁸ m/s**, y **N = ρ_w c_w q L/k = 4.186** (la ficha, 4.186). El
material toma su presión del flujo; la mecánica, fija en todo el contorno, no cuenta.

Cinco modelos: los tres en **estacionario**, y hacia abajo y hacia arriba en **transitorio** de 0 a 150
días desde 0 °C, θ = 1, capacidad concentrada, 150 pasos iguales.

## Valor esperado y de dónde sale

Con s la distancia a lo largo del flujo desde donde entra el agua (a T_in) hasta donde sale (a T_out):

    T(s) = T_in + (T_out − T_in) (e^{N s/L} − 1)/(e^N − 1)

**T(L/2) = 0.890221 °C con el flujo hacia abajo y 0.109779 °C hacia arriba** (la ficha lee 0.89 y 0.11
en su figura); con el flujo horizontal, **la recta T = y/L** (q·∇T = 0).

## Tolerancia y por qué

- **Estacionario: |T − exacta| ≤ 0.002 °C** en todos los nudos (el prototipo de elementos lineales da
  5.4·10⁻⁴ °C con 30 elementos; el error de Galerkin baja con h²). **El horizontal, la recta a 10⁻¹⁰ °C.**
- **Transitorio a 150 días: |T − exacta| ≤ 0.003 °C** (el prototipo, 0.0001 a 0.0006 °C más el error de
  malla).
- **El balance**: lo almacenado igual a lo que entra, el agua incluida, al redondeo.

## Lo que se espera encontrar

Que la ficha tenga razón en la lectura de su figura, y que su texto no: la ficha anota que el manual
activa la convección forzada «solo en los modelos 2 y 3» y el modelo 1 la necesita. **El número de Péclet
de celda**, 0.07: lejos de 1.

## Seguimiento

- [x] Medido (spec 034, T12, 2026-12-16, v0.0.165): **cumple**. Los modelos, en `modelo_*.ogrfem2d`
  (60 T3). Estacionario: |T − exacta| = 1.73·10⁻³ °C con el flujo hacia abajo, 0.93·10⁻³ hacia arriba y
  2.3·10⁻¹⁴ horizontal (la recta); T(L/2) = 0.8905 y 0.1094 °C. Transitorio a 150 días: 1.51·10⁻³ y
  0.99·10⁻³ °C. El balance, al redondeo (3·10⁻¹⁴); el agua lleva 2.79·10⁻³ W por metro (hacia abajo la
  trae; hacia arriba se la lleva). El Péclet de celda, 0.0698. **La columna de T3 da unas tres veces el
  error del prototipo de elementos lineales** (5.4·10⁻⁴): las diagonales acoplan los nudos de cada fila;
  baja con h² (4.5·10⁻⁴ con 4 × 60, 1.0·10⁻⁴ con 8 × 120). Lo mide `tests/test_cases_088_089_v0165.py`.
