# 084 — El deshielo de una columna de agua (Neumann)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-THM-05` |
| Fuente científica | Tubini, Gruber y Rigon (2021), *The Cryosphere* 15, ap. E, ecs. (E5)–(E8), pág. 2557, con dos erratas corregidas (B con erfc; λ_w en E7); deducida para el deshielo en `spec/completed/033-termico-cambio-de-fase/plan.md` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; térmico transitorio con cambio de fase (spec 033); tres fases (10, 50 y 100 días) |
| Modelo | columna de 0.1 × 10 m; Q4, la malla mapeada de 1 × 400 |

> **Escrito antes de medir el programa** (spec 033, T1b, 2026-12-16). Las tolerancias salen de
> `spec/completed/033-termico-cambio-de-fase/comprobaciones/cambio_de_fase.txt`: el prototipo de una
> dimensión con la entalpía concentrada y el NCZ, que es este elemento (una fila de Q4 con los lados
> adiabáticos). No se mueven por ninguna medida.

## Datos

La columna de la ficha: agua casi pura, **n = 0.99999, θ = 0.999, ρ_d = 0** (la densidad seca de una
porosidad de 0.99999 es despreciable; la ficha da c_s = 755 kJ/t/°C, que se guarda y no pesa), la
capacidad **por componentes** (la «Jame-Newman» de la ficha), **k = 1.5 W/(m·°C)** helada y sin helar,
la curva **lineal con T_f = 0 °C y T_s = −0.001 °C** (el «sólido total» de la ficha), calor latente. Las
constantes, las de D13 (L = 333 700 J/kg, c_w = 4187, c_i = 2108 J/kg·°C). **−2 °C** al principio y en
la base, **+2 °C** arriba; los lados, adiabáticos. θ = 1, capacidad concentrada, **10 pasos iguales por
fase**, tolerancia 10⁻⁶ °C.

## Valor esperado y de dónde sale

Neumann para el deshielo (el medio 1, el agua, junto a la superficie a +2 °C; el 2, el hielo, a −2 °C):
**λ = 0.106268550304**, el frente **X = 2λ√(α₁t)**:

| | 10 días | 50 días | 100 días |
|---|---|---|---|
| X (m bajo la cabeza) | 0.118305 | 0.264538 | 0.374113 |
| T a 3 m (cota 7 m), °C | −1.9850 | −1.5049 | −1.1422 |

La ficha lee en su figura 5.2 el frente a unos 0.15, 0.30 y 0.45 m y a 7 m −2, −1.5 y −1.1 °C.

## Tolerancia y por qué

**|T − Neumann| ≤ 0.10 °C** en los nudos de los 3 m de arriba en las tres fases, y **el frente (el
cruce de 0 °C) a ≤ 15 mm** de X: el prototipo da 0.0699 °C y 9.9 mm con esta malla y estos pasos (el error
lo pone la malla: con 40 pasos por fase, 0.092 °C y 10.3 mm). **El programa es el prototipo**: su
error, 0.0699 °C ± 0.001.

## Lo que se espera encontrar

Que el frente no dependa del paso (lo que la referencia atribuye a su «compensación de entalpía»): con
tres pasos por etapa la referencia y con 10 aquí, la energía se conserva en cada paso (Tubini et al.
2021, ec. 9). La ficha lee el frente algo más hondo que Neumann (0.45 frente a 0.37 m a los 100 días):
es una lectura de la figura.

## Seguimiento

- [x] Medido (spec 033, T13, 2026-12-16, v0.0.159): **cumple**. El modelo, en `modelo.ogrfem2d` (400 Q4).
  |T − Neumann| en los 3 m de arriba: 0.0517, 0.0699 y 0.0100 °C a los 10, 50 y 100 días (el mayor,
  0.0699 °C: **el del prototipo a sus cuatro cifras**); el frente a 0.1249, 0.2744 y 0.3749 m (Neumann,
  0.1183, 0.2645 y 0.3741: a 6.6, 9.9 y 0.8 mm); a 3 m, −1.978, −1.514 y −1.152 °C. Cada fase converge
  en 2 o 3 pasadas del NCZ por paso; el calor latente almacenado, 3.9, 4.9 y 3.6 MJ por metro. Lo mide
  `tests/test_cases_084_086_v0159.py`.
